"""Render E266 replay and E264 dispatch controls from the E230 pair and E212 collector."""
from pathlib import Path
import argparse, ast, copy, json, os, re, runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"review.py"))
for k in ("sha","read","pinned","donor","review","git","blobs","ref","encode","translated",
          "V","W","BASE","OLD","STEM","BUILD","TREE","RESTORED","RELEASE","RELEASE_SHA","PROJECT",
          "E253","SOURCE","kit_for","prior","leaves","FLEET_REGISTRY_SHA"):
    globals()[k]=R[k]
OLD_TREE=R["old"]["TREE"]
V3_TREE=R["old"]["old"]["TREE"]
DIGESTS={
 "native":("add9719203e26b500d77eebb5203ea494d71086000706ccf6b25eba0f0631459",
           "8d6a1e3d260030649ddb2aeea0d5617c058d8c5f07080272e850c17b2a7339f7",
           "fbfd6ec8da6574d8985fd2fa219e99ceb0540dc5db95248fc60a28fed2169bd2"),
 "collector":("af9242aafec98805b36b49293302690af9d1fcd3e513031e66db09b4ff5919bd",
             "a0054003bf335af8346dae9ec2ff0cdd13ba85a217b2cb58ee35cf0de3d5f8c6",
             "9ed174bb91bea151734c81fbbc6b34674de36a8b815996190afdffb0b46c4fa9"),
 "fleet":("d3cbba2b18592ddf1edab85000f4a6e6cfe581e08a26609bc33650b59fad949f",
          "f56ae306519856c120b4841d368f6b446d476c32ad9f74b45a9aedb4acea7bd9",
          "f0931f4f57047dd060399baefb969e65aaa27ae591108796a19b54e0dc2433e6")}
ROOTS=["tools/horizon257-source-profile","tools/singleton211-launch","jetstreamer-r2/src",
       "jetstreamer-horizon-observe/src","scripts/horizon_foundation_delivery247_20261124",
       "tools/horizon266-overlap-compare"]
def once(s,a,b,n=1):
    assert s.count(a)==n,(a[:100],s.count(a),n)
    return s.replace(a,b)
def role_info(role):
    kit=V/(STEM+"-"+role)
    return dict(kit=str(kit),unit="qa-foundation-"+kit.name.removeprefix("horizon")+".service",
        worktree=str(TREE),source_revision=BUILD,published_revision=RESTORED,
        admission_release=ref(RELEASE,RELEASE_SHA),maximum_seconds=240 if role=="fleet" else 180,
        physical_cpus=[8,9,10,11],excluded_siblings=[72,73,74,75],memory_bytes=6<<30,persistent_bytes=128<<20)
def admit(k):
    assert k in DIGESTS
    template="native" if k=="collector" else k
    src=kit_for(template)
    source=read(src/"admit.py",DIGESTS[template][0]).decode()
    new=role_info(k)
    for a,b,n in ((src.name,Path(new["kit"]).name,1),
        ("qa-foundation-"+src.name.removeprefix("horizon")+".service",new["unit"],1),
        (str(R["old"]["RELEASE"]),str(RELEASE),1),
        (R["old"]["RELEASE_SHA"],RELEASE_SHA,1),
        ("230-99698428-after212-v1019-"+template+"-compile-","266-115167580-v1020-"+k+"-compile-",1)):
        source=once(source,a,b,n)
    assert 'MemoryMax=6G' in source and 'MemorySwapMax=0' in source and 'PrivateNetwork=yes' in source
    assert 'DURATION='+str(new["maximum_seconds"]) in source and "DISK=128<<20" in source
    assert 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8' in source
    assert PROJECT in source and "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)" in source
    ast.parse(source)
    return source.encode()
def exact_tests(s):
    return {a.slice.value for a in ast.walk(ast.parse(s)) if isinstance(a,ast.Subscript)
        and isinstance(a.value,ast.Name) and a.value.id=="additional_tests" and isinstance(a.slice,ast.Constant)}

def augment(s,k,desc,mapping,accepted,new):
    collector=k=="collector"
    indent="    " if collector else ""
    def coverage(keys):
        values=repr(sorted(keys))
        root="CHECKOUT" if collector else "tree"
        return ("assert set(sources) <= set("+values+")\n"+indent+"for coverage_name in "+values+
            ":\n"+indent+'    sources[coverage_name]=ref('+root+'/coverage_name)["sha256"]\n')
    key="source_paths" if collector else "sources"
    s=once(s,coverage(desc[key]),coverage(mapping))
    dep=next(line for line in s.splitlines() if line.startswith(indent+"expected_joint="))
    names=accepted[leaves(k)]
    assert ast.literal_eval(dep.split("=",1)[1])=={name:sorted(m) for name,m in names.items()}
    after={name:sorted(translated(m)) for name,m in names.items()}
    s=once(s,dep,indent+"expected_joint="+repr(after))
    extra=""
    for test in new:
        name=test["name"]
        args=["--exact",name,"--test-threads=1"]+(["--ignored"] if test["ignored"] else [])
        if collector:
            extra+="    output=command([str(harness)]+"+repr(args)+",env).stdout\n    full_results.append(output)\n"
        else:
            extra+="output=run(tests,*"+repr(args)+")\n"
        extra+=indent+"assert "+repr("test "+name+" ... ok")+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output\n"
        extra+=indent+"additional_tests["+repr(name)+"]=output\n"
    marker="\n"+indent+"compiled={}"
    return once(s,marker,"\n"+extra+marker)
