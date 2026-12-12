"""Review three compiler recipes in memory or write inert manifests for later qualification."""
import argparse
import ast
import copy
import json
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'review_production.py'))
V,W,git,sha=(R[k] for k in ('V','ROOT','git','sha'))
encode=R['PINS']['canonical']
P=Path('/home/ubuntu/.jetstreamer-private')
A=P/'queue-audit-20261210.vrXfEf6g'
PREP=HERE.parent/'epoch229_98994104_bank98989414/prepare_compiler_kits.py'
assert sha(PREP.read_bytes())=='a58017a9bc9d83a16a78af09451c831aebee226f41f3028826cfd7511a3f0053'
M=runpy.run_path(str(PREP))
ref,load,once,put,save,assigned=(M[k] for k in ('ref','load','replace_exact','put','save','assigned'))
OLD=A/'229-next-98994104/controls-fifth-v995-dec12-v2'
STRICT=A/'231-next-99950049/controls-strict-v997-dec12-v1'
DONOR=V/R['DONOR']['native'][0]
RELEASE=DONOR/'native-roster-release.json'
RELEASE_SHA='b6f3856fc3a875cac9d405f95f5f75fa3142a9917f9840f289c646231c8e7783'
REGISTRY=V/R['DONOR']['fleet'][0]/'native-registry-tests.json'
REGISTRY_SHA='bdff272b220d837b6a3bd9123d442b93fb6d9bf47dfdfc4842b9c76ce08c2347'
PROJECT='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
ROWS={
    'native':('665a96095a0a728724bdb3b84a13d2a558c832403abe6c57f5719c5dc8daddf0','f246c32dc1f606ff430a3413d74344b5d48a1db54964d360174f8c8874be93f6','5fda44565a1d9e1fa0283f29d51d86c065ee5cd3fa5b0cd81bd0baf9e4c6dca6'),
    'collector':('55ae26075b8cf2140a08870e7a7a0dd662292ca731f7b96d2c9a7bbe65a45a46','49affbf61b698bd1baae4079a0d2058ec847302dd35e21ab2feda93b0c2c262d','574afb372e39ed282ab36cfd0ccf6565964ad32905cce3ac41acb9a5a1eb9fcc'),
    'fleet':('a2a922617d6b68a4c1e50f6825c1996bf6752fa5be7f553498c68e17bf04fe63','91d84a3d8650e64556b69472648fc46cc98496959b891d1101a027dae92b2b60','21f05b74c1eb0fe5e776c1847cea0d7dad060e0749f85c090d3a8f2947dfd96c'),
}
NAMES=('admit.py','build.py','sources.json','account_controller.py')
REQUIRED=runpy.run_path(str(HERE/'seal_dispatch.py'))['REQUIRED_TESTS']
IGNORED={'native':{3,4},'collector':{7},'fleet':{1}}
TAG='controls-retained-v998-dec12-v1'
STEM='horizon212-91677935-'+TAG


def pinned(path,digest):
    data=R['PINS']['read'](path)
    assert sha(data)==digest,path
    return data


def test_rows(kind):
    label='roster' if kind=='native' else kind
    tests=[dict(name=name,ignored=i in IGNORED[kind]) for i,name in enumerate(REQUIRED[label])]
    source=['tools/singleton211-launch/src/native262/foundation_roster/retained212_91677935.rs',
            R['N']+'/verification_handoff.rs',R['J'],R['H']+'/terminal/hourly_retained212.rs',
            R['H']+'/terminal/hourly212_91677935.rs']
    for test in tests:
        key='fn '+test['name'].split('::')[-1]+'('
        matches=[(W/x).read_text().split(key)[0].split('#[test]')[-1] for x in source if key in (W/x).read_text()]
        assert matches and all(('#[ignore' in row)==test['ignored'] for row in matches),key
    return tests


