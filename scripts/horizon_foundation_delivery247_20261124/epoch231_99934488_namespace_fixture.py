"""Check epoch 231 mounts as the replay UID without running either executable."""

from hashlib import file_digest
import json
import os
from pathlib import Path
import sys


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main():
    path = Path(sys.argv[1])
    assert os.geteuid() == 1000 and os.sched_getaffinity(0) == {7} and __debug__
    assert digest(path) == sys.argv[2]
    layout = json.loads(path.read_bytes())
    root = Path(layout["run_root"])
    cgroup = Path("/sys/fs/cgroup") / Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/")
    assert int((cgroup / "memory.max").read_text()) == 128 << 20
    assert int((cgroup / "memory.swap.max").read_text()) == 0
    for item in [*layout["indices"], layout["snapshot"]]:
        mounted = Path(item["target"])
        st = mounted.stat()
        actual = {"device": st.st_dev, "inode": st.st_ino, "bytes": st.st_size, "ctime_ns": st.st_ctime_ns}
        assert all(actual[key] == item["identity"][key] for key in actual)
        assert os.statvfs(mounted).f_flag & os.ST_RDONLY
        with mounted.open("rb") as stream:
            assert stream.read(1)
    for item in layout["small_inputs"].values():
        bound = Path(item["path"])
        assert os.statvfs(bound).f_flag & os.ST_RDONLY
        assert digest(bound) == item["sha256"]
    for item in layout["images"].values():
        bound = Path(item["path"])
        assert os.statvfs(bound).f_flag & os.ST_RDONLY
        assert os.access(bound, os.X_OK)
        assert digest(bound) == item["sha256"]
    scratch = root / "scratch"
    info = os.statvfs(scratch)
    [mount] = [row.split(" - ", 1)[1].split() for row in Path("/proc/self/mountinfo").read_text().splitlines()
               if row.split()[4] == str(scratch)]
    assert mount[0] == "tmpfs" and "noswap" in mount[2].split(",")
    assert info.f_blocks * info.f_frsize == 96 << 30
    assert set(root.iterdir()) == {root / "ledger", scratch} and not list(scratch.iterdir())
    probe = scratch / "fixture"
    probe.write_bytes(b"epoch231 mount probe")
    assert probe.read_bytes() == b"epoch231 mount probe"
    probe.unlink()
    assert not list(scratch.iterdir())
    print(json.dumps({
        "schema": "foundation-epoch231-99934488-retained-namespace-fixture-v1",
        "layout_sha256": sys.argv[2], "invocation_id": os.environ["INVOCATION_ID"],
        "indices": len(layout["indices"]), "images": layout["images"],
        "scratch_no_swap_bytes": info.f_blocks * info.f_frsize, "uid": 1000, "cpus": [7],
        "replay_started": False, "publication_authorized": False,
    }))


if __name__ == "__main__":
    main()
