"""Check all accepted epoch 266 inputs and the three-dispatcher epoch 231 union."""
from pathlib import Path
import hashlib,json,os,runpy,subprocess

V=Path("/var/lib/jetstreamer")
W=Path("/home/ubuntu/.jetstreamer-private")
A=W/"queue-audit-20261210.vrXfEf6g"
D="scripts/horizon_foundation_delivery247_20261124"
P=W/"foundation266-controls-v1020-dec12"/D/"epoch266_115167580_controls/review.py"
assert __debug__ and P.resolve(strict=True)==P and P.lstat().st_nlink==1
body=P.read_bytes()
assert hashlib.sha256(body).hexdigest()=="da4b4a7530d6353d2d0369578de6ab5530174441f0504961ee5b3050ac825a00"
old=dict(__name__="prior_controls",__file__=str(P))
exec(compile(body,str(P),"exec"),old)
for n in ("sha","read","pinned","git","blobs","ref","encode","leaves","PROJECT","E253"):
    globals()[n]=old[n]

SOURCE=D+"/joint_dispatch_212_264_266"
KITS=D+"/joint_dispatch_231_controls"
OLD=old["BASE"]
BUILD="a3e46e4c435112bcfa716f604a305508a9ce3084"
RESTORED="b20ed5ad6b2bb61cb6864e5e7daa5c99dbfaf9b0"
E229="4168ff8e6520f7b6eaa55aed9fc91c6afa2c2cc9"
BASELINE="0b57b334b903e45ce14735429daad8d3ad85f80c"
E227_SEED="a44bd65effb5b85b61dc1902b4bd88018a24edef"
RECOVERY_READER="3a9d2cf65a43c329376b7c4965f266012fc45bfbef59843df2cfe7e2b675e9ea"
PROJECTION=D+"/epoch231_99958116_actor_qualification_v3/projection.py"
E227_PARENT="ad33bbe946faef843aff198adf348353a09531a1"
BEFORE_PARENT="7fd7fa088293b5153285ded9f4b67f4c39c67f7c"
MERGED="72bfd3f7f553edd3db9dd1501491da4444594f42"
JOINT="c65a5d419f745ee952aadd1c79f74d1926d83172"
STARTUP="b446ee3a562b6b70b64a0eebc0cf0784e1abe2ca"
TREE=W/"foundation212-264-266-joint-dispatch-private-dec13"
OP_TREE=W/"foundation212-264-266-joint-dispatch-recovery-v3-dec13"
BASE=A/"231-99958116-controls-v1023-dec13-v1"
STEM="horizon"+BASE.name
ACTOR=SOURCE+"/dispatch.py"
REG=old["REG"]
ALIAS=REG[:-3]+"_retained231_99958116.rs"
LEDGER=SOURCE+"/dispatch-relocations.json"
LEDGER_SHA="8be12c72b17fb336acb44bf2301df1a905c6de1ed4c008de3a64f1bc554c4e03"
ACTOR_SHA="259529cd80ee02deb3d3bb45122fe59fc6391b305bb00c020be45a887d57decc"
REG_SHA="90e346b05c1d47bc2d89d38bdd039e7d0698d89c9d72e4bd6ea3cacf0afa9108"
PREFLIGHT=V/"horizon231-99958116-retained-runtime-dec12-v1/production-preflight.json"
ENV_KEY="JETSTREAMER_EPOCH231_99958116_PREFLIGHT_SHA256"
PRODUCTION=D+"/epoch231_99958116_production/"
REHEARSAL={"startup.py","contract.py","namespace.py","rehearsal.py"}
RELEASE=V/(old["STEM"]+"-native/native-roster-release.json")
RELEASE_SHA="894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e"
FLEET_REGISTRY_SHA="e7f729e8367457bd9f054d48740f3728b030260eb1a508abf60401e02bf5a25b"
INPUTS={
 "native":("91df41ffff0ef85aa0fb0db06c8b88d8f9a8588ebbd8dc9714b50580845fd3a8",
           "43af9f9e75ffcb36826c7a43ce3034ab3db27b83a918de69cd1b97f4c5e1c934"),
 "fleet":("4566edd27d3221c53938c8ce63a6fed67e218ea99182ddceea59d2b503ee7f5d",
          "3c2d1163320ad999b0b2ca77a53aca607f7268656476a1451d78829f96487da7"),
 "collector":("1b2c760e426611e3dc043be3e2eaa6c35cc5dff16650e0cdd0d6cb73f5f0b75b",
              "fa596a06286d1aeb34adfc00d9d47ea319a383325326a9dc92f8bc196ac98ba3")}

