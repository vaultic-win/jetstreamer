"""Two distinct, sequential E230 qualification scopes. Neither can request replay."""
import ctypes
import datetime
import fcntl
import json
import os
import re
import resource
import runpy
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

if not __debug__:
    raise SystemExit("Assertions required")

HERE = Path(__file__).resolve().parent
TOKEN = "__NAMESPACE_PHASE__"
PLAN_SHA = "__SEALED_NAMESPACE_PLAN_SHA__"


def module(name):
    return SimpleNamespace(**runpy.run_path(str(HERE/name)))


P, G, W = (module(name) for name in ("policy.py", "guard_proof.py", "probe.py"))
PHASE = P.NEG if TOKEN.startswith("_") else TOKEN
UNIT, KIT, FIXTURE = P.unit(PHASE), P.kit(PHASE), P.root(PHASE)
GUARD_UNIT = UNIT.removesuffix(".service") + "-guard.service"
PRODUCTION = P.PRODUCTION
CPU, GUARD_CPU = P.CPU, P.GUARD_CPU
LIMIT = 16 << 20
PREPARATION = KIT/"namespace-plan.json"
ref, bound = P.D.ref, P.D.bound


def sha(p):
    return ref(p)["sha256"]


def checked(p, digest):
    return bound(P.pin(p, digest))


