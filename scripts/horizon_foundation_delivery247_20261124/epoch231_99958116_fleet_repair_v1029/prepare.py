"""Prepare the retained E231 raw launch receipt correction with the accepted V4 fleet compiler."""
from pathlib import Path
import argparse, ast, copy, json, os, re, runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"review.py"))
for k in ("sha","read","pinned","donor","review","git","blobs","ref","encode","translated",
          "V","W","BASE","OLD","STEM","BUILD","TREE","RESTORED","RELEASE","RELEASE_SHA","PROJECT",
          "kit_for","ORIGINAL","leaves","FLEET_REGISTRY_SHA"):
    globals()[k]=R[k]
OLD_TREE=R["old"]["TREE"]
DIGESTS={
 "native":("f21b27e51729d778a2e292113d60455f769da5d8cdb557c2c20d47be1af59d0e",
           "3f31128c2cbf70711ea9a12bf7cb5737b23a486af93ba782b2d1e3eee227228c",
           "50456cf85188df1e41ec4a0083e95e7646e80b2db00cce5ae5ecfa87335871dd"),
 "fleet":("292f006979430860489c0b1a5464801ffa1f11b7057e1828bcbf9e1248df7d2f",
          "4c68f369faf7e2b3458bd2bbceba0fa536bee2214beb256a43fb768aa169cf25",
          "4e93e275320b72454d0f5acbef2d525f2dbc67b1a0b7bc9714a87510ddfa7047")}
def once(s,a,b,n=1):
    assert s.count(a)==n,(a[:100],s.count(a),n)
    return s.replace(a,b)
def role_info(role):
    assert role=="fleet"
    kit=V/STEM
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
        ("231-99958116-v1023-v4-"+k+"-compile-","231-99958116-repair-v1029-"+k+"-compile-",1)):
        source=once(source,a,b,n)
    assert 'MemoryMax=6G' in source and 'MemorySwapMax=0' in source and 'PrivateNetwork=yes' in source
    assert 'DURATION='+str(new["maximum_seconds"]) in source and "DISK=128<<20" in source
    assert 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8' in source
    assert PROJECT in source and "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)" in source
    before=source
    extra=f'''def linked_report():
    import datetime
    reviewer=Path({str(HERE/"review.py")!r})
    assert ref(reviewer)['sha256']=={sha((HERE/'review.py').read_bytes())!r}
    functions=runpy.run_path(str(reviewer))
    report=functions['authenticated']()
    assert report['last_accepted']=={R['REPORT']!r} and report['failed_cut_observer']=={R['OBS']!r}
    start=datetime.datetime.fromisoformat('2026-12-13T03:48:57+00:00').timestamp()
    end=datetime.datetime.fromisoformat(report['next_cut'].replace('Z','+00:00')).timestamp()
    assert end==start+1800 and start<=time.time() and time.time()+DURATION+90<end
    return functions,report
'''
    source=once(source,'def main():',extra+'\ndef main():\n    assert __debug__ and os.geteuid()==0\n    functions,report=linked_report()')
    source=once(source,'        fit[\'registered_controller_227\']=initial', '''        fit['registered_controller_227']=initial
        assert basis['completion']==report['last_accepted']
        assert basis['active_hourly_231_registration']==report['diagnostic_231']['launch_receipt']
        assert report==linked_report()[1]
        functions['reconcile'](basis,fit,report)
        assert 0<=time.time()-basis['recorded_unix_seconds']<90
        fit['report_recovery']=report''')
    assert "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)" in source and "assert project(basis)[1]==initial" in source
    ast.parse(source)
    return source.encode()
def exact_tests(s):
    return {a.slice.value for a in ast.walk(ast.parse(s)) if isinstance(a,ast.Subscript)
        and isinstance(a.value,ast.Name) and a.value.id=="additional_tests" and isinstance(a.slice,ast.Constant)}

