"""Mount seven held227 inputs and exercise the exact retained CLI through its kernel-denied worker exec."""

import datetime
import fcntl
import hashlib
import json
import os
import re
import resource
import runpy
import socket
import subprocess
import sys
import time
from pathlib import Path

BASE = Path("/var/lib/jetstreamer")
CONTRACT = runpy.run_path(str(Path(__file__).resolve().parent / 'contract.py'))
KIT=CONTRACT['KIT']
VISIBLE=CONTRACT['ROOT']; HOST=CONTRACT['HOST']
UNIT=CONTRACT['UNIT'];GUARD_UNIT=UNIT.removesuffix('.service')+'-guard.service'
CPU,GUARD_CPU=CONTRACT['CPU'],CONTRACT['GUARD_CPU']
SELECTOR=runpy.run_path(str(Path(__file__).resolve().parent/'selection.py'))
alias=SELECTOR['alias']
common=runpy.run_path(str(Path(__file__).resolve().parent/'fixture_eof.py'))
ref,bound,save,cmd,props,until,flags,identity,mkdir,systemd,pid1=(
    common[k] for k in ('ref','bound','save','cmd','props','until','flags','identity','mkdir','systemd','pid1'))


def checked(path,expected):
    return bound(dict(path=str(path),sha256=expected))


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
    # Exact parent argv hard-pins these canonical paths; no alternate path is accepted.
    assert d['metadata_aliases']==[]
    assert d['checkpoint_names']==CONTRACT['TEMPLATE']['checkpoint_names']
    assert d['argv'][6]=='--epoch-hashes='+d['checkpoint_names']['path']
    return []


def readonly_bind_assignment(d):
    # systemd-run's bind transport treats an empty source token as an error.
    # Include only these eight declared binds.
    assert d["metadata_aliases"] == []
    pairs = [(r["path"], r["destination"]) for r in d["bindings"]]
    pairs.append((d["worker"]["path"], d["worker"]["path"]))
    assert len(pairs) == 8
    for pair in pairs:
        for path in pair:
            assert isinstance(path, str) and Path(path).is_absolute()
            assert not any(c.isspace() for c in path) and ":" not in path
    value = " ".join(a + ":" + b for a, b in pairs)
    assert value.split(" ") == [a + ":" + b for a, b in pairs]
    return value


def private_properties(d):
    assert d['metadata_aliases']==[] and len(d['bindings'])==7
    binds=readonly_bind_assignment(d)
    canonical=[d['checkpoint_names']['path'],d['predecessor_segment']['path']]
    assert all(any(r['path']==p==r['destination'] for r in d['bindings']) for p in canonical)
    metadata_noexec=' '.join(dict.fromkeys([*(r['destination'] for r in d['bindings']),*canonical]))
    return [
        'PrivateMounts=yes',
        'MountFlags=private',
        'ProtectHome=read-only',
        f'BindPaths={HOST}:{VISIBLE}:norbind',
        f'ReadWritePaths={VISIBLE} {KIT}/bootstrap-proof',
        f'ReadOnlyPaths={VISIBLE}/ledger/compact-indexes '+ ' '.join(canonical),
        f"NoExecPaths={VISIBLE} {d['worker']['path']} {metadata_noexec} /tmp /var/tmp",
        f'BindReadOnlyPaths={binds}',
    ]