def kit_for(k):return V/(old["STEM"]+"-"+k)
def prior(k):return old["BUILD"]
def donor(k):
    kit=kit_for(k);a,d=INPUTS[k]
    b=pinned(kit/"accepted-build.json",a);r=pinned(kit/"verified-drain.json",d)
    assert r["physically_drained"] and not r["publication_authorized"]
    assert r["unit"]=="qa-foundation-"+kit.name.removeprefix("horizon")+".service"
    assert r["invocation_id"]==b["invocation_id"] and r["pid1_success"]==b["pid1_success"] and b["pid1_success"]
    assert r["launch"]==b["launch"] and r["build"]==b["native_build"]
    assert b["source_revision"]==prior(k) and b["tests_passed"] is True and not b["publication_authorized"]
    assert len(b["additional_exact_tests"])==dict(native=197,collector=322,fleet=67)[k]
    assert len(b["source_hashes"])==dict(native=335,collector=149,fleet=708)[k]
    for key,v in b["additional_exact_tests"].items():
        assert "test "+key+" ... ok" in v.splitlines() and "1 passed; 0 failed; 0 ignored" in v
    if k=="fleet":
        assert b["native_registry_test_prerequisite"]==ref(kit/"native-registry-tests.json",FLEET_REGISTRY_SHA)
    old["compare_compiled"](k,old["donor"](k)[0],b,prior(k))
    return b,dict(acceptance=ref(kit/"accepted-build.json",a),drain=ref(kit/"verified-drain.json",d))


def blob(rev,name,digest):
    data=git(TREE,"show",rev+":"+name)
    assert sha(data)==digest
    return data

actor_blob=blob(BUILD,ACTOR,ACTOR_SHA)
assert actor_blob==(TREE/ACTOR).read_bytes()==(OP_TREE/ACTOR).read_bytes()
dispatch={"__name__":"after231","__file__":str(TREE/ACTOR),"EPOCH":"212"}
exec(compile(actor_blob,ACTOR,"exec"),dispatch)
assert dispatch["KIT"]==STEM+"-" and dispatch["PRIOR_BUILD"]==old["BUILD"]
assert dispatch["PRIOR_ACCEPTED"]=={k:t[0] for k,t in INPUTS.items()}

def aliases():
    return dispatch["alias_rows"](lambda *args:git(TREE,*args),BUILD)

def translated(before,fixtures=False):
    paths=aliases()
    assert {ACTOR,ALIAS}.isdisjoint(before)
    assert set(dispatch["ADDED"]).isdisjoint(before)
    return dispatch["translated"](before,paths,ACTOR_SHA,fixtures)

def compare_compiled(k,donor,result,revision):
    assert result["source_revision"]==revision==BUILD and donor["source_revision"]==prior(k)
    dispatch["check_compiled"](k,result,donor,aliases(),ACTOR_SHA)

V1_REFUSAL=ref(A/"231-startup-refusal-v1023-dec13-v1.json","0750a29c0215d89ce1c4f1f5d1f3ed9f1cc7b5b42a055487fa76b72387cf785f")
V2_REFUSAL=ref(A/"231-startup-refusal-v1024-dec13-v2.json","e2e834df65c61003080531f2ab74fe3b20a2273417b5aeabbc678a1a0c47aa71")
V1_INVOCATION="0f0fad6c0fa348d6b6c74d5944dbb535"
V2_INVOCATION="072e0dc9e14e449aa9368d58185ff3a6"
PRIOR_GUARDS={"bae3a32ad3e44ad88da9bdfe0056ae3f","8a276bca51ff4e64bfd2f429b1801d6c","1492dca3a96e4eed83b8ed62470602c9"}
LAUNCHER_PROJECTION=D+"/epoch231_99958116_launcher/projection_v3.py"
E227_V3="b549d8f2781f32a9727435d89d367cae5db8f9b3"

