"""Loopback-only inbound HTTP. All outgoing portal traffic stays inside Fetcher."""

from contextlib import nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import json
import secrets
import sys
import threading
import time

from .api import Actions
from .imports import unique
from .engine import Problem, Workspace, allowed_sites

ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/starter.js": ("starter.js", "text/javascript"),
          "/annual.js": ("annual.js", "text/javascript"),
          "/metadata.js": ("metadata.js", "text/javascript"),
          "/suitability.js": ("suitability.js", "text/javascript"),
          "/evidence.js": ("evidence.js", "text/javascript"),
          "/discovery.js": ("discovery.js", "text/javascript"),
          "/grading.js": ("grading.js", "text/javascript"),
          "/imports.js": ("imports.js", "text/javascript"),
          "/builder.js": ("builder.js", "text/javascript"),
          "/guidance.js": ("guidance.js", "text/javascript"),
          "/source.js": ("source.js", "text/javascript"),
          "/evaluations.js": ("evaluations.js", "text/javascript"),
          "/agents.js": ("agents.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
          "frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def log_message(self, *args):
        pass

    def valid_host(self):
        return self.headers.get_all("Host") == [self.server.authority]

    def send(self, value, status=200, mime="application/json"):
        body = value if isinstance(value, bytes) else json.dumps(value, allow_nan=False).encode()
        self.send_response(status)
        for k, v in (("Content-Type", mime + "; charset=utf-8"), ("Content-Length", str(len(body))),
                     ("Content-Security-Policy", POLICY), ("X-Content-Type-Options", "nosniff"),
                     ("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer"),
                     ("Cross-Origin-Resource-Policy", "same-origin"), ("Connection", "close")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.valid_host() or self.path not in ASSETS:
            return self.send({}, 404)
        filename, mime = ASSETS[self.path]
        self.send(files(__package__).joinpath(filename).read_bytes(), mime=mime)

    def do_POST(self):
        importing = self.path == "/api/import"
        if (not self.valid_host() or self.headers.get_all("Origin") != ["http://" + self.server.authority]
                or self.path not in ("/api", "/api/import") or self.headers.get_all("Content-Type") != ["application/json"]
                or "Transfer-Encoding" in self.headers or len(self.headers.get_all("Content-Length", [])) != 1):
            return self.send({}, 403)
        try:
            length = int(self.headers["Content-Length"])
            if importing and not self.server.authorized(self.headers.get_all("Authorization", [])):
                return self.send({}, 401)
            if not 0 < length <= (72 * 1024 if importing else 8192):
                return self.send({}, 413)
            payload = json.loads(self.rfile.read(length), object_pairs_hook=unique)
            if not isinstance(payload, dict):
                raise ValueError
            operation = payload.pop("action")
            if importing != (operation in ("previewImport", "checkImport", "stageGrading", "studyPlan", "sourceImpact", "metadataPlan", "summaryPlan")):
                raise ValueError
            if operation == "unlock":
                token = self.server.unlock(payload.get("code"))
                return self.send({"token": token} if token else {}, 200 if token else 403)
            if not self.server.authorized(self.headers.get_all("Authorization", [])):
                return self.send({}, 401)
            result = self.server.api.actions[operation](**payload)
            self.send(result)
        except Problem as exc:
            self.send({"error": str(exc)}, 400)
        except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
            self.send({"error": "Invalid request or incompatible saved check."}, 400)
        except Exception:
            self.send({"error": "Unable to complete this operation. Check local storage."}, 500)


class Server(ThreadingHTTPServer):
    # A cold page opens a burst of short connections for scripts and CSS.
    # Queue them even when the accept loop is briefly busy.
    request_queue_size = 32
    daemon_threads = False  # drain outstanding inbound requests before releasing the workspace lease

    def __init__(self, port=0, announce=None):
        super().__init__(("127.0.0.1", port), Handler)
        self.authority = "127.0.0.1:" + str(self.server_port)
        self.mutex = threading.Lock()
        self.sessions = {}
        self.announce = announce
        self.code = secrets.token_urlsafe(18)

    def handle_error(self, request, client_address):
        pass  # a broken connection never prints client-supplied text

    def unlock(self, code):
        with self.mutex:
            if not isinstance(code, str) or not secrets.compare_digest(self.code, code):
                return None
            self.code = secrets.token_urlsafe(18)
            if self.announce:
                self.announce(self.code)
            token = secrets.token_urlsafe(32)
            if len(self.sessions) >= 8:
                del self.sessions[next(iter(self.sessions))]
            self.sessions["Bearer " + token] = time.monotonic() + 3600
            return token

    def authorized(self, headers):
        with self.mutex:
            return len(headers) == 1 and self.sessions.get(headers[0], 0) > time.monotonic()


def serve(args):
    def announce(code):
        print("One-time workspace code (keep private):", code, flush=True)

    try:
        with Server(args.port, announce) as server:
            sites = allowed_sites(args.local, server.server_port)
            if args.agent_model and server.server_port == 1234:
                raise Problem("Use a separate workspace port for local models.")
            from . import local_mcp
            workspace = Workspace(args.workspace, sites, args.import_check, args.ca_file, models=args.agent_model,
                                  discovery_root=args.import_discovery, mcp=local_mcp.register(args, sites))
            try:
                server.api = Actions(workspace)
                control = nullcontext()
                if getattr(args, "attach_cli", False):
                    from .owner import listen
                    control = listen(server.api)
                with control:
                    print("Open http://" + server.authority + "/ · Ctrl+C stops the workspace")
                    announce(server.code)
                    server.serve_forever()
            finally:
                workspace.shutdown()
                server.server_close()
                workspace.close()
    except KeyboardInterrupt:
        return 0
    except Problem as exc:
        print("portalscope:", exc, file=sys.stderr)
        return 2
    except Exception:
        print("portalscope: check the local grants, private workspace, saved checks and loopback port.", file=sys.stderr)
        return 2
    return 0
