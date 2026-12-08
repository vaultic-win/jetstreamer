"""Seal a read-only V4 assembly preparation once the exact prefix selector drains."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon296-v4-private-assembly-v1"
DRAIN = BASE / "horizon296-retained-prefix-selection-v3/drain.json"
BUILD = BASE / "horizon296-v4-private-assembler-build-v1"
BUILD_SHA = "1ad9d716aa1fb18502f8ec6e816b69eac6e5bfba8a9f12b584799a5904c74be1"
UNIT = "foundation-296-v4-assembly-prepare-v1.service"


def reference(path):
    path = Path(path)
    metadata = path.lstat()
    assert path.resolve() == path and metadata.st_uid == 0 and not metadata.st_mode & 0o222
    with path.open("rb") as stream:
        return {"path": str(path), "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def bound(binding):
    assert reference(binding["path"]) == binding
    return json.loads(Path(binding["path"]).read_bytes())


def publish(path, value):
    payload = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with tempfile.NamedTemporaryFile(dir=path.parent) as stream:
        os.fchmod(stream.fileno(), 0o400)
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
        try:
            os.link(stream.name, path)
        except FileExistsError:
            assert path.read_bytes() == payload
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return reference(path)


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    assert os.sched_getaffinity(0) == {18, 19}
    group = Path("/sys/fs/cgroup/system.slice") / UNIT
    assert (group / "memory.max").read_text().strip() == str(2 << 30)
    assert (group / "memory.swap.max").read_text().strip() == "0"
    assembly_build = bound({"path": str(BUILD / "output/build.json"), "sha256": BUILD_SHA})
    image = assembly_build["artifacts"]["verify-virtual-inputs"]
    assert reference(image["path"]) == image and assembly_build["publication_authorized"] is False
    drain = reference(DRAIN)
    result = subprocess.check_output(
        [image["path"], "prepare-v4", drain["path"], drain["sha256"]], text=True, timeout=120
    )
    preparation = json.loads(result)
    assert preparation["schema"] == "foundation-epoch296-v4-assembly-preparation-v1"
    assert preparation["selector_drain"] == drain and reference(DRAIN) == drain
    assert not preparation["assembly_admitted"] and not preparation["publication_authorized"]
    assert (preparation["epoch"], preparation["first"], preparation["last"], len(preparation["sources"])) == (
        296, 127_872_000, 128_303_999, 21,
    )
    result_ref = publish(STATE / "preparation.json", preparation)
    print(json.dumps(result_ref, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
