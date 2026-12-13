"""E253 overlay and helper provenance. Inspection of named controls only."""
from pathlib import Path
import hashlib,json,os,re,subprocess
W=Path("/home/ubuntu/.jetstreamer-private")
V=Path("/var/lib/jetstreamer")
A=W/"queue-audit-20261210.vrXfEf6g"
OLD=A/"264-114149276-memory-controls-v1015-dec12-v1/controls"
BASE=A/"253-delivery-v1017-dec12-v1"
OLD_TREE=W/"foundation264-memory-v1014-private-dec12"
TREE=W/"foundation253-delivery-v1017-private-dec12"
ACCESS_TREE=W/"foundation253-access-v1017-dec12"
OP_TREE=W/"foundation253-kits-v1017-dec12"
BUILD="07acf786e60b46e32edc11dde81a2fd270dcbd55"
RESTORED="555d1b661570cb773ce16be5d45c8c95a5d638ee"
BASELINE="b4467093c57658c091b2446714f864e56b0a7cdf"
PRIOR="5a69ae127541567f81aa8a94d69ead1d8c061b3b"
ACCESS="c796cf62ebce5b84519b6a598e8785d14d1bf57c"
OLD_READ="0b621998bc359a3c3264c3e321c7efafd0741675"
STEM="horizon253-delivery-controls-v1017-dec12-v1"
ORIGINAL="horizon264-114149276-memory-controls-v1015-dec12-v1"
HELPER=V/"horizon253-write-helper-build-v1017-dec12-v1"
ACCOUNT=V/"horizon253-r2-write-preflight-dec12-v1"
ACCESS_MANIFEST="tools/epoch253-r2-write-preflight/qualification.json"
PREPARATION=V/"horizon253-current-reader-preparation-v1"
KITS="scripts/horizon_foundation_delivery247_20261124/epoch253_delivery_controls"
SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch253_delivery"
MOD="tools/singleton211-launch/src/native262/foundation_roster.rs"
ROUTE=MOD[:-3]+"/publication253.rs"
ALIAS=MOD[:-3]+"_delivery253.rs"
PROJECT="2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"
RELEASE=V/(ORIGINAL+"-native/native-roster-release.json")
RELEASE_SHA="9fb8fd767d0a539dfdae700b62b121e7762bc5cf47bef1bd8f098da8c269e1bf"
PRIOR_RECIPE=V/"horizon227-98241655-retained-linked-controls-v1/recipe.json"
RECIPE_SHA="cfeb1e9406283fd5c1c649fe13ec6fae784b87742d0706fc5286a1bdd58946cb"
UPLOADER=V/"horizon296-publication-linked-build-v3/output/build.json"
UPLOADER_SHA="d354ab162a1527545b5f3f5a81e8b68b2a11d625c46e1226708d493224c9f9ed"
INPUTS={
 "native":("10fbd8fa89457964fbee9fc4a1da6c161f12f69c6084ca2b3e5b16d829acd6e8",
           "60c99594de982acbd5cda69b7727a2d41f12d25049aade873ed0f2d80b837b92"),
 "fleet":("2e16872c9d61ab03039d3882932c1c1ba0a6c6772632444a1892850bdbddf7bb",
          "920cddd922e3c0182aa43d452184b6fb221078fd607c5e0b98be44b2a88fd562")}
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
def donor(k):
    kit=V/(ORIGINAL+"-"+k)
    a,d=INPUTS[k]; paths=dict(acceptance=ref(kit/"accepted-build.json",a),drain=ref(kit/"verified-drain.json",d))
    b=pinned(kit/"accepted-build.json",a); r=pinned(kit/"verified-drain.json",d)
    assert r["unit"]=="qa-foundation-"+kit.name.removeprefix("horizon")+".service"
    assert r["physically_drained"] is True and r["pid1_success"]==b["pid1_success"] and b["pid1_success"]
    assert r["invocation_id"]==b["invocation_id"] and r["launch"]==b["launch"] and r["build"]==b["native_build"]
    assert b["source_revision"]==PRIOR and b["tests_passed"] is True and b["publication_authorized"] is False
    assert len(b["additional_exact_tests"])=={"native":166,"fleet":62}[k]
    assert len(b["source_hashes"])=={"native":323,"fleet":696}[k]
    return b,paths
def translated(old):
    result=old.copy()
    if MOD in old:
        assert old[MOD]=="0ea2dff96752cf3070615014529333561593a52d8a51cb047312decfd2143820" and ROUTE not in old
        result[MOD]="ada0ecb93416982c02cf942e5f3ec1697c8539b24375992121af0c9898f3c478"
        result[ROUTE]="f7d88144d7677f426c47c8045b407745014b998fb0e0cbeec533c60ad3be37e1"
    return result
def compare_compiled(k,donor,result,revision):
    assert revision==BUILD==result["source_revision"]
    assert translated(donor["source_hashes"])==result["source_hashes"]
    expected={name:translated(m) for name,m in donor["per_depfile_source_hashes"].items()}
    assert expected==result["per_depfile_source_hashes"],k
    assert set().union(*(set(m) for m in expected.values()))==set(result["source_hashes"])
    assert all(all(result["source_hashes"][p]==h for p,h in m.items()) for m in expected.values())
