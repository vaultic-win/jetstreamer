"""Render inert native/fleet kits from accepted E212 metadata, never execute them."""
import argparse,ast,copy,hashlib,json,os,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'review.py'))
V,STEM=R['V'],R['STEM']
sha,ref,pinned,git=(R[k] for k in ('sha','ref','pinned','git'))
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/controls-retained-v998-dec12-v1')
OLDTREE=Path('/home/ubuntu/.jetstreamer-private/foundation212-91677935-production-v998-dec12')
DONOR_REV='34e5dca041e304b1cd86156b13f59461df7dcf13'
RELEASE=V/(STEM+'-native/native-roster-release.json')
RELEASE_SHA='4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111'
OLD_RELEASE=V/'horizon231-99950049-controls-strict-v997-dec12-v1-native/native-roster-release.json'
OLD_RELEASE_SHA='b6f3856fc3a875cac9d405f95f5f75fa3142a9917f9840f289c646231c8e7783'
REGISTRY=V/(STEM+'-fleet/native-registry-tests.json')
REGISTRY_SHA='a64c3c450c953888225d8efed200b9dc4d677355feff148710ab556bb4a4d7f1'
PROJECT='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
FITTER=V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'
FITTER_SHA='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
PINS={
 'native':dict(zip(('admit.py','build.py','sources.json'),('40ef270277fe105286dce3efe2bf1c42c350f96577d540ca641dd17063d0b8cd','83d0aa9e10b95d392a1ef77e60efc7154e0bcaf27ba618b043bd679d04774727','ee64a34146edbf8af2d68146f1c535c567d29d6361873c8cf195ee7adad763ee'))),
 'fleet':dict(zip(('admit.py','build.py','sources.json'),('a8677ddccf60ec3d8e633a3f95c376dd8c55a4ea297c2d0fb4408241905b9966','3d6bf95a2498ef510e7eed0b26f5bf639b0e2cfca44d166ebfa9404d35224c2e','9382d1165e3e0c033123812397ace15745201eb37e8a80394d99fc14b0933491'))),
}
ROOTS=['tools/horizon257-source-profile','tools/singleton211-launch','jetstreamer-r2/src','jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124']
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def once(s,a,b):
    assert s.count(a)==1,(a[:80],s.count(a));return s.replace(a,b)
def all_exact(s,a,b):
    assert a in s and b not in s;return s.replace(a,b)
def selected(body):
    """Read literal selectors from AST; never import a build actor."""
    return {x.value for x in ast.walk(ast.parse(body)) if isinstance(x,ast.Constant) and isinstance(x.value,str) and '::tests::' in x.value and not any(c.isspace() for c in x.value)}
def inherited(kind):
    old=V/(STEM+'-'+kind)
    files={n:pinned(old/n,h) for n,h in PINS[kind].items()}
    files['account_controller.py']=pinned(old/'account_controller.py',PROJECT)
    desc=json.loads(files['sources.json']);accepted=R['donor'](kind)
    assert accepted['inputs']==ref(old/'sources.json') and accepted['source_revision']==desc['source_revision']==DONOR_REV
    assert len(desc['commands'])==3 and len(desc['dependency_hashes'])==34
    assert len(accepted['additional_exact_tests'])=={'native':117,'fleet':51}[kind]
    assert all('test '+n+' ... ok' in text.splitlines() and '1 passed; 0 failed; 0 ignored' in text for n,text in accepted['additional_exact_tests'].items())
    return old,files,desc,accepted
def actor(kind,tree,revision,target,unit,mapping):
    old,files,desc,accepted=inherited(kind)
    original=files['build.py'].decode();s=original
    for a,b in [(str(old),str(target)),(str(OLDTREE),str(tree)),('qa-foundation-'+old.name.removeprefix('horizon')+'.service',unit),(DONOR_REV,revision)]:s=all_exact(s,a,b)
    # Preserve all donor source coverage and checks, then replace its final exact
    # coverage clause with the actual integrated source map.
    marker='assert set(sources) <= set('
    start=s.rindex(marker);end=s.index('coverage_names=sorted(sources)',start)
    before=s[start:end]
    expected=(marker+repr(sorted(desc['sources']))+')\nfor coverage_name in '+repr(sorted(desc['sources']))+':\n    sources[coverage_name]=ref(tree/coverage_name)["sha256"]\n')
    assert before==expected
    s=s[:start]+marker+repr(sorted(mapping))+')\nfor coverage_name in '+repr(sorted(mapping))+':\n    sources[coverage_name]=ref(tree/coverage_name)["sha256"]\n'+s[end:]
    s=once(s,'os.sched_getaffinity(0)=={20,21}','os.sched_getaffinity(0)=={0,1,2,3}')
    added=R['SELECTORS'] if kind=='native' else ()
    extra=''
    for name in added:
        extra+='output=run(tests,*'+repr(['--exact',name,'--test-threads=1'])+')\n'
        extra+='assert '+repr('test '+name+' ... ok')+' in output.splitlines() and "1 passed; 0 failed; 0 ignored" in output,output\n'
        extra+='additional_tests['+repr(name)+']=output\n'
    if extra:s=once(s,'\ncompiled={}','\n'+extra+'\ncompiled={}')
    assert selected(s)==selected(original)|set(added)
    doc=copy.deepcopy(desc);doc['source_revision']=revision;doc['sources']=mapping
    doc['commands']=[[a.replace(str(OLDTREE),str(tree)) for a in argv] for argv in desc['commands']]
    assert doc['dependency_hashes']==desc['dependency_hashes'] and doc['compiler']==desc['compiler'] and doc['additional_env']==desc['additional_env']
    ast.parse(s)
    return s.encode(),encode(doc)