def publish_path(staged,final):
    """Make a complete new receipt visible exactly once, failing on any collision."""
    libc = ctypes.CDLL(None,use_errno=True)
    if libc.renameat2(-100,os.fsencode(staged),-100,os.fsencode(final),1):
        errno = ctypes.get_errno()
        raise OSError(errno,os.strerror(errno),str(final))
    for folder in {staged.parent,final.parent}:
        descriptor = os.open(folder,os.O_DIRECTORY|os.O_CLOEXEC)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def save(p,v,mode=0o440):
    pending = p.with_name("."+p.name+".pending")
    with pending.open("x") as f:
        if os.geteuid()==0:
            os.fchown(f.fileno(),0,1000)
        os.fchmod(f.fileno(),mode)
        json.dump(v,f,indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    publish_path(pending,p)
    return ref(p)


def cmd(argv,timeout=15):
    return subprocess.check_output([str(a) for a in argv],text=True,timeout=timeout).strip()
def props(u,keys):return dict(line.split('=',1) for line in cmd(['systemctl','show','-p',','.join(keys),u]).splitlines())
def until(fn,limit):
    deadline=time.monotonic()+limit
    while time.monotonic()<deadline:
        value=fn()
        if value:return value
        time.sleep(.2)
    raise TimeoutError(str(fn))
def mkdir(p, mode=0o700,uid=1000,gid=1000):
    p.mkdir(mode=mode);os.chown(p,uid,gid);os.chmod(p,mode)
def effective(mounts, path):
    row=W.covering(mounts,path)
    assert sum(m["target"]==row["target"] for m in mounts)==1, ("ambiguous mount",str(path))
    return {k:row[k] for k in ("target","mount_id","device","filesystem","flags","super_flags")}


def writable_mounts(mounts,root,phase):
    """Inspect exact VFS flags, separate from ext4 superblock options."""
    result={}
    expected={str(root/name):("rw","noexec") for name in P.MUTABLE}
    expected.update({str(root/name):("ro","noexec") for name in P.READ_ONLY})
    expected[str(root)]=(None,"noexec")
    if phase==P.EOF:
        expected[str(root/"scratch/worker-execution-proof")]=("rw","exec")
    else:
        assert phase==P.NEG
    # systemd can coalesce redundant same-mode child mounts. Require the
    # effective VFS view at *every* path, including nested mounts.
    assert phase in (P.NEG,P.EOF)
    for row in mounts:
        target=Path(row["target"])
        if target.is_relative_to(root) and str(target) not in expected:
            assert {"ro","noexec"}<=set(row["flags"]) and "rw" not in row["flags"],row
    for path,(mode,execution) in expected.items():
        row=result[path]=effective(mounts,path)
        vfs,sb=set(row["flags"]),set(row["super_flags"])
        assert row["filesystem"]=="ext4" and Path(row["target"]).is_relative_to(root),row
        if execution=="exec":
            assert row["target"]==path,row
        assert "rw" in sb and "ro" not in sb,row
        assert len({"ro","rw"} & vfs)==1 and (mode is None or mode in vfs),row
        assert ("noexec" in vfs)==(execution=="noexec"),row
        assert execution=="noexec" or "noexec" not in sb,row
        assert "exec" not in vfs or "noexec" not in vfs,row
    return result


def observe_directories(mounts,root,phase):
    try:
        return writable_mounts(mounts,root,phase)
    except (KeyError,ValueError,AssertionError):
        rows=[{k:row[k] for k in ("target","mount_id","filesystem","flags","super_flags")}
              for row in mounts if Path(row["target"]).is_relative_to(root)]
        print("E230 mountinfo VFS and superblocks "+json.dumps(rows[:24],sort_keys=True)[:12288],file=sys.stderr,flush=True)
        raise


def owner_policy(d,root,metadata):
    """Match the stock parent private_epoch_scope and the qualified 99689371 layout."""
    assert root.is_absolute() and str(root)==d["run_root"]
    assert d["environment"]["JETSTREAMER_PRIVATE_RUN_ROOT"]==str(root/"state")
    assert d["argv"][2]==str(root/"ledger") and d["argv"].count("--replay-scratch="+str(root/"scratch"))==1
    assert d["environment"]["TMPDIR"]==str(root/"scratch")
    assert metadata.keys()=={"root",*P.MUTABLE,"input","metadata","ledger/compact-indexes","ledger/compact-indexes/230"}
    for name,row in metadata.items():
        expected=((1000,1000,0o700) if name in ("root",*P.MUTABLE) else
                  (0,1000,0o550) if name in ("input","metadata") else (0,0,0o555))
        assert (row["uid"],row["gid"],row["mode"])==expected,(name,row)
        assert row["device"]==metadata["ledger"]["device"]>0 and row["inode"]>0
    assert len({m["inode"] for m in metadata.values()})==len(metadata)
    return metadata


def private_directories(d,root):
    rows={}
    for name in ("root",*P.MUTABLE,"input","metadata","ledger/compact-indexes","ledger/compact-indexes/230"):
        path=root if name=="root" else root/name
        m=path.lstat()
        assert stat.S_ISDIR(m.st_mode) and path.resolve(strict=True)==path
        rows[name]=dict(device=m.st_dev,inode=m.st_ino,uid=m.st_uid,gid=m.st_gid,mode=stat.S_IMODE(m.st_mode))
    return owner_policy(d,root,rows)


def systemd(u,settings,argv,wait=False):
    cmd(['systemd-run','--quiet',*(['--wait'] if wait else []),'--unit='+u,*['--property='+v for v in settings],'--',*argv],timeout=30)


def denied_worker_exec(log, trace, root):
    """Require the terminal diagnostic and the one kernel exec attempt to name the same path."""
    pattern = (
        re.escape(str(root)) + r"/jetstreamer-historical-parent-[a-zA-Z0-9_-]+/bound-worker/historical-worker"
    )
    [error] = [line for line in log.splitlines() if line.startswith("error:")]
    match = re.fullmatch(
        r"error: historical worker startup failed: failed to spawn historical worker ("
        + pattern
        + r"): Permission denied \(os error 13\)",
        error,
    )
    assert match and error == log.rstrip().splitlines()[-1], error
    executable = match.group(1)
    [attempt] = [
        line for line in trace.splitlines() if 'execve("' in line and '/bound-worker/historical-worker"' in line
    ]
    assert 'execve("' + executable + '",' in attempt and attempt.endswith("= -1 EACCES (Permission denied)"), (
        attempt
    )
    return executable


def metadata_aliases(d):
    expected = [{"original": d["checkpoint_names"], "destination": str(FIXTURE / "metadata/epoch-hashes.txt")}]
    assert d["metadata_aliases"] == expected
    assert d["checkpoint_names"]["path"] == str(PREPARATION.parent / "epoch-hashes.txt")
    assert d["argv"][5] == "--epoch-hashes=" + expected[0]["destination"]
    return expected


def unavailable(unit):
    assert props(unit, ["ActiveState","MainPID","ControlPID","Job","ControlGroup"]) == dict(
        ActiveState="inactive",MainPID="0",ControlPID="0",Job="",ControlGroup="")
    assert not (Path("/sys/fs/cgroup/system.slice")/unit).exists()


def success(unit, iid, cursor=None):
    assert re.fullmatch("[a-f0-9]{32}",iid) and int(iid,16)
    unavailable(unit)
    events = [json.loads(line) for line in cmd(["journalctl","--no-pager","-b","-o","json","_PID=1",
              "UNIT="+unit,"INVOCATION_ID="+iid]).splitlines()]
    [event] = [row for row in events if row.get("MESSAGE")==unit+": Deactivated successfully."]
    assert (event["_PID"],event["UNIT"],event["INVOCATION_ID"]) == ("1",unit,iid)
    assert all(row.get("EXIT_STATUS") in (None,"0") and "Failed with result" not in row.get("MESSAGE","") for row in events)
    assert cursor is None or event["__CURSOR"] == cursor
    return event["__CURSOR"]


def checked_source(d):
    """Runtime only. Verify published sources, current controls and genuine prior closure."""
    assert HERE == KIT and TOKEN == PHASE and d["phase"] == PHASE
    meta = d["source_files"]
    revision = d["source_revision"]
    tip = P.D.git("rev-parse","origin/account-updates").decode().strip()
    P.D.git("merge-base","--is-ancestor",P.INTEGRATION,revision)
    P.D.git("merge-base","--is-ancestor",revision,tip)
    for rev in (revision,tip):
        P.D.blobs(rev, meta | P.SOURCE_RUST)
    assert len(meta) == 5 + len(P.PAIR_MODULES) + len(P.SOURCE_MODULES)
    for name,digest in meta.items():
        member = Path(name).name
        if member=="prepare.py":
            continue
        if member=="fixture.py":
            src = P.D.git("show",revision+":"+name)
            src = src.replace(b"__NAMESPACE_" + b"PHASE__",PHASE.encode())
            src = src.replace(b"__SEALED_NAMESPACE_" + b"PLAN_SHA__",PLAN_SHA.encode())
            digest = P.D.sha(src)
        P.D.file(P.pin(KIT/member,digest))
    pair = P.controls(tip)
    records = P.history()
    assert P.equal(d,P.render(PHASE,records,pair,revision,meta))
    assert d["source_candidate"] == P.CANDIDATE and d["source_compiler_acceptance"] == P.ACCEPTED
    assert bound(d["source_prospect"]) == records[1]
    for key in ("guard","node","worker","checkpoint_names","fit_helper","projector"):
        assert ref(d[key]["path"]) == d[key]
    metadata_aliases(d)
    for role in ("native","fleet"):
        artifact = pair["artifacts"][role]
        assert ref(artifact["path"]) == artifact
    assert bound(P.REFS["release"])["roster"] == pair["artifacts"]["native"]
    for event in d["pid1_drains"]:
        success(event["unit"],event["invocation"],event["cursor"])
    unavailable(d["closed_producer"]["unit"])
    for name,iids in ((P.FAILED_UNIT,("",P.FAILED_IID)),(P.FAILED_UNIT.removesuffix(".service")+"-guard.service",("",)),
                      (P.PARENT_UNIT,("",P.PARENT_IID)),(P.PARENT_UNIT.removesuffix(".service")+"-guard.service",("",P.PARENT_GUARD))):
        old=props(name,["ActiveState","InvocationID","ControlGroup","Job","MainPID","ControlPID"])
        assert old["ActiveState"] in ("failed","inactive")
        assert old["InvocationID"] in iids
        assert [old[k] for k in ("ControlGroup","Job","MainPID","ControlPID")]==["","","0","0"]
        assert not (Path("/sys/fs/cgroup/system.slice")/name).exists()
    return pair


def custody(d):
    """All four retained files keep their recorded inodes. Only the mutable index needs a fresh digest."""
    c = bound(P.CANDIDATE)
    fixed = {}
    for row in d["readonly_bindings"]:
        p = Path(row["path"])
        assert W.identity(p) == W.source_fields(row)
        assert {k:v for k,v in row.items() if k!="destination"} == c["held_inputs"][row["kind"]]
        if row["kind"] == "slot-to-cid":
            assert sha(p) == row["sha256"] and W.identity(p) == W.source_fields(row)
        else:
            assert not row["mode"] & 0o222
        fixed[row["kind"]] = W.source_fields(row)
    assert len(fixed)==4
    for key in ("archive","manifest"):
        record = c["verified_"+key]
        m = W.identity(record["path"])
        assert (m["uid"],m["gid"],m["mode"]) == (1000,1000,0o600)
        assert record["identity"] == {**{k:m[k] for k in ("device","inode","ctime_ns","mtime_ns")},"bytes":m["size"]}
        if key=="manifest":
            assert m["size"] <= 1<<20 and sha(record["path"])==record["sha256"]
        fixed[key] = m
    src = d["worker"]
    worker = dict(src, destination=src["path"], kind="worker", **W.identity(src["path"]))
    W.worker(worker)
    assert ref(src["path"]) == src and W.identity(src["path"]) == W.source_fields(worker)
    fixed["worker"] = worker
    fixed["node"] = W.identity(d["node"]["path"])
    assert ref(d["node"]["path"])==d["node"]
    fixed["metadata"] = W.identity(d["checkpoint_names"]["path"])
    assert ref(d["checkpoint_names"]["path"]) == d["checkpoint_names"]
    fixed["slot_to_cid_sha256"] = c["held_inputs"]["slot-to-cid"]["sha256"]
    return fixed


def validated_denial(record, d, result, trace, negative_scope):
    neg = P.kit(P.NEG)
    assert record["schema"]=="foundation-230-99698428-retained-workerless-drain-v1"
    assert record["phase"]==P.NEG and record["unit"]==P.unit(P.NEG)
    assert record["guard_unit"]==P.unit(P.NEG).removesuffix(".service")+"-guard.service"
    assert record["producer_drained"] is record["guard_drained"] is True
    assert record["publication_authorized"] is record["production_admitted"] is record["worker_started"] is False
    assert record["invocation"] == result["invocation"] and record["invocation"] != record["guard_invocation"]
    assert record["scope"]["path"]==str(neg/"scope.json") and record["stdout"]["path"]==str(neg/"stdout")
    assert record["trace"]["path"]==str(neg/"consumed-fixture-root/receipts/exec.trace")
    assert record["trace"]["sha256"]==result["exec_trace_sha256"]==P.D.sha(trace.encode())
    assert record["custody_before"]==record["custody_after"]
    # Each kit owns a distinct read-only copy of the same five checkpoint names.
    assert negative_scope["checkpoint_names"]["sha256"]==d["checkpoint_names"]["sha256"]
    assert record["custody_before"] | dict(metadata=d["custody_before"]["metadata"]) == d["custody_before"]
    assert record["source_candidate"]==P.CANDIDATE and record["controls"]==P.REFS
    assert record["source_compiler_acceptance"]==P.ACCEPTED and record["negative_drain"] is None
    assert record["cold_bank"] == d["cold_bank"] and record["protocol_frames"] == 0
    assert record["namespace_plan"]["path"] == str(neg/"namespace-plan.json")
    assert record["guard_release"]["path"] == str(neg/"release.json")
    assert P.equal(record["required_checkpoint_chain"],d["required_checkpoint_chain"])
    assert P.equal(record["required_strict_scope"],d["required_strict_scope"])
    assert negative_scope["phase"]==P.NEG and negative_scope["run_root"]==str(P.root(P.NEG))
    assert negative_scope["allows_worker_eof"] is False and negative_scope["negative_drain"] is None
    for k in ("source_revision","source_files","controls","worker_binding","source_candidate","source_compiler_acceptance",
              "node","worker","guard","required_checkpoint_chain","required_strict_scope","cold_bank","prior_namespace_drain"):
        assert P.equal(negative_scope[k],d[k])
    assert result["worker_started"] is False and result["kernel_worker_execve_errno"]=="EACCES"
    assert result["bound_worker_noexec"] is result["uid1000_input_opens"] is result["metadata_readonly_noexec"] is True
    assert result["returncode"]==1 and result["readonly_inputs"]==4
    assert result["worker_source_sha256"]==W.WORKER_SHA
    assert result["denied_bound_executable"] == denied_worker_exec(result["node_log"], trace,
        P.root(P.NEG)/"scratch/.historical-runtime")


def denial(d, digest):
    if PHASE==P.NEG:
        assert digest is None
        return None
    assert digest and re.fullmatch("[a-f0-9]{64}",digest)
    reference = P.pin(P.kit(P.NEG)/"verified-drain.json",digest)
    record = bound(reference)
    result,scope = bound(record["stdout"]),bound(record["scope"])
    trace = Path(record["trace"]["path"])
    assert trace == P.kit(P.NEG)/"consumed-fixture-root/receipts/exec.trace"
    assert trace.stat().st_size <= LIMIT and ref(trace) == record["trace"]
    validated_denial(record, d, result, trace.read_text(), scope)
    guard_release = bound(record["guard_release"])
    neg = P.kit(P.NEG)
    guard_plan = guard_release["guard_plan"]
    assert bound(guard_plan)["invocation_id"] == record["invocation"]
    assert guard_release["guard_sample"] == record["guard"] == guard_release["guard_copy"]["original"]
    assert guard_release["ready"]["invocation"] == record["invocation"]
    assert record["failed_namespace"]==P.FAILED and record["failed_parent"]==scope["failed_parent"]==P.FAILED_PARENT
    assert record["private_directories"]==guard_release["ready"]["private_directories"]
    owner_policy(scope,P.root(P.NEG),record["private_directories"])
    assert record["directory_mounts"]==guard_release["ready"]["directory_mounts"]
    G.recheck(guard_release["guard_copy"],neg,guard_release["ready"],record["scope"]["sha256"],
              record["unit"],guard_plan,d["guard"])
    assert bound(record["guard"])["guard_invocation_id"] == record["guard_invocation"]
    plan = bound(record["namespace_plan"])
    assert all(P.equal(scope[k],v) for k,v in plan.items())
    success(record["unit"],record["invocation"],record["pid1_success_cursor"])
    success(record["guard_unit"],record["guard_invocation"],record["guard_pid1_success_cursor"])
    return reference


def inside(expected):
    assert HERE == KIT and TOKEN == PHASE and os.geteuid() == os.getegid() == 1000
    d = checked(KIT/"scope.json", expected)
    plan = checked(PREPARATION, PLAN_SHA)
    assert all(P.equal(d[k],v) for k,v in plan.items())
    assert d["unit"] == UNIT and d["run_root"] == str(FIXTURE)
    metadata_aliases(d)
    assert os.sched_getaffinity(0) == {CPU} and {i for _,i in socket.if_nameindex()} == {"lo"}
    assert Path("/proc/self/cgroup").read_text().strip() == "0::/system.slice/" + UNIT
    group = Path("/sys/fs/cgroup/system.slice") / UNIT
    assert (group/"memory.max").read_text().strip() == str(2 << 30)
    assert (group/"memory.swap.max").read_text().strip() == "0"
    assert resource.getrlimit(resource.RLIMIT_FSIZE) == (LIMIT, LIMIT)
    groups = W.credentials(W.status_at(Path("/proc/self")))
    namespace = W.namespace()
    assert namespace != d["host_namespace"]
    mounts = W.parse_mountinfo(Path("/proc/self/mountinfo").read_text())
    observed = []
    for row in [*d["readonly_bindings"], d["worker_binding"]]:
        observed.append(W.private_binding(row, mounts))
        fd = os.open(row["destination"], os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            assert W.metadata(os.fstat(fd)) == W.source_fields(row)
        finally:
            os.close(fd)
    directory_mounts=observe_directories(mounts,FIXTURE,PHASE)
    owners=private_directories(d,FIXTURE)
    [alias] = d["metadata_aliases"]
    alias_row = dict(d["custody_before"]["metadata"], destination=alias["destination"])
    observed.append(W.private_binding(alias_row, mounts))
    assert len({row["mount_id"] for row in observed}) == 6
    W.worker(d["worker_binding"])
    assert sha(alias["destination"]) == alias["original"]["sha256"]
    assert ref(d["worker"]["path"]) == d["worker"] and ref(d["argv"][0]) == d["node"]
    assert d["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_20"] == d["worker"]["path"]
    ready = dict(invocation=os.environ["INVOCATION_ID"],pid=os.getpid(),scope_sha256=expected,
                 namespace=namespace,groups=groups,readonly_mounts=observed,directory_mounts=directory_mounts,
                 private_directories=owners)
    save(FIXTURE/"receipts/ready.json", ready, 0o400)
    until(lambda:(KIT/"release.json").exists(),35)
    release_ref = ref(KIT/"release.json")
    release = bound(release_ref)
    assert release["ready"] == ready and release["guard_sample"] == release["guard_copy"]["original"]
    G.readable(release["guard_copy"], KIT, ready, expected, UNIT, release["guard_plan"], d["guard"])
    assert W.namespace()==namespace and W.credentials(W.status_at(Path("/proc/self")))==groups
    current=W.parse_mountinfo(Path("/proc/self/mountinfo").read_text())
    assert observe_directories(current,FIXTURE,PHASE)==directory_mounts
    assert private_directories(d,FIXTURE)==owners
    rows=[*d["readonly_bindings"],d["worker_binding"],alias_row]
    assert [W.private_binding(row,current) for row in rows]==observed
    if PHASE == P.EOF:
        proof = W.execute(d, expected, ready, release_ref)
        assert not list((FIXTURE/"output").iterdir())
        print(json.dumps(dict(invocation=ready["invocation"],readonly_inputs=4,
            uid1000_input_opens=True,metadata_readonly_noexec=True,worker_started=True,
            copied_worker_eof_qualified=True,worker_exec_proof=proof,publication_authorized=False)),flush=True)
        return
    assert PHASE==P.NEG and d["allows_worker_eof"] is False and d["negative_drain"] is None
    env = dict(d["environment"], PATH="/usr/bin:/bin", HOME=str(FIXTURE / "scratch"))
    trace = FIXTURE / "receipts/exec.trace"
    tracer = ["/usr/bin/strace", "-f", "-qq", "-e", "trace=execve", "-s", "512", "-o", str(trace), "--"]
    cli = subprocess.run(tracer + d["argv"], check=False, capture_output=True, timeout=40, env=env, text=True)
    log = cli.stdout + cli.stderr
    save(FIXTURE / "receipts/node.json", {"returncode": cli.returncode, "log": log}, 0o400)
    assert cli.returncode == 1, (cli.returncode, log[-1800:])
    for marker in (
        "bootstrap 99665644",
        "99665645..=99698428",
        "snapshot verification: 5 snapshot hash(es)",
        "selected execution profile solana-v1.6.20 (Candidate) for slots 99665645..99698429",
        "4 post-bootstrap checkpoint(s) in replay range",
        "starting isolated solana-v1.6.20 worker " + d["worker"]["path"],
    ):
        assert marker in log, marker
    exec_root = FIXTURE / "scratch/.historical-runtime"
    denied_path = denied_worker_exec(log, trace.read_text(), exec_root)
    assert not list((FIXTURE / "output").iterdir()) and not list(exec_root.iterdir())
    assert ref(d["worker"]["path"]) == d["worker"]
    after=W.parse_mountinfo(Path("/proc/self/mountinfo").read_text())
    assert observe_directories(after,FIXTURE,PHASE)==directory_mounts
    assert effective(after,exec_root)==directory_mounts[str(FIXTURE/"scratch")]
    print(
        json.dumps(
            {
                "invocation": ready["invocation"],
                "node_log": log,
                "returncode": cli.returncode,
                "readonly_inputs": len(d["readonly_bindings"]),
                "metadata_aliases": d["metadata_aliases"],
                "uid1000_input_opens": True,
                "metadata_readonly_noexec": True,
                "worker_source_sha256": d["worker"]["sha256"],
                "kernel_worker_execve_errno": "EACCES",
                "denied_bound_executable": denied_path,
                "bound_worker_noexec": True,
                "exec_trace_sha256": sha(trace),
                "worker_started": False,
            }
        ),
        flush=True,
    )


def settings(d):
    binds = " ".join(f"{r['path']}:{r['destination']}" for r in d["readonly_bindings"])
    [alias] = d["metadata_aliases"]
    writable=[str(FIXTURE/n) for n in P.MUTABLE]
    readonly=[str(FIXTURE/n) for n in P.READ_ONLY]
    values = [
        "Type=exec", "RemainAfterExit=yes", "User=1000", "Group=1000",
        f"AllowedCPUs={CPU}", f"CPUAffinity={CPU}", "MemoryMax=2G", "MemorySwapMax=0",
        "TasksMax=48", "RuntimeMaxSec=90", "KillMode=control-group", "OOMPolicy=kill",
        "PrivateNetwork=yes", "PrivateMounts=yes", "NoNewPrivileges=yes", "CapabilityBoundingSet=",
        "ProtectSystem=strict", "ProtectHome=read-only", "PrivateDevices=yes",
        "ReadWritePaths="+" ".join(writable+([str(W.DIR)] if PHASE==P.EOF else [])),
        "ReadOnlyPaths="+" ".join(readonly),
        "NoExecPaths="+" ".join([str(FIXTURE),*writable,*readonly,d["worker"]["path"],alias["destination"],
                                  *(r["destination"] for r in d["readonly_bindings"]),"/tmp","/var/tmp"]),
        f"BindReadOnlyPaths={binds} {alias['original']['path']}:{alias['destination']} "
        + f"{d['worker']['path']}:{d['worker']['path']}",
        "LimitFSIZE=16M", "UMask=0077", "Restart=no",
        f"StandardOutput=append:{KIT}/stdout", f"StandardError=append:{KIT}/stderr",
    ]
    if PHASE==P.EOF:
        assert d["worker_execution_route"]["probe_directory"]==str(W.DIR)
        values.append(f"ExecPaths={W.DIR}")
    return values


def directories(d):
    mkdir(FIXTURE,0o700,1000,1000)
    for name in ("input","metadata"):
        mkdir(FIXTURE/name,0o550,0,1000)
    for name in ("ledger","state","scratch","output","receipts"):
        mkdir(FIXTURE/name)
    if PHASE==P.EOF:
        mkdir(W.DIR)
    index=FIXTURE/"ledger/compact-indexes"
    mkdir(index,0o555,0,0)
    mkdir(index/"230",0o555,0,0)
    for row in [*d["readonly_bindings"], *d["metadata_aliases"]]:
        Path(row["destination"]).touch(mode=0o400, exist_ok=False)
    for name in ("stdout","stderr"):
        with (KIT/name).open("xb") as stream:
            os.fchmod(stream.fileno(),0o600)
    private_directories(d,FIXTURE)
    mkdir(KIT/"guard",0o700,0,0)
    mkdir(KIT/"guard-proof-readable",0o2750,0,1000)


def acquire_guard(d, sealed, ready, floor):
    folder = KIT/"guard"
    plan = save(KIT/"guard-plan.json", dict(schema="jetstreamer-horizon-standalone-guard-plan-v1",
        unit=UNIT, invocation_id=ready["invocation"],filesystem="/home/ubuntu",minimum_free_bytes=floor,
        worker_root=str(FIXTURE),maximum_root_physical_bytes=64<<20,maximum_worker_vmas=3500000,
        receipt_directory=str(folder)))
    guard = d["guard"]
    argv = [guard["path"],plan["path"],"--plan-sha256",plan["sha256"],"--self-sha256",guard["sha256"]]
    cmd(argv+["--validate-plan-only"])
    systemd(GUARD_UNIT,["Type=exec",f"AllowedCPUs={GUARD_CPU}",f"CPUAffinity={GUARD_CPU}",
        "MemoryMax=1G","MemorySwapMax=0","RuntimeMaxSec=20"],argv,wait=True)
    [file] = folder.glob("sample-*.json")
    proof = G.create(file,KIT,ready,sealed["sha256"],UNIT,plan,guard)
    sample = G.readable(proof,KIT,ready,sealed["sha256"],UNIT,plan,guard)
    release = save(KIT/"release.json",dict(ready=ready, guard_sample=proof["original"], guard_plan=plan, guard_copy=proof))
    return sample,proof,plan,release


def run_guarded(d,admission,quote):
    directories(d)
    sealed = save(KIT/"scope.json",d)
    running = []
    try:
        systemd(UNIT, settings(d), ["/usr/bin/python3","-IB",str(HERE/"fixture.py"),"inside",sealed["sha256"]])
        running.append(UNIT)
        ready_path = FIXTURE/"receipts/ready.json"
        ready = until(lambda:json.loads(ready_path.read_bytes()) if ready_path.is_file() else None, 15)
        main = props(UNIT,["ActiveState","InvocationID","MainPID","AllowedCPUs","MemoryMax","MemorySwapMax","ControlGroup"])
        assert main == dict(ActiveState="active",InvocationID=ready["invocation"],MainPID=str(ready["pid"]),
            AllowedCPUs=str(CPU),MemoryMax=str(2<<30),MemorySwapMax="0",ControlGroup="/system.slice/"+UNIT)
        assert ready["scope_sha256"] == sealed["sha256"] and ready["pid"]>1
        assert ready["namespace"] == W.namespace(f"/proc/{ready['pid']}/ns/mnt") != d["host_namespace"]
        assert ready["groups"] == W.credentials(W.status_at(Path("/proc")/str(ready["pid"])))
        assert len(ready["readonly_mounts"]) == 6
        current=W.parse_mountinfo(Path(f"/proc/{ready['pid']}/mountinfo").read_text())
        assert ready["directory_mounts"]==observe_directories(current,FIXTURE,PHASE)
        assert ready["private_directories"]==private_directories(d,FIXTURE)
        sample,transport,plan,release = acquire_guard(d,sealed,ready,quote["minimum_free_bytes"])
        def done():
            fields = props(UNIT,["SubState","ExecMainStatus","Result","InvocationID","MainPID"])
            return fields if fields["SubState"] in ("exited","failed","dead") else None
        state = until(done,50)
        assert state == dict(SubState="exited",ExecMainStatus="0",Result="success",
                              InvocationID=ready["invocation"],MainPID="0"),state
    finally:
        # The one-shot guard has its own PID1 deadline. Only our newly started unit is stopped here.
        for name in running:
            if props(name,["ActiveState"])["ActiveState"] not in ("inactive","failed"):
                cmd(["systemctl","stop",name])
    cursor = success(UNIT,ready["invocation"])
    guard_id = sample["guard_invocation_id"]
    guard_cursor = success(GUARD_UNIT,guard_id)
    assert guard_id != ready["invocation"]
    G.recheck(transport,KIT,ready,sealed["sha256"],UNIT,plan,d["guard"])
    assert ref(KIT/"release.json")==release and ref(KIT/"scope.json")==sealed
    assert not PRODUCTION.exists() and not list((FIXTURE/"output").iterdir())
    assert not any(str(FIXTURE) in line.split()[4] for line in Path("/proc/self/mountinfo").read_text().splitlines())
    for name in ("stdout","stderr"):
        (KIT/name).chmod(0o400)
    output = ref(KIT/"stdout")
    result = bound(output)
    assert result["invocation"]==ready["invocation"]
    assert result["uid1000_input_opens"] is result["metadata_readonly_noexec"] is True
    assert result["readonly_inputs"]==4 and result["worker_started"] is (PHASE==P.EOF)
    if PHASE==P.NEG:
        trace = FIXTURE/"receipts/exec.trace"
        assert result["exec_trace_sha256"]==sha(trace) and trace.stat().st_size<=LIMIT
        assert denied_worker_exec(result["node_log"],trace.read_text(),FIXTURE/"scratch/.historical-runtime")==result["denied_bound_executable"]
        assert result["kernel_worker_execve_errno"]=="EACCES" and result["bound_worker_noexec"] is True
    else:
        proof = result["worker_exec_proof"]
        W.validate(proof,d,sealed["sha256"],ready,release)
        assert W.identity(W.COPY)==proof["copy"]["identity"] and sha(W.COPY)==W.WORKER_SHA
        assert result["copied_worker_eof_qualified"] is True
    after = custody(d)
    assert after==d["custody_before"]
    assert ref(KIT/"fit.json")==admission and metadata_aliases(d)
    retained = KIT/"consumed-fixture-root"
    assert not retained.exists() and not retained.is_symlink() and FIXTURE.resolve(strict=True)==FIXTURE
    assert ready["private_directories"]==private_directories(d,FIXTURE)
    publish_path(FIXTURE,retained)
    record = dict(schema=f"foundation-230-99698428-retained-{PHASE}-drain-v1",phase=PHASE,unit=UNIT,
        guard_unit=GUARD_UNIT,utc=datetime.datetime.now(datetime.UTC).isoformat(),scope=sealed, fit=admission,
        invocation=ready["invocation"],guard=transport["original"],guard_release=release,guard_drained=True,
        producer_drained=True,pid1_success_cursor=cursor,guard_invocation=guard_id,guard_pid1_success_cursor=guard_cursor,
        worker=d["worker"],node=d["node"],source_candidate=P.CANDIDATE,source_compiler_acceptance=P.ACCEPTED,
        controls=P.REFS,cold_bank=d["cold_bank"],required_checkpoint_chain=d["required_checkpoint_chain"],
        required_strict_scope=d["required_strict_scope"],custody_before=d["custody_before"],custody_after=after,
        stdout=output,stderr=ref(KIT/"stderr"),worker_started=(PHASE==P.EOF),protocol_frames=0,
        namespace_plan=ref(PREPARATION),negative_drain=d["negative_drain"],production_admitted=False,
        failed_namespace=P.FAILED,failed_parent=P.FAILED_PARENT,directory_mounts=ready["directory_mounts"],
        private_directories=ready["private_directories"],
        publication_authorized=False,successor_full_poh_verified=False,successor_strict_overlap_verified=False)
    if PHASE==P.NEG:
        record["trace"] = ref(retained/"receipts/exec.trace")
        validated_denial(record,d,result,Path(record["trace"]["path"]).read_text(),d)
    else:
        assert record["negative_drain"]==denial(d,d["negative_drain"]["sha256"])
        record["worker_exec_proof"]=proof
        moved = retained/W.COPY.relative_to(FIXTURE)
        assert W.identity(moved)==proof["copy"]["identity"] and sha(moved)==W.WORKER_SHA
        record["retained_copy"]=ref(moved)
    print(json.dumps(save(KIT/"verified-drain.json",record,0o400)))


def launch(completion,negative_sha):
    assert os.geteuid()==0 and TOKEN==PHASE and Path(__file__).resolve()==KIT/"fixture.py"
    assert not any(p.exists() or p.is_symlink() for p in (PRODUCTION,FIXTURE,KIT/"scope.json",KIT/"fit.json",
                                                       KIT/"verified-drain.json",KIT/"consumed-fixture-root"))
    d = checked(PREPARATION,PLAN_SHA)
    timing = P.report(completion,time.time())
    pair = checked_source(d)
    initial = custody(d)
    runtime = dict(d,custody_before=initial,worker_binding=initial["worker"],host_namespace=W.namespace("/proc/1/ns/mnt"))
    runtime["negative_drain"] = denial(runtime,negative_sha)
    image = pair["artifacts"]["native"]
    folder = P.V/f"horizon262-foundation-roster-230-99698428-{PHASE}-{time.time_ns()}"
    census = json.loads(cmd([image["path"],folder,"--active-census-ready-226"],90))
    assert census == ref(folder/"roster.json")
    native = P.diagnostic(census)
    with (P.V/"horizon-seven-publication-controller-v222/cycle.lock").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert checked_source(d)==pair and P.report(completion,time.time())==timing
        assert runtime["negative_drain"]==denial(runtime,negative_sha)
        live = runpy.run_path(P.FITTER["path"])["live"]
        live.__globals__["KIT"] = Path(P.FITTER["path"]).parent
        project = runpy.run_path(P.PROJECTOR["path"])["projected"]
        snapshot,controller = project(native)
        assert snapshot["capacity"] == native["capacity"]
        quote = live(snapshot,KIT,{CPU,GUARD_CPU},P.RAM,P.DISK)
        assert project(native)[1] == controller
        quote["registered_controller_227"] = controller
        P.check_fit(native,quote,completion,P.RAM,P.DISK)
        quote.update(census=census,release=P.REFS["release"],fleet_acceptance=P.REFS["fleet"],matched_controls=pair,
            report=timing,minimum_free_bytes=native["capacity"]["required_disk_bytes"],memory=P.RAM,disk=P.DISK,
            maximum_seconds=P.MAXIMUM,reporting_headroom_seconds=P.HEADROOM,production_admitted=False,
            negative_drain=runtime["negative_drain"],publication_authorized=False)
        for name in (UNIT,GUARD_UNIT):
            assert props(name,["LoadState","ActiveState","Job"])==dict(LoadState="not-found",ActiveState="inactive",Job="")
        assert not PRODUCTION.exists() and not FIXTURE.exists()
        assert runtime["custody_before"]==custody(d)
        assert P.report(completion,time.time()) == timing
        admission = save(KIT/"fit.json",quote)
        run_guarded(runtime,admission,quote)


if __name__=="__main__":
    assert HERE==KIT and TOKEN==PHASE
    if len(sys.argv)==3 and sys.argv[1]=="inside":
        inside(sys.argv[2])
    elif len(sys.argv)==4+int(PHASE==P.EOF) and sys.argv[1]=="qualify":
        launch(P.pin(sys.argv[2],sys.argv[3]),sys.argv[4] if PHASE==P.EOF else None)
    else:
        raise SystemExit("qualify COMPLETION_PATH SHA [NEGATIVE_DRAIN_SHA]")
