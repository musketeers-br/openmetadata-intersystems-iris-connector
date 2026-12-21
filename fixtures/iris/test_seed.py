"""Tests of the fixture loader and its self-check (spec 001, FR-001..FR-007).

Offline tests replace the driver with a fake and need no IRIS. Live tests need a prepared instance
(fixtures/iris/start-iris.sh) and IRIS_HOST / IRIS_PORT; they reload the fixtures where they change
state.
"""
import importlib.util
import sys
import types

import pytest

from seed import CANDIDATES

REFUSED = "<COMMUNICATION LINK ERROR> Failed to connect to server; Details: Error code: -1 Error message: "
EXPIRED = (
    "<COMMUNICATION LINK ERROR> Failed to connect to server; Details: <COMMUNICATION ERROR> "
    "Invalid Message received; Details: Password change required"
)


# --- offline ------------------------------------------------------------------------------------


class FakeCursor:
    def __init__(self, fail_on=None):
        self.statements = []
        self.fail_on = fail_on

    def execute(self, statement, params=None):
        self.statements.append(statement)
        if statement == self.fail_on:
            raise RuntimeError("[SQLCODE: <-1>:<Invalid SQL statement>]")

    def fetchall(self):
        return []


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self):
        return self._cursor

    def commit(self):
        pass

    def close(self):
        pass


class FakeClock:
    """Stands in for the loader's `time` module: sleeping advances the clock, nothing waits."""

    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class FakeNative:
    """Stands in for the Native API: no class exists yet, and every definition and compile succeeds."""

    def classMethodValue(self, class_name, method, *args):  # noqa: N802 (the driver's name)
        return "0" if method == "%ExistsId" else "1"


def fake_driver(monkeypatch, connect):
    module = types.ModuleType("iris")
    module.connect = connect
    module.createIRIS = lambda connection: FakeNative()
    monkeypatch.setitem(sys.modules, "iris", module)


def env(monkeypatch, **values):
    base = {"IRIS_HOST": "10.0.0.9", "IRIS_PORT": "4242", "IRIS_WAIT_SECONDS": "0"}
    base.update(values)
    for key, value in base.items():
        monkeypatch.setenv(key, value)


def test_connection_error_exits_2_and_names_host_port(seed_module, monkeypatch, capsys):
    def connect(*_):
        raise RuntimeError(REFUSED)

    fake_driver(monkeypatch, connect)
    monkeypatch.setattr(seed_module, "time", FakeClock())
    env(monkeypatch)
    assert seed_module.main() == 2
    assert "10.0.0.9:4242" in capsys.readouterr().err


def test_expired_password_exits_2_and_points_to_the_start_script(seed_module, monkeypatch, capsys):
    def connect(*_):
        raise RuntimeError(EXPIRED)

    fake_driver(monkeypatch, connect)
    env(monkeypatch, IRIS_WAIT_SECONDS="60")
    assert seed_module.main() == 2
    assert "start-iris.sh" in capsys.readouterr().err


def test_failing_statement_exits_3_with_its_head_and_the_iris_error(seed_module, monkeypatch, capsys):
    failing = seed_module.DDL[2]
    fake_driver(monkeypatch, lambda *_: FakeConnection(FakeCursor(fail_on=failing)))
    env(monkeypatch)
    assert seed_module.main() == 3
    err = capsys.readouterr().err
    assert " ".join(failing.split())[:60] in err
    assert "SQLCODE: <-1>" in err


