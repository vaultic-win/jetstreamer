"""Take the first complete epoch 271 extraction quote after source custody."""

import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path


BASE = Path("/var/lib/jetstreamer")
CUSTODY = BASE / "horizon271-v1814-tail-runtime-v2/extraction-source-frozen.json"
RELEASE = BASE / "horizon271-extraction-roster-v1"
RELEASE_SHA256 = "3368b94f66d50fb59696ba090cd3218622d9f6dd7049c8155f3ce8e193a7aa78"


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


def run(invocation):
    assert re.fullmatch("[0-9a-f]{32}", invocation)
    accepted = sealed_bytes(RELEASE / "acceptance.json")
    assert hashlib.sha256(accepted).hexdigest() == RELEASE_SHA256
    assets = json.loads(accepted)
    assert assets["schema"] == "foundation-epoch271-extraction-roster-release-v1"
    assert assets["extraction_admitted"] is False and assets["publication_authorized"] is False
    binary = RELEASE / "horizon-native262-foundation-roster"
    assert str(binary) == assets["image"]["path"]
    assert hashlib.sha256(sealed_bytes(binary)).hexdigest() == assets["image"]["sha256"]
    original_custody = sealed_bytes(CUSTODY)
    scope = json.loads(original_custody)
    assert scope["schema"] == "foundation-epoch271-extraction-source-frozen-v1"
    assert scope["epoch"] == 271 and scope["extraction_admitted"] is False
    assert scope["publication_authorized"] is False
    output = BASE / f"horizon262-foundation-roster-extraction271-event-{invocation}"
    result = subprocess.run(
        [binary, output, "--extraction271-quote"],
        capture_output=True, timeout=100,
    )
    if result.returncode != 0:
        sys.stderr.buffer.write(result.stderr)
        # Closing the source can wake this service while its writer still
        # holds the Foundation cadence lock. Retry just that transient case.
        if result.stderr.rstrip() == b"Error: Foundation cadence lock is busy":
            return 75
        return 1

    receipt = json.loads(result.stdout)
    path = output / "roster.json"
    assert receipt["path"] == str(path)
    raw = sealed_bytes(path)
    assert receipt["sha256"] == hashlib.sha256(raw).hexdigest()
    quote = json.loads(raw)
    assert quote["schema"] == "foundation-epoch271-private-extraction-roster-v1"
    assert quote["epoch"] == 271 and quote["admission_issued"] is False
    assert quote["epoch271_extraction_quote"]["source_custody"] == {
        "path": str(CUSTODY), "sha256": hashlib.sha256(original_custody).hexdigest(),
    }
    assert sealed_bytes(CUSTODY) == original_custody
    print(json.dumps({"quote": receipt, "fits": quote["capacity"]["fits"],
                      "admission_issued": False}))
    return 0


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    sys.exit(run(os.environ["INVOCATION_ID"]))
