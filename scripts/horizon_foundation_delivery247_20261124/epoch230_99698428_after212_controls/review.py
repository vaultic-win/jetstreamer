"""Review the retained E230 dispatch pair and all prior E212 and delivery aliases."""
from pathlib import Path
import hashlib,json,os,runpy,subprocess

V=Path("/var/lib/jetstreamer")
W=Path("/home/ubuntu/.jetstreamer-private")
A=W/"queue-audit-20261210.vrXfEf6g"
D="scripts/horizon_foundation_delivery247_20261124"
P=W/"foundation212-kits-v1018-dec12"/D/"epoch212_91685157_controls/review.py"
assert __debug__ and P.resolve(strict=True)==P and P.lstat().st_uid==0 and P.lstat().st_nlink==1
assert hashlib.sha256(P.read_bytes()).hexdigest()=="1ceab2824741aa62bdca4574e51f5ba8297276e37918a3b50d4ccb5aef9a0ce8"
old=runpy.run_path(str(P))
for n in ("sha","read","pinned","git","blobs","ref","encode","leaves","PROJECT","E253"):
    globals()[n]=old[n]

SOURCE=D+"/epoch230_99698428_after212"
KITS=SOURCE+"_controls"
OLD=old["BASE"]
BUILD="2673bd68dc1cfee20e3746b69d92e83c748755e4"
RESTORED="02bef22951c00085f2106286f0b4a2aecb2d6da5"
TREE=W/"foundation230-dispatch-after212-v1019-private-dec12"
OP_TREE=W/"foundation230-after212-kits-v1019-dec12"
BASE=A/"230-99698428-after212-controls-v1019-dec12-v1"
STEM="horizon"+BASE.name
ACTOR=SOURCE+"/dispatch.py"
REG=old["X"]+"/verification_handoff.rs"
ALIAS=REG[:-3]+"_retained230_after212_v1.rs"
LEDGER=SOURCE+"/dispatch-relocations.json"
LEDGER_SHA="c63954af85f106042c7ac99168c778d8568daff166daedc43be1ec09abac06f6"
ACTOR_SHA="deae99761127193653b3affb0a901e6dd972dab7e2bcd535092a909275270cf5"
REG_SHA="87a7c0f46ed4d901d8be23b744f13de04a6f19ce779e90ef60b2f3b5f274ffa9"
TEST="native262::foundation_roster::verification_handoff::tests::retained230_after212_dispatch_preserves_both_dispatchers_and_original_worker"
RELEASE=V/(old["STEM"]+"-native/native-roster-release.json")
RELEASE_SHA="dd81c4e8f23efc46c282c14edd3755a62d6f82453709eda74fd1d047dae0a21a"
FLEET_REGISTRY_SHA="a364cad6e08662b4fb14051670ac9836ddad5a9cbc18917c068e0bf40f6005a3"
INPUTS={
 "native":("75935ce41f4ed5febc06f7e3e82f2140d57598abf60bcef55e84d641890bb260",
           "fae870128488f97bd02ba44cbe7ca1a81e3c686345acdcd80a23a9c703515c90"),
 "fleet":("6d0df277a72b996c33fc9809eec5b4eed424aed980335a3e27de9ccae51db3c8",
          "9c90c3ec044c97f68e49fa935a7be59c6b777fba53fc039c8bbb68e61508cc99"),
 "collector":("4650db702b13e7ee67781b5d16b03dec1f259e251a39c6a8856f00ff4cb47725",
              "68431813804639a011b3d533816dc3c17bfe14da721d2b917b7d02f4d4cee977")}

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
    assert len(b["additional_exact_tests"])==dict(native=185,collector=317,fleet=64)[k]
    assert len(b["source_hashes"])==dict(native=329,collector=145,fleet=702)[k]
    for key,v in b["additional_exact_tests"].items():
        assert "test "+key+" ... ok" in v.splitlines() and "1 passed; 0 failed; 0 ignored" in v
    if k=="fleet":
        assert b["native_registry_test_prerequisite"]==ref(kit/"native-registry-tests.json",FLEET_REGISTRY_SHA)
    old["compare_compiled"](k,old["donor"](k)[0],b,prior(k))
    return b,dict(acceptance=ref(kit/"accepted-build.json",a),drain=ref(kit/"verified-drain.json",d))

def translated(before):
    assert ACTOR not in before and ALIAS not in before
    if REG not in before:return before.copy()
    assert before[REG]==old["aliases"]()[REG]["compiled_sha256"]
    return {**before,REG:REG_SHA,ACTOR:ACTOR_SHA}

def compare_compiled(k,donor,result,revision):
    assert k in ("native","fleet")
    assert result["source_revision"]==revision==BUILD and donor["source_revision"]==prior(k)
    assert result["source_hashes"]==translated(donor["source_hashes"])
    expected={key:translated(values) for key,values in donor[leaves(k)].items()}
    assert expected==result[leaves(k)]
    assert set().union(*expected.values())==set(result["source_hashes"])
    assert all(m.items()<=result["source_hashes"].items() for m in expected.values())
    assert ACTOR in expected["libhorizon_singleton211_launch.d"]
    assert len(result["source_hashes"])==dict(native=330,fleet=703)[k]

