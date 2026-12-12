"""Exact offline contract. No host observation or payload access in the plan renderer."""
import datetime
import hashlib
import json
import re
import runpy
from pathlib import Path
from types import SimpleNamespace

if not __debug__:
    raise SystemExit("Assertions required")

HERE = Path(__file__).resolve().parent
V = Path("/var/lib/jetstreamer")
HOME = Path("/home/ubuntu/.jetstreamer-private")
PRODUCTION = HOME / "qualification-230-99698428-retained-v2"
INTEGRATION = "25b7a267001030346a362382b1f58e331a487345"
SOURCE_REV = "00772fc1abd87b84096bec1c5669fb6912291cb1"
SOURCE_RUST = {"tools/horizon257-source-profile/src/bin/epoch230_99698428_retained_v2_source.rs":
               "e93363590b0743c89ff1587a87ce26f711bf6ad4bf805e63c51cbc84caa46f8c"}
STOCK = "46b4b4ad551b9f7866a8aa6fb8569dc9e9917908"
STOCK_FILES = {
    "jetstreamer-node/src/main.rs": "e477ab534d0a0681348e272cd16879c37b4b287585c3c7df0db0ba8de628a107",
    "jetstreamer-node/src/historical.rs": "cc67feab4e38d0dac1be4138c98d4103136cd70a44e9eb7f2582ef49c44b3ef3",
    "historical-runtime/v1_6_20/worker/src/main.rs": "1281c931010da8df6582bd1b2568f1262d1bd2381ee3f11fcc864ee66101458b",
}
BUILD = V / "horizon230-99698428-retained-source-build-dec12-v2"
OLD = V / "horizon230-99689371-retained-workerless-dec12-v2"
OLD_ROOT = HOME / "qualification-230-99689371-retained-v2-fixture-v1"
NEG, EOF = "workerless", "worker-eof"
CPU, GUARD_CPU = 38, 39
G = 1 << 30
RAM, DISK = 3 * G, 144 << 20
MAXIMUM, HEADROOM = 90, 150
FIELDS = ("device", "inode", "size", "ctime_ns", "mtime_ns", "uid", "gid", "mode")
PAIR_MODULES = {
    "cpu266.py": ("epoch212_91677935_to_266_cpu", "f9cf790ffa189ab74b94d7e4ea92ff37f67a254ee65852374b062335997b2d45"),
    "delivery_pair.py": ("epoch212_91677935_delivery_transition", "3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553"),
    "controls266.py": ("epoch212_91677935_to_266", "0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723"),
}
SOURCE_MODULES = {
    "contract.json": "e641b8bd281e800e6e18021277d0680fa7219e549850bb6d1319237fb1aadab3",
    "bind_closure.py": "04e3d141887510c41d99cb8554743b5a7b73b703a75f81c3e1f82e4566f0d06e",
    "successor-route.json": "131285cd945f4bce1c5f8103ad7e754fac48ba604dac9afc98a5ea74725b7c16",
}


def kit(phase):
    assert phase in (NEG, EOF)
    return V / f"horizon230-99698428-retained-{phase}-dec12-v{3 if phase==NEG else 4}"


def unit(phase):
    return "horizon-qualify-" + kit(phase).name.removeprefix("horizon") + ".service"


def root(phase):
    assert phase in (NEG, EOF)
    return PRODUCTION.with_name(PRODUCTION.name + "-" + phase + ("-fixture-v3" if phase==NEG else "-fixture-v4"))


def dependency(name):
    if name in PAIR_MODULES:
        directory, digest = PAIR_MODULES[name]
    else:
        directory, digest = "epoch230_99698428_retained_v2", SOURCE_MODULES[name]
    folder = HERE if HERE in (kit(NEG), kit(EOF)) else HERE.parent / directory
    path = folder / name
    assert path.resolve(strict=True) == path and hashlib.sha256(path.read_bytes()).hexdigest() == digest
    return path


def load(name):
    return SimpleNamespace(**runpy.run_path(str(dependency(name))))


def pin(p, digest):
    return dict(path=str(p), sha256=digest)


X, D, N = (load(name) for name in PAIR_MODULES)
REFS = X.arguments("445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5",
                   "d5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f",
                   "97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3")
REGISTRY = pin(Path(REFS["fleet"]["path"]).with_name("native-registry-tests.json"),
               "e322117f1bdbee3d5da121cd1fb5ae3bdb3745e405eaca28c8b8f41a3327c3d7")
FITTER = pin(V/"horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py",
             "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8")
PROJECTOR = pin(V/"horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py",
                "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994")
