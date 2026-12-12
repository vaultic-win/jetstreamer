"""Render the three serial E253 compiler kits. No compiler or actor import."""
from pathlib import Path
import argparse, ast, copy, json, os, re, runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"review.py"))
for k in ("sha","read","pinned","donor","helper","review","git","blobs","ref","encode","translated",
          "V","BASE","OLD","STEM","ORIGINAL","OLD_TREE","PRIOR","BUILD","TREE","RESTORED","ACCESS",
          "ACCESS_TREE","ACCESS_MANIFEST","RELEASE","RELEASE_SHA","PROJECT","HELPER","ACCOUNT",
          "PRIOR_RECIPE","RECIPE_SHA","UPLOADER","UPLOADER_SHA","SOURCE"):
    globals()[k]=R[k]
PREVIOUS=pinned(OLD/"prepared-kits.json","2b36e8ce9d6dc860108483350ef45ace8b4dd5d33373d7323d5fc8774f9c4910")
DIGESTS={
 "native":("50216068a646cd201deed7ce7b7d6ed7ebbac879896f0c8e0585aff7b1826d33",
           "84b9d4d77e4998e6689ca5a53ee0602b34cfb12526af30841c7588df542f91c1",
           "ade86914c6c954b806de9eaeff3d1146ff366cfcb9b0853d072074f890d7c53b"),
 "fleet":("23be3baf100f39a4a33aa4c84aa7adec5f1c0558cb126990379fa5e1b0e715ff",
          "51c860dd13bd52fe2bea840eaf55129f6f2e033a21b933bb0424215113686157",
          "911e0cf57f720ff0616a9dc1be7fe9960260a2ae9c07b55c54ec38aa0709d654")}
ROOTS=["tools/horizon257-source-profile","tools/singleton211-launch","jetstreamer-r2/src",
       "jetstreamer-horizon-observe/src","scripts/horizon_foundation_delivery247_20261124"]
def once(s,a,b,n=1):
    assert s.count(a)==n,(a[:100],s.count(a),n)
    return s.replace(a,b)
def template(name):return (HERE/name).read_text()
def role_info(role):
    access=role=="helper"
    kit=HELPER if access else V/(STEM+"-"+role)
    return dict(kit=str(kit),unit="qa-foundation-"+kit.name.removeprefix("horizon")+".service",
        worktree=str(ACCESS_TREE if access else TREE),source_revision=ACCESS if access else BUILD,
        published_revision=ACCESS if access else RESTORED,admission_release=ref(RELEASE,RELEASE_SHA),
        maximum_seconds=240 if role=="fleet" else 180,physical_cpus=[48,49,50,51],
        excluded_siblings=[112,113,114,115],memory_bytes=6<<30,persistent_bytes=(512 if access else 128)<<20)
def admit(role):
    k="native" if role=="helper" else role
    source=read(OLD/k/"admit.py",DIGESTS[k][0]).decode()
    old=PREVIOUS[k]
    new=role_info(role)
    for a,b,n in ((Path(old["kit"]).name,Path(new["kit"]).name,1),(old["unit"],new["unit"],1),
        (old["admission_release"]["path"],str(RELEASE),1),(old["admission_release"]["sha256"],RELEASE_SHA,1),
        ("264-114149276-memory-v1015-"+k+"-compile-","253-delivery-v1017-"+role+"-compile-",1),
        ("20-23","48-51",3),("{20,21,22,23}","{48,49,50,51}",1)):
        source=once(source,a,b,n)
    if role=="helper":source=once(source,"DISK=128<<20","DISK=512<<20")
    assert 'MemoryMax=6G' in source and 'MemorySwapMax=0' in source and 'PrivateNetwork=yes' in source
    assert 'DURATION='+str(new["maximum_seconds"]) in source
    assert 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8' in source
    assert PROJECT in source and 'fit=fitter[\'live\'](snapshot,KIT,CPUS,RAM,DISK)' in source
    ast.parse(source)
    return source.encode()
def helper_description():
    record=helper()
    recipe=pinned(PRIOR_RECIPE,RECIPE_SHA)
    command=pinned(UPLOADER,UPLOADER_SHA)["commands"]["publisher"]
    assert command[0]==recipe["rustc"]["path"] and command[-2:]==["-o","/tmp/jetstreamer-r2"]
    argv=command[:command.index("--extern")];i=len(argv);needed=set(record["extern_names"])
    argv[argv.index("--crate-name")+1]="epoch253_r2_write_preflight"
    assert "dependency=/home/ubuntu/workspace/jetstreamer/target/release/deps" in argv and "--emit=link,dep-info" in argv
    dependencies={}
    while command[i]=="--extern":
        key,path=command[i+1].split("=",1)
        if key in needed:
            argv.extend(command[i:i+2])
            dependencies[path]=recipe["dependency_hashes"][path]
            needed.remove(key)
        i+=2
    assert not needed and len(dependencies)==9 and i==len(command)-3
    root=ACCESS_TREE/Path(ACCESS_MANIFEST).parent
    vectors=[argv+extra+[str(root/"main.rs"),"-o","/tmp/"+name]
            for extra,name in (([],"epoch253-r2-write-preflight"),(["--test"],"epoch253-write-tests"))]
    return dict(schema="foundation-epoch253-offline-aws-recipe-v1",compiler=recipe["rustc"],dependency_hashes=dependencies,
       source_revision=ACCESS,manifest=ref(ACCESS_TREE/ACCESS_MANIFEST,"00fdce1bb4114e1aa727d6a26fbb964466317ec5ea648f92d3b9b1f42a5fa7a3"),
       sources=record["source_hashes"],commands=vectors,donor=ref(UPLOADER,UPLOADER_SHA),recipe=ref(PRIOR_RECIPE,RECIPE_SHA))