def bootstrap(expected,backing,bootstrap_sha):
    assert __debug__ and Path(__file__).resolve()==KIT/'fixture.py'
    d=checked(KIT/'scope.json',expected)
    anchor=checked(KIT/'backing.json',backing)
    settings=checked(KIT/'bootstrap-scope.json',bootstrap_sha)
    host=runpy.run_path(str(KIT/'host_namespace.py'))
    host['bootstrap_fields'](settings,ref(KIT/'scope.json'),ref(KIT/'backing.json'),anchor,
        Path('/proc/sys/kernel/random/boot_id').read_text().strip(),time.time_ns())
    helper=alias['M']
    proof=helper['private_root'](settings['host_mount_namespace'],settings['boot_id'])
    assert proof['host_mount_namespace']==anchor['host_namespace']
    proof.update(bootstrap_scope=ref(KIT/'bootstrap-scope.json'),scope_sha256=expected,backing_sha256=backing,invocation=os.environ['INVOCATION_ID'],pid=os.getpid())
    save(KIT/'bootstrap-proof/private.json',proof,0o440)
    argv=['/usr/bin/setpriv','--reuid=1000','--regid=1000','--clear-groups','--bounding-set=-all',
          '--inh-caps=-all','--ambient-caps=-all','--no-new-privs','--','/usr/bin/python3','-IB',__file__,'inside',expected,backing,bootstrap_sha]
    os.execv(argv[0],argv)