def review(online=False):
    assert __debug__ and git(TREE,"rev-parse","HEAD").decode().strip()==BUILD
    assert not git(TREE,"status","--porcelain")
    assert git(TREE,"show","-s","--format=%P",BUILD).decode().strip()==old["BUILD"]
    assert git(TREE,"show","-s","--format=%P",RESTORED).decode().strip()==BUILD
    previous=pinned(OLD/"joint-review.json","f98d582d6bad63e191c564cdc1fdd9e4830eb13299fbaae36c2a811b13773404")
    assert previous==old["review"](False)
    aliases=previous["aliases"]
    assert set(git(TREE,"diff","--name-only",old["BUILD"],BUILD).decode().splitlines())=={REG,ACTOR}
    assert set(git(TREE,"diff","--name-only",BUILD,RESTORED).decode().splitlines())==set(aliases)|{ALIAS,LEDGER}
    assert set(git(TREE,"diff","--name-only",old["RESTORED"],RESTORED).decode().splitlines())=={ACTOR,ALIAS,LEDGER}
    ledger=git(TREE,"show",RESTORED+":"+LEDGER);assert sha(ledger)==LEDGER_SHA
    change=json.loads(ledger)
    assert change["private"]==BUILD and change["native_selector"]==TEST
    assert change["actor"]==dict(source=ACTOR,sha256=ACTOR_SHA)
    assert change["previous_release"]==RELEASE_SHA and change["previous_private"]==old["BUILD"]
    assert change["previous_restored"]==old["RESTORED"]
    assert change["prior_acceptances"]=={k:INPUTS[k][0] for k in ("native","fleet")}
    assert change["canonical"]=={REG:dict(canonical_sha256=aliases[REG]["original_sha256"],compiled=ALIAS,
        previous_copy=aliases[REG]["compiled_copy"],previous_sha256=aliases[REG]["compiled_sha256"],sha256=REG_SHA)}
    rows={};history={};counts={};selections={"native":[dict(name=TEST,ignored=False)],"fleet":[]}
    for k in INPUTS:
        b,history[k]=donor(k)
        assert all(rows.setdefault(name,h)==h for name,h in b["source_hashes"].items())
        if k=="collector":
            assert translated(b["source_hashes"])==b["source_hashes"]
            continue
        dep={name:translated(m) for name,m in b[leaves(k)].items()}
        compare_compiled(k,b,dict(source_revision=BUILD,source_hashes=translated(b["source_hashes"]),per_depfile_source_hashes=dep),BUILD)
        counts[k]={name:len(m) for name,m in dep.items()}
    assert len(rows)==863 and blobs(TREE,old["BUILD"],rows)==rows
    new=translated(rows)
    assert len(new)==864 and blobs(TREE,BUILD,new,True)==new
    published={key:h for key,h in rows.items() if key not in aliases}
    for key,d in aliases.items():
        assert d["compiled_sha256"]==rows[key]
        published[key]=d["original_sha256"]
        for label in ("compiled","donor"):
            h=d[label+"_sha256"];assert published.setdefault(d[label+"_copy"],h)==h
    prior_files=git(TREE,"diff","--name-only",old["BASELINE"],old["RESTORED"]).decode().splitlines()
    for key,h in blobs(TREE,old["RESTORED"],prior_files).items():assert published.setdefault(key,h)==h
    assert len(published)==890 and blobs(TREE,old["RESTORED"],published)==published
    published.update({ALIAS:REG_SHA,ACTOR:ACTOR_SHA,LEDGER:LEDGER_SHA})
    assert len(published)==893 and blobs(TREE,RESTORED,published)==published
    release=pinned(RELEASE,RELEASE_SHA)
    assert release["build"]==history["native"]["acceptance"] and release["source_revision"]==prior("native")
    assert not release["producer_admitted"] and not release["publication_authorized"]
    registry=pinned(kit_for("fleet")/"native-registry-tests.json",FLEET_REGISTRY_SHA)
    assert len(set(registry["selectors"]))==146 and registry["native_acceptance"]==release["build"]
    if online:
        assert os.geteuid()==0
        tip=git(TREE,"rev-parse","origin/account-updates^{commit}").decode().strip()
        remote=subprocess.check_output(["/usr/sbin/runuser","-u","ubuntu","--","/usr/bin/git","--no-replace-objects","-C",
          "/home/ubuntu/workspace/jetstreamer","ls-remote","origin","refs/heads/account-updates"],timeout=45)
        assert remote==f"{tip}\trefs/heads/account-updates\n".encode()
        for parent in (old["RESTORED"],RESTORED):
            git(TREE,"merge-base","--is-ancestor",parent,tip)
        assert blobs(TREE,tip,published)==published
        assert not git(OP_TREE,"status","--porcelain")
        operators=git(OP_TREE,"ls-files","--",KITS).decode().splitlines()
        assert operators and blobs(OP_TREE,tip,operators,True)==blobs(OP_TREE,"HEAD",operators)
    return dict(schema="foundation-230-99698428-after212-build-scope-v1",build=BUILD,restored=RESTORED,
        history=dict(donors={k:history[k] for k in selections},collector=history["collector"]),
        coverage=counts,selectors=selections,release=ref(RELEASE,RELEASE_SHA),aliases=aliases,relocation=change,
        published_paths=len(published),predecessor_inputs=len(rows),active_inputs=len(new),publication_authorized=False)