def control(k,row,new):
    collector=k=="collector"
    assert k in DIGESTS
    checkout=V3_TREE if collector else OLD_TREE
    kit=kit_for(k)
    origin=read(kit/"build.py",DIGESTS[k][1]).decode()
    desc=pinned(kit/"sources.json",DIGESTS[k][2])
    accepted,history=donor(k)
    previous=pinned(Path(history["drain"]["path"]),history["drain"]["sha256"])
    revkey="revision" if collector else "source_revision"
    srckey="source_paths" if collector else "sources"
    assert accepted["source_revision"]==desc[revkey]==prior(k)
    if not collector:assert accepted["inputs"]==ref(kit/"sources.json",DIGESTS[k][2])
    assert (len(desc["commands"]),len(desc["dependency_hashes"]))==((5,56) if collector else (3,34))
    paths=set(desc[srckey])|set(git(TREE,"ls-files","--",*ROOTS).decode().splitlines())
    mapping=blobs(TREE,BUILD,paths,True)
    assert translated(accepted["source_hashes"]).items()<=mapping.items()
    s=origin
    for a,b in ((previous["unit"],row["unit"]),(str(kit),row["kit"]),
            (str(checkout),row["worktree"]),(prior(k),BUILD)):
        s=once(s,a,b)
    if collector:s=once(s,"{20,21,22,23}","{8,9,10,11}")
    s=augment(s,k,desc,mapping,accepted,new)
    extra={t["name"] for t in new}
    assert len(extra)==len(new) and exact_tests(s)==exact_tests(origin)|extra
    assert not extra&set(accepted["additional_exact_tests"])
    assert row["unit"] in s and row["kit"] in s and row["worktree"] in s and BUILD in s
    assert "{8,9,10,11}" in s and "memory.swap.max" in s
    spec=copy.deepcopy(desc)
    spec[revkey]=BUILD
    spec[srckey]=mapping
    spec["commands"]=[[v.replace(str(checkout),str(TREE)) for v in command] for command in desc["commands"]]
    assert all(spec[name]==desc[name] for name in spec if name not in (srckey,revkey,"commands"))
    return s.encode(),spec
def plans():
    checks=review(False);rows={};payload={}
    for role in ("native","collector","fleet"):
        row=role_info(role)
        tests=checks["selectors"][role]
        actor,spec=control(role,row,tests)
        row["donor_acceptance"]=checks["history"]["donors"][role]["acceptance"]
        bundle={"admit.py":admit(role),"build.py":actor,"sources.json":encode(spec),
                "account_controller.py":read(kit_for(role)/"account_controller.py",PROJECT)}
        plan=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=row["kit"],members=[
           dict(name=name,mode=0o444,sha256=sha(body),source=str(BASE/role/name)) for name,body in bundle.items()])
        bundle["deployment-plan.json"]=encode(plan)
        row.update(additional_tests=tests,plan=ref(BASE/role/"deployment-plan.json",sha(bundle["deployment-plan.json"])),
           descriptor=dict(sources=len(spec["source_paths" if role=="collector" else "sources"]),vectors=len(spec["commands"]),dependencies=len(spec["dependency_hashes"])))
        payload[role]=bundle
        rows[role]=row
    return rows,payload,checks

