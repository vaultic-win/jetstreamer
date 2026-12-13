"""Prepare retained E227 native, collector and fleet qualification kits without starting a builder."""
import argparse
import ast
import copy
import json
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'controls.py'))
X,L,R=C['X'],C['L'],C['R']
for name in ('SHA','DONOR','PREVIOUS','PREFIX','ROLES','bound','ref','check','record','path_for','unit'):
    globals()[name]=C[name]
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
OLD=AUDIT/PREVIOUS.removeprefix('horizon').removesuffix('-')
BASE=AUDIT/PREFIX.removeprefix('horizon').removesuffix('-')
TREE=X['BUILD']
OLD_TREE=TREE.parent/'foundation229-99001853-controls-private-v1029-dec13'
PROJECT='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
V4_RELEASE=dict(path=str(path_for('native',C['V4'])/C['RELEASE_NAME']),
                sha256='f6c93bf185ed7e9cdbdce03a4ed8aa4cb64a7352c4195b5680771fd4f14fc92e')
V4_REGISTRY_SHA='7319a430588eb1806a65f6e8569590542a307a2892fc242058927d9beb828e60'
# Projected directly from the frozen E229 549474f8 donor. Verify the deployed bytes again.
PINS={
 'collector/account_controller.py':PROJECT,
 'collector/admit.py':'a14891de262459f0690c1b3f7ab41d72c42d8897eab1c3fba404033238778358',
 'collector/build.py':'f35c1f3c6b5df4c22e243e2d130337aae3b82490cc7b2d2e1199c36da69f78f3',
 'collector/sources.json':'8e2788e8eb5cb901be1f140ead12330b67a9463e762864d12a1bca0679f6e103',
 'native/account_controller.py':PROJECT,
 'native/admit.py':'7dbc64df3dbdab2915242f49d875daffba37507ee3025bb76aa1d9490ef55633',
 'native/build.py':'1b33b65fb455c4b53e6a399f28068c2695b04a17f58cfa283d9c62625a8b0afb',
 'native/sources.json':'0de37c5b4399723f56c74c6241d959f9f259724a365e80fda343bd5abf1b630e',
 'fleet/account_controller.py':PROJECT,
 'fleet/admit.py':'425c3289045ba3436607d69c5f07ffcf532b607089941f9c7d434b8058958301',
 'fleet/build.py':'a11053babfb5a70d7f12692b28fb9dc2ee38fcdf972749d3522c9be3e911b271',
 'fleet/sources.json':'636e0df3786d0b3b1d7a5b98f9901de7e5e07f90e8dd5dc3a0767aaf7c3858b3',
 'qualify.py':'8a04d3d113a038e61cd903742011f42979e17ecae3598c1ec798223bc1fb08b0',
 'seal-kits.py':'608380c57240d7883bf1b528796f1beb088ade051bdb35aca239a87b49fb56e9',
 'prepared-kits.json':'7f3c2566d5fc9ade09aeae02cfab0ff629918c143a48ca5db854dfd7cdca9fd4'}
ROOTS=('tools/horizon257-source-profile','tools/singleton211-launch','jetstreamer-r2/src',
       'jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124',
       'tools/horizon266-overlap-compare','jetstreamer-node/src/epoch227_checkpoint')


def encode(body):
    return (json.dumps(body,sort_keys=True,indent=2)+'\n').encode()


def once(text,a,b,count=1):
    assert text.count(a)==count,(a[:120],text.count(a),count)
    return text.replace(a,b)


def read(reference):
    raw=check(reference).read_bytes()
    assert 0<len(raw)<=16<<20 and SHA(raw)==reference['sha256']
    return raw


def templates():
    rows={}
    for name,h in PINS.items():
        folder,file=name.split('/') if '/' in name else (None,name)
        root=path_for(folder,PREVIOUS) if folder else OLD
        rows[name]=read(record(root/file,h))
    return rows


def binding(path,raw):
    return record(path,SHA(raw))


def tests(role):
    return [dict(name=name,ignored=ignored) for name,ignored in R['SELECTORS'][role]]


