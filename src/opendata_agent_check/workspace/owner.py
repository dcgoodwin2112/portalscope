"""Opt-in same-user control for a workspace that already holds the exclusive lease."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import socketserver
import stat
import re
import struct
import sys
import threading

from .engine import Problem
from . import terminal

ALLOWED = frozenset(("suitability", "regression", "impact", "metadata-plan", "summary-plan", "find-source", "capabilities", "list", "show", "compare", "export", "plan", "run", "scan", "questions",
                     "trials", "discover", "procurement", "report", "stop", "watch", "repeat", "build", "import", "grade",
                     "review", "claims", "guidance", "grant-case", "optimize", "payments", "compare-three", "configure",
                     "edit", "saved-report", "save-evaluation", "plan-comparison", "planned-decision", "evaluations", "evaluate", "rebaseline", "retire-evaluation",
                     "profiles", "save-profile", "delete-profile", "intervention", "decision", "variation", "performance"))


def peer(sock):
    if sys.platform == "darwin":
        import ctypes
        uid, gid = ctypes.c_uint(), ctypes.c_uint()
        if ctypes.CDLL(None).getpeereid(sock.fileno(), ctypes.byref(uid), ctypes.byref(gid)):
            raise Problem("Could not verify the local peer.")
        return uid.value
    if hasattr(socket, "SO_PEERCRED"):
        return struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
    raise Problem("Local attachment requires peer credentials.")


def location(root):
    root = Path(root).expanduser()
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise Problem("A private workspace owned by this user is required.")
    path = root.resolve()/".control"
    if len(os.fsencode(path)) >= (104 if sys.platform == "darwin" else 108):
        raise Problem("Workspace path too long for local attachment. Use a shorter private directory.")
    try:
        old = path.lstat()
    except FileNotFoundError:
        pass
    else:
        if not stat.S_ISSOCK(old.st_mode) or old.st_uid != os.getuid() or old.st_mode & 0o077:
            raise Problem("Unsafe control socket.")
    return path, [info.st_dev, info.st_ino]


def send(stream, **item):
    stream.write(json.dumps(item, allow_nan=False).encode()+b"\n")
    stream.flush()


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(10)
        if peer(self.request) != os.getuid():
            return
        try:
            packet = terminal.load(self.rfile.readline(512*1024))
            if packet["protocol"] != terminal.PROTOCOL or packet["workspace"] != self.server.identity:
                raise Problem("Incompatible workspace owner.")
            argv = packet["argv"]
            if (not isinstance(argv, list) or len(argv) > 256 or
                    any(type(x) is not str or x in ("--help", "-h") for x in argv)):
                raise Problem("Invalid command.")
            a = terminal.options(argv)
            if (a.op not in ALLOWED or not a.attach or a.local or a.agent_model or a.ca_file or
                    a.dkan_mcp is not None or a.ckan_mcp is not None or a.ckan_mcp_entry is not None or
                    a.import_check or a.import_discovery or a.dry_run and a.op not in (*terminal.LAUNCH, "rebaseline", "repeat", "run", "plan", "evaluate")):
                raise Problem("Set grants and imports on the owner. This operation may require exclusive access.")
            a.request_id = packet["request_id"]
            if not re.fullmatch("[0-9a-f]{32}", a.request_id):
                raise Problem("Invalid request ID.")
            a.data = packet.get("data")
            if a.data is not None and (not isinstance(a.data, str) or len(a.data.encode()) > 65536):
                raise Problem("Invalid input.")
            def progress(item):
                send(self.wfile, progress=item)
            result = terminal.execute(self.server.api, a, progress)
            send(self.wfile, result=result)
        except Problem as e:
            send(self.wfile, error=str(e))
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
            send(self.wfile, error="Invalid local command.")


class Owner(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        # A disconnected watcher cannot end a job or disclose a traceback.
        pass


@contextmanager
def listen(api):
    path, identity = location(api.w.root)
    # The workspace lease rules out another owner. Reject non-sockets above.
    path.unlink(missing_ok=True)
    mask = os.umask(0o177)
    try:
        listener = Owner(str(path), Handler)
    finally:
        os.umask(mask)
    with listener as server:
        os.chmod(path, 0o600)
        api.attach_cli = True
        server.identity, server.api = identity, api
        thread = threading.Thread(target=server.serve_forever, args=(.1,), daemon=True)
        thread.start()
        try:
            yield
        finally:
            api.attach_cli = False
            server.shutdown()
            thread.join()
            path.unlink(missing_ok=True)


def connect(a, argv, emit):
    path, identity = location(a.workspace)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(5)
        try:
            sock.connect(str(path))
        except (FileNotFoundError, ConnectionRefusedError):
            raise Problem("No attachable owner. Start workspace worker or serve --attach-cli.") from None
        if peer(sock) != os.getuid():
            raise Problem("Unexpected workspace owner.")
        sock.settimeout(None)
        with sock.makefile("rwb") as stream:
            send(stream, protocol=terminal.PROTOCOL, workspace=identity, request_id=a.request_id,
                 argv=argv, data=getattr(a, "data", None))
            while True:
                line = stream.readline(32*1024*1024)
                if not line:
                    raise Problem("Owner disconnected. Reconnect with the run ID or original request ID.")
                message = terminal.load(line)
                if "error" in message:
                    raise Problem(message["error"])
                if "result" in message:
                    return message["result"]
                emit(message["progress"])
