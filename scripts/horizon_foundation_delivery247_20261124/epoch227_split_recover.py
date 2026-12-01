"""Keep the sealed split replay supervisor attached through transient manager timeouts."""

from pathlib import Path
import hashlib
import importlib.util
import os
import stat
import subprocess
import sys
import time


KIT = Path("/var/lib/jetstreamer/horizon227-split-native-launch-v1")
ASSETS = {
    "epoch227_split_launch.py": "fc0cc60609e0692ff7130eadbd1234a20c86fa03fedd6ede3ccacf7d48f38691",
    "epoch227_split_startup.py": "0551ee915e7e753bb6d1715c3c7b789f2be9282ad04c9cda969c198db91fdcab",
    "epoch229_hourly_launch.py": "72c5226da68dd05070c234f3b20d803523c8d79db3433fb8e839b7f1d5a08123",
}


def immutable(path, expected):
    before = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(before.st_mode)
    assert before.st_uid == 0 and before.st_nlink == 1 and not before.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected


def read_properties(read, unit, fields):
    for attempt in range(4):
        try:
            return read(unit, fields)
        except subprocess.TimeoutExpired:
            if attempt == 3:
                raise
            time.sleep(0.25)


def main(action, self_sha):
    assert __debug__ and os.geteuid() == 0
    own = Path(__file__)
    immutable(own, self_sha)
    for name, sha in ASSETS.items():
        immutable(KIT / name, sha)
    spec = importlib.util.spec_from_file_location("split227_launcher", KIT / "epoch227_split_launch.py")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    os.umask(0o077)
    properties = launcher.common.props
    launcher.common.props = lambda unit, fields: read_properties(properties, unit, fields)
    if action == "--recover":
        launcher.submit_controller(["/usr/bin/python3", "-IB", str(own), "--resume", self_sha])
        return
    assert action == "--resume"
    launcher.recover()


if __name__ == "__main__":
    main(*sys.argv[1:])