def admission(kind,target,unit):
    old,files,_,_=inherited(kind);s=files['admit.py'].decode()
    for a,b in [(old.name,target.name),('qa-foundation-'+old.name.removeprefix('horizon')+'.service',unit),
                (str(OLD_RELEASE.relative_to(V)),str(RELEASE.relative_to(V))),(OLD_RELEASE_SHA,RELEASE_SHA),
                ('212-91677935-retained-v998-'+kind+'-compile-','256-delivery-v1002-'+kind+'-compile-'),
                ('CPUS={20,21}','CPUS={0,1,2,3}'),('AllowedCPUs=20-21','AllowedCPUs=0-3'),
                ('CPUAffinity=20-21','CPUAffinity=0-3'),('own["AllowedCPUs"]=="20-21"','own["AllowedCPUs"]=="0-3"')]:s=once(s,a,b)
    assert all(x in s for x in ['RAM=6<<30','DISK=128<<20','MemorySwapMax=0',FITTER_SHA,PROJECT,'fitter[\'live\'](snapshot,KIT,CPUS,RAM,DISK)','project(basis)[1]==initial'])
    ast.parse(s);return s.encode()
def gate(tree,revision,published,approved):
    operator_refs={str(p.relative_to(HERE.parents[2])):sha(p.read_bytes()) for p in HERE.glob('*.py')}
    return f'''BUILD_REV={revision!r}
PUBLISHED_REV={published!r}
BUILD_TREE=Path({str(tree)!r})
APPROVED={approved!r}
REVIEWER=Path({str(HERE/'review.py')!r})
REVIEWER_SHA={ref(HERE/'review.py')['sha256']!r}
OPERATOR_SOURCES={operator_refs!r}
def current_sources():
 assert __debug__ and os.geteuid()==0
 assert hashlib.sha256((BASE/'prepared-kits.json').read_bytes()).hexdigest()==APPROVED
 assert hashlib.sha256(Path({str(RELEASE)!r}).read_bytes()).hexdigest()=={RELEASE_SHA!r}
 assert hashlib.sha256(REVIEWER.read_bytes()).hexdigest()==REVIEWER_SHA
 module=runpy.run_path(str(REVIEWER))
 checked=module['configure'](BUILD_TREE,BUILD_REV,PUBLISHED_REV)
 tip=checked['result']['published_revision']
 assert module['blobs'](BUILD_TREE,tip,OPERATOR_SOURCES)==OPERATOR_SOURCES
 return checked

'''
def operators(base,tree,revision,published,approved):
    q=pinned(AUDIT/'qualify.py','95fe64b2e005d4cb4dec148dd793f67195b61271ddebc6d1cb8fb461e7e8d623').decode()
    s=pinned(AUDIT/'seal-kits.py','5795c65b390ffe7844d896acab0047bd1479bfa46cebef4aa4d955600e8ccfaa').decode()
    generated={}
    for name,body in [('qualify.py',q),('seal-kits.py',s)]:
        body=once(body,str(AUDIT),str(base))
        begin=body.index("BUILD_REV=");end=body.index('def strings(' if name=='qualify.py' else 'def ref(',begin)
        body=body[:begin]+gate(tree,revision,published,approved)+body[end:]
        body=once(body,"{'native','collector','fleet'}","{'native','fleet'}")
        if name=='qualify.py':
            body=once(body," assert set(prepared)=={'native','fleet'}"," assert set(prepared)=={'native','fleet'}\n assert sys.argv[1:] in (['native'],['fleet'],['native','fleet'])")
            body=once(body,"/var/lib/jetstreamer/horizon231-99950049-controls-strict-v997-dec12-v1-fleet/native-registry-tests.json",str(REGISTRY))
            body=once(body,'bdff272b220d837b6a3bd9123d442b93fb6d9bf47dfdfc4842b9c76ce08c2347',REGISTRY_SHA)
            body=once(body,"assert len(old_registry['selectors'])==73 and len(selectors)==78","assert len(old_registry['selectors'])==78 and len(selectors)==88")
            begin=body.index("  if kind=='collector':");end=body.index("  donor=bound(row['donor_acceptance'])",begin)
            body=body[:begin]+"  assert b['source_revision']==revision and b['tests_passed'] and '0 failed;' in b['suite']\n  result=dict(b,launch=launch,native_build=proof,pid1_success=cursor)\n"+body[end:]
            body=once(body,"  if kind=='collector':\n   assert b['source_manifest']==ref(kit/'sources.json')\n  else:\n   assert b['inputs']==ref(kit/'sources.json')","  assert b['inputs']==ref(kit/'sources.json')")
        else:
            body=once(body,'three reviewed canonical 212','two reviewed private 256')
            body=once(body,'781a680148b67bc884de682e48648ebeb7011d87bd6152a78780bd869d8952fd',approved)
            body=once(body,"loaded['CPUS']=={20,21}","loaded['CPUS']=={0,1,2,3}")
            body=once(body,"  assert ref(loaded['RELEASE'])=={'path': '"+str(OLD_RELEASE)+"', 'sha256': '"+OLD_RELEASE_SHA+"'}","  assert ref(loaded['RELEASE'])=="+repr(dict(path=str(RELEASE),sha256=RELEASE_SHA)))
        ast.parse(body);assert "kind=='collector'" not in body
        generated[name]=body.encode()
    return generated