def inside(expected,backing,bootstrap_sha):
    d = checked(KIT / "scope.json", expected)
    metadata_aliases(d)
    helper=alias['M']
    helper['assert_dropped_credentials'](helper['parse_status'](Path('/proc/self/status').read_text()))
    settings=checked(KIT/'bootstrap-scope.json',bootstrap_sha)
    anchor=checked(KIT/'backing.json',backing)
    runpy.run_path(str(KIT/'host_namespace.py'))['bootstrap_fields'](settings,ref(KIT/'scope.json'),ref(KIT/'backing.json'),anchor,
        Path('/proc/sys/kernel/random/boot_id').read_text().strip(),time.time_ns())
    private=bound(ref(KIT/'bootstrap-proof/private.json'))
    assert private['bootstrap_scope']==ref(KIT/'bootstrap-scope.json')
    assert private['scope_sha256']==expected and private['backing_sha256']==backing
    assert private['invocation']==os.environ['INVOCATION_ID'] and private['pid']==os.getpid()
    helper['validate_private_root'](private,helper['namespace_identity']())
    helper['assert_private_propagation'](helper['parse_mountinfo'](Path('/proc/self/mountinfo').read_text()))
    LIMITS=d["resources"]; LIMIT=LIMITS["file_size_bytes"]
    assert LIMITS==CONTRACT["limits"](Path(d["worker"]["path"]).stat().st_size)
    assert (
        os.getuid() == 1000
        and os.sched_getaffinity(0) == {CPU}
        and {i for _, i in socket.if_nameindex()} == {"lo"}
    )
    assert Path("/proc/self/cgroup").read_text().strip() == "0::/system.slice/" + UNIT
    group = Path("/sys/fs/cgroup/system.slice") / UNIT
    assert (group / "memory.max").read_text().strip() == str(2 << 30) and (
        group / "memory.swap.max"
    ).read_text().strip() == "0"
    assert resource.getrlimit(resource.RLIMIT_FSIZE) == (LIMIT, LIMIT)
    anchor=checked(KIT/'backing.json',backing)
    proof=alias['observe'](anchor)
    assert alias['replay'](anchor,proof)
    for row in d["bindings"]:
        p = Path(row["destination"])
        assert identity(p) == {k: row[k] for k in identity(p)} and {"ro","noexec"}<=flags(p), p
    for name in ("scratch", "state", "output"):
        p = VISIBLE / name
        assert {"noexec", "rw"} <= flags(p) and cmd(["findmnt", "-T", p, "-n", "-o", "FSTYPE"]) == "ext4"
    assert "ro" in flags(VISIBLE / "ledger" / "compact-indexes")
    assert d["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_25"] == d["worker"]["path"]
    worker_flags = flags(d["worker"]["path"])
    assert {"ro", "noexec"} <= worker_flags, worker_flags
    assert ref(d["worker"]["path"]) == d["worker"]
    assert ref(d["argv"][0]) == d["node"] and ref(d["checkpoint_names"]["path"]) == d["checkpoint_names"]
    # Exact canonical metadata and all seven inputs are opened by the real service UID.
    for r in (d['checkpoint_names'],d['predecessor_segment']):
        assert {'ro','noexec'}<=flags(r['path']) and ref(r['path'])==r
    for row in d["bindings"]:
        with Path(row["destination"]).open("rb") as readable:
            assert readable.fileno() >= 0  # Zero payload bytes read.
    capability_env=dict(d['environment'],PATH='/usr/bin:/bin')
    cap=subprocess.run([d['node']['path'],'--epoch227-98265248-retained-capability'],env=capability_env,check=True,capture_output=True,text=True,timeout=15)
    assert json.loads(cap.stdout)==d['expected_capability']
    ready = {
        "invocation": os.environ["INVOCATION_ID"],
        "pid": os.getpid(),
        "scope_sha256": expected,
        "alias": proof,
        "namespace": Path("/proc/self/ns/mnt").stat().st_ino,
        "private_propagation": ref(KIT/"bootstrap-proof/private.json"),
        "bootstrap_scope": ref(KIT/"bootstrap-scope.json"),
        "privileges_dropped": True,
    }
    save(VISIBLE / "receipts/ready.json", ready, 0o400)
    until(lambda: (KIT / "release.json").exists(), 35)
    assert json.loads((KIT / "release.json").read_bytes())["ready"] == ready
    assert proof==alias['observe'](anchor)
    env = dict(d["environment"], PATH="/usr/bin:/bin", HOME=str(VISIBLE / "scratch"))
    trace = VISIBLE / "receipts/exec.trace"
    tracer = ["/usr/bin/strace", "-f", "-qq", "-e", "trace=execve", "-s", "512", "-o", str(trace), "--"]
    cli = subprocess.run(tracer + d["argv"], check=False, capture_output=True, timeout=LIMITS['copy_and_exec_timeout_seconds'], env=env, text=True)
    log = cli.stdout + cli.stderr
    save(VISIBLE / "receipts/node.json", {"returncode": cli.returncode, "log": log}, 0o400)
    assert cli.returncode == 1, (cli.returncode, log[-1800:])
    for marker in (
        "bootstrap 98217355",
        "98217356..=98265248",
        "snapshot verification: 7 snapshot hash(es)",
        "selected execution profile solana-v1.6.25 (Candidate) for slots 98217356..98265249",
        "6 post-bootstrap checkpoint(s) in replay range",
        "starting isolated solana-v1.6.25 worker " + d["worker"]["path"],
    ):
        assert marker in log, marker
    exec_root = VISIBLE / "scratch/.historical-runtime"
    denied_path = denied_worker_exec(log, trace.read_text(), exec_root)
    assert not list((VISIBLE / "output").iterdir()) and not list(exec_root.iterdir())
    assert ref(d["worker"]["path"]) == d["worker"] and "noexec" in flags(exec_root)
    assert proof==alias['observe'](anchor)
    print(
        json.dumps(
            {
                "invocation": ready["invocation"],
                "alias": proof,
                "private_propagation": ready["private_propagation"], "bootstrap_scope": ready["bootstrap_scope"],
                "privileges_dropped": True,
                "node_log": log,
                "returncode": cli.returncode,
                "readonly_inputs": len(d["bindings"]),
                "metadata_aliases": d["metadata_aliases"],
                "uid1000_input_opens": True,
                "metadata_readonly_noexec": True,
                "worker_source_sha256": d["worker"]["sha256"],
                "kernel_worker_execve_errno": "EACCES",
                "denied_bound_executable": denied_path,
                "bound_worker_noexec": True,
                "exec_trace_sha256": ref(trace)["sha256"],
                "worker_started": False,
                "bootstrap_copy_completed_before_denial": True,
                "bootstrap_copy_bytes": LIMITS["bootstrap_copy_bytes"],
                "resources": LIMITS,
            }
        ),
        flush=True,
    )