def seed_revision3(rows,prior,successor,published,worker_rows,protected):
    """Bind the changed E227 seed donor and the reused protocol to their reviewed revision."""
    directory=D+"/epoch227_98265248_parent_worker/compiler/parent/"
    names={directory+name for name in ("README.md","common.py","donor.py","retained_protocol.py","seed_cache.py","test_offline.py")}
    assert prior.keys()==successor.keys()==names
    assert names<=worker_rows.keys() and names.isdisjoint(published) and names.isdisjoint(protected)
    assert prior.items()<=rows.items()
    assert all(prior[path]!=successor[path] for path in names)
    return {**rows,**successor}


def refusals(previous,original):
    """Require two different closed, unsuccessful rehearsals and their exact guard history."""
    assert previous["schema"]=="foundation-231-production-actor-failed-drain-v2"
    assert previous["original_failure"]==V1_REFUSAL
    assert previous["invocation_id"]==V2_INVOCATION and previous["actor_pid"]==483625
    assert previous["guard_after_producer_exit"] is True and previous["expected_usage"] is True
    assert previous["guard_failure"]=="guarded producer disappeared without a stop intent"
    assert previous["first_guard"]=="8a276bca51ff4e64bfd2f429b1801d6c"
    assert previous["failed_guard"]=="1492dca3a96e4eed83b8ed62470602c9"
    assert previous["guard_service"]["InvocationID"]==previous["failed_guard"]
    assert previous["guard_service"]["ExecMainStatus"]=="1"
    assert original["invocation_id"]==V1_INVOCATION
    assert original["failure"]=="Parent view receipt unreadable after privilege drop"
    for f in (previous,original):
        assert f["physically_drained"] is f["guard_drained"] is f["timer_inactive"] is True
        assert f["startup_accepted"] is f["replay_started"] is f["publication_authorized"] is False
        assert not any(f["consumers"].values())


def actual_third(acceptance,guard_ids):
    assert acceptance["prior_failed_attempt"]==V2_REFUSAL
    assert acceptance["invocation_id"] not in (V1_INVOCATION,V2_INVOCATION)
    assert guard_ids and len(guard_ids)==len(set(guard_ids)) and not PRIOR_GUARDS.intersection(guard_ids)


