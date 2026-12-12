"""Zero-frame proof. Only the guard-released UID1000 runner may call execute()."""
import hashlib
import os
import re
import stat
import subprocess
import time
from pathlib import Path

WORKER_SHA = "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c"
WORKER = "/var/lib/jetstreamer/horizon-contiguous-228-230-current-46b4b4a-v1/jetstreamer-historical-worker-v1-6-20"
NODE_SHA = "362e928c778c171dff190c2efcf631a7fc9675b96be4f1b699e433993ac365a1"
UNIT = "horizon-qualify-230-99698428-retained-worker-eof-dec12-v4.service"
BASE = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99698428-retained-v2-worker-eof-fixture-v4")
DIR = BASE / "scratch/worker-execution-proof"
COPY = DIR / "bound-worker/historical-worker"
FIELDS = ("device", "inode", "size", "ctime_ns", "mtime_ns", "uid", "gid", "mode")
CAPS = ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")


def metadata(m):
    assert stat.S_ISREG(m.st_mode) and m.st_nlink == 1
    return dict(device=m.st_dev, inode=m.st_ino, size=m.st_size, ctime_ns=m.st_ctime_ns,
                mtime_ns=m.st_mtime_ns, uid=m.st_uid, gid=m.st_gid, mode=stat.S_IMODE(m.st_mode))


def identity(path):
    p = Path(path)
    assert p.resolve(strict=True) == p
    return metadata(p.lstat())


def source_fields(row):
    return {k: row[k] for k in FIELDS}


def worker(row):
    assert row["kind"] == "worker" and row["path"] == row["destination"] == WORKER
    assert row["sha256"] == WORKER_SHA and 0 < row["size"] <= 16 << 20
    # Exact separately observed owner/identity, then require fresh timestamps across all phases.
    assert (row["uid"],row["gid"],row["mode"]) == (0,0,0o555)
    assert (row["device"],row["inode"],row["size"]) == (66305,12294047,8972560)
    assert row["ctime_ns"] > 0 and row["mtime_ns"] > 0


def credentials(status):
    assert [int(k) for k in status["Uid"].split()] == [1000]*4
    assert [int(k) for k in status["Gid"].split()] == [1000]*4
    groups = sorted(int(k) for k in status["Groups"].split())
    assert 0 not in groups and all(int(status[k], 16) == 0 for k in CAPS)
    assert status["NoNewPrivs"].strip() == "1"
    return groups


def status_at(proc):
    rows = (proc/"status").read_text().splitlines()
    return dict(line.split(":", 1) for line in rows if ":" in line)


def private_binding(row, mounts):
    [target] = [r for r in mounts if r["target"] == row["destination"]]
    assert {"ro", "noexec"} <= set(target["flags"])
    assert "rw" not in target["flags"] and target["filesystem"] == "ext4"
    assert identity(row["destination"]) == source_fields(row)
    return target


def namespace(path="/proc/self/ns/mnt"):
    s = Path(path).stat()
    return dict(device=s.st_dev, inode=s.st_ino)


def policy(d):
    assert d["unit"] == UNIT and d["phase"] == "worker-eof" and d["run_root"] == str(BASE)
    assert d["requires_denial"] is d["allows_worker_eof"] is True
    assert d["publication_authorized"] is d["production_admitted"] is False
    assert d["node"]["sha256"] == NODE_SHA and d["worker"] == dict(path=WORKER, sha256=WORKER_SHA)
    assert d["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_20"] == WORKER
    assert len(d["readonly_bindings"]) == 4 and len(d["metadata_aliases"]) == 1
    assert d["worker_execution_route"] == dict(method="hash-copy-then-exec", guard_required=True,
        protocol_frames=0, maximum_seconds=5, maximum_bytes=16<<20, probe_directory=str(DIR), source_noexec=True)
    worker(d["worker_binding"])
    return d["worker_binding"]


def unescape(path):
    return re.sub(r'\\(040|011|012|134)',lambda m:chr(int(m[1],8)),path)


