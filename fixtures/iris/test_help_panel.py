"""Offline check (spec 008, FR-003): every field of the IRIS connection form has a help section in Iris.md,
and every section belongs to a field. A form field is a property of irisConnection.json, with sslConfig and
authType expanded into the fields the UI renders for them and the non-form properties dropped."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = (
    ROOT / "overlay/openmetadata-spec/src/main/resources/json/schema/entity/services/connections/database"
    "/irisConnection.json"
)
HELP = ROOT / "overlay/openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md"

# What the UI renders for the two composite properties (shortcut: hard-coded, as the UI reads them from
# verifySSLConfig.json and basicAuth.json; upgrade when a second auth type or SSL mode is added).
EXPANDED = {
    "sslConfig": ["caCertificate", "sslCertificate", "sslKey"],
    "authType": ["authType", "password"],
}
NOT_FORM = re.compile(r"^(type|supports.*)$")


def form_fields(schema_path: Path) -> set[str]:
    names = json.loads(schema_path.read_text())["properties"]
    fields: set[str] = set()
    for name in names:
        if NOT_FORM.match(name):
            continue
        fields.update(EXPANDED.get(name, [name]))
    return fields


def sections(md_path: Path) -> set[str]:
    return set(re.findall(r'\$\(id="([^"]+)"\)', md_path.read_text()))


def problems(schema_path: Path, md_path: Path) -> list[str]:
    if not md_path.is_file():
        return [f"no help file: {md_path}"]
    fields, found = form_fields(schema_path), sections(md_path)
    return [f"field without a help section: {f}" for f in sorted(fields - found)] + [
        f"help section without a field: {s}" for s in sorted(found - fields)
    ]


def test_every_field_has_a_help_section_and_no_orphan():
    assert problems(SCHEMA, HELP) == []


def test_the_check_names_missing_and_orphan_sections(tmp_path):
    schema = tmp_path / "s.json"
    schema.write_text(json.dumps({"properties": {"type": {}, "supportsX": {}, "hostPort": {}, "username": {}}}))
    md = tmp_path / "h.md"
    md.write_text('$$section\n### Host $(id="hostPort")\n$$\n$$section\n### Old $(id="gone")\n$$\n')
    assert problems(schema, md) == [
        "field without a help section: username",
        "help section without a field: gone",
    ]
    assert problems(schema, tmp_path / "none.md") == [f"no help file: {tmp_path / 'none.md'}"]
