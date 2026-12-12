"""Offline receipt checks for the joint E229, E230, optional E264 and E266 controls.

This is a report adapter. It cannot create replay, verifier or delivery owners.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

if not __debug__:
    raise RuntimeError("Reporting requires assertions")
V = Path("/var/lib/jetstreamer")
P = Path("/home/ubuntu/.jetstreamer-private")
BASE = Path("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1010")
PREFIX = "scripts/horizon_foundation_delivery247_20261124/"
CONTROL = PREFIX + "epoch229_230_joint_controls_v1008/"
PRODUCT = PREFIX + "epoch230_99698428_retained_v3/"
DISPATCH = PREFIX + "epoch266_115161723_joint/"
PRIOR_COMPLETION = "3008db98a291aa944dfc01e7c68f501ddff616a15dbd6e39dae759c9bc5c055a"
PRIOR_CONFIG = "b1022a7d4e9eab5c24958d785357df05b359a6e861b9c8398eebb319d7175b18"
SOURCE_GATE = "0dd7b67eedaf55dfa358a65938f14e6e787484f0e2198a3fcc92a370c14132c1"
VERIFIER266 = V / "horizon266-115161723-retained-private-verification-v1"
SWITCH266 = V / "horizon266-115161723-retained-joint-dispatch-v1"
ACTOR266 = "86fdb7f8fec23351dc36537168b3d2df0f71a473db7544c5ebefc56bdeac1b1b"
WORKER266 = "e9fbd491a8305c0d30216247ba311be4dd82e6a3224200769b9fbc0accf2da93"
REG266 = "1dc92be5f33265239b44b82cdcb34685a6cb77aa33f3ed5dda9616969cf054dc"
CLAIM256 = "711b96fe7998b9be70618f8256fed5705e40f268142c0422994fd4f7286d1908"
SCHEMA = "foundation-joint-replay-report-startup3-v1"
ROLES = ("native", "collector", "fleet")


def pin(path, digest):
    assert re.fullmatch("[0-9a-f]{64}", digest)
    return {"path":str(path), "sha256":digest}


def route(epoch, bootstrap, target, label, version, cpu, key, blocks, overlap):
    stem = f"{epoch}-{target}-{label}"
    suffix = f"v{version}"
    disk = "-disk-dec12-" if epoch == 230 else "-disk-"
    state = V / f"horizon{stem}{disk}{suffix}"
    verify = V / f"horizon{stem}-private-verification-{suffix}"
    root = P / ("qualification-" + stem + ("-disk-" if epoch == 229 else "-") + suffix)
    units = [f"qa-foundation-{stem}-private-verification-{suffix}.service",
             f"foundation-{stem}-verification-dispatch-{suffix}.service",
             f"foundation-{stem}-verification-collect-{suffix}.service"]
    if epoch == 229:
        units.append(f"foundation-{stem}-strict-prefix-{suffix}.service")
    kind = f"epoch{epoch}-private-{target}-{label}" + ("-retry" if epoch == 264 else "") + "-disk-window"
    return dict(epoch=epoch, bootstrap=bootstrap, target=target, state=state, verify=verify,
                profile=state/"profile.json", preflight=state/"preflight.json", kind=kind,
                registration=state/"cadence-registration.json", cpu=str(cpu), units=units, key=key,
                root=str(root), producer=f"horizon-qualify-{stem}-disk-{suffix}.service",
                watcher=f"epoch{stem}-disk-terminal-{suffix}.service", blocks=blocks,
                overlap=overlap, release_schema=f"foundation-epoch{stem}-dispatch-release-v1")


ROUTES = {
    "229":route(229,98978468,98994104,"bank98989675",1,7,"sixth229_98994104",14500,(7741,7200,541)),
    "230":route(230,99665644,99698428,"retained",2,45,"retained230_99698428",31100,(23727,22500,1227)),
    "264":route(264,114128536,114149276,"retained",2,35,"retained264_114149276_retry",19700,(13316,12600,716)),
}


OLD264 = ROUTES["264"]
ROUTES["264"] = route(264,114128536,114149276,"retained",3,35,"retained264_114149276_startup3",19700,(13316,12600,716))
ROUTES["264"]["kind"] = "epoch264-private-114149276-retained-startup3-disk-window"


def verification_units(epoch, path):
    r = ROUTES.get(str(epoch))
    return list(r["units"]) if r and path == str(r["verify"]) else None


def current(epoch, claim):
    r = ROUTES.get(str(epoch))
    return bool(r and claim.get("kind") == r["kind"])


def historical(bound):
    prior = bound(pin(BASE/"completion.json", PRIOR_COMPLETION))
    assert prior["configuration"] == pin(BASE/"reporting-config.json", PRIOR_CONFIG)
    cfg = bound(prior["configuration"])
    assert prior["controls"] == {k:cfg[k+"_acceptance"] for k in ("native", "fleet")}
    assert cfg["live_diagnostics"]["266"]["sha256"] == REG266
    assert cfg["delivery256"]["claim"]["sha256"] == CLAIM256
    return cfg


def shape(spec):
    assert set(spec)-{"combined","charges",UPLOAD_CONTROLS} == {"schema","build_tree","private","published","builds","registrations","dispatch266","observer_fleet","startup"}
    assert spec["schema"] == SCHEMA and set(spec["builds"]) == set(ROLES)
    assert isinstance(spec["registrations"],dict) and spec["registrations"].keys() <= ROUTES.keys()
    assert spec["private"] != spec["published"]
    assert all(re.fullmatch(r"[0-9a-f]{40}", spec[k]) for k in ("private","published"))
    assert Path(spec["build_tree"]).parent == P
    for e, item in spec["registrations"].items():
        r = ROUTES[e]
        assert set(item) == {"registration","release"}
        assert item["registration"] == pin(r["registration"],item["registration"]["sha256"])
        h = item["release"]["sha256"]
        if e=="264" and "charges" in spec:
            assert item["release"]==pin(PRODUCER264/f"producer-release-{h}.json",h)
        else:
            assert item["release"]==pin(r["state"]/f"dispatch-release-{h}.json",h)
    for k, row in spec["builds"].items():
        assert row == pin(V / ("horizon230-99698428-joint-controls-v1008-dec12-v1-"+k) / "accepted-build.json",row["sha256"])
    d = spec["dispatch266"]
    if d is not None:
        assert set(d) == {"installation"} or set(d) == {"original_admission"}
        if "installation" in d:
            assert d["installation"] == pin(SWITCH266/"verified-installation.json",d["installation"]["sha256"])
        else:
            assert d["original_admission"] == pin(VERIFIER266/"admission.json",d["original_admission"]["sha256"])
    observer_shape(spec)
    startup_shape(spec)
    if "combined" in spec:
        combined_shape(spec)
    if "charges" in spec:
        charges_shape(spec)
    assert "264" not in spec["registrations"] or "charges" in spec
    if UPLOAD_CONTROLS in spec:
        upload_shape253(spec)
    return spec


def activate(options, joint, bound):
    """Select new observation binaries without changing any historic producer or delivery proof."""
    spec = shape(bound(joint))
    base = historical(bound)
    assert "joint_control" not in options
    for k in ("native","fleet"):
        assert options[k+"_acceptance"] == base[k+"_acceptance"]
        options[k+"_acceptance"] = active_build(spec,k)
    options["joint_control"] = joint
    options["failure256"] = FAILURE256
    for e, item in spec["registrations"].items():
        assert options.get("registrations",{}).get(e,base["live_diagnostics"][e]) in (
            base["live_diagnostics"][e], item["registration"])
        options.setdefault("registrations",{})[e] = item["registration"]
        options.setdefault("verification_states",{})[e] = str(ROUTES[e]["verify"])
        for key in ("phase_notes","closed_progress","waiting_notes","operator_work"):
            options.get(key,{}).pop(e,None)
        if e=="229":
            for key in ("worker_drain","parent_launch","parent_drain"):
                options.pop(key,None)


def history_view(config, bound):
    """Only historical custody mapping uses the retired registrations."""
    if "joint_control" not in config:
        return config["live_diagnostics"]
    base = historical(bound)
    return {**config["live_diagnostics"], **{e:base["live_diagnostics"][e] for e in ROUTES}}


def delivery_view(config, bound):
    """E256's service and original E266 launch retain their exact admission pair."""
    if "joint_control" not in config:
        return config
    spec=shape(bound(config["joint_control"]))
    assert config["joint_review"]["builds"] == spec["builds"]
    assert config["joint_review"]["observer_fleet"]["acceptance"]==spec["observer_fleet"]
    assert config["joint_review"]["startup"]["builds"] == spec["startup"]
    if "combined" in spec:
        assert config["joint_review"]["combined"]["builds"]==spec["combined"]["builds"]
        assert config["joint_review"]["combined"]["observe"] is spec["combined"]["observe"]
    assert (UPLOAD_CONTROLS in spec)==(UPLOAD_CONTROLS in config["joint_review"])
    if UPLOAD_CONTROLS in spec:
        checked=config["joint_review"][UPLOAD_CONTROLS]
        assert checked["builds"]==spec[UPLOAD_CONTROLS]["builds"]
        assert checked["prepared"]==spec[UPLOAD_CONTROLS]["prepared"]
    assert ("charges" in spec)==("charges" in config["joint_review"])
    if "charges" in spec:
        assert config["joint_review"]["charges"]["builds"]==spec["charges"]["builds"]
    base = historical(bound)
    for k in ("native","fleet"):
        assert config[k+"_acceptance"] == active_build(spec,k)
    return {**config, **{k+"_acceptance":base[k+"_acceptance"] for k in ("native","fleet")}}


def git(tree, *args):
    return subprocess.check_output(["git","--no-replace-objects","-c","safe.directory="+str(tree),
        "-C",str(tree),*args],timeout=90,env={**os.environ,"GIT_OPTIONAL_LOCKS":"0"})


def sources(spec):
    tree, rev, published = Path(spec["build_tree"]),spec["private"],spec["published"]
    assert tree.parent == P and tree.resolve(strict=True)==tree
    assert git(tree,"rev-parse","HEAD").decode().strip()==rev
    tip = git(tree,"rev-parse","origin/account-updates").decode().strip()
    assert re.fullmatch("[0-9a-f]{40}",tip)
    for left,right in ((rev,published),(published,tip)):
        git(tree,"merge-base","--is-ancestor",left,right)
    for folder in (CONTROL,PRODUCT):
        for path in (tree/folder).glob("*.py"):
            name = str(path.relative_to(tree))
            assert path.resolve(strict=True)==path and path.read_bytes()==git(tree,"show",rev+":"+name)==git(tree,"show",tip+":"+name)
    assert hashlib.sha256((tree/PRODUCT/"source_gate.py").read_bytes()).hexdigest()==SOURCE_GATE
    path = PRODUCT+"source-relocations.json"
    raw = git(tree,"show",published+":"+path)
    assert git(tree,"show",tip+":"+path)==raw
    ledger = json.loads(raw)
    assert ledger["joined_229"] is True and ledger["private_build"]==rev and len(ledger["canonical"])==5
    assert ledger["joined_264"] is True or "264" not in spec["registrations"]
    control = runpy.run_path(str(tree/CONTROL/"contract.py"))
    assert control["TREE"]==tree
    audit = control["current"](rev,published,None,audit=False)
    assert audit["request"]["ledger_sha256"] == hashlib.sha256(raw).hexdigest()
    assert git(tree,"rev-parse","origin/account-updates").decode().strip()==tip
    return tip,ledger,control,audit


def build_chain(kind, b, spec, refs, docs, donor):
    launch, drain, admit, run = (docs[k] for k in ("launch.json","verified-drain.json","admission.json","output/build.json"))
    unit = "qa-foundation-"+Path(refs["launch.json"]["path"]).parent.name.removeprefix("horizon")+".service"
    if kind=="fleet" and Path(refs["launch.json"]["path"])==MEMORY_ROOT/"launch.json":
        assert spec["private"]==MEMORY_PRIVATE
        unit="qa-foundation-joint-memory-v1011-dec12-v1-fleet.service"
    iid = launch["owner"]["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}",iid)
    if ROUTE253 is not None and spec["private"]==ROUTE253["build"]:
        assert Path(refs["launch.json"]["path"])==upload_kit253(kind)/"launch.json"
        cpus=ROUTE253["build_allowed"]
    elif spec["private"]==CHARGES_PRIVATE:
        assert Path(refs["launch.json"]["path"])==charges_kit(kind)/"launch.json"
        unit="qa-foundation-"+CHARGES_KIT.removeprefix("horizon")+kind+".service"
        cpus="20-23"
    elif spec["private"]==COMBINED_PRIVATE:
        assert Path(refs["launch.json"]["path"])==combined_kit(kind)/"launch.json"
        unit="qa-foundation-"+COMBINED_KIT.removeprefix("horizon")+kind+".service"
        cpus="20-23"
    elif spec["private"]==STARTUP_PRIVATE:
        assert Path(refs["launch.json"]["path"])==kit(kind)/"launch.json"
        unit="qa-foundation-"+STARTUP_PREFIX+kind+".service"
        cpus="20-23"
    else:
        assert spec["private"] in (JOINT_PRIVATE,MEMORY_PRIVATE)
        cpus="0-3"
    assert launch["owner"]["AllowedCPUs"]==cpus and launch["owner"]["MemoryMax"]==str(6<<30)
    assert launch["owner"]["MemorySwapMax"]=="0"
    assert launch["owner"]["ControlGroup"] == "/system.slice/"+unit and drain["unit"] == admit["unit"] == unit
    assert b["source_revision"] == spec["private"] and b["tests_passed"] is True
    assert b["invocation_id"] == drain["invocation_id"] == run["invocation_id"] == iid
    assert b["pid1_success"] == drain["pid1_success"] and b["pid1_success"].startswith("s=")
    assert drain["physically_drained"] is True
    assert b["launch"] == drain["launch"] == refs["launch.json"]
    assert b["native_build"] == drain["build"] == refs["output/build.json"]
    assert launch["admission"] == run["admission"] == refs["admission.json"]
    assert admit["roster_release"]==donor and admit["actor"]==refs["build.py"] and admit["source"]==refs["sources.json"]
    assert b["artifact"] == run["artifact"] and b["additional_exact_tests"] == run["additional_exact_tests"]
    assert all(item["publication_authorized"] is False for item in (b, drain, run, admit))
    if kind=="collector":
        assert run["compiled_checkout"] == run["final_checkout"] == spec["private"]
        assert b["compiled_depfiles"] == run["per_depfile_source_inputs"]
        assert b["source_hashes"] == run["source_inputs"] and b["retained_tests"] == run["tests"]
        assert run["source_manifest"] == refs["sources.json"]
    else:
        assert run["inputs"] == refs["sources.json"] and run["source_revision"]==spec["private"]
        assert b == dict(run, launch=refs["launch.json"],native_build=refs["output/build.json"],pid1_success=drain["pid1_success"])


def checked_builds(spec, ref, bound):
    tip,ledger,control,audit = sources(spec)
    builds, drains, counts = {},{},{}
    for kind, packet in audit["packets"].items():
        target = spec["builds"][kind]
        kit = Path(target["path"]).parent
        assert kit.name == control["R"].TAG+"-"+kind
        refs = {key:ref(kit/key) for key in ("launch.json","verified-drain.json","admission.json","output/build.json","build.py","sources.json")}
        docs = {key:bound(r) for key,r in refs.items() if key.endswith(".json")}
        b = builds[kind] = bound(target)
        build_chain(kind,b,spec,refs,docs,audit["request"]["admission_release"])
        drains[kind] = refs["verified-drain.json"]
        assert b["artifact"]==ref(Path(b["artifact"]["path"]))
        assert control["D"].passed(packet["acceptance"]) <= control["D"].passed(docs["output/build.json"])
        size = audit["compare_compiled"](kind,packet["acceptance"],b,spec["private"])
        counts[kind] = {"inputs":size,"tests":len(b["additional_exact_tests"])}
    assert builds.keys()==set(ROLES)
    lib = "libhorizon_singleton211_launch.d"
    assert builds["native"]["per_depfile_source_hashes"][lib]==builds["fleet"]["per_depfile_source_hashes"][lib]
    release = ref(Path(spec["builds"]["native"]["path"]).with_name("native-roster-release.json"))
    rr = bound(release)
    assert rr["build"] == spec["builds"]["native"] and rr["roster"]==builds["native"]["artifact"]
    assert rr["source_revision"]==spec["private"] and rr["producer_admitted"] is rr["publication_authorized"] is False
    registry = ref(Path(spec["builds"]["fleet"]["path"]).with_name("native-registry-tests.json"))
    assert registry==builds["fleet"]["native_registry_test_prerequisite"]
    extra = [r["selector"] for r in audit["contract"]["result"]["additional_exact_tests"]["native"]]
    prior_registry = bound(audit["request"]["native_registry"])
    selectors = prior_registry["selectors"]+extra
    assert len(selectors) == len(set(selectors)) and set(selectors) <= builds["native"]["additional_exact_tests"].keys()
    assert bound(registry) == dict(schema=prior_registry["schema"],source_revision=spec["private"],
        native_source_revision=spec["private"],native_acceptance=spec["builds"]["native"],
        native_launch=builds["native"]["launch"],native_release=release,selectors=selectors,
        compiled_input_count=counts["native"]["inputs"],fleet_test_execution_claimed=False)
    assert len(set(b["invocation_id"] for b in builds.values()))==3
    result = dict(private=spec["private"],published=spec["published"],tip=tip,builds=spec["builds"],
        release=release,registry=registry,drains=drains,counts=counts,registered=sorted(spec["registrations"]),
        joined_266=ledger["joined_266"],fixtures=audit["request"]["fixtures"],canonical=ledger["canonical"],
        ledger_sha256=audit["request"]["ledger_sha256"],prior_control_inputs_checked=836,prior_reader_paths_checked=77)
    return result,builds


def checked_claim(epoch, claim, bound):
    r = ROUTES[str(epoch)]
    assert claim["kind"]==r["kind"] and claim["epoch"]==r["epoch"]
    assert claim["schema"]=="jetstreamer-historical-performance-launch-receipt-v1"
    assert claim["unit"]==r["producer"] and claim["run_root"]==r["root"]
    assert claim["profile"]["path"]==str(r["profile"])
    assert (claim["bootstrap_slot"],claim["first_replay_slot"],claim["target_slot"],claim["terminal_slot"]) == (
        r["bootstrap"],r["bootstrap"]+1,r["target"],r["target"])
    profile = bound(claim["profile"])
    assert profile["unit"]==claim["unit"] and profile["run_root"]==claim["run_root"]
    assert claim["node_path"]==profile["node"]["path"] and claim["worker"]==profile["worker"]
    assert claim["bootstrap_custody"]==profile["bootstrap_custody"]
    assert claim["launched"] is claim["entry_replay_requested"] is True
    assert claim["canonical_epoch_publication_authorized"] is claim["r2_mutations"] is claim["remote_mutations"] is False
    assert re.fullmatch("[0-9a-f]{32}",claim["invocation_id"])
    assert type(claim["main_pid"]) is int and claim["main_pid"]>1 and claim["process_start_ticks"]>0
    row, = claim["evidence"]["units"]
    assert all(row[k]==claim[k] for k in ("main_pid","unit","invocation_id"))
    assert (row["load_state"],row["active_state"],row["sub_state"],row["result"],row["restarts"])==(
        "loaded","active","running","success",0)
    assert claim["admission"]["path"]==str(r["state"]/"admission.json")
    a = bound(claim["admission"])
    assert a["profile"]==claim["profile"] and a["bootstrap_custody"]==claim["bootstrap_custody"]
    assert a["admitted"] is True and a["publication_authorized"] is False and a["epoch"]==claim["epoch"]
    assert (a["first_slot"],a["last_slot"])==(r["bootstrap"]+1,r["target"])
    assert a["fit"]["margins"] and min(a["fit"]["margins"].values())>=0
    return dict(claim)