def prepare(tree,revision,published,base,stem):
    tree=Path(tree);base=Path(base)
    assert base.is_absolute() and base.parent.resolve()==base.parent and not base.exists()
    assert stem=='horizon256-delivery-controls-v1002-dec12-v1'
    proof=R['review'](tree,revision,published)
    release=json.loads(pinned(RELEASE,RELEASE_SHA));assert release['build']==ref(RELEASE.parent/'accepted-build.json')
    registry=json.loads(pinned(REGISTRY,REGISTRY_SHA));assert len(registry['selectors'])==78 and registry['native_acceptance']==release['build']
    pinned(FITTER,FITTER_SHA)
    rows={};data={};checks={}
    for kind in ('native','fleet'):
        old,files,desc,accepted=inherited(kind)
        paths=set(desc['sources'])|set(git(tree,'ls-files','--',*ROOTS).decode().splitlines())
        mapping=R['blobs'](tree,revision,paths,checkout=True)
        assert set(accepted['source_hashes'])<=set(mapping)
        target=V/(stem+'-'+kind);unit='qa-foundation-'+target.name.removeprefix('horizon')+'.service'
        build,source=actor(kind,tree,revision,target,unit,mapping)
        bundle={'admit.py':admission(kind,target,unit),'build.py':build,'sources.json':source,'account_controller.py':files['account_controller.py']}
        plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(target),members=[dict(name=n,source=str(base/kind/n),sha256=sha(b),mode=0o444) for n,b in bundle.items()])
        bundle['deployment-plan.json']=encode(plan);data[kind]=bundle
        rows[kind]=dict(kit=str(target),unit=unit,worktree=str(tree),source_revision=revision,published_revision=published,
            donor_acceptance=ref(old/'accepted-build.json'),maximum_seconds=180 if kind=='native' else 240,
            additional_tests=[dict(name=n,ignored=False) for n in R['SELECTORS']] if kind=='native' else [],
            plan=dict(path=str(base/kind/'deployment-plan.json'),sha256=sha(bundle['deployment-plan.json'])))
        checks[kind]=dict(source_count=len(mapping),donor_additional_selectors=len(accepted['additional_exact_tests']),new_selectors=len(rows[kind]['additional_tests']),dependencies=34,compiler_vectors=3)
    approved=sha(encode(rows));helpers=operators(base,tree,revision,published,approved)
    report=dict(schema='foundation-256-inert-controls-kits-v1',source=proof,checks=checks,prepared_sha256=approved,admission_release=ref(RELEASE),registry=ref(REGISTRY),fitter=ref(FITTER),physical_cpus=[0,1,2,3],excluded_siblings=[64,65,66,67],memory_bytes=6<<30,persistent_growth_bytes=128<<20,serial_maximum_seconds=[180,240],sealed=False,described=False,compiler_started=False,fit_performed=False,publication_authorized=False)
    return rows,data,helpers,report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build-tree',type=Path,required=True);p.add_argument('--build-revision',required=True);p.add_argument('--published-revision',required=True);p.add_argument('--stage',type=Path,required=True);a=p.parse_args()
    rows,data,helpers,report=prepare(a.build_tree,a.build_revision,a.published_revision,a.stage,'horizon256-delivery-controls-v1002-dec12-v1')
    a.stage.mkdir(mode=0o700)
    def put(path,body):
        with path.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(body);f.flush();os.fsync(f.fileno())
    for kind,bundle in data.items():
        folder=a.stage/kind;folder.mkdir(mode=0o700)
        for name,body in bundle.items():put(folder/name,body)
    for name,body in helpers.items():put(a.stage/name,body)
    put(a.stage/'prepared-kits.json',encode(rows));put(a.stage/'review.json',encode(report))
    print(json.dumps(dict(prepared=ref(a.stage/'prepared-kits.json'),review=ref(a.stage/'review.json'),sealed=False,compiler_started=False)))
if __name__=='__main__':main()