def parse_mountinfo(raw):
    result=[]
    for line in raw.splitlines():
        left,right=line.split(' - ',1);a=left.split();b=right.split()
        assert len(a)>=6 and len(b)>=3
        result.append(dict(mount_id=int(a[0]),parent_id=int(a[1]),device=a[2],root=unescape(a[3]),target=unescape(a[4]),flags=a[5].split(','),optional=a[6:],filesystem=b[0],source=unescape(b[1]),super_flags=b[2].split(",")))
    assert len({r['mount_id'] for r in result})==len(result)
    return result


def covering(mounts,path):
    p=Path(path)
    matches=[m for m in mounts if p==Path(m['target']) or Path(m['target']) in p.parents]
    assert matches
    return max(matches,key=lambda m:len(Path(m['target']).parts))


def copied_file(source,destination):
    expected={k:source[k] for k in FIELDS}
    assert identity(source['destination'])==expected
    fd=os.open(source['destination'],os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        assert (before.st_dev,before.st_ino,before.st_size)==(source['device'],source['inode'],source['size'])
        digest=hashlib.sha256();remaining=source['size']
        target=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        try:
            while remaining:
                data=os.read(fd,min(remaining,128<<10));assert data
                digest.update(data);remaining-=len(data)
                view=memoryview(data)
                while view:view=view[os.write(target,view):]
            assert not os.read(fd,1) and digest.hexdigest()==source['sha256']==WORKER_SHA
            assert identity(source['destination'])==expected
            os.fchmod(target,source['mode']&~0o222);os.fsync(target)
        finally:os.close(target)
    finally:os.close(fd)
    directory=os.open(Path(destination).parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(directory)
    finally:os.close(directory)
    copied=identity(destination)
    assert copied['uid']==copied['gid']==1000 and copied['mode']==source['mode'] and copied['size']==source['size']
    assert (copied['device'],copied['inode'])!=(source['device'],source['inode'])
    return dict(path=str(destination),sha256=digest.hexdigest(),identity=copied)



def validate(proof, d, scope_digest, ready, release_ref):
    src = policy(d)
    assert proof["schema"] == "foundation-230-99698428-guarded-worker-eof-proof-v1"
    assert proof["source_candidate"] == d["source_candidate"] and proof["denial"] == d["negative_drain"]
    assert proof["release"] == release_ref and proof["scope_sha256"] == scope_digest == ready["scope_sha256"]
    assert proof["producer_invocation"] == ready["invocation"] and proof["producer_pid"] == ready["pid"]
    assert proof["unit"] == UNIT and proof["worker_binding"] == src
    assert {"ro", "noexec"} <= set(proof["source_mount_flags"]) and "rw" not in proof["source_mount_flags"]
    cp = proof["copy"]
    meta = cp["identity"]
    assert cp["path"] == str(COPY) and cp["sha256"] == WORKER_SHA
    assert meta["size"] == src["size"] and meta["mode"] == src["mode"]
    assert meta["uid"] == meta["gid"] == 1000
    assert (meta["device"], meta["inode"]) != (src["device"], src["inode"])
    assert proof["exe_identity"] == meta and set(meta) == set(FIELDS)
    assert proof["copy_mount"]["target"] == str(DIR) and proof["copy_mount"]["filesystem"] == "ext4"
    # The same distinct mount was observed before guard release and during copy.
    child = ready["directory_mounts"][str(DIR)]
    parent = ready["directory_mounts"][str(BASE/"scratch")]
    assert child["target"] == str(DIR) and child["mount_id"] != parent["mount_id"]
    assert child["device"] == parent["device"] and {"rw","noexec"} <= set(parent["flags"])
    assert {k:proof["copy_mount"][k] for k in child} == child
    flags = proof["copy_mount"]["flags"]
    assert "rw" in flags and not {"ro", "noexec"} & set(flags)
    assert proof["child_pid"] > 1 and proof["child_pid"] != ready["pid"] and proof["child_start_ticks"] > 0
    assert proof["child_parent_pid"] == ready["pid"] and proof["child_cgroup"] == f"0::/system.slice/{UNIT}"
    assert proof["child_namespace"] == ready["namespace"]
    assert proof["uids"] == proof["gids"] == [1000]*4
    assert proof["capabilities"] == {k:0 for k in CAPS} and proof["no_new_privileges"] == 1
    assert proof["groups"] == ready["groups"] and 0 not in proof["groups"]
    assert proof["returncode"] == proof["stdout_bytes"] == proof["stderr_bytes"] == 0
    assert proof["stdin_bytes"] == proof["protocol_frames"] == 0 and proof["reaped"] is True
    assert proof["initialize_sent"] is proof["replay_requested"] is proof["publication_authorized"] is False
    assert 0 <= proof["elapsed_seconds"] <= 5


def execute(d, scope_digest, ready, release_ref):
    assert __debug__ and os.geteuid() == os.getegid() == 1000
    src = policy(d)
    start = time.monotonic()
    assert os.environ["INVOCATION_ID"] == ready["invocation"] and os.getpid() == ready["pid"]
    assert namespace() == ready["namespace"] and credentials(status_at(Path("/proc/self"))) == ready["groups"]
    mounts = parse_mountinfo(Path("/proc/self/mountinfo").read_text())
    flags = private_binding(src, mounts)["flags"]
    for row in d["readonly_bindings"]:
        private_binding(row, mounts)
    assert DIR.resolve() == DIR and DIR.is_dir() and not list(DIR.iterdir())
    st = DIR.lstat()
    assert (st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)) == (1000, 1000, 0o700)
    mount = covering(mounts, DIR)
    assert mount["filesystem"] == "ext4" and mount["target"] == str(DIR)
    assert "rw" in mount["flags"] and "noexec" not in mount["flags"]
    COPY.parent.mkdir(mode=0o700)
    copied = copied_file(src, COPY)
    assert hashlib.sha256(COPY.read_bytes()).hexdigest() == WORKER_SHA
    out, err = DIR/"stdout", DIR/"stderr"
    with out.open("xb") as out_fd, err.open("xb") as err_fd:
        child = subprocess.Popen([str(COPY)], stdin=subprocess.PIPE, stdout=out_fd, stderr=err_fd,
                                 env={"HOME": str(DIR), "PATH": "/usr/bin:/bin", "TMPDIR": str(DIR)}, close_fds=True)
        try:
            proc = Path("/proc")/str(child.pid)
            def ticks():
                return int((proc/"stat").read_text().rsplit(") ",1)[1].split()[19])
            tick = ticks()
            status = status_at(proc)
            groups = credentials(status)
            exe = metadata((proc/"exe").stat())
            ns = namespace(proc/"ns/mnt")
            cgroup = (proc/"cgroup").read_text().strip()
            assert exe == copied["identity"] and (proc/"cmdline").read_bytes() == os.fsencode(COPY)+b"\0"
            assert int(status["PPid"]) == os.getpid() and cgroup == f"0::/system.slice/{UNIT}"
            assert ns == ready["namespace"] and groups == ready["groups"] and ticks() == tick
            child.stdin.close()
            code = child.wait(timeout=max(0.01, 5 - (time.monotonic() - start)))
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=2)
        for stream in out_fd, err_fd:
            stream.flush()
            os.fsync(stream.fileno())
    assert identity(COPY) == exe and identity(WORKER) == source_fields(src)
    proof = dict(schema="foundation-230-99698428-guarded-worker-eof-proof-v1",
        source_candidate=d["source_candidate"], denial=d["negative_drain"], release=release_ref,
        scope_sha256=scope_digest, producer_invocation=ready["invocation"], producer_pid=os.getpid(),
        unit=UNIT, worker_binding=src, source_mount_flags=flags, copy=copied, copy_mount=mount,
        exe_identity=exe, child_pid=child.pid, child_start_ticks=tick, child_parent_pid=int(status["PPid"]),
        child_cgroup=cgroup, child_namespace=ns, groups=groups, no_new_privileges=int(status["NoNewPrivs"]),
        uids=list(map(int,status["Uid"].split())), gids=list(map(int,status["Gid"].split())),
        capabilities={k:int(status[k],16) for k in CAPS}, returncode=code, stdout_bytes=out.stat().st_size,
        stderr_bytes=err.stat().st_size, stdin_bytes=0, protocol_frames=0, reaped=True, initialize_sent=False,
        replay_requested=False, publication_authorized=False, elapsed_seconds=time.monotonic()-start)
    validate(proof, d, scope_digest, ready, release_ref)
    return proof