def installation229(item, watcher, r, ref, bound, native):
    path = r["verify"]/"installation.json"
    if not path.is_file():
        return []
    ir = ref(path)
    record = bound(ir)
    assert record["watcher"]==watcher and record["producer_release_unchanged"] is True
    assert record["automatic_full_poh_installed"] is True
    assert record["verifier_admitted"] is record["publication_authorized"] is False
    prepared = bound(record["prepared"])
    assert prepared["registration"]==item["registration"]
    assert prepared["scope"]==ref(r["verify"]/"dispatch-scope.json")
    scope = bound(prepared["scope"])
    assert scope["verification_roster"]==native and scope["handback_unit"]==r["units"][1]
    assert scope["collection_unit"]==r["units"][2]
    assert scope["actor"]==pin(r["verify"]/"verify-private.py",NEW_ACTORS[NEW229])
    assert scope["actor_source"]==NEW229 and scope["verifier_cpus"]==[0,1]
    assert scope["roster_release"]==prepared["release"]
    verified=bound(prepared["release"])
    assert verified["registration"]==item["registration"] and verified["producer_release"]==item["release"]
    assert verified["native_builds"]==bound(item["release"])["native_builds"]
    assert verified["producer_invocation"]==bound(item["registration"])["invocation_id"]
    return [ir,record["prepared"],record["standing_fit"],prepared["scope"],prepared["release"]]


OPERATOR229 = V/"horizon229-98994104-bank98989675-operator-dec12-v2"
DIR229 = PREFIX+"epoch229_98994104_bank98989675_operator_v2/"
OLD229 = "ef4ea610b5c747a70585acf12ae1595acbd0c06c96137940cccd79fae926c5e4"
ORIGINAL229 = "6e2f09911d20ffcc1e90caff0a7b8462ff50e333cd0974fb5a0c945fb4dc0e43"
RUNTIME229 = "6b177c4baff293728cb3c77e10a5d7aebd7664f111593cde0868641fd6e3b205"
DRAIN229 = "d4134e1e3df61e83f13a221e18c452c351a0faedc8dc30491c5cf1e0700da643"
SEALER229 = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
PLAN229 = "429cddec48349f534c0ec55eaab9c834b004e8812f5f5b6c55ccfcb416767423"
ORIGIN229 = "a268c51482f4ba82c8ed43854bc6c8ade59b241d"


def operator_file229(path, ref):
    assert path == OPERATOR229/"launch.py"
    before = path.lstat()
    assert path.is_file() and path.resolve(strict=True) == path
    assert before.st_uid == 0 and before.st_nlink == 1
    assert before.st_size == 35712 and before.st_mode & 0o7777 == 0o444
    identity = ref(path)
    assert before == path.lstat()
    return identity


def operator229(release, fixture, tree, tip, ref, bound):
    """Check the one approved alternate launcher against the complete original release."""
    state = ROUTES["229"]["state"]
    key = ROUTES["229"]["key"]
    oldref = pin(state/f"dispatch-release-{OLD229}.json", OLD229)
    old = bound(oldref)
    runtime = pin(state/"deployment-seal-receipt.json", RUNTIME229)
    assert old["runtime_seal"] == old["operator_seal"] == fixture["runtime"] == runtime
    assert old["operator_revision"] == ORIGIN229
    assert old[key]["launcher"] == ref(state/"launch.py") == pin(state/"launch.py", ORIGINAL229)
    ticket = bound(runtime)
    assert ticket["destination"] == str(state) and ticket["sealer_sha256"] == SEALER229
    original, = [x for x in ticket["members"] if x["name"]=="launch.py"]
    assert original["sha256"] == ORIGINAL229
    digest = pin(OPERATOR229/"launch.py", DRAIN229)
    sealref = release["operator_seal"]
    assert sealref == ref(OPERATOR229/"deployment-seal-receipt.json")
    expected = dict(old, operator_revision=release["operator_revision"], operator_seal=sealref,
                    sixth229_98994104=dict(old[key], launcher=digest))
    assert release == expected
    seal = bound(sealref)
    assert seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"] == str(OPERATOR229) and seal["sealer_sha256"] == SEALER229
    assert all(seal[k] is False for k in ("publication_authorized","replay_launch_authorized","remote_mutations","r2_mutations"))
    member, = seal["members"]
    path = Path(member["source"])
    assert path.is_absolute() and path.name == "launch.py" and ".." not in path.parts
    assert member == dict(source=str(path), name="launch.py", mode="0444", bytes=35712, sha256=DRAIN229)
    # The sealer stages a single identical member at an absolute private path.
    for name, required in (("launch.py",DRAIN229),("operator-plan.json",PLAN229)):
        src = DIR229 + name
        body = git(tree, "show", release["operator_revision"]+":"+src)
        assert hashlib.sha256(body).hexdigest() == required
        assert body == git(tree, "show", tip+":"+src)
        if name=="operator-plan.json":
            plan=json.loads(body)
            plan["members"][0]["source"]=str(path)
            encoded=(json.dumps(plan,sort_keys=True,indent=2)+"\n").encode()
            assert seal["plan_sha256"] == hashlib.sha256(encoded).hexdigest()
    assert operator_file229(OPERATOR229/"launch.py",ref) == digest
    return [oldref, sealref]


# Only the reporting fleet changes. Every admission and the E266 switch keep
# their original native, collector, fleet, profile and publication references.
MEMORY_ROOT=V/"horizon-joint-memory-v1011-dec12-v1-fleet"
MEMORY_PRIVATE="29b99d4e6031fe63e5b298ef412a6db1ae534a03"
MEMORY_PUBLISHED="08ccafa13c70dfc19b8acee7709ef0a98117809d"
MEMORY_FILE="jetstreamer-r2/src/fleet/focused_foundation.rs"
MEMORY_COPY="jetstreamer-r2/src/fleet/focused_foundation_joint_memory_v1011.rs"
MEMORY_NEW="b9afc733f86955781cd7cc9a2c4f6a7f38d4800acb939811b77d95f080cc63fd"
MEMORY_DONOR="0e3b10f093e8219d6e6def6b5749261adbd565bc35dbe5f6f024602d19368f5f"
JOINT_PRIVATE="a179dd774a1402ca65030a77be93fcac734f9ba5"
JOINT_ACCEPTED=dict(native="a79741c5253a6c8ac8772d84baf1b1c806e97e6b8ebe494c70da692f6295f360",
    collector="dc99be7c8c5cebfbc25de61fee3fded132e17658f471bfe5b1dd3d155a2a9097",
    fleet="2953dbcadbc2137932396fad0881a00acd218465e215ac9748be67f3e6d8bc8f")
MEMORY_TESTS={"fleet::focused_foundation::tests::disk_quote_memory_"+t for t in (
    "keeps_all_three_large_producers_exact","keeps_prior_and_retry_profiles_at_147_gib_plus_startup",
    "binds_actual_99698428_registration")}
FAILED264_PATH=P/"queue-audit-20261210.vrXfEf6g/joint-230-229-264-266-v1010-dec12-v1/failed-264-startup-v2.json"
FAILED264_SHA="0763742ca8cbaf56e7098b52f213d68d1cbbfaf2847db5778323c661c4ef4f9f"


def observer_shape(spec):
    assert spec["private"]==JOINT_PRIVATE and spec["published"]==ORIGIN229
    assert {k:r["sha256"] for k,r in spec["builds"].items()}==JOINT_ACCEPTED
    ref=spec["observer_fleet"]
    assert ref==pin(MEMORY_ROOT/"accepted-build.json",ref["sha256"])
    assert ref["sha256"] not in JOINT_ACCEPTED.values()
    assert spec["dispatch266"]==dict(installation=pin(SWITCH266/"verified-installation.json",
        "41adcfabbeecbbba81b9060e7878edca3fde7a84a5b964154214b2d5ff30ba78"))
    e230=spec["registrations"]["230"]
    assert e230["registration"]["sha256"]=="bce15d953843a6b20afbf74870cb60fa2f620c955d1f188d7d635e540f6722e5"
    assert e230["release"]["sha256"]=="0330a49e5dc9ecd7f1b951c315f964434d39a8e4dc731fc16f205c44e32bc753"


def active_build(spec,k):
    if UPLOAD_CONTROLS in spec:return spec[UPLOAD_CONTROLS]["builds"][k]
    if "charges" in spec:
        return spec["charges"]["builds"][k]
    if spec.get("combined",{}).get("observe") is True:
        return spec["combined"]["builds"][k]
    return spec["startup"][k]


def memory_graph(tree,tip,canonical):
    # The new fleet is a one-file direct descendant. The public merge adds only its literal copy.
    assert git(tree,"rev-parse",MEMORY_PRIVATE+"^").decode().strip()==JOINT_PRIVATE
    assert git(tree,"show","-s","--format=%P",MEMORY_PRIVATE).decode().split()==[JOINT_PRIVATE]
    assert git(tree,"rev-parse",MEMORY_PUBLISHED+"^2").decode().strip()==MEMORY_PRIVATE
    for left,right in ((ORIGIN229,MEMORY_PUBLISHED),(MEMORY_PUBLISHED,tip)):
        git(tree,"merge-base","--is-ancestor",left,right)
    for a,b,file in ((JOINT_PRIVATE,MEMORY_PRIVATE,MEMORY_FILE),
                     (MEMORY_PUBLISHED+"^1",MEMORY_PUBLISHED,MEMORY_COPY)):
        assert git(tree,"diff","--name-only","--no-renames",a,b,"--").decode().splitlines()==[file]
    assert canonical[MEMORY_FILE]["build_sha256"]==MEMORY_DONOR
    changed=git(tree,"show",MEMORY_PRIVATE+":"+MEMORY_FILE)
    assert hashlib.sha256(changed).hexdigest()==MEMORY_NEW
    for revision in {MEMORY_PUBLISHED,tip}:
        assert git(tree,"show",revision+":"+MEMORY_COPY)==changed
        for path,item in canonical.items():
            for name,h in ((path,item["public_sha256"]),(item["retained_path"],item["build_sha256"])):
                assert hashlib.sha256(git(tree,"show",revision+":"+name)).hexdigest()==h


def memory_maps(prior, result, native):
    assert prior["source_revision"] == native["source_revision"] == JOINT_PRIVATE
    assert result["source_revision"] == MEMORY_PRIVATE
    assert prior["artifact"]!=result["artifact"] and prior["invocation_id"]!=result["invocation_id"]
    assert Path(result["artifact"]["path"]) == MEMORY_ROOT/"output/jetstreamer-r2"
    assert result["artifact"]["sha256"]!=prior["artifact"]["sha256"]
    original=prior["source_hashes"]
    assert len(original)==693 and original[MEMORY_FILE]==MEMORY_DONOR
    assert result["source_hashes"]=={**original,MEMORY_FILE:MEMORY_NEW}
    lib="libhorizon_singleton211_launch.d"
    before=prior["per_depfile_source_hashes"]
    after=result["per_depfile_source_hashes"]
    assert set(after)==set(before)=={lib,"jetstreamer-r2.d","reader-tests.d"}
    assert before[lib]==after[lib]==native["per_depfile_source_hashes"][lib]
    assert MEMORY_FILE not in native["source_hashes"] and MEMORY_FILE not in before[lib]
    for key in ("jetstreamer-r2.d","reader-tests.d"):
        assert before[key][MEMORY_FILE]==MEMORY_DONOR
        assert after[key]=={**before[key],MEMORY_FILE:MEMORY_NEW}
    tests=result["additional_exact_tests"]
    assert len(prior["additional_exact_tests"])==58
    assert set(tests)==set(prior["additional_exact_tests"])|MEMORY_TESTS and len(tests)==61
    for name,log in tests.items():
        assert ("test "+name+" ... ok") in log.splitlines()
        assert "1 passed; 0 failed; 0 ignored;" in log
    def successful(log):
        return {s for s in log.splitlines() if s.startswith("test ") and s.endswith(" ... ok")}
    for key in ("suite","periodic296_status_tests","exact_test","trace_exact_test"):
        assert successful(prior[key]) and successful(prior[key])<=successful(result[key])
        assert "test result: ok." in result[key] and "0 failed;" in result[key]


def memory_proof(spec, review, builds, ref, bound):
    observer_shape(spec)
    proof=spec["observer_fleet"]
    new=bound(proof)
    prior=builds["fleet"]
    memory_maps(prior,new,builds["native"])
    memory_graph(Path(spec["build_tree"]),review["tip"],review["canonical"])
    refs={k:ref(MEMORY_ROOT/k) for k in ("launch.json","verified-drain.json","admission.json","output/build.json",
                                       "build.py","sources.json","native-registry-tests.json","deployment-seal-receipt.json")}
    docs={k:bound(v) for k,v in refs.items() if k.endswith(".json") and k!="sources.json"}
    build_chain("fleet",new,dict(private=MEMORY_PRIVATE),refs,docs,review["release"])
    assert new["artifact"]==ref(MEMORY_ROOT/"output/jetstreamer-r2")
    assert new["native_registry_test_prerequisite"]==refs["native-registry-tests.json"]
    assert docs["native-registry-tests.json"]==dict(bound(review["registry"]),source_revision=MEMORY_PRIVATE)
    seal=docs["deployment-seal-receipt.json"]
    assert seal["destination"]==str(MEMORY_ROOT) and seal["publication_authorized"] is False
    sealed={row["name"]:row["sha256"] for row in seal["members"]}
    assert len(sealed)==len(seal["members"])
    for name in ("build.py","sources.json"):
        assert sealed[name]==refs[name]["sha256"]
    return dict(acceptance=proof,admission_fleet=spec["builds"]["fleet"],build_revision=MEMORY_PRIVATE,
        restoration_revision=MEMORY_PUBLISHED,compiled_file=MEMORY_FILE,retained_copy=MEMORY_COPY,
        compiled_sha256=MEMORY_NEW,exact_test_count=61,declared_inputs=693,artifact=new["artifact"],
        admission=refs["admission.json"],launch=refs["launch.json"],drain=refs["verified-drain.json"],
        registry=refs["native-registry-tests.json"],seal=refs["deployment-seal-receipt.json"])


def failure264(fixtures,bound):
    ref=pin(FAILED264_PATH,FAILED264_SHA)
    x=bound(ref)
    assert x["schema"]=="foundation-264-inert-v2-startup-failed-drain-v1" and x["epoch"]==264
    assert x["unit"]==OLD264["producer"] and x["invocation"]=="1243936706b64072a49dcd96dbaa4715"
    assert x["producer_drained"] is x["guard_drained"] is True
    assert all(x[k] is False for k in ("guard_release","production_admitted","worker_started","replay_started","publication_authorized"))
    assert x["inputs"]["deployment-seal-receipt"]==fixtures["264"]["runtime"]
    assert x["inputs"]["profile"]==pin(OLD264["profile"],fixtures["264"]["profile"])
    assert x["reason"]==f"AssertionError('{OLD264['state']}/epoch-hashes.txt')"
    assert len(x["manager"])==5 and x["unit"] in x["manager"]
    for state in x["manager"].values():
        assert state["ActiveState"]=="inactive" and not state["Job"] and not state.get("ControlGroup")
        assert state.get("MainPID","0")==state.get("ControlPID","0")=="0"
    return ref


# Historical E230, E266 and E256 receipts keep their original admission controls.
# The active namespace check, E229 rebind and E264 V3 use the repaired generation.
STARTUP_PRIVATE = "af822499d0b938a3631be6de889aa9202b0f2d95"
STARTUP_PUBLISHED = "e81bf57d79cf37e8c6c09ccb665a11be9e243d41"
STARTUP_BASE = P / "queue-audit-20261210.vrXfEf6g/joint-264-229-v1012-dec12-v3/controls"
STARTUP_PREPARED = pin(STARTUP_BASE / "prepared-kits.json", "115a9210f6c3a36d5315f26e3154099ce44c3ab75d32d092e012e0147b65c5d4")
STARTUP_TREE = P / "foundation-joint-264-229-v1012-dispatchfix-private-dec12"
STARTUP_PREFIX = "joint-264-229-v1012-dec12-v3-"
STARTUP_RELATIVE = PREFIX+"epoch264_114149276_startup3/"
STARTUP_LEDGER = "e96e21d71d03d5bb29d27fd2973147c89b054b7e0288b537c2ed7572ca7e0326"
STARTUP_GATE = "e8ba527851a7ba972c1656d373ceefeebb0c85ebf93dd49a56a33d37de7d18f4"
NEW229 = PREFIX+"epoch229_98994104_bank98989675_operator_v3/verify_private.py"
NEW264 = STARTUP_RELATIVE+"verify_private.py"
OLD_ACTOR229 = NEW229.replace("_operator_v3/","/")
NEW_ACTORS = {
    NEW229: "99cbe4836337ab847c18211b195864b062c9b7ce6e5fb9c5359b737681440f67",
    NEW264: "6f01c175e4c013e7d917551ec7c38956b68baf5698232721ef6f98a99ade445b"}
PREVIOUS229 = "dec4baeecc888514e45538d93c7d883af553b292453dc0f49de116830b363dbf"
MEMORY_ACCEPTED = "b5e1f97e44ed765ac4d838089a6e69ba45db235d4bf7172e74b407b0670bddca"
SEALED_FAILURE = pin(V/"horizon264-114149276-startup-v2-drain-evidence-v1/failed-264-startup-v2.json",FAILED264_SHA)
V3_FIXTURE = dict(
    runtime=pin(ROUTES["264"]["state"]/"deployment-seal-receipt.json","8c7c6fffd1622c7bbe80bac463213e79f4e2af97d94453e6fe8cbfa120812b6e"),
    assets=pin(ROUTES["264"]["state"]/"assets/deployment-seal-receipt.json","f06114ff36576614f99cec66d0eaf52694f66b1ff0d00a372dd950ec1800f835"),
    profile="c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8",
    preflight="bcd6948c78c7f43da43de6c28e531cb27630b683c45a7ceadb88154f8ba1372c")


def kit(role):
    assert role in ROLES
    return V/("horizon-"+STARTUP_PREFIX+role)


def startup_shape(spec):
    new=spec["startup"]
    assert set(new)==set(ROLES)
    assert spec["observer_fleet"]==pin(MEMORY_ROOT/"accepted-build.json",MEMORY_ACCEPTED)
    for role,r in new.items():
        assert r==pin(kit(role)/"accepted-build.json",r["sha256"])
    originals=set(JOINT_ACCEPTED.values())|{MEMORY_ACCEPTED}
    assert len({r["sha256"] for r in new.values()}-originals)==3