def confirmed_closure(physical,terminal,drain,token,sample,journal,actor_event,guard_event):
    """Bind the retained terminal and the typed timer deadline to the guard through physical drain."""
    assert physical==drain["closure"]
    held=physical["retained_terminal"]
    shared=("Id","InvocationID","ExecMainPID","Result","ExecMainCode","ExecMainStatus","MainPID","ControlPID","Job","ActiveState","SubState")
    assert all(terminal[k]==held[k] for k in shared)
    assert held["InvocationID"]==token["invocation_id"]==drain["producer_invocation_id"]
    assert token["unit"]==held["Id"]==drain["producer_unit"]
    timer=token["guard_timer"]
    assert physical["armed_at_producer_drain"]=={k:timer[k] for k in ("Id","ActiveState","Unit","InvocationID")}
    assert timer["Unit"]==drain["guard_unit"]==token["completed_guard"]["Id"]
    assert timer["next_elapse_monotonic_usec"]==token["next_guard_monotonic_usec"]==physical["actual_guard_deadline_usec"]
    assert timer["typed_deadline_reply"].split()==["t",str(physical["actual_guard_deadline_usec"])]
    assert 8_000_000<=physical["actual_guard_deadline_usec"]-timer["observed_monotonic_usec"]<=11_000_000
    second=physical["pre_stop_timer"]
    assert timer["observed_monotonic_usec"]<=second["observed_monotonic_usec"]<=physical["final_stop_started_monotonic_usec"]
    assert {k:v for k,v in second.items() if k!="observed_monotonic_usec"}=={k:v for k,v in timer.items() if k!="observed_monotonic_usec"}
    assert physical["deadline_satisfied"] is True
    assert 0<physical["producer_drained_monotonic_usec"]<=physical["protection_retired_monotonic_usec"]<physical["actual_guard_deadline_usec"]
    assert sample["guard_invocation_id"]==token["completed_guard"]["InvocationID"]
    assert sample["producer_invocation_id"]==held["InvocationID"]
    assert str(sample["producer"]["pid"])==held["ExecMainPID"]
    assert sample["guard_invocation_id"] in drain["journal_guard_invocations"]
    assert {r["INVOCATION_ID"] for r in journal if r.get("INVOCATION_ID")}==PRIOR_GUARDS|set(drain["journal_guard_invocations"])
    for event,unit,identifier in ((actor_event,held["Id"],held["InvocationID"]),(guard_event,timer["Unit"],sample["guard_invocation_id"])):
        assert event["UNIT"]==unit and event["INVOCATION_ID"]==identifier
        assert event["_PID"]=="1" and event["_UID"]=="0" and event["MESSAGE"].endswith("Deactivated successfully.")
    assert guard_event in journal
    assert all(e["_BOOT_ID"]==actor_event["_BOOT_ID"] and e["UNIT"]==timer["Unit"] and e["_UID"]=="0" and e["_PID"]=="1" for e in journal)


def third_attempt(accepted,view):
    evidence=accepted["execution_evidence"]
    guards=[view(r) for r in evidence["guard_samples"]]
    actual_third(accepted,[r["guard_invocation_id"] for r in guards])
    token=view(accepted["guarded_token"])
    sample,=[row for row in guards if row["guard_invocation_id"]==token["completed_guard"]["InvocationID"]]
    physical=view(accepted["metadata_projection"]["guard_closure"])
    confirmed_closure(physical,view(evidence["terminal"]),view(evidence["drain"]),
        token,sample,view(accepted["guard_journal"]),
        accepted["producer_pid1"],accepted["initial_guard_pid1"])

def preflight_document(digest):
    import re
    assert re.fullmatch("[0-9a-f]{64}",digest)
    return ref(PREFLIGHT,digest)


def frozen_preflight():
    """Use only the qualifier packaged with the exact private build."""
    name=dispatch["ROOT231"]+"prepare_preflight.py"
    body=blob(BUILD,name,"a1a6aaf31d6902a0cd22311ec043bb2cd00bd93991967fd26b03346842ccd11e")
    assert body==(TREE/name).read_bytes() and not git(TREE,"status","--porcelain")
    return runpy.run_path(str(TREE/name))

def recovery_reader():
    path=OP_TREE/KITS/"recovery_reader.py"
    assert path.resolve(strict=True)==path and path.is_file() and path.stat().st_nlink==1
    source=path.read_bytes()
    assert sha(source)==RECOVERY_READER
    ns=dict(__file__=str(path),__name__="_retained231_recovery")
    exec(compile(source,str(path),"exec"),ns)
    return ns