def role_row(role,ctx):
    previous=ctx['previous']
    kit=path_for(role)
    return dict(kit=str(kit),unit=unit(kit),worktree=str(TREE),source_revision=ctx['revision'],
           published_revision=ctx['restored'],admission_release=previous['release'],maximum_seconds=240 if role=='fleet' else 180,
           physical_cpus=[8,9,10,11],excluded_siblings=[72,73,74,75],memory_bytes=6<<30,persistent_bytes=128<<20,
           donor_acceptance=previous['builds'][role],additional_tests=tests(role),
           profile=ctx['runtime']['profile'],startup_fixture=ctx['runtime']['startup_fixture'])


def adapt_admission(origin,role,ctx,row):
    old=path_for(role,PREVIOUS)
    release=ctx['previous']['release']
    C['binding'](release,path_for('native',PREVIOUS)/C['RELEASE_NAME'])
    source=origin.decode()
    for a,b in ((old.name,Path(row['kit']).name),(unit(old),row['unit']),
                (V4_RELEASE['path'],release['path']),(V4_RELEASE['sha256'],release['sha256']),
                ('229-99001853-v1029-v1-'+role+'-compile-','227-98265248-replay-v1-'+role+'-compile-')):
        source=once(source,a,b)
    # Upstream acceptance may span multiple reports. Require the current report
    # to preserve exactly the same three E229 builds and release.
    step='        observer=json.loads(Path(basis["observer"]["path"]).read_bytes())'
    source=once(source,step,'''        cfg=receipt['configuration']
        assert ref(cfg['path'])==cfg
        configuration=json.loads(Path(cfg['path']).read_bytes())
        selected=configuration['after229_dispatches']
        assert receipt['controls']==selected['builds']==selected['activation']['builds']=='''+repr(ctx['previous']['builds'])+'''
        assert receipt['controls']=={k:configuration[k+'_acceptance'] for k in ('native','collector','fleet')}
        assert selected['review']['release']==ref(RELEASE) and selected['review']['build']=='''+repr(DONOR)+'''
        assert selected['review']['restored']=='''+repr(C['RESTORED'])+'''
        assert not basis['checkpoint_227_controllers'] and not basis.get('active_diagnostic_227_registration')
'''+step)
    assert "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)" in source and PROJECT in source
    assert L['FIT']['sha256'] in source and 'time_window(observer,now,DURATION)' in source
    assert 'CPUS={8,9,10,11}' in source and 'DURATION='+str(row['maximum_seconds']) in source
    assert "MemoryMax=6G" in source and "MemorySwapMax=0" in source and "PrivateNetwork=yes" in source
    ast.parse(source)
    return source.encode()


def coverage(paths):
    items=repr(sorted(paths))
    return ('assert set(sources) <= set('+items+')\nfor coverage_name in '+items+
            ':\n    sources[coverage_name]=ref(tree/coverage_name)["sha256"]\n')


def test_names(source):
    return {x.slice.value for x in ast.walk(ast.parse(source)) if isinstance(x,ast.Subscript)
       and isinstance(x.value,ast.Name) and x.value.id=='additional_tests' and isinstance(x.slice,ast.Constant)}


def adapt_collector(origin,spec,ctx,row,mapping,previous):
    assert spec['revision']==DONOR and len(spec['commands'])==5 and len(spec['dependency_hashes'])==56
    assert C['combine'](previous).items()<=spec['source_paths'].items()
    assert set(spec['source_paths'])<=set(mapping)
    required=C['expected']('collector',previous,ctx['overlay'])
    assert C['combine'](required).items()<=mapping.items()
    old=path_for('collector',PREVIOUS)
    updated=copy.deepcopy(spec)
    updated['revision']=ctx['revision']
    updated['source_paths']=mapping
    updated['commands']=[[arg.replace(str(OLD_TREE),str(TREE)) for arg in cmd] for cmd in spec['commands']]
    source=origin.decode()
    for a,b in ((str(old),row['kit']),(unit(old),row['unit']),(str(OLD_TREE),str(TREE)),(DONOR,ctx['revision'])):
        source=once(source,a,b)
    pre=next(line for line in source.splitlines() if line.startswith('    expected_joint='))
    assert ast.literal_eval(pre.split('=',1)[1])=={n:sorted(s) for n,s in previous.items()}
    source=once(source,pre,'    expected_joint='+repr({name:sorted(files) for name,files in sorted(required.items())}))
    old_names=repr(sorted(spec['source_paths']))
    source=once(source,old_names,repr(sorted(mapping)),2)
    extra=[]
    for item in row['additional_tests']:
        name=item['name']
        assert not item['ignored'] and name not in source
        extra.extend(['    output=command([str(harness)]+'+repr(['--exact',name,'--test-threads=1'])+',env).stdout',
                      '    full_results.append(output)',
                      '    assert '+repr('test '+name+' ... ok')+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output",
                      '    additional_tests['+repr(name)+']=output'])
    source=once(source,'    compiled={}','\n'.join(extra)+'\n    compiled={}')
    assert test_names(source)==test_names(origin)|{item['name'] for item in row['additional_tests']}
    assert row['unit'] in source and row['kit'] in source and row['worktree'] in source
    assert str(OLD_TREE) not in source and DONOR not in source
    return source.encode(),updated