def build_actor(kind,doc,old,kit,unit,revision,mapping,tests):
    collector=kind=='collector'
    var='CHECKOUT' if collector else 'tree'
    original=pinned(old/'build.py',ROWS[kind][1]).decode()
    previous=ast.literal_eval(assigned(original,var).args[0])
    old_unit='qa-foundation-'+old.name.removeprefix('horizon')+'.service'
    revision_key='revision' if collector else 'source_revision'
    result=original
    for a,b in ((str(old),str(kit)),(old_unit,unit),(previous,str(W)),(doc[revision_key],revision)):
        result=once(result,a,b)
    indent='    ' if collector else ''
    def cover(names):
        values=repr(sorted(names))
        return (indent+'assert set(sources) <= set('+values+')\n'+indent+'for coverage_name in '+values+':\n'
            +indent+'    sources[coverage_name]=ref('+var+'/coverage_name)["sha256"]\n')
    scope='source_paths' if collector else 'sources'
    result=once(result,cover(doc[scope]),cover(mapping))
    commands=copy.deepcopy(doc['commands'])
    commands=[[a.replace(previous,str(W)) for a in cmd] for cmd in commands]
    if collector:
        # The donor already replaces the original main.rs in its two final vectors.
        for idx in (3,4):
            oldroot=str(W/M['PRIVATE_MAIN'])
            newroot=str(W/R['ENTRIES'][M['PRIVATE_MAIN']])
            assert commands[idx].count(oldroot)==1
            commands[idx][commands[idx].index(oldroot)]=newroot
        result=once(result,'os.sched_getaffinity(0)=={0,1,2,3}','os.sched_getaffinity(0)=={20,21}')
        result=once(result,"candidate_entry = str(CHECKOUT/"+repr(M['PRIVATE_MAIN'])+")",
                           "candidate_entry = str(CHECKOUT/"+repr(R['ENTRIES'][M['PRIVATE_MAIN']])+")")
        deps=next(line for line in result.splitlines() if line.startswith('    exact_route = set('))
        prior=ast.literal_eval(ast.parse(deps.strip()).body[0].value.args[0])
        required=[R['ENTRIES'].get(name,name) for name in prior]+[R['H']+'/terminal/hourly212_91677935.rs',R['PREFIX'],R['PACKET']]
        result=once(result,deps,'    exact_route = set('+repr(required)+')')
        result=once(result,'\ndef ref(','\nTESTS += '+repr(tuple(t['name'] for t in tests))+'\n\ndef ref(')
        anchor='(["--ignored"] if name in ['
        result=once(result,anchor,anchor+''.join(repr(t['name'])+', ' for t in tests if t['ignored']))
    else:
        assert 'os.sched_getaffinity(0)=={20,21}' in result
        code=''
        for test in tests:
            name=test['name']
            argv=['--exact',name,'--test-threads=1']+(['--ignored'] if test['ignored'] else [])
            code+=('output=run(tests,*'+repr(argv)+')\n'
                   'assert '+repr('test '+name+' ... ok')+' in output.splitlines() and "1 passed; 0 failed; 0 ignored" in output,output\n'
                   'additional_tests['+repr(name)+']=output\n')
        result=once(result,'\ncompiled={}','\n'+code+'\ncompiled={}')
    if collector:
        original_vectors=copy.deepcopy(doc)
        original_vectors['commands']=M['collector_entry'](doc['commands'],Path(previous),reverse=True)
        vectors,details=M['qualified_vectors'](kind,original_vectors,W,previous,mapping)
        assert len(vectors)==5
        for idx in (3,4):
            name=M['PRIVATE_MAIN']
            argv=vectors[idx]
            argv[argv.index(str(W/name))]=str(W/R['ENTRIES'][name])
            details['source_args'][idx]=R['ENTRIES'][name]
    else:
        vectors,details=M['qualified_vectors'](kind,doc,W,previous,mapping)
    assert vectors==commands
    assert ast.literal_eval(assigned(result,var).args[0])==str(W)
    assert M['selectors'](result)==M['selectors'](original)|{x['name'] for x in tests}
    descriptor=copy.deepcopy(doc)
    descriptor.update({revision_key:revision,scope:mapping,'commands':commands})
    assert descriptor['dependency_hashes']==doc['dependency_hashes']
    return result.encode(),encode(descriptor),details