def helper_build(row):
    s=template("helper-build.py.in")
    for tag,key in (("KIT","kit"),("TREE","worktree"),("REV","source_revision"),("UNIT","unit")):
        s=once(s,"@"+tag+"@",repr(row[key]))
    ast.parse(s)
    return s.encode(),helper_description()
def exact_tests(s):
    return {a.slice.value for a in ast.walk(ast.parse(s)) if isinstance(a,ast.Subscript)
        and isinstance(a.value,ast.Name) and a.value.id=="additional_tests" and isinstance(a.slice,ast.Constant)}
def control(k,row,new):
    origin=read(OLD/k/"build.py",DIGESTS[k][1]).decode()
    desc=pinned(OLD/k/"sources.json",DIGESTS[k][2]);accepted,history=donor(k)
    old=PREVIOUS[k];tree=Path(row["worktree"])
    assert old["source_revision"]==PRIOR and desc["source_revision"]==PRIOR and old["worktree"]==str(OLD_TREE)
    assert accepted["inputs"]==ref(Path(old["kit"])/"sources.json",DIGESTS[k][2])
    assert len(desc["commands"])==3 and len(desc["dependency_hashes"])==34
    paths=set(desc["sources"])|set(git(tree,"ls-files","--",*ROOTS).decode().splitlines())
    mapping=blobs(tree,BUILD,paths,True)
    assert all(mapping[name]==v for name,v in translated(accepted["source_hashes"]).items())
    s=origin
    for a,b in ((old["unit"],row["unit"]),(old["kit"],row["kit"]),(old["worktree"],row["worktree"]),
                (PRIOR,BUILD),("{20,21,22,23}","{48,49,50,51}")):
        assert a in s,(a,k)
        s=s.replace(a,b)
    def coverage(keys):
        values=repr(sorted(keys))
        return "assert set(sources) <= set("+values+")\nfor coverage_name in "+values+':\n    sources[coverage_name]=ref(tree/coverage_name)["sha256"]\n'
    s=once(s,coverage(desc["sources"]),coverage(mapping))
    dep=next(line for line in s.splitlines() if line.startswith("expected_joint="))
    expect={key:sorted(v) for key,v in accepted["per_depfile_source_hashes"].items()}
    assert ast.literal_eval(dep.split("=",1)[1])==expect
    after={key:sorted(translated(v)) for key,v in accepted["per_depfile_source_hashes"].items()}
    s=once(s,dep,"expected_joint="+repr(after))
    extra=""
    for selector in new:
        extra+="output=run(tests,*"+repr(["--exact",selector,"--test-threads=1"])+")\n"
        extra+="assert "+repr("test "+selector+" ... ok")+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output\n"
        extra+="additional_tests["+repr(selector)+"]=output\n"
    if extra:s=once(s,"\ncompiled={}","\n"+extra+"\ncompiled={}")
    assert exact_tests(s)==exact_tests(origin)|set(new)
    assert not set(new)&set(accepted["additional_exact_tests"])
    compiled=copy.deepcopy(desc)
    compiled["source_revision"]=BUILD
    compiled["sources"]=mapping
    compiled["commands"]=[[v.replace(str(OLD_TREE),str(tree)) for v in command] for command in desc["commands"]]
    assert all(compiled[key]==desc[key] for key in ("compiler","additional_env","donor","dependency_hashes"))
    return s.encode(),compiled
