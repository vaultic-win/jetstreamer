"""Render E212 controls from the exact E253 native/fleet and V3 collector donors."""
from pathlib import Path
import argparse, ast, copy, json, os, re, runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"review.py"))
for k in ("sha","read","pinned","donor","review","git","blobs","ref","encode","translated",
          "V","W","BASE","OLD","STEM","BUILD","TREE","RESTORED","RELEASE","RELEASE_SHA","PROJECT",
          "E253","SOURCE","kit_for","prior","leaves","FLEET_REGISTRY_SHA"):
    globals()[k]=R[k]
OLD_TREE=W/"foundation253-delivery-v1017-private-dec12"
V3_TREE=W/"foundation-joint-264-229-v1012-dispatchfix-private-dec12"
DIGESTS={
 "native":("42d1a4e728f058a6fb63f8349dc6b899136511684ae7165f211deb1a52c72c20",
           "70e47a7ec13c013d2ba884f313b72defe6ef9a6369be213dcbeb79f5713f0cfb",
           "4dc3c271cdf36150d4f9ecb2e691a47f11f0af3c6655561f82ca2b8a222c1b80"),
 "collector":("7752a13d1f35009dcad4359b40fa09e5beedfa7937cdb452e8eba2cdd8d6a5f9",
           "6f7bc61326954bf7bad57b0c17cff9e42ac009f9e68d1d8a83f245f34b408c2d",
           "a20bbdc9cd440106677adb971e8305c286a9442831fd56a48a97f99b88f7e249"),
 "fleet":("b93664cacc20ffb03c2ccc779aee6b080f9d30a41f53ae832316551917711051",
          "56f063c99068ebdcf72697c98e53a4e6cd5de46b25d7304ee73f7781c1f82ac6",
          "98dff6f05e7802041e8045bc35c2e99f32ae2db6747366a9e9eb04943845edc4")}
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
        physical_cpus=[20,21,22,23],excluded_siblings=[84,85,86,87],memory_bytes=6<<30,persistent_bytes=128<<20)
def admit(k):
    # Use the current qualified E253 fitter for all three roles.
    template="native" if k=="collector" else k
    src=kit_for(template)
    source=read(src/"admit.py",DIGESTS[template][0]).decode()
    new=role_info(k)
    for a,b,n in ((src.name,Path(new["kit"]).name,1),
        ("qa-foundation-"+src.name.removeprefix("horizon")+".service",new["unit"],1),
        ("/var/lib/jetstreamer/horizon264-114149276-memory-controls-v1015-dec12-v1-native/native-roster-release.json",str(RELEASE),1),
        ("9fb8fd767d0a539dfdae700b62b121e7762bc5cf47bef1bd8f098da8c269e1bf",RELEASE_SHA,1),
        ("253-delivery-v1017-"+template+"-compile-","212-91685157-v1018-"+k+"-compile-",1),
        ("48-51","20-23",3),("{48,49,50,51}","{20,21,22,23}",1)):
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
    if not collector:s=once(s,"{48,49,50,51}","{20,21,22,23}")
    s=augment(s,k,desc,mapping,accepted,new)
    extra={t["name"] for t in new}
    assert len(extra)==len(new) and exact_tests(s)==exact_tests(origin)|extra
    assert not extra&set(accepted["additional_exact_tests"])
    assert row["unit"] in s and row["kit"] in s and row["worktree"] in s and BUILD in s
    assert "{20,21,22,23}" in s and "memory.swap.max" in s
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
                "account_controller.py":read(kit_for("native" if role=="collector" else role)/"account_controller.py",PROJECT)}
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
    seal=read(OLD/"seal-kits.py","61e82d6019d67fa3de1c2970d14b3aaf40b664df63fbfc9ec81992c81703c612").decode()
    pair=read(OLD/"qualify.py","5fe476c25292e043de8d1d0afcaf0d98b36629ac9c2784ff9a9c1f477d7715d5").decode()
    seal=seal[:seal.index("BUILD_REV=")]+preamble+seal[seal.index("def ref("):]
    pair=pair[:pair.index("BUILD_REV=")]+preamble+pair[pair.index("def strings("):]
    seal=once(seal,str(OLD),str(BASE))
    seal=once(seal,"E264 memory accounting native and fleet kits","E212 native, collector and fleet kits")
    seal=once(seal,"2b36e8ce9d6dc860108483350ef45ace8b4dd5d33373d7323d5fc8774f9c4910",approved)
    seal=once(seal,"{'native','fleet'}","{'native','collector','fleet'}")
    old_release=ref(V/"horizon230-99698428-dispatch-controls-v1014-dec12-v1-native/native-roster-release.json",
        "b0929a006186d21f04a33236848003228cc3f6670d441f093401f62d5e11f5c0")
    seal=once(seal,repr(old_release),repr(ref(RELEASE,RELEASE_SHA)))
    pair=once(pair,str(OLD),str(BASE))
    pair=once(pair,"assert set(prepared)=={'native','fleet'}",
        """assert set(prepared)=={'native','collector','fleet'}
 order=['native','collector','fleet']
 assert sys.argv[1:]==order[order.index(sys.argv[1]):order.index(sys.argv[1])+len(sys.argv)-1]
 runtime=Path('/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1')
 for directory in (runtime,runtime/'assets'):
  deployed=bound(ref(directory/'deployment-seal-receipt.json'))
  assert deployed['destination']==str(directory) and deployed['publication_authorized'] is False
  assert deployed['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
  for member in deployed['members']:
   assert ref(directory/member['name'])['sha256']==member['sha256']
 assert ref(runtime/'profile.json')['sha256']=='489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40'
 assert ref(runtime/'preflight.json')['sha256']=='13de8a6e226fd44e356589c4880050cebc51ea7a0e12f04db371ad659edcb27d'""")
    pair=once(pair,"  order=['native','fleet']\n","")
    pair=once(pair,"/var/lib/jetstreamer/horizon230-99698428-dispatch-controls-v1014-dec12-v1-fleet/native-registry-tests.json",
        str(kit_for("fleet")/"native-registry-tests.json"))
    pair=once(pair,"0e5f12f2d80798163bd7db136121defe2a410352400ceaa9db74d3ab42c628be",FLEET_REGISTRY_SHA)
    pair=once(pair,"len(old_registry['selectors'])==125 and len(selectors)==127==125+len(prepared['native']['additional_tests'])",
        "old_registry['native_acceptance']==prepared['native']['donor_acceptance'] and len(old_registry['selectors'])==143 and len(selectors)==146==143+len(prepared['native']['additional_tests'])")
    scripts={"seal-kits.py":seal,"qualify.py":pair}
    for name,script in scripts.items():
        ast.parse(script)
        assert "48-51" not in script and "48,49,50,51" not in script and "source/proof.py" not in script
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
    for directory in (BASE/"native",BASE/"collector",BASE/"fleet",BASE,BASE.parent):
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