def gate(approved,contract):
    return f"""BUILD_REV={BUILD!r}
PUBLISHED_REV={RESTORED!r}
BUILD_TREE=Path({str(TREE)!r})
APPROVED={approved!r}
CONTRACT={contract!r}
REVIEWER=Path({str(HERE/'review.py')!r})
REVIEWER_SHA={sha((HERE/'review.py').read_bytes())!r}
def current_sources():
 assert __debug__ and os.geteuid()==0
 for path,h in [(BASE/'prepared-kits.json',APPROVED),(BASE/'joint-review.json',CONTRACT)]:
  st=path.lstat()
  assert path.resolve(strict=True)==path and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
  assert hashlib.sha256(path.read_bytes()).hexdigest()==h
 assert hashlib.sha256(REVIEWER.read_bytes()).hexdigest()==REVIEWER_SHA
 module=runpy.run_path(str(REVIEWER))
 expected=json.loads((BASE/'joint-review.json').read_bytes())
 assert module['review'](online=True)==expected
 return dict(request=expected,compare_compiled=module['compare_compiled'])

"""
def ops(approved,contract):
    preamble=gate(approved,contract)
    seal=read(OLD/"seal-kits.py","3a5da162eab60b54cb06a24e0afbffb60cb6e26c72dcc624f69a0bc7ae839684").decode()
    pair=read(OLD/"qualify.py","c231a4391d5e7c964046bcc5e1a300144e02536c2a71ecd6eea671ad587630a6").decode()
    seal=seal[:seal.index("BUILD_REV=")]+preamble+seal[seal.index("def ref("):]
    pair=pair[:pair.index("BUILD_REV=")]+preamble+pair[pair.index("def strings("):]
    seal=once(seal,str(OLD),str(BASE))
    seal=once(seal,"E230 dispatch native and fleet kits","E266 native, collector and fleet kits")
    seal=once(seal,"416f7f57ce1b8d31684ea6b20ac74c90803026c46265fef55d6440c465de9ada",approved)
    seal=once(seal,"{'native','fleet'}","{'native','collector','fleet'}")
    previous=R["old"]
    seal=once(seal,repr(ref(previous["RELEASE"],previous["RELEASE_SHA"])),repr(ref(RELEASE,RELEASE_SHA)))
    pair=once(pair,str(OLD),str(BASE))
    pair=once(pair,"{'native','fleet'}","{'native','collector','fleet'}")
    pair=once(pair,"['native','fleet']","['native','collector','fleet']")
    pair=once(pair,"horizon212-91685157-retained-disk-dec12-v1","horizon266-115167580-retained-disk-dec12-v1")
    pair=once(pair,"489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40","b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381")
    pair=once(pair,"13de8a6e226fd44e356589c4880050cebc51ea7a0e12f04db371ad659edcb27d","42280f32ef4ff3272237abcad0b074f69cb1685c8b0312e08f4246613fd3cf48")
    pair=once(pair,str(previous["kit_for"]("fleet")/"native-registry-tests.json"),str(kit_for("fleet")/"native-registry-tests.json"))
    pair=once(pair,previous["FLEET_REGISTRY_SHA"],FLEET_REGISTRY_SHA)
    pair=once(pair,"len(old_registry['selectors'])==146 and len(selectors)==147==146+len(prepared['native']['additional_tests'])",
        "len(old_registry['selectors'])==147 and len(selectors)==158==147+len(prepared['native']['additional_tests'])")
    scripts={"seal-kits.py":seal,"qualify.py":pair}
    for name,script in scripts.items():
        ast.parse(script)
        assert "20-23" not in script and "20,21,22,23" not in script and "source/proof.py" not in script
    return {k:v.encode() for k,v in scripts.items()}
def generated(online=False):
    rows,payload,contract=plans()
    if online:assert review(True)==contract
    values={"prepared-kits.json":encode(rows),"joint-review.json":encode(contract)}
    definitions=ops(sha(values["prepared-kits.json"]),sha(values["joint-review.json"]))
    values.update(definitions)
    values.update({role+"/"+name:body for role,files in payload.items() for name,body in files.items()})
    digest=sha(encode({n:sha(v) for n,v in values.items()}))
    return values,dict(aggregate_sha256=digest,prepared=sha(values["prepared-kits.json"]),
        joint_review=sha(values["joint-review.json"]),operators={n:sha(v) for n,v in definitions.items()},
        roles={n:r["descriptor"] for n,r in rows.items()},compiler_started=False,publication_authorized=False)
def store(values):
    assert __debug__ and os.geteuid()==0 and not os.path.lexists(BASE)
    assert BASE.parent==BASE.parent.resolve(strict=True)
    BASE.mkdir(mode=0o700)
    for name in ("native","collector","fleet"):(BASE/name).mkdir(mode=0o700)
    for name,body in values.items():
        path=BASE/name
        with path.open("xb") as f:
            os.fchmod(f.fileno(),0o400);f.write(body);f.flush();os.fsync(f.fileno())
        assert read(path,sha(body))==body
    for directory in (BASE/"native",BASE/"fleet",BASE,BASE.parent):
        fd=os.open(directory,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("review","prepare"))
    p.add_argument("aggregate_sha256",nargs="?")
    args=p.parse_args()
    assert __debug__ and (args.mode=="review")== (args.aggregate_sha256 is None)
    values,report=generated(args.mode=="prepare")
    if args.mode=="prepare":
        assert report["aggregate_sha256"]==args.aggregate_sha256
        store(values)
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
