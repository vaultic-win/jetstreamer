"""Exercise guarded startup in an inert process using an admitted fixture."""

import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

assert os.geteuid() == 0 and __debug__ and len(sys.argv) == 4
lock_fd = int(sys.argv[3])
lock_path = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock")
assert os.path.samestat(os.fstat(lock_fd), lock_path.stat())
fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
fit_path=Path('/var/lib/jetstreamer/horizon230-99625903-retained-fixture-preflight-v1/fixture-fit.json')
assert fit_path.stat().st_uid==0 and not fit_path.stat().st_mode&0o222
fit_raw=fit_path.read_bytes()
assert hashlib.sha256(fit_raw).hexdigest()==sys.argv[2]
fit=json.loads(fit_raw)
assert fit["schema"]=="foundation-epoch230-99625903-inert-fixture-fit-v1"
assert 0<=time.time()-fit["recorded_unix_seconds"]<=90
assert str(Path(sys.argv[1])) == fit["fixture_assets"]["fixture_support.py"]["path"]
assert fit["production_authorized"] is False and min(fit["margins"].values())>=0
for name, binding in fit['fixture_assets'].items():
    path=Path(binding['path'])
    assert path.name==name and path.stat().st_uid==0 and not path.stat().st_mode&0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest()==binding['sha256']

for name, earlier in fit["owners"].items():
    fields="ActiveState,InvocationID,MainPID,ControlGroup"
    raw=subprocess.check_output(["systemctl","show",name,"-p",fields],text=True,timeout=8)
    state=dict(line.split("=",1) for line in raw.splitlines())
    assert all(state[key]==earlier[key] for key in state),name
launcher_path=Path(sys.argv[1])
spec=importlib.util.spec_from_file_location("launch", launcher_path)
launch=importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
scope = {"guard_reference": fit["guard"]}
assets=Path('/var/lib/jetstreamer/horizon230-99625903-retained-guard-tools-v1')
state=Path('/var/lib/jetstreamer/horizon230-99625903-retained-startup-fixture-v1')
root=launch.ROOT
unit=launch.UNIT
guard_name="qa-230-99625903-retained-fixture-guard-v1"
assert fit["guard"] == scope["guard_reference"]
assert not root.exists() and not state.exists()
assert launch.props(unit,"ActiveState,MainPID,ControlGroup,Job")==dict(
    ActiveState="inactive",MainPID="0",ControlGroup="",Job="")
assert os.statvfs(root.parent).f_bavail * os.statvfs(root.parent).f_frsize >= fit['minimum_free_bytes']
launch.STATE=state
state.mkdir(mode=0o755)
state.chmod(0o755)
(state/"startup").mkdir(mode=0o755)
(state/"startup").chmod(0o755)
(state/"guard-receipts").mkdir(mode=0o700)
root.mkdir(mode=0o700)
os.chown(root,1000,1000)
for leaf in ("scratch","output","receipts","state","ledger"):
    directory=root/leaf
    directory.mkdir(mode=0o700)
    os.chown(directory,1000,1000)
worker=root/"ledger/historical-worker"
worker_ref=launch.publish(worker,(assets/"inert").read_bytes(),0o555)
(root/"ledger/compact-indexes").mkdir()
layout_ref = fit["fixture_assets"]["fixture-layout.json"]
layout = launch.read(layout_ref)
inputs = layout["inputs"]
index_paths = []
for row in inputs:
    target = Path(row["target"])
    assert target.is_relative_to(root/"ledger/compact-indexes")
    target.parent.mkdir(exist_ok=True)
    target.touch(mode=0o444,exist_ok=False)
    index_paths.append(target)
command=["/usr/bin/bash","-e","-c",
         'test -z "$(ls -A "$1/output")"; test -z "$(ls -A "$1/state")"; test -z "$(ls -A "$1/scratch")"; mkdir -p "$1/scratch/.historical-runtime"; cp "$1/ledger/historical-worker" "$1/scratch/.historical-runtime/historical-worker"; "$1/scratch/.historical-runtime/historical-worker" 8; printf "closed\n" >"$1/output/finished"',
         "fixture",str(root)]
runner=launch.ref(assets/"epoch227_checkpoint_startup.py")
issuer_ref=launch.ref(assets/"epoch227_split_startup.py")
issuer=launch.load_issuer({"issuer":issuer_ref})
plan=launch.document(state/"runner-plan.json",
    dict(schema="foundation-epoch230-retained-99625903-split-startup-v1",unit=unit,run_root=str(root),startup_seconds=90,
        argv=command,node_sha256=launch.ref(Path("/usr/bin/bash"))["sha256"],
        minimum_free_bytes=fit['minimum_free_bytes'],guard_plan_path=str(state/"guard-plan.json"),
        guard_sha256=scope["guard_reference"]["sha256"],release_root=str(state/"startup")),0o444)
