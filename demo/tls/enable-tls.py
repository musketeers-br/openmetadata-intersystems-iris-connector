"""Demo TLS (spec 008, T007): turn TLS required on the demo IRIS, or put it back.

    python demo/tls/enable-tls.py on    # TLS required; writes the CA to demo/tls/out/ca.pem
    python demo/tls/enable-tls.py off   # back to the image's settings

Runs with the plain venv of fixtures/iris/requirements.txt plus `cryptography`. It reuses the test
fixture's IrisTls (Native API in %SYS, no docker cp). Run it alone: IrisTls sets ISC_SSLconfigurations
for the whole process during each connect, so no connector connection may run in parallel.
Shortcut: certificates last DAYS days (default 30); rerun `on` to renew them.
"""

import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
TLS_PY = ROOT / "overlay/ingestion/tests/integration/iris/tls.py"


def main(argv: list[str]) -> int:
    if argv[1:] not in (["on"], ["off"]):
        print(__doc__, file=sys.stderr)
        return 2
    spec = importlib.util.spec_from_file_location("iris_tls", TLS_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # The connector runs inside the compose network and reaches the server as `iris`, so its certificate must name
    # that host too (the fixture covers only IRIS_HOST, localhost and 127.0.0.1). Shortcut: wrap the fixture's
    # issuer here instead of editing tls.py; a `hosts` parameter in IrisTls would replace this.
    issue = module._issue  # pylint: disable=protected-access

    def issue_with_demo_host(name, days, issuer=None, hosts=()):
        return issue(name, days, issuer, (*hosts, "iris") if name == "omd-test-server" else hosts)

    module._issue = issue_with_demo_host  # pylint: disable=protected-access
    tls = module.IrisTls(
        os.environ.get("IRIS_HOST", "127.0.0.1"),
        int(os.environ.get("IRIS_PORT", "11972")),
        os.environ.get("IRIS_ADMIN_USER", "_SYSTEM"),
        os.environ.get("IRIS_ADMIN_PASSWORD", "SYS"),
        valid_days=int(os.environ.get("DAYS", "30")),
    )
    if argv[1] == "on":
        tls.start(level=module.SSL_REQUIRED)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "ca.pem").write_text(tls.ca.certificate, encoding="utf-8")
        print(f"TLS required on the demo IRIS; CA at {OUT / 'ca.pem'}")
    else:
        # start() undoes what a killed session left (the server on our configuration), then stop() restores it.
        tls.start()
        tls.stop()
        print("TLS back to the image's settings")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
