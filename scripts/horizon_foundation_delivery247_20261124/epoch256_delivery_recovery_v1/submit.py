"""Single private operator pipe. No credential-bearing command or file."""
from __future__ import annotations
import json
import os
import re
import resource
import subprocess
import sys
from pathlib import Path

V = Path("/var/lib/jetstreamer")
STEM = "horizon256-delivery-recovery-dec13-v1"
NATIVE = V / f"{STEM}-native"
ACTOR = NATIVE / "output/horizon-native262-foundation-roster"
RELEASE = NATIVE / "native-roster-release.json"
FLEET = V / f"{STEM}-fleet/accepted-build.json"
PREPARATION = "e77db51ce60b122fb62e1c7741ecd2cb01157b25efc29742dd94d25feb5358ac"
HANDOFF = "ad61591d1780379956da3e696801c7ecb2dbeec8e49f016f3d29c1d6cc73bf9b"
BUCKET = "solana-archive-with-accounts-data"
KEYS = ("HORIZON_S3_ENDPOINT", "HORIZON_ACCESS_KEY_ID", "HORIZON_SECRET_ACCESS_KEY")
OPERATIONS = {"launch":"--delivery256-recovery-launch", "abort-own":"--delivery256-recovery-abort-own"}

def encode(settings):
    endpoint, access, secret = (settings[name] for name in KEYS)
    if not re.fullmatch(r"https://[0-9a-f]{32}\.r2\.cloudflarestorage\.com(?:/|/"+BUCKET+r")?", endpoint):
        raise ValueError("unapproved endpoint")
    if not all(re.fullmatch(r"[!-~]+", value) for value in (access, secret)):
        raise ValueError("unapproved credential shape")
    root = endpoint.removesuffix("/").removesuffix("/"+BUCKET)
    wire = json.dumps([root+"/"+BUCKET, access, secret], separators=(",",":")).encode("ascii")
    if len(wire) > 4096:
        raise ValueError("oversized input")
    return wire

def command(op, release, fleet, handoff, helper):
    for h in (release, fleet, handoff, helper):
        if not re.fullmatch(r"[0-9a-f]{64}", h) or h == "0"*64:
            raise ValueError("expected approved SHA256 bindings")
    if handoff != HANDOFF:
        raise ValueError("unexpected E256 local handoff")
    return ["/usr/bin/sudo", "-n", "--preserve-env=SSH_AUTH_SOCK", "--", str(ACTOR),
            OPERATIONS[op], str(RELEASE), release, str(FLEET), fleet, PREPARATION, handoff, helper]

def send(args, settings, run):
    cmd = command(*args)
    auth = settings["SSH_AUTH_SOCK"]
    if not re.fullmatch(r"/[A-Za-z0-9/@_.+-]{1,106}", auth):
        raise ValueError("invalid agent")
    # The dispatcher revalidates both socket custody and Git authorization.
    # Retain no inherited S3, SDK, pager, tracing or loader environment in sudo.
    environment = {"PATH":"/usr/bin:/bin", "SSH_AUTH_SOCK":auth}
    return run(cmd, input=encode(settings), env=environment, close_fds=True, check=False).returncode

if __name__ == "__main__":
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0,0))
        status = send(sys.argv[1:], os.environ, subprocess.run)
    except Exception:
        print("E256 dispatcher input or execution failed", file=sys.stderr)
        status = 1
    sys.exit(status)