def startup_fixture(original, prepared, bound):
    r=ROUTES["264"]
    assert prepared["runtime_root"]==str(r["state"])
    assert prepared["old_failure"]==pin(FAILED264_PATH,FAILED264_SHA)
    assert bound(SEALED_FAILURE)==bound(prepared["old_failure"])
    for k,root in (("runtime",r["state"]),("assets",r["state"]/"assets")):
        seal=bound(V3_FIXTURE[k])
        assert seal["schema"]=="jetstreamer-sealed-deployment-receipt-v1"
        assert seal["destination"]==str(root) and seal["sealer_sha256"]==SEALER229
        assert all(seal[t] is False for t in ("publication_authorized","replay_launch_authorized","remote_mutations","r2_mutations"))
        rows={row["name"]:row["sha256"] for row in seal["members"]}
        assert len(rows)==len(seal["members"]) and rows==prepared[k]
    assert prepared["runtime"]["source_gate.py"]==STARTUP_GATE
    for name in ("profile","preflight"):
        assert prepared["runtime"][name+".json"]==V3_FIXTURE[name]
    pr=pin(r["profile"],V3_FIXTURE["profile"])
    prof=bound(pr)
    pre=bound(pin(r["preflight"],V3_FIXTURE["preflight"]))
    assert pre["profile"]==pr and pre["native_mount_and_cli_preflight_passed"] is True
    assert prof["unit"]==r["producer"] and prof["run_root"]==r["root"]
    assert prof["terminal_unit"]==r["watcher"] and str(prof["terminal_cpu"])==r["cpu"]
    assert prof["bootstrap_slot"]==r["bootstrap"] and prof["last_slot"]==r["target"]
    full_claim({"profile":pr,"epoch":264},prof)
    recovery=prof["startup_recovery"]
    assert recovery==pre["startup_recovery"] and recovery["failed_startup"]==prepared["old_failure"]
    assert recovery["old_state_preserved"] is True and recovery["original_replay_started"] is False
    assert recovery["publication_authorized"] is False
    assert recovery["original_invocation"]=="1243936706b64072a49dcd96dbaa4715"
    assert all(recovery["original_"+name]==pin(OLD264[name],original[name]) for name in ("profile","preflight"))
    return V3_FIXTURE.copy()


def checked_sources(tip):
    tree=STARTUP_TREE
    assert tree.resolve(strict=True)==tree
    assert git(tree,"rev-parse","HEAD").decode().strip()==STARTUP_PRIVATE
    for left,right in ((STARTUP_PRIVATE,STARTUP_PUBLISHED),(MEMORY_PUBLISHED,STARTUP_PUBLISHED),(STARTUP_PUBLISHED,tip)):
        git(tree,"merge-base","--is-ancestor",left,right)
    raw=git(tree,"show",STARTUP_PUBLISHED+":"+STARTUP_RELATIVE+"prepared/startup3-relocations.json")
    assert raw==git(tree,"show",tip+":"+STARTUP_RELATIVE+"prepared/startup3-relocations.json")
    assert hashlib.sha256(raw).hexdigest()==STARTUP_LEDGER
    ledger=json.loads(raw)
    assert ledger["base"]==MEMORY_PUBLISHED and ledger["private"]==STARTUP_PRIVATE
    assert ledger["previous_live_copies_preserved"] is True
    gatefile=tree/STARTUP_RELATIVE/"source_gate.py"
    assert gatefile.resolve(strict=True)==gatefile
    assert hashlib.sha256(gatefile.read_bytes()).hexdigest()==STARTUP_GATE
    gate=runpy.run_path(str(gatefile))
    rows=ledger["canonical"]
    assert len(rows)==8 and {k:v["compiled"] for k,v in rows.items()}==gate["SUPPLEMENTS"]
    protected={k:v["canonical_sha256"] for k,v in rows.items()}
    for row in rows.values():
        assert protected.setdefault(row["previous_copy"],row["previous_sha256"])==row["previous_sha256"]
    assert len(protected)==13
    protected[MEMORY_COPY]=MEMORY_NEW
    gate["verify_rows"](protected,MEMORY_PUBLISHED)
    gate["verify_rows"]({k:v["sha256"] for k,v in rows.items()},STARTUP_PRIVATE)
    aliases={v["compiled"]:v["sha256"] for v in rows.values()}
    assert len(aliases)==8 and set(aliases).isdisjoint(protected)
    for rev in {STARTUP_PUBLISHED,tip}:
        gate["verify_rows"]({**protected,**aliases,**NEW_ACTORS,STARTUP_RELATIVE+"source_gate.py":STARTUP_GATE},rev)
    return gate,rows


def passed(value):
    if isinstance(value,dict):
        value=list(value.values())
    if isinstance(value,list):
        return set().union(*(passed(x) for x in value))
    if not isinstance(value,str):
        return set()
    return {m[1] for line in value.splitlines() if (m:=re.fullmatch(r"test (\S+) \.\.\. ok",line))}


def startup_maps(kind, prior, b, row):
    assert row["source_revision"]==STARTUP_PRIVATE and row["published_revision"]==STARTUP_PUBLISHED
    assert row["kit"]==str(kit(kind)) and row["worktree"]==str(STARTUP_TREE)
    assert row["unit"]=="qa-foundation-"+STARTUP_PREFIX+kind+".service"
    assert row["maximum_seconds"]==(240 if kind=="fleet" else 180)
    expected=row["expected"]
    paths=set(prior["source_hashes"])
    if kind=="collector":
        paths.add("tools/horizon266-overlap-compare/src/terminal/hourly264_114149276_startup3.rs")
    else:
        paths.remove(OLD_ACTOR229)
        paths.add("tools/singleton211-launch/src/native262/foundation_roster/retained264_114149276_startup3.rs")
        paths.update(NEW_ACTORS)
        assert all(b["source_hashes"][k]==v for k,v in NEW_ACTORS.items())
    assert paths==b["source_hashes"].keys() and len(paths)==expected["files"]
    dep="compiled_depfiles" if kind=="collector" else "per_depfile_source_hashes"
    mapping=b[dep]
    assert {k:len(m) for k,m in mapping.items()}==expected["depfiles"]
    assert mapping.keys()==prior[dep].keys()
    for file,contents in mapping.items():
        members=set(prior[dep][file])
        if OLD_ACTOR229 in members:
            members.remove(OLD_ACTOR229)
            members.update(NEW_ACTORS)
            members.add("tools/singleton211-launch/src/native262/foundation_roster/retained264_114149276_startup3.rs")
        if file in {"horizon266-overlap-compare.d","overlap-tests.d"}:
            members.add("tools/horizon266-overlap-compare/src/terminal/hourly264_114149276_startup3.rs")
        assert members==contents.keys()
    assert {p:v for m in mapping.values() for p,v in m.items()}==b["source_hashes"]
    assert all(b["source_hashes"][p]==v for m in mapping.values() for p,v in m.items())
    assert Path(b["artifact"]["path"])==kit(kind)/"output"/Path(prior["artifact"]["path"]).name
    old=passed(prior)
    assert len(old)==expected["preserved_passed"] and old<=passed(b)
    added={x["name"] for x in row["additional_tests"]}
    tests=b["additional_exact_tests"]
    assert set(prior["additional_exact_tests"])|added==tests.keys()
    assert len(tests)==dict(native=162,collector=308,fleet=62)[kind]
    for k,result in tests.items():
        assert ("test "+k+" ... ok") in result.splitlines() and "1 passed; 0 failed; 0 ignored" in result
    return dict(inputs=len(paths),tests=len(tests),executed=len(passed(b)))


def startup_proof(spec, review, original, ref, bound):
    startup_shape(spec)
    approved=bound(STARTUP_PREPARED)
    assert approved.keys()==set(ROLES)
    tip=review["tip"]
    gate,aliases=checked_sources(tip)
    builds,drains,seals,counts={},{},{},{}
    actual=spec["startup"]
    for kind,target in actual.items():
        row=approved[kind]
        assert row["profile_seals"]==review["fixtures"]
        assert row["required_264_startup3"]==approved["native"]["required_264_startup3"]
        assert row["admission_release"]==review["release"]
        assert row["donor_acceptance"]==(spec["observer_fleet"] if kind=="fleet" else spec["builds"][kind])
        donor=bound(spec["observer_fleet"]) if kind=="fleet" else original[kind]
        root=kit(kind)
        refs={k:ref(root/k) for k in ("launch.json","verified-drain.json","admission.json","output/build.json",
            "admit.py","build.py","sources.json","account_controller.py","deployment-seal-receipt.json")}
        docs={k:bound(v) for k,v in refs.items() if k.endswith(".json") and k!="sources.json"}
        b=builds[kind]=bound(target)
        build_chain(kind,b,dict(private=STARTUP_PRIVATE),refs,docs,review["release"])
        assert docs["admission.json"]["duration_seconds"]==row["maximum_seconds"]
        assert docs["admission.json"]["fit"]["cpus"]==[20,21,22,23]
        assert docs["admission.json"]["private_tmpfs_bytes"]==1<<30
        seal=docs["deployment-seal-receipt.json"]
        assert seal["destination"]==str(root) and seal["publication_authorized"] is False
        assert seal["plan_sha256"]==row["plan"]["sha256"] and seal["sealer_sha256"]==SEALER229
        names={r["name"]:r["sha256"] for r in seal["members"]}
        assert len(seal["members"])==4
        assert names=={k:refs[k]["sha256"] for k in ("admit.py","build.py","sources.json","account_controller.py")}
        assert ref(Path(b["artifact"]["path"]))==b["artifact"]
        counts[kind]=startup_maps(kind,donor,b,row)
        assert gate["verify"]("roster" if kind=="native" else kind,b,STARTUP_PUBLISHED,tip)==STARTUP_PRIVATE
        drains[kind]=refs["verified-drain.json"]
        seals[kind]=refs["deployment-seal-receipt.json"]
    assert len({b["invocation_id"] for b in builds.values()})==3
    assert len(set().union(*(b["source_hashes"].keys() for b in builds.values())))==852
    lib="libhorizon_singleton211_launch.d"
    assert builds["native"]["per_depfile_source_hashes"][lib]==builds["fleet"]["per_depfile_source_hashes"][lib]
    release=ref(kit("native")/"native-roster-release.json")
    assert bound(release)==dict(schema="foundation-private-verification-roster-release-v1",build=actual["native"],
        roster=builds["native"]["artifact"],source_revision=STARTUP_PRIVATE,producer_admitted=False,publication_authorized=False)
    registry=ref(kit("fleet")/"native-registry-tests.json")
    assert builds["fleet"]["native_registry_test_prerequisite"]==registry
    prior=bound(review["observer_fleet"]["registry"])
    selected=prior["selectors"]+[x["name"] for x in approved["native"]["additional_tests"]]
    assert len(selected)==len(set(selected))==123 and set(selected)<=builds["native"]["additional_exact_tests"].keys()
    assert bound(registry)==dict(schema=prior["schema"],source_revision=STARTUP_PRIVATE,native_source_revision=STARTUP_PRIVATE,
        native_acceptance=actual["native"],native_launch=builds["native"]["launch"],native_release=release,
        selectors=selected,compiled_input_count=322,fleet_test_execution_claimed=False)
    new_fixture=startup_fixture(review["fixtures"]["264"],approved["native"]["required_264_startup3"],bound)
    assert git(STARTUP_TREE,"rev-parse","origin/account-updates").decode().strip()==tip
    return dict(private=STARTUP_PRIVATE,published=STARTUP_PUBLISHED,builds=actual,release=release,registry=registry,
        prepared=STARTUP_PREPARED,drains=drains,seals=seals,counts=counts,aliases=aliases,ledger_sha256=STARTUP_LEDGER,
        fixtures={**review["fixtures"],"264":new_fixture}),builds


def rebound229(release, fixture, tree, tip, ref, bound):
    r=ROUTES["229"]
    previous=pin(r["state"]/f"dispatch-release-{PREVIOUS229}.json",PREVIOUS229)
    v2=bound(previous)
    proof=operator229(v2,fixture,tree,tip,ref,bound)
    expected=dict(v2,operator_revision=release["operator_revision"],native_builds=release["native_builds"],
        roster=release["roster"],fleet=release["fleet"],
        sixth229_98994104=dict(v2[r["key"]],collector=release[r["key"]]["collector"]))
    assert expected==release
    source=PREFIX+"epoch229_98994104_bank98989675_operator_v3/seal_dispatch.py"
    body=git(tree,"show",release["operator_revision"]+":"+source)
    assert hashlib.sha256(body).hexdigest()=="64b63e9e426d334d34f0907d09d43e5e4d429a6b0001a0a5b6e4f3e26c2597c7"
    assert git(tree,"show",tip+":"+source)==body
    return [*proof,previous]


def registration(e, spec, review, builds, ref, bound):
    item = spec["registrations"][e]
    r = ROUTES[e]
    split_evidence=[]
    if e=="264" and "charges" in spec:
        # The watcher's registration and installation still bind the original verifier.
        evidence,split_evidence=split264(spec,review,builds,ref,bound)
        assert evidence["producer_release"]==item["release"] and evidence["registration"]==item["registration"]
        review["charges"]["producer264"]=evidence
        item=dict(item,release=evidence["verifier_release"])
    if e in ("229","264"):
        spec=dict(spec,builds=spec["startup"],published=STARTUP_PUBLISHED)
        builds=builds["startup"]
        fixture=review["startup"]["fixtures"][e]
    else:
        fixture=review["fixtures"][e]
    c = checked_claim(e,bound(item["registration"]),bound)
    assert c["profile"]==pin(r["profile"],fixture["profile"])
    a = bound(c["admission"])
    assert a["preflight"]==pin(r["preflight"],fixture["preflight"])
    pre = bound(a["preflight"])
    assert pre["profile"]==c["profile"] and pre["native_mount_and_cli_preflight_passed"] is True
    profile = bound(c["profile"])
    release = bound(item["release"])
    assert release["schema"]==r["release_schema"] and release["admission_issued"] is release["publication_authorized"] is False
    assert release["native_builds"]==dict(roster=spec["builds"]["native"],collector=spec["builds"]["collector"],fleet=spec["builds"]["fleet"])
    assert release["roster"]==builds["native"]["artifact"] and release["fleet"]==builds["fleet"]["artifact"]
    operator=release["operator_revision"]
    assert re.fullmatch("[a-f0-9]{40}",operator)
    tree=Path(spec["build_tree"])
    for left,right in ((spec["published"],operator),(operator,review["tip"])):
        git(tree,"merge-base","--is-ancestor",left,right)
    enrolled = release[r["key"]]
    assert enrolled["collector"]==builds["collector"]["artifact"]
    assert enrolled["profile"]==c["profile"] and enrolled["preflight"]==a["preflight"]
    extra = []
    if e=="229":
        assert enrolled["launcher"]==pin(OPERATOR229/"launch.py",DRAIN229)
        extra = rebound229(release, fixture, tree, review["tip"], ref, bound)
    else:
        assert enrolled["launcher"]==ref(r["state"]/"launch.py")
    assert enrolled["startup"]==ref(r["state"]/"assets/disk_startup.py")
    assert c["guard_release_fit"]==ref(r["state"]/"guard-release-fit.json")
    fit = bound(c["guard_release_fit"])
    assert fit["roster"]==a["roster"] and fit["invocation_id"]==c["invocation_id"] and fit["publication_authorized"] is False
    assert fit["guard_plan"]==c["guard_plan"]==ref(r["state"]/"guard-plan.json")
    assert fit["startup_release"]==ref(r["state"]/"startup-release.json")
    guard = bound(c["guard_plan"])
    assert guard["unit"]==r["producer"] and guard["invocation_id"]==c["invocation_id"]
    assert guard["worker_root"]==r["root"] and guard["maximum_root_physical_bytes"]==profile["disk_bytes_whole_tree"]
    assert Path(c["active_guard"]["path"]).parent == r["state"]/"guard-receipts"
    sample = bound(c["active_guard"])
    assert sample["producer_invocation_id"]==c["invocation_id"] and sample["producer"]["pid"]==c["main_pid"]
    assert sample["guard_sha256"]==profile["guard"]["sha256"] and sample["plan_sha256"]==c["guard_plan"]["sha256"]
    assert sample["producer_stop_enabled"] is True and sample["trip_reason"] is None and len(sample["workers"])==1
    wt = ref(r["state"]/"terminal-watcher.json")
    w = bound(wt)
    assert w["registration"]==item["registration"] and w["artifact"]==enrolled["collector"]
    assert w["unit"]==r["watcher"] and w["publication_authorized"] is False
    owner = w["watcher"]
    assert owner["ActiveState"]=="active" and owner["AllowedCPUs"]==r["cpu"]
    assert int(owner["MainPID"])>1 and re.fullmatch("[a-f0-9]{32}",owner["InvocationID"])
    assert owner["InvocationID"]!=c["invocation_id"]
    refs = [item["registration"],item["release"],wt,c["admission"],c["guard_release_fit"],c["guard_plan"],
            c["active_guard"],fit["startup_release"]]
    if e=="229":
        refs.extend(extra)
        assert "private_verification_installed" not in w
        refs.extend(installation229(item,wt,r,ref,bound,spec["builds"]["native"]))
    else:
        assert owner["OnSuccess"]==r["units"][1]
        ir = w["private_verification_installed"]
        assert ir==ref(r["verify"]/"installation.json")
        install = bound(ir)
        assert install["scope"]==ref(r["verify"]/"dispatch-scope.json")
        scope = bound(install["scope"])
        assert scope["roster_release"]==item["release"] and scope["guarded_replay_profile"]==c["profile"]
        assert scope["verification_roster"]==spec["builds"]["native"]
        assert scope["handback_unit"]==r["units"][1] and scope["collection_unit"]==r["units"][2]
        assert install["admission_issued"] is install["publication_authorized"] is scope["publication_authorized"] is False
        if e=="264":
            assert scope["actor"] == install["actor"] == pin(r["verify"]/"verify-private.py",NEW_ACTORS[NEW264])
            proof=charge_quote(a,owner,bound)
            refs.append(proof)
            review["charges"]["producer264"]["admission_quote"]=proof
            assert scope["actor_source"]==NEW264 and scope["verifier_cpus"]==[28,29]
            assert scope["producer"]==r["producer"]
            assert install["source_revision"]==scope["actor_revision"]
        refs.extend([ir,install["scope"]])
    return refs+split_evidence


