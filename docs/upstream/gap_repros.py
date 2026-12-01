"""Standalone reproductions for the upstream report drafts in README.md (next to this file).

Run only against a throwaway instance: setup() and teardown() drop the logins gap_reader and
gap_reader_dict and the tables of schemas GapRepro and GapRepro9 without checking who created them.

They do not use the connector's fixtures: setup() creates schema GapRepro and two logins, and teardown()
drops them. The interoperability table Ens_Util.LookupTable (GAP-007) comes with the Community image's USER.

Usage, from the repository root, against an IRIS Community container started by `make iris-up`:

    .om/env/bin/python -I docs/upstream/gap_repros.py <host port>

Administrator _SYSTEM/SYS on 127.0.0.1, Namespace USER. All credentials here are throwaway test values.
Each line printed starts with the GAP number it reproduces.
"""

import contextlib
import io
import sys
import warnings

import iris
from sqlalchemy import create_engine, inspect

warnings.filterwarnings("ignore")
PORT = int(sys.argv[1])
ADMIN = ("_SYSTEM", "SYS")
READER = ("gap_reader", "GapReader123")
READER_DICT = ("gap_reader_dict", "GapReader123")


def conn(user=ADMIN):
    return iris.connect("127.0.0.1", PORT, "USER", user[0], user[1])


def run(cur, sql, params=None):
    try:
        cur.execute(sql, params) if params is not None else cur.execute(sql)
        try:
            return cur.fetchall()
        except Exception:
            return "ok"
    except Exception as exc:
        return "ERR " + str(exc).splitlines()[0][:110]


def admin_exec(*statements):
    c = conn()
    cur = c.cursor()
    for s in statements:
        r = run(cur, s)
        if isinstance(r, str) and r.startswith("ERR") and "DROP" not in s and "does not exist" not in r:
            print("   setup:", s[:60], r)
    c.close()


def setup():
    admin_exec(
        "DROP TABLE GapRepro.Emb", "DROP TABLE GapRepro.Note", "DROP TABLE GapRepro.Flag", "DROP TABLE GapRepro.Uq",
        "DROP TABLE GapRepro.P", "DROP USER gap_reader", "DROP USER gap_reader_dict",
        "CREATE TABLE GapRepro.Emb (Id INT, Vec VECTOR(DOUBLE, 3))",
        "CREATE TABLE GapRepro.Note (Id INT, Body LONGVARCHAR)",
        "INSERT INTO GapRepro.Note (Id, Body) VALUES (1, 'checkup')",
        "INSERT INTO GapRepro.Note (Id, Body) VALUES (2, 'checkup')",
        "INSERT INTO GapRepro.Note (Id, Body) VALUES (3, 'checkup')",
        "INSERT INTO GapRepro.Note (Id, Body) VALUES (4, 'follow-up')",
        "CREATE TABLE GapRepro.Flag (Flag VARCHAR(1))",
        "CREATE TABLE GapRepro.Uq (Id INT PRIMARY KEY, Code VARCHAR(10), CONSTRAINT UqCode UNIQUE (Code))",
        "CREATE TABLE GapRepro.P (Id INT, Weight NUMERIC(5,1))",
        "INSERT INTO GapRepro.P (Id, Weight) VALUES (1, 60.5)",
        "INSERT INTO GapRepro.P (Id, Weight) VALUES (2, 70.0)",
        f"CREATE USER {READER[0]} IDENTIFIED BY {READER[1]}",
        f"GRANT SELECT ON SCHEMA GapRepro TO {READER[0]}",
        f"CREATE USER {READER_DICT[0]} IDENTIFIED BY {READER_DICT[1]}",
        f"GRANT SELECT ON SCHEMA GapRepro TO {READER_DICT[0]}",
        f"GRANT SELECT ON %Dictionary.PropertyDefinition TO {READER_DICT[0]}",
    )


def teardown():
    admin_exec(
        "DROP TABLE GapRepro.Emb", "DROP TABLE GapRepro.Note", "DROP TABLE GapRepro.Flag", "DROP TABLE GapRepro.Uq",
        "DROP TABLE GapRepro.P", "DROP TABLE GapRepro9.T", "DROP USER gap_reader", "DROP USER gap_reader_dict",
    )


