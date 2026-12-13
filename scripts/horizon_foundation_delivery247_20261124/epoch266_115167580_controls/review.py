"""Review the private E266 runtime, E264 dispatcher and all restored donor inputs."""
from pathlib import Path
import hashlib,json,os,runpy,subprocess

V=Path("/var/lib/jetstreamer")
W=Path("/home/ubuntu/.jetstreamer-private")
A=W/"queue-audit-20261210.vrXfEf6g"
D="scripts/horizon_foundation_delivery247_20261124"
P=W/"foundation230-after212-kits-v1019-dec12"/D/"epoch230_99698428_after212_controls/review.py"
assert __debug__ and P.resolve(strict=True)==P and P.lstat().st_uid==0 and P.lstat().st_nlink==1
assert hashlib.sha256(P.read_bytes()).hexdigest()=="4762ad61e0598798d687e27cbc350ad8613f1ab5d3c856e789e5672b20828ef0"
old=runpy.run_path(str(P))
for n in ("sha","read","pinned","git","blobs","ref","encode","leaves","PROJECT","E253"):
    globals()[n]=old[n]

SOURCE=D+"/epoch266_115167580_retained"
KITS=D+"/epoch266_115167580_controls"
OLD=old["BASE"]
BUILD="6b498d6dec992c7fe0cb22d18623f52b16ede9c9"
RESTORED="a18a2777f5e8502c8355e842f3967673a6979ab7"
SHARED="6ec447441da7b8a0d20d8ff641db7ce555ff25b3"
TREE=W/"foundation266-production-v1020-private-dec12"
OP_TREE=W/"foundation266-controls-v1020-dec12"
BASE=A/"266-115167580-controls-v1020-dec12-v1"
STEM="horizon"+BASE.name
X=old["old"]["X"]
C=old["old"]["C"]
F=old["old"]["F"]
REG=X+"/verification_handoff.rs"
ACTOR=D+"/epoch264_114149276_after212/dispatch.py"
REG_TEST="native262::foundation_roster::verification_handoff::tests::retained264_after212_dispatch_preserves_original_worker_and_collect"
ALIASES_SHA="393a84cd9cd7577f9496da14debb4a8ef39d99d6c6af1c4ea91566804e761dc7"
SELECTORS_SHA="fa6de4ad4bf3690d51d1e371f2c72d672e04bab6d366e0a878abdc686f52ff49"
RELEASE=V/(old["STEM"]+"-native/native-roster-release.json")
RELEASE_SHA="161eb81bcd79f631641cb71e43a0a2efd5795a31d007c90d78b8fa07fef358f8"
FLEET_REGISTRY_SHA="ffc6474477f862ea04990117a2df066a70666926646912f4b1677598109f7147"
INPUTS={
 "native":("468229e903fbd0c1f47ca147013be1cc78f8dfce04b176e0b6570299dd826db3",
           "f0fca7877cf8ec37ce9ca8a78043a2676b5724d12a3c20d50af5dd9ab063b637"),
 "collector":old["INPUTS"]["collector"],
 "fleet":("197ce60f582fa1f821dc58d8db69370c18ccfd33a5d9720fcb4f9b655963b922",
          "662a9daae0a53be21cc1d54cbdb329a2692fec5620be98392dc9874bbca353f2")}
def kit_for(k):return old["kit_for"](k) if k=="collector" else V/(old["STEM"]+"-"+k)
def prior(k):return old["prior"](k) if k=="collector" else old["BUILD"]
def donor(k):
    if k=="collector":return old["donor"](k)
    kit=kit_for(k);a,d=INPUTS[k]
    b=pinned(kit/"accepted-build.json",a);r=pinned(kit/"verified-drain.json",d)
    assert r["physically_drained"] is True and r["publication_authorized"] is False
    assert r["unit"]=="qa-foundation-"+kit.name.removeprefix("horizon")+".service"
    assert r["invocation_id"]==b["invocation_id"] and r["pid1_success"]==b["pid1_success"] and b["pid1_success"]
    assert r["launch"]==b["launch"] and r["build"]==b["native_build"]
    assert b["source_revision"]==prior(k) and b["tests_passed"] is True and b["publication_authorized"] is False
    assert len(b["additional_exact_tests"])==dict(native=186,fleet=64)[k]
    assert len(b["source_hashes"])==dict(native=330,fleet=703)[k]
    for key,v in b["additional_exact_tests"].items():
        assert "test "+key+" ... ok" in v.splitlines() and "1 passed; 0 failed; 0 ignored" in v
    if k=="fleet":
        assert b["native_registry_test_prerequisite"]==ref(kit/"native-registry-tests.json",FLEET_REGISTRY_SHA)
    old["compare_compiled"](k,old["donor"](k)[0],b,prior(k))
    return b,dict(acceptance=ref(kit/"accepted-build.json",a),drain=ref(kit/"verified-drain.json",d))