def adapt_build(role,origin,spec,ctx,row,mapping,previous):
    if role=='collector':
        return adapt_collector(origin,spec,ctx,row,mapping,previous)
    assert spec['source_revision']==DONOR and len(spec['commands'])==3 and len(spec['dependency_hashes'])==34
    assert set(spec['sources'])<=set(mapping)
    assert C['combine'](previous).items()<=spec['sources'].items()
    assert C['combine'](C['expected'](role,previous,ctx['overlay'])).items()<=mapping.items()
    old=path_for(role,PREVIOUS)
    updated=copy.deepcopy(spec)
    updated['source_revision']=ctx['revision']
    updated['sources']=mapping
    updated['commands']=[[arg.replace(str(OLD_TREE),str(TREE)) for arg in command] for command in spec['commands']]
    updated['additional_env']=C['env'](ctx['runtime'],spec['additional_env'])
    source=origin.decode()
    for a,b in ((str(old),row['kit']),(unit(old),row['unit']),(str(OLD_TREE),str(TREE)),
                (DONOR,ctx['revision']),(coverage(spec['sources']),coverage(mapping))):
        source=once(source,a,b)
    pre=next(line for line in source.splitlines() if line.startswith('expected_joint='))
    assert ast.literal_eval(pre.split('=',1)[1])=={n:sorted(s) for n,s in previous.items()}
    required=C['expected'](role,previous,ctx['overlay'])
    source=once(source,pre,'expected_joint='+repr({name:sorted(files) for name,files in sorted(required.items())}))
    source=once(source,repr(spec['additional_env']),repr(updated['additional_env']),2)
    guard='assert json.loads((kit/\'sources.json\').read_bytes())==bound'
    for key in ('guard','guard_acceptance','startup_fixture','profile'):
        data=ctx['runtime'][key]
        source=once(source,guard,guard+'\nassert ref(Path('+repr(data['path'])+'))=='+repr(data))
    extra=''
    for item in row['additional_tests']:
        name=item['name']
        flags=['--exact',name,'--test-threads=1']+(['--ignored'] if item['ignored'] else [])
        extra+='output=run(tests,*'+repr(flags)+')\n'
        extra+='assert '+repr('test '+name+' ... ok')+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output\n"
        extra+='additional_tests['+repr(name)+']=output\n'
    source=once(source,'\ncompiled={}','\n'+extra+'\ncompiled={}')
    names={x['name'] for x in row['additional_tests']}
    old_names=test_names(origin)
    assert not names&old_names and test_names(source)==old_names|names
    assert row['unit'] in source and row['kit'] in source and row['worktree'] in source
    assert str(OLD_TREE) not in source and DONOR not in source and '{8,9,10,11}' in source
    return source.encode(),updated


def compare_compiled(role,previous,result,revision,ctx):
    assert ctx['revision']==revision and role in ROLES
    before,names=C['baseline'](role)
    C['validate_map'](role,previous,before,names,DONOR)
    maps=C['expected'](role,before,ctx['overlay'])
    names.update(item['name'] for item in tests(role))
    C['validate_map'](role,result,maps,names,revision)