def test_import_does_not_connect(monkeypatch):
    def connect(*_):
        raise AssertionError("importing the loader must not connect")

    fake_driver(monkeypatch, connect)
    path = next(p for p in CANDIDATES if p.is_file())
    spec = importlib.util.spec_from_file_location("iris_fixture_seed_import_check", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.CATALOG_VERSION == 8
    assert set(module.VERSION_HISTORY) == {1, 2, 3, 4, 5, 6, 7, 8}
    assert set(module.LOGINS) == {"admin", "reader", "reader_dict"}


def test_passwords_are_never_printed(seed_module, monkeypatch, capsys):
    token = "Tok3n-9f2c1d"
    reader = seed_module.LOGINS["reader"]
    create_user = f"CREATE USER {reader.user} IDENTIFIED BY {reader.password}"
    fake_driver(monkeypatch, lambda *_: FakeConnection(FakeCursor(fail_on=create_user)))
    env(monkeypatch, IRIS_ADMIN_PASSWORD=token)
    assert seed_module.main() == 3
    first = capsys.readouterr()

    def denied(*_):
        raise RuntimeError("<COMMUNICATION LINK ERROR> Invalid Message received; Details: Access Denied")

    fake_driver(monkeypatch, denied)
    assert seed_module.main() == 2
    second = capsys.readouterr()
    printed = first.out + first.err + second.out + second.err
    assert "IDENTIFIED BY ***" in first.err
    assert token not in printed
    assert reader.password not in printed


def test_connect_retries_while_refused_then_gives_up(seed_module, monkeypatch):
    clock = FakeClock()
    monkeypatch.setattr(seed_module, "time", clock)
    calls = []

    def refused_twice(*_):
        calls.append(1)
        if len(calls) <= 2:
            raise RuntimeError("Connection refused")
        return FakeConnection(FakeCursor())

    fake_driver(monkeypatch, refused_twice)
    assert isinstance(seed_module._connect("h", 1, "USER", "u", "p", wait_seconds=10), FakeConnection)
    assert len(calls) == 3

    def always_refused(*_):
        raise RuntimeError("Connection refused")

    fake_driver(monkeypatch, always_refused)
    with pytest.raises(seed_module.NotPreparedError, match=r"after waiting \d+s"):
        seed_module._connect("h", 1, "USER", "u", "p", wait_seconds=1)

    calls.clear()

    def expired(*_):
        calls.append(1)
        raise RuntimeError(EXPIRED)

    fake_driver(monkeypatch, expired)
    with pytest.raises(seed_module.NotPreparedError, match="unexpire"):
        seed_module._connect("h", 1, "USER", "u", "p", wait_seconds=60)
    assert len(calls) == 1


# --- live ---------------------------------------------------------------------------------------


def _sqlcode_of(callable_):
    try:
        callable_()
    except Exception as exc:  # pylint: disable=broad-except
        return str(exc)
    return "ok"


def snapshot(seed, admin, connect):
    cursor = admin.cursor()
    state = {}
    for schema, name in seed.EXPECTED["rows"]:
        cursor.execute(f"SELECT * FROM {schema}.{name} ORDER BY 1")
        state[f"rows {schema}.{name}"] = [tuple(row) for row in cursor.fetchall()]
    for schema, name in seed.EXPECTED["columns"]:
        state[f"columns {schema}.{name}"] = seed._columns(cursor, schema, name)
    for schema, name in seed.EXPECTED["constraints"]:
        state[f"constraints {schema}.{name}"] = seed._constraints(cursor, schema, name)
    state["scratch"] = seed._scratch_tables(cursor)
    # Users and grants live in %SYS; compare them by what each login can do.
    for login in seed.READERS:
        account = seed.LOGINS[login]
        conn = connect(account.user, account.password)
        try:
            state[login] = seed.reader_outcome(conn.cursor(), seed.EXPECTED)
        finally:
            conn.close()
    return state


def test_load_reports_all_checks(seed_module, loaded, monkeypatch, capsys):
    monkeypatch.setenv("IRIS_HOST", loaded["host"])
    monkeypatch.setenv("IRIS_PORT", str(loaded["port"]))
    assert seed_module.main() == 0
    out = capsys.readouterr().out
    for number in range(1, 13):
        assert f"PASS C{number} " in out
    assert f"FIXTURES OK v{seed_module.CATALOG_VERSION} IRIS" in out


def test_load_is_idempotent(seed_module, loaded, connect):
    seed_module.load(**loaded)
    admin = connect(loaded["admin_user"], loaded["admin_password"])
    try:
        first = snapshot(seed_module, admin, connect)
        seed_module.load(**loaded)
        second = snapshot(seed_module, admin, connect)
    finally:
        admin.close()
    assert first["rows Clinic.Patient"] and first["reader"]
    assert first == second


def test_dictionary_toggle(seed_module, loaded, connect):
    for login, allowed in (("reader", False), ("reader_dict", True)):
        account = seed_module.LOGINS[login]
        conn = connect(account.user, account.password)
        try:
            for table in seed_module.DICTIONARY_TABLES:
                cursor = conn.cursor()
                result = _sqlcode_of(lambda: (cursor.execute(f"SELECT TOP 1 Name FROM {table}"), cursor.fetchall()))
                if allowed:
                    assert result == "ok", f"{account.user} {table}: {result}"
                else:
                    assert "SQLCODE: <-99>" in result, f"{account.user} {table}: {result}"
        finally:
            conn.close()


def test_readers_cannot_write(seed_module, loaded, connect):
    for login in seed_module.READERS:
        account = seed_module.LOGINS[login]
        conn = connect(account.user, account.password)
        try:
            for statement in (
                "INSERT INTO Clinic.Patient (PatientId, FullName) VALUES (98, 'Nope')",
                "CREATE TABLE Scratch.ReaderProbe (Id INT)",
            ):
                result = _sqlcode_of(lambda: conn.cursor().execute(statement))
                assert "SQLCODE: <-99>" in result, f"{account.user}: {statement}: {result}"
        finally:
            conn.close()


def test_self_check_can_fail(seed_module, loaded):
    expected = seed_module.expected_copy()
    expected["rows"][("Clinic", "Patient")] = 3
    with pytest.raises(seed_module.SelfCheckError) as failure:
        seed_module.self_check(**loaded, expected=expected)
    message = str(failure.value)
    actual = seed_module.EXPECTED["rows"][("Clinic", "Patient")]
    for part in ("C5", "Clinic.Patient", "expected 3", f"actual {actual}"):
        assert part in message


def test_missing_object_is_named(seed_module, loaded, admin_conn):
    admin_conn.cursor().execute("DROP TABLE Billing.Patient")
    try:
        with pytest.raises(seed_module.SelfCheckError) as failure:
            seed_module.self_check(**loaded)
        assert failure.value.check == "C1"
        assert failure.value.obj == "Billing.Patient"
    finally:
        seed_module.load(**loaded)


def test_scratch_is_emptied(seed_module, loaded, admin_conn):
    admin_conn.cursor().execute("CREATE TABLE Scratch.Leftover (Id INT)")
    passes = seed_module.load(**loaded)
    assert seed_module._scratch_tables(admin_conn.cursor()) == ["Keep"]
    assert ("C7", "tables", "Scratch") in passes


# The 15 DATA_TYPE values the IRIS SQL catalog reports on all three tracks (spec 003, research R1).
CATALOG_TYPES = {
    "bigint", "bit", "date", "double", "guid", "integer", "longvarbinary", "longvarchar",
    "numeric", "smallint", "time", "timestamp", "tinyint", "varbinary", "varchar",
}  # fmt: skip


def test_type_fixture_has_every_catalog_type(seed_module, loaded, admin_conn):
    cursor = admin_conn.cursor()
    columns = seed_module._columns(cursor, "Types", "AllTypes")
    assert {data_type for _, data_type in columns} == CATALOG_TYPES
    cursor.execute(
        "SELECT CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA = 'Types' AND TABLE_NAME = 'AllTypes' AND COLUMN_NAME = 'VarChar1Col'"
    )
    assert cursor.fetchall()[0][0] == 1


def test_readers_can_read_the_type_fixture(seed_module, loaded, connect):
    for login in seed_module.READERS:
        account = seed_module.LOGINS[login]
        conn = connect(account.user, account.password)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM Types.AllTypes")
            assert cursor.fetchall()[0][0] == 1, account.user
        finally:
            conn.close()


RESTRICTED = ("Secret", "ColumnGrant", "Hidden")


def test_the_restricted_tables_exist_for_the_admin(seed_module, loaded, admin_conn):
    objects = seed_module.EXPECTED["objects"]
    assert {name for schema, name in objects if schema == "Restricted"} == set(RESTRICTED)
    assert seed_module._columns(admin_conn.cursor(), "Restricted", "ColumnGrant") == [
        ("Id", "integer"),
        ("Hidden", "varchar"),
    ]
    assert "Restricted" not in seed_module.READER_SCHEMAS


def test_readers_see_but_cannot_read_the_restricted_tables(seed_module, loaded, connect):
    """Spec 005: REFERENCES lists Secret, a one-column SELECT lists ColumnGrant with Id only, Hidden stays unseen."""
    for login in seed_module.READERS:
        account = seed_module.LOGINS[login]
        conn = connect(account.user, account.password)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = 'Restricted'")
            assert sorted(row[0] for row in cursor.fetchall()) == ["ColumnGrant", "Secret"], account.user
            assert [c for c, _ in seed_module._columns(cursor, "Restricted", "ColumnGrant")] == ["Id"], account.user
            for table in RESTRICTED:
                result = _sqlcode_of(lambda t=table: (cursor.execute(f"SELECT TOP 1 * FROM Restricted.{t}"),))
                assert "SQLCODE: <-99>" in result, f"{account.user} Restricted.{table}: {result}"
            cursor.execute("SELECT TOP 1 Id FROM Restricted.ColumnGrant")
            assert cursor.fetchall()[0][0] == 1, account.user
        finally:
            conn.close()


# Spec 004: the three VECTOR columns, as the SQL catalog reports them (varchar, with these lengths).
VECTOR_LENGTHS = {"Vec": 1037, "Vec4": 83, "vec_low": 691}


def test_the_vector_fixture(seed_module, loaded, admin_conn):
    cursor = admin_conn.cursor()
    assert seed_module._columns(cursor, "AI", "Embedding") == [
        ("Id", "integer"),
        ("Content", "varchar"),
        ("Vec", "varchar"),
        ("Vec4", "varchar"),
        ("vec_low", "varchar"),
    ]
    cursor.execute(
        "SELECT COLUMN_NAME, CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA = 'AI' AND TABLE_NAME = 'Embedding'"
    )
    lengths = {name: length for name, length in cursor.fetchall() if name in VECTOR_LENGTHS}
    assert lengths == VECTOR_LENGTHS
    assert seed_module.EXPECTED["vectors"] == {
        ("AI", "Embedding", "Vec"): ("DOUBLE", 3),
        ("AI", "Embedding", "Vec4"): ("INT", 4),
        ("AI", "Embedding", "vec_low"): ("FLOAT", 2),
        ("AI", "InheritedVector", "Vec"): ("DOUBLE", 3),
        ("AI", "UnsizedVector", "Free"): ("FLOAT", None),
        ("AI", "UnsizedVector", "Plain"): ("DOUBLE", None),
    }
    cursor.execute('SELECT Vec4, "vec_low" FROM AI.Embedding WHERE Id = 1')
    assert all(value is not None for value in cursor.fetchall()[0])


# Spec 004, catalog v7: an inherited VECTOR and VECTOR columns without a length (varchar, with these lengths).
V7_LENGTHS = {("InheritedVector", "Vec"): 1037, ("UnsizedVector", "Free"): 3641144, ("UnsizedVector", "Plain"): 3641144}


def _vector_parameters(cursor, dictionary):
    cursor.execute(
        f"SELECT parent, Name, Parameters FROM {dictionary} WHERE parent %STARTSWITH 'AI.' AND Type = '%Library.Vector'"
    )
    return {(parent, name): parameters for parent, name, parameters in cursor.fetchall()}


def test_the_v7_vector_fixtures(seed_module, loaded, admin_conn):
    cursor = admin_conn.cursor()
    cursor.execute(
        "SELECT TABLE_NAME, COLUMN_NAME, CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA = 'AI' AND TABLE_NAME IN ('InheritedVector', 'UnsizedVector')"
    )
    lengths = {(table, name): length for table, name, length in cursor.fetchall() if (table, name) in V7_LENGTHS}
    assert lengths == V7_LENGTHS
    # Only the compiled class lists the inherited property; both dictionaries keep no LEN for an unsized VECTOR.
    defined = _vector_parameters(cursor, "%Dictionary.PropertyDefinition")
    compiled = _vector_parameters(cursor, "%Dictionary.CompiledProperty")
    assert ("AI.InheritedVector", "Vec") not in defined and ("AI.VectorBase", "Vec") in defined
    assert ",DATATYPE,DOUBLE," in compiled[("AI.InheritedVector", "Vec")]
    assert ",LEN,3," in compiled[("AI.InheritedVector", "Vec")]
    assert defined[("AI.UnsizedVector", "Free")] == "DATATYPE,FLOAT"
    assert defined[("AI.UnsizedVector", "Plain")] == "DATATYPE,DOUBLE"
    assert ",LEN,," in compiled[("AI.UnsizedVector", "Plain")]
    for table in ("InheritedVector", "UnsizedVector"):
        assert _one(cursor, f"SELECT COUNT(*) FROM AI.{table}")[0] == 1, table
    # The reload drops the class-defined table with its rows: the row id starts over.
    assert _one(cursor, "SELECT ID FROM AI.InheritedVector")[0] == 1


def test_the_v7_expectations(seed_module):
    assert seed_module.DICTIONARY_TABLES == ("%Dictionary.PropertyDefinition", "%Dictionary.CompiledProperty")
    assert list(seed_module.CLASSES) == ["AI.VectorBase", "AI.InheritedVector"]
    assert "DdlAllowed" in seed_module.CLASSES["AI.InheritedVector"][0]
    assert {"AI.InheritedVector", "AI.UnsizedVector"} <= set(seed_module.CLEANUP_TABLES)
    assert seed_module.CLEANUP_CLASSES == ("AI.VectorBase",)
    for table in ("AI.InheritedVector", "AI.UnsizedVector"):
        assert table in seed_module.EXPECTED["reader_tables"]


def test_scratch_stays_listed(seed_module, loaded, admin_conn):
    cursor = admin_conn.cursor()
    cursor.execute("CREATE TABLE Scratch.Tmp (Id INT)")
    cursor.execute("DROP TABLE Scratch.Tmp")
    assert seed_module._is_listed(cursor, "Scratch")
    assert seed_module._scratch_tables(cursor) == ["Keep"]


# Spec 006: Clinic.Patient and Clinic.Encounter grown for the profiler (catalog v5).


def _one(cursor, statement):
    cursor.execute(statement)
    return cursor.fetchall()[0]


def test_the_profiler_rows(seed_module, loaded, admin_conn):
    cursor = admin_conn.cursor()
    assert seed_module.EXPECTED["rows"][("Clinic", "Patient")] == 60
    assert seed_module.EXPECTED["rows"][("Clinic", "Encounter")] == 60
    # The rows earlier specs rely on keep their values.
    cursor.execute("SELECT PatientId, FullName, BirthDate, Weight FROM Clinic.Patient WHERE PatientId IN (1, 2) ORDER BY 1")
    rows = [(r[0], r[1], str(r[2]), float(r[3])) for r in cursor.fetchall()]
    assert rows == [(1, "Ana Souza", "1985-03-02", 61.5), (2, "Bruno Lima", "1990-11-20", 82.0)]
    row = _one(cursor, "SELECT EncounterId, PatientId, StartedAt, Active FROM Clinic.Encounter WHERE EncounterId = 10")
    assert (row[0], row[1], str(row[2])[:19], row[3]) == (10, 1, "2026-11-01 09:00:00", 1)
    # NULLs in every nullable column, duplicates, fractional weights, stream values.
    for table, column in (("Patient", "BirthDate"), ("Patient", "Weight"), ("Encounter", "StartedAt"),
                          ("Encounter", "Notes"), ("Encounter", "Active")):
        assert _one(cursor, f"SELECT COUNT(*) FROM Clinic.{table} WHERE {column} IS NULL")[0] > 0, column
    total, names, weights = _one(cursor, "SELECT COUNT(*), COUNT(DISTINCT FullName), COUNT(DISTINCT Weight) FROM Clinic.Patient")
    assert names < total and weights < total
    assert _one(cursor, "SELECT COUNT(*) FROM Clinic.Patient WHERE Weight <> ROUND(Weight, 0)")[0] > 0
    assert _one(cursor, "SELECT COUNT(*) FROM Clinic.Encounter WHERE SUBSTRING(Notes, 1, 20) = 'checkup'")[0] > 1


# --- spec 007: Analytics (catalog v6) ------------------------------------------------------------

ANALYTICS = (("Analytics", "patient_balance"), ("Analytics", "stg_active_patient"))


def test_the_analytics_expectations(seed_module):
    expected = seed_module.EXPECTED
    assert "Analytics" in seed_module.READER_SCHEMAS
    # Catalog v8: dbt-iris 2.x builds the view model as a view, so the loader does too.
    assert expected["objects"][ANALYTICS[0]] == "BASE TABLE"
    assert expected["objects"][ANALYTICS[1]] == "VIEW"
    for key in ANALYTICS:
        assert f"{key[0]}.{key[1]}" in expected["reader_tables"]
        assert key not in expected["constraints"]
    assert expected["columns"][ANALYTICS[0]] == [("PatientId", "integer"), ("FullName", "varchar"), ("Balance", "double")]
    assert expected["columns"][ANALYTICS[1]] == [("PatientId", "integer"), ("FullName", "varchar")]
    patients, encounters = seed_module.clinic_rows()
    assert expected["rows"][ANALYTICS[0]] == len(patients) == 60
    active = {e[1] for e in encounters if e[4] == 1}
    assert expected["rows"][ANALYTICS[1]] == len(active) == 28
    assert ANALYTICS[0][1] in " ".join(seed_module.CLEANUP_TABLES[:2]) and ANALYTICS[1][1] in " ".join(seed_module.CLEANUP_TABLES[:2])
    # The view is dropped as a view; it stays in the table list too, so a v7 instance (where it is a table) is cleaned.
    assert any(ANALYTICS[1][1] in view for view in seed_module.CLEANUP_VIEWS)


def test_catalog_v8_creates_the_staging_relation_as_a_view(seed_module):
    statements = {name: sql for sql in seed_module.DERIVED for name in ("patient_balance", "stg_active_patient") if name in sql}
    assert statements["patient_balance"].startswith("CREATE TABLE ")
    assert statements["stg_active_patient"].startswith('CREATE VIEW "Analytics"."stg_active_patient" AS SELECT DISTINCT')
    assert "view" in seed_module.VERSION_HISTORY[8] and "stg_active_patient" in seed_module.VERSION_HISTORY[8]
    # Earlier entries are history: v6 still says both relations were tables.
    assert "both tables" in seed_module.VERSION_HISTORY[6]


def test_the_analytics_tables_exist_and_both_readers_read_them(seed_module, loaded, admin_conn, connect):
    cursor = admin_conn.cursor()
    for schema, name in ANALYTICS:
        assert _one(cursor, f'SELECT COUNT(*) FROM "{schema}"."{name}"')[0] == seed_module.EXPECTED["rows"][(schema, name)]
    for login in seed_module.READERS:
        account = seed_module.LOGINS[login]
        conn = connect(account.user, account.password)
        try:
            for schema, name in ANALYTICS:
                reader_cursor = conn.cursor()
                reader_cursor.execute(f'SELECT COUNT(*) FROM "{schema}"."{name}"')
                assert reader_cursor.fetchall()[0][0] > 0
        finally:
            conn.close()