scope_guard=scope["guard_reference"]
settings=[s for s in launch.startup_settings({"inputs":[],"worker":worker_ref})
          if not s.startswith(("--property=MemoryMax=","--property=RuntimeMaxSec="))]
settings.append(f"--property=ReadOnlyPaths={root}/ledger/compact-indexes")
for row in inputs:
    settings.append(f'--property=BindReadOnlyPaths={row["source"]}:{row["target"]}')
child=None
timer=False
try:
    child=subprocess.Popen(["systemd-run","--quiet","--wait","--collect",f"--unit={unit}",
        *settings,"--property=PrivateNetwork=yes","--property=MemoryMax=512M","--property=RuntimeMaxSec=120",
        "/usr/bin/python3","-IB",runner["path"],plan["path"],plan["sha256"]])
    launch.wait((root/"receipts/startup-ready.json").is_file,12,"inert split runner did not announce readiness")
    started=issuer.producer_identity(unit)
    iid=started["producer_invocation_id"]
    fore=Path("/proc")/str(started["main_pid"])
    mounts={line.split()[4]:line.split()[5].split(",") for line in (fore/"mountinfo").read_text().splitlines()}
    for row in inputs:
        target = row["target"]
        assert "ro" in mounts[target] and "rw" not in mounts[target]
        info = (fore/"root"/target.lstrip("/")).stat()
        assert [info.st_dev,info.st_ino,info.st_size,info.st_ctime_ns,info.st_mtime_ns] == row["stamp"]
    guard=launch.guard_plan(fore,started,fit['minimum_free_bytes'])
    release_dir=state/"startup"/iid
    release_dir.mkdir(mode=0o755)
    release_dir.chmod(0o755)
    assert not (root/"output/finished").exists()
    launch.run("systemd-run","--quiet",f"--unit={guard_name}","--on-active=150ms","--on-unit-inactive=1s",
               "--timer-property=AccuracySec=100ms","--property=Type=oneshot",
               "--property=AllowedCPUs=57","--property=MemoryMax=256M","--property=MemorySwapMax=0",
               "--property=RuntimeMaxSec=20","--property=StartLimitIntervalSec=0",
               scope_guard["path"],guard["path"],"--plan-sha256",guard["sha256"],"--self-sha256",scope_guard["sha256"])
    timer=True
    released=issuer.issue(guard,scope_guard,runner,plan,guard_name+".timer",state/"startup")
    assert released["producer"]==started
    launch.GUARD=guard_name
    sample=launch.wait(lambda: launch.worker_sample(iid,guard,issuer,{"worker":worker_ref}),
            12,"guard did not sample the inert worker in its private namespace")
    assert child.wait(timeout=25)==0
    assert (root/"output/finished").read_bytes()==b"closed\n"
    assert launch.props(unit,"MainPID,ControlGroup,Job")==dict(MainPID="0",ControlGroup="",Job="")
    launch.run("systemctl","stop",guard_name+".timer")
    launch.wait(launch.guard_drained,25,"fixture guard failed to drain")
    timer=False
    for path in (root/"receipts/startup-ready.json",root/"receipts/startup-consumed.json",root/"output/finished"):
        launch.publish(state/path.name,path.read_bytes())
        path.unlink()
    worker.unlink()
    for index in index_paths:
        index.unlink()
    for directory in sorted({index.parent for index in index_paths}):
        directory.rmdir()
    for path in (root/"ledger/compact-indexes",*(root/part for part in ("scratch","output","receipts","state","ledger")),root):
        path.rmdir()
    accepted=launch.document(state/"startup-fixture.json",dict(
       schema="foundation-epoch230-retained-99625903-split-startup-fixture-v1",runner_sha256=runner["sha256"],
       issuer_sha256=issuer_ref["sha256"],guard=scope_guard,fixture_drained=True,
       actual_historical_worker_started=False,initial_output_empty=True,invocation=iid,guard_plan=guard,first_protected_worker=sample,
       release=released,readonly_input_count=len(inputs),fixture_layout=layout_ref,fit_sha256=sys.argv[2],original_run_root_reusable=True))
    print(json.dumps(accepted))
finally:
    if child is not None and child.poll() is None:
        launch.run("systemctl","stop",unit)
        child.wait(timeout=30)
    if timer:
        assert launch.props(unit,"MainPID,ControlGroup")==dict(MainPID="0",ControlGroup="")
        launch.run("systemctl","stop",guard_name+".timer")
        launch.GUARD=guard_name
        launch.wait(launch.guard_drained,25,"fixture guard failed to drain")