def locked(name,digest):
    path=SOURCE+"/"+name
    raw=git(TREE,"show",BUILD+":"+path)
    assert sha(raw)==digest and (TREE/path).read_bytes()==raw
    return json.loads(raw)

def aliases():
    ledger=locked("aliases.json",ALIASES_SHA)
    assert ledger["base_revision"]==SHARED and ledger["private_donor"]==old["BUILD"]
    assert ledger["controls230_release"]==RELEASE_SHA and ledger["controls230_restored"]==old["RESTORED"]
    assert ledger["controls212_release"]==old["RELEASE_SHA"] and ledger["controls212_private"]==old["old"]["BUILD"]
    rows=ledger["paths"]
    before=old["old"]["aliases"]()
    assert set(rows)==set(before) and len(set(row["compiled_copy"] for row in rows.values()))==len(rows)==8
    for name,row in rows.items():
        last=before[name]
        assert row["original_sha256"]==last["original_sha256"]
        inherited={last[k+"_copy"]:last[k+"_sha256"] for k in ("compiled","donor")}
        if name==REG:inherited[old["ALIAS"]]=old["REG_SHA"]
        assert row["retained"]==inherited
        assert row["donor_copy"]==(old["ALIAS"] if name==REG else last["compiled_copy"])
        assert row["donor_sha256"]==inherited[row["donor_copy"]]
        assert row["compiled_sha256"]!=row["donor_sha256"]
        assert row["compiled_copy"]==name[:-3]+("_retained264_after212_v1.rs" if name==REG else "_retained266_115167580.rs")
    return rows

def translated(before):
    out=before.copy()
    for key,row in aliases().items():
        assert row["compiled_copy"] not in before
        if key in before:
            assert before[key]==row["donor_sha256"],key
            out[key]=row["compiled_sha256"]
    extra=set()
    if REG in before:
        assert X+".rs" in before
        extra.update([ACTOR,SOURCE+"/verify_private.py",X+"/retained266_115167580.rs"])
    if C+"/hourly_retained230_next.rs" in before:
        extra.update([C+"/hourly266_115167580.rs",SOURCE+"/epoch-hashes.txt"])
    if extra or F in before:
        extra.update([SOURCE+"/contract.rs",SOURCE+"/production-contract.json"])
    assert not set(before).intersection(extra)
    if extra:out.update(blobs(TREE,BUILD,extra,True))
    return out

def compare_compiled(k,donor,result,revision):
    assert k in INPUTS and result["source_revision"]==revision==BUILD and donor["source_revision"]==prior(k)
    assert result["source_hashes"]==translated(donor["source_hashes"])
    expected={key:translated(values) for key,values in donor[leaves(k)].items()}
    assert expected==result[leaves(k)]
    assert set().union(*expected.values())==set(result["source_hashes"])
    assert all(m.items()<=result["source_hashes"].items() for m in expected.values())
    if k!="collector":
        library=expected["libhorizon_singleton211_launch.d"]
        assert {ACTOR,old["ACTOR"],SOURCE+"/verify_private.py",X+"/retained212_91685157.rs",
            X+"/publication253.rs",D+"/epoch264_114149276_startup3/verify_private.py"}<=set(library)
    assert len(result["source_hashes"])==dict(native=335,collector=149,fleet=708)[k]

def changes(b,a):
    return set(git(TREE,"diff","--no-renames","--name-only",b,a).decode().splitlines())