def make(kind,revision):
    old=V/R['DONOR'][kind][0]
    prior=R['historical'](kind)
    assert prior['tests_passed'] and prior['pid1_success']
    assert sha((HERE/'account_controller.py').read_bytes())==PROJECT
    for name,digest in zip(NAMES,ROWS[kind]+(PROJECT,)):
        pinned(old/name,digest)
    doc=load(old/'sources.json')
    paths=set(doc['source_paths' if kind=='collector' else 'sources'])
    paths.update(git('ls-files','--',*M['ROOTS']).decode().splitlines())
    mapping=R['sources'](revision,paths)
    assert R['expected_files'](kind,prior['source_hashes'])<=mapping.keys()
    kit=V/(STEM+'-'+kind)
    unit='qa-foundation-'+kit.name.removeprefix('horizon')+'.service'
    tests=test_rows(kind)
    actor,desc,details=build_actor(kind,doc,old,kit,unit,revision,mapping,tests)
    # Native and collector have the same 180 second cap. Fleet has 240 seconds.
    role='fleet' if kind=='fleet' else 'native'
    src=V/R['DONOR'][role][0]
    admission=pinned(src/'admit.py',ROWS[role][0]).decode()
    for a,b in [(src.name,kit.name),('qa-foundation-'+src.name.removeprefix('horizon')+'.service',unit),
                ('horizon229-98989414-controls-fifth-v995-dec12-v2-native/native-roster-release.json',str(RELEASE.relative_to(V))),
                ('df8dc070cc9362775031b3649d801dcd6c64d3b3fed6432ac7e48d09fd6a96aa',RELEASE_SHA),
                ('231-99950049-strict-v997-'+role+'-compile-','212-91677935-retained-v998-'+kind+'-compile-')]:
        admission=once(admission,a,b)
    duration=240 if kind=='fleet' else 180
    assert ast.literal_eval(assigned(admission,'CPUS'))=={20,21}
    assert ast.literal_eval(assigned(admission,'UNIT'))==unit
    assert ast.literal_eval(assigned(admission,'DURATION'))==duration
    assert all(t in admission for t in ('AllowedCPUs=20-21','CPUAffinity=20-21','MemorySwapMax=0','MemoryMax=6G','own["AllowedCPUs"]=="20-21"'))
    files=dict(zip(NAMES,(admission.encode(),actor,desc,(HERE/'account_controller.py').read_bytes())))
    row=dict(kit=str(kit),unit=unit,worktree=str(W),source_revision=revision,
             donor_acceptance=ref(old/'accepted-build.json'),maximum_seconds=duration,additional_tests=tests)
    check=dict(source_count=len(mapping),donor_tests=len(M['passed_names'](prior)),additional_tests=len(tests),
               vectors=details,dependencies=len(doc['dependency_hashes']),files={k:sha(v) for k,v in files.items()})
    return row,files,check