def dispatch_evidence(spec, review, config, ref, bound):
    mode = spec["dispatch266"]
    old = pin(VERIFIER266/"dispatch-scope.json",WORKER266)
    worker = bound(old)
    reg = config["live_diagnostics"]["266"]
    assert reg["sha256"]==REG266
    wr = pin(Path(reg["path"]).with_name("terminal-watcher.json"),"888ece34e7e6d5369bcb99ce8c8e50a20a814a7f2e06bac3b83852326c0395f0")
    watcher=bound(wr)
    assert watcher["registration"]==reg and watcher["private_verification_installed"]==old
    assert watcher["watcher"]["InvocationID"]=="56589f771d6f4f4a9c0b896f2a66b3a4"
    installation = SWITCH266/"verified-installation.json"
    adpath = VERIFIER266/"admission.json"
    refs=[]
    if mode is None:
        assert not installation.exists() and not (SWITCH266/"installation.json").exists()
        assert not spec["registrations"], "Supply exact E266 dispatcher installation or genuine original verifier admission"
        if adpath.exists():
            a=bound(ref(adpath))
            assert "joint_scope" not in a and a["scope"]==old
        return refs
    if "original_admission" in mode:
        assert not installation.exists() and not (SWITCH266/"installation.json").exists()
        assert mode["original_admission"]==ref(adpath)
        ar=mode["original_admission"]
        assert "joint_scope" not in bound(ar)
        dispatch_scope,folder=old,VERIFIER266
    else:
        assert review["joined_266"] is True and mode["installation"]==ref(installation)
        verified = bound(mode["installation"])
        assert verified["schema"]=="foundation-epoch266-115161723-joint-dispatch-verified-installation-v1"
        assert verified["switched"] is verified["original_link_retained"] is verified["original_files_unchanged"] is True
        assert verified["publication_authorized"] is verified["admission_issued"] is verified["unit_started_by_operator"] is False
        assert verified["registration"]==reg and verified["worker_scope"]==old and verified["watcher"]==wr
        assert verified["installation"]==ref(SWITCH266/"installation.json")
        assert verified["prior_installation"]==ref(VERIFIER266/"installation.json")
        assert verified["scope"]==ref(SWITCH266/"dispatch-scope.json")
        ins = bound(verified["installation"])
        assert ins["schema"]=="foundation-epoch266-115161723-joint-dispatch-installation-v1"
        assert ins["publication_authorized"] is ins["unit_started_by_operator"] is ins["admission_issued"] is False
        assert ins["actor"]==pin(SWITCH266/"verify-private.py",ACTOR266)
        assert ins["prior_installation"]==ref(VERIFIER266/"installation.json")
        assert ins["seal"]==ref(SWITCH266/"deployment-seal-receipt.json")
        prepared=bound(ins["prepared"])
        assert prepared["schema"]=="foundation-epoch266-115161723-joint-dispatch-prepared-v1"
        assert prepared["scope"]==ins["scope"] and prepared["worker_scope"]==old
        assert prepared["registration"]==reg and prepared["watcher"]==wr
        assert prepared["private"]==spec["private"] and prepared["published"]==spec["published"]
        assert prepared["reader"]==worker["reader"] and prepared["controls"]["release"]==review["release"]
        assert all(prepared["controls"]["controls"][k]["acceptance"]==spec["builds"][k] for k in ROLES)
        assert prepared["publication_authorized"] is prepared["admission_issued"] is False
        shared=("scope","prior_installation","watcher","registration","worker_scope","prepared","seal")
        assert all(ins[k]==verified[k] for k in shared)
        scope = bound(ins["scope"])
        assert scope["schema"]=="foundation-epoch266-115161723-joint-dispatch-v1"
        assert all(scope[k]==ins[k] for k in ("registration","worker_scope","watcher"))
        assert scope["private"]==spec["private"] and scope["published"]==spec["published"]
        assert scope["actor"]==pin(SWITCH266/"verify-private.py",ACTOR266)
        assert scope["handback_unit"]==worker["handback_unit"] and scope["collection_unit"]==worker["collection_unit"]
        assert scope["guarded_replay_profile"]==worker["guarded_replay_profile"] and scope["producer"]==bound(reg)["unit"]
        assert ref(SWITCH266/"verify-private.py")==scope["actor"] and ref(SWITCH266/"source-gate.py")["sha256"]==SOURCE_GATE
        assert scope["native"]==spec["builds"]["native"] and scope["fleet"]==spec["builds"]["fleet"]
        assert scope["roster_release"]==review["release"] and scope["reader"]==worker["reader"]
        assert scope["publication_authorized"] is scope["admission_issued"] is False
        for unit,root in ((worker["handback_unit"],SWITCH266),(worker["collection_unit"],VERIFIER266)):
            assert ins["units"][unit]==ref(root/unit)
        ticks=verified["before"]["process_start_ticks"]
        assert ticks==verified["after"]["process_start_ticks"]
        assert set(ticks)=={bound(reg)["unit"],watcher["unit"]}
        assert ticks[bound(reg)["unit"]]==bound(reg)["process_start_ticks"]
        assert verified["before"]["timer"]==verified["after"]["timer"]
        refs.extend([mode["installation"],verified["installation"],*[ins[k] for k in shared]])
        dispatch_scope,folder=ins["scope"],SWITCH266
        if not adpath.exists():
            return refs
        ar=ref(adpath)
        assert bound(ar)["joint_scope"]==dispatch_scope
    ad = bound(ar)
    assert ad["actor"]==worker["actor"] and ad["scope"]==old and ad["publication_authorized"] is False
    assert ad["terminal"]==ref(Path(reg["path"]).with_name("terminal.json"))
    assert bound(ad["terminal"])["invocation_id"]==bound(reg)["invocation_id"]
    dispatch=bound(ad["dispatch"])
    assert dispatch["actor"]==bound(dispatch_scope)["actor"]
    assert dispatch["closure"]==ad["closure"] and dispatch["closure"]["terminal"]==ad["terminal"]
    assert dispatch["closure"]["registration"]==reg and dispatch["closure"]["watcher"]==wr
    assert dispatch["scope"]==dispatch_scope and dispatch["publication_authorized"] is False
    iid=dispatch["owner"]["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}",iid) and ad["dispatch"]==ref(folder/f"dispatch-{iid}.json")
    assert ad["fit"]["margins"] and min(ad["fit"]["margins"].values())>=0
    refs.extend([ar,ad["dispatch"],ad["terminal"]])
    return refs


def locked(config, spec, base):
    assert config["live_diagnostics"].keys()==base["live_diagnostics"].keys()
    assert config["delivery256"]["claim"]==base["delivery256"]["claim"]
    for k in ("native","fleet"):
        assert config[k+"_acceptance"] == active_build(spec,k)
    for e, old in base["live_diagnostics"].items():
        if e not in spec["registrations"]:
            assert config["live_diagnostics"][e]==old
            assert config["verification_states"][e]==base["verification_states"][e]
        else:
            assert config["live_diagnostics"][e]==spec["registrations"][e]["registration"]
            assert config["verification_states"][e]==str(ROUTES[e]["verify"])
            assert all(e not in config.get(k,{}) for k in ("phase_notes","closed_progress","waiting_notes","operator_work"))


def add_evidence(config, e, records, bound):
    row = config.setdefault("evidence_additions",{}).setdefault(e,[])
    for item in records:
        bound(item)
        if item not in row:
            row.append(item)


def review(config, ref, bound):
    if "joint_control" not in config:
        assert "joint_review" not in config
        for e,r in ROUTES.items():
            assert config["live_diagnostics"].get(e,{}).get("path") != str(r["registration"])
        return
    spec = shape(bound(config["joint_control"]))
    base = historical(bound)
    locked(config,spec,base)
    actual,builds = checked_builds(spec,ref,bound)
    assert spec["registrations"].keys()<=actual["fixtures"].keys()
    refs = [config["joint_control"],*spec["builds"].values(),*actual["drains"].values(),actual["release"],actual["registry"]]
    corrected=memory_proof(spec,actual,builds,ref,bound)
    actual["observer_fleet"]=corrected
    refs.extend(corrected[k] for k in ("acceptance","launch","admission","drain","registry","seal"))
    actual["failed264"]=failure264(actual["fixtures"],bound)
    add_evidence(config,"264",[actual["failed264"],SEALED_FAILURE],bound)
    new,fresh=startup_proof(spec,actual,builds,ref,bound)
    actual["startup"]=new
    builds["startup"]=fresh
    installed230=SWITCH230/"verified-installation.json"
    if "combined" in spec:
        split,images=combined_proof(spec,actual,fresh,ref,bound)
        actual["combined"]=split
        builds["combined"]=images
        split["observe"]=spec["combined"]["observe"]
        shared_refs=[COMBINED_PREPARED,*split["builds"].values(),*split["drains"].values(),
                     *split["seals"].values(),split["release"],split["registry"]]
        _prior264,oldrefs=original264(spec,ref,bound)
        split["declined264"]=quote264(bound)
        shared_refs264=[QUOTE264]
        add_evidence(config,"264",shared_refs+oldrefs+shared_refs264,bound)
        add_evidence(config,"230",shared_refs,bound)
        if spec["combined"]["installation230"] is not None:
            record,proofs=dispatch230(spec,actual,ref,bound)
            split["dispatch230"]=record
            add_evidence(config,"230",proofs,bound)
        else:
            assert not installed230.exists() and not (SWITCH230/"installation.json").exists()
    else:
        assert "264" not in spec["registrations"], "E264 startup3 requires its corrected producer release"
        assert not installed230.exists() and not (SWITCH230/"installation.json").exists()
    if "charges" in spec:
        corrected,charged_images=charges_proof(spec,actual,builds["combined"],ref,bound)
        actual["charges"]=corrected
        builds["charges"]=charged_images
        add_evidence(config,"264",[CHARGES_PREPARED,*corrected["builds"].values(),*corrected["seals"].values(),
                          *corrected["drains"].values(),corrected["release"],corrected["registry"]],bound)
    if UPLOAD_CONTROLS in spec:
        x253=upload_proof253(spec,actual,builds["charges"],ref,bound)
        actual[UPLOAD_CONTROLS]=x253
        add_evidence(config,"253",[x253["prepared"],*x253["builds"].values(),*x253["drains"].values(),
            *x253["seals"].values(),x253["release"],x253["registry"]],bound)
    if actual["joined_266"]:
        add_evidence(config,"266",refs,bound)
        keep_drain266(config,bound)
    auth266 = dispatch_evidence(spec,actual,config,ref,bound)
    add_evidence(config,"266",auth266,bound)
    actual["dispatch266"] = spec["dispatch266"]
    actual["watcher229_installed"] = False
    active_refs=[STARTUP_PREPARED,*new["builds"].values(),*new["drains"].values(),*new["seals"].values(),new["release"],new["registry"]]
    for e, fixture in new["fixtures"].items():
        r = ROUTES[e]
        proofs = refs+active_refs+[fixture["runtime"],fixture["assets"],pin(r["profile"],fixture["profile"]),pin(r["preflight"],fixture["preflight"])]
        if e in spec["registrations"]:
            start = registration(e,spec,actual,builds,ref,bound)
            proofs += start
            if e=="229":
                actual["watcher229_installed"]=any(x["path"]==str(r["verify"]/"installation.json") for x in start)
        else:
            assert not r["registration"].exists(), f"Explicit registration required for E{e}"
        add_evidence(config,e,proofs,bound)
    config["joint_review"] = actual
    failure256(config,bound)


def historical_relocation(config, prior, tip):
    if "joint_review" not in config:
        return prior
    x=config["joint_review"]
    assert x["tip"]==tip and len(x["canonical"])==5
    assert set(prior["exact_copies"])==set(x["canonical"])
    copies={k:dict(original=row["public_sha256"],published=row["retained_path"],compiled=row["build_sha256"])
            for k,row in x["canonical"].items()}
    assert len({v["published"] for v in copies.values()})==5
    for k,v in copies.items():
        assert v["published"]==k[:-3]+"_retained230_99698428.rs"
        assert v["original"]==prior["exact_copies"][k]["original"]
    correction=x["observer_fleet"]
    assert correction["acceptance"]["sha256"]==MEMORY_ACCEPTED
    assert correction["admission_fleet"]==x["builds"]["fleet"]
    assert correction["build_revision"]==MEMORY_PRIVATE and correction["restoration_revision"]==MEMORY_PUBLISHED
    assert correction["compiled_file"]==MEMORY_FILE and correction["retained_copy"]==MEMORY_COPY
    assert correction["compiled_sha256"]==MEMORY_NEW and copies[MEMORY_FILE]["compiled"]==MEMORY_DONOR
    admission_copy=copies[MEMORY_FILE]
    copies[MEMORY_FILE]=dict(original=admission_copy["original"],published=MEMORY_COPY,compiled=MEMORY_NEW)
    return dict(previous_source_map=prior,build_revision=x["private"],restoration_revision=x["published"],
                fleet_build_revision=MEMORY_PRIVATE,fleet_restoration_revision=MEMORY_PUBLISHED,
                original_admission_fleet_copy=admission_copy,observer_fleet=correction,
                exact_copies=copies,ledger_sha256=x["ledger_sha256"],retained_control_count=836,retained_reader_count=77,
                collector_acceptance=x["builds"]["collector"],compiler_drains=x["drains"],checked_counts=x["counts"])


def startup_relocation(config, prior, tip):
    if "joint_review" not in config:
        return prior
    legacy=historical_relocation(config,prior,tip)
    new=config["joint_review"]["startup"]
    assert new["private"]==STARTUP_PRIVATE and new["published"]==STARTUP_PUBLISHED
    assert new["ledger_sha256"]==STARTUP_LEDGER
    assert all(new["builds"][k]==config[k+"_acceptance"] for k in ("native","fleet"))
    rows=new["aliases"]
    assert len(rows)==8 and rows.keys()>=legacy["exact_copies"].keys()
    copies={}
    for name,row in rows.items():
        assert row["compiled"]==name[:-3]+"_startup264_v3.rs"
        item=dict(original=row["canonical_sha256"],published=row["compiled"],compiled=row["sha256"])
        if name in legacy["exact_copies"]:
            assert legacy["exact_copies"][name]["original"]==item["original"]
        copies[name]=item
    assert len({v["published"] for v in copies.values()})==8
    main={k:copies[k] for k in legacy["exact_copies"]}
    collector={k:v for k,v in copies.items() if k not in main}
    return dict(previous_source_map=legacy,build_revision=STARTUP_PRIVATE,restoration_revision=STARTUP_PUBLISHED,
                fleet_build_revision=STARTUP_PRIVATE,fleet_restoration_revision=STARTUP_PUBLISHED,
                observer_fleet=dict(acceptance=new["builds"]["fleet"]),exact_copies=main,collector_copies=collector,
                ledger_sha256=STARTUP_LEDGER,retained_control_count=852,retained_reader_count=77,
                collector_acceptance=new["builds"]["collector"],compiler_drains=new["drains"],checked_counts=new["counts"])


def qualified(config,e):
    return str(e) in config.get("joint_review",{}).get("fixtures",{})


def registered(config,e):
    return str(e) in config.get("joint_review",{}).get("registered",[])


def refresh_gates(plan, config):
    for e in config.get("joint_review",{}).get("fixtures",{}):
        gate=plan["gates"][e]
        if not registered(config,e):
            gate.update(state="blocked-qualification",next_action=f"Controls passed. Check capacity and start the guarded replay through {ROUTES[e]['target']:,}.")
        elif gate["state"]=="staged-admissible":
            if e=="229" and not config["joint_review"]["watcher229_installed"]:
                gate["next_action"]="Guarded replay admitted. Confirm private verifier installation and producer closure before full PoH and separate strict comparison."
            else:
                gate["next_action"]="Check replay progress against the registered producer, then confirm terminal custody, independent full PoH and strict comparison."
        else:
            gate["next_action"]="Inspect this invocation's terminal receipt and independent verification evidence."


def awaiting(config,e,state):
    if not qualified(config,e) or registered(config,e):
        return
    assert not state["lane"]["executing_replay"] and not state["evidence"].get("owner")
    route_info=ROUTES[str(e)]
    state["lane"].update(state="Stalled",work="Replay admission",
        attention=f"Controls passed. Awaiting a fresh capacity check and guarded start through {route_info['target']:,}.")
    state["evidence"].update(joint_controls=config["joint_control"],new_registration=False,actual_replay_advancing=False)
    state["phase"]="replay"
    if str(e)=="264":
        failed=config["joint_review"]["failed264"]
        assert failed==pin(FAILED264_PATH,FAILED264_SHA)
        state["evidence"].update(previous_failed_startup=failed,previous_producer_drained=True,previous_guard_drained=True,
                                 previous_worker_started=False,qualified_profile=pin(route_info["profile"],V3_FIXTURE["profile"]))


def full_claim(claim,profile):
    r=ROUTES[str(claim["epoch"])]
    assert claim["profile"]["path"]==str(r["profile"]) and profile["unit"]==r["producer"]
    assert (profile["expected_recorded_positions"],profile["expected_recorded_poh_blocks"])==(
        r["target"]-r["bootstrap"],r["blocks"])
    required = profile["strict_overlap_required"]
    assert tuple(required[k] for k in ("positions","blocks","skips"))==r["overlap"]
    assert required.get("first",r["bootstrap"]+1)==r["bootstrap"]+1
    assert required.get("last",r["bootstrap"]+required["positions"])==r["bootstrap"]+required["positions"]


def verified229(claim, terminal, verify, drain, completed, evidence, lane, ref, bound):
    r=ROUTES["229"]
    assert verify==r["verify"] and drain["completion"]==ref(verify/"completion.json")
    assert drain["launch"]==completed["launch"]==ref(verify/"launch.json")
    assert drain["verifier_invocation"]==completed["verifier_invocation"]==bound(drain["launch"])["owner"]["InvocationID"]
    assert re.fullmatch("[0-9a-f]{32}",drain["verifier_invocation"]) and drain["pid1_success_cursor"]
    assert drain["guarded_producer_closed"] is True and drain["publication_authorized"] is completed["publication_authorized"] is False
    assert completed["producer_invocation"]==claim["invocation_id"] and completed["terminal"]==terminal
    assert (completed["positions"],completed["blocks"],completed["skipped_slots"])==(15636,14500,1136)
    strict=r["state"]/"strict-overlap-verified-drain.json"
    lane.update(work="Strict comparison pending",attention="Full PoH passed 15,636 positions. Confirm the separate 7,741-position comparison.")
    if strict.is_file():
        sr=ref(strict)
        doc=bound(sr)
        assert doc["strict_overlap_verified"] and doc["pid1_success_cursor"] and not doc["publication_authorized"]
        assert doc["launch"]==ref(r["state"]/"strict-launch.json")
        launch=bound(doc["launch"])
        assert launch["owner"]["Id"]==r["units"][-1] and not launch["publication_authorized"]
        plan=bound(launch["plan"])
        assert plan["registration"]==ref(r["registration"]) and plan["terminal"]==terminal
        assert plan["completion"]==drain["completion"] and plan["drain"]==ref(verify/"verified-drain.json")
        result=doc["result"]
        assert doc["output"]==ref(r["state"]/"strict-output.json")
        assert result["plan"]==launch["plan"] and result["successor"]==terminal and result["successor_drain"]==plan["drain"]
        assert result==bound(doc["output"]) and result["strict_overlap_accepted"] and not result["publication_authorized"]
        assert tuple(result[k] for k in ("positions","blocks","skips"))==r["overlap"]
        evidence.update(strict_overlap_drain=sr,strict_overlap=doc["output"])
        lane.update(work="Next checkpoint preparation",attention="Full PoH passed 15,636 positions and strict comparison passed 7,741 positions.")


# Independent observer generation. The original E230 and E264 verifier scopes retain their own admissions.
COMBINED_PRIVATE = "5df6680d5786cde8c283dff07c9ba7d747be4524"
COMBINED_PUBLIC = "19dc9e064f490cdd51010b9c39f12ed73aa87d7b"
COMBINED_TREE = P / "foundation230-99698428-dispatch-flag-private-dec12"
COMBINED_KIT = "horizon230-99698428-dispatch-controls-v1014-dec12-v1-"
COMBINED_BASE = P / "queue-audit-20261210.vrXfEf6g"
COMBINED_PREPARED = pin(COMBINED_BASE / "230-99698428-dispatch-flag-controls-v1014-dec12-v1/controls/prepared-kits.json",
    "6c0f6f9be013c03d154565650e4292eeb5ca690dd83c2afdb06499c025b6ade5")