def control(k,row,new,preflight):
    assert k in DIGESTS
    kit=kit_for(k)
    origin=read(kit/"build.py",DIGESTS[k][1]).decode()
    desc=pinned(kit/"sources.json",DIGESTS[k][2])
    accepted,history=donor(k)
    previous=pinned(Path(history["drain"]["path"]),history["drain"]["sha256"])
    assert accepted["source_revision"]==desc["source_revision"]==ORIGINAL
    assert accepted["inputs"]==ref(kit/"sources.json",DIGESTS[k][2])
    assert (len(desc["commands"]),len(desc["dependency_hashes"]))==(3,34)
    mapping=translated(desc["sources"])
    assert blobs(TREE,BUILD,mapping,True)==mapping
    assert translated(accepted["source_hashes"]).items()<=mapping.items()
    s=origin
    for a,b in ((previous["unit"],row["unit"]),(str(kit),row["kit"]),
            (str(OLD_TREE),row["worktree"]),(ORIGINAL,BUILD)):
        s=once(s,a,b)
    assert k=="fleet" and new==[dict(name=R["TEST"],ignored=True)]
    dep=next(line for line in s.splitlines() if line.startswith("expected_joint="))
    assert ast.literal_eval(dep.split("=",1)[1])=={name:sorted(m) for name,m in accepted[leaves(k)].items()}
    if new:
        name=new[0]["name"]
        args=["--ignored","--exact",name,"--test-threads=1"]
        extra="output=run(tests,*"+repr(args)+")\n"
        extra+="assert "+repr("test "+name+" ... ok")+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output\n"
        extra+="additional_tests["+repr(name)+"]=output\n"
        s=once(s,"\ncompiled={}","\n"+extra+"\ncompiled={}")
    extra={t["name"] for t in new}
    assert not extra&set(accepted["additional_exact_tests"])
    assert exact_tests(s)==exact_tests(origin)|extra
    assert row["unit"] in s and row["kit"] in s and row["worktree"] in s and BUILD in s
    assert "{8,9,10,11}" in s and "memory.swap.max" in s
    spec=copy.deepcopy(desc)
    spec["source_revision"]=BUILD
    spec["sources"]=mapping
    spec["commands"]=[[v.replace(str(OLD_TREE),str(TREE)) for v in command] for command in desc["commands"]]
    assert all(spec[name]==desc[name] for name in spec if name not in ("sources","source_revision","commands"))
    env=desc["additional_env"]
    assert env[R["ENV_KEY"]]==preflight["sha256"] and len(env)==3
    assert "env.update("+repr(env)+")" in s and "'additional_env':"+repr(env) in s
    assert "assert ref(Path("+repr(preflight["path"])+"))=="+repr(preflight) in s
    ast.parse(s)
    return s.encode(),spec

def plans(preflight):
    assert R["preflight_document"](preflight["sha256"])==preflight
    checks=dict(review(False),preflight=preflight);rows={};payload={}
    for role in ("fleet",):
        row=role_info(role)
        tests=checks["selectors"][role]
        actor,spec=control(role,row,tests,preflight)
        row["preflight"]=preflight
        row["donor_acceptance"]=checks["history"]["donors"][role]["acceptance"]
        bundle={"admit.py":admit(role),"build.py":actor,"sources.json":encode(spec),
                "account_controller.py":read(kit_for(role)/"account_controller.py",PROJECT)}
        plan=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=row["kit"],members=[
           dict(name=name,mode=0o444,sha256=sha(body),source=str(BASE/role/name)) for name,body in bundle.items()])
        bundle["deployment-plan.json"]=encode(plan)
        row.update(additional_tests=tests,plan=ref(BASE/role/"deployment-plan.json",sha(bundle["deployment-plan.json"])),
           descriptor=dict(sources=len(spec["sources"]),vectors=len(spec["commands"]),dependencies=len(spec["dependency_hashes"])))
        payload[role]=bundle
        rows[role]=row
    return rows,payload,checks

def gate(approved,contract,preflight):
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
 proof=module['preflight_document']({preflight["sha256"]!r})
 assert proof=={preflight!r}
 assert dict(module['review'](online=True),preflight=proof)==expected
 return dict(request=expected,compare_compiled=module['compare_compiled'])

