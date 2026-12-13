"""E212 production overlay. Inspect only named control records and Git inputs."""
from pathlib import Path
import hashlib,json,os,re,subprocess
W=Path("/home/ubuntu/.jetstreamer-private")
V=Path("/var/lib/jetstreamer")
A=W/"queue-audit-20261210.vrXfEf6g"
OLD=A/"264-114149276-memory-controls-v1015-dec12-v1/controls"
BASE=A/"212-91685157-controls-v1018-dec12-v1"
TREE=W/"foundation212-production-v1017-private-dec12"
OP_TREE=W/"foundation212-kits-v1018-dec12"
BUILD="ddefcbe91f9987f8fbe0a0a6ea7aa18786264712"
RESTORED="985ced9abacd882aa8fc4c256f1cefef150ba65a"
BASELINE="64b6d94f0b15373eed1b1920aa10c31605290aab"
DELIVERY="07acf786e60b46e32edc11dde81a2fd270dcbd55"
COLLECTOR="af822499d0b938a3631be6de889aa9202b0f2d95"
STEM="horizon212-91685157-controls-v1018-dec12-v1"
E253="horizon253-delivery-controls-v1017-dec12-v1"
V3="horizon-joint-264-229-v1012-dec12-v3-collector"
D="scripts/horizon_foundation_delivery247_20261124"
KITS=D+"/epoch212_91685157_controls"
SOURCE=D+"/epoch212_91685157_retained"
S=D+"/epoch212_91685157_source"
X="tools/singleton211-launch/src/native262/foundation_roster"
C="tools/horizon266-overlap-compare/src/terminal"
F="jetstreamer-r2/src/fleet/focused_foundation.rs"
ALIAS_SHA="8f3c603a2ec2e5b4f8018b71ed3ffd6a9b7c447307672021594a7f9f98326c45"
SELECT_SHA="0330753380037ace0c3af3b46bcbb4e89c4e1550a39173635212e4993a0c6158"
PROJECT="2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"
RELEASE=V/(E253+"-native/native-roster-release.json")
RELEASE_SHA="fe94056e8fc800869cbe84a0c8fea64aebd1bf8b55066179237f73c094cb43ca"
FLEET_REGISTRY_SHA="691f23da365c12df5478239249f1fa9ee744a17935e0bd02487f5732bafd02d3"
INPUTS={
 "native":("95490918cdd2fc6b94ac9e9db46def67815c0f2e67e38d467a1bc6c306b1dae7",
           "ad8c9b3beb033c1ed8ba964df494611cb0a814bfc9457cc0941b4a61b9112e78"),
 "collector":("1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33",
           "d8c4addff20c8b5ecaa12d08310fa4a67a34f5ea5c33bde2dbeb1c33371f642c"),
 "fleet":("1d32a67345e1214d2f2367e40a20964f44eda44e95fa183ea183f4ebaa7d8f3f",
          "79099b8c34c2b25e34ba4b1a54f53557afc5d83fa97b53a04ef75c9daf0dfee6")}
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(p,h):return dict(path=str(p),sha256=h)
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def read(p,h):
    p=Path(p); s=p.lstat()
    assert p.is_file() and p.resolve(strict=True)==p and s.st_nlink==1 and s.st_uid==0 and not s.st_mode&0o022 and s.st_size<=32<<20,p
    raw=p.read_bytes()
    assert sha(raw)==h and p.lstat().st_ino==s.st_ino,p
    return raw
def pinned(p,h):return json.loads(read(p,h))
def git(tree,*args,stdin=None):
    return subprocess.check_output(["/usr/bin/git","--no-replace-objects","-c","safe.directory="+str(tree),"-C",str(tree),*args],input=stdin,timeout=90)