ACCEPTED = pin(BUILD/"accepted-build.json", "7ea2e0a2ef36e6b706615c3f9b588690aaf2447e451fec91c7dcde67d256ec35")
CANDIDATE = pin(BUILD/"output/source-candidate.json", "5fc6fedc9087bb816b967465f98f12b85d2bb1359a5fdded517fade0f436a67b")
OLD_PLAN = pin(OLD/"namespace-plan.json", "bc79226591a4717c015b256725005907d9b82bc217b1da8a51ec43f529fa7f99")
UPSTREAM = "721f54b9866d4322bd4a0555b10ba887"
VERIFIER = "f5f31215664b4961afed22c28202f677"


FAILED_KIT = V / "horizon230-99698428-retained-workerless-dec12-v1"
FAILED = pin(HOME / "queue-audit-20261210.vrXfEf6g/230-next-99698428/namespace-99698428-v1006-dec12-v1/failed-drain.json",
             "bf8ddbce4b3dba11c8f4a206415053c27fc285ad50ee05b82fff756ed88f7c45")
FAILED_UNIT = "horizon-qualify-230-99698428-retained-workerless-dec12-v1.service"
FAILED_IID = "a9e7bef9bbe148beb81c35c34b00c760"
FAILED_SCOPE = pin(FAILED_KIT/"scope.json","409f6558bd7b83de1211ea225f0aa77b586e7de3fe72e83575fc70ca576ee7db")
MUTABLE = ("ledger","state","scratch","output","receipts")
READ_ONLY = ("ledger/compact-indexes","input","metadata")


def failure_policy(record):
    assert record["schema"]=="foundation230-99698428-workerless-pre-ready-failure-v1"
    m=record["properties"]
    assert record["invocation"]==m["InvocationID"]==FAILED_IID and record["unit"]==m["Id"]==FAILED_UNIT
    assert record["physically_drained"] is True
    for key in ("worker_started","guard_started","namespace_qualified","production_admitted","publication_authorized"):
        assert record[key] is False
    assert m["ActiveState"]=="failed" and m["Result"]=="exit-code" and m["ExecMainStatus"]=="1"
    assert record["guard"]["LoadState"]=="not-found" and record["guard"]["InvocationID"]==""
    for owner in (m,record["guard"]):
        assert [owner[k] for k in ("MainPID","ControlPID","ControlGroup","Job")]==["0","0","",""]
    assert record["scope"]==record["inputs"]["scope.json"]==FAILED_SCOPE
    assert record["inputs"]["stderr"]==pin(FAILED_KIT/"stderr","3b7ef527d394807f36bdca3941fdf6cb8ac5c977d2c8f614177309a5f36aacb1")
    events=record["pid1_events"]
    assert len(events)==4 and all(r["_PID"]=="1" and r["UNIT"]==FAILED_UNIT and r["INVOCATION_ID"]==FAILED_IID for r in events)
    assert events[-1]["MESSAGE"]==FAILED_UNIT+": Failed with result 'exit-code'."
    failed_root=PRODUCTION.with_name(PRODUCTION.name+"-workerless-fixture-v1")
    writable={str(failed_root/n) for n in MUTABLE}
    assert set(m["ReadWritePaths"].split())==writable
    assert str(failed_root) in m["NoExecPaths"].split() and writable.isdisjoint(m["NoExecPaths"].split())


def previous_failure():
    record = D.bound(FAILED)
    failure_policy(record)
    for name,ref in record["inputs"].items():
        path=FAILED_KIT/name
        meta=path.lstat()
        assert path.resolve(strict=True)==path and path.is_file() and meta.st_uid==0 and meta.st_nlink==1
        assert not meta.st_mode & 0o022 and meta.st_size<128<<10 and D.ref(path)==ref
    prior=D.bound(FAILED_SCOPE)
    assert prior["phase"]==NEG and prior["source_candidate"]==CANDIDATE and prior["source_compiler_acceptance"]==ACCEPTED
    w=prior["worker_binding"]
    assert [w[k] for k in ("device","inode","size","uid","gid","mode")]==[66305,12294047,8972560,0,0,0o555]
    assert w["sha256"]==prior["worker"]["sha256"] and prior["negative_drain"] is None
    return record


FAILED_PARENT = pin(HOME / "queue-audit-20261210.vrXfEf6g/230-next-99698428/namespace-99698428-v1008-dec12-v2/failed-drain.json",
                    "f89723e2d62273dbd179601ca470ea53da5f9a03df2a427501e2674ed5465fca")
PARENT_ROOT = PRODUCTION.with_name(PRODUCTION.name+"-workerless-fixture-v2")
PARENT_KIT = V / "horizon230-99698428-retained-workerless-dec12-v2"
PARENT_UNIT = "horizon-qualify-230-99698428-retained-workerless-dec12-v2.service"
PARENT_IID = "7af4e7ab6da84d0e83739740793c79a2"
PARENT_GUARD = "5f001765d66e485fa1f343e5991d8491"
PARENT_SCOPE = pin(PARENT_KIT/"scope.json","7b4000a880b88d4d057416ca0ee7fdb7d26a5f08a7aab630b6dd6ee320060e59")


