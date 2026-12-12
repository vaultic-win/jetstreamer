"""Prepare the isolated retained229 compiler kits and the existing root qualification entry points."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

V = Path('/var/lib/jetstreamer')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
UNION_STAGE = AUDIT/'212-264-266-union-controls-build-dec12-v1'
OP = Path('scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_retained')
PINS = {
    'native': ('corrective', '33ed45366948f4423a310a9b32d8075dc29f28067d5e97126698007b57e85e80',
               'e3faea774ee12e912ca41079c04471f8231055986b391a618bef90ce4e7b851e'),
    'collector': ('union-controls','5335df7604c7fb4fa41de2ef85df4bddc38a2524ef9c410868172e268c182aa4',
                  '5fa7d9a29928ccc09e0503c2089e98a575efdf9bb33e299dc72f2bec68c731f2'),
    'fleet': ('corrective','2f5399f47c69c2e073b4b8ba2cce16f963672d26344b030d88978d41748b2ae8',
              'e2b696f96c6629aa6901938cf8fb713d485891f59cab3760b7d29c9b757b4bf1'),
}
ADMITTER = V/'horizon212-264-266-corrective-fleet-build-dec12-v1'
RELEASE = V/'horizon212-264-266-corrective-native-build-dec12-v1/native-roster-release.json'
RELEASE_SHA = 'f68f2f1e571c92634e232f990469570f02c0435e485d2443cbe5c61d0c285e16'
REGISTRY_SHA = 'a694da1f52d216632982ac73778319e9cd1f85c1426a25e67d9ab821da0fd49a'
GENERATION = 'horizon229-98994104-retained-controls-{}-build-dec12-v1'
SEAL_SHA = '89506ec5e750965adf0b4922b753240944d8a4ad6d45ca4eb1d79fa62e36623c'
QUALIFY_SHA = '14531f3276d35b2e59bed0568c998e4e439e0f35d4db57d3f4a11e475ac22e1f'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(p, digest):
    data=p.read_bytes()
    assert p.resolve(strict=True)==p and sha(data)==digest,p
    return data


def put(path, data):
    if not isinstance(data,(bytes,str)):
        data=json.dumps(data,indent=2,sort_keys=True)+'\n'
    if isinstance(data,str):
        data=data.encode()
    with path.open('xb') as out:
        os.fchmod(out.fileno(),0o400)
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    return dict(path=str(path),sha256=sha(data))


def one(s, old, new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)


def fn(s,name):
    return ast.dump(next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))


def member(kit, seal, name):
    entry,=(m for m in seal['members'] if m['name']==name)
    return load(kit/name,entry['sha256'])


def build_text(base,kind,tests,extra):
    # Every inherited selector stays in the donor suites; each new selector also gets a named transcript.
    if kind in ('native','fleet'):
        hook = 'coverage_names=sorted(sources)'
        source_lines = 'for name in '+repr(extra)+':\n    sources[name]=sh(tree/name)\n'
        body=''
        for t in tests:
            args=['--exact',t['name'],'--test-threads=1']+(['--ignored'] if t['ignored'] else [])
            body+="name="+repr(t['name'])+"\noutput=run(tests,*"+repr(args)+")\n"
            body+="assert ('test '+name+' ... ok') in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output\nadditional_tests[name]=output\n"
        base=one(base,'\ncompiled={}','\n'+body+'\ncompiled={}')
    else:
        hook='    coverage_names=sorted(sources)'
        source_lines='    for name in '+repr(extra)+':\n        sources[name]=ref(CHECKOUT/name)["sha256"]\n'
        # Existing retained selectors occur in both the donor and the requested manifest.
        base=one(base,'\ndef ref(path):','\nTESTS=tuple(dict.fromkeys((*TESTS,*'+repr([v['name'] for v in tests])+')))\ndef ref(path):')
        marker='(["--ignored"] if name in ['
        base=one(base,marker,marker+', '.join(repr(t['name']) for t in tests if t['ignored'])+', ')
    return one(base,hook,source_lines+hook)


def admit_text(raw,stage,kind,revision):
    unit=f'qa-foundation-229-98994104-retained-controls-{kind}-build-dec12-v1.service'
    s=raw.replace(ADMITTER.name,stage.name).replace('qa-foundation-212-264-266-corrective-fleet-build-dec12-v1.service',unit)
    s=s.replace('horizon262-foundation-roster-corrective-fleet-compile-',f'horizon262-foundation-roster-retained229-{kind}-compile-')
    s=one(s,'DURATION=240','DURATION='+str(240 if kind=='fleet' else 180))
    if kind=='fleet':
        s=one(s,"'1064335e1d42da6bddb88ccd4eb59205b498ec4d'",repr(revision))
        s=one(s,str(RELEASE.parent.name)+'/native-roster-release.json',GENERATION.format('native')+'/native-roster-release.json')
    else:
        start=s.index("    registry=KIT/'native-registry-tests.json'")
        end=s.index('    release=json.loads(RELEASE.read_bytes())',start)
        s=s[:start]+'    assert ref(RELEASE)["sha256"]=='+repr(RELEASE_SHA)+'\n'+s[end:]
    assert fn(s,'live')==fn(raw,'live')
    return unit,s


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--checkout',type=Path,required=True)
    ap.add_argument('--revision',required=True)
    ap.add_argument('--stage',type=Path,required=True)
    a=ap.parse_args()
    assert __debug__ and os.geteuid()==0
    tree,stage,revision=a.checkout,a.stage,a.revision
    assert tree.is_absolute() and tree.resolve(strict=True)==tree
    assert stage.is_absolute() and stage.parent.resolve(strict=True)==stage.parent and not stage.exists()
    def git(*args):
        return subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',tree,*args])
    assert re.fullmatch('[0-9a-f]{40}',revision) and git('rev-parse','HEAD').decode().strip()==revision and not git('status','--porcelain')
    manifest=json.loads(git('show',revision+':'+str(OP/'prepared/control-selectors.json')))
    assert manifest['schema']=='foundation229-98994104-retained-control-selectors-v1'
    load(RELEASE, RELEASE_SHA)
    load(ADMITTER/'native-registry-tests.json', REGISTRY_SHA)
    admit_seal=json.loads(load(ADMITTER/'deployment-seal-receipt.json',PINS['fleet'][2]))
    base=member(ADMITTER,admit_seal,'admit.py').decode()
    stage.mkdir(mode=0o700)
    prepared={}
    for kind,(group,digest,seal_sha) in PINS.items():
        donor=V/f'horizon212-264-266-{group}-{kind}-build-dec12-v1'
        seal=json.loads(load(donor/'deployment-seal-receipt.json',seal_sha))
        accepted=json.loads(load(donor/'accepted-build.json',digest))
        assert accepted['tests_passed'] and accepted['pid1_success']
        build=member(donor,seal,'build.py').decode()
        donor_manifest=json.loads(member(donor,seal,'sources.json'))
        checkout,=re.findall(r"^(?:tree|CHECKOUT)\s*=\s*Path\(['\"]([^'\"]+)['\"]\)",build,re.MULTILINE)
        oldunit=runpy.run_path(str(donor/'admit.py'))['UNIT']
        kit=V/GENERATION.format(kind)
        unit,admit=admit_text(base,kit,kind,revision)
        folder=stage/kind
        folder.mkdir(mode=0o700)
        oldrev=accepted['source_revision']
        tests=[dict(name=row['selector'],ignored=row['ignored']) for row in manifest[kind]]
        extra=sorted(set(git('diff','--name-only',oldrev,revision,'--','tools/horizon266-overlap-compare','tools/singleton211-launch','jetstreamer-r2/src',str(OP)).decode().splitlines()))
        assert all((tree/n).is_file() for n in extra)
        build=build_text(build.replace(str(donor),str(kit)).replace(donor.name,kit.name).replace(oldunit,unit).replace(checkout,str(tree)).replace(oldrev,revision),kind,tests,extra)
        ast.parse(build)
        parts={n:put(folder/n,member(ADMITTER,admit_seal,n)) for n in ('auxiliary.py','prepare-230.py','controller227.py','controller227-binding.json','account_controller.py')}
        parts['build.py']=put(folder/'build.py',build)
        parts['admit.py']=put(folder/'admit.py',admit)
        # Describe runs before the compiled donor's invocation/admission check. It hashes sources and flags only.
        desc=json.loads(subprocess.check_output(['/usr/bin/python3','-IB',str(folder/'build.py'),'--describe']))
        assert desc.get('revision',desc.get('source_revision'))==revision
        deps=desc['dependency_hashes'];assert deps==donor_manifest['dependency_hashes']
        assert desc['commands']==[[s.replace(checkout,str(tree)) for s in cmd] for cmd in donor_manifest['commands']]
        sources=desc.get('sources',desc.get('source_paths'))
        assert set(accepted['source_hashes']) | set(extra)<=set(sources)
        assert all(sources[n]==sha(git('show',revision+':'+n)) for n in extra)
        parts['sources.json']=put(folder/'sources.json',desc)
        live=runpy.run_path(str(folder/'admit.py'))
        assert live['UNIT']==unit and live['KIT']==kit and live['CPUS']=={38,39} and live['RAM']==6<<30 and live['DISK']==128<<20
        assert live['RELEASE']==(V/GENERATION.format('native')/'native-roster-release.json' if kind=='fleet' else RELEASE)
        plan=put(folder/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),
            members=[dict(name=k,source=v['path'],sha256=v['sha256'],mode=0o444) for k,v in parts.items()]))
        prepared[kind]=dict(kit=str(kit),unit=unit,worktree=str(tree),source_revision=revision,plan=plan,maximum_seconds=live['DURATION'],
            donor_acceptance=dict(path=str(donor/'accepted-build.json'),sha256=digest),additional_tests=tests)
    prep=put(stage/'prepared-kits.json',prepared)
    seal=load(UNION_STAGE/'seal-kits.py',SEAL_SHA).decode().replace(str(UNION_STAGE),str(stage))
    seal=re.sub(r"(?m)^PREPARED_SHA='[0-9a-f]{64}'$","PREPARED_SHA="+repr(prep['sha256']),seal)
    before='  assert ref(loaded[\'RELEASE\'])=='
    line,=(x for x in seal.splitlines() if x.startswith(before))
    replace="  if kind=='fleet': assert loaded['RELEASE']==Path(prepared['native']['kit'])/'native-roster-release.json'\n  else: assert ref(loaded['RELEASE'])=="+repr(dict(path=str(RELEASE),sha256=RELEASE_SHA))
    seal=one(seal,line,replace)
    qualify=load(UNION_STAGE/'qualify.py',QUALIFY_SHA).decode().replace(str(UNION_STAGE),str(stage))
    qualify=re.sub(r'(?m)^REGISTRY_DONOR=.*$',"REGISTRY_DONOR=Path("+repr(str(ADMITTER/'native-registry-tests.json'))+")",qualify)
    qualify=re.sub(r'(?m)^REGISTRY_SHA=.*$',"REGISTRY_SHA="+repr(REGISTRY_SHA),qualify)
    for name,text in [('seal-kits.py',seal),('qualify.py',qualify)]:
        ast.parse(text)
        print(json.dumps(put(stage/name,text)))
    print(json.dumps(prep))


if __name__ == '__main__':
    main()
