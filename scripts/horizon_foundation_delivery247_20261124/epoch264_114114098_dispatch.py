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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("donor", type=Path)
    parser.add_argument("destination", type=Path, help="new directory for both checked controls")
    args = parser.parse_args()
    render(args.donor, args.destination)
