"""Project this host's registered 227 controller using its qualified replay-generation helper."""
import hashlib
from pathlib import Path
import runpy
import stat

CONTROLLER = "qa-227-checkpoint-98257605-retained-controller-v1.service"
HELPER = Path("/var/lib/jetstreamer/horizon266-115155416-controls-union-v989-dec12-v1-native/account_controller.py")
DIGEST = "8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab"


def projected(census):
    rows = census["checkpoint_227_controllers"]
    assert isinstance(rows, list)
    if not rows:
        assert CONTROLLER not in census['owners']
        return census, None
    assert len(rows) == 1 and rows[0]["Id"] == CONTROLLER
    info = HELPER.lstat()
    assert HELPER.resolve(strict=True) == HELPER and info.st_uid == 0 and info.st_nlink == 1
    assert stat.S_ISREG(info.st_mode) and not info.st_mode & 0o222 and hashlib.sha256(HELPER.read_bytes()).hexdigest() == DIGEST
    result, identity = runpy.run_path(str(HELPER))["projected"](census)
    assert result["capacity"] == census["capacity"]
    assert identity is not None and CONTROLLER in result["owners"]
    return result, identity