def live_context(ctx):
    tip=C['git']('rev-parse','origin/account-updates').decode().strip()
    assert X['verify'](ctx['base'],ctx['revision'],ctx['restored'],tip)==ctx['overlay']
    assert C['git']('rev-parse','HEAD',root=TREE).decode().strip()==ctx['revision']
    assert not C['git']('status','--porcelain','--untracked-files=all',root=TREE)
    assert C['donor_from_report'](ctx['source_report'])==ctx['previous']
    for key in ('profile','startup_fixture','guard','guard_acceptance','prerequisites'):
        check(ctx['runtime'][key])
    for value in ctx['runtime']['dependencies'].values():check(value)
    return C['old_builds'](ctx['previous'],tip)


def review(plan):
    ctx=plan['configuration']
    donors=live_context(ctx)
    for k in ROLES:
        assert donors[k][2]==plan['history']['donors'][k]
        assert donors[k][0]['artifact']==bound(donors[k][2]['acceptance'])['artifact']
    return dict(request=plan,compare_compiled=lambda *args:compare_compiled(*args,ctx))


def generate_gate(approved,contract,ctx):
    source_paths={n:SHA((HERE/n).read_bytes()) for n in ('operators.py','controls.py','overlay.py','extensions.py','launch.py','../epoch227_98265248_controls/overlay.py','../epoch227_98265248_controls/replay_sources.py')}
    return f"""BUILD_REV={ctx['revision']!r}
PUBLISHED_REV={ctx['restored']!r}
BUILD_TREE=Path({str(TREE)!r})
APPROVED={approved!r}
CONTRACT={contract!r}
REVIEWER=Path({str(HERE)!r})
SOURCE_PINS={source_paths!r}
def current_sources():
 assert __debug__ and os.geteuid()==0
 for path,h in [(BASE/'prepared-kits.json',APPROVED),(BASE/'joint-review.json',CONTRACT)]:
  st=path.lstat()
  assert path.resolve(strict=True)==path and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
  assert hashlib.sha256(path.read_bytes()).hexdigest()==h
 for key,h in SOURCE_PINS.items():
  path=(REVIEWER/key).resolve(strict=True)
  assert path.resolve(strict=True)==path and hashlib.sha256(path.read_bytes()).hexdigest()==h
 module=runpy.run_path(str(REVIEWER/'operators.py'))
 expected=json.loads((BASE/'joint-review.json').read_bytes())
 return module['review'](expected)

"""


def generate_drivers(approved,contract,ctx,registry,templates):
    gate=generate_gate(approved,contract,ctx)
    output={}
    for name,marker in [('seal-kits.py','def ref('),('qualify.py','def strings(')]:
        s=templates[name].decode()
        s=s[:s.index('BUILD_REV=')]+gate+s[s.index(marker):]
        s=once(s,str(OLD),str(BASE))
        assert "{'native','collector','fleet'}" in s
        if name=='seal-kits.py':
            s=once(s,'E229 and four-dispatcher native, collector and fleet kits','retained E227 native, collector and fleet kits')
            s=once(s,PINS['prepared-kits.json'],approved)
            s=once(s,repr(V4_RELEASE),repr(ctx['previous']['release']))
        else:
            assert "order=['native','collector','fleet']" in s
            s=once(s,str(path_for('fleet',C['V4'])/'native-registry-tests.json'),registry['path'])
            s=once(s,V4_REGISTRY_SHA,registry['sha256'])
            s=once(s,"len(old_registry['selectors'])==168 and len(selectors)==177==168+len(prepared['native']['additional_tests'])",
                     "len(old_registry['selectors'])==177 and len(selectors)==186==177+len(prepared['native']['additional_tests'])")
        ast.parse(s)
        output[name]=s.encode()
    return output