COMBINED_LEDGER = "e99b49ae92cf7d4670aea14d03f4145035cf8914d78d44ad2ddd493b5234d0d1"
COMBINED_FOLDER = PREFIX + "epoch230_99698428_joint/"
COMBINED_SOURCE = COMBINED_FOLDER + "dispatch.py"
COMBINED_ACTOR = "62b20d91c3ddf480b1cb26fb5e4f98ed38b31854588fc7025119aff6552ad1ab"
COMBINED_TESTS = [
    "native262::foundation_roster::verification_handoff::tests::retained230_joint_dispatch_preserves_original_worker_and_collect",
    "native262::foundation_roster::roster_tests::startup264_production_cli_dispatch_preserves_retry_and_rejects_unknown"]
COMBINED_ROSTER = "tools/singleton211-launch/src/native262/foundation_roster"
COMBINED_CHANGED = {COMBINED_ROSTER+".rs":"0ea2dff96752cf3070615014529333561593a52d8a51cb047312decfd2143820",
    COMBINED_ROSTER+"/verification_handoff.rs":"724b1dc098a922b8c3b3bae7d33b30763a55d74599327edef334b59a623f3953"}
COMBINED_INSTALLER = "641b0f15631dbbe75ecd9436142f4065817b54cb61481151abdbdacd4c54c1d0"
SWITCH230 = V/"horizon230-99698428-retained-joint-dispatch-v1"
VERIFIER230 = ROUTES["230"]["verify"]
WORKER230 = pin(VERIFIER230/"dispatch-scope.json","a04a1f3d8e32a99d09c54644159f5766bb16d1a6b76f6e11812776be47f0d859")
ACTOR230 = pin(VERIFIER230/"verify-private.py","87184ced27237dc16c3bd85c6198c9664df36c133f5032c0024e760ff7c7d73b")
INSTALL230 = pin(VERIFIER230/"installation.json","9b1354b06a2cdbf2a3fecf07a1077eddfbbb802715d6166f09621af7bea3b6aa")
WATCH230 = pin(ROUTES["230"]["state"]/"terminal-watcher.json","8a9d8926e1d33b3ee834590bfa1e54eed2ceab679118aca66f30f7a1ac257245")
PRODUCER264 = V/"horizon264-114149276-startup3-producer-charges-v1"
NEW264_FOLDER = PREFIX+"epoch264_114149276_startup3_producer_charges/"
PRODUCER_FILES = {
    "launch.py":"688df576bbd99ea7c63b721238d5bd6812e25fafc0f7c1e4c57c8d752db83fae",
    "seal_producer.py":"ae746db5edc6d542c4f3ae0e87b944861cbc550b4634371e56347997a7fa9631",
    "source_gate.py":"7992cee83ce4f012a2f14a9689680837e19735ec78da0690d2bbc5fc203e2274"}
REFUSED264 = pin(COMBINED_BASE/"joint-264-229-v1012-dec12-v3/quote-refusal-264-startup3.json",
    "057f4a56ca59abebf0b8e25d7e2b44455fe89ce8a9d422b3917880165706f698")
HANDOFF264 = pin(ROUTES["264"]["state"]/"qualified-controls-handoff.json",
    "1c1d1ae8ac091bb285bea78cc978558a7664c7a4138e196ea514d16cc1cdab57")
RELEASE264 = "5107fd6a5989a6b72b4e3cfc44161723586b6fc1e456156d17e0304c301dc96e"
VERIFIED264 = pin(ROUTES["264"]["state"]/f"dispatch-release-{RELEASE264}.json",RELEASE264)
INSTALL264 = pin(ROUTES["264"]["verify"]/"installation.json",
    "fa4164a1bdf93c3067a0766ca79ab103057f31cb86aa35c9142a5e426ae68eb5")
STARTUP_ACCEPTED = {
    "native":"97c6e60b674ea9de8db8637caaa9c914d41696a6a992192a18ed0227ff770e18",
    "fleet":"6fd64753846f00f42331ddfbebc27e3d4243bc26d6f3b9e76d59f4549db58cee",
    "collector":"1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33"}


def combined_kit(k):
    assert k in ("native","fleet")
    return V / (COMBINED_KIT+k)


def combined_shape(spec):
    assert spec["startup"] == {k:pin(kit(k)/"accepted-build.json",h) for k,h in STARTUP_ACCEPTED.items()}
    x=spec["combined"]
    assert isinstance(x,dict) and isinstance(x["builds"],dict)
    assert type(x["observe"]) is bool
    assert x.keys()=={"builds","installation230","observe"} and x["builds"].keys()=={"native","fleet"}
    for k,item in x["builds"].items():
        assert item==pin(combined_kit(k)/"accepted-build.json",item["sha256"])
        assert item["sha256"] not in STARTUP_ACCEPTED.values()
    assert x["builds"]["native"]["sha256"]!=x["builds"]["fleet"]["sha256"]
    if x["installation230"] is not None:
        assert x["installation230"]==pin(SWITCH230/"verified-installation.json",x["installation230"]["sha256"])


def combined_sources(startup,tip):
    tree=COMBINED_TREE
    assert tree.resolve(strict=True)==tree
    assert git(tree,"rev-parse","HEAD").decode().strip()==COMBINED_PRIVATE
    assert git(tree,"show","-s","--format=%P",COMBINED_PRIVATE).decode().strip()==STARTUP_PRIVATE
    assert set(git(tree,"diff","--name-only",STARTUP_PRIVATE,COMBINED_PRIVATE).decode().splitlines())==set(COMBINED_CHANGED)|{COMBINED_SOURCE}
    for left,right in ((COMBINED_PRIVATE,COMBINED_PUBLIC),(STARTUP_PUBLISHED,COMBINED_PUBLIC),(COMBINED_PUBLIC,tip)):
        git(tree,"merge-base","--is-ancestor",left,right)
    name=COMBINED_FOLDER+"dispatch-relocations.json"
    raw=git(tree,"show",COMBINED_PUBLIC+":"+name)
    assert raw==git(tree,"show",tip+":"+name) and hashlib.sha256(raw).hexdigest()==COMBINED_LEDGER
    ledger=json.loads(raw)
    assert ledger["private"]==COMBINED_PRIVATE and ledger["previous_private"]==STARTUP_PRIVATE
    assert ledger["previous_restored"]==STARTUP_PUBLISHED and ledger["previous_aliases_unchanged"] is True
    assert ledger["actor"]==dict(source=COMBINED_SOURCE,sha256=COMBINED_ACTOR)
    assert [ledger["native_selector"],ledger["flag_selector"]]==COMBINED_TESTS
    rows=ledger["canonical"]
    assert rows.keys()==COMBINED_CHANGED.keys()
    for key,row in rows.items():
        p=startup["aliases"][key]
        assert row==dict(canonical_sha256=p["canonical_sha256"],compiled=key[:-3]+"_joint230_dispatch_v1.rs",
                         sha256=COMBINED_CHANGED[key],previous_copy=p["compiled"],previous_sha256=p["sha256"])
    actor=tree/COMBINED_SOURCE
    assert actor.resolve(strict=True)==actor and hashlib.sha256(actor.read_bytes()).hexdigest()==COMBINED_ACTOR
    a=runpy.run_path(str(actor))
    gate=tree/STARTUP_RELATIVE/"source_gate.py"
    assert gate.resolve(strict=True)==gate and hashlib.sha256(gate.read_bytes()).hexdigest()==STARTUP_GATE
    return rows,a,runpy.run_path(str(gate))


def combined_proof(spec,review,fresh,ref,bound):
    combined_shape(spec)
    actual=spec["combined"]["builds"]
    prior=review["startup"]
    tip=review["tip"]
    rows,actor,gate=combined_sources(prior,tip)
    approved=bound(COMBINED_PREPARED)
    assert approved.keys()==actual.keys()
    builds,drains,seals,counts={},{},{},{}
    for kind,target in actual.items():
        old=fresh[kind]
        p=approved[kind]
        root=combined_kit(kind)
        assert p["source_revision"]==COMBINED_PRIVATE and p["published_revision"]==COMBINED_PUBLIC
        assert p["kit"]==str(root) and p["worktree"]==str(COMBINED_TREE)
        assert p["admission_release"]==prior["release"] and p["donor_acceptance"]==prior["builds"][kind]
        assert p["unit"]=="qa-foundation-"+COMBINED_KIT.removeprefix("horizon")+kind+".service"
        selectors=COMBINED_TESTS if kind=="native" else []
        assert p["additional_tests"]==[dict(name=x,ignored=False) for x in selectors]
        refs={k:ref(root/k) for k in ("launch.json","verified-drain.json","admission.json","output/build.json",
            "admit.py","build.py","sources.json","account_controller.py","deployment-seal-receipt.json")}
        docs={k:bound(v) for k,v in refs.items() if k.endswith(".json") and k!="sources.json"}
        b=builds[kind]=bound(target)
        build_chain(kind,b,dict(private=COMBINED_PRIVATE),refs,docs,prior["release"])
        assert docs["admission.json"]["duration_seconds"]==p["maximum_seconds"]==(180 if kind=="native" else 240)
        assert docs["admission.json"]["fit"]["cpus"]==[20,21,22,23] and docs["admission.json"]["private_tmpfs_bytes"]==1<<30
        seal=docs["deployment-seal-receipt.json"]
        assert seal["destination"]==str(root) and seal["publication_authorized"] is False
        assert seal["plan_sha256"]==p["plan"]["sha256"] and seal["sealer_sha256"]==SEALER229
        assert len(seal["members"])==4 and {r["name"]:r["sha256"] for r in seal["members"]}=={
            k:refs[k]["sha256"] for k in ("admit.py","build.py","sources.json","account_controller.py")}
        assert Path(b["artifact"]["path"])==root/"output"/Path(old["artifact"]["path"]).name
        assert ref(Path(b["artifact"]["path"]))==b["artifact"]
        deps=b["per_depfile_source_hashes"]
        assert deps.keys()==old["per_depfile_source_hashes"].keys()
        for name,src in old["per_depfile_source_hashes"].items():
            expected=dict(src)
            if set(COMBINED_CHANGED)&src.keys():
                assert COMBINED_CHANGED.keys()<=src.keys()
                expected.update(COMBINED_CHANGED)
                expected[COMBINED_SOURCE]=COMBINED_ACTOR
            assert deps[name]==expected
        assert b["source_hashes"]=={k:v for group in deps.values() for k,v in group.items()}
        assert b["source_hashes"][PRODUCT+"verify_private.py"]==ACTOR230["sha256"]
        assert p["expected"]==dict(files=len(b["source_hashes"]),preserved_exact=len(old["additional_exact_tests"]),
            preserved_passed=len(passed(old)),depfiles={k:len(v) for k,v in deps.items()})
        tests=b["additional_exact_tests"]
        assert passed(old)<=passed(b) and tests.keys()==old["additional_exact_tests"].keys()|set(selectors)
        assert len(tests)==(164 if kind=="native" else 62)
        for k,result in tests.items():
            assert "test "+k+" ... ok" in result.splitlines() and "1 passed; 0 failed; 0 ignored" in result
        assert actor["verify_pair_source"](gate,kind,b,old,COMBINED_PUBLIC,tip)==COMBINED_PRIVATE
        drains[kind]=refs["verified-drain.json"]
        seals[kind]=refs["deployment-seal-receipt.json"]
        counts[kind]=dict(inputs=len(b["source_hashes"]),tests=len(tests),executed=len(passed(b)))
    n,f=builds["native"],builds["fleet"]
    assert n["invocation_id"]!=f["invocation_id"]
    assert len(set(n["source_hashes"])|set(f["source_hashes"])|set(fresh["collector"]["source_hashes"]))==853
    lib="libhorizon_singleton211_launch.d"
    assert n["per_depfile_source_hashes"][lib]==f["per_depfile_source_hashes"][lib]
    release=ref(combined_kit("native")/"native-roster-release.json")
    assert bound(release)==dict(schema="foundation-private-verification-roster-release-v1",build=actual["native"],
        roster=n["artifact"],source_revision=COMBINED_PRIVATE,producer_admitted=False,publication_authorized=False)
    registry=ref(combined_kit("fleet")/"native-registry-tests.json")
    assert f["native_registry_test_prerequisite"]==registry
    previous=bound(prior["registry"])
    selected=previous["selectors"]+COMBINED_TESTS
    assert len(selected)==len(set(selected))==125 and set(selected)<=n["additional_exact_tests"].keys()
    assert bound(registry)==dict(schema=previous["schema"],source_revision=COMBINED_PRIVATE,native_source_revision=COMBINED_PRIVATE,
        native_acceptance=actual["native"],native_launch=n["launch"],native_release=release,
        selectors=selected,compiled_input_count=323,fleet_test_execution_claimed=False)
    assert git(COMBINED_TREE,"rev-parse","origin/account-updates").decode().strip()==tip
    return dict(private=COMBINED_PRIVATE,published=COMBINED_PUBLIC,builds=actual,release=release,registry=registry,
        prepared=COMBINED_PREPARED,drains=drains,seals=seals,counts=counts,aliases=rows,
        ledger_sha256=COMBINED_LEDGER,collector=prior["builds"]["collector"]),builds


def combined_observer(config):
    return config.get("joint_review",{}).get("combined",{}).get("observe") is True


def observer_pair(config):
    if UPLOAD_CONTROLS in config.get("joint_review",{}):return ROUTE253["build"],ROUTE253["published"]
    if corrected_observer(config):
        return CHARGES_PRIVATE,CHARGES_PUBLIC
    return (COMBINED_PRIVATE,COMBINED_PUBLIC) if combined_observer(config) else (STARTUP_PRIVATE,STARTUP_PUBLISHED)


def relocated(config,prior,tip):
    if UPLOAD_CONTROLS in config.get("joint_review",{}):return upload_relocation253(config,prior,tip)
    if corrected_observer(config):
        return charges_relocation(config,prior,tip)
    if not combined_observer(config):
        return startup_relocation(config,prior,tip)
    return combined_relocation(config,prior,tip)


def combined_relocation(config,prior,tip):
    review=config["joint_review"]
    new=review["combined"]
    assert all(config[k+"_acceptance"]==new["builds"][k] for k in ("native","fleet"))
    assert new["private"]==COMBINED_PRIVATE and new["published"]==COMBINED_PUBLIC
    assert new["ledger_sha256"]==COMBINED_LEDGER and new["aliases"].keys()==COMBINED_CHANGED.keys()
    prior_config=dict(config,**{k+"_acceptance":review["startup"]["builds"][k] for k in ("native","fleet")})
    legacy=startup_relocation(prior_config,prior,tip)
    copies=dict(legacy["exact_copies"])
    for name,row in new["aliases"].items():
        assert row["compiled"]==name[:-3]+"_joint230_dispatch_v1.rs" and row["sha256"]==COMBINED_CHANGED[name]
        assert copies[name]==dict(original=row["canonical_sha256"],published=row["previous_copy"],compiled=row["previous_sha256"])
        copies[name]=dict(original=row["canonical_sha256"],published=row["compiled"],compiled=row["sha256"])
    assert len(copies)==len({v["published"] for v in copies.values()})==5
    return dict(previous_source_map=legacy,build_revision=COMBINED_PRIVATE,restoration_revision=COMBINED_PUBLIC,
                fleet_build_revision=COMBINED_PRIVATE,fleet_restoration_revision=COMBINED_PUBLIC,
                observer_fleet=dict(acceptance=new["builds"]["fleet"]),exact_copies=copies,
                collector_copies=legacy["collector_copies"],collector_acceptance=legacy["collector_acceptance"],
                ledger_sha256=COMBINED_LEDGER,retained_control_count=853,retained_reader_count=77,
                compiler_drains=new["drains"],checked_counts=new["counts"])


def original264(spec,ref,bound):
    refusal=bound(REFUSED264)
    assert refusal["exit_code"]==1 and refusal["admission"] is False and refusal["handoff"]==HANDOFF264
    handoff=bound(HANDOFF264)
    assert handoff["release"]==refusal["release"]==VERIFIED264 and handoff["installation"]==INSTALL264
    assert ref(ROUTES["264"]["verify"]/"installation.json")==INSTALL264
    install=bound(INSTALL264)
    scope=bound(install["scope"])
    old=bound(VERIFIED264)
    v3=spec["startup"]
    assert old["native_builds"]==dict(roster=v3["native"],collector=v3["collector"],fleet=v3["fleet"])
    assert scope["verification_roster"]==v3["native"] and scope["roster_release"]==VERIFIED264
    assert scope["actor"]==install["actor"]==pin(ROUTES["264"]["verify"]/"verify-private.py",NEW_ACTORS[NEW264])
    assert install["admission_issued"] is install["publication_authorized"] is scope["publication_authorized"] is False
    return old,[REFUSED264,HANDOFF264,VERIFIED264,INSTALL264,install["scope"]]


def split264(spec,review,builds,ref,bound):
    old,refs=original264(spec,ref,bound)
    target=spec["registrations"]["264"]["release"]
    release=bound(target)
    row=ROUTES["264"]
    k=row["key"]
    revision=release["operator_revision"]
    assert re.fullmatch("[a-f0-9]{40}",revision)
    for left,right in ((CHARGES_PUBLIC,revision),(revision,review["tip"])):
        git(COMBINED_TREE,"merge-base","--is-ancestor",left,right)
    controls=review["charges"]["builds"]
    images=builds["charges"]
    launcher=pin(PRODUCER264/"launch.py",PRODUCER_FILES["launch.py"])
    assert release==dict(schema="foundation-epoch264-114149276-producer-charges-release-v1",
        charge_ledger_sha256=CHARGES_LEDGER,candidate_memory_bytes=CHARGES_MEMORY,
        admission_issued=False,publication_authorized=False,operator_revision=revision,boot_id=old["boot_id"],
        retained_verifier_release=VERIFIED264,retained_verifier_installation=INSTALL264,
        native_builds=dict(roster=controls["native"],collector=old["native_builds"]["collector"],fleet=controls["fleet"]),
        roster=images["native"]["artifact"],fleet=images["fleet"]["artifact"],**{k:dict(old[k],launcher=launcher)})
    assert old[k]["collector"]==builds["startup"]["collector"]["artifact"]
    for kind in ("native","fleet"):
        assert images[kind]["source_revision"]==CHARGES_PRIVATE and images[kind]["artifact"]!=old["roster" if kind=="native" else kind]
    seal=ref(PRODUCER264/"deployment-seal-receipt.json")
    ticket=bound(seal)
    assert ticket["schema"]=="jetstreamer-sealed-deployment-receipt-v1" and ticket["destination"]==str(PRODUCER264)
    assert ticket["sealer_sha256"]==SEALER229 and all(ticket[key] is False for key in (
        "publication_authorized","remote_mutations","r2_mutations","replay_launch_authorized"))
    assert len(ticket["members"])==3 and {r["name"]:r["sha256"] for r in ticket["members"]}==PRODUCER_FILES
    for path,digest in PRODUCER_FILES.items():
        assert ref(PRODUCER264/path)==pin(PRODUCER264/path,digest)
        source=NEW264_FOLDER+path
        body=git(COMBINED_TREE,"show",revision+":"+source)
        assert body==git(COMBINED_TREE,"show",review["tip"]+":"+source) and hashlib.sha256(body).hexdigest()==digest
    return dict(producer_release=target,verifier_release=VERIFIED264,verifier_installation=INSTALL264,
                producer_seal=seal,registration=spec["registrations"]["264"]["registration"]),[*refs,target,seal]


