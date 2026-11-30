"""Take the first complete epoch 271 extraction quote after source custody."""

import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path


BASE = Path("/var/lib/jetstreamer")
CUSTODY = BASE / "horizon271-v1814-tail-runtime-v2/extraction-source-frozen.json"
RELEASE = BASE / "horizon271-extraction-roster-v2"


def sealed_bytes(path):
    info = path.lstat()
    assert path.resolve() == path and info.st_uid == 0 and info.st_nlink == 1
    assert stat.S_ISREG(info.st_mode) and not info.st_mode & 0o222
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as file:
        start = os.fstat(file.fileno())
        assert os.path.samestat(info, start) and start.st_ctime_ns == info.st_ctime_ns
        raw = file.read()
    after = path.lstat()
    assert os.path.samestat(after, info) and after.st_ctime_ns == info.st_ctime_ns
    return raw


def run(invocation, release_sha256):
    assert re.fullmatch("[0-9a-f]{32}", invocation)
    accepted = sealed_bytes(RELEASE / "acceptance.json")
    assert hashlib.sha256(accepted).hexdigest() == release_sha256
    assets = json.loads(accepted)
    assert assets["schema"] == "foundation-epoch271-extraction-roster-release-v2"
    assert assets["unit"] == "foundation-271-extraction-quote-v1.service"
    assert assets["extraction_admitted"] is False and assets["publication_authorized"] is False
    binary = RELEASE / "horizon-native262-foundation-roster"
    assert str(binary) == assets["image"]["path"]
    assert hashlib.sha256(sealed_bytes(binary)).hexdigest() == assets["image"]["sha256"]
    scope = json.loads(sealed_bytes(CUSTODY))
    assert scope["schema"] == "foundation-epoch271-extraction-source-frozen-v1"
    assert scope["epoch"] == 271 and scope["extraction_admitted"] is False
    assert scope["publication_authorized"] is False
    output = BASE / f"horizon262-foundation-roster-extraction271-event-{invocation}"
    # Exec keeps the systemd MainPID and invocation bound to the native quote.
    os.execv(binary, [binary, output, "--extraction271-event"])


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    _, release_sha256 = sys.argv
    run(os.environ["INVOCATION_ID"], release_sha256)