def blobs(tree,revision,paths,checkout=False):
    items=sorted(paths)
    assert len(items)==len(set(items)) and all(not Path(p).is_absolute() and ".." not in Path(p).parts and "\n" not in p for p in items)
    data=git(tree,"cat-file","--batch",stdin="".join(f"{revision}:{name}\n" for name in items).encode())
    out={};pos=0
    for name in items:
        end=data.index(b"\n",pos);hdr=data[pos:end].split()
        assert len(hdr)==3 and hdr[1]==b"blob",name
        pos=end+1;size=int(hdr[-1]);body=data[pos:pos+size];pos+=size
        assert len(body)==size and data[pos:pos+1]==b"\n"
        pos+=1
        if checkout:
            path=tree/name
            assert path.resolve(strict=True)==path and path.is_file() and path.read_bytes()==body,name
        out[name]=sha(body)
    assert pos==len(data)
    return out

def kit_for(k):return V/(V3 if k=="collector" else E253+"-"+k)
def prior(k):return COLLECTOR if k=="collector" else DELIVERY
def leaves(k):return "compiled_depfiles" if k=="collector" else "per_depfile_source_hashes"
def donor(k):
    kit=kit_for(k)
    a,d=INPUTS[k]; paths=dict(acceptance=ref(kit/"accepted-build.json",a),drain=ref(kit/"verified-drain.json",d))
    b=pinned(kit/"accepted-build.json",a); r=pinned(kit/"verified-drain.json",d)
    assert r["unit"]=="qa-foundation-"+kit.name.removeprefix("horizon").removeprefix("-")+".service"
    assert r["physically_drained"] is True and r["pid1_success"]==b["pid1_success"] and b["pid1_success"]
    assert r["invocation_id"]==b["invocation_id"] and r["launch"]==b["launch"] and r["build"]==b["native_build"]
    assert b["source_revision"]==prior(k) and b["tests_passed"] is True and b["publication_authorized"] is False
    assert len(b["additional_exact_tests"])=={"native":182,"collector":308,"fleet":62}[k]
    assert len(b["source_hashes"])=={"native":324,"collector":139,"fleet":697}[k]
    for name,text in b["additional_exact_tests"].items():
        assert "test "+name+" ... ok" in text.splitlines() and "1 passed; 0 failed; 0 ignored" in text
    if k=="fleet":
        assert b["native_registry_test_prerequisite"]==ref(kit/"native-registry-tests.json",FLEET_REGISTRY_SHA)
    return b,paths

def aliases():
    a=pinned(TREE/SOURCE/"aliases.json",ALIAS_SHA)
    assert a["base_revision"]==BASELINE and a["collector_revision"]==COLLECTOR and a["delivery_revision"]==DELIVERY
    assert len(a["paths"])==8
    return a["paths"]

def translated(old):
    result=old.copy()
    for name,row in aliases().items():
        if name in old:
            assert old[name]==row["donor_sha256"],name
            result[name]=row["compiled_sha256"]
    files=set()
    if X+".rs" in old:
        files.update([X+"/retained212_91685157.rs",SOURCE+"/verify_private.py"])
    if X+".rs" in old or F in old:
        files.update([SOURCE+"/lineage.rs",SOURCE+"/verified_prefix.rs",S+"/source-prospect.json"])
    if C+"/hourly_retained230_next.rs" in old:
        files.update([C+"/hourly212_91685157.rs",SOURCE+"/verified_prefix.rs",S+"/source-prospect.json",
            S+"/finalized.bits",S+"/epoch-hashes.txt",D+"/epoch212_91677935_source/finalized.bits"])
    assert not files.intersection(old)
    if files:result.update(blobs(TREE,BUILD,files,True))
    return result

def compare_compiled(k,donor,result,revision):
    assert revision==BUILD==result["source_revision"]
    assert translated(donor["source_hashes"])==result["source_hashes"]
    expected={name:translated(m) for name,m in donor[leaves(k)].items()}
    assert expected==result[leaves(k)],k
    assert set().union(*(set(m) for m in expected.values()))==set(result["source_hashes"])
    assert all(all(result["source_hashes"][p]==h for p,h in m.items()) for m in expected.values())