def operators(out,revision,prepared):
    reviewer=HERE/'review_production.py'
    check=f"""
BUILD_REV={revision!r}
BUILD_TREE=Path({str(W)!r})
APPROVED={prepared!r}
def current_sources():
 assert __debug__ and os.geteuid()==0
 assert hashlib.sha256((BASE/'prepared-kits.json').read_bytes()).hexdigest()==APPROVED
 assert hashlib.sha256(Path({str(RELEASE)!r}).read_bytes()).hexdigest()=={RELEASE_SHA!r}
 script=Path({str(reviewer)!r})
 assert hashlib.sha256(script.read_bytes()).hexdigest()=={ref(reviewer)['sha256']!r}
 review=runpy.run_path(str(script))
 assert review['ROOT']==BUILD_TREE
 checked=review['review'](BUILD_REV,published=True)
 assert checked['origin_checked'] and checked['existing_unique']==874
 return review

"""
    s=pinned(STRICT/'seal-kits.py','42ab2df844386d8448382cf20da062f335e4c2190a3ee9637d6cd7dd7e6b88d2').decode()
    s=s[:s.index('BUILD_TREE=')]+check+s[s.index('def ref('):]
    s=once(s,str(STRICT),str(out))
    s=once(s,'8da4685f63d06029adc6cac17170cc7e6007d0a44b181e5e486968ee7cfe95fc',prepared)
    s=once(s,'two reviewed canonical 231','three reviewed canonical 212')
    s=once(s,"{'native','fleet'}","{'native','collector','fleet'}")
    s=once(s,next(v for v in s.splitlines() if "assert ref(loaded['RELEASE'])==" in v),
           "  assert ref(loaded['RELEASE'])=="+repr(ref(RELEASE)))
    q=pinned(OLD/'qualify.py','36841a6918b25619fae9943bc4b8b6c5c6ed9d034fb8e0dcf6d23c2dbbe7d24b').decode()
    q=once(q,str(OLD),str(out))
    q=q[:q.index('REGISTRY_DONOR=')]+f"REGISTRY_DONOR=Path({str(REGISTRY)!r})\nREGISTRY_SHA={REGISTRY_SHA!r}\n"+check+q[q.index('def strings('):]
    q=once(q," for kind in sys.argv[1:]:",""" approved=bound(ref(BASE/'prepared-kits.json'))
 assert all({k:v for k,v in item.items() if k not in ('seal','sealed')}==approved[role] and item['sealed'] is True for role,item in prepared.items())
 assert Path(tree)==BUILD_TREE and revision==BUILD_REV
 for kind in sys.argv[1:]:
  review=current_sources()""")
    q=once(q,"  if kind=='fleet':","""  plan=bound(row['plan'])
  assert bound(row['seal'])['plan_sha256']==row['plan']['sha256']
  assert plan['destination']==str(kit)
  for member in plan['members']:
   assert ref(kit/member['name'])['sha256']==member['sha256']
  if kind=='fleet':""")
    q=once(q,"   assert set(selectors)<=passed_names(native)","""   assert len(old_registry['selectors'])==73 and len(selectors)==78
   assert set(selectors)<=passed_names(native)
   assert all('test '+name+' ... ok' in native['additional_exact_tests'][name].splitlines() for name in selectors)
   assert bound(ref(native_kit/'native-roster-release.json'))['build']==native_ref
   review['compare_compiled']('native',bound(prepared['native']['donor_acceptance']),native,revision)""")
    q=once(q,"schema='foundation-epoch229-native-build-acceptance-v1'",
            "schema='foundation-epoch212-native-build-acceptance-v1',invocation_id=iid")
    q=once(q,"  for name,digest in result['source_hashes'].items():","""  donor=bound(row['donor_acceptance'])
  assert set(donor['additional_exact_tests'])|required==set(b['additional_exact_tests'])
  for name,text in b['additional_exact_tests'].items():
   assert 'test '+name+' ... ok' in text.splitlines() and '1 passed; 0 failed; 0 ignored' in text
  if kind=='collector':
   assert b['source_manifest']==ref(kit/'sources.json')
  else:
   assert b['inputs']==ref(kit/'sources.json')
  if kind=='fleet':
   assert b['native_registry_test_prerequisite']==ref(kit/'native-registry-tests.json')
   assert bound(b['native_registry_test_prerequisite'])['native_acceptance']==native_ref
  review['compare_compiled'](kind,donor,result,revision)
  current_sources()
  for name,digest in result['source_hashes'].items():""")
    for code in (s,q):
        ast.parse(code)
        assert ast.literal_eval(assigned(code,'BASE').args[0])==str(out)
        assert ast.literal_eval(assigned(code,'BUILD_REV'))==revision
    return {'seal-kits.py':s.encode(),'qualify.py':q.encode()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--stage',type=Path)
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    assert not git('status','--porcelain')
    assert pinned(RELEASE,RELEASE_SHA)
    assert load(RELEASE)['build']==ref(DONOR/'accepted-build.json')
    assert len(json.loads(pinned(REGISTRY,REGISTRY_SHA))['selectors'])==73
    revision=args.revision
    summary=R['review'](revision,published=args.stage is not None)
    out=args.stage or A/TAG
    assert out.is_absolute() and out.resolve()==out
    rows={};checks={};staged={}
    for role in ROWS:
        row,files,check=make(role,revision)
        checks[role]=check
        directory=out/role
        plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=row['kit'],
            members=[dict(name=name,source=str(directory/name),sha256=sha(data),mode=0o444) for name,data in files.items()])
        row['plan']=dict(path=str(directory/'deployment-plan.json'),sha256=sha(encode(plan)))
        staged[role]={**files,'deployment-plan.json':encode(plan)}
        rows[role]=row
    prepared=sha(encode(rows))
    helpers=operators(out,revision,prepared)
    proof=dict(source=summary,checks=checks,prepared_sha=prepared,stage=str(out) if args.stage else None,
               helpers={k:sha(v) for k,v in helpers.items()},deployments_sealed=False,build_started=False)
    if args.stage:
        assert out.parent.resolve(strict=True)==out.parent and not out.exists()
        out.mkdir(mode=0o700)
        for role,files in staged.items():
            (out/role).mkdir(mode=0o700)
            for name,data in files.items():
                put(out/role/name,data)
        assert save(out/'prepared-kits.json',rows)['sha256']==prepared
        for name,data in helpers.items():
            put(out/name,data)
        save(out/'review.json',proof)
    print(json.dumps(proof,sort_keys=True))


if __name__=='__main__':
    main()
