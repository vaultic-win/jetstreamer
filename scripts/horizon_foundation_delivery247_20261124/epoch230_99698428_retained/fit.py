"""Validate the same registered 227 controller and full owner charges used for the E231 parent."""
import hashlib
from pathlib import Path
import runpy

BASE = Path("/var/lib/jetstreamer")
RELEASE = BASE / "horizon227-98257605-replay-build-dec12-v1-native/native-roster-release.json"
CONTROLS = BASE / "horizon231-99950049-retained-parent-build-dec12-v1/controls"
RELEASE_SHA = "912595fc171332446bed01e703bb46c00e11d802c8c410d15639f7a1e603209f"

def verified(path, digest):
    stat = path.lstat()
    assert path.is_file() and path.resolve() == path and stat.st_uid == 0 and stat.st_nlink == 1 and not stat.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest

def live(census, kit, cpus, memory, disk):
    verified(RELEASE, RELEASE_SHA)
    rows = census["checkpoint_227_controllers"]
    if rows and rows[0]["Id"] == "qa-227-checkpoint-98257605-retained-controller-v1.service":
        actor = CONTROLS / "controller227_next.py"
        verified(actor, "91e42bd1fb560a907a49b41a622946460680a0d958b244ad5d5f2b031c283edb")
        return runpy.run_path(str(actor))["live"](census, kit, cpus, memory, disk, dict(path=str(RELEASE), sha256=RELEASE_SHA))
    actor = CONTROLS / "fit.py"
    verified(actor, "82ea99e442b158d657fbfe96363d4217fdb9d9aeb7ee812e6b63bd3e783637b3")
    return runpy.run_path(str(actor))["live"](census, kit, cpus, memory, disk)
