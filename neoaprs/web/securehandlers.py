"""The CA certificate download: `GET /neoaprs-ca.crt` serves the public CA certificate (DER) on both ports."""

from typing import Protocol

import tornado.web

from .pagefiles import HostGate, SecurityHeaders, refuse_foreign_host

CA_PATH = "/neoaprs-ca.crt"
CA_FILE_NAME = "NeoAPRS-CA.crt"


class SecureServer(HostGate, Protocol):
    @property
    def secure_ca(self) -> bytes | None: ...


class CaCertificate(SecurityHeaders):
    """The public CA certificate; 404 while the secure connection is off."""

    def initialize(self, server: SecureServer) -> None:
        self.server = server

    def prepare(self) -> None:
        refuse_foreign_host(self, self.server)

    def get(self) -> None:
        der = self.server.secure_ca
        if der is None:
            raise tornado.web.HTTPError(
                404, reason="Not Found: network access is off, turn it on in Settings, Web page"
            )
        self.set_header("Content-Type", "application/x-x509-ca-cert")
        self.set_header("Content-Disposition", f'attachment; filename="{CA_FILE_NAME}"')
        self.set_header("Cache-Control", "no-cache")
        self.finish(der)

    head = get