def mapped_input(module,projection,acceptance,readfn):
    """The attempt references its mounted logical scope. Root reads the retained physical bytes."""
    assert projection["LOGICAL"]==module["C"]["REHEARSAL"]
    root=V/"horizon231-99958116-production-actor-qualification-dec13-v3"
    assert projection["PHYSICAL"]==root
    assert acceptance==ref(root/"accepted-actor.json",acceptance["sha256"])
    accepted=readfn(acceptance)
    view=projection["mapped_reader"](accepted,readfn)
    assert accepted["scope"]==accepted["execution_evidence"]["scope"]
    scope=view(accepted["scope"])
    assert scope["admission"]==accepted["admission"]
    assert accepted["prior_failed_attempt"]==projection["FAILED"]
    assert scope["production_profile"]==module["C"]["PROFILE"]
    assert scope["publication_authorized"] is False and scope["replay_admitted"] is False
    assert scope["properties"]["MountFlags"]=="private"
    assert len(scope["profile"]["file_bindings"])==20
    assert scope["node_plan"]==next(r["logical"] for r in accepted["metadata_projection"]["files"]
        if r["physical"]["path"]==str(root/"admitted/node_plan.json"))
    assert view(scope["node_plan"])["admission"]==scope["admission"]
    proof=view(accepted["bootstrap_proof"])
    assert proof["invocation"]==accepted["invocation_id"]
    assert proof["guarded_token"]==accepted["guarded_token"]
    assert proof["scope_sha256"]==accepted["scope"]["sha256"]
    assert proof["node_exec_binding"]==accepted["node_exec_binding"]==scope["node_exec_binding"]
    assert proof["root_propagation_private"] is True and len(proof["after"])==20
    for row,source in zip(proof["after"],scope["profile"]["file_bindings"],strict=True):
        assert row["target"]==source["destination"]
        assert {"ro","nosuid","nodev","noexec"}<=set(row["flags"])
        assert not any(v.startswith(("shared:","master:","propagate_from:")) for v in row["optional"])
    return accepted,view

def dropped_access(path):
    import stat
    root=V/"horizon231-99958116-production-actor-qualification-dec13-v3"
    assert path==root/"accepted-actor.json" and path.resolve(strict=True)==path
    entry=path.lstat()
    assert (entry.st_uid,entry.st_gid,stat.S_IMODE(entry.st_mode))==(0,1000,0o440)
    assert entry.st_nlink==1 and stat.S_ISREG(entry.st_mode)
    for parent in path.parents:
        status=parent.lstat()
        assert status.st_uid==0 and stat.S_ISDIR(status.st_mode) and not status.st_mode&0o022
        assert status.st_mode & (0o010 if status.st_gid==1000 else 0o001)

def actor_preflight(acceptance):
    """Read the two exact host-side aliases through the V3 custody proof."""
    module=frozen_preflight()
    read=module["read"]
    dropped_access(Path(acceptance["path"]))
    refusals(read(V2_REFUSAL),read(V1_REFUSAL))
    original,view=mapped_input(module,recovery_reader(),acceptance,read)
    validated,accepted,source=module["qualify"](acceptance,view)
    assert accepted==original
    third_attempt(accepted,view)
    for actor in REHEARSAL:
        binding=source["production_sources"][actor]
        assert binding["path"]==str(PREFLIGHT.parent/"production"/actor)
        raw=read(binding,binary=True)
        assert raw==git(TREE,"show",BUILD+":"+PRODUCTION+actor)
    fresh=read(module["FRESH"],binary=True)
    assert sha(fresh)==validated["terminal_metadata"]["sha256"]
    return module["C"]["encode"](validated),fresh,source

def preflight_proof(digest):
    """Revalidate the full V3 acceptance on every preparation and admission."""
    proof=preflight_document(digest)
    module=frozen_preflight()
    read=module["read"]
    document=read(proof)
    valid,fresh,_=actor_preflight(document["production_namespace_qualification"])
    assert read(proof,binary=True)==valid and sha(valid)==digest
    assert read(document["terminal_metadata"],binary=True)==fresh
    return proof

def seed_successor(joint_rows,prior,successor,published,worker_rows,protected):
    """Only the six named E227 seed-copy operator files can advance from ad33."""
    directory=D+"/epoch227_98265248_parent_worker/compiler/parent/"
    names={directory+name for name in ("README.md","common.py","launch.py","prepare.py","seed_cache.py","test_offline.py")}
    assert prior.keys()==successor.keys()==names
    assert names<=worker_rows.keys() and names.isdisjoint(published) and names.isdisjoint(protected)
    assert prior.items()<=worker_rows.items() and prior.items()<=joint_rows.items()
    assert all(prior[path]!=successor[path] for path in names)
    return {**joint_rows,**successor}