"""
def ops(approved,contract,preflight):
    preamble=gate(approved,contract,preflight)
    seal=read(OLD/"seal-kits.py","cdcd3426ef2f540ffd31589201f4da588e659562c00b3fe82c98423165207676").decode()
    pair=read(OLD/"qualify.py","abbfc990150a9b4602a3a9ae68b9e8ef29cae48d82c8d0dff0efdf24419dd014").decode()
    seal=seal[:seal.index("BUILD_REV=")]+preamble+seal[seal.index("def ref("):]
    pair=pair[:pair.index("BUILD_REV=")]+preamble+pair[pair.index("def strings("):]
    seal=once(seal,str(OLD),str(BASE))
    seal=once(seal,"E231 and retained three-dispatcher native, collector and fleet kits","E231 raw launch identity fleet correction")
    seal=once(seal,"834c666256042cbbc58567c762fb37b40c02b0599afa2b97992b656a6971dcb2",approved)
    previous=R["old"]
    seal=once(seal,repr(ref(previous["RELEASE"],previous["RELEASE_SHA"])),repr(ref(RELEASE,RELEASE_SHA)))
    pair=once(pair,str(OLD),str(BASE))
    pair=once(pair,str(previous["kit_for"]("fleet")/"native-registry-tests.json"),str(kit_for("fleet")/"native-registry-tests.json"))
    pair=once(pair,previous["FLEET_REGISTRY_SHA"],FLEET_REGISTRY_SHA)
    seal=once(seal,"{'native','collector','fleet'}","{'fleet'}")
    pair=once(pair,"{'native','collector','fleet'}","{'fleet'}")
    pair=once(pair,"order=['native','collector','fleet']","order=['fleet']")
    pair=once(pair,"tree=prepared['native']['worktree'];revision=prepared['native']['source_revision']",
                   "tree=prepared['fleet']['worktree'];revision=prepared['fleet']['source_revision']")
    start=pair.index("  for prior in order[:order.index(kind)]:")
    end=pair.index("  assert not (kit/'admission.json')",start)
    pair=pair[:start]+f'''  native_kit=Path({str(kit_for('native'))!r})
  native_ref=ref(native_kit/'accepted-build.json');native=bound(native_ref)
  assert native_ref==review['request']['history']['donors']['native']['acceptance']
  h['drained'](bound(review['request']['history']['donors']['native']['drain'])['unit'])
  assert native['source_revision']=={ORIGINAL!r} and native['tests_passed'] and native['pid1_success']
  assert hashlib.sha256(REGISTRY_DONOR.read_bytes()).hexdigest()==REGISTRY_SHA
  old_registry=json.loads(REGISTRY_DONOR.read_bytes())
  assert old_registry['native_acceptance']==native_ref
  selectors=old_registry['selectors']
  assert len(selectors)==168 and set(selectors)<=passed_names(native)
  assert all('test '+name+' ... ok' in native['additional_exact_tests'][name].splitlines() for name in selectors)
  assert bound(ref(native_kit/'native-roster-release.json'))['build']==native_ref
  assert ref(native_kit/'native-roster-release.json')==row['admission_release']
  for name,digest in native['source_hashes'].items():
   assert hashlib.sha256((Path(tree)/name).read_bytes()).hexdigest()==digest,name
  assert old_registry['native_source_revision']==native['source_revision'] and old_registry['native_launch']==native['launch']
  assert old_registry['native_release']==row['admission_release'] and old_registry['compiled_input_count']==341
  registry=dict(old_registry,source_revision=revision)
  path=kit/'native-registry-tests.json'
  if not path.exists():save(path,registry)
  assert bound(ref(path))==registry
'''+pair[end:]
    for count in (2,1):
        start=pair.index("  if kind=='collector':\n")
        tail=pair.index("  else:\n",start)+len("  else:\n")
        lines=pair[tail:].splitlines(keepends=True)
        assert all(x.startswith("   ") and not x.startswith("    ") for x in lines[:count])
        pair=pair[:start]+"".join(x[1:] for x in lines[:count])+"".join(lines[count:])
    start=pair.index("  if kind=='native':")
    end=pair.index("if __name__=='__main__':main()",start)
    pair=pair[:start]+pair[end:]
    assert "prepared['native']" not in pair and "native_source_revision" in pair
    pair=once(pair,"  assert admit['unit']==unit",'''  assert admit['fit']['report_recovery']==review['request']['report']
  assert admit['unit']==unit''')
    scripts={"seal-kits.py":seal,"qualify.py":pair}
    for name,script in scripts.items():
        ast.parse(script)
        assert "20-23" not in script and "20,21,22,23" not in script and "source/proof.py" not in script
    assert "qa-foundation-" in pair or "unit" in pair
    return {k:v.encode() for k,v in scripts.items()}
def generated(preflight,online=False):
    rows,payload,contract=plans(preflight)
    if online:assert preflight["sha256"]==R["ACTUAL_PREFLIGHT"] and dict(review(True),preflight=R["preflight_document"](preflight["sha256"]))==contract
    values={"prepared-kits.json":encode(rows),"joint-review.json":encode(contract)}
    definitions=ops(sha(values["prepared-kits.json"]),sha(values["joint-review.json"]),preflight)
    values.update(definitions)
    values.update({role+"/"+name:body for role,files in payload.items() for name,body in files.items()})
    digest=sha(encode({n:sha(v) for n,v in values.items()}))
    return values,dict(aggregate_sha256=digest,prepared=sha(values["prepared-kits.json"]),
        joint_review=sha(values["joint-review.json"]),operators={n:sha(v) for n,v in definitions.items()},
        preflight=preflight,roles={n:r["descriptor"] for n,r in rows.items()},compiler_started=False,publication_authorized=False)
def store(values):
    assert __debug__ and os.geteuid()==0 and not os.path.lexists(BASE)
    assert BASE.parent==BASE.parent.resolve(strict=True)
    BASE.mkdir(mode=0o700)
    for name in ("fleet",):(BASE/name).mkdir(mode=0o700)
    for name,body in values.items():
        path=BASE/name
        with path.open("xb") as f:
            os.fchmod(f.fileno(),0o400);f.write(body);f.flush();os.fsync(f.fileno())
        assert read(path,sha(body))==body
    for directory in (BASE/"fleet",BASE,BASE.parent):
        fd=os.open(directory,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("inspect","review","prepare"))
    p.add_argument("--preflight-sha")
    p.add_argument("--aggregate-sha")
    args=p.parse_args()
    assert __debug__ and (args.mode=="prepare")==bool(args.aggregate_sha)
    if args.mode=="inspect":
        assert not args.preflight_sha
        checks=review(False)
        print(json.dumps(dict(build=BUILD,restored=RESTORED,compiled_prediction=checks["active_inputs"],
            preserved_paths=checks["published_paths"],compiler_started=False,preflight_checked=True)))
        return
    assert os.geteuid()==0 and args.preflight_sha
    proof=R["preflight_document"](args.preflight_sha)
    values,report=generated(proof,args.mode=="prepare")
    if args.mode=="prepare":
        assert report["aggregate_sha256"]==args.aggregate_sha
        store(values)
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
