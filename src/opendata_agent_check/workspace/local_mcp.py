"""Owner-only local MCP registration. Never accept a launcher from a study or browser."""
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat

from .. import mcpbroker, mcpstdio, netpolicy
from ..fetcher import Fetcher, McpLimits
from ..tasks import questions, solver
from .engine import Problem, read_file


def options(parser):
    parser.add_argument("--dkan-mcp", metavar="ORIGIN", help="enable the registered loopback DKAN site's /mcp")
    parser.add_argument("--ckan-mcp", metavar="ORIGIN", help="enable a registered loopback CKAN site over stdio")
    parser.add_argument("--ckan-mcp-entry", metavar="FILE", help="trusted absolute @aborruso/ckan-mcp-server/dist/index.js")


def _fingerprint(file):
    with open(file, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _command(origin, entry, ca, version):
    script = Path(entry)
    if not script.is_absolute():
        raise ValueError
    script = script.resolve(strict=True)
    root = script.parent.parent
    node = Path(shutil.which("node") or "").resolve(strict=True)
    if (script != root/"dist"/"index.js" or node.name != "node" or not script.is_file()
            or any(p.stat().st_mode & 0o022 or p.stat().st_uid not in (0, os.getuid())
                   for p in (node, script, script.parent, root))):
        raise ValueError
    package = json.loads(read_file(root, "package.json", 65536))
    if package.get("name") != "@aborruso/ckan-mcp-server" or package.get("version") != version:
        raise ValueError
    env = {}
    if ca:
        env["NODE_EXTRA_CA_CERTS"] = str(Path(ca).resolve(strict=True))
    command = mcpstdio.command(str(node), ["--dns-result-order=ipv4first", str(script)], tuple(env), environ=env)
    # These two fixed policy values are the already public portal host. Keep the CA path
    # in 'passed' for redaction. Redacting the host itself would disable native fetch.
    return replace(command, cwd="/", env=dict(command.env, CKAN_PRIVATE_HOSTS=origin.host,
                                               CKAN_ALLOWED_DOMAINS=origin.host))


@dataclass(frozen=True)
class Connection:
    platform: str
    origin: str
    profile: mcpbroker.Profile
    command: mcpstdio.Command | None
    identity: str

    def describe(self):
        return dict(origin=self.origin, platform=self.platform, profile=self.profile.name,
                    version=self.profile.version, transport="stdio" if self.command else "HTTP",
                    operations=sorted(self.profile.provides), binding=self.identity,
                    callsPerTrial=solver.Limits().tool_calls, extraRequests=EXTRA_REQUESTS)

    def verify(self):
        if self.command:
            try:
                if _identity(self.origin, self.profile, self.command) == self.identity:
                    return
            except (OSError, ValueError):
                pass
            raise Problem("The registered CKAN program changed. Review it before restarting the workspace.")


def _package_hash(script):
    """Pin the owner's installed npm tree, including hoisted dependencies."""
    root = script.parent.parent.parent.parent
    if root.name != "node_modules" or script != root/"@aborruso"/"ckan-mcp-server"/"dist"/"index.js":
        raise ValueError
    digest = hashlib.sha256()
    remaining = 128 * 1024 * 1024
    pending = [root]
    count = 0
    while pending:
        path = pending.pop()
        info = path.lstat()
        count += 1
        if count > 20000 or info.st_uid not in (0, os.getuid()) or info.st_mode & 0o022:
            raise ValueError
        if stat.S_ISDIR(info.st_mode):
            # No npm executables are used. .bin usually contains symlinks.
            pending.extend(sorted(p for p in path.iterdir() if p.name != ".bin"))
        elif stat.S_ISREG(info.st_mode) and info.st_size <= remaining:
            remaining -= info.st_size
            digest.update(os.fsencode(path.relative_to(root)) + b"\0")
            digest.update(_fingerprint(path).encode())
        else:
            raise ValueError
    return digest.hexdigest()


def _identity(origin, profile, command):
    parts = [origin, profile.sha256]
    if command:
        parts.extend((_fingerprint(command.argv[0]), _package_hash(Path(command.argv[-1]))))
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def register(args, sites):
    grants = {}
    entry = args.ckan_mcp_entry
    if (args.ckan_mcp is None) != (entry is None):
        raise Problem("Use --ckan-mcp and --ckan-mcp-entry together.")
    for platform, value, name in (("dkan", args.dkan_mcp, "dkan_mcp_server"),
                                  ("ckan", args.ckan_mcp, "ckan-mcp-server")):
        if value is None:
            continue
        try:
            origin = netpolicy.parse_origin(value)
            if (sites.get(origin) != "127.0.0.1" or str(origin) in grants
                    or sum(netpolicy.parse_origin(x.partition("=")[0]) == origin for x in args.local) != 1
                    or platform == "ckan" and origin.host not in ("127.0.0.1", "localhost")):
                raise Problem("Register each MCP origin once with --local pinned to 127.0.0.1. CKAN requires localhost or 127.0.0.1.")
            profile = mcpbroker.Profile.load(mcpbroker.shipped(name))
            command = _command(origin, entry, args.ca_file, profile.version) if platform == "ckan" else None
            grants[str(origin)] = Connection(platform, str(origin), profile, command, _identity(str(origin), profile, command))
        except Problem:
            raise
        except (OSError, ValueError, RuntimeError, AttributeError, mcpstdio.CommandError, mcpbroker.ProfileError):
            raise Problem("Check the local MCP origin, installed profile and trusted CKAN package version and permissions.") from None
    return grants


EXTRA_REQUESTS = 12  # negotiation, list pages, teardown and server messages


def limits(count, attempts):
    calls = count * attempts * solver.Limits().tool_calls
    return dict(calls=calls, requests=calls+EXTRA_REQUESTS)


def review(w, url, portal, chosen, attempts):
    origin, path = netpolicy.portal_url(url)
    grant = w.mcp.get(str(origin))
    if (not grant or w.sites.get(origin) != "127.0.0.1" or path != "/" or portal.get("base_path")
            or portal["platform"] != grant.platform):
        raise Problem("Enable the matching local MCP profile for this portal root on the workspace owner.")
    if any(q.template == questions.HAND for q in chosen):
        raise Problem("Select generated questions for local MCP trials.")
    grant.verify()
    return dict(grant.describe(), **limits(len(chosen), attempts))


class _GuardedChannel:
    """Stop before a new protocol message. Preserve one bounded session cleanup."""

    def __init__(self, channel, job, grant):
        self.channel, self.job, self.grant = channel, job, grant

    def __getattr__(self, name):
        return getattr(self.channel, name)

    def post(self, *args, **kwargs):
        self.job.check()
        if self.grant:
            self.grant.verify()
            self.grant = None
            self.job.check()
        return self.channel.post(*args, **kwargs)

    def end(self, *args, **kwargs):
        self.job.ending_session = True
        try:
            return self.channel.end(*args, **kwargs)
        finally:
            self.job.ending_session = False


class TrialFetcher(Fetcher):
    def __init__(self, job, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.job = job

    def mcp_channel(self):
        grant = self.job.w.mcp[str(self.origin)]
        return _GuardedChannel(super().mcp_channel(), self.job, grant)


def transport(w, settings):
    if "mcp" not in settings.get("conditions", []):
        return {}
    origin = netpolicy.portal_url(settings["url"])[0]
    grant = w.mcp.get(str(origin))
    caps = limits(len(settings["selected"]), settings["attempts"])
    if (not grant or w.sites.get(origin) != "127.0.0.1"
            or settings["mcp"] != dict(grant.describe(), **caps)):
        raise Problem("MCP registration changed. Review trial settings.")
    grant.verify()
    requests = caps["requests"]
    return dict(mcp_endpoint=None if grant.command else grant.origin+"/mcp", mcp_command=grant.command,
                mcp_profile=grant.profile, mcp_max_calls=caps["calls"],
                mcp_limits=McpLimits(max_requests=requests, max_connects=requests*2,
                                     max_messages=requests*4, session_seconds=settings["seconds"]))