def delta(left,right):
    return set(git(TREE,"diff","--no-renames","--name-only",left,right).decode().splitlines())

def verify_history(baseline,leg,history):
    rows=git(TREE,"diff","--no-renames","--name-status",baseline,MERGED).decode().splitlines()
    assert all(r.startswith(("A\t","M\t")) for r in rows)
    nonadd={r[2:] for r in rows if r.startswith("M\t")}
    assert nonadd=={name for name,v in history.items() if v["before"]==baseline}==set(leg)
    for name in nonadd:
        line=history[name]
        assert blob(baseline,name,line["sha256"])==blob(MERGED,line["retained"],line["sha256"])
        assert blob(MERGED,name,line["current"])==blob(BUILD if name!=ALIAS else RESTORED,name,line["current"])

def review(online=False):
    assert __debug__ and git(TREE,"rev-parse","HEAD").decode().strip()==BUILD
    assert not git(TREE,"status","--porcelain")
    assert git(TREE,"show","-s","--format=%P",BUILD).decode().strip()==old["BUILD"]
    assert git(TREE,"show","-s","--format=%P",RESTORED).decode().strip()==BUILD
    previous=pinned(OLD/"joint-review.json","fccbe59a181e843cf18569bc588ec21648e52c248af9b4afc5d9bef401fec497")
    assert previous==old["review"](False) and previous["published_paths"]==928
    change=json.loads(blob(RESTORED,LEDGER,LEDGER_SHA))
    assert change["private"]==BUILD and change["prior_accepted"]==dispatch["PRIOR_ACCEPTED"]
    assert change["dispatch"]==dict(source=ACTOR,sha256=ACTOR_SHA,epochs=["212","264","266"])
    assert change["prior_release"]==RELEASE_SHA
    assert change["private_donor"]==old["BUILD"] and change["baseline"]==BASELINE
    assert change["retained_union"]==dispatch["MERGED"] and change["pre_joint"]==dispatch["PRE_JOINT"]
    assert change["enrollment"]==dispatch["ENROLLMENT"]
    for rev in (dispatch["PRE_JOINT"],RESTORED,BASELINE,dispatch["MERGED"],E229,E227_PARENT,BEFORE_PARENT):
        git(TREE,"merge-base","--is-ancestor",rev,MERGED)
    assert delta(dispatch["ENROLLMENT"],BUILD)=={ACTOR,REG,dispatch["ALIASES"]}
    verify_history(dispatch["PRE_JOINT"],[ALIAS,dispatch["ALIASES"]],change["history"])
    verify_history(BASELINE,[PRODUCTION+f for f in REHEARSAL if f!="rehearsal.py"],change["history"])
    selections=dispatch["required_tests"](lambda *a:git(TREE,*a),BUILD)
    assert selections==change["selectors"] and {k:len(tests) for k,tests in selections.items()}==dict(native=10,collector=8,fleet=2)
    rows={};history={};counts={};paths=aliases()
    assert paths[REG]==change["registry"] and paths[REG]["compiled_sha256"]==REG_SHA
    for k in INPUTS:
        b,history[k]=donor(k)
        assert all(rows.setdefault(name,h)==h for name,h in b["source_hashes"].items())
        dep={name:translated(m,name=="roster-tests.d") for name,m in b[leaves(k)].items()}
        result=dict(source_revision=BUILD,source_hashes=translated(b["source_hashes"],k=="native"))
        result[leaves(k)]=dep
        compare_compiled(k,b,result,BUILD)
        counts[k]={name:len(m) for name,m in dep.items()}
        assert not b["additional_exact_tests"].keys()&{t["name"] for t in selections[k]}
    assert len(rows)==871 and blobs(TREE,old["BUILD"],rows)==rows
    new=translated(rows,True)
    assert len(new)==878 and blobs(TREE,BUILD,new,True)==new
    published={key:h for key,h in rows.items() if key not in previous["aliases"]}
    for key,d in previous["aliases"].items():
        assert d["compiled_sha256"]==rows[key]
        published[key]=d["original_sha256"]
        for key,h in d["retained"].items():assert published.setdefault(key,h)==h
        for label in ("compiled","donor"):
            h=d[label+"_sha256"];assert published.setdefault(d[label+"_copy"],h)==h
    prior_files=delta(old["old"]["old"]["BASELINE"],old["RESTORED"])
    for key,h in blobs(TREE,old["RESTORED"],prior_files).items():assert published.setdefault(key,h)==h
    assert len(published)==928 and blobs(TREE,old["RESTORED"],published)==published
    for key,h in dispatch["public_rows"](paths,new).items():assert published.setdefault(key,h)==h
    for key,h in blobs(TREE,RESTORED,delta(old["RESTORED"],RESTORED)).items():
        assert published.setdefault(key,h)==h
    for rev in (RESTORED,MERGED):
        assert blobs(TREE,rev,published)==published
    assert blobs(OP_TREE,MERGED,published,True)==published
    e229=delta(E229+"^",E229)
    e227=delta(E229,BASELINE)
    assert len(e229)==27 and all(path.startswith(D+"/epoch229_99001853_parent_worker_v2/") for path in e229)
    assert len(e227)==47
    e227_parent=delta(BASELINE,E227_PARENT)
    assert len(e227_parent)==20 and all(path.startswith(D+"/epoch227_98265248_parent_worker/compiler/parent/") for path in e227_parent)
    assert delta(BEFORE_PARENT,MERGED)==e227_parent
    worker_rows=blobs(TREE,E227_PARENT,e229|e227|e227_parent)
    assert len(worker_rows)==94 and blobs(TREE,BASELINE,e229|e227).items()<=worker_rows.items()
    changed={PRODUCTION+f for f in REHEARSAL if f!="rehearsal.py"}
    modified=git(TREE,"diff","--no-renames","--diff-filter=ACMRTUXB","--name-status",E227_PARENT,MERGED).decode().splitlines()
    assert {r[2:] for r in modified if not r.startswith("A\t")}==changed
    assert not changed.intersection(rows) and not changed.intersection(worker_rows)
    rb=pinned(V/"horizon296-current-reader-build-v1/output/build.json","54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff")
    # Historical comparison is a SHA-bound project file, not an accepted root control.
    cp=A/"296-reader-post-resume-comparison.json"
    assert cp.is_file() and cp.resolve(strict=True)==cp and cp.lstat().st_nlink==1 and cp.lstat().st_size==1286
    cb=cp.read_bytes()
    assert sha(cb)=="94882ecf9c50b475b609983f9d8a529d9540fd931678ea6cd30cf983c6e28eb5"
    cmp=json.loads(cb)
    assert rb["revision"]==cmp["reader"] and len(cmp["compared_paths"])==28 and len(rb["compiled_sources"])==77
    assert not git(TREE,"diff","--name-only",rb["revision"],MERGED,"--",*cmp["compared_paths"])
    assert blobs(TREE,MERGED,rb["compiled_sources"])==rb["compiled_sources"]
    protected=rb["compiled_sources"]
    assert not changed.intersection(protected)
    assert blobs(TREE,MERGED,worker_rows)==worker_rows
    assert not delta(STARTUP,JOINT)
    for rev in (MERGED,STARTUP):git(TREE,"merge-base","--is-ancestor",rev,JOINT)
    new_operators=delta(MERGED,JOINT)
    assert len(new_operators)==18 and all(path.startswith((D+"/epoch231_99958116_actor_qualification/","tools/epoch256-guarded-write-preflight/")) for path in new_operators)
    covered=set(published)|set(worker_rows)|new_operators|{PRODUCTION+f for f in REHEARSAL}
    joint_rows=blobs(TREE,JOINT,covered)
    assert all(joint_rows[PRODUCTION+x]==sha(git(TREE,"show",BUILD+":"+PRODUCTION+x)) for x in REHEARSAL)
    assert published.items()<=joint_rows.items() and worker_rows.items()<=joint_rows.items()
    release=pinned(RELEASE,RELEASE_SHA)
    assert release["build"]==history["native"]["acceptance"] and release["source_revision"]==prior("native")
    assert not release["producer_admitted"] and not release["publication_authorized"]
    registry=pinned(kit_for("fleet")/"native-registry-tests.json",FLEET_REGISTRY_SHA)
    assert len(set(registry["selectors"]))==158 and registry["native_acceptance"]==release["build"]
    assert git(TREE,"show","-s","--format=%P",E227_SEED).decode().strip()==E227_PARENT
    seed_names=delta(E227_PARENT,E227_SEED)
    seed_initial=blobs(TREE,E227_PARENT,seed_names)
    seed_new=blobs(TREE,E227_SEED,seed_names)
    successor=seed_successor(joint_rows,seed_initial,seed_new,published,worker_rows,protected)
    seed_change=dict(previous=E227_PARENT,current=E227_SEED,before=seed_initial,after=seed_new)
    assert git(TREE,"show","-s","--format=%P",E227_V3).decode().strip()==E227_SEED
    third_names=delta(E227_SEED,E227_V3)
    before_third=blobs(TREE,E227_SEED,third_names)
    after_third=blobs(TREE,E227_V3,third_names)
    successor=seed_revision3(successor,before_third,after_third,published,worker_rows,protected)
    seed_v3=dict(previous=E227_SEED,current=E227_V3,before=before_third,after=after_third)
    if online:
        assert os.geteuid()==0
        tip=git(TREE,"rev-parse","origin/account-updates^{commit}").decode().strip()
        remote=subprocess.check_output(["/usr/sbin/runuser","-u","ubuntu","--","/usr/bin/git","--no-replace-objects","-C",
          "/home/ubuntu/workspace/jetstreamer","ls-remote","origin","refs/heads/account-updates"],timeout=45)
        assert remote==f"{tip}\trefs/heads/account-updates\n".encode()
        git(TREE,"merge-base","--is-ancestor",MERGED,tip)
        assert blobs(TREE,tip,protected)==protected
        assert not git(TREE,"diff","--name-only",rb["revision"],tip,"--",*cmp["compared_paths"])
        git(TREE,"merge-base","--is-ancestor",E227_SEED,tip)
        git(TREE,"merge-base","--is-ancestor",E227_V3,tip)
        assert blobs(TREE,tip,successor)==successor
        git(TREE,"merge-base","--is-ancestor",JOINT,tip)
        assert not git(OP_TREE,"status","--porcelain")
        assert sha(git(TREE,"show",tip+":"+PROJECTION))==RECOVERY_READER
        assert sha(git(TREE,"show",tip+":"+LAUNCHER_PROJECTION))==RECOVERY_READER
        operators=git(OP_TREE,"ls-files","--",KITS,SOURCE).decode().splitlines()
        assert operators and blobs(OP_TREE,tip,operators,True)==blobs(OP_TREE,"HEAD",operators)
    return dict(schema="foundation-231-99958116-joint-build-scope-v1",build=BUILD,restored=RESTORED,
        history=dict(donors=history),seed_successor=seed_change,seed_v3=seed_v3,recovery_reader=RECOVERY_READER,prior_refusals=[V1_REFUSAL,V2_REFUSAL],coverage=counts,selectors=selections,release=ref(RELEASE,RELEASE_SHA),
        aliases=paths,relocation=change,prior_paths=928,e229_preserved=len(e229),e227_preserved=len(e227),
        e227_parent_preserved=len(e227_parent),e227_parent_revision=E227_PARENT,changed_operators=sorted(changed),
        reader_inputs=77,reader_scope=28,merge=MERGED,integrated=JOINT,published_paths=len(published),predecessor_inputs=len(rows),active_inputs=len(new),
        publication_authorized=False)