def parent_failure_policy(record):
    assert record["schema"]=="foundation230-99698428-workerless-parent-root-failure-v2"
    assert record["previous_failure"]==FAILED and record["scope"]==record["inputs"]["scope.json"]==PARENT_SCOPE
    assert record["unit"]==PARENT_UNIT and record["invocation"]==PARENT_IID
    assert record["root_uid"]==0 and record["root_mode"]=="0o750"
    assert record["error"]=="private run root parent must be owned by this user and not group/world writable: "+str(PARENT_ROOT)
    for key in ("physically_drained","guard_started","guard_drained"):
        assert record[key] is True
    for key in ("worker_started","namespace_qualified","production_admitted","publication_authorized"):
        assert record[key] is False
    guard=record["guard"]
    assert guard["unit"]==PARENT_UNIT.removesuffix(".service")+"-guard.service" and guard["invocation"]==PARENT_GUARD
    for owner,status,result,code,count in ((record,"failed","exit-code","1",4),(guard,"inactive","success","0",3)):
        m=owner["properties"]
        assert (m["ActiveState"],m["Result"],m["ExecMainStatus"])==(status,result,code)
        assert m["MainPID"]=="0" and m["ControlGroup"]==""
        assert m["InvocationID"]==(PARENT_IID if owner is record else "")
        events=owner["pid1_events"]
        assert len(events)==count and all(row["_PID"]=="1" and row["UNIT"]==owner["unit"]
            and row["INVOCATION_ID"]==owner["invocation"] for row in events)
    assert guard["pid1_events"][-1]["MESSAGE"]==guard["unit"]+": Deactivated successfully."
    assert record["pid1_events"][-1]["MESSAGE"]==PARENT_UNIT+": Failed with result 'exit-code'."


def previous_parent_failure():
    """Small, digest-bound evidence from the prior attempt, never a qualification."""
    record=D.bound(FAILED_PARENT)
    parent_failure_policy(record)
    public={"deployment-seal-receipt.json","namespace-plan.json"}
    private={"ready.json","node.json","exec.trace"}
    logs={"stderr","stdout"}
    assert record["inputs"].keys()==public|private|logs|{"scope.json","fit.json","guard-plan.json","release.json"}
    raw={}
    for name,binding in record["inputs"].items():
        path=(PARENT_ROOT/"receipts" if name in private else PARENT_KIT)/name
        m=path.lstat()
        assert path.resolve(strict=True)==path and path.is_file() and m.st_nlink==1 and m.st_size<128<<10
        expected=((1000,1000,0o600 if name=="exec.trace" else 0o400) if name in private else
                  (0,0,0o444) if name in public else (0,0,0o600) if name in logs else (0,1000,0o440))
        assert (m.st_uid,m.st_gid,m.st_mode&0o7777)==expected
        raw[name]=path.read_bytes()
        assert pin(path,D.sha(raw[name]))==binding
    prior,release,ready,node=(json.loads(raw[name+".json"]) for name in ("scope","release","ready","node"))
    assert prior["source_candidate"]==CANDIDATE and prior["phase"]==NEG and prior["failed_namespace"]==FAILED
    assert prior["run_root"]==str(PARENT_ROOT) and prior["environment"]["JETSTREAMER_PRIVATE_RUN_ROOT"]==str(PARENT_ROOT/"state")
    assert release["guard_sample"]==record["guard"]["sample"] and release["ready"]==ready
    assert ready["invocation"]==PARENT_IID and ready["scope_sha256"]==PARENT_SCOPE["sha256"]
    assert len(ready["readonly_mounts"])==6 and all({"ro","noexec"}<=set(row["flags"]) for row in ready["readonly_mounts"])
    for name in ("",*MUTABLE,*READ_ONLY):
        flags=ready["directory_mounts"][str(PARENT_ROOT/name)]["flags"]
        assert "noexec" in flags and ("ro" if name in READ_ONLY else "rw") in flags
    assert node["returncode"]==1 and node["log"].rstrip().endswith("error: "+record["error"])
    trace=raw["exec.trace"].decode()
    assert raw["stdout"]==b"" and trace.count("execve(")==1 and 'execve("'+prior["node"]["path"]+'",' in trace
    return record


DENIAL = pin(kit(NEG)/"verified-drain.json","aa41793000b2de8bd86e0691edc5a6b1eab1cbca50c8a4224cc76155cda3c12d")
DENIAL_SCOPE = pin(kit(NEG)/"scope.json","3798a6b1070c461ed81c056c482c5305fb287215d732613b82c3db3399db2473")
V3_SOURCE = "c87efe8144debfe9ccc25cd1a2c52faab6f95737"
V3_EOF = V/"horizon230-99698428-retained-worker-eof-dec12-v3"
V3_EOF_ROOT = PRODUCTION.with_name(PRODUCTION.name+"-worker-eof-fixture-v3")
V3_UNIT = "horizon-qualify-230-99698428-retained-worker-eof-dec12-v3.service"
V3_IID = "9a8caf2ec58c4ec29902cc45ff90bb84"
FAILED_EOF = pin(HOME/"queue-audit-20261210.vrXfEf6g/230-next-99698428/namespace-99698428-v1008-dec12-v3/eof-failed-drain.json",
                 "bd86da047709a75f95b722307713ad0123fa538e06c4ca7c4099f3ced4192100")
