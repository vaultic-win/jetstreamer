"""Project this host's registered 227 controller using its qualified replay-generation helper."""
import hashlib
from pathlib import Path
import runpy

CONTROLLER = "qa-227-checkpoint-98257605-retained-controller-v1.service"
HELPER = Path("/var/lib/jetstreamer/horizon227-98257605-verifier-projection-v1/verification-controller.py")
DIGEST = "9d7e2709f1a5a677e6125cb49383be12e0767b0dd34ee0d21bd599523a71b9ae"


def projected(census):
    rows = census["checkpoint_227_controllers"]
    assert isinstance(rows, list)
    if not rows:
        assert CONTROLLER not in census['owners']
        return census, None
    assert len(rows) == 1 and rows[0]["Id"] == CONTROLLER
    info = HELPER.lstat()
    assert HELPER.resolve(strict=True) == HELPER and info.st_uid == 0 and info.st_nlink == 1
    assert not info.st_mode & 0o222 and hashlib.sha256(HELPER.read_bytes()).hexdigest() == DIGEST
    return runpy.run_path(str(HELPER))["projected"](census)