def helper():
    q=pinned(ACCESS_TREE/ACCESS_MANIFEST,"00fdce1bb4114e1aa727d6a26fbb964466317ec5ea648f92d3b9b1f42a5fa7a3")
    assert len(q["source_hashes"])==3 and len(q["tests"])==len(set(q["tests"]))==14
    assert q["source_hashes"]==blobs(ACCESS_TREE,ACCESS,q["source_hashes"],True)
    return q
def review(online=False):
    assert __debug__
    for tree,revision in ((TREE,BUILD),(ACCESS_TREE,ACCESS)):
        assert git(tree,"rev-parse","HEAD").decode().strip()==revision
        assert not git(tree,"status","--porcelain")
    assert git(TREE,"rev-parse",BUILD+"^").decode().strip()==BASELINE
    assert git(TREE,"rev-parse",RESTORED+"^").decode().strip()==BUILD
    a=json.loads((TREE/SOURCE/"aliases.json").read_bytes())
    assert a["donor"]==PRIOR and a["baseline"]==BASELINE and a["source"]==ROUTE
    aliases=a["canonical"]
    assert len(aliases)==5 and set(git(TREE,"diff","--name-only",BUILD,RESTORED).decode().splitlines())==set(aliases)
    assert set(git(TREE,"diff","--name-only",BASELINE,RESTORED).decode().splitlines())=={ROUTE,ALIAS,*[SOURCE+"/"+n for n in ("aliases.json","selectors.json","submit.py","test_transport.py")]}
    old={};history={};counts={}
    for role in INPUTS:
        d,history[role]=donor(role)
        assert not set(k for k in old.keys()&d["source_hashes"].keys() if old[k]!=d["source_hashes"][k])
        old.update(d["source_hashes"])
        counts[role]={k:len(translated(m)) for k,m in d["per_depfile_source_hashes"].items()}
    assert len(old)==726 and blobs(TREE,PRIOR,old)==old
    new=translated(old)
    assert blobs(TREE,BUILD,new,True)==new
    published={k:v for k,v in old.items() if k not in aliases}
    for p,row in aliases.items():
        assert old[p]==row["accepted_sha256"] and new[p]==row["compiled_sha256"]
        published[p]=row["canonical_sha256"]
        for prefix in ("accepted","compiled"):
            name=row[prefix+"_copy"]; h=row[prefix+"_sha256"]
            assert published.setdefault(name,h)==h
    published[ROUTE]=new[ROUTE]
    assert blobs(TREE,RESTORED,published)==published
    static=pinned(PREPARATION/"deployment-seal-receipt.json","fe5cf0ecb055b84ff01fe7c64a3efd965af07befc6acf97f7597323410425449")
    assert len(static["members"])==17 and static["destination"]==str(PREPARATION)
    for m in static["members"]:read(PREPARATION/m["name"],m["sha256"])
    release=pinned(RELEASE,RELEASE_SHA)
    assert release["source_revision"]==PRIOR and release["build"]==history["native"]["acceptance"]
    helper()
    tip=None
    if online:
        assert os.geteuid()==0
        tip=git(TREE,"rev-parse","origin/account-updates^{commit}").decode().strip()
        current=subprocess.check_output(["/usr/sbin/runuser","-u","ubuntu","--","/usr/bin/git","--no-replace-objects","-C","/home/ubuntu/workspace/jetstreamer","ls-remote","origin","refs/heads/account-updates"],timeout=45)
        assert current==f"{tip}\trefs/heads/account-updates\n".encode()
        for rev in (RESTORED,ACCESS,OLD_READ):git(TREE,"merge-base","--is-ancestor",rev,tip)
        assert blobs(TREE,tip,published)==published
        for rev,path in ((RESTORED,SOURCE),(ACCESS,str(Path(ACCESS_MANIFEST).parent))):
            assert not git(TREE,"diff","--name-only","--no-renames",rev,tip,"--",path)
        compiled=pinned(V/"horizon296-current-reader-build-v1/output/build.json","54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff")["compiled_sources"]
        assert len(compiled)==77 and not git(TREE,"diff","--name-only","--no-renames",OLD_READ,tip,"--",*compiled)
        paths=re.findall(r'"([^"]+)"',(TREE/ROUTE).read_text().split("const PUBLISHED_READER_PATHS:")[1].split("];")[0])
        assert len(paths)==28 and not git(TREE,"diff","--name-only","--no-renames",OLD_READ,tip,"--",*paths)
        assert not git(OP_TREE,"status","--porcelain")
        operators=git(OP_TREE,"ls-files","--",KITS).decode().splitlines()
        assert operators and blobs(OP_TREE,tip,operators,True)==blobs(OP_TREE,"HEAD",operators)
    return dict(schema="foundation-epoch253-current-build-scope-v1",build=BUILD,restored=RESTORED,helper=ACCESS,
        history=dict(donors=history),coverage=counts,published_paths=len(published),predecessor_inputs=726,
        active_inputs=len(new),selectors=json.loads((TREE/SOURCE/"selectors.json").read_bytes()),
        release=ref(RELEASE,RELEASE_SHA),aliases=aliases,publication_authorized=False)