V3_EOF_SCOPE = pin(V3_EOF/"scope.json","3356d9e27a8daf32fa1cb8cfe500612ba8bcceb0e00d5d5cf9ac3bbe04c0cb3f")
V3_STDERR = pin(V3_EOF/"stderr","1fd8badf1ef119c0d3341a592cc9580ad542ac143bb52e84b8bd0e20134aeb35")


def v3_sources(revision):
    negative = D.bound(DENIAL_SCOPE)
    assert negative["source_revision"] == V3_SOURCE
    D.git("merge-base","--is-ancestor",V3_SOURCE,revision)
    for rev in (V3_SOURCE,revision):
        D.blobs(rev,negative["source_files"] | SOURCE_RUST)
    return negative["source_files"]


def eof_failure_policy(f):
    assert f["schema"]=="foundation-230-retained-namespace-failure-dec12-v1" and f["epoch"]==230
    m,g=f["owner"],f["guard"]["owner"]
    assert f["unit"]==m["Id"]==V3_UNIT and f["invocation"]==m["InvocationID"]==V3_IID
    assert (m["ActiveState"],m["SubState"],m["Result"],m["ExecMainStatus"])==("failed","failed","exit-code","1")
    assert g["Id"]==V3_UNIT.removesuffix(".service")+"-guard.service"
    assert (g["ActiveState"],g["LoadState"],g["InvocationID"],g["ExecMainPID"])==("inactive","not-found","","0")
    assert f["guard"]["started"] is f["worker_started"] is f["publication_authorized"] is f["production_admitted"] is False
    assert f["producer_drained"] is f["guard_drained"] is f["guard"]["drained"] is True
    for owner in (m,g):
        assert [owner[k] for k in ("MainPID","ControlPID","ControlGroup","Job")]==["0","0","",""]
    events=f["manager_events"]
    assert len(events)==4 and all(e["UNIT"]==V3_UNIT and e["INVOCATION_ID"]==V3_IID
        and e["_BOOT_ID"]==f["boot_id"].replace("-","") for e in events)
    assert events[-1]["MESSAGE"]==V3_UNIT+": Failed with result 'exit-code'."
    assert f["inputs"]["denial"]==DENIAL and f["inputs"]["scope.json"]==V3_EOF_SCOPE
    assert f["inputs"]["stderr"]==V3_STDERR


def previous_eof_failure():
    f=D.bound(FAILED_EOF)
    eof_failure_policy(f)
    assert f["inputs"].keys()=={"denial","scope.json","fit.json","stderr","stdout","fixture.py",
                                 "deployment-seal-receipt.json","namespace-plan.json"}
    for name,ref in f["inputs"].items():
        if name=="denial":
            continue
        path=V3_EOF/name
        m=path.lstat()
        assert path.is_file() and path.resolve(strict=True)==path and m.st_nlink==1 and m.st_size<128<<10
        expected=((0,0,0o600) if name in ("stdout","stderr") else
                  (0,1000,0o440) if name in ("scope.json","fit.json") else
                  (0,0,0o555 if name=="fixture.py" else 0o444))
        assert (m.st_uid,m.st_gid,m.st_mode&0o7777)==expected and D.ref(path)==ref
    denial=D.bound(DENIAL)
    assert denial["scope"]==DENIAL_SCOPE and denial["invocation"]=="7c3d86f1b4164e58bea8cbdeef2c4834"
    assert denial["guard_invocation"]=="41bae97d7c6a415c898f2bc1d475eb0a"
    prior,negative=D.bound(V3_EOF_SCOPE),D.bound(DENIAL_SCOPE)
    assert prior["negative_drain"]==DENIAL and prior["phase"]==EOF and prior["unit"]==V3_UNIT
    assert prior["run_root"]==str(V3_EOF_ROOT) and prior["source_candidate"]==CANDIDATE
    assert prior["source_revision"]==negative["source_revision"]==V3_SOURCE
    assert prior["source_files"]==negative["source_files"] and prior["worker_binding"]==negative["worker_binding"]
    assert (V3_EOF/"stdout").read_bytes()==b""
    stderr=(V3_EOF/"stderr").read_text()
    assert D.sha(stderr.encode())==V3_STDERR["sha256"] and 'assert row["target"]==path,row' in stderr
    prefix="E230 mountinfo VFS and superblocks "
    line=stderr.splitlines()[0]
    assert line.startswith(prefix)
    rows=json.loads(line.removeprefix(prefix))
    [scratch]=[row for row in rows if row["target"]==str(V3_EOF_ROOT/"scratch")]
    assert scratch["mount_id"]==577 and {"rw","noexec"}<=set(scratch["flags"])
    assert not any(row["target"]==str(V3_EOF_ROOT/"scratch/worker-execution-proof") for row in rows)
    return f


