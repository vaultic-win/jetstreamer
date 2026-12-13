"""Qualify the exact epoch 227 inert guarded layout and seal its replay profile."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import time

KIT = Path(__file__).resolve().parent
BASE = Path("/var/lib/jetstreamer")
DEPLOYED = BASE / "horizon227-checkpoint-98265248-retained-fixture-tools-v7-eof5-postguardfailure"
FIXTURE = BASE / "horizon227-checkpoint-98265248-retained-startup-fixture-v7"
PROFILE = BASE / "horizon227-checkpoint-98265248-retained-production-v7"
RUNTIME_INPUTS = BASE / "horizon227-checkpoint-98265248-retained-runtime-inputs-v1"
C = runpy.run_path(str(KIT/"contract.py"))
M = C["M"]
NAMESPACE = C["NEGATIVE"]
LOCK = BASE/"horizon-seven-publication-controller-v222/cycle.lock"
PREFIX = "foundation-epoch227-checkpoint-98265248"
UNIT = "horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service"
TIMER = "qa-227-checkpoint-98265248-retained-fixture-guard-v7.timer"
GUARD_UNIT = TIMER.removesuffix(".timer") + ".service"
VISIBLE = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1')
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7")
HOME = 16 << 20
PRODUCER_RAM = 512 << 20
GUARD_RAM = 1 << 30
CONTROLLER_RAM = 512 << 20
FIXTURE_CPUS = {38, 44}
STARTUP_DEADLINE = 90
RUNTIME = 120
WINDOW = 210


def operations(support):
    def run(*args,timeout):
        return subprocess.check_output(args,text=True,timeout=timeout).strip()
    return dict(ref=C["ref"],bound=C["bound"],props=support["props"],run=run)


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
            assert target in metadata or target.is_relative_to(VISIBLE / "ledger"), target
            target = C["backing_target"](str(target))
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
        assert {"ro","noexec"}.issubset(mounts[target]) and "rw" not in mounts[target], target
        assert stamp(proc / "root" / target.lstrip("/")) == row["stamp"], target


def checked_assets(ops, support):
    ref,bound=ops['ref'],ops['bound']
    assets=bound(ref(KIT/'asset-bindings.json'))
    expected=set(C["GUARD_FILES"])|set(C["IMMUTABLE"])|{
        "inert","profile-inputs.json","layout-intent.json","capability.json","guard-link.json","source-publication.json","prerequisite-binding.json","controls-binding.json","previous-controls-binding.json",*C['ADMISSION_FILES']}
    assert set(assets)==expected
    assert assets["inert"]==C["INERT"]["sha256"]
    assert all(assets[k]==h for k,h in C["GUARD_FILES"].items())
    seal=bound(ref(KIT/"deployment-seal-receipt.json"))
    assert seal["destination"]==str(DEPLOYED) and seal["sealer_sha256"]==C["SEALER_SHA"]
    assert seal["publication_authorized"] is seal["replay_launch_authorized"] is False
    assert len(seal["members"])==len(assets)+1
    assert {m["name"]:m["sha256"] for m in seal["members"]}==dict(assets,**{"asset-bindings.json":ref(KIT/"asset-bindings.json")["sha256"]})
    for name,digest in assets.items():
        st=(KIT/name).lstat()
        assert st.st_uid==0 and st.st_nlink==1 and st.st_mode & 0o7777 == (0o555 if name=="inert" else 0o444)
        assert ref(KIT/name)["sha256"]==digest
    guard_link=bound(ref(KIT/"guard-link.json"))
    ref_a=guard_link["acceptance"]
    p,prior,old,accepted,guard=C["accepted_inputs"](ref_a["sha256"])
    assert accepted == ref_a and guard == guard_link["guard"]
    source=bound(ref(KIT/"source-publication.json"))
    assert source["remote_contained"] is True and source["guard_acceptance"]==ref_a and source["prerequisites"]==C["prerequisite_ref"]()
    assert source["operator_hashes"]=={n:assets[n] for n in C["IMMUTABLE"]}
    assert source["guard_inputs"]==C["GUARD_FILES"]
    draft=bound(ref(KIT/"profile-inputs.json"))
    assert draft==C["profile_draft"](p,prior,old,accepted,guard)
    scope=bound(p["namespace_scope"])
    assert support['read'](ref(KIT/'capability.json'))==scope['expected_capability']
    intent=bound(ref(KIT/'layout-intent.json'))
    assert intent['inputs']==draft['inputs'] and intent['root']==str(ROOT)
    assert intent['initial_empty']==['scratch','output','ledger/compact-indexes/226','ledger/compact-indexes/227']
    C["published"](source)
    return ref(KIT/'asset-bindings.json'),draft,intent


def make_layout(ops, support, intent):
    assert not ROOT.exists(), 'compiled ROOT must be absent; retain earlier fixture separately'
    C["namespace_recheck"]()
    ROOT.mkdir(mode=0o700)
    paths=[ROOT/'state',ROOT/'ledger',*(ROOT/p for p in intent['initial_empty'])]
    for path in paths:path.mkdir(mode=0o700,parents=True,exist_ok=True)
    for path in sorted(ROOT.rglob("*"),key=lambda p:-len(p.parts)):
        assert path.is_dir() and path.resolve()==path
        os.chown(path,1000,1000)
        path.chmod(0o700)
    os.chown(ROOT,1000,1000)
    ROOT.chmod(0o700)
    layout=intent | {'alias_anchor':C['baseline'](),'schema':'foundation-epoch227-98265248-retained-fixture-layout-v2','root_identity':identity(ROOT,stable=False),'preserved_state':state_inventory(ROOT)}
    support['document'](FIXTURE/'fixture-layout.json',layout)
    validate_home(layout,ROOT)
    return layout


def producer_drained(ops, invocation):
    fields = ops["props"](UNIT, "ActiveState,MainPID,ControlPID,ControlGroup,Job")
    assert fields == {"ActiveState": "inactive", "MainPID": "0", "ControlPID":"0", "ControlGroup": "", "Job": ""}
    assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
    item = json.loads(ops["run"]("/usr/bin/journalctl", "-b", "--no-pager", "-n", "1", "-o", "json",
        "_PID=1", "_UID=0", f"UNIT={UNIT}", f"INVOCATION_ID={invocation}",
        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448", timeout=20))
    assert (item["UNIT"], item["INVOCATION_ID"]) == (UNIT, invocation)
    assert item["MESSAGE_ID"]=="7ad2d189f7e94e70a38c781354912448" and item["_PID"]=="1" and item["_UID"]=="0"
    return item["__CURSOR"]


def assert_drained(ops):
    fields = "ActiveState,MainPID,ControlPID,ControlGroup,Job"
    for unit in (UNIT, GUARD_UNIT):
        assert ops["props"](unit, fields) == {"ActiveState": "inactive", "MainPID": "0", "ControlPID":"0", "ControlGroup": "", "Job": ""}, unit
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    assert ops["props"](TIMER, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}


def run_fixture(ops, support, fit_ref, layout):
    GUARD = C["bound"](C["ref"](KIT/"guard-link.json"))["guard"]
    fit = ops["bound"](fit_ref)
    assert fit["fixture_assets"] == ops["ref"](KIT / "asset-bindings.json")
    assert fit["schema"] == "foundation-epoch227-98265248-retained-inert-fixture-fit-v2"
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
        target = C["backing_target"](row["target"])
        if row["source"] != row["target"] and not target.exists():
            target.touch(mode=0o444, exist_ok=False)
            artifacts[target] = identity(target)

    runner = ops["ref"](KIT / "epoch227_checkpoint_startup.py")
    issuer_ref = ops["ref"](KIT / "epoch227_split_startup.py")
    issuer = support["load_issuer"]({"issuer": issuer_ref})
    command = support["inert_command"]()
    plan = support["document"](FIXTURE / "runner-plan.json", {
        "schema": PREFIX + "-retained-startup-v7", "unit": UNIT, "run_root": str(VISIBLE),
        "startup_seconds": STARTUP_DEADLINE, "argv": command, "node_sha256": ops["ref"]("/usr/bin/bash")["sha256"],
        "minimum_free_bytes": fit["minimum_free_bytes"], "guard_plan_path": str(FIXTURE / "guard-plan.json"),
        "guard_sha256": GUARD["sha256"], "release_root": str(FIXTURE / "startup"),
    }, 0o444)
    scratch_module=runpy.run_path(str(KIT/'scratch_bootstrap.py'))
    scratch_plan=support['document'](FIXTURE/'scratch-bootstrap-plan.json',scratch_module['plan'](
        ops['ref'](FIXTURE/'fixture-layout.json'),layout,runner,plan,ops['ref'](KIT/'scratch_bootstrap.py'),
        Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'inert'),0o444)
    settings = support["startup_settings"]() + [
        "--property=PrivateNetwork=yes", f"--property=MemoryMax={PRODUCER_RAM}",
        f"--property=RuntimeMaxSec={RUNTIME}", "--property=KillMode=control-group",
        f"--property=ReadOnlyPaths={VISIBLE}/ledger/compact-indexes",
        *(f"--property=BindReadOnlyPaths={row['source']}:{row['target']}" for row in layout["inputs"]),
        *(f"--property=NoExecPaths={row['target']}" for row in layout["inputs"]),
    ]
    child = None
    timer_armed = False
    inv = None
    try:
        assert 0<=time.time()-fit["recorded_unix_seconds"]<90
        assert time.time()+WINDOW<fit["complete_fit"]["report_deadline_unix"]
        child = subprocess.Popen(["/usr/bin/systemd-run", "--quiet", "--wait", "--collect", f"--unit={UNIT}",
            *settings, "--", "/usr/bin/python3", "-IB", str(KIT/"scratch_bootstrap.py"), "mount", scratch_plan["path"], scratch_plan["sha256"]])
        support["wait"]((receipts / "startup-ready.json").is_file, 12, "inert runner did not announce readiness")
        inv = issuer.producer_identity(UNIT)
        iid = inv["producer_invocation_id"]
        proc = Path("/proc") / str(inv["main_pid"])
        observed_alias = C["capture_alias"](proc, layout)
        observed_mounts(proc, layout["inputs"])
        alias_proof = C["private_alias"](proc, layout, observed_alias)
        alias_ref = support['document'](FIXTURE/'private-alias.json',dict(
            unit=UNIT,invocation=iid,anchor=layout['alias_anchor'],proof=alias_proof,
            observation=ops['ref'](FIXTURE/'private-alias-observation.json'),
            prerequisites=C['prerequisite_ref'](),publication_authorized=False))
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
            "--property=Type=oneshot", "--property=AllowedCPUs=44", "--property=CPUAffinity=44",
            f"--property=MemoryMax={GUARD_RAM}", "--property=MemorySwapMax=0",
            "--property=TimeoutStartSec=20", "--property=StartLimitIntervalSec=0",
            GUARD["path"], guard_plan["path"], "--plan-sha256", guard_plan["sha256"], "--self-sha256", GUARD["sha256"])
        timer_armed = True
        released = issuer.issue(guard_plan, GUARD, runner, plan, TIMER, FIXTURE / "startup")
        assert released["producer"] == inv
        sample = support["wait"](lambda: support["worker_sample"](iid, guard_plan, issuer, {"worker": worker_ref}),
                                 12, "guard did not sample the exact inert executable")
        permit = support["allow_exit"](issuer,inv,guard_plan,released,sample,GUARD)
        timer_armed = False
        assert child.wait(timeout=25) == 0
        cursor = producer_drained(ops, iid)
        assert_drained(ops)
        paths = (receipts / "startup-ready.json", receipts / "startup-consumed.json", ROOT / "output/finished")
        assert paths[-1].read_bytes() == b"closed\n"
        assert all(stamp(Path(row["source"])) == row["stamp"] for row in layout["inputs"])
        retained = support["preserve"](paths,worker,worker_ref,artifacts)
        validate_home(layout, ROOT)
        return support["document"](FIXTURE / "startup-fixture.json", {
            "schema": PREFIX + "-retained-startup-fixture-v7",
            "private_alias": alias_ref, "allow_exit": permit, "retention": retained, "inert_binary": C["INERT"],
            "runner_sha256": runner["sha256"], "issuer_sha256": issuer_ref["sha256"], "guard": GUARD,
            "fixture_drained": True, "actual_historical_worker_started": False, "initial_output_empty": True,
            "invocation": iid, "guard_plan": guard_plan, "first_protected_worker": sample, "release": released,
            "scratch_bootstrap":scratch_plan,"readonly_input_count": len(layout["inputs"]), "fixture_layout": ops["ref"](FIXTURE / "fixture-layout.json"),
            "original_run_root_reusable": True, "fixture_fit": fit_ref, "producer_pid1_success_cursor": cursor,
        })
    finally:
        if child is not None and child.poll() is None:
            owner = ops["props"](UNIT, "InvocationID,ExecStart")
            if inv is None:
                # No verified producer identity: let the bounded lease expire; do not target an unknown owner.
                child.wait(timeout=RUNTIME+5)
            else:
                assert owner["InvocationID"] == inv["producer_invocation_id"]
                runpy.run_path(str(KIT/"startup_cleanup.py"))["command"](owner,inv,UNIT,ops["ref"](KIT/"scratch_bootstrap.py"),scratch_plan)
                support["run"]("/usr/bin/systemctl", "stop", UNIT)
                child.wait(timeout=30)
        # Keep the guard armed until the exact producer is physically gone.
        producer_state=ops["props"](UNIT,"MainPID,ControlPID,ControlGroup,Job")
        assert producer_state==dict(MainPID="0",ControlPID="0",ControlGroup="",Job="")
        assert not (Path("/sys/fs/cgroup/system.slice")/UNIT).exists()
        if timer_armed:
            if support["props"](TIMER,"ActiveState")["ActiveState"]=="active":
                issuer.require_guard_timer(TIMER,GUARD,guard_plan)
                support["run"]("/usr/bin/systemctl", "stop", TIMER)
            support["wait"](support["guard_drained"], 25, "fixture guard did not drain")


def profile_from_fixture(ops, support, fixture_ref, draft, layout):
    GUARD = draft["guard"]
    name = PREFIX + "-retained-startup-fixture-v7"
    fixture = ops["bound"](fixture_ref)
    assert fixture_ref["path"] == str(FIXTURE / "startup-fixture.json")
    assert fixture["schema"] == name and fixture["guard"] == GUARD
    assert fixture["fixture_drained"] is fixture["original_run_root_reusable"] is True
    assert fixture["actual_historical_worker_started"] is False and fixture["readonly_input_count"] == 7
    assert fixture["fixture_layout"] == ops["ref"](FIXTURE / "fixture-layout.json")
    assert fixture["producer_pid1_success_cursor"] == producer_drained(ops, fixture["invocation"])
    alias_ref=fixture['private_alias']
    assert alias_ref==ops['ref'](FIXTURE/'private-alias.json')
    alias=ops['bound'](alias_ref)
    assert alias['unit']==UNIT and alias['invocation']==fixture['invocation']
    assert alias['anchor']==layout['alias_anchor'] and alias['prerequisites']==C['prerequisite_ref']()
    assert alias['publication_authorized'] is False
    assert alias['observation']==ops['ref'](FIXTURE/'private-alias-observation.json')
    assert C['A']['validate'](alias['anchor'],ops['bound'](alias['observation']))==alias['proof']
    assert C['A']['replay'](alias['anchor'],alias['proof'])
    validate_home(layout, ROOT)
    assert C['A']['check_original']()==layout['alias_anchor']['original_host']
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

    assert fixture["inert_binary"] == C["INERT"]
    permit=ops["bound"](fixture["allow_exit"])
    assert fixture["allow_exit"]["path"]==str(FIXTURE/"startup"/fixture["invocation"]/"allow-exit.json")
    assert permit["producer"]==release["producer"] and permit["timer"]==release["timer"]
    assert permit["timer_drained"] is permit["guard_drained"] is True and permit["guard_plan"]==plan_ref
    assert permit["inert_child_finished"]["sha256"]==ops["ref"](FIXTURE/"finished")["sha256"]
    assert permit["active_sample"]==fixture["first_protected_worker"]
    checked = permit["verified_guard_samples"]
    assert len(checked)>=2 and release["source_sample"] in checked.values()
    assert permit["active_sample"]["sha256"] in {r["sha256"] for r in checked.values()}
    retained = ops["bound"](fixture["retention"])
    assert retained["producer_restarted"] is False and len(retained["files"])==8
    intent = ops["bound"](retained["intent"])
    assert intent["original_root"]==str(ROOT) and intent["files"]==retained["files"]
    assert intent["retained"]==str(FIXTURE/"inert-originals")
    assert all(stamp(Path(row["source"]))==row["stamp"] for row in layout["inputs"])
    assert (FIXTURE/"startup-ready.json").read_bytes()==(FIXTURE/"inert-originals/receipts/startup-ready.json").read_bytes()
    assert release["ready"]["sha256"]==ops["ref"](FIXTURE/"startup-ready.json")["sha256"]
    consumed=ops["bound"](ops["ref"](FIXTURE/"startup-consumed.json"))
    assert consumed==dict(sample=release["published_sample"],plan=ops["ref"](FIXTURE/"runner-plan.json"))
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


def admit_fixture(action, ops, support, inputs, report, completion253):
    ref,bound,props=(ops[key] for key in ('ref','bound','props'))
    assets,draft,intent=inputs
    GUARD=draft["guard"]
    C["namespace_recheck"]()
    release_ref=M['native'](bound); release=bound(release_ref)
    reviewed=M['review'](C['SOURCE_CHECKOUT'](),report,bound,C['closed'],completion253,RUNTIME)
    assert reviewed['proof']['roster']==release['roster']
    assert ref(release['roster']['path'])==release['roster']
    folder=BASE/("horizon262-foundation-roster-227-98265248-retained-inert-"+str(time.time_ns()))
    census=json.loads(ops['run'](release['roster']['path'],str(folder),'--active-census-ready-226',timeout=100))
    roster=bound(census)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit=M['live'](roster,KIT,FIXTURE_CPUS,PRODUCER_RAM+GUARD_RAM+CONTROLLER_RAM,HOME+(128<<20),
                      report,bound,lambda unit,keys:props(unit,','.join(keys)),reviewed,RUNTIME)
        assert props(UNIT,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert_drained(ops)
        for unit in (GUARD_UNIT,TIMER):
            assert props(unit,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not any(os.path.lexists(p) for p in (FIXTURE,ROOT,PROFILE))
        for row in intent['inputs']:assert stamp(Path(row['source']))==row['stamp']
        data=dict(schema='foundation-epoch227-98265248-retained-inert-fixture-fit-v2',recorded_unix_seconds=time.time(),census=census,release=release_ref,fixture_assets=assets,
            reviewed=reviewed,minimum_free_bytes=roster['capacity']['required_disk_bytes']+(128<<20),margins=fit['margins'],complete_fit=fit,guard=GUARD,
            producer_memory_bytes=PRODUCER_RAM,guard_memory_bytes=GUARD_RAM,controller_memory_bytes=CONTROLLER_RAM,incremental_disk_bytes=HOME+(128<<20),
            physical_cpus=sorted(FIXTURE_CPUS|{v+64 for v in FIXTURE_CPUS}),tmpfs_virtual_bytes=160<<30,tmpfs_physical_within_producer_memory=True,
            admission_issued=action=='qualify',replay_admitted=False,publication_authorized=False)
        if action=='quote':return data
        FIXTURE.mkdir(mode=0o755);FIXTURE.chmod(0o755)
        fit_ref=support['document'](FIXTURE/'fixture-fit.json',data)
        layout=make_layout(ops,support,intent)
        validate_bindings(layout['inputs'],ROOT,RUNTIME_INPUTS/'epoch-hashes.txt',Path(draft['bootstrap']['path']))
        assert 0<=time.time()-roster['recorded_unix_seconds']<90 and time.time()+WINDOW<fit['report_deadline_unix']
        fixture=run_fixture(ops,support,fit_ref,layout)
        profile=profile_from_fixture(ops,support,fixture,draft,layout)
        return {'fit':fit_ref,'fixture':fixture,'profile':profile,'replay_admitted':False}


def main():
    assert os.geteuid()==0 and __debug__ and KIT==DEPLOYED
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("qualify","quote","profile"))
    cli.add_argument("--report",type=Path)
    cli.add_argument("--report-sha256")
    cli.add_argument("--completion253")
    args=cli.parse_args()
    action=args.action
    assert (action!="profile")==bool(args.report)==bool(args.report_sha256)
    if action=="profile":assert not args.completion253
    support=runpy.run_path(str(KIT/'fixture_support.py'))
    ops=operations(support)
    inputs=checked_assets(ops,support)
    with (KIT/'deployment-seal-receipt.json').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if action=='profile':
            _,draft,_=inputs;layout=ops['bound'](ops['ref'](FIXTURE/'fixture-layout.json'))
            result=profile_from_fixture(ops,support,ops['ref'](FIXTURE/'startup-fixture.json'),draft,layout)
        else:result=admit_fixture(action,ops,support,inputs,C["pin"](args.report,args.report_sha256),
                                  args.completion253)
    print(json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    main()