def dispatch230(spec,review,ref,bound):
    """Bind the new handler to the original worker and retain proof through collection."""
    assert "230" in spec["registrations"]
    reg=spec["registrations"]["230"]["registration"]
    old=bound(WORKER230)
    original=bound(INSTALL230)
    watcher=bound(WATCH230)
    assert watcher["registration"]==reg and watcher["private_verification_installed"]==INSTALL230
    assert watcher["watcher"]["InvocationID"]=="b72c3217ece647b3a7fe8da0f9cb9a56"
    assert bound(reg)["invocation_id"]=="3f780e3592e74c52b5a00d43f6e3ca02"
    assert original["scope"]==WORKER230 and original["actor"]==old["actor"]==ACTOR230
    assert old["roster_release"]==spec["registrations"]["230"]["release"]
    assert old["verification_roster"]==spec["builds"]["native"]
    assert old["verifier_cpus"]==[38,39] and old["producer"]==bound(reg)["unit"]
    assert original["units"].keys()=={old["handback_unit"],old["collection_unit"]}
    assert old["handback_unit"]==watcher["watcher"]["OnSuccess"]
    verification=spec["combined"]["installation230"]
    assert verification==ref(SWITCH230/"verified-installation.json")
    verified=bound(verification)
    assert verified["schema"]=="foundation-epoch230-99698428-joint-dispatch-verified-installation-v1"
    assert verified["switched"] is verified["original_link_retained"] is verified["original_files_unchanged"] is True
    assert verified["unit_started_by_operator"] is verified["publication_authorized"] is verified["admission_issued"] is False
    assert verified["installation"]==ref(SWITCH230/"installation.json")
    assert verified["registration"]==reg and verified["watcher"]==WATCH230
    assert verified["prior_installation"]==INSTALL230 and verified["worker_scope"]==WORKER230
    assert verified["scope"]==ref(SWITCH230/"dispatch-scope.json") and verified["seal"]==ref(SWITCH230/"deployment-seal-receipt.json")
    assert verified["before"]["timer"]==verified["after"]["timer"]
    ticks=verified["before"]["process_start_ticks"]
    assert ticks==verified["after"]["process_start_ticks"] and ticks.keys()=={bound(reg)["unit"],watcher["unit"]}
    assert ticks[bound(reg)["unit"]]==bound(reg)["process_start_ticks"] and min(ticks.values())>0
    ins=bound(verified["installation"])
    assert ins["schema"]=="foundation-epoch230-99698428-joint-dispatch-installation-v1"
    assert ins["publication_authorized"] is ins["unit_started_by_operator"] is ins["admission_issued"] is False
    assert all(ins[k]==verified[k] for k in ("scope","prior_installation","watcher","registration","worker_scope","prepared","seal"))
    assert ins["actor"]==pin(SWITCH230/"verify-private.py",COMBINED_ACTOR)==ref(SWITCH230/"verify-private.py")
    assert ref(SWITCH230/"source-gate.py")["sha256"]==STARTUP_GATE
    assert ins["units"]=={old["handback_unit"]:ref(SWITCH230/old["handback_unit"]),
                          old["collection_unit"]:original["units"][old["collection_unit"]]}
    assert ins["units"][old["collection_unit"]]==ref(VERIFIER230/old["collection_unit"])
    for key,state in (("previous_link",VERIFIER230),("replacement_link",SWITCH230)):
        assert ins[key]["target"]==str(state/old["handback_unit"])
    assert ins["previous_link"]["device"]==ins["replacement_link"]["device"]
    assert ins["previous_link"]["inode"]!=ins["replacement_link"]["inode"]
    sealed=bound(ins["seal"])
    assert sealed["sealer_sha256"]==SEALER229 and sealed["destination"]==str(SWITCH230)
    assert sealed["publication_authorized"] is sealed["replay_launch_authorized"] is False
    assert len(sealed["members"])==4 and {m["name"]:m["sha256"] for m in sealed["members"]}=={
        "verify-private.py":COMBINED_ACTOR,"source-gate.py":STARTUP_GATE,"dispatch-scope.json":ins["scope"]["sha256"],
        old["handback_unit"]:ins["units"][old["handback_unit"]]["sha256"]}
    setup=bound(ins["prepared"])
    new=review["combined"]
    assert setup["schema"]=="foundation-epoch230-99698428-joint-dispatch-prepared-v1"
    assert setup["source_operator"]==COMBINED_INSTALLER and setup["plan"]["sha256"]==sealed["plan_sha256"]
    assert setup["publication_authorized"] is setup["admission_issued"] is False
    assert setup["private"]==COMBINED_PRIVATE and setup["published"]==COMBINED_PUBLIC
    assert setup["controls"]["compiler_plan"]==COMBINED_PREPARED and setup["controls"]["ledger"]==COMBINED_LEDGER
    assert setup["controls"]["release"]==new["release"] and setup["controls"]["registry"]==new["registry"]
    assert setup["reader"]==old["reader"] and setup["collector"]==spec["builds"]["collector"]
    assert all(setup[k]==verified[k] for k in ("scope","prior_installation","watcher","registration","worker_scope"))
    for k in ("native","fleet"):
        record=setup["controls"]["controls"][k]
        assert record["acceptance"]==new["builds"][k] and record["drain"]==new["drains"][k]
        assert record["seal"]==new["seals"][k] and record["artifact"]==bound(new["builds"][k])["artifact"]
    assert len(setup["protected"])==15
    for proof in (reg,WATCH230,ACTOR230,WORKER230,INSTALL230,old["roster_release"],*original["units"].values()):
        assert setup["protected"][proof["path"]]["sha256"]==proof["sha256"]
        assert ref(Path(proof["path"]))==proof
    scope=bound(ins["scope"])
    assert scope==dict(schema="foundation-epoch230-99698428-joint-dispatch-v1",actor=ins["actor"],
        worker_scope=WORKER230,registration=reg,watcher=WATCH230,handback_unit=old["handback_unit"],
        collection_unit=old["collection_unit"],verifier_unit=ROUTES["230"]["units"][0],verifier_cpus=[38,39],
        reader=old["reader"],native=new["builds"]["native"],fleet=new["builds"]["fleet"],roster_release=new["release"],
        previous={k:spec["startup"][k] for k in ("native","fleet")},private=COMBINED_PRIVATE,published=COMBINED_PUBLIC,
        admission_issued=False,publication_authorized=False,producer=old["producer"],guarded_replay_profile=old["guarded_replay_profile"])
    result=dict(verified_installation=verification,installation=verified["installation"],dispatcher_scope=ins["scope"],
                dispatcher_actor=ins["actor"],worker_scope=WORKER230,worker_actor=ACTOR230,
                worker_installation=INSTALL230,worker_release=old["roster_release"],admitted=False)
    refs=[verification,verified["installation"],ins["prepared"],ins["seal"],ins["scope"],reg,WATCH230,WORKER230,INSTALL230]
    if not (VERIFIER230/"admission.json").exists():
        return result,refs
    adm=ref(VERIFIER230/"admission.json")
    a=bound(adm)
    assert a["actor"]==ACTOR230 and a["scope"]==WORKER230 and a["joint_scope"]==ins["scope"]
    assert a["publication_authorized"] is False and a["verifier"]==old["reader"]
    assert a["terminal"]==ref(ROUTES["230"]["state"]/"terminal.json")
    assert bound(a["terminal"])["invocation_id"]==bound(reg)["invocation_id"]
    dispatch=bound(a["dispatch"])
    assert dispatch["actor"]==ins["actor"] and dispatch["scope"]==ins["scope"] and dispatch["publication_authorized"] is False
    assert dispatch["closure"]==a["closure"] and a["closure"]["terminal"]==a["terminal"]
    assert a["closure"]["registration"]==reg and a["closure"]["watcher"]==WATCH230
    iid=dispatch["owner"]["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}",iid) and a["dispatch"]==ref(SWITCH230/f"dispatch-{iid}.json")
    assert dispatch["owner"]["Id"]==old["handback_unit"] and dispatch["owner"]["AllowedCPUs"]=="45"
    fit=a["fit"]
    assert fit["roster_release"]==new["release"] and fit["verification_roster"]==scope["native"] and fit["fleet"]==scope["fleet"]
    assert fit["margins"] and min(fit["margins"].values())>=0
    assert (fit["cpus"],fit["siblings"],fit["memory_bytes"],fit["evidence_bytes"])==([38,39],[102,103],5<<30,64<<20)
    refs.extend([adm,a["dispatch"],a["terminal"]])
    result.update(admitted=True,admission=adm,dispatch=a["dispatch"])
    return result,refs


def admission264(config, state, proof, handoff):
    """Show a routing repair only after both builds pass. Keep fresh capacity and startup separate."""
    assert not registered(config,264) and not state["lane"]["executing_replay"] and not state["evidence"].get("owner")
    assert proof==REFUSED264 and handoff["installation"]==INSTALL264 and handoff["release"]==VERIFIED264
    combined=config["joint_review"].get("combined")
    if combined:
        assert combined["private"]==COMBINED_PRIVATE and combined["collector"]==config["joint_review"]["startup"]["builds"]["collector"]
        assert combined["builds"].keys()==combined["drains"].keys()=={"native","fleet"}
        state["evidence"].update(previous_quote_refusal=proof,installation=INSTALL264,
            corrected_control_build=combined["builds"]["native"],corrected_control_drain=combined["drains"]["native"],declined_capacity=combined["declined264"])
        if corrected_observer(config):
            checks=config["joint_review"]["charges"]
            assert checks["private"]==CHARGES_PRIVATE and checks["candidate_memory_bytes"]==CHARGES_MEMORY
            state["evidence"].update(corrected_watcher_builds=checks["builds"],corrected_watcher_drains=checks["drains"],
                candidate_memory_bytes=CHARGES_MEMORY,watcher_memory_bytes=2<<30,admission_pending=True)
            state["lane"].update(state="Stalled",work="Replay capacity check",attention=CHARGES_NEXT)
        else:
            state["lane"].update(state="Repairing",work="Replay capacity repair",attention=NEXT264)
        state["phase"]="verification"
    else:
        state["evidence"].update(quote_refusal=proof,installation=INSTALL264)
        state["lane"].update(state="Repairing",work="Replay admission repair",
            attention="The verifier is installed. The capacity command rejected the new replay option. Verify the repair and confirm space for the 484 GiB limit.")
        state["phase"]="verification"


def split_evidence(config,e,state):
    """Add provenance only. Installation or admission never proves a worker started or moved."""
    combined=config.get("joint_review",{}).get("combined")
    if not combined:
        return
    if e==264 and registered(config,e):
        assert corrected_observer(config)
        refs=config["joint_review"]["charges"]["producer264"]
        assert refs["admission_quote"]!=QUOTE264
        assert refs["registration"]==config["live_diagnostics"]["264"] and refs["verifier_release"]==VERIFIED264
        assert refs["verifier_installation"]==INSTALL264 and refs["producer_release"]!=VERIFIED264
        state["evidence"].update(producer_verifier_releases=refs)
    if e==230 and "dispatch230" in combined:
        d=combined["dispatch230"]
        assert registered(config,e) and d["worker_scope"]==WORKER230 and d["worker_actor"]==ACTOR230
        assert d["dispatcher_actor"]==pin(SWITCH230/"verify-private.py",COMBINED_ACTOR)
        assert d["admitted"] is ("admission" in d) and d["admitted"] is ("dispatch" in d)
        state["evidence"].update(dispatcher_and_verifier=d)


QUOTE264=pin(V/"horizon262-foundation-roster-264-114149276-ext4-1797106395883629212/roster.json",
    "96308655115eb8b395b4c65e13761bcbf7da553bf7bf05659f4cf5855eb97a48")
HISTORIC_CUT=pin(Path("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1014/completion.json"),
    "bf8aa68fbd768b528b92f2428d401908bf984d092d9011a9056dad555373c904")
NEXT264="The 484 GiB replay was 88.8 GiB short on disk. Reconcile the 146.5 and 147.5 GiB memory budgets, then check capacity again."


def quote264(bound):
    doc=bound(QUOTE264)
    assert doc["schema"]=="foundation-epoch264-114149276-retained-disk-roster-v1" and doc["epoch"]==264
    assert doc["admission_issued"] is doc["candidate_held"] is doc["replay_launch_authorized"] is doc["publication_authorized"] is False
    assert doc["completion"]==HISTORIC_CUT and bound(HISTORIC_CUT)["fleet"]==F256_FLEET
    x=doc["capacity"]
    q=doc["focused_264_quote"]
    assert x["fits"] is False and x["disk_margin_bytes"]==0 and x["memory_shortfall_bytes"]==0
    assert q["profile"]==pin(ROUTES["264"]["profile"],V3_FIXTURE["profile"])
    assert q["preflight"]==pin(ROUTES["264"]["preflight"],V3_FIXTURE["preflight"])
    assert (q["sampled_tree_cap_bytes"],q["filesystem_guard_sampling_allowance_bytes"])==(484<<30,10<<30)
    assert x["candidate_disk_bytes"]==q["candidate_disk_bytes"]==(494<<30)+(128<<20)
    assert x["required_disk_bytes"]==x["protected_existing_disk_bytes"]+x["candidate_disk_bytes"]
    assert x["required_disk_bytes"]-x["available_disk_bytes"]==x["disk_shortfall_bytes"]==95308400791
    assert x["candidate_total_memory_bytes"]==q["candidate_memory_bytes"]==(146<<30)+(512<<20)
    return dict(quote=QUOTE264,admitted=False,tree_bytes=484<<30,disk_shortfall_bytes=x["disk_shortfall_bytes"],
                quoted_memory_bytes=q["candidate_memory_bytes"],launcher_expected_memory_bytes=(147<<30)+(512<<20),
                memory_shortfall_bytes=0,memory_accounting_review=True)


"""Validate only the closed E256 retry. A different claim requires its own evidence."""
from datetime import datetime, UTC, timedelta

F256_DIR="/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-r2-failure-aa101df9-v1014-dec12-v1/"
FAILURE256=dict(path=F256_DIR+"failure.json",sha256="536e9b6ead40e89c58bd985a2c4b9df94455b751d0caf3f6e7f8c1e533b5f969")
F256_UNIT="horizon-upload-256-current-reader-v1.service"
F256_IID="aa101df9e40c4467a671fe4e113de5f6"
F256_STATE="/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/"
F256_CLAIM=dict(path=F256_STATE+"pipeline-claim.json",sha256="711b96fe7998b9be70618f8256fed5705e40f268142c0422994fd4f7286d1908")
F256_ADM=dict(path=F256_STATE+"admission.json",sha256="852a4621a0e031fbc164202a1c9506949089c4d579e1b371c9f450b05582f7ec")
F256_START=dict(path=F256_STATE+"launch.json",sha256="678c1a08d9c791edfb26b6585b4d0ca014152965304e4f0a0b0e71f387a32756")
F256_POST=dict(path=F256_DIR+"post.json",sha256="3a0e7677dec60f59190566184d20c3b60c280dd4c996f54fc2728957d811bde3")
F256_FLEET=dict(path="/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1014/fleet.json",
    sha256="c7eec034921794ec963e5e88ed71260b0fd1c24e19b00a54d3f1aa245e0ff3c8")
F256_CONFIG=dict(path="/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1014/reporting-config.json",
    sha256="418bd053cbb78e2b5b6214dbe5121d347e85a63b242ffe1380a60eca055a32eb")


def failure256(config,bound,*,historical=False):
    """Require the original reader claim and independently bound terminal proof, without a log or payload scan."""
    if historical:
        assert config==bound(F256_CONFIG) and "failure256" not in config
    else:
        assert config["failure256"]==FAILURE256
    assert config["delivery256"]==dict(claim=F256_CLAIM)
    f=bound(FAILURE256)
    assert f["schema"]=="foundation-256-delivery-r2-failure-v1"
    assert f["pipeline_claim"]==F256_CLAIM and f["admission"]==F256_ADM and f["launch"]==F256_START
    claim,admit,launch=(bound(q) for q in (F256_CLAIM,F256_ADM,F256_START))
    assert claim["invocation_id"]==f["invocation_id"]==launch["owner"]["InvocationID"]==F256_IID
    assert claim["epoch"]==admit["epoch"]==256 and claim["phase"]=="upload-readback"
    assert claim["unit"]==admit["unit"]==launch["owner"]["Id"]==F256_UNIT
    assert claim["evidence"]==[F256_ADM,F256_START] and launch["admission"]==F256_ADM
    assert claim["expected_exec_start"]==launch["owner"]["ExecStart"]
    assert f["handoff"]==admit["handoff"] and f["pre_inventory"]==admit["inventory"]
    for key in ("archive","sidecar"):
        assert f[key]==admit[key] and f[key]["identity"]["link_count"]==1
    assert f["archive"]["identity"]["length"]==178812904553 and f["sidecar"]["identity"]["length"]==80
    assert f["physically_drained"] is f["identities_unchanged"] is f["full_playback_passed"] is True
    assert f["publication_authorized"] is f["retirement_authorized"] is f["delivery_completed"] is False
    assert f["delivery_receipts"]==[] and type(f["exit_code"]) is int and f["exit_code"]==1
    assert (f["error_code"],f["operation"],f["remote_pair"])==("AccessDenied","CreateMultipartUpload","missing")
    owner=f["owner"]
    expected=dict(Id=F256_UNIT,InvocationID=F256_IID,Result="exit-code",ExecMainCode="1",ExecMainStatus="1",
        ActiveState="failed",SubState="failed",MainPID="0",ControlPID="0",ControlGroup="",Job="",NRestarts="0")
    assert all(owner[k]==v for k,v in expected.items()) and owner["ExecMainPID"]==launch["owner"]["MainPID"]
    assert owner["ExecMainExitTimestamp"]=="Sat 2026-12-12 20:00:20 UTC"
    assert f["local_full_playback"]==dict(blocks=396619,skips=35381,slots=432000,transactions=643571008,
        stream_sha256="0277c333a84c528e64082535126b37d70a60a2091510d3a93e3ecba881d974b5")
    assert f["post_inventory"]==F256_POST
    post=bound(F256_POST)
    assert post["accepted_fleet"]==F256_FLEET and post["observed"]==dict(epoch=256,state="missing",
        archive_etag=None,archive_length=None,archive_metadata_sha256=None,sidecar_sha256=None,native_composite_sha256=False)
    assert f["operator_owner"]=="Foundation root" and f["active_work"]=="Investigating R2 upload authorization and qualifying the retry"
    assert f["repair_start_utc"]=="2026-12-12T20:04:38Z" and f["observed_at"]=="2026-12-12T20:09:33.814360+00:00"
    assert f["remaining_stage_seconds"]==dict(independent_current_reader_revalidation=16200,multipart_upload=3600,
        source_revalidation_and_sidecar_commit=900,upload_access_investigation_and_requalification=10800,whole_object_readback=4500)
    return f


def gate256(config,plan,bound):
    f=failure256(config,bound)
    claim=bound(F256_CLAIM)
    assert [r for r in plan["pipeline_claims"] if r["epoch"]==256 or r["unit"]==F256_UNIT]==[claim]
    gate=plan["gates"]["256"]
    assert gate["state"]=="post-replay-pipeline"
    assert all(x in gate["evidence"] for x in [F256_CLAIM,F256_ADM,F256_START])
    for r in (FAILURE256,F256_POST):
        if r not in gate["evidence"]:
            gate["evidence"].append(r)
    gate["next_action"]="Local playback passed. R2 denied multipart upload. Check write access and requalify the uploader before retrying. Retain the local archive and checksum."
    return f