def controls(tip):
    D.git("merge-base", "--is-ancestor", INTEGRATION, tip)
    audit = X.controls(D, N, tip, REFS)
    assert audit["registry"] == REGISTRY and audit["native_release"] == REFS["release"]
    assert audit["controls"] == dict(native=REFS["native"], fleet=REFS["fleet"], collector=D.ACCEPTED["collector"])
    assert len(audit["ledger"]) == 9 and audit["cpu_correction"]["restored_inputs"] == 836
    return audit


def diagnostic(binding):
    """Census, observer and fleet records may exceed the small historical receipt size cap."""
    path = Path(binding["path"])
    meta = path.lstat()
    assert 0 < meta.st_size <= 32 << 20 and meta.st_nlink == 1 and meta.st_uid == 0
    assert not meta.st_mode & 0o222 and D.ref(path) == binding
    raw = path.read_bytes()
    assert D.sha(raw) == binding["sha256"]
    return json.loads(raw)


def report(ref, now, reader=diagnostic):
    pattern = r"/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([1-9][0-9]+)/completion\.json"
    match = re.fullmatch(pattern, ref["path"])
    assert match and int(match[1]) >= 1006
    c = reader(ref)
    assert c["controls"] == dict(native=REFS["native"], fleet=REFS["fleet"])
    assert c["observer"]["path"] == "/home/ubuntu/.codex/diagnostics/horizon-resume-observer-20261120-v" + match[1] + ".json"
    assert c["fleet"]["path"] == str(Path(ref["path"]).with_name("fleet.json"))
    observer, fleet = reader(c["observer"]), reader(c["fleet"])
    assert (fleet["first_epoch"], fleet["last_epoch"]) == (201, 300)
    assert fleet["observer_receipt"] == c["observer"]["path"] and fleet["observer_sha256"] == c["observer"]["sha256"]
    assert fleet["sampled_at_utc"] == observer["recorded_at_utc"]
    cadence = observer["cadence"]
    assert cadence["observation_reason"] == "routine"
    assert cadence["minimum_interval_seconds"] == 1800 and cadence["routine_minimum_interval_enforced"] is True
    def stamp(text):
        value = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
        assert value.tzinfo is not None
        return value.timestamp()
    start = stamp(observer["recorded_at_utc"])
    deadline = stamp(cadence["next_routine_observation_not_before_utc"])
    assert start >= stamp("2026-12-12T15:53:56Z") and deadline == start + 1800
    assert start <= now and now + MAXIMUM + HEADROOM < deadline
    return dict(completion=ref, start_unix_seconds=start, deadline_unix_seconds=deadline)


def check_fit(census,fit,completion,ram,disk):
    """Require an intact active E266 replay chain or its complete absence.

    The registered native census checks command lines, guard executable,
    mounts, artifact identity, process continuity and the six physical cores.
    Check those scoped identities again without reading a second host view.
    """
    owners=census['owners']
    active=N.PRODUCER in owners
    guard=census['periodic_guards'].get('266')
    registration=census.get('active_hourly_266_registration')
    assert (guard is not None)==(registration is not None)==active
    assert (N.WATCHER in owners)==active
    assert sum(row['unit']==N.GUARD for row in census['periodic_guards'].values())==int(active)
    if active:
        assert not set(owners).intersection(N.VERIFIERS)
        assert registration['path']==str(N.RUNTIME/'cadence-registration.json')
        assert re.fullmatch('[0-9a-f]{64}',registration['sha256']) and int(registration['sha256'],16)
        assert guard['unit']==N.GUARD and guard['timer']==N.GUARD.removesuffix('.service')+'.timer'
        assert re.fullmatch('[0-9a-f]{32}',guard['timer_invocation_id']) and int(guard['timer_invocation_id'],16)
        assert guard['executable']==D.bound(N.PROFILE)['guard']
        assert guard['maximum_root_physical_bytes']==160*G
        for name,cpus,limit in ((N.PRODUCER,'56-61',192*G),(N.WATCHER,'63',2*G)):
            record=owners[name]
            unit=record['systemd']
            assert unit['Id']==name and unit['AllowedCPUs']==cpus
            assert unit['MemoryMax']==str(limit) and unit['MemorySwapMax']=='0'
            assert unit['ActiveState']=='active' and unit['ControlGroup']=='/system.slice/'+name
            assert int(unit['MainPID'])>1 and record['process_start_ticks']>0
            assert re.fullmatch('[0-9a-f]{32}',unit['InvocationID']) and int(unit['InvocationID'],16)
            if name==N.PRODUCER:
                for field in ('Id','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','InvocationID','MainPID'):
                    assert guard['producer'][field]==unit[field]
    return charges(census,fit,completion,ram,disk)


