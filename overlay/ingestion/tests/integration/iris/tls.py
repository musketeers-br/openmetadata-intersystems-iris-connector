#  Copyright 2025 OpenMetadata
#  Licensed under the Collate Community License, Version 1.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  https://github.com/open-metadata/OpenMetadata/blob/main/ingestion/LICENSE
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
"""
TLS on the cell's IRIS, for the `iris_tls` fixture (contracts/test-interface.md).

Each session generates its own certificates:
- a CA;
- a server certificate for the cell's host;
- a client certificate;
- a second CA that signed nothing on the server.

The administrator works in %SYS through the driver's Native API, so no Docker access is needed. It:
- writes the server files into the instance;
- turns TLS on, as **optional**, on the default superserver, so every other test keeps connecting
  without TLS.

`stop()` puts back the superserver's previous TLS settings and deletes the SSL configuration and the
files. `start()` first removes what a killed session may have left. If `start()` fails before it
records the previous settings, `stop()` does nothing, and the next session fixes what a killed session
left.

The fixture is session-scoped, and pytest-xdist gives each worker its own session. Under xdist, run with
`--dist loadgroup`: the root integration conftest puts every test in `tests/integration/iris/` in
`xdist_group("iris_suite")`, so they all run on one worker and only one `start()` runs.
"""

import datetime
import ipaddress
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

import iris
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

CONFIG_NAME = "OMDTestTLS"
DIRECTORY_NAME = "omd-test-tls"
# Security.Servers.SSLSupportLevel: 0 off, 1 optional, 2 required.
SSL_OPTIONAL = 1
# Security.SSLConfigs.VerifyPeer for a server: 0 none, 1 request, 3 require a client certificate.
VERIFY_NONE = 0
VERIFY_REQUIRE_CLIENT = 3


@dataclass(frozen=True)
class KeyPair:
    certificate: str
    key: str = ""


def _name(common_name: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])


def _san(host: str) -> x509.GeneralName:
    try:
        return x509.IPAddress(ipaddress.ip_address(host))
    except ValueError:
        return x509.DNSName(host)


