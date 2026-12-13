"""Read only the installed E264 V2 dispatcher and its retained predecessor."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
from types import SimpleNamespace

if not __debug__:
    raise SystemExit("Assertions must be enabled")

HERE = Path(__file__).resolve().parent
ACTOR = "a4661020177da9634f6e648485c1b485e54afd6de03b9bf91039ce0721227cb8"
SEALER = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
GUARD = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
STARTUP = "2009c7b6016d41b9893570a9c24424de83a4cdfef0920bc08a47c50ccd6afb31"
PREFIX = "scripts/horizon_foundation_delivery247_20261124/"
PACKAGE=PREFIX+"epoch264_114156709_after212_dispatch_v2/"
GATE=runpy.run_path(str(HERE/'retry_source_gate.py'))
SYSTEM = Path("/run/systemd/system")
PRIVATE = Path("/home/ubuntu/.jetstreamer-private")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(doc):
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode()


assert sha((HERE / "retry_dispatch.py").read_bytes()) == ACTOR
A = SimpleNamespace(**runpy.run_path(str(HERE / "retry_dispatch.py")))
OLD, NEW, RUNTIME = A.STATE, A.NEW, A.RUNTIME
LINK = SYSTEM / A.DISPATCH
PREVIOUS = A.PREVIOUS
PREVIOUS_REF=A.ref(PREVIOUS/'verified-installation.json','fec98ababc3740d399396835f76faaef3efc69303a42e43190bee699fc7e98e6')
BACKUP = SYSTEM / ("." + A.DISPATCH + ".before-after212-v2-" + PREVIOUS_REF['sha256'])
PRIOR_BACKUP = SYSTEM / ("." + A.DISPATCH + ".before-after212-" + A.V1[A.DISPATCH])
PREVIOUS_MODULE=HERE/'transition_runner.py'
assert sha(PREVIOUS_MODULE.read_bytes())=="5f53756b234a9118015df81b73b8aec520870cf346d46cd5686716c5eeb560d8"
OLD_GATE=runpy.run_path(str(PREVIOUS_MODULE))
PROJECTORS={'account_controller.py':A.PROJECTOR_SHA,'account_controller_v1.py':A.ORIGINAL_PROJECTOR_SHA}
SCOPE = "dispatch-scope.json"
CATALOG = "deployment-seal-receipt.json"
ORIGINAL = A.ref(OLD / SCOPE, A.V1[SCOPE])
REGISTRATION = A.ref(RUNTIME / "cadence-registration.json", A.REGISTRATION)
WATCHER = A.ref(RUNTIME / "terminal-watcher.json", A.WATCH)






def deployment(stage, scope, actor, gate, service):
    assert sha(actor) == ACTOR and sha(gate) == scope["source_gate"]["sha256"] and sha(service) == A.V1[A.DISPATCH]
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    body = encoded(scope)
    command = f"ExecStart=/usr/bin/python3 -IB {OLD / 'verify-private.py'} dispatch {A.V1[SCOPE]}\n"
    assert service.endswith(command.encode()) and service.count(b"ExecStart=") == 1
    replacement = command.replace(str(OLD), str(NEW)).replace(A.V1[SCOPE], sha(body))
    rows = {"verify-private.py": (actor, 0o400), "source-gate.py": (gate, 0o400),
            SCOPE: (body, 0o400), A.DISPATCH: (service[:-len(command)] + replacement.encode(), 0o444)}
    for name,expected in PROJECTORS.items():
        data=(HERE/('retry_'+name)).read_bytes()
        assert sha(data)==expected
        rows[name]=(data,0o400)
    assert scope['controller_projection']==A.ref(NEW/'account_controller.py',A.PROJECTOR_SHA)
    members = [dict(source=str(stage / name), name=name, sha256=sha(raw), mode=mode)
               for name, (raw, mode) in sorted(rows.items())]
    plan = dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=str(NEW), members=members)
    return rows, plan

def verify_seal(rows, plan, seal):
    assert seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"] == plan["destination"] == str(NEW)
    assert seal["plan_sha256"] == sha(encoded(plan)) and seal["sealer_sha256"] == SEALER
    assert all(seal[k] is False for k in ("remote_mutations", "r2_mutations",
                                          "publication_authorized", "replay_launch_authorized"))
    members = {f["name"]: f for f in seal["members"]}
    assert len(members) == len(seal["members"]) and members.keys() == rows.keys()
    for source in plan["members"]:
        body, mode = rows[source["name"]]
        assert members[source["name"]] == dict(source, mode=f"{mode:04o}", bytes=len(body))

def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def checked_original(path, digest):
    # The live UID 1000 actor reads only its own plan through this root-owned group.
    if path != RUNTIME / "runner-plan.json":
        return A.checked(path, digest)
    assert digest == "f1b2256502c916101d026e0f2a29a8ad31f8cb37c80abef2b68bc2b561ae4d4e"
    identity = (66305, 93902820, stat.S_IFREG | 0o440, 0, 1000, 1, 1839,
                1797146359329796403, 1797146359329796403)
    assert path.resolve(strict=True) == path and stamp(path.lstat()) == identity
    with path.open("rb") as reader:
        assert stamp(os.fstat(reader.fileno())) == identity
        assert sha(reader.read(1840)) == digest
        assert stamp(os.fstat(reader.fileno())) == identity
    assert stamp(path.lstat()) == identity
    return A.ref(path, digest)

def preceding(h,links):
    previous=OLD_GATE['evidence'](h,PREVIOUS_REF['sha256'])
    refs=previous['additive_references']
    assert refs['verified_installation']==PREVIOUS_REF
    assert refs['registration']==REGISTRATION and refs['watcher']==WATCHER
    assert refs['qualified_controls']==GATE['PRIOR_REF']
    installation=h['bound'](refs['installation'])
    assert installation["previous_link"]["target"]==str(OLD/A.DISPATCH)
    assert installation["replacement_link"]["target"]==str(PREVIOUS/A.DISPATCH)
    assert installation["retained_link"]==str(PRIOR_BACKUP)
    if links:
        assert link_id(PRIOR_BACKUP,OLD/A.DISPATCH)==installation["previous_link"]
        assert link_id(SYSTEM/A.COLLECTION,OLD/A.COLLECTION)==installation["collection_link"]
    return installation

def previous_members(h,links=False):
    installation=preceding(h,links)
    refs={r['path']:r['sha256'] for r in (PREVIOUS_REF,installation['scope'],installation['actor'],
         installation['units'][A.DISPATCH],installation['seal'],h['reference'](PREVIOUS/'installation.json'),
         h['bound'](installation['scope'])['source_gate'],h['reference'](PREVIOUS/'SHA256SUMS'))}
    assert len(refs)==8 and {Path(k).parent for k in refs}=={PREVIOUS}
    assert not any(Path(k).name.startswith('dispatch-') and not k.endswith('/dispatch-scope.json') for k in refs)
    return refs

def validate_handler(props, unit, folder, scope):
    assert (unit == A.COLLECTION and folder == OLD) or (unit == A.DISPATCH and folder in (PREVIOUS, NEW))
    assert props["User"] in ("", "0", "root") and props["RuntimeMaxUSec"] in ("3min", "180s", "180000000")
    required = dict(LoadState="loaded", DropInPaths="", Type="exec", TasksMax="64", KillMode="control-group",
                    Restart="no", NoNewPrivileges="yes", PrivateNetwork="yes", AllowedCPUs="35", MemorySwapMax="0",
                    MemoryMax=str(1 << 30), UMask="0077", ActiveState="inactive", MainPID="0", ControlPID="0",
                    ControlGroup="", Job="", InvocationID="")
    assert all(props[k] == value for k, value in required.items())
    assert props["FragmentPath"] in (str(SYSTEM / unit), str(folder / unit))
    if unit == A.DISPATCH:
        assert re.fullmatch("[0-9a-f]{64}", scope)
    cmd = "collect" if unit == A.COLLECTION else "dispatch " + scope
    marker = f"argv[]=/usr/bin/python3 -IB {folder / 'verify-private.py'} {cmd} ;"
    assert props["ExecStart"].count("argv[]=") == 1 and props["ExecStart"].startswith("{ path=/usr/bin/python3 ; " + marker)

def link_id(path, target):
    before = path.lstat()
    assert stat.S_ISLNK(before.st_mode) and stat.S_IMODE(before.st_mode) == 0o777
    assert before.st_uid == before.st_gid == 0 and before.st_nlink == 1
    assert os.readlink(path) == str(target) and path.resolve(strict=True) == target
    assert stamp(path.lstat()) == stamp(before)
    return dict(target=str(target), device=before.st_dev, inode=before.st_ino)

def validate_scope(scope, builds, release, old):
    A.validate_pair(scope, builds, release)
    assert scope['worker_collector']==A.ref(A.V/'horizon264-114156709-controls-dec13-v1-collector/accepted-build.json',A.COLLECTOR)
    assert scope['collector']!=scope['worker_collector']
    assert scope["previous_dispatch"]==PREVIOUS_REF
    assert scope["worker_scope"] == ORIGINAL and scope["reader"] == old["reader"]
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    assert scope["registration"] == REGISTRATION and scope["watcher"] == WATCHER
    assert scope["verifier_unit"] == A.UNIT and scope["verifier_cpus"] == [28, 29]
    assert scope["producer"] == old["producer"] and scope["guarded_replay_profile"] == old["guarded_replay_profile"]

def switch_layout(intent, active_link, backup):
    old = intent["previous_link"]
    new = intent["replacement_link"]
    assert old["target"] == str(PREVIOUS / A.DISPATCH) and new["target"] == str(NEW / A.DISPATCH)
    assert old["device"] == new["device"] and old["inode"] != new["inode"]
    if active_link == old and backup == new:
        return "pending"
    assert active_link == new and backup == old
    return "exchanged"

def installation_record(proof, prepared, seal, previous, replacement, collection):
    return dict(schema="foundation-epoch264-114156709-after212-dispatch-installation-v2",
                scope=proof["scope"], actor=A.ref(NEW / "verify-private.py", ACTOR),
                worker_scope=ORIGINAL, prior_installation=proof["prior_installation"],
                registration=REGISTRATION, watcher=WATCHER, prepared=prepared, seal=seal,
                previous_link=previous, replacement_link=replacement, retained_link=str(BACKUP),
                collection_link=collection, units={A.DISPATCH: A.ref(NEW / A.DISPATCH, proof["service_sha256"]),
                                                  A.COLLECTION: A.ref(OLD / A.COLLECTION, A.V1[A.COLLECTION])},
                publication_authorized=False, unit_started_by_operator=False, admission_issued=False,
                requires_confirmation=str(NEW / "verified-installation.json"))

def report_fields(doc, prepared, installation, refs):
    """Project recorded manager state only. A later worker may already have run."""
    assert prepared["schema"] == "foundation-epoch264-114156709-after212-dispatch-prepared-v2"
    assert prepared["private"] == GATE["PRIVATE"] and prepared["published"] == GATE["RESTORED"]
    assert prepared["publication_authorized"] is prepared["admission_issued"] is False
    for name in ("scope","worker_scope","prior_installation","registration","watcher"):
        assert prepared[name] == doc[name] == refs[name]
    assert set(doc["managers"]) == {A.DISPATCH, A.COLLECTION}
    assert doc["before"]["process_start_ticks"] == doc["after"]["process_start_ticks"]
    assert doc["before"]["timer"] == doc["after"]["timer"]
    for unit, folder in ((A.DISPATCH, NEW), (A.COLLECTION, OLD)):
        validate_handler(doc["managers"][unit], unit, folder, refs["scope"]["sha256"])
    assert installation == installation_record(prepared, refs["prepared"], refs["seal"],
        installation["previous_link"], installation["replacement_link"], installation["collection_link"])
    assert switch_layout(installation, installation["replacement_link"], installation["previous_link"]) == "exchanged"
    assert installation["collection_link"]["target"] == str(OLD / A.COLLECTION)
    assert installation["retained_link"] == str(BACKUP)
    links = {k:installation[k] for k in ("previous_link","replacement_link","collection_link","retained_link")}
    return dict(schema="foundation-epoch264-114156709-after212-dispatch-report-v2", prior_custody_mapping={},
                additive_references=refs, managers=doc["managers"], links=links, protected=prepared["protected"],
                controls=prepared["controls"], installed_tip=doc["installed_tip"],
                installed_only=True, publication_authorized=False)

def evidence(h, digest):
    """Authenticate the additive historical chain without asking PID 1 for current status."""
    root = A.ref(NEW / "verified-installation.json", GATE["hex_id"](digest,64))
    doc = h["bound"](root)
    assert doc["schema"] == "foundation-epoch264-114156709-after212-dispatch-verified-installation-v2"
    assert doc["switched"] is doc["original_link_retained"] is doc["original_files_unchanged"] is True
    assert doc["publication_authorized"] is doc["admission_issued"] is doc["unit_started_by_operator"] is False
    refs = dict(verified_installation=root, installation=h["reference"](NEW / "installation.json"),
                scope=h["reference"](NEW / SCOPE), prior_installation=PREVIOUS_REF,
                worker_scope=ORIGINAL, registration=REGISTRATION, watcher=WATCHER, seal=h["reference"](NEW / CATALOG),
                prepared=doc["prepared"])
    for k, value in refs.items():
        if k != "verified_installation":
            assert doc[k] == value
    prepared = h["bound"](doc["prepared"])
    assert prepared["source_operator"] == '499bc5036605ce6109bcc3924a938da5d7c84bcb335eb0e1a2b84a3fb1823767'
    GATE["hex_id"](doc["installed_tip"],40)
    GATE["hex_id"](prepared["checked_tip"],40)
    assert refs["prepared"]["path"] == str(Path(prepared["stage"]) / "prepared.json")
    approved = GATE["exact"](prepared["controls_binding"],GATE["BASE_DIR"]/"qualified-controls.json")
    assert h["bound"](approved)==dict(schema=GATE["SCHEMA"],private=GATE["PRIVATE"],restored=GATE["RESTORED"],
        scope_bindings=prepared["controls"],admission_issued=False,publication_authorized=False)
    assert set(prepared["controls"])==GATE["KEYS"]
    assert set(prepared["controls"]["drains"])==set(GATE["ROLES"])
    approved_refs = [v for k,v in prepared["controls"].items() if k!="drains"]
    approved_refs.extend(prepared["controls"]["drains"].values())
    assert all(h["reference"](v["path"])==v for v in approved_refs)
    reg,old=h["bound"](REGISTRATION),h["bound"](ORIGINAL)
    assert reg["invocation_id"]==A.PRODUCER_IID and h["bound"](WATCHER)["watcher"]["InvocationID"]==A.WATCHER_IID
    critical={str(OLD/name):value for name,value in A.V1.items()}
    critical.update(previous_members(h))
    critical.update({r["path"]:r["sha256"] for r in (REGISTRATION,WATCHER,old["roster_release"],
        A.ref(RUNTIME/"startup-release.json",STARTUP),*[reg[k] for k in ("profile","guard_plan","runner_plan","admission","guard_release_fit")])})
    assert critical=={p:row["sha256"] for p,row in prepared["protected"].items()}
    for path, row in prepared["protected"].items():
        checked_original(Path(path), row["sha256"])
        assert list(stamp(Path(path).lstat())) == row["identity"]
    for name, digest in A.V1.items():
        assert prepared["protected"][str(OLD / name)]["sha256"] == digest
    installation = h["bound"](refs["installation"])
    assert installation["previous_link"]==preceding(h,False)["replacement_link"]
    for unit, folder in ((A.DISPATCH, NEW), (A.COLLECTION, OLD)):
        assert h["reference"](folder / unit) == installation["units"][unit]
    scope = h["bound"](refs["scope"])
    assert scope["worker_collector"]==prepared["collector"]
    refs["worker_collector"]=prepared["collector"]
    assert {k:scope[k] for k in GATE['KEYS']}==prepared['controls']
    for role in GATE['ROLES']:
        assert scope[role] == prepared["controls"][role]
        refs[role] = scope[role]
    refs["roster_release"] = scope["roster_release"]
    assert refs["roster_release"] == prepared["controls"]["roster_release"]
    validate_scope(scope, {k: h["bound"](refs[k]) for k in GATE['ROLES']},
                   h["bound"](refs["roster_release"]), h["bound"](ORIGINAL))
    gate=(HERE/"retry_source_gate.py").read_bytes()
    assert scope["source_gate"]==A.ref(NEW/"source-gate.py",sha(gate))
    rows,plan=deployment(Path(prepared["stage"]),scope,(HERE/"retry_dispatch.py").read_bytes(),
                         gate,(OLD/A.DISPATCH).read_bytes())
    assert prepared["plan"]==A.ref(Path(prepared["stage"])/"deployment-plan.json",sha(encoded(plan)))
    assert h["bound"](prepared["plan"])==plan
    verify_seal(rows, plan, h["bound"](refs["seal"]))
    for name,(body,mode) in rows.items():
        A.checked(NEW/name,sha(body))
        assert stat.S_IMODE((NEW/name).lstat().st_mode)==mode
    refs["qualified_controls"]=approved
    assert all(h["reference"](ref["path"]) == ref for ref in refs.values())
    return report_fields(doc,prepared,installation,refs)
