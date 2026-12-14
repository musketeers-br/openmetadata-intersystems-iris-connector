"""Demo only (spec 008): let the demo login read the compiled class dictionary, so VECTOR columns show as VECTOR.

    python demo/vector-grant.py    # run by `make demo-seed`, after the fixture loader

The connector reads VECTOR columns' element type and dimension from %Dictionary.CompiledProperty (ADR-0007), an
optional grant. The shared fixtures leave omd_reader without it on purpose, because the tests cover a login
without the grant; the demo gives it so that AI.Embedding shows its VECTOR type. Nothing else in the dictionary is
granted: the Test connection step GetClassDictionary (PropertyDefinition) still ends in a warning. The loader drops
and recreates omd_reader on every run, so this script runs after it each time.
"""

import os
import sys

import iris

GRANT = "GRANT SELECT ON %Dictionary.CompiledProperty TO omd_reader"


def main() -> int:
    conn = iris.connect(
        os.environ.get("IRIS_HOST", "127.0.0.1"),
        int(os.environ.get("IRIS_PORT", "11972")),
        "USER",
        os.environ.get("IRIS_ADMIN_USER", "_SYSTEM"),
        os.environ.get("IRIS_ADMIN_PASSWORD", "SYS"),
    )
    try:
        conn.cursor().execute(GRANT)
    finally:
        conn.close()
    print("demo only: omd_reader can read %Dictionary.CompiledProperty (VECTOR columns)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