def plans():
    checks=review(False);rows={};payload={}
    for role in ("helper","native","fleet"):
        row=role_info(role)
        tests={"helper":helper()["tests"],"native":checks["selectors"],"fleet":[]}[role]
        if role=="helper":
            actor,spec=helper_build(row)
            row["donor_acceptance"]=ref(UPLOADER,UPLOADER_SHA)
        else:
            actor,spec=control(role,row,tests)
            row["donor_acceptance"]=checks["history"]["donors"][role]["acceptance"]
        bundle={"admit.py":admit(role),"build.py":actor,"sources.json":encode(spec),
                "account_controller.py":read(OLD/("native" if role=="helper" else role)/"account_controller.py",PROJECT)}
        plan=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=row["kit"],members=[
           dict(name=name,mode=0o444,sha256=sha(body),source=str(BASE/role/name)) for name,body in bundle.items()])
        bundle["deployment-plan.json"]=encode(plan)
        row.update(additional_tests=[dict(name=name,ignored=False) for name in tests],
           plan=ref(BASE/role/"deployment-plan.json",sha(bundle["deployment-plan.json"])),
           descriptor=dict(sources=len(spec["sources"]),vectors=len(spec["commands"]),dependencies=len(spec["dependency_hashes"])))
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
    seal=once(seal,"E264 memory accounting native and fleet kits","E253 helper, native and fleet kits")
    seal=once(seal,"2b36e8ce9d6dc860108483350ef45ace8b4dd5d33373d7323d5fc8774f9c4910",approved)
    seal=once(seal,"assert set(prepared)=={'native','fleet'} and all(row['source_revision']==BUILD_REV and Path(row['worktree'])==BUILD_TREE for row in prepared.values())",
        "assert set(prepared)=={'helper','native','fleet'} and all(prepared[k]['source_revision']==BUILD_REV and Path(prepared[k]['worktree'])==BUILD_TREE for k in ('native','fleet'))\n assert prepared['helper']['source_revision']=="+repr(ACCESS)+" and prepared['helper']['worktree']=="+repr(str(ACCESS_TREE)))
    seal=once(seal,"loaded['CPUS']=={20,21,22,23} and loaded['DISK']==128<<20",
        "loaded['CPUS']=={48,49,50,51} and loaded['DISK']==row['persistent_bytes']==((512 if kind=='helper' else 128)<<20)")
    seal=once(seal,repr(PREVIOUS["native"]["admission_release"]),repr(ref(RELEASE,RELEASE_SHA)))
    pair=once(pair,str(OLD),str(BASE))
    pair=once(pair,"assert set(prepared)=={'native','fleet'}",
        "assert set(prepared)=={'helper','native','fleet'} and sys.argv[1:] in (['native'],['fleet'],['native','fleet'])\n h['drained'](prepared['helper']['unit'])\n helper=bound(ref(BASE/'helper-installed.json'))\n helper_result=bound(helper['deployed_acceptance'])\n assert helper_result['source_revision']=="+repr(ACCESS)+" and helper_result['tests_passed'] is True\n assert bound(helper['compiler_drain'])['physically_drained'] and helper_result['artifact']==ref(helper_result['artifact']['path'])")
    pair=once(pair,"'20-23'","'48-51'")
    pair=once(pair,"/var/lib/jetstreamer/horizon230-99698428-dispatch-controls-v1014-dec12-v1-fleet/native-registry-tests.json",str(V/(ORIGINAL+"-fleet/native-registry-tests.json")))
    pair=once(pair,"0e5f12f2d80798163bd7db136121defe2a410352400ceaa9db74d3ab42c628be","cfa660db323e2797bf629aae5d85269545e522ed98c99da5be1f9608d84e74e7")
    pair=once(pair,"len(old_registry['selectors'])==125 and len(selectors)==127==125+len(prepared['native']['additional_tests'])",
        "old_registry['native_acceptance']==prepared['native']['donor_acceptance'] and len(old_registry['selectors'])==127 and len(selectors)==143==127+len(prepared['native']['additional_tests'])")
    i=pair.index("  if kind=='collector':");end=pair.index("  donor=bound(row['donor_acceptance'])",i)
    pair=pair[:i]+"  assert b['source_revision']==revision and b['tests_passed'] and '0 failed;' in b['suite']\n  result=dict(b,launch=launch,native_build=proof,pid1_success=cursor)\n"+pair[end:]
    i=pair.index("  if kind=='collector':");end=pair.index("  if kind=='fleet':",i)
    pair=pair[:i]+"  assert b['inputs']==ref(kit/'sources.json')\n"+pair[end:]
    assert "kind=='collector'" not in pair
    wrapper=template("qualify.py.in")
    for key,value in (("@BASE@",repr(str(BASE))),("@GATE@",preamble),("@ACCOUNT@",repr(str(ACCOUNT))),
           ("@ACCESS@",repr(ACCESS)),("@PAIR@",repr(sha(pair.encode())))):
        wrapper=once(wrapper,key,value)
    scripts={"seal-kits.py":seal,"qualify-pair.py":pair,"qualify.py":wrapper}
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
    for name in ("helper","native","fleet"):(BASE/name).mkdir(mode=0o700)
    for name,body in values.items():
        path=BASE/name
        with path.open("xb") as f:
            os.fchmod(f.fileno(),0o400);f.write(body);f.flush();os.fsync(f.fileno())
        assert read(path,sha(body))==body
    for directory in (BASE/"helper",BASE/"native",BASE/"fleet",BASE,BASE.parent):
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