def charges(census,fit,completion,ram,disk):
    """Cross-check the native reservation and the exact shared fitter's charged roster."""
    c=diagnostic(completion)
    assert census['completion']==completion and census['observer']==c['observer'] and census['fleet']==c['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations'))
    cap=census['capacity']
    assert cap['fits'] and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    owners=census['owners']
    controllers=census['checkpoint_227_controllers']
    assert fit['owners']==sorted(set(owners)|{row['Id'] for row in controllers})
    assert (fit['registered_controller_227'] is not None)==bool(controllers)
    assert fit['guards']==sorted(g['unit'] for g in census['periodic_guards'].values())
    reserve=cap['combined_host_and_periodic_memory_reserve_bytes']
    hard=growth=reserve
    for name,entry in owners.items():
        unit=entry['systemd']
        maximum=int(unit['MemoryMax'])
        current=entry['memory_current_bytes']
        assert 0<=current<=maximum and unit['MemorySwapMax']=='0' and unit['Id']==name
        hard+=maximum
        growth+=maximum-current
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    assert cap.get('active_delivery_256_evidence_bytes',0)==(G if D.PUBLISHER in owners else 0)
    assert bool(census.get('active_delivery_256_launch'))==(D.PUBLISHER in owners)
    if N.PRODUCER in owners:
        assert census['periodic_guards']['266']['unit']==N.GUARD
    assert not set(fit['auxiliary']) & {D.PUBLISHER,N.PRODUCER,N.WATCHER,*N.VERIFIERS}
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={name for name,row in held.items() if row['active']}
    extras=sum(row['application_ram_bytes'] for name,row in held.items() if not row['active'] or name not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extras
    assert fit['cpus']==[38,39] and fit['siblings']==[102,103]
    assert fit['ram_bytes']==ram and fit['persistent_bytes']==disk
    margins=fit['margins']
    assert margins['hard_ram']==cap['host_total_memory_bytes']-hard-ram-extras
    assert 0<=margins['available_ram']<=cap['available_memory_bytes']-growth-ram-extras
    assert 0<=margins['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-disk-fit['extra_266_disk']
    assert min(margins.values())>=0
    return fit



def equal(left, right):
    # bool, zero and integer fields are distinct in native records.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def validate_source(build, c, route, packet, binding, bank, old, prior):
    assert build["schema"] == "foundation-230-99698428-retained-source-build-v2"
    assert build["source_revision"] == build["build_checkout_revision"] == SOURCE_REV
    assert build["source_hashes"] == SOURCE_RUST and build["proposal"] == CANDIDATE
    assert build["invocation_id"] == "1afcef896a0d44b191fd91717e1a6f3f"
    assert all(build[k] is True for k in ("cgroup_drained", "actual_source_validation_succeeded", "tests_passed"))
    assert build["normal_test_count"] == 6 and build["pid1_success"].startswith("s=")
    assert "test result: ok. 6 passed; 0 failed; 0 ignored;" in build["test_output"]
    assert build["actual_source_validation_output"] == CANDIDATE["sha256"] + " " + CANDIDATE["path"] + "\n"
    assert all(build[k] is False for k in ("archive_payload_scanned", "full_poh_repeated", "publication_authorized"))
    assert c["schema"] == "foundation-230-99698428-retained-source-candidate-v2"
    assert c["epoch"] == 230 and c["bootstrap_slot"] == 99665644
    assert c["recorded_first_slot"] == c["first_slot"] == 99665645
    assert (c["new_first_slot"], c["last_slot"]) == (99689372, 99698428)
    for k, counts in (("full", (32784, 31100, 1684, 26682150578)),
                      ("overlap", (23727, 22500, 1227, 19400465774)),
                      ("new", (9057, 8600, 457, 7281684804))):
        assert c[k] == packet[k] == dict(zip(("positions", "blocks", "skips", "indexed_bytes"), counts))
    assert c["strict_all_record_fields_required"] is True
    assert c["snapshot_payload_bytes_to_transfer"] == 0
    assert all(c[k] is False for k in ("fresh_gcs_metadata", "raw_write_translation", "replay_admitted",
        "publication_authorized", "successor_full_poh_verified", "successor_strict_overlap_verified"))
    assert c["source_inputs"] == route["source"] == binding["plan"]
    assert c["closure_binding"] == route["closure_binding"]
    assert c["closed_predecessor"] == binding["receipts"] == route["closed_predecessor"] == packet["accepted_predecessor"]
    assert binding["producer_invocation"] == packet["expected_producer"] == UPSTREAM
    assert binding["verifier_invocation"] == VERIFIER
    assert c["bootstrap_custody"] == packet["custody"] == route["bootstrap_custody"]
    assert packet["bank"] == route["genuine_cold_bank"]
    assert packet["bank"]["sha256"] == "f94abace9fd66736e9d202e754d20b3b8c8e7cc9a77f32c92cf8c80e0f907667"
    assert bank["result"]["replay_entries_processed"] == 0 and bank["result"]["comparison"]["consensus_match"] is True
    assert bank["guard_drained"] is bank["producer_drained"] is True
    cold = bank["result"]["checkpoint"]
    assert (cold["next_write_version"], cold["write_count"]) == (117325814527, 0)
    assert equal(cold, c["cold"]) and equal(c["seam"], binding["actual_predecessor_checkpoint"])
    chain = [cold, packet["earlier_intermediate"], c["intermediate"], c["seam"]]
    assert [row["slot"] for row in chain] == [99665644, 99673304, 99681184, 99689371]
    assert all(len(row) == 10 for row in chain) and c["seam"]["next_write_version"] == 117404387187
    for doc in (route, c, binding):
        assert equal(doc["required_checkpoint_chain"], chain)
        assert equal(doc["required_strict_scope"], packet["next_strict_scope"])
    assert equal(packet["checkpoint_chain"], chain)
    assert c["held_inputs"] == packet["input_bindings"] == route["held_bindings"]
    assert {r["kind"]: {k:v for k,v in r.items() if k != "destination"} for r in old["bindings"]} == c["held_inputs"]
    assert set(c["held_inputs"]) == {"bootstrap", "cid-to-offset-and-size", "slot-to-cid", "genesis"}
    slot = c["held_inputs"]["slot-to-cid"]
    assert slot["size"] == 15715981 and slot["mode"] == 0o600
    assert slot["sha256"] == "e243e4dac4dcb599dc5405a2bd59896792393eb88b4ddee01386e20001a9c2e6"
    for k in ("worker", "node"):
        assert c[k] == route[k] == packet[k] == old[k] == prior[k]
    assert prior["producer_drained"] is prior["guard_drained"] is True
    assert prior["worker_started"] is prior["production_admitted"] is prior["publication_authorized"] is False
    assert old["pid1_drains"][0]["invocation"] == bank["result"]["invocation_id"]
    assert old["pid1_drains"][0]["cursor"] == bank["pid1_success_cursor"]
    assert c["checkpoint_names"] == route["checkpoint_names"] == packet["checkpoint_names"]


def history():
    previous_failure()
    previous_parent_failure()
    previous_eof_failure()
    dependency("contract.json")
    binder = load("bind_closure.py")
    route = json.loads(dependency("successor-route.json").read_bytes())
    build, c, old = (D.bound(item) for item in (ACCEPTED, CANDIDATE, OLD_PLAN))
    packet, binding = D.bound(c["source_inputs"]), D.bound(c["closure_binding"])
    assert equal(binder.review(), binding)
    prior = D.bound(route["prior_namespace_drain"])
    actual = D.bound(build["build"])
    assert all(equal(build[k], v) for k,v in actual.items())
    assert D.bound(build["launch"])["admission"] == build["admission"]
    assert D.bound(build["admission"])["unit"] == "qa-foundation-230-99698428-retained-source-build-dec12-v2.service"
    bank = D.bound(packet["bank"])
    validate_source(build, c, route, packet, binding, bank, old, prior)
    full = D.bound(c["closed_predecessor"]["full_poh"])
    for k in ("archive", "manifest"):
        assert equal(c["verified_" + k], full[k])
    denied = D.bound(prior["stdout"])
    assert denied["invocation"] == prior["invocation"] and denied["worker_started"] is False
    assert denied["kernel_worker_execve_errno"] == "EACCES" and denied["bound_worker_noexec"] is True
    assert denied["worker_source_sha256"] == c["worker"]["sha256"]
    assert denied["denied_bound_executable"].startswith(str(OLD_ROOT/"scratch/.historical-runtime/jetstreamer-historical-parent-"))
    assert denied["denied_bound_executable"].endswith("/bound-worker/historical-worker")
    assert D.bound(packet["profile"])["guard"] == old["guard"]
    names = D.file(c["checkpoint_names"]).read_bytes()
    target = Path(c["target_metadata"]["metadata"]["name"]).name
    required = ["snapshot-{slot}-{accounts_hash}.tar.zst".format(**row) for row in c["required_checkpoint_chain"]]
    assert names.decode().splitlines() == required + [target]
    assert target.startswith("snapshot-99698428-") and D.sha(names) == c["checkpoint_names"]["sha256"]
    D.blobs(SOURCE_REV, SOURCE_RUST)
    D.blobs(STOCK, STOCK_FILES)
    return build, c, route, packet, binding, bank, old, prior


def pid1(launch, iid, cursor):
    owner = D.bound(launch)["owner"]
    assert owner["InvocationID"] == iid and re.fullmatch("[a-f0-9]{32}", iid)
    assert owner["ControlGroup"].startswith("/system.slice/") and cursor.startswith("s=")
    return dict(unit=owner["ControlGroup"].split("/")[-1], invocation=iid, cursor=cursor)


def render(phase, records, pair, revision, sources):
    build, c, route, packet, binding, bank, old, prior = records
    directory, run = kit(phase), root(phase)
    assert X.bindings(pair) == REFS and pair["registry"] == REGISTRY
    def move(value):
        return (value.replace(str(OLD_ROOT), str(run))
                .replace("--qualification-end-slot=99689371", "--qualification-end-slot=99698428")
                .replace("slots-99665645-99689371.jet", "slots-99665645-99698428.jet"))
    bindings = [dict(r, destination=move(r["destination"])) for r in old["bindings"]]
    assert len(bindings) == len({r["destination"] for r in bindings}) == 4
    assert all(Path(r["destination"]).is_relative_to(run) for r in bindings)
    names = pin(directory/"epoch-hashes.txt", c["checkpoint_names"]["sha256"])
    closed = c["closed_predecessor"]
    t, drain = D.bound(closed["terminal"]), D.bound(closed["drain"])
    compiler = pid1(build["launch"], build["invocation_id"], build["pid1_success"])
    verifier = pid1(closed["launch"], VERIFIER, drain["pid1_success_cursor"])
    assert compiler["unit"] == "qa-foundation-230-99698428-retained-source-build-dec12-v2.service"
    checks = [old["pid1_drains"][0], compiler, verifier]
    for role in ("native", "fleet"):
        b = D.bound(REFS[role])
        checks.append(pid1(b["launch"], b["invocation_id"], b["pid1_success"]))
    plan = dict(schema="foundation-230-99698428-retained-namespace-plan-v1", phase=phase,
        unit=unit(phase), run_root=str(run), production_root=str(PRODUCTION),
        worker_cpu=CPU, guard_cpu=GUARD_CPU, exclusive_cpus=[38,39,102,103],
        producer_memory_bytes=2*G, guard_memory_bytes=G, persistent_bytes=DISK,
        maximum_seconds=MAXIMUM, reporting_headroom_seconds=HEADROOM, swap_bytes=0,
        source_revision=revision, source_files=sources, source_candidate=CANDIDATE,
        source_compiler_acceptance=ACCEPTED, source_prospect=pin(directory/"source-candidate.json", CANDIDATE["sha256"]),
        checkpoint_names=names, native_release=REFS["release"], registry=REGISTRY,
        controls=REFS, fit_helper=FITTER, projector=PROJECTOR,
        failed_namespace=FAILED, failed_scope=FAILED_SCOPE, failed_invocation=FAILED_IID,
        failed_parent=FAILED_PARENT, failed_parent_scope=PARENT_SCOPE, failed_parent_invocation=PARENT_IID,
        static_evidence=[FAILED_PARENT, PARENT_SCOPE, FAILED,FAILED_SCOPE,ACCEPTED, CANDIDATE, c["closure_binding"], c["source_inputs"], c["checkpoint_names"],
            packet["bank"], packet["custody"], packet["registration"], packet["profile"], *closed.values(),
            route["prior_namespace_drain"], OLD_PLAN, *REFS.values(), REGISTRY],
        pid1_drains=checks, closed_producer=dict(unit=t["unit"], invocation=UPSTREAM),
        readonly_bindings=bindings, metadata_aliases=[dict(original=names, destination=str(run/"metadata/epoch-hashes.txt"))],
        guard=old["guard"], worker=c["worker"], node=c["node"],
        argv=list(map(move,old["argv"])), environment={k:move(v) for k,v in old["environment"].items()},
        required_checkpoint_chain=c["required_checkpoint_chain"], required_strict_scope=c["required_strict_scope"],
        cold_bank=packet["bank"], prior_namespace_drain=route["prior_namespace_drain"],
        prior_execution_source=dict(revision=STOCK, source_hashes=STOCK_FILES),
        requires_denial=phase==EOF, allows_worker_eof=phase==EOF,
        worker_execution_route=dict(method="hash-copy-then-exec", guard_required=True,
            protocol_frames=0, maximum_seconds=5, maximum_bytes=16<<20,
            probe_directory=str(run/"scratch/worker-execution-proof"), source_noexec=True),
        qualification_requested=True, production_admitted=False, publication_authorized=False)
    if phase == EOF:
        plan.update(failed_eof=FAILED_EOF,failed_eof_scope=V3_EOF_SCOPE,failed_eof_invocation=V3_IID,
                    required_denial=DENIAL,required_denial_scope=DENIAL_SCOPE)
        plan["static_evidence"] += [FAILED_EOF,V3_EOF_SCOPE,DENIAL,DENIAL_SCOPE]
    return plan
