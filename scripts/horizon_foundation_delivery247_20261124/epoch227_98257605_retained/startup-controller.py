"""Qualify the exact epoch 227 inert guarded layout and seal its replay profile."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

KIT = Path(__file__).resolve().parent
BASE = Path("/var/lib/jetstreamer")
DEPLOYED = BASE / "horizon227-checkpoint-98257605-retained-fixture-tools-v1"
FIXTURE = BASE / "horizon227-checkpoint-98257605-retained-startup-fixture-v1"
PROFILE = BASE / "horizon227-checkpoint-98257605-retained-production-v1"
RUNTIME_INPUTS = BASE / "horizon227-checkpoint-98257605-retained-runtime-inputs-v1"
GUARD = {
    "path": str(BASE / "horizon227-checkpoint-98257605-retained-guard-build-dec12-v1/output/guard"),
    "sha256": "6266b63f12370a39e9586b98c0cad5e42f3f7e792ef16ee9a94b7be48c7446b1",
}
NAMESPACE = {
    "path": '/var/lib/jetstreamer/horizon227-98257605-retained-workerless-dec12-v1/verified-drain.json',
    "sha256": "e809c24bdd651213cfb05171aebebe57fc374d54a19e26eb2a62f3411a8f8db7",
}
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
PREFIX = "foundation-epoch227-checkpoint-98257605"
UNIT = "horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service"
TIMER = "qa-227-checkpoint-98257605-retained-fixture-guard-v1.timer"
GUARD_UNIT = TIMER.removesuffix(".timer") + ".service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1")
HOME = 16 << 20
PRODUCER_RAM = 512 << 20
GUARD_RAM = 1 << 30
CONTROLLER_RAM = 512 << 20
FIXTURE_CPUS = {28, 26}
STARTUP_DEADLINE = 90
RUNTIME = 120
WINDOW = 195


class Waiting(Exception):
    """Wait for a complete accepted observation or the sealed fixture artifacts."""


def identity(path, stable=True):
    info = path.lstat()
    fields = [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]
    if stable:
        fields.extend((info.st_size, info.st_mtime_ns, info.st_ctime_ns))
    return fields


def stamp(path):
    info = path.stat()
    return [info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns, info.st_mtime_ns]


def state_inventory(root):
    state = root / "state"
    assert stat.S_ISDIR(state.lstat().st_mode) and state.resolve() == state, state
    return {str(path.relative_to(root)): identity(path) for path in (state, *sorted(state.rglob("*")))}


def validate_home(layout, root):
    assert layout["root"] == str(root)
    assert stat.S_ISDIR(root.lstat().st_mode) and root.resolve() == root
    assert identity(root, stable=False) == layout["root_identity"], "fixture root identity changed"
    assert state_inventory(root) == layout["preserved_state"], "workerless state changed"
    for name in layout["initial_empty"]:
        path = root / name
        assert path.is_relative_to(root) and path.resolve() == path
        assert path.is_dir() and not list(path.iterdir()), path
    assert not (root / "receipts").exists()
    assert not (root / "ledger/historical-worker").exists()


def validate_bindings(inputs, root, checkpoint_names, bootstrap):
    assert len(inputs) == 7 and len({row["target"] for row in inputs}) == 7
    assert all(Path(row["source"]).resolve() == Path(row["source"]) for row in inputs)
    assert all(stamp(Path(row["source"])) == row["stamp"] for row in inputs)
    for row in inputs:
        target, source = (Path(row[key]) for key in ("target", "source"))
        if source == target:
            assert target in {bootstrap, checkpoint_names, checkpoint_names.with_name("predecessor-segment.json")}, target
        else:
            metadata = {checkpoint_names, checkpoint_names.with_name("predecessor-segment.json")}
            assert target in metadata or target.is_relative_to(root / "ledger"), target
            assert target.parent.resolve() == target.parent and target.parent.is_dir(), target
            assert not target.is_symlink(), target
            if target in metadata:
                assert target.is_file() and target.stat().st_uid == 0 and not target.stat().st_mode & 0o222
                assert target.read_bytes() == source.read_bytes()
            else:
                assert not target.exists(), target


def observed_mounts(proc, inputs):
    mounts = {
        line.split()[4]: line.split()[5].split(",")
        for line in (proc / "mountinfo").read_text().splitlines()
    }
    for row in inputs:
        target = row["target"]
        assert "ro" in mounts[target] and "rw" not in mounts[target], target
        assert stamp(proc / "root" / target.lstrip("/")) == row["stamp"], target


def checked_assets(ops, support):
    ref,bound=ops['ref'],ops['bound']
    assets=bound(ref(KIT/'asset-bindings.json'))
    for name,digest in assets.items():
        assert ref(KIT/name)['sha256']==digest and not (KIT/name).stat().st_mode&0o222
    contract=runpy.run_path(str(KIT/'contract.py'))
    namespace,scope,source=contract['accepted_inputs']()
    draft=bound(ref(KIT/'profile-inputs.json'))
    assert draft==contract['profile_draft'](namespace,scope,source)
    assert support['read'](ref(KIT/'capability.json'))==scope['expected_capability']
    intent=bound(ref(KIT/'layout-intent.json'))
    assert intent['inputs']==draft['inputs'] and intent['root']==str(ROOT)
    assert intent['initial_empty']==['scratch','output','ledger/compact-indexes/226','ledger/compact-indexes/227']
    return ref(KIT/'asset-bindings.json'),draft,intent


def make_layout(ops, support, intent):
    assert not ROOT.exists(), 'compiled ROOT must be absent; retain earlier fixture separately'
    ROOT.mkdir(mode=0o700)
    paths=[ROOT/'state',ROOT/'ledger',*(ROOT/p for p in intent['initial_empty'])]
    for path in paths:path.mkdir(mode=0o700,parents=True,exist_ok=True)
    for path in [ROOT,*ROOT.rglob('*')]:os.chown(path,1000,1000);path.chmod(0o700)
    layout=intent | {'schema':'foundation-epoch227-98257605-retained-fixture-layout-v1','root_identity':identity(ROOT,stable=False),'preserved_state':state_inventory(ROOT)}
    support['document'](FIXTURE/'fixture-layout.json',layout)
    validate_home(layout,ROOT)
    return layout


def producer_drained(ops, invocation):
    fields = ops["props"](UNIT, "ActiveState,MainPID,ControlGroup,Job")
    assert fields == {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": ""}
    assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
    item = json.loads(ops["run"]("/usr/bin/journalctl", "-b", "--no-pager", "-n", "1", "-o", "json",
        "_PID=1", "_UID=0", f"UNIT={UNIT}", f"INVOCATION_ID={invocation}",
        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448", timeout=20))
    assert (item["UNIT"], item["INVOCATION_ID"]) == (UNIT, invocation)
    return item["__CURSOR"]


def assert_drained(ops):
    fields = "ActiveState,MainPID,ControlGroup,Job"
    for unit in (UNIT, GUARD_UNIT):
        assert ops["props"](unit, fields) == {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": ""}, unit
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    assert ops["props"](TIMER, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}


def run_fixture(ops, support, fit_ref, layout):
    fit = ops["bound"](fit_ref)
    assert fit["fixture_assets"] == ops["ref"](KIT / "asset-bindings.json")
    assert fit["schema"] == "foundation-epoch227-98257605-retained-inert-fixture-fit-v1"
    assert 0 <= time.time() - fit["recorded_unix_seconds"] < 90
    assert fit["admission_issued"] is True and fit["guard"] == GUARD
    assert fit["replay_admitted"] is fit["publication_authorized"] is False
    assert min(fit["margins"].values()) >= 0
    validate_home(layout, ROOT)
    assert_drained(ops)

    (FIXTURE / "startup").mkdir(mode=0o755)
    (FIXTURE / "startup").chmod(0o755)
    (FIXTURE / "guard-receipts").mkdir(mode=0o700)
    receipts = ROOT / "receipts"
    receipts.mkdir(mode=0o700)
    os.chown(receipts, 1000, 1000)
    worker = ROOT / "ledger/historical-worker"
    worker_ref = support["publish"](worker, (KIT / "inert").read_bytes(), 0o555)
    artifacts = {}
    for row in layout["inputs"]:
        target = Path(row["target"])
        if row["source"] != row["target"] and not target.exists():
            target.touch(mode=0o444, exist_ok=False)
            artifacts[target] = identity(target)

    runner = ops["ref"](KIT / "epoch227_checkpoint_startup.py")
    issuer_ref = ops["ref"](KIT / "epoch227_split_startup.py")
    issuer = support["load_issuer"]({"issuer": issuer_ref})
    command = [
        "/usr/bin/bash", "-euc",
        'test -z "$(ls -A "$1/output")"; test -z "$(ls -A "$1/scratch")"; '
        'mkdir -p "$1/scratch/.historical-runtime"; '
        'cp "$1/ledger/historical-worker" "$1/scratch/.historical-runtime/historical-worker"; '
        '"$1/scratch/.historical-runtime/historical-worker" 8; printf "closed\n" >"$1/output/finished"',
        "fixture", str(ROOT),
    ]
    plan = support["document"](FIXTURE / "runner-plan.json", {
        "schema": PREFIX + "-retained-startup-v1", "unit": UNIT, "run_root": str(ROOT),
        "startup_seconds": STARTUP_DEADLINE, "argv": command, "node_sha256": ops["ref"]("/usr/bin/bash")["sha256"],
        "minimum_free_bytes": fit["minimum_free_bytes"], "guard_plan_path": str(FIXTURE / "guard-plan.json"),
        "guard_sha256": GUARD["sha256"], "release_root": str(FIXTURE / "startup"),
    }, 0o444)
    settings = support["startup_settings"]() + [
        "--property=PrivateNetwork=yes", f"--property=MemoryMax={PRODUCER_RAM}",
        f"--property=RuntimeMaxSec={RUNTIME}", "--property=KillMode=control-group",
        f"--property=ReadOnlyPaths={ROOT}/ledger/compact-indexes",
        *(f"--property=BindReadOnlyPaths={row['source']}:{row['target']}" for row in layout["inputs"]),
        *(f"--property=NoExecPaths={row['target']}" for row in layout["inputs"]),
    ]
    child = None
    timer_armed = False
    try:
        child = subprocess.Popen(["/usr/bin/systemd-run", "--quiet", "--wait", "--collect", f"--unit={UNIT}",
            *settings, "--", "/usr/bin/python3", "-IB", runner["path"], plan["path"], plan["sha256"]])
        support["wait"]((receipts / "startup-ready.json").is_file, 12, "inert runner did not announce readiness")
        inv = issuer.producer_identity(UNIT)
        iid = inv["producer_invocation_id"]
        proc = Path("/proc") / str(inv["main_pid"])
        observed_mounts(proc, layout["inputs"])
        assert state_inventory(ROOT) == layout["preserved_state"]
        guard_plan = support["guard_plan"](proc, inv, fit["minimum_free_bytes"])
        release_dir = FIXTURE / "startup" / iid
        release_dir.mkdir(mode=0o755)
        release_dir.chmod(0o755)
        assert not list((ROOT / "output").iterdir())
        floor = os.statvfs(ROOT)
        assert floor.f_bavail * floor.f_frsize >= fit["minimum_free_bytes"]
        support["run"]("/usr/bin/systemd-run", "--quiet", f"--unit={TIMER.removesuffix('.timer')}",
            "--on-active=150ms", "--on-unit-inactive=1s", "--timer-property=AccuracySec=100ms",
            "--property=Type=oneshot", "--property=AllowedCPUs=26", "--property=CPUAffinity=26",
            f"--property=MemoryMax={GUARD_RAM}", "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=20", "--property=StartLimitIntervalSec=0",
            GUARD["path"], guard_plan["path"], "--plan-sha256", guard_plan["sha256"], "--self-sha256", GUARD["sha256"])
        timer_armed = True
        released = issuer.issue(guard_plan, GUARD, runner, plan, TIMER, FIXTURE / "startup")
        assert released["producer"] == inv
        sample = support["wait"](lambda: support["worker_sample"](iid, guard_plan, issuer, {"worker": worker_ref}),
                                 12, "guard did not sample the exact inert executable")
        assert child.wait(timeout=25) == 0
        cursor = producer_drained(ops, iid)
        support["run"]("/usr/bin/systemctl", "stop", TIMER)
        support["wait"](support["guard_drained"], 25, "fixture guard did not drain")
        timer_armed = False
        assert_drained(ops)
        paths = (receipts / "startup-ready.json", receipts / "startup-consumed.json", ROOT / "output/finished")
        assert paths[-1].read_bytes() == b"closed\n"
        for path in paths:
            support["publish"](FIXTURE / path.name, path.read_bytes())
            path.unlink()
        assert worker_ref == ops["ref"](worker)
        worker.unlink()
        for path, expected in artifacts.items():
            assert identity(path) == expected and path.stat().st_size == 0
            path.unlink()
        receipts.rmdir()
        validate_home(layout, ROOT)
        return support["document"](FIXTURE / "startup-fixture.json", {
            "schema": PREFIX + "-retained-startup-fixture-v1",
            "runner_sha256": runner["sha256"], "issuer_sha256": issuer_ref["sha256"], "guard": GUARD,
            "fixture_drained": True, "actual_historical_worker_started": False, "initial_output_empty": True,
            "invocation": iid, "guard_plan": guard_plan, "first_protected_worker": sample, "release": released,
            "readonly_input_count": len(layout["inputs"]), "fixture_layout": ops["ref"](FIXTURE / "fixture-layout.json"),
            "original_run_root_reusable": True, "fixture_fit": fit_ref, "producer_pid1_success_cursor": cursor,
        })
    finally:
        if child is not None and child.poll() is None:
            support["run"]("/usr/bin/systemctl", "stop", UNIT)
            child.wait(timeout=30)
        if timer_armed:
            support["run"]("/usr/bin/systemctl", "stop", TIMER)
            support["wait"](support["guard_drained"], 25, "fixture guard did not drain")


def profile_from_fixture(ops, support, fixture_ref, draft, layout):
    name = PREFIX + "-retained-startup-fixture-v1"
    fixture = ops["bound"](fixture_ref)
    assert fixture_ref["path"] == str(FIXTURE / "startup-fixture.json")
    assert fixture["schema"] == name and fixture["guard"] == GUARD
    assert fixture["fixture_drained"] is fixture["original_run_root_reusable"] is True
    assert fixture["actual_historical_worker_started"] is False and fixture["readonly_input_count"] == 7
    assert fixture["fixture_layout"] == ops["ref"](FIXTURE / "fixture-layout.json")
    assert fixture["producer_pid1_success_cursor"] == producer_drained(ops, fixture["invocation"])
    validate_home(layout, ROOT)
    assert_drained(ops)
    runner = ops["ref"](KIT / "epoch227_checkpoint_startup.py")
    issuer = ops["ref"](KIT / "epoch227_split_startup.py")
    assert (fixture["runner_sha256"], fixture["issuer_sha256"]) == (runner["sha256"], issuer["sha256"])
    release = fixture["release"]
    plan_ref = fixture["guard_plan"]
    assert release["guard_plan"] == plan_ref
    assert release["producer"]["unit"] == UNIT
    assert release["producer"]["producer_invocation_id"] == fixture["invocation"]
    assert plan_ref["path"] == str(FIXTURE / "guard-plan.json")
    plan = ops["bound"](plan_ref)
    assert plan["unit"] == UNIT and plan["invocation_id"] == fixture["invocation"]
    assert plan["worker_root"] == str(ROOT)
    assert release["source_sample"]["sha256"] == release["published_sample"]["sha256"]
    for binding in (release["published_sample"], fixture["first_protected_worker"]):
        sample = ops["bound"](binding)
        assert sample["plan"] == plan_ref["path"] and sample["plan_sha256"] == plan_ref["sha256"]
        assert sample["producer_invocation_id"] == fixture["invocation"]
        assert sample["guard_sha256"] == GUARD["sha256"] and sample["trip_reason"] is None
        assert sample["epoch227_split_storage"]["error"] is None
        assert sample["epoch227_split_storage"]["binding"] == plan["epoch227_split_storage"]

    if not PROFILE.exists():
        PROFILE.mkdir(mode=0o700)
    assert PROFILE.resolve() == PROFILE and PROFILE.stat().st_uid == 0
    capability_path = PROFILE / "capability.json"
    capability_raw = (KIT / "capability.json").read_bytes()
    if capability_path.exists():
        capability = ops["ref"](capability_path)
        assert capability_path.read_bytes() == capability_raw
    else:
        capability = support["publish"](capability_path, capability_raw)
    profile = draft | {
        "runner": runner, "issuer": issuer, "guard": GUARD,
        "startup_fixture": fixture_ref, "capability": capability,
    }
    assert profile["production_authorized"] is profile["publication_authorized"] is profile["launch_admitted"] is False
    target = PROFILE / "profile.json"
    if target.exists():
        reference = ops["ref"](target)
        assert ops["bound"](reference) == profile
        return reference
    return support["document"](target, profile)


def admit_fixture(action, ops, support, inputs):
    ref,bound,props=(ops[key] for key in ('ref','bound','props'))
    assets,draft,intent=inputs
    contract=runpy.run_path(str(KIT/'contract.py'))
    release_ref=contract['NATIVE'];release=bound(release_ref)
    assert ref(release['roster']['path'])==release['roster']
    fit_path=KIT/'fit.py';assert ref(fit_path)['sha256']==contract['FIT']['sha256']
    fitter=runpy.run_path(str(fit_path));fitter['live'].__globals__['KIT']=KIT
    folder=BASE/('horizon262-foundation-roster-227-98257605-retained-inert-'+str(time.time_ns()))
    census=json.loads(ops['run'](release['roster']['path'],str(folder),'--active-census-ready-226',timeout=100));roster=bound(census)
    with fitter['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit=fitter['live'](roster,KIT,FIXTURE_CPUS,PRODUCER_RAM+GUARD_RAM+CONTROLLER_RAM,HOME+(128<<20))
        assert props(UNIT,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert_drained(ops)
        assert not FIXTURE.exists() and not ROOT.exists()
        for row in intent['inputs']:assert stamp(Path(row['source']))==row['stamp']
        data=dict(schema='foundation-epoch227-98257605-retained-inert-fixture-fit-v1',recorded_unix_seconds=time.time(),census=census,release=release_ref,fixture_assets=assets,
            minimum_free_bytes=roster['capacity']['required_disk_bytes']+(128<<20),margins=fit['margins'],complete_fit=fit,guard=GUARD,
            producer_memory_bytes=PRODUCER_RAM,guard_memory_bytes=GUARD_RAM,controller_memory_bytes=CONTROLLER_RAM,incremental_disk_bytes=HOME+(128<<20),
            physical_cpus=sorted(FIXTURE_CPUS|{v+64 for v in FIXTURE_CPUS}),tmpfs_virtual_bytes=128<<30,tmpfs_physical_within_producer_memory=True,
            admission_issued=action=='qualify',replay_admitted=False,publication_authorized=False)
        if action=='quote':return data
        FIXTURE.mkdir(mode=0o755);FIXTURE.chmod(0o755)
        fit_ref=support['document'](FIXTURE/'fixture-fit.json',data)
        layout=make_layout(ops,support,intent)
        validate_bindings(layout['inputs'],ROOT,RUNTIME_INPUTS/'epoch-hashes.txt',Path(draft['bootstrap']['path']))
        fixture=run_fixture(ops,support,fit_ref,layout)
        profile=profile_from_fixture(ops,support,fixture,draft,layout)
        return {'fit':fit_ref,'fixture':fixture,'profile':profile,'replay_admitted':False}


def main():
    assert os.geteuid()==0 and __debug__ and KIT==DEPLOYED
    os.umask(0o077)
    assert sys.argv[1:] in (['qualify'],['quote'],['profile'])
    action=sys.argv[1]
    support=runpy.run_path(str(KIT/'fixture_support.py'))
    assert support['ref'](HELPER)['sha256']=='31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b'
    ops=runpy.run_path(str(HELPER));inputs=checked_assets(ops,support)
    with (KIT/'controller.lock').open('ab') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if action=='profile':
            _,draft,_=inputs;layout=ops['bound'](ops['ref'](FIXTURE/'fixture-layout.json'))
            result=profile_from_fixture(ops,support,ops['ref'](FIXTURE/'startup-fixture.json'),draft,layout)
        else:result=admit_fixture(action,ops,support,inputs)
    print(json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    main()