def iris_sql():
    c = conn()
    cur = c.cursor()
    print(
        "001 vector type:",
        run(
            cur,
            "SELECT DATA_TYPE, CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = 'GapRepro' AND TABLE_NAME = 'Emb' AND COLUMN_NAME = 'Vec'",
        ),
    )
    q9 = "SELECT COUNT(*) FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = 'GapRepro9'"
    print("009 create schema only:", run(cur, "CREATE SCHEMA GapRepro9"), run(cur, q9))
    print("009 with table:", run(cur, "CREATE TABLE GapRepro9.T (Id INT)"), run(cur, q9))
    print("009 table dropped:", run(cur, "DROP TABLE GapRepro9.T"), run(cur, q9))
    print("013 plain cte:", run(cur, "WITH abc AS (SELECT 1 AS x) SELECT x FROM abc"))
    print("013 delimited cte:", run(cur, 'WITH "abc" AS (SELECT 1 AS x) SELECT x FROM "abc"'))
    for s in ("SELECT RAND()", "SELECT RANDOM()", "SELECT NEWID()", "SELECT {fn RAND()}"):
        print("014", s, run(cur, s))
    print("015", run(cur, "SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY Weight) FROM GapRepro.P"))
    print("015 median", run(cur, "SELECT MEDIAN(Weight) FROM GapRepro.P"))
    print("016 dotted alias:", run(cur, 'SELECT 1 AS "1.5 to 2.5"'))
    print("016 plain alias:", run(cur, 'SELECT 1 AS "1 to 2"'))
    for s in (
        "SELECT MIN(Body) FROM GapRepro.Note",
        "SELECT LEN(Body) FROM GapRepro.Note",
        "SELECT COUNT(DISTINCT Body) FROM GapRepro.Note",
    ):
        print("017", s, run(cur, s))
    print("018 IN:", run(cur, "SELECT COUNT(*) FROM GapRepro.Note WHERE Body IN ('checkup')"))
    print("018 LIKE:", run(cur, "SELECT COUNT(*) FROM GapRepro.Note WHERE Body LIKE '%check%'"))
    print("018 =:", run(cur, "SELECT COUNT(*) FROM GapRepro.Note WHERE Body = 'checkup'"))
    print("018 SUBSTRING:", run(cur, "SELECT COUNT(*) FROM GapRepro.Note WHERE SUBSTRING(Body, 1, 50) = 'checkup'"))
    print("018 GROUP BY:", run(cur, "SELECT COUNT(*) FROM (SELECT Body FROM GapRepro.Note GROUP BY Body)"))
    print("019 REGEXP:", run(cur, "SELECT COUNT(*) FROM GapRepro.P WHERE Weight REGEXP '^6'"))
    print("019 REGEXP_LIKE:", run(cur, "SELECT COUNT(*) FROM GapRepro.P WHERE REGEXP_LIKE(Weight, '^6')"))
    c.close()


def coalesce_bound():
    """GAP-020: the bound form fails on a new connection; after the literal form, it reuses the cached query."""
    bound = "SELECT COALESCE(SUM(Id), ?) FROM GapRepro.P"
    c = conn()
    cur = c.cursor()
    print("020 bound, new connection:", run(cur, bound, (0,)))
    print("020 literal:", run(cur, "SELECT COALESCE(SUM(Id), 0) FROM GapRepro.P"))
    print("020 bound, same connection after the literal:", run(cur, bound, (0,)))
    c.close()
    c = conn()
    print("020 bound, another new connection:", run(c.cursor(), bound, (0,)))
    c.close()


def url(user):
    return f"iris://{user[0]}:{user[1]}@127.0.0.1:{PORT}/USER"


def dialect():
    try:
        create_engine(url(READER)).connect().close()
        print("004 reader connect: ok")
    except Exception as exc:
        print("004 reader connect:", type(exc).__name__, str(exc).splitlines()[0][:100])
    engine = create_engine(url(READER))
    engine.dialect.server_version_info = (2026, 1, 0)
    try:
        print("005 reader get_columns:", [c["name"] for c in inspect(engine).get_columns("Note", "GapRepro")])
    except Exception as exc:
        print("005 reader get_columns:", type(exc).__name__, str(exc).splitlines()[-1][:110])
    print("005 dialect _dictionary_access:", engine.dialect._dictionary_access)
    admin = create_engine(url(ADMIN))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        inspect(admin).get_columns("Uq", "GapRepro")
    print("006 stdout during reflection:", buf.getvalue().strip().splitlines())
    print(
        "007 class-defined pk:",
        inspect(admin).get_pk_constraint("LookupTable", "Ens_Util")["constrained_columns"],
    )
    with contextlib.redirect_stdout(io.StringIO()):
        print("008 VARCHAR(1):", inspect(admin).get_columns("Flag", "GapRepro")[0]["type"], file=sys.__stdout__)
    rd = create_engine(url(READER_DICT))
    rd.dialect.server_version_info = (2026, 1, 0)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = inspect(rd).get_unique_constraints("Uq", "GapRepro")
        print("010 reader_dict unique:", r)
    except Exception as exc:
        print("010 reader_dict unique:", type(exc).__name__, str(exc).splitlines()[-1][:110])
    with contextlib.redirect_stdout(io.StringIO()):
        print("010 admin unique:", inspect(admin).get_unique_constraints("Uq", "GapRepro"), file=sys.__stdout__)


if __name__ == "__main__":
    setup()
    try:
        coalesce_bound()
        iris_sql()
        dialect()
    finally:
        teardown()