def closed256(config,fleet,e256,bound):
    f=failure256(config,bound)
    row=e256["reconcile"](fleet,e256["checked"](delivery_view(config,bound),bound))
    assert row["live"] is False and row["expected_invocation_id"]==F256_IID
    assert row["unit"]["Id"]==F256_UNIT and row["unit"]["MainPID"]=="0" and not row["unit"]["ControlGroup"]
    assert row["unit"]["ActiveState"] in ("failed","inactive") and row["unit"].get("InvocationID","") in ("",F256_IID)
    assert e256["inventory256"](fleet["inventory"])==bound(F256_POST)["observed"]
    assert datetime.fromisoformat(f["observed_at"])<=datetime.fromisoformat(fleet["sampled_at_utc"])
    return f


def check_failed_owner256(f,props):
    assert props["Id"]==F256_UNIT and props["MainPID"]=="0" and not props["ControlGroup"]
    assert props["NRestarts"]=="0"
    if props["ActiveState"]=="failed":
        assert props["SubState"]=="failed" and props["InvocationID"]==f["invocation_id"]
    else:
        assert (props["ActiveState"],props["SubState"])==("inactive","dead")
        assert props.get("InvocationID","") in ("",f["invocation_id"])


def restat256(f):
    # Only executed in the root reporter's prepublication and pre-refresh checks.
    assert not os.path.lexists(F256_STATE+"completion.json")
    for name in ("archive","sidecar"):
        item=f[name];path=Path(item["path"]);s=path.lstat();x=item["identity"]
        assert path.resolve(strict=True)==path
        assert (s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_uid,s.st_gid,s.st_nlink)==(
            x["device"],x["inode"],x["length"],x["mode"],x["uid"],x["gid"],x["link_count"])
        assert (s.st_ctime_ns,s.st_mtime_ns)==(x["changed_seconds"]*10**9+x["changed_nanoseconds"],
            x["modified_seconds"]*10**9+x["modified_nanoseconds"])


def project256(f,lane,stamp,recheck):
    assert stamp>=datetime.fromisoformat(f["observed_at"])
    assert lane["epoch"]==256 and lane["slot"]==111023999 and lane["executing_replay"] is False
    start=datetime.fromisoformat(f["repair_start_utc"])
    budget=dict(f["remaining_stage_seconds"])
    key="upload_access_investigation_and_requalification"
    # Decrement only the active investigation, never the future reader/upload/readback stages.
    budget[key]=max(1800,budget[key]-int((stamp-start).total_seconds()))
    keep={k:lane[k] for k in ("lane_occupied_seconds","lane_occupied_partial","epoch_age_seconds") if k in lane}
    lane.clear()
    lane.update(keep,epoch=256,slot=111023999,state="Repairing",work="Upload access repair",
        executing_replay=False,started_at=start.isoformat(),phase_started_at=start.isoformat(),phase_observed_at=stamp.isoformat(),
        attention="Local playback passed. R2 denied the multipart upload. Both objects are absent. Checking write access before retrying.",
        eta=(stamp+timedelta(seconds=sum(budget.values()))).isoformat(),
        eta_basis="Remaining access checks, local revalidation, upload, readback and checksum commit.")
    size=f["archive"]["identity"]["length"]
    evidence=dict(operator_owner=f["operator_owner"],active_work=f["active_work"],native_invocation_claimed=False,owner=None,
        phase=lane["work"],failed_delivery=FAILURE256,admission=F256_ADM,launch=F256_START,pipeline_claim=F256_CLAIM,
        failure_reason=f["gate"],local_full_playback=f["local_full_playback"],archive_bytes=size,publication_authorized=False)
    return dict(lane=lane,evidence=evidence,started=start,stamp=stamp,size=size,allowances=budget,recheck=recheck,phase="verification")


def repair256(config,plan,lanes,closed,measurements,fleet,mod,e256,bound,stamp):
    f=closed256(config,fleet,e256,bound)
    assert datetime.fromisoformat(f["observed_at"])<=stamp
    assert 256 not in closed and 256 in lanes
    m=measurements[256]
    assert m["delivery_live"] is m["ready_pair"] is m["verified_drain"] is False
    assert m["delivery"]==config["delivery256"] and m["accepted_gate"]==plan["gates"]["256"]
    assert all(x in m["accepted_gate"]["evidence"] for x in (FAILURE256,F256_POST,F256_CLAIM,F256_ADM,F256_START))
    def recheck():
        assert failure256(config,bound)==f
        check_failed_owner256(f,mod["props"](F256_UNIT))
        restat256(f)
    recheck()
    row=project256(f,lanes[256],stamp,recheck)
    m.update(phase_evidence=row["evidence"])
    closed[256]=row


# E264's new roster and linked fleet are one generation. The original retained
# collector, installed E230 dispatcher and installed E264 verifier stay independent.
CHARGES_PRIVATE="5a69ae127541567f81aa8a94d69ead1d8c061b3b"
CHARGES_PUBLIC="bd06797272ef805ff0a6727cd7938a51508a0f5e"
CHARGES_OPERATOR="809407dcebb145c70cca583bdf1234884e2d1f09"
CHARGES_ROOT=P/"foundation264-114149276-charges-restored-dec12"
CHARGES_TREE=P/"foundation264-memory-v1014-private-dec12"
CHARGES_KIT="horizon264-114149276-memory-controls-v1015-dec12-v1-"
CHARGES_LEDGER="8c1c85e777e867a2ad3b152039364c692f086b21c29b8a0e6c6cb1847b80c138"
CHARGES_PREPARED=pin(COMBINED_BASE/"264-114149276-memory-controls-v1015-dec12-v1/controls/prepared-kits.json",
    "2b36e8ce9d6dc860108483350ef45ace8b4dd5d33373d7323d5fc8774f9c4910")
CHARGES_DONOR=pin(combined_kit("native")/"native-roster-release.json",
    "b0929a006186d21f04a33236848003228cc3f6670d441f093401f62d5e11f5c0")
CHARGES_NATIVE="d362045c8cbab5764f6428e084d32873528ae8293a2933e2d42b1c10049e9f2c"
CHARGES_FLEET="d05782ba619d453ed56fcd9e5c4bbc1f3727a29825ce851786c46a5834196d8c"
CHARGES_FILE=COMBINED_ROSTER+"/focused.rs"
CHARGES_ALIAS=CHARGES_FILE[:-3]+"_startup264_charges_v1.rs"
CHARGES_SHA="909548a5142626088ef1cbfcd5f1034408204bbe9fbf2752e04b67ed2288b6fb"
CHARGES_INSTALLED230=pin(SWITCH230/"verified-installation.json",
    "41c4992209c3a785d32ef30f137dbab57a9c14b1603669dd573b0b654298d944")
CHARGES_MEMORY=(147<<30)+(512<<20)
VERIFIED_DRAIN266=pin(VERIFIER266/"verified-drain.json",
    "040ecd2d2f9ecf4c65ba9c1ab697b1dfe17d1cb0378d86ab79d397762ede1a47")
CHARGES_NEXT="The watcher budget is corrected. Check the current 147.5 GiB RAM and 494.125 GiB disk requirements before starting the replay."


def keep_drain266(config,bound):
    drain=bound(VERIFIED_DRAIN266)
    assert drain["guarded_producer_closed"] is True and drain["publication_authorized"] is False
    assert drain["verifier_invocation"]=="85d2b2a13afb4161a3327b7d754779ab" and drain["pid1_success_cursor"].startswith("s=")
    assert drain["completion"]==pin(VERIFIER266/"completion.json","823d0b392a2645c0150fa7a18be1bb05ec6ab4433ce8211b6e48d011626d7d0b")
    assert drain["launch"]==pin(VERIFIER266/"launch.json","b1398ab35b935157f26644e3e0600b59433fee564553a1ced4230d4799faa636")
    add_evidence(config,"266",[VERIFIED_DRAIN266],bound)


def charges_kit(kind):
    assert kind in ("native","fleet")
    return V/(CHARGES_KIT+kind)


def charges_shape(spec):
    assert "combined" in spec
    c=spec["combined"]
    assert c["observe"] is False and c["installation230"]==CHARGES_INSTALLED230
    assert c["builds"]=={k:pin(combined_kit(k)/"accepted-build.json",v) for k,v in
                          (("native",CHARGES_NATIVE),("fleet",CHARGES_FLEET))}
    q=spec["charges"]
    assert q.keys()=={"builds"} and q["builds"].keys()=={"native","fleet"}
    for k,item in q["builds"].items():
        assert item==pin(charges_kit(k)/"accepted-build.json",item["sha256"])
        assert item["sha256"] not in (*STARTUP_ACCEPTED.values(),CHARGES_NATIVE,CHARGES_FLEET)
    assert q["builds"]["native"]["sha256"]!=q["builds"]["fleet"]["sha256"]


def charges_source(tip):
    name=NEW264_FOLDER+"source_gate.py"
    path=CHARGES_ROOT/name
    assert path.resolve(strict=True)==path and hashlib.sha256(path.read_bytes()).hexdigest()==PRODUCER_FILES["source_gate.py"]
    raw=git(CHARGES_TREE,"show",CHARGES_PUBLIC+":"+NEW264_FOLDER+"charge-relocations.json")
    assert hashlib.sha256(raw).hexdigest()==CHARGES_LEDGER
    ledger=json.loads(raw)
    assert ledger["private"]==CHARGES_PRIVATE and ledger["previous_private"]==COMBINED_PRIVATE
    assert ledger["canonical"].keys()=={CHARGES_FILE}
    row=ledger["canonical"][CHARGES_FILE]
    assert row["sha256"]==CHARGES_SHA and row["compiled"]==CHARGES_ALIAS
    assert row["previous_copy"]==CHARGES_FILE[:-3]+"_startup264_v3.rs"
    assert ledger["candidate_memory_bytes"]==CHARGES_MEMORY and ledger["watcher_memory_bytes"]==2<<30
    assert ledger["publication_authorized"] is ledger["production_admitted"] is ledger["compiled"] is False
    assert git(CHARGES_TREE,"rev-parse","HEAD").decode().strip()==CHARGES_PRIVATE
    for rev in (CHARGES_OPERATOR,tip):
        assert git(CHARGES_TREE,"show",rev+":"+name)==path.read_bytes()
    gate=runpy.run_path(str(path))
    assert gate["PRIVATE"]==CHARGES_PRIVATE and gate["RESTORED"]==CHARGES_PUBLIC
    assert gate["LEDGER_SHA"]==CHARGES_LEDGER and ledger["native_selectors"]==list(gate["CHARGE_TESTS"])
    return ledger,gate


def charges_proof(spec,review,fresh,ref,bound):
    charges_shape(spec)
    tip=review["tip"]
    prior=review["combined"]
    assert prior["builds"]==spec["combined"]["builds"] and prior["release"]==CHARGES_DONOR
    assert prior["dispatch230"]["verified_installation"]==CHARGES_INSTALLED230
    assert prior["observe"] is False
    actual=spec["charges"]["builds"]
    ledger,gate=charges_source(tip)
    approved=bound(CHARGES_PREPARED)
    assert approved.keys()==actual.keys()==fresh.keys()
    builds,drains,seals,counts={},{},{},{}
    for kind,target in actual.items():
        old=fresh[kind]
        p=approved[kind]
        root=charges_kit(kind)
        assert p["source_revision"]==CHARGES_PRIVATE and p["published_revision"]==CHARGES_PUBLIC
        assert p["kit"]==str(root) and p["worktree"]==str(CHARGES_TREE)
        assert p["admission_release"]==CHARGES_DONOR and p["donor_acceptance"]==prior["builds"][kind]
        assert p["unit"]=="qa-foundation-"+CHARGES_KIT.removeprefix("horizon")+kind+".service"
        tests=ledger["native_selectors"] if kind=="native" else []
        assert p["additional_tests"]==[dict(name=x,ignored=False) for x in tests]
        refs={k:ref(root/k) for k in ("launch.json","verified-drain.json","admission.json","output/build.json",
            "admit.py","build.py","sources.json","account_controller.py","deployment-seal-receipt.json")}
        docs={k:bound(v) for k,v in refs.items() if k.endswith(".json") and k!="sources.json"}
        b=builds[kind]=bound(target)
        build_chain(kind,b,dict(private=CHARGES_PRIVATE),refs,docs,CHARGES_DONOR)
        admission=docs["admission.json"]
        assert admission["duration_seconds"]==p["maximum_seconds"]==(180 if kind=="native" else 240)
        assert admission["fit"]["cpus"]==[20,21,22,23] and admission["private_tmpfs_bytes"]==1<<30
        seal=docs["deployment-seal-receipt.json"]
        assert seal["destination"]==str(root) and seal["publication_authorized"] is False
        assert seal["plan_sha256"]==p["plan"]["sha256"] and seal["sealer_sha256"]==SEALER229
        assert len(seal["members"])==4 and {r["name"]:r["sha256"] for r in seal["members"]}=={
            k:refs[k]["sha256"] for k in ("admit.py","build.py","sources.json","account_controller.py")}
        assert Path(b["artifact"]["path"])==root/"output"/Path(old["artifact"]["path"]).name
        assert ref(Path(b["artifact"]["path"]))==b["artifact"]
        label="roster" if kind=="native" else "fleet"
        gate["check_receipt"](label,target,b,bound)
        assert gate["verify"](label,b,CHARGES_PUBLIC,tip)==CHARGES_PRIVATE
        assert b["source_hashes"][PRODUCT+"verify_private.py"]==ACTOR230["sha256"]
        assert b["source_hashes"][COMBINED_SOURCE]==COMBINED_ACTOR
        assert p["expected"]==dict(files=len(b["source_hashes"]),preserved_exact=len(old["additional_exact_tests"]),
            preserved_passed=len(passed(old)),depfiles={k:len(v) for k,v in b["per_depfile_source_hashes"].items()})
        drains[kind]=refs["verified-drain.json"]
        seals[kind]=refs["deployment-seal-receipt.json"]
        counts[kind]=dict(inputs=len(b["source_hashes"]),tests=len(b["additional_exact_tests"]),executed=len(passed(b)))
    gate["verify_pair"](dict(roster=actual["native"],fleet=actual["fleet"]),ref,bound)
    release=ref(charges_kit("native")/"native-roster-release.json")
    registry=ref(charges_kit("fleet")/"native-registry-tests.json")
    collector=review["startup"]["builds"]["collector"]
    assert collector==prior["collector"]
    assert len(set(builds["native"]["source_hashes"])|set(builds["fleet"]["source_hashes"])|set(bound(collector)["source_hashes"]))==853
    assert git(CHARGES_TREE,"rev-parse","origin/account-updates").decode().strip()==tip
    return dict(private=CHARGES_PRIVATE,published=CHARGES_PUBLIC,builds=actual,release=release,registry=registry,
        prepared=CHARGES_PREPARED,drains=drains,seals=seals,counts=counts,aliases=ledger["canonical"],
        ledger_sha256=CHARGES_LEDGER,collector=collector,candidate_memory_bytes=CHARGES_MEMORY,watcher_memory_bytes=2<<30),builds


def corrected_observer(config):
    return "charges" in config.get("joint_review",{})


def charges_relocation(config,prior,tip):
    review=config["joint_review"]
    new=review["charges"]
    assert all(config[k+"_acceptance"]==new["builds"][k] for k in ("native","fleet"))
    assert new["private"]==CHARGES_PRIVATE and new["published"]==CHARGES_PUBLIC
    assert new["ledger_sha256"]==CHARGES_LEDGER and new["aliases"].keys()=={CHARGES_FILE}
    assert new["candidate_memory_bytes"]==CHARGES_MEMORY and new["watcher_memory_bytes"]==2<<30
    assert review["combined"]["observe"] is False
    old=dict(config,**{k+"_acceptance":review["combined"]["builds"][k] for k in ("native","fleet")})
    legacy=combined_relocation(old,prior,tip)
    copies=dict(legacy["exact_copies"])
    row=new["aliases"][CHARGES_FILE]
    assert row["compiled"]==CHARGES_ALIAS and row["sha256"]==CHARGES_SHA
    assert copies[CHARGES_FILE]==dict(original=row["canonical_sha256"],published=row["previous_copy"],compiled=row["previous_sha256"])
    copies[CHARGES_FILE]=dict(original=row["canonical_sha256"],published=CHARGES_ALIAS,compiled=CHARGES_SHA)
    assert len(copies)==len({v["published"] for v in copies.values()})==5
    assert len(legacy["collector_copies"])==3 and new["collector"]==legacy["collector_acceptance"]
    return dict(previous_source_map=legacy,build_revision=CHARGES_PRIVATE,restoration_revision=CHARGES_PUBLIC,
                fleet_build_revision=CHARGES_PRIVATE,fleet_restoration_revision=CHARGES_PUBLIC,
                observer_fleet=dict(acceptance=new["builds"]["fleet"]),exact_copies=copies,
                collector_copies=legacy["collector_copies"],collector_acceptance=new["collector"],
                ledger_sha256=CHARGES_LEDGER,retained_control_count=853,retained_reader_count=77,
                compiler_drains=new["drains"],checked_counts=new["counts"])


def charge_quote(admission,owner,bound):
    proof=admission["roster"]
    assert proof!=QUOTE264 and re.fullmatch(str(V)+r"/horizon262-foundation-roster-264-114149276-ext4-\d+/roster.json",proof["path"])
    actual=bound(proof)
    assert actual["schema"]=="foundation-epoch264-114149276-retained-disk-roster-v1" and actual["epoch"]==264
    assert actual["admission_issued"] is actual["publication_authorized"] is False
    x=actual["capacity"]
    q=actual["focused_264_quote"]
    assert q["profile"]==admission["profile"] and q["preflight"]==admission["preflight"]
    assert x["fits"] is True and x["candidate_total_memory_bytes"]==q["candidate_memory_bytes"]==CHARGES_MEMORY
    assert x["protected_226_suffix_state"]=="verified-closed" and x["disk_shortfall_bytes"]==x["memory_shortfall_bytes"]==0
    assert x["available_disk_bytes"]-x["required_disk_bytes"]==x["disk_margin_bytes"]>=0
    assert x["required_disk_bytes"]==x["protected_existing_disk_bytes"]+x["candidate_disk_bytes"]
    assert x["candidate_disk_bytes"]==q["candidate_disk_bytes"]==(494<<30)+(128<<20)
    assert q["minimum_free_bytes"]==admission["minimum_free_bytes"]==x["protected_existing_disk_bytes"]-x["guard_floor_bytes"]+(128<<20)
    assert q["candidate_cpus"]==[28,29,30,31,32,33] and (q["guard_cpu"],q["control_cpu"])==(34,35)
    assert set(q["exclusive_online_cpus"])==set(range(28,36))|set(range(92,100))
    assert (owner["AllowedCPUs"],owner["MemoryMax"],owner["MemorySwapMax"])==("35",str(2<<30),"0")
    assert min(admission["fit"]["margins"].values())>=0
    return proof