def review(online=False):
    assert __debug__ and git(TREE,"rev-parse","HEAD").decode().strip()==BUILD
    assert not git(TREE,"status","--porcelain")
    assert git(TREE,"show","-s","--format=%P",BUILD).decode().strip()==old["BUILD"]
    assert git(TREE,"show","-s","--format=%P",RESTORED).decode().strip()==BUILD
    git(TREE,"merge-base","--is-ancestor",old["RESTORED"],SHARED)
    previous=pinned(OLD/"joint-review.json","0a55dc489f6d32baf8a9a53f80bdd198c4698d70a6023014dc2e09ae62091554")
    assert previous==old["review"](False) and previous["published_paths"]==893
    rows=aliases()
    new_files=changes(old["BUILD"],BUILD)-set(rows)
    added=changes(old["RESTORED"],RESTORED)
    assert {ACTOR,ACTOR.replace("/dispatch.py","/test_dispatch.py"),X+"/retained266_115167580.rs",C+"/hourly266_115167580.rs"}=={k for k in new_files if not k.startswith(SOURCE+"/")}
    assert added==new_files|{row["compiled_copy"] for row in rows.values()}
    assert changes(BUILD,RESTORED)==set(rows)|{old["LEDGER"],old["ALIAS"]}|(added-new_files)
    assert all(x.startswith("A\t") for x in git(TREE,"diff","--no-renames","--name-status",old["RESTORED"],RESTORED).decode().splitlines())
    current={};history={};counts={};selections=locked("selectors.json",SELECTORS_SHA)
    assert {k:len(v) for k,v in selections.items()}==dict(native=11,collector=5,fleet=3)
    assert {k:sum(t["ignored"] for t in v) for k,v in selections.items()}==dict(native=2,collector=1,fleet=1)
    assert dict(name=REG_TEST,ignored=False) in selections["native"]
    for k in INPUTS:
        b,history[k]=donor(k)
        assert not set(b["additional_exact_tests"]).intersection(t["name"] for t in selections[k])
        assert all(current.setdefault(name,h)==h for name,h in b["source_hashes"].items())
        dep={name:translated(m) for name,m in b[leaves(k)].items()}
        compare_compiled(k,b,dict(source_revision=BUILD,source_hashes=translated(b["source_hashes"]),**{leaves(k):dep}),BUILD)
        counts[k]={name:len(m) for name,m in dep.items()}
    assert len(current)==864 and blobs(TREE,old["BUILD"],current)==current
    new=translated(current)
    assert len(new)==871 and blobs(TREE,BUILD,new,True)==new
    published={key:h for key,h in current.items() if key not in rows}
    for key,d in rows.items():
        assert current[key]==d["donor_sha256"] and new[key]==d["compiled_sha256"]
        published[key]=d["original_sha256"]
        for alias,h in d["retained"].items():assert published.setdefault(alias,h)==h
    prior_files=changes(old["old"]["BASELINE"],old["RESTORED"])
    for key,h in blobs(TREE,old["RESTORED"],prior_files).items():assert published.setdefault(key,h)==h
    assert len(published)==893
    for rev in (old["RESTORED"],SHARED,RESTORED):
        assert blobs(TREE,rev,published)==published
    for key,h in blobs(TREE,BUILD,new_files,True).items():assert key not in published;published[key]=h
    for key,row in rows.items():
        alias=row["compiled_copy"]
        assert alias not in published
        published[alias]=row["compiled_sha256"]
    assert blobs(TREE,RESTORED,published)==published
    release=pinned(RELEASE,RELEASE_SHA)
    assert release["build"]==history["native"]["acceptance"] and release["source_revision"]==prior("native")
    assert not release["producer_admitted"] and not release["publication_authorized"]
    registry=pinned(kit_for("fleet")/"native-registry-tests.json",FLEET_REGISTRY_SHA)
    assert len(set(registry["selectors"]))==147 and registry["native_acceptance"]==release["build"]
    if online:
        assert os.geteuid()==0
        tip=git(TREE,"rev-parse","origin/account-updates^{commit}").decode().strip()
        remote=subprocess.check_output(["/usr/sbin/runuser","-u","ubuntu","--","/usr/bin/git","--no-replace-objects","-C",
          "/home/ubuntu/workspace/jetstreamer","ls-remote","origin","refs/heads/account-updates"],timeout=45)
        assert remote==f"{tip}\trefs/heads/account-updates\n".encode()
        for parent in (SHARED,RESTORED):
            git(TREE,"merge-base","--is-ancestor",parent,tip)
        assert blobs(TREE,tip,published)==published
        assert not git(OP_TREE,"status","--porcelain")
        operators=git(OP_TREE,"ls-files","--",KITS).decode().splitlines()
        assert operators and blobs(OP_TREE,tip,operators,True)==blobs(OP_TREE,"HEAD",operators)
    return dict(schema="foundation-266-115167580-retained-build-scope-v1",build=BUILD,restored=RESTORED,
        history=dict(donors=history),coverage=counts,selectors=selections,release=ref(RELEASE,RELEASE_SHA),aliases=rows,
        published_paths=len(published),prior_paths=893,predecessor_inputs=len(current),active_inputs=len(new),publication_authorized=False)
