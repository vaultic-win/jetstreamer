"""Render the E230 dispatch pair against the accepted E212 native and fleet kits."""
from pathlib import Path
import argparse, ast, copy, json, os, re, runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"review.py"))
for k in ("sha","read","pinned","donor","review","git","blobs","ref","encode","translated",
          "V","W","BASE","OLD","STEM","BUILD","TREE","RESTORED","RELEASE","RELEASE_SHA","PROJECT",
          "E253","SOURCE","kit_for","prior","leaves","FLEET_REGISTRY_SHA"):
    globals()[k]=R[k]
OLD_TREE=W/"foundation212-production-v1017-private-dec12"
DIGESTS={
 "native":("8ec30a5a0b02baa0e1e9568d77ce979076c5c62eb4c1da70a1356ea52f9700ed",
           "12381a2164868e8aca1bf8fda338fbc08c25606c7df14dc5604c26d47a3c80f0",
           "8fa0da6bdf3f74b9fcd754eaf6c848220cdba7d1a9ab8c421f26b1ca8446d79a"),
 "fleet":("382fa82541c4b1057570cb1a77d65ae3958bbb44c1a9a78c1453a61c5cda61ef",
          "bad67b82b4ba963b3917ad7c14a45c7804ab9a4e362c710991ad5c4911443806",
          "256e4393059f710905b55264b19ee62d2f349af7071c738c04e1757ec6ad1464")}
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
    template=k
    src=kit_for(template)
    source=read(src/"admit.py",DIGESTS[template][0]).decode()
    new=role_info(k)
    for a,b,n in ((src.name,Path(new["kit"]).name,1),
        ("qa-foundation-"+src.name.removeprefix("horizon")+".service",new["unit"],1),
        (str(R["old"]["RELEASE"]),str(RELEASE),1),
        (R["old"]["RELEASE_SHA"],RELEASE_SHA,1),
        ("212-91685157-v1018-"+template+"-compile-","230-99698428-after212-v1019-"+k+"-compile-",1),
        ("20-23","8-11",3),("{20,21,22,23}","{8,9,10,11}",1)):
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
    assert k in DIGESTS and not collector
    checkout=OLD_TREE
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
    if not collector:s=once(s,"{20,21,22,23}","{8,9,10,11}")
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
    for role in ("native","fleet"):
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
    seal=read(OLD/"seal-kits.py","01a392c3245fe531b932645181f18a45e3b5b155effe15b2969e6b33b996b87d").decode()
    pair=read(OLD/"qualify.py","8f5bc61d956dc772452d640e7ca8ec32e42cbc7b6a95f9f41a458351a0e16a09").decode()
    seal=seal[:seal.index("BUILD_REV=")]+preamble+seal[seal.index("def ref("):]
    pair=pair[:pair.index("BUILD_REV=")]+preamble+pair[pair.index("def strings("):]
    seal=once(seal,str(OLD),str(BASE))
    seal=once(seal,"E212 native, collector and fleet kits","E230 dispatch native and fleet kits")
    seal=once(seal,"add83b5abb012a8b6990fe4942b138a1b19f3614e3e08d86db84a3ed47c41fbc",approved)
    seal=once(seal,"{'native','collector','fleet'}","{'native','fleet'}")
    seal=once(seal,"{20,21,22,23}","{8,9,10,11}")
    previous=R["old"]
    seal=once(seal,repr(ref(previous["RELEASE"],previous["RELEASE_SHA"])),repr(ref(RELEASE,RELEASE_SHA)))
    pair=once(pair,str(OLD),str(BASE))
    pair=once(pair,"{'native','collector','fleet'}","{'native','fleet'}")
    pair=once(pair,"['native','collector','fleet']","['native','fleet']")
    pair=once(pair,"20-23","8-11")
    pair=once(pair,str(previous["kit_for"]("fleet")/"native-registry-tests.json"),str(kit_for("fleet")/"native-registry-tests.json"))
    pair=once(pair,previous["FLEET_REGISTRY_SHA"],FLEET_REGISTRY_SHA)
    pair=once(pair,"len(old_registry['selectors'])==143 and len(selectors)==146==143+len(prepared['native']['additional_tests'])",
        "len(old_registry['selectors'])==146 and len(selectors)==147==146+len(prepared['native']['additional_tests'])")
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
    for name in ("native","fleet"):(BASE/name).mkdir(mode=0o700)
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