# The delivery module and the pre-existing E264 charge route are two different
# qualifications. The older delivery and replay records retain their original refs.
UPLOAD_CONTROLS = "upload_controls253"
UPLOADER253 = "horizon253-delivery-controls-v1017-dec12-v1-"
ROOT253 = P/"foundation253-delivery-v1017-private-dec12"
MODULE253 = COMBINED_ROSTER+".rs"
ADDED253 = COMBINED_ROSTER+"/publication253.rs"
COPY253 = COMBINED_ROSTER+"_delivery253.rs"
ALIAS_FILE253 = PREFIX+"epoch253_delivery/aliases.json"
ALIAS_SHA253 = "dbf0cd861bd2b439252397c052251dbbc56dfdee52488eacdf4603a014090620"
REGISTRY_SHA253 = "ada0ecb93416982c02cf942e5f3ec1697c8539b24375992121af0c9898f3c478"
BASE253 = "b4467093c57658c091b2446714f864e56b0a7cdf"
SELECTORS253 = PREFIX+"epoch253_delivery/selectors.json"
SELECTORS_SHA253 = "5ff16c97bbb8e687d67ab27efb7cc4fd0f3068d724c4cbf7b524aef5aef34538"
LEGACY_REGISTRY253 = "a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead"
RELEASE253 = pin(charges_kit("native")/"native-roster-release.json",
    "9fb8fd767d0a539dfdae700b62b121e7762bc5cf47bef1bd8f098da8c269e1bf")
PRIOR253 = {k:pin(charges_kit(k)/"accepted-build.json",h) for k,h in (
    ("native","10fbd8fa89457964fbee9fc4a1da6c161f12f69c6084ca2b3e5b16d829acd6e8"),
    ("fleet","2e16872c9d61ab03039d3882932c1c1ba0a6c6772632444a1892850bdbddf7bb"))}
# Signed into this source by the operator after independent source review.
ROUTE253 = {'build': '07acf786e60b46e32edc11dde81a2fd270dcbd55', 'published': '555d1b661570cb773ce16be5d45c8c95a5d638ee', 'module': 'f7d88144d7677f426c47c8045b407745014b998fb0e0cbeec533c60ad3be37e1', 'selectors': ['native262::foundation_roster::publication253::tests::exact_sync', 'native262::foundation_roster::publication253::tests::exact_reader', 'native262::foundation_roster::publication253::tests::committed_only', 'native262::foundation_roster::publication253::tests::correct_sample', 'native262::foundation_roster::publication253::tests::publisher_only', 'native262::foundation_roster::publication253::tests::missing_only', 'native262::foundation_roster::publication253::tests::exact_capacity', 'native262::foundation_roster::publication253::tests::matched_playback', 'native262::foundation_roster::publication253::tests::whole_readback', 'native262::foundation_roster::publication253::tests::current_build', 'native262::foundation_roster::publication253::tests::private_frame_rejects_wrong_origins_or_key_shapes', 'native262::foundation_roster::publication253::tests::same_frame_handshake_is_directional', 'native262::foundation_roster::publication253::tests::multipart_proof_must_be_complete', 'native262::foundation_roster::publication253::tests::access_plan_uses_the_committed_pair', 'native262::foundation_roster::publication253::tests::service_identity_requires_exact_sandbox', 'native262::foundation_roster::publication253::tests::reader_login_and_trial'], 'descriptor': '253-delivery-v1017-dec12-v1/prepared-kits.json', 'build_cpus': [48, 49, 50, 51], 'build_allowed': '48-51'}
LIB253 = "libhorizon_singleton211_launch.d"


def upload_kit253(kind):
    assert kind in PRIOR253
    return V/(UPLOADER253+kind)


def upload_shape253(spec):
    assert spec["charges"]["builds"] == PRIOR253
    x=spec[UPLOAD_CONTROLS]
    assert set(x)=={"builds","prepared"} and set(x["builds"])==set(PRIOR253)
    p=x["prepared"]
    assert p==pin(COMBINED_BASE/ROUTE253["descriptor"],p["sha256"]) and int(p["sha256"],16)
    for role,item in x["builds"].items():
        assert item==pin(upload_kit253(role)/"accepted-build.json",item["sha256"])
    assert len({r["sha256"] for r in [*PRIOR253.values(),*x["builds"].values(),p]})==5
    return x


def upload_ledger253(raw):
    assert hashlib.sha256(raw).hexdigest()==ALIAS_SHA253
    z=json.loads(raw)
    assert z["schema"]=="foundation-epoch253-reader-delivery-relocations-v1"
    assert z["donor"]==CHARGES_PRIVATE and z["source"]==ADDED253
    assert z["baseline"]==BASE253
    rows=z["canonical"]
    assert len(rows)==len({r["compiled_copy"] for r in rows.values()})==5
    assert rows[MODULE253]==dict(accepted_copy=COMBINED_ROSTER+"_joint230_dispatch_v1.rs",
        accepted_sha256=COMBINED_CHANGED[MODULE253],canonical_sha256=LEGACY_REGISTRY253,
        compiled_copy=COPY253,compiled_sha256=REGISTRY_SHA253)
    for name,entry in rows.items():
        if name!=MODULE253:
            assert entry["accepted_copy"]==entry["compiled_copy"]
            assert entry["accepted_sha256"]==entry["compiled_sha256"]
    return rows


def upload_source253(tip):
    rev,pub=ROUTE253["build"],ROUTE253["published"]
    assert ROOT253.resolve(strict=True)==ROOT253
    def call(*args):return git(ROOT253,*args)
    assert call("rev-parse","HEAD").decode().strip()==rev
    assert call("show","-s","--format=%P",rev).decode().split()==[BASE253]
    assert call("show","-s","--format=%P",pub).decode().split()==[rev]
    assert call("rev-parse","origin/account-updates").decode().strip()==tip
    for a,b in ((CHARGES_PRIVATE,BASE253),(CHARGES_PUBLIC,BASE253),(rev,pub),(pub,tip),("c796cf62ebce5b84519b6a598e8785d14d1bf57c",tip)):
        call("merge-base","--is-ancestor",a,b)
    raw=call("show",rev+":"+ALIAS_FILE253)
    rows=upload_ledger253(raw)
    selectors=call("show",rev+":"+SELECTORS253)
    assert hashlib.sha256(selectors).hexdigest()==SELECTORS_SHA253 and json.loads(selectors)==ROUTE253["selectors"]
    for name,row in rows.items():
        assert hashlib.sha256(call("show",BASE253+":"+name)).hexdigest()==row["canonical_sha256"]
        assert hashlib.sha256(call("show",CHARGES_PRIVATE+":"+name)).hexdigest()==row["accepted_sha256"]
        compiled=call("show",rev+":"+name)
        assert hashlib.sha256(compiled).hexdigest()==row["compiled_sha256"]
        assert call("show",rev+":"+row["compiled_copy"])==compiled
    assert set(call("diff","--name-only","--no-renames",rev,pub).decode().splitlines())==rows.keys()
    source=call("show",rev+":"+ADDED253)
    assert hashlib.sha256(source).hexdigest()==ROUTE253["module"]
    assert hashlib.sha256(call("show",rev+":"+MODULE253)).hexdigest()==REGISTRY_SHA253
    for commit in {tip,pub}:
        assert call("show",commit+":"+ALIAS_FILE253)==raw
        assert call("show",commit+":"+SELECTORS253)==selectors
        assert call("show",commit+":"+ADDED253)==source
        for path,r in rows.items():
            for name,digest in [(path,r["canonical_sha256"]),(r["accepted_copy"],r["accepted_sha256"]),
                                (r["compiled_copy"],r["compiled_sha256"])]:
                assert hashlib.sha256(call("show",commit+":"+name)).hexdigest()==digest
    return rows


def upload_maps253(kind,old,new):
    assert kind in PRIOR253 and old["source_revision"]==CHARGES_PRIVATE
    assert new["source_revision"]==ROUTE253["build"]
    before=old["per_depfile_source_hashes"]
    after=new["per_depfile_source_hashes"]
    assert before.keys()==after.keys()
    delta={MODULE253:REGISTRY_SHA253, ADDED253:ROUTE253["module"]}
    assert old["source_hashes"][MODULE253]==COMBINED_CHANGED[MODULE253]
    assert ADDED253 not in old["source_hashes"] and COPY253 not in old["source_hashes"]
    assert new["source_hashes"]==old["source_hashes"]|delta
    assert new["source_hashes"][CHARGES_FILE]==CHARGES_SHA
    assert new["source_hashes"][COMBINED_SOURCE]==COMBINED_ACTOR
    changed={"native":{LIB253,"roster-tests.d"},"fleet":{LIB253}}[kind]
    assert {n for n,r in before.items() if MODULE253 in r}==changed
    for name,row in before.items():
        assert after[name]==(row|delta if name in changed else row)
    assert {k:x for r in after.values() for k,x in r.items()}==new["source_hashes"]
    assert len(new["source_hashes"])=={"native":324,"fleet":697}[kind]
    extra=set(ROUTE253["selectors"]) if kind=="native" else set()
    tests=new["additional_exact_tests"]
    assert extra.isdisjoint(old["additional_exact_tests"])
    assert set(tests)==set(old["additional_exact_tests"])|extra
    assert passed(old)|extra<=passed(new)
    for name,text in tests.items():
        assert ("test "+name+" ... ok") in text.splitlines()
        assert "1 passed; 0 failed; 0 ignored" in text


def upload_pair253(checked,refs,builds,release,registry,previous,ac,reg):
    n,f=builds["native"],builds["fleet"]
    assert n["invocation_id"]!=f["invocation_id"]
    assert n["per_depfile_source_hashes"][LIB253]==f["per_depfile_source_hashes"][LIB253]
    assert f["native_registry_test_prerequisite"]==registry
    assert ac==dict(schema="foundation-private-verification-roster-release-v1",build=refs["native"],
        roster=n["artifact"],source_revision=ROUTE253["build"],producer_admitted=False,publication_authorized=False)
    assert previous["native_acceptance"]==PRIOR253["native"] and previous["native_release"]==RELEASE253
    selected=previous["selectors"]+ROUTE253["selectors"]
    assert len(previous["selectors"])==127 and len(set(selected))==len(selected)
    assert set(selected)<=set(n["additional_exact_tests"])
    assert reg==dict(schema=previous["schema"],source_revision=ROUTE253["build"],
        native_source_revision=ROUTE253["build"],native_acceptance=refs["native"],native_launch=n["launch"],
        native_release=release,selectors=selected,compiled_input_count=324,fleet_test_execution_claimed=False)
    assert len(set(n["source_hashes"])|set(f["source_hashes"])|set(checked["source_hashes"]))==854


def upload_proof253(spec,actual,old_images,ref,bound):
    subset=upload_shape253(spec)
    controls=actual["charges"]
    assert controls["builds"]==PRIOR253 and controls["release"]==RELEASE253
    assert controls["private"]==CHARGES_PRIVATE and controls["published"]==CHARGES_PUBLIC
    assert controls["registry"]["sha256"]=="cfa660db323e2797bf629aae5d85269545e522ed98c99da5be1f9608d84e74e7"
    aliases=upload_source253(actual["tip"])
    prepared=bound(subset["prepared"])
    upload_prepared253(prepared)
    builds,drains,seals,counts={},{},{},{}
    for role,target in subset["builds"].items():
        previous=old_images[role]
        root=upload_kit253(role)
        p=prepared[role]
        assert p["source_revision"]==ROUTE253["build"] and p["published_revision"]==ROUTE253["published"]
        assert p["worktree"]==str(ROOT253) and p["kit"]==str(root)
        assert p["unit"]=="qa-foundation-"+root.name.removeprefix("horizon")+".service"
        assert p["admission_release"]==RELEASE253 and p["donor_acceptance"]==PRIOR253[role]
        assert p["maximum_seconds"]=={"native":180,"fleet":240}[role]
        assert p["additional_tests"]==[dict(name=t,ignored=False) for t in (
            ROUTE253["selectors"] if role=="native" else [])]
        refs={k:ref(root/k) for k in ("launch.json","verified-drain.json","admission.json","output/build.json",
            "admit.py","build.py","sources.json","account_controller.py","deployment-seal-receipt.json")}
        docs={k:bound(v) for k,v in refs.items() if k.endswith(".json") and k!="sources.json"}
        b=builds[role]=bound(target)
        build_chain(role,b,dict(private=ROUTE253["build"]),refs,docs,RELEASE253)
        compiler_owner253(p["unit"],docs)
        admit=docs["admission.json"]
        assert admit["duration_seconds"]==p["maximum_seconds"] and admit["private_tmpfs_bytes"]==1<<30
        assert admit["fit"]["cpus"]==ROUTE253["build_cpus"]
        seal=docs["deployment-seal-receipt.json"]
        assert seal["destination"]==str(root) and seal["publication_authorized"] is False
        assert seal["plan_sha256"]==p["plan"]["sha256"] and seal["sealer_sha256"]==SEALER229
        assert len(seal["members"])==4 and {r["name"]:r["sha256"] for r in seal["members"]}=={
            k:refs[k]["sha256"] for k in ("admit.py","build.py","sources.json","account_controller.py")}
        assert Path(b["artifact"]["path"])==root/"output"/Path(previous["artifact"]["path"]).name
        assert ref(Path(b["artifact"]["path"]))==b["artifact"]
        upload_maps253(role,previous,b)
        assert seal["members"] and refs["account_controller.py"]["sha256"]=="2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"
        assert admit["fit"]["ram_bytes"]==6<<30 and admit["fit"]["persistent_bytes"]==128<<20
        assert admit["fit"]["siblings"]==[112,113,114,115]
        assert len(previous["additional_exact_tests"])==dict(native=166,fleet=62)[role]
        drains[role]=refs["verified-drain.json"]
        seals[role]=refs["deployment-seal-receipt.json"]
        counts[role]=dict(inputs=len(b["source_hashes"]),tests=len(b["additional_exact_tests"]),executed=len(passed(b)))
    release=ref(upload_kit253("native")/"native-roster-release.json")
    registry=ref(upload_kit253("fleet")/"native-registry-tests.json")
    collector=controls["collector"]
    upload_pair253(bound(collector),subset["builds"],builds,release,registry,bound(controls["registry"]),
                   bound(release),bound(registry))
    # Current, published and private revisions must match each compiled file.
    # Reuse the donor's exact batch reader. The donor and new module registries
    # have separate immutable paths at the current branch tip.
    _,gate=charges_source(actual["tip"])
    hashes={}
    for b in builds.values():
        for name,digest in b["source_hashes"].items():
            assert hashes.setdefault(name,digest)==digest
    gate["verify_rows"](hashes,ROUTE253["build"])
    moved={aliases[n]["compiled_copy"] if n in aliases else n:h for n,h in hashes.items()}
    assert len(moved)==len(hashes)
    for rev in {ROUTE253["published"],actual["tip"]}:
        gate["verify_rows"](moved,rev)
    assert git(ROOT253,"rev-parse","origin/account-updates").decode().strip()==actual["tip"]
    return dict(private=ROUTE253["build"],published=ROUTE253["published"],builds=subset["builds"],
                release=release,registry=registry,prepared=subset["prepared"],drains=drains,seals=seals,
                aliases=aliases,counts=counts,ledger_sha256=ALIAS_SHA253,collector=collector)


def upload_relocation253(config,prior,tip):
    review=config["joint_review"]
    new=review[UPLOAD_CONTROLS]
    assert new["private"]==ROUTE253["build"] and new["published"]==ROUTE253["published"]
    assert all(config[k+"_acceptance"]==new["builds"][k] for k in PRIOR253)
    assert review["charges"]["builds"]==PRIOR253 and new["ledger_sha256"]==ALIAS_SHA253
    old=dict(config,**{k+"_acceptance":PRIOR253[k] for k in PRIOR253})
    legacy=charges_relocation(old,prior,tip)
    copies=dict(legacy["exact_copies"])
    assert new["aliases"].keys()==copies.keys()
    for name,entry in new["aliases"].items():
        assert copies[name]==dict(original=entry["canonical_sha256"],published=entry["accepted_copy"],
                                  compiled=entry["accepted_sha256"])
        if name==MODULE253:
            assert entry["compiled_copy"]==COPY253 and entry["compiled_sha256"]==REGISTRY_SHA253
            copies[name]=dict(original=entry["canonical_sha256"],published=COPY253,compiled=REGISTRY_SHA253)
        else:
            assert entry["compiled_copy"]==entry["accepted_copy"] and entry["compiled_sha256"]==entry["accepted_sha256"]
    assert len(copies)==len({v["published"] for v in copies.values()})==5
    assert len(legacy["collector_copies"])==3 and new["collector"]==legacy["collector_acceptance"]
    return dict(previous_source_map=legacy,build_revision=new["private"],restoration_revision=new["published"],
                fleet_build_revision=new["private"],fleet_restoration_revision=new["published"],
                observer_fleet=dict(acceptance=new["builds"]["fleet"]),exact_copies=copies,
                collector_copies=legacy["collector_copies"],collector_acceptance=new["collector"],
                ledger_sha256=ALIAS_SHA253,retained_control_count=854,retained_reader_count=77,
                compiler_drains=new["drains"],checked_counts=new["counts"])


def upload_prepared253(prepared):
    assert set(prepared)=={"helper","native","fleet"}
    helper=V/"horizon253-write-helper-build-v1017-dec12-v1"
    for kind,row in prepared.items():
        kit=helper if kind=="helper" else upload_kit253(kind)
        assert row["kit"]==str(kit) and row["unit"]=="qa-foundation-"+kit.name.removeprefix("horizon")+".service"
        assert row["admission_release"]==RELEASE253
        assert row["physical_cpus"]==[48,49,50,51] and row["excluded_siblings"]==[112,113,114,115]
        assert row["memory_bytes"]==6<<30 and row["maximum_seconds"]==(240 if kind=="fleet" else 180)
        assert row["persistent_bytes"]==(512 if kind=="helper" else 128)<<20
        assert row["plan"]==pin(
            (COMBINED_BASE/ROUTE253["descriptor"]).parent/kind/"deployment-plan.json",row["plan"]["sha256"])
        assert row["descriptor"]==dict(sources=dict(helper=3,native=3946,fleet=3956)[kind],
            vectors=2 if kind=="helper" else 3, dependencies=9 if kind=="helper" else 34)
        if kind=="helper":
            assert row["worktree"]==str(P/"foundation253-access-v1017-dec12")
            assert row["source_revision"]==row["published_revision"]=="c796cf62ebce5b84519b6a598e8785d14d1bf57c"
            assert row["donor_acceptance"]==pin(V/"horizon296-publication-linked-build-v3/output/build.json",
                 "d354ab162a1527545b5f3f5a81e8b68b2a11d625c46e1226708d493224c9f9ed")
            tests=row["additional_tests"]
            assert len(tests)==len({r["name"] for r in tests})==14
            assert all(r["ignored"] is False for r in tests)


def compiler_owner253(unit,docs):
    """Bind the unit through both lifecycle receipts and the actual compiler cgroup."""
    assert unit==docs["admission.json"]["unit"]==docs["verified-drain.json"]["unit"]
    owner=docs["launch.json"]["owner"]
    assert set(owner)=={"AllowedCPUs","ControlGroup","InvocationID","MainPID","MemoryMax","MemorySwapMax"}
    assert owner["ControlGroup"]=="/system.slice/"+unit
    assert owner["InvocationID"]==docs["verified-drain.json"]["invocation_id"]
    assert re.fullmatch("[1-9][0-9]*",owner["MainPID"]) and int(owner["MainPID"])>1
    assert owner["MemoryMax"]==str(6<<30) and owner["MemorySwapMax"]=="0"