def launch(source_sha, report, completion=None):
    assert os.geteuid() == 0 and Path(__file__).resolve() == KIT / "fixture.py"
    selected,d=SELECTOR["selection"](source_sha,report,180,completion)
    ROSTER=Path(CONTRACT["native"]()["path"])
    LIMITS=d["resources"]; LIMIT=LIMITS["file_size_bytes"]
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    metadata_aliases(d)
    assert not os.path.lexists(HOST) and not os.path.lexists(KIT/"scope.json") and d["source"]["runner"] == ref(__file__)
    release = bound(d["source"]["native_release"])
    assert d["source"]["native_release"] == ref(ROSTER)
    image = release["roster"]
    assert ref(image["path"]) == image
    folder = BASE / f"horizon262-foundation-roster-227-98265248-namespace-{time.time_ns()}"
    census = json.loads(cmd([image["path"], folder, "--active-census-ready-226"], 90))
    assert census == ref(folder / "roster.json")
    with (BASE / "horizon-seven-publication-controller-v222/cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # The stock compiler fitter also checks held noswap bootstrap mounts and all live SMT siblings.
        pricer = Path(d["source"]["fit_helper"]["path"])
        assert ref(pricer) == d["source"]["fit_helper"]
        native = bound(census)
        quote=SELECTOR['live'](native,KIT,LIMITS['combined_memory_bytes'],LIMITS['incremental_disk_bytes'],selected)
        quote.update(selection=selected,census=census, release=ref(ROSTER), minimum_free_bytes=native["capacity"]["required_disk_bytes"],
                     memory=LIMITS['combined_memory_bytes'], disk=LIMITS['incremental_disk_bytes'], resources=LIMITS)
        admission = save(KIT / "fit.json", quote)
        for unit in (UNIT, GUARD_UNIT):
            assert props(unit, ["LoadState", "ActiveState", "Job"]) == {
                "LoadState": "not-found",
                "ActiveState": "inactive",
                "Job": "",
            }
        assert not os.path.lexists(HOST)
        assert not os.path.lexists(KIT/'verified-drain.json')
        for unit in (UNIT, GUARD_UNIT):
            assert not Path('/sys/fs/cgroup/system.slice',unit).exists()
        original=alias['check_original']()
        mkdir(HOST)
        for leaf in ("ledger", "input", "state", "scratch", "output", "receipts", "metadata"):
            mkdir(HOST / leaf)
        index = HOST / "ledger/compact-indexes"
        mkdir(index, 0o555, 0, 0)
        mkdir(index / "226", 0o555, 0, 0)
        mkdir(index / "227", 0o555, 0, 0)
        for r in d["bindings"]:
            target=Path(r['destination'])
            if target.is_relative_to(VISIBLE):
                site=alias['backing_target'](r['destination'])
                assert site.parent.resolve(strict=True)==site.parent
                site.touch(mode=0o400,exist_ok=False)
            else:assert target==Path(r['path']) and target.exists()
        for item in d["metadata_aliases"]:
            assert item["original"] == d["checkpoint_names"]
            raise AssertionError('no metadata alias is permitted')
        guarddir = KIT / "guard"
        mkdir(guarddir, 0o700, 0, 0)
        sealed=save(KIT/"scope.json",d)
        assert bound(sealed)==bound(selected["scope"])==d
        anchor=alias['baseline']()
        assert original==anchor['original_host']
        anchor_ref=save(KIT/'backing.json',anchor)
        mkdir(KIT/'bootstrap-proof',0o2750,0,1000)
        host=runpy.run_path(str(KIT/'host_namespace.py'))
        captured=host['capture']()
        assert captured['boot_id']==boot and captured['controller_mount_namespace']==anchor['host_namespace']
        bootstrap_ref=save(KIT/'bootstrap-scope.json',dict(schema='foundation-227-98265248-private-bootstrap-scope-v4',
            scope=sealed,backing=anchor_ref,boot_id=boot,host_mount_namespace=anchor['host_namespace'],host_controller=captured))
        settings = [
            "Type=exec",
            "RemainAfterExit=yes",
            "User=0",
            "Group=0",
            "CapabilityBoundingSet="+alias["M"]["CAPABILITY_NAMES"],
            "AmbientCapabilities="+alias["M"]["CAPABILITY_NAMES"],
            f"AllowedCPUs={CPU}",
            f"CPUAffinity={CPU}",
            "MemoryMax=2G",
            "MemorySwapMax=0",
            "TasksMax=48",
            f"RuntimeMaxSec={LIMITS['maximum_seconds']}",
            "KillMode=control-group",
            "OOMPolicy=kill",
            "PrivateNetwork=yes",
            "NoNewPrivileges=yes",
            "ProtectSystem=strict",
            "PrivateDevices=yes",
            *private_properties(d),
            f"LimitFSIZE={LIMIT}",
            "UMask=0077",
            "Restart=no",
            f"StandardOutput=append:{KIT}/stdout",
            f"StandardError=append:{KIT}/stderr",
        ]
        launch_id=None
        try:
            SELECTOR["deadline"](selected)
            assert 0<=time.time()-native["recorded_unix_seconds"]<90
            assert alias['baseline']()==anchor
            host['recheck'](captured)
            assert ref(KIT/'bootstrap-scope.json')==bootstrap_ref
            systemd(UNIT, settings, ["/usr/bin/python3", "-IB", __file__, "bootstrap", sealed["sha256"],anchor_ref['sha256'],bootstrap_ref['sha256']])
            launch_id=props(UNIT,["InvocationID"])["InvocationID"]
            assert re.fullmatch("[0-9a-f]{32}",launch_id) and int(launch_id,16)
            ready_file = HOST / "receipts/ready.json"
            ready = until(lambda: json.loads(ready_file.read_bytes()) if ready_file.exists() else None, 15)
            owner = props(
                UNIT,
                [
                    "ActiveState",
                    "InvocationID",
                    "MainPID",
                    "AllowedCPUs",
                    "MemoryMax",
                    "MemorySwapMax",
                    "ControlGroup",
                ],
            )
            assert owner == {
                "ActiveState": "active",
                "InvocationID": ready["invocation"],
                "MainPID": str(ready["pid"]),
                "AllowedCPUs": str(CPU),
                "MemoryMax": str(2 << 30),
                "MemorySwapMax": "0",
                "ControlGroup": "/system.slice/" + UNIT,
            }
            assert ready["scope_sha256"]==sealed["sha256"] and ready["invocation"]==launch_id
            assert Path(f"/proc/{ready['pid']}/ns/mnt").stat().st_ino==ready["namespace"]!=Path('/proc/1/ns/mnt').stat().st_ino
            assert ready['privileges_dropped'] is True
            private=bound(ready['private_propagation'])
            host['recheck'](captured)
            assert ready['private_propagation']==ref(KIT/'bootstrap-proof/private.json')
            assert bound(ready['private_propagation'])['bootstrap_scope']==bootstrap_ref
            assert private['scope_sha256']==sealed['sha256'] and private['backing_sha256']==anchor_ref['sha256']
            assert private['invocation']==launch_id and private['pid']==ready['pid']
            alias['M']['validate_private_root'](private,alias['M']['namespace_identity'](Path('/proc',str(ready['pid']),'ns/mnt')))
            proof=alias['observe'](anchor,ready['pid'])
            held=alias['observe_held'](d['bindings'],ready['pid'])
            assert proof==ready['alias'] and alias['baseline']()==anchor
            assert proof['mount_namespace']['inode']==ready['namespace']
            plan = save(
                KIT / "guard-plan.json",
                {
                    "schema": "jetstreamer-horizon-standalone-guard-plan-v1",
                    "unit": UNIT,
                    "invocation_id": ready["invocation"],
                    "filesystem": "/home/ubuntu",
                    "minimum_free_bytes": quote["minimum_free_bytes"],
                    "worker_root": str(HOST),
                    "maximum_root_physical_bytes": LIMITS['root_physical_bytes'],
                    "maximum_worker_vmas": 3500000,
                    "receipt_directory": str(guarddir),
                },
            )
            guard = d["guard"]
            argv = [
                guard["path"],
                plan["path"],
                "--plan-sha256",
                plan["sha256"],
                "--self-sha256",
                guard["sha256"],
            ]
            cmd(argv + ["--validate-plan-only"])
            systemd(
                GUARD_UNIT,
                [
                    "Type=exec",
                    f"AllowedCPUs={GUARD_CPU}",
                    f"CPUAffinity={GUARD_CPU}",
                    "MemoryMax=1G",
                    "MemorySwapMax=0",
                    "RuntimeMaxSec=20",
                ],
                argv,
                wait=True,
            )
            [sample_path] = guarddir.glob("sample-*.json")
            sample = bound(ref(sample_path))
            assert (sample["producer_invocation_id"], sample["plan_sha256"], sample["guard_sha256"]) == (
                ready["invocation"],
                plan["sha256"],
                guard["sha256"],
            )
            assert (
                sample["producer_stop_enabled"]
                and sample["trip_reason"] is None
                and sample["workers"] == []
                and not sample["root_physical_observation"]["exceeds_budget"]
            )
            assert sample["maximum_root_physical_bytes"]==LIMITS["root_physical_bytes"]
            assert sample["minimum_free_bytes"]==quote["minimum_free_bytes"]
            assert sample["producer"]["pid"]==ready["pid"]
            assert sample["producer"]["cgroup"]=="/system.slice/"+UNIT
            guard_cursor=pid1(GUARD_UNIT,sample["guard_invocation_id"],boot)
            assert 0<=time.time()-sample["recorded_unix_seconds"]<18
            assert props(GUARD_UNIT,["MainPID","ControlPID","ControlGroup","Job"])==dict(MainPID="0",ControlPID="0",ControlGroup="",Job="")
            assert alias['baseline']()==anchor and alias['observe'](anchor,ready['pid'])==proof
            assert props(UNIT,list(owner))==owner and bound(anchor_ref)==anchor
            assert alias['observe_held'](d['bindings'],ready['pid'])==held
            verified_alias=save(KIT/'verified-alias.json',dict(anchor=anchor_ref,proof=proof,held=held,
                                invocation=launch_id,scope=sealed,private_propagation=ready['private_propagation']),0o400)
            release_ref=save(KIT / "release.json", {"ready": ready, "guard_sample": ref(sample_path)})

            def result():
                fields = props(UNIT, ["SubState", "ExecMainStatus", "Result", "InvocationID", "MainPID"])
                return fields if fields["SubState"] in ("exited", "failed", "dead") else None

            done = until(result, LIMITS['copy_and_exec_timeout_seconds']+20)
            assert done == {
                "SubState": "exited",
                "ExecMainStatus": "0",
                "Result": "success",
                "InvocationID": ready["invocation"],
                "MainPID": "0",
            }, done
        finally:
            active=props(UNIT,["InvocationID","ActiveState"])
            if launch_id and active["ActiveState"]=="active" and active["InvocationID"]==launch_id:
                cmd(["systemctl","stop",UNIT])
        for unit in (UNIT,GUARD_UNIT):
            assert props(unit,["MainPID","ControlPID","ControlGroup","Job"])==dict(MainPID="0",ControlPID="0",ControlGroup="",Job="")
            assert not Path("/sys/fs/cgroup/system.slice",unit).exists()
        observed = bound(ref(KIT / "stdout"))
        assert observed["invocation"] == owner["InvocationID"] and not observed["worker_started"]
        assert not list((HOST / "output").iterdir())
        assert not any(
            str(HOST) in line.split()[4] for line in Path("/proc/self/mountinfo").read_text().splitlines()
        )
        success=pid1(UNIT,launch_id,boot)
        assert guard_cursor==pid1(GUARD_UNIT,sample["guard_invocation_id"],boot)
        assert bound(admission)==quote and bound(sealed)==d
        assert ref(d["worker"]["path"])==d["worker"] and ref(d["node"]["path"])==d["node"]
        assert CONTRACT["held_rows"]()==d["bindings"]
        for file in ("stdout","stderr"):
            path=KIT/file
            assert path.resolve()==path and path.stat().st_uid==0 and path.stat().st_nlink==1
            path.chmod(0o400)
        assert (KIT/'stderr').stat().st_size==0
        assert alias['baseline']()==anchor and proof==observed['alias']==bound(verified_alias)['proof']
        assert alias['replay'](anchor,proof)
        saved=HOST.stat()
        assert saved.st_dev==KIT.stat().st_dev and HOST.resolve()==HOST and saved.st_uid==1000
        retained=KIT/'consumed-fixture-root'
        assert not os.path.lexists(retained)
        alias['retain'](HOST,retained,saved)
        assert original==alias['check_original']()
        assert not os.path.lexists(HOST) and os.path.samestat(saved,retained.stat())
        drain={
                        "schema": "foundation-227-98265248-retained-namespace-drain-v4",
                        "utc": datetime.datetime.now(datetime.UTC).isoformat(),
                        "scope": sealed,
                        "parent_verified_drain":d['source']['parent_verified_drain'],
                        "resources":LIMITS,
                        "kernel_worker_execve_errno":"EACCES",
                        "bootstrap_copy_completed_before_denial":True,
                        "bank_witness":False,
                        "retained_fixture_root":str(retained),
                        "host_retry_root_absent":True,"private_alias_drained":True,
                        "original_host_preserved":True,"alias":verified_alias,
                        "fit": admission,
                        "invocation": ready["invocation"],
                        "guard": ref(sample_path),
                        "private_propagation": ready["private_propagation"], "bootstrap_scope": ready["bootstrap_scope"],
                        "privileges_dropped": True,
                        "guard_drained": True,
                        "producer_drained": True,
                        "pid1_success_cursor": success,
                        "guard_invocation":sample['guard_invocation_id'],
                        "guard_pid1_success_cursor":guard_cursor,
                        "worker_acceptance":selected['worker_acceptance'],
                        "guard_plan":plan,"release":release_ref,"boot_id":boot,
                        "retained_inode":saved.st_ino,"retained_device":saved.st_dev,
                        "node": d["node"],
                        "worker": d["worker"],
                        "stdout": ref(KIT / "stdout"),
                        "stderr": ref(KIT / "stderr"),
                        "worker_started": False,
                        "production_admitted": False,
                        "publication_authorized": False,
                    }
        CONTRACT["denial_fields"](drain,d,sealed,sample,observed)
        print(json.dumps(save(KIT/"verified-drain.json",drain,0o400)))


if __name__ == "__main__":
    assert __debug__ and Path(__file__).resolve()==KIT/'fixture.py'
    if len(sys.argv) in (5,6) and sys.argv[1]=="qualify":
        launch(sys.argv[2],CONTRACT['pin'](sys.argv[3],sys.argv[4]),sys.argv[5] if len(sys.argv)==6 else None)
    elif len(sys.argv)==5 and sys.argv[1]=="bootstrap":
        bootstrap(sys.argv[2],sys.argv[3],sys.argv[4])
    elif len(sys.argv)==5 and sys.argv[1]=="inside":
        inside(sys.argv[2],sys.argv[3],sys.argv[4])
    else:
        raise SystemExit("qualify SOURCE_SHA REPORT_PATH REPORT_SHA [COMPLETED253_SHA] or bootstrap/inside SCOPE_SHA BACKING_SHA BOOTSTRAP_SHA")