def _issue(common_name: str, issuer: tuple | None = None, hosts: tuple[str, ...] = ()) -> tuple:
    """A certificate and its key: a self-signed CA without `issuer`, else a leaf signed by it."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.datetime.now(datetime.timezone.utc)
    issuer_certificate, issuer_key = issuer or (None, key)
    builder = (
        x509.CertificateBuilder()
        .subject_name(_name(common_name))
        .issuer_name(issuer_certificate.subject if issuer_certificate else _name(common_name))
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(hours=1))
        .not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=issuer is None, path_length=None), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer_key.public_key()), critical=False)
    )
    if hosts:
        builder = builder.add_extension(
            x509.SubjectAlternativeName([_san(host) for host in dict.fromkeys(hosts)]), critical=False
        )
    return builder.sign(issuer_key, hashes.SHA256()), key


def _pem(certificate, key=None) -> KeyPair:
    key_pem = ""
    if key is not None:
        key_pem = key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()
        ).decode()
    return KeyPair(certificate.public_bytes(serialization.Encoding.PEM).decode(), key_pem)


class IrisTls:
    """Optional TLS on the cell's default superserver, with this session's certificates.

    Tests use `ca`, `other_ca` and `client` (PEM text), and the two context managers to switch the
    server for one block.
    """

    def __init__(self, host: str, port: int, admin_user: str, admin_password: str):
        self.host = host
        ca = _issue("omd-test-ca")
        self.ca = _pem(*ca)
        self.other_ca = _pem(*_issue("omd-test-other-ca"))
        self.client = _pem(*_issue("omd-test-client", ca))
        self._server = _pem(*_issue("omd-test-server", ca, (host, "localhost", "127.0.0.1")))
        self._wrong_host = _pem(*_issue("omd-test-wrong-host", ca, ("wronghost.invalid",)))
        self._login = (host, port, "%SYS", admin_user, admin_password)
        self._connection = None
        self._native = None
        self._files: dict[str, str] = {}
        self._previous: tuple[str, int] | None = None

    @contextmanager
    def _admin(self) -> Iterator[None]:
        """A fresh administrator connection to %SYS for one operation.

        A connection kept open across a change of the superserver's TLS settings stopped answering
        (timeout at teardown), so none is kept between operations.
        """
        self._connection = iris.connect(*self._login, sharedmemory=False)
        self._native = iris.createIRIS(self._connection)
        try:
            yield
        finally:
            self._connection.close()
            self._connection = self._native = None

    @property
    def _directory(self) -> str:
        manager = self._native.classMethodString("%File", "ManagerDirectory")
        return self._native.classMethodString("%File", "SubDirectoryName", manager, DIRECTORY_NAME)

    # --- lifecycle

    def start(self) -> None:
        with self._admin():
            self._start()

    def _start(self) -> None:
        server_id, ssl_config, level = self._default_server()
        if ssl_config == CONFIG_NAME:
            # A killed session left the server on our configuration: back to the image default, no TLS.
            ssl_config, level = "", 0
            self._set_server(server_id, ssl_config, level)
        self._previous = (ssl_config, level)
        self._remove_configuration()
        self._native.classMethodValue("%File", "CreateDirectoryChain", self._directory)
        files = self._files
        for name, pem in (
            ("ca.pem", self.ca.certificate),
            ("server.pem", self._server.certificate),
            ("server.key", self._server.key),
            ("wrong-host.pem", self._wrong_host.certificate),
            ("wrong-host.key", self._wrong_host.key),
        ):
            files[name] = self._write(name, pem)
        config = self._native.classMethodObject("Security.SSLConfigs", "%New")
        for prop, value in (
            ("Name", CONFIG_NAME),
            ("Description", "Integration tests (iris_tls); removed at session end"),
            ("Type", 1),
            ("Enabled", 1),
            ("VerifyPeer", VERIFY_NONE),
            ("CAFile", files["ca.pem"]),
            ("CertificateFile", files["server.pem"]),
            ("PrivateKeyFile", files["server.key"]),
        ):
            config.set(prop, value)
        self._check(config.invoke("%Save"), "create the SSL configuration")
        self._set_server(server_id, CONFIG_NAME, SSL_OPTIONAL)

    def stop(self) -> None:
        """Undo what `start()` did.

        If `start()` failed before it recorded the previous settings, this session changed nothing, so
        there is nothing to undo. A server that a killed session left on `OMDTestTLS` stays that way, and
        the next session's `start()` fixes it. Deleting the configuration here would leave the server
        pointing at a configuration that no longer exists.
        """
        if self._previous is None:
            return
        with self._admin():
            server_id, ssl_config, _ = self._default_server()
            if ssl_config == CONFIG_NAME:
                self._set_server(server_id, *self._previous)
            self._remove_configuration()

    # --- switches for one test

    @contextmanager
    def client_certificate_required(self) -> Iterator[None]:
        """The server asks for a client certificate signed by `ca` (mutual TLS)."""
        self._modify_configuration(VerifyPeer=VERIFY_REQUIRE_CLIENT)
        try:
            yield
        finally:
            self._modify_configuration(VerifyPeer=VERIFY_NONE)

    @contextmanager
    def certificate_for_another_host(self) -> Iterator[None]:
        """The server presents a certificate signed by `ca`, but for `wronghost.invalid`."""
        self._modify_configuration(
            CertificateFile=self._files["wrong-host.pem"], PrivateKeyFile=self._files["wrong-host.key"]
        )
        try:
            yield
        finally:
            self._modify_configuration(
                CertificateFile=self._files["server.pem"], PrivateKeyFile=self._files["server.key"]
            )

    # --- helpers

    def _check(self, status, what: str) -> None:
        if str(status) != "1":
            text = self._native.classMethodString("%SYSTEM.Status", "GetErrorText", status)
            raise RuntimeError(f"iris_tls: could not {what}: {text}")

    def _default_server(self) -> tuple[str, str, int]:
        cursor = self._connection.cursor()
        cursor.execute("SELECT ID, SSLConfig, SSLSupportLevel, SystemDefault FROM Security.Servers")
        # SystemDefault arrives in display format over xDBC ('Yes'), not as 1.
        rows = [row for row in cursor.fetchall() if str(row[3]) in ("Yes", "1", "True")]
        if len(rows) != 1:
            raise RuntimeError(f"iris_tls: expected one default superserver in Security.Servers, found {len(rows)}")
        server_id, ssl_config, level, _ = rows[0]
        return str(server_id), ssl_config or "", int(level or 0)

    def _set_server(self, server_id: str, ssl_config: str, level: int) -> None:
        server = self._native.classMethodObject("Security.Servers", "%OpenId", server_id)
        server.set("SSLConfig", ssl_config)
        server.set("SSLSupportLevel", level)
        self._check(server.invoke("%Save"), f"set TLS on the superserver {server_id}")

    def _modify_configuration(self, **values) -> None:
        with self._admin():
            config = self._native.classMethodObject("Security.SSLConfigs", "%OpenId", CONFIG_NAME)
            for prop, value in values.items():
                config.set(prop, value)
            self._check(config.invoke("%Save"), "change the SSL configuration")

    def _write(self, name: str, content: str) -> str:
        path = self._native.classMethodString("%File", "NormalizeFilename", name, self._directory)
        stream = self._native.classMethodObject("%Stream.FileCharacter", "%New")
        self._check(stream.invoke("LinkToFile", path), f"open {path}")
        self._check(stream.invoke("Write", content), f"write {path}")
        self._check(stream.invoke("%Save"), f"save {path}")
        return path

    def _remove_configuration(self) -> None:
        if self._native.classMethodBoolean("Security.SSLConfigs", "Exists", CONFIG_NAME):
            self._check(
                self._native.classMethodValue("Security.SSLConfigs", "Delete", CONFIG_NAME),
                "delete the SSL configuration",
            )
        self._native.classMethodValue("%File", "RemoveDirectoryTree", self._directory)