def review(online=False):
    assert __debug__
    assert git(TREE,"rev-parse","HEAD").decode().strip()==BUILD and not git(TREE,"status","--porcelain")
    assert git(TREE,"rev-parse",BUILD+"^").decode().strip()==BASELINE
    assert git(TREE,"rev-parse",RESTORED+"^").decode().strip()==BUILD
    rows=aliases()
    assert set(git(TREE,"diff","--name-only",BUILD,RESTORED).decode().splitlines())==set(rows)
    changes=git(TREE,"diff","--name-status","--no-renames",BASELINE,RESTORED).decode().splitlines()
    assert len(changes)==24 and all(s.startswith("A\t") for s in changes)
    old={};history={};counts={}
    for role in INPUTS:
        d,history[role]=donor(role)
        scope=d["source_hashes"]
        assert blobs(TREE,prior(role),scope)==scope
        assert all(old.setdefault(name,h)==h for name,h in scope.items())
        projected={name:translated(m) for name,m in d[leaves(role)].items()}
        active=translated(scope)
        assert len(active)=={"native":329,"collector":145,"fleet":702}[role]
        compare_compiled(role,d,{"source_revision":BUILD,"source_hashes":active,leaves(role):projected},BUILD)
        counts[role]={name:len(paths) for name,paths in projected.items()}
    assert len(old)==854
    new=translated(old)
    assert len(new)==863 and blobs(TREE,BUILD,new,True)==new
    published={name:h for name,h in new.items() if name not in rows}
    for name,row in rows.items():
        assert old[name]==row["donor_sha256"] and new[name]==row["compiled_sha256"]
        published[name]=row["original_sha256"]
        for role in ("compiled","donor"):
            alias=row[role+"_copy"];digest=row[role+"_sha256"]
            assert alias!=name and published.setdefault(alias,digest)==digest
    for name,h in blobs(TREE,BUILD,[s.split("\t")[1] for s in changes],True).items():
        assert published.setdefault(name,h)==h
    assert blobs(TREE,RESTORED,published)==published
    release=pinned(RELEASE,RELEASE_SHA)
    assert release["source_revision"]==DELIVERY and release["build"]==history["native"]["acceptance"]
    selectors=pinned(TREE/SOURCE/"selectors.json",SELECT_SHA)
    assert {k:len(v) for k,v in selectors.items()}==dict(native=3,collector=9,fleet=2)
    assert {k:sum(t["ignored"] for t in v) for k,v in selectors.items()}==dict(native=1,collector=2,fleet=1)
    if online:
        assert os.geteuid()==0
        tip=git(TREE,"rev-parse","origin/account-updates^{commit}").decode().strip()
        current=subprocess.check_output(["/usr/sbin/runuser","-u","ubuntu","--","/usr/bin/git","--no-replace-objects","-C","/home/ubuntu/workspace/jetstreamer","ls-remote","origin","refs/heads/account-updates"],timeout=45)
        assert current==f"{tip}\trefs/heads/account-updates\n".encode()
        git(TREE,"merge-base","--is-ancestor",RESTORED,tip)
        assert blobs(TREE,tip,published)==published
        assert not git(OP_TREE,"status","--porcelain")
        operators=git(OP_TREE,"ls-files","--",KITS).decode().splitlines()
        assert operators and blobs(OP_TREE,tip,operators,True)==blobs(OP_TREE,"HEAD",operators)
    return dict(schema="foundation-epoch212-91685157-build-scope-v1",build=BUILD,restored=RESTORED,
        history=dict(donors=history),coverage=counts,published_paths=len(published),predecessor_inputs=len(old),
        active_inputs=len(new),selectors=selectors,release=ref(RELEASE,RELEASE_SHA),aliases=rows,publication_authorized=False)