def generate(ctx,old,manifest,registry,paths):
    assert all(SHA(manifest[n])==pin for n,pin in PINS.items())
    prepared={};values={}
    previous=json.loads(manifest['prepared-kits.json'])
    assert set(previous)=={'native','fleet','collector'}
    contract=dict(schema='foundation-227-98265248-consumer-qualification-v1',configuration=ctx,
        history={'donors':{role:old[role][2] for role in ROLES}},registry=registry,
        selectors=ctx['overlay']['selectors'],compiler_started=False,publication_authorized=False)
    for role in ROLES:
        prior,desc,proof=old[role]
        assert desc==json.loads(manifest[role+'/sources.json'])
        assert prior['source_revision']==DONOR and proof['acceptance']==ctx['previous']['builds'][role]
        row=role_row(role,ctx)
        mapping=paths[role]
        admission=adapt_admission(manifest[role+'/admit.py'],role,ctx,row)
        build,spec=adapt_build(role,manifest[role+'/build.py'],desc,ctx,row,mapping,C['depfiles'](role,prior))
        bundle={'admit.py':admission,'build.py':build,'sources.json':encode(spec),
                'account_controller.py':manifest[role+'/account_controller.py']}
        plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=row['kit'],
            members=[dict(name=n,mode=0o444,sha256=SHA(raw),source=str(BASE/role/n)) for n,raw in bundle.items()])
        bundle['deployment-plan.json']=encode(plan)
        row.update(plan=binding(BASE/role/'deployment-plan.json',bundle['deployment-plan.json']),
            descriptor=dict(sources=len(mapping),vectors=len(spec['commands']),dependencies=len(spec['dependency_hashes'])))
        prepared[role]=row
        values.update({role+'/'+n:v for n,v in bundle.items()})
    values['prepared-kits.json']=encode(prepared)
    values['joint-review.json']=encode(contract)
    approved=SHA(values['prepared-kits.json'])
    digest=SHA(values['joint-review.json'])
    drivers=generate_drivers(approved,digest,ctx,registry,manifest)
    values.update(drivers)
    return values,dict(aggregate_sha256=SHA(encode({n:SHA(v) for n,v in values.items()})),prepared=approved,
           review=digest,drivers={k:SHA(v) for k,v in drivers.items()},roles={k:r['descriptor'] for k,r in prepared.items()},
           activation=ctx['previous'],profile=ctx['runtime']['profile'],source_revision=ctx['revision'],
           native_tests=225,fleet_tests=74,collector_tests=377,collector_reused=False,compiler_started=False,publication_authorized=False)


def actual(ctx):
    manifest=templates()
    previous=live_context(ctx)
    registry=previous['fleet'][0]['native_registry_test_prerequisite']
    proof=bound(C['binding'](registry,path_for('fleet',PREVIOUS)/'native-registry-tests.json'))
    assert proof['source_revision']==proof['native_source_revision']==DONOR
    assert proof['native_acceptance']==ctx['previous']['builds']['native']
    assert proof['native_release']==ctx['previous']['release'] and proof['fleet_test_execution_claimed'] is False
    assert len(set(proof['selectors']))==len(proof['selectors'])==177
    assert set(proof['selectors'])<=previous['native'][0]['additional_exact_tests'].keys()
    files=set(C['git']('ls-files','--',*ROOTS,root=TREE).decode().splitlines())
    assert files
    paths={role:C['blobs'](ctx['revision'],files|previous[role][1]['source_paths' if role=='collector' else 'sources'].keys(),TREE) for role in ROLES}
    return generate(ctx,previous,manifest,registry,paths)


def store(values):
    assert os.geteuid()==0 and BASE.parent.resolve(strict=True)==BASE.parent
    assert not os.path.lexists(BASE)
    BASE.mkdir(mode=0o700)
    for role in ROLES:(BASE/role).mkdir(mode=0o700)
    for name,data in values.items():
        path=BASE/name
        with path.open('xb') as stream:
            os.fchmod(stream.fileno(),0o400)
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        assert read(binding(path,data))==data
    for directory in (BASE/'native',BASE/'fleet',BASE,BASE.parent):
        fd=os.open(directory,os.O_DIRECTORY|os.O_NOFOLLOW)
        try:os.fsync(fd)
        finally:os.close(fd)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    C['cli'](parser)
    parser.add_argument('mode',choices=('review','prepare'))
    parser.add_argument('--aggregate-sha')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0 and (args.mode=='prepare')==bool(args.aggregate_sha)
    os.umask(0o077)
    result,receipt=actual(C['context'](args))
    if args.mode=='prepare':
        assert receipt['aggregate_sha256']==args.aggregate_sha
        store(result)
    print(json.dumps(receipt,sort_keys=True))


if __name__=='__main__':main()
