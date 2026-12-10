"""Render the 264 checkpoint controls from the sealed 266 ext4 controls."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile


# (input below the donor state directory, digest before and after applying the patch)
CONTROLS = {
    "launch.py": (
        "launch.py",
        "cf6cdd43f2a8eb242b03175f877f52b84b639df3d461e480fbe876e98268b261",
        "8ce5621a3cf5bb16c330b833e45a329372de9fbde494fb172b1165bf7bfaf4ac",
    ),
    "disk_startup.py": (
        "assets/disk_startup.py",
        "6f78e33c295b8981e44bcfa480273fabfa6364333488ba62e09ca9ccb6b62c28",
        "6f605becca37580b8d3c257effc1cfdaff7c57048296d188946e63b86b135571",
    ),
}


def checked(path, digest):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(f"Changed dispatch control: {path}")
    return content


def render(donor, destination):
    scripts = Path(__file__).resolve().parent
    result = {}
    with tempfile.TemporaryDirectory() as work:
        for name, (source, old_digest, new_digest) in CONTROLS.items():
            original = Path(work) / name
            original.write_bytes(checked(donor / source, old_digest))
            updated = Path(work) / f"updated-{name}"
            patch = scripts / f"epoch264_114114098_{name}.patch"
            subprocess.run(
                ["patch", "--quiet", "--batch", "--forward", "--fuzz=0", "-o", updated, original, patch],
                check=True,
            )
            result[name] = checked(updated, new_digest)
            compile(result[name], name, "exec")
    destination.mkdir(mode=0o700)
    for name, content in result.items():
        with (destination / name).open("xb") as output:
            output.write(content)


# The recovery uses identical input and checkpoint identities in a separate output tree.
def render_retry(original, destination):
    startup = checked(original / "assets/disk_startup.py", CONTROLS["disk_startup.py"][2])
    launcher = checked(original / "launch.py", CONTROLS["launch.py"][2])
    scopes = {
        b"qualification-264-114114098-standalone-v1": b"qualification-264-114114098-standalone-v2",
        b"horizon264-114114098-standalone-disk-v1": b"horizon264-114114098-standalone-disk-v2",
        b"horizon-qualify-264-114114098-standalone-disk-v1": b"horizon-qualify-264-114114098-standalone-disk-v2",
        b"horizon-264-114114098-standalone-disk-protective-v1": b"horizon-264-114114098-standalone-disk-protective-v2",
        b"6a6bb7496bb0713410c57224d40aed1a665825056949c443844aea23e3cddbcc": b"56c84f3e6ce7f0a043c5418cb5358de2224dfa063cfd29658d8ae6e4d4f42cc8",
    }
    for old, new in scopes.items():
        assert old in startup and old in launcher, old
        startup, launcher = startup.replace(old, new), launcher.replace(old, new)
    assert b"HOME_CAP = 464 << 30" in startup
    startup = startup.replace(b"HOME_CAP = 464 << 30", b"HOME_CAP = 768 << 30")
    launch_changes = {
        b"8ac4c8c04b8562d126ac4a9fa9a34a26401c63c0121ca60927679fd0a951bdfc": b"6bee70f4d6cacd58c6cf5c5ff5e7f03e98d89317c808f2054efb6543324fc034",
        CONTROLS["disk_startup.py"][2].encode(): hashlib.sha256(startup).hexdigest().encode(),
        b"epoch264-114114098-standalone-disk-terminal-v1.service": b"epoch264-114114098-standalone-disk-terminal-v2.service",
        b"foundation264-114114098-standalone-disk-startup-v1.scope": b"foundation264-114114098-standalone-disk-startup-v2.scope",
        b"--standalone264-114114098-disk-quote": b"--standalone264-114114098-retry-disk-quote",
        b"monitor-hourly264-114114098-standalone-disk-terminal": b"monitor-hourly264-114114098-standalone-disk-retry-terminal",
    }
    for old, new in launch_changes.items():
        assert old in launcher, old
        launcher = launcher.replace(old, new)
    destination.mkdir(mode=0o700)
    for name, content in (("launch.py", launcher), ("disk_startup.py", startup)):
        compile(content, name, "exec")
        with (destination / name).open("xb") as out:
            out.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("donor", type=Path)
    parser.add_argument("destination", type=Path, help="new directory for both checked controls")
    parser.add_argument("--retry", action="store_true", help="render the larger retry from the sealed original epoch 264 runtime")
    args = parser.parse_args()
    (render_retry if args.retry else render)(args.donor, args.destination)
