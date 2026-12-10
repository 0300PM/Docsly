from __future__ import annotations

import json
import logging
import os
import select
import signal
import socket
import sys
import time
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

UPSTREAM = urlsplit(os.environ.get("UPSTREAM_URL", "http://api:8000"))
PORT = int(os.environ.get("PORT", "8080"))
HOST = os.environ.get("HOST", "0.0.0.0")
HEALTH_PATH = "/health"
INFO_PATH = "/"
UPSTREAM_HEALTH = os.environ.get("UPSTREAM_HEALTH_PATH", "/api/health/")
TIMEOUT = float(os.environ.get("UPSTREAM_TIMEOUT", "30"))
RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "600"))
HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
}
RETRYABLE = {502, 503, 504}
CLIENT_GONE = (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("gateway")

_buckets: dict[str, tuple[float, int]] = {}


def rate_limited(key: str) -> bool:
    now = time.monotonic()
    window, count = _buckets.get(key, (now, 0))
    if now - window > 60:
        _buckets[key] = (now, 1)
        return False
    if count >= RATE_LIMIT:
        return True
    _buckets[key] = (window, count + 1)
    return False


def upstream_healthy() -> tuple[bool, int]:
    connection = HTTPConnection(UPSTREAM.hostname, UPSTREAM.port or 80, timeout=4)
    try:
        connection.request("GET", UPSTREAM_HEALTH, headers={"accept": "application/json"})
        response = connection.getresponse()
        response.read()
        return response.status < 500, response.status
    except (OSError, HTTPException):
        return False, 503
    finally:
        connection.close()


class GatewayHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "DocslyGateway/1.0"

    def log_message(self, fmt: str, *args) -> None:
        log.info("%s %s", self.address_string(), fmt % args)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._cors()
        self.send_header("content-length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        if self.headers.get("upgrade", "").lower() == "websocket":
            self._tunnel()
            return
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    def _tunnel(self) -> None:
        self.close_connection = True
        try:
            upstream = socket.create_connection((UPSTREAM.hostname, UPSTREAM.port or 80), timeout=TIMEOUT)
        except OSError as exc:
            log.warning("websocket upstream unreachable: %s", exc)
            self._json(502, {"detail": "Backend nie odpowiada."})
            return

        upstream.settimeout(None)
        self.connection.settimeout(None)
        client = self.connection
        lines = [f"{self.command} {UPSTREAM.path}{self.path} HTTP/1.1", f"host: {self.headers.get('host', UPSTREAM.netloc)}"]
        lines.extend(f"{key}: {value}" for key, value in self.headers.items() if key.lower() != "host")
        try:
            upstream.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("latin-1"))
        except OSError:
            upstream.close()
            return

        sockets = [client, upstream]
        try:
            while True:
                readable, _, failed = select.select(sockets, [], sockets, 300)
                if failed or not readable:
                    break
                for source in readable:
                    data = source.recv(65536)
                    if not data:
                        raise ConnectionResetError
                    (upstream if source is client else client).sendall(data)
        except (OSError, ValueError):
            pass
        finally:
            upstream.close()

    def _cors(self) -> None:
        origin = self.headers.get("origin", "*")
        self.send_header("access-control-allow-origin", origin)
        self.send_header("access-control-allow-headers", "authorization,content-type,x-requested-with")
        self.send_header("access-control-allow-methods", "GET,POST,PATCH,PUT,DELETE,OPTIONS")
        self.send_header("access-control-max-age", "600")
        self.send_header("vary", "origin")

    def _write(self, payload: bytes) -> bool:
        try:
            self.wfile.write(payload)
            return True
        except CLIENT_GONE:
            log.info("client closed connection early: %s", self.path)
            self.close_connection = True
            return False

    def _handle(self, method: str) -> None:
        if self.path == HEALTH_PATH:
            healthy, status = upstream_healthy()
            payload = json.dumps({"gateway": "ok", "upstream": healthy, "upstreamStatus": status}).encode()
            self.send_response(200 if healthy else 503)
            self._cors()
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(payload)))
            self.send_header("cache-control", "no-store")
            self.end_headers()
            self._write(payload)
            return

        if self.path in (INFO_PATH, "/info") and method == "GET":
            self._json(
                200,
                {
                    "gateway": "ok",
                    "upstream": UPSTREAM.geturl(),
                    "endpoints": {
                        "health": HEALTH_PATH,
                        "api": "/api/",
                        "websocket": "/ws/presence/?token=<jwt>",
                    },
                },
            )
            return

        client = self.headers.get("x-forwarded-for") or self.client_address[0]
        if rate_limited(client):
            self._json(429, {"detail": "Zbyt wiele żądań. Spróbuj za chwilę."})
            return

        body = b""
        length = int(self.headers.get("content-length") or 0)
        if length:
            body = self.rfile.read(length)

        headers = {key: value for key, value in self.headers.items() if key.lower() not in HOP_BY_HOP}
        headers["x-forwarded-for"] = client
        headers["x-forwarded-proto"] = "https" if self.headers.get("x-forwarded-proto") == "https" else "http"
        headers.setdefault("accept-encoding", "identity")

        try:
            status, response_headers, payload = self._forward(method, headers, body)
        except (OSError, HTTPException) as exc:
            log.warning("upstream error: %s", exc)
            self._json(502, {"detail": "Backend nie odpowiada."})
            return

        self.send_response(status)
        self._cors()
        for key, value in response_headers:
            if key.lower() not in HOP_BY_HOP and key.lower() != "content-length":
                self.send_header(key, value)
        self.send_header("content-length", str(len(payload)))
        self.end_headers()
        if method != "HEAD":
            self._write(payload)

    def _forward(self, method: str, headers: dict, body: bytes) -> tuple[int, list, bytes]:
        attempts = 2
        for attempt in range(attempts):
            connection = HTTPConnection(UPSTREAM.hostname, UPSTREAM.port or 80, timeout=TIMEOUT)
            try:
                connection.request(method, f"{UPSTREAM.path}{self.path}", body=body or None, headers=headers)
                response = connection.getresponse()
                payload = response.read()
                if response.status in RETRYABLE and attempt + 1 < attempts:
                    time.sleep(0.15)
                    continue
                return response.status, response.getheaders(), payload
            finally:
                connection.close()
        raise HTTPException("upstream retries exhausted")

    def _json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._cors()
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self._write(raw)


class GatewayServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, CLIENT_GONE):
            log.info("client %s disconnected", client_address[0])
            return
        log.exception("unhandled error for %s", client_address[0])


def main() -> None:
    server = GatewayServer((HOST, PORT), GatewayHandler)
    signal.signal(signal.SIGTERM, lambda *_: server.shutdown())
    log.info("gateway listening on %s:%s → %s", HOST, PORT, UPSTREAM.geturl())
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
