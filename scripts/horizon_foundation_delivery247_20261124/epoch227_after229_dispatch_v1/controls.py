"""Receipt verification for the retained E227 consumer builds. Never start a compiler."""
from pathlib import Path
import json
import re
import runpy

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/'overlay.py'))
L=runpy.run_path(str(HERE/'launch.py'))
R=X['R']
for name in ('git','blob','blobs','DONOR','RESTORED','OPERATOR','SHA','NEW','DATA','DATA_SHA','D','REPO'):
    globals()[name]=X[name]
for name in ('bound','check','ref','binding','BASE'):
    globals()[name]=L[name]
ROLES=('native','collector','fleet')
E=X['E']
PREFIX='horizon227-98265248-replay-build-dec13-v1-'
PREVIOUS='horizon229-99001853-controls-v1029-dec13-v1-'
PARENT=D+'epoch229_99001853_retained/prepared/'
ROOTS={'collector':'horizon266-overlap-compare','native':'horizon-native262-foundation-roster','fleet':'jetstreamer-r2'}
V4='horizon231-99958116-controls-v1023-dec13-v4-'
HISTORY={'native':'1ee01be8afc44f8d73ce0c068a2134b729401429740604bb3f8cd69aeba45883',
         'fleet':'649e384b130e8983fa82ed5f49620687f7f87e80197999e24a3c603ebe47292d'}
GUARD_SHA='bd2f884907332c2c2fe9f09cf059faed60c94c5030d44e0f2873c538e04433ac'
DRIVER_BINDINGS=('profile','guard','guard_acceptance')
RELEASE_NAME='native-roster-release.json'
E229=dict(builds={k:dict(path=str(BASE/(PREVIOUS+k)/'accepted-build.json'),sha256=digest) for k,digest in {
    'native':'ece92f40c291fdc41e4e187f8251e4677576fd95d16d6a5bb76d9c1f7a48e84f',
    'collector':'c8ccaa1fbeaff137bf8e6380838c3953405530399745c5933fc1c06a63ee54f8',
    'fleet':'bdd4cab2fa0c5feae6f2a0587d795ed6c16aa50f2580faa1b0cb9f7a3e7377e4'}.items()},
    release=dict(path=str(BASE/(PREVIOUS+'native')/RELEASE_NAME),
        sha256='e18578971004ce5377d3de30aab661b5a1f78d2d57093e31f6e82250687a60bc'))
DRAINS={'native':'f3310f8a3803e4a52ed387649cbf9f9ad767322a274da9903cbb835524cbd096',
        'collector':'03c2e45591ac231a067525a5cd4d0e3d1ca192b6f61cfd06855af61ca8595a5f',
        'fleet':'b6d73649120b845cf3e965b47eaf06d7c6e1e15fe1112431b8c37ef2e5dcd291'}
LIB='libhorizon_singleton211_launch.d'
TEST='roster-tests.d'
NATIVE_TEST='native262::foundation_roster::checkpoint227::retained98265248::tests::retained_98265248_revalidates_real_profile_and_both_namespace_paths'


def path_for(role,prefix=PREFIX):
    assert role in ROLES and prefix in (PREFIX,PREVIOUS,V4)
    return BASE/(prefix+role)


def unit(kit):
    return 'qa-foundation-'+kit.name.removeprefix('horizon')+'.service'


def record(path,digest):
    return binding(dict(path=str(path),sha256=digest),path)


def executed(tests,required):
    assert set(tests)==set(required)
    for name,text in tests.items():
        assert re.fullmatch(r'[a-zA-Z0-9_:]+',name)
        lines=text.splitlines()
        assert lines.count('running 1 test')==1
        assert lines.count('test '+name+' ... ok')==1,name
        assert sum(line.startswith('test result: ok. 1 passed; 0 failed; 0 ignored;') for line in lines)==1
        assert not any('FAILED' in line or line.endswith(' ... ignored') for line in lines)


def baseline(kind):
    """Reconstruct the exact E229 depfiles from the accepted V4 ones, before any E227 additions."""
    if kind=='collector':
        before=bound(E229['builds'][kind])
        assert len(before['additional_exact_tests'])==368 and len(before['source_hashes'])==154
        assert before['source_hashes']==combine(before['compiled_depfiles'])
        return before['compiled_depfiles'],set(before['additional_exact_tests'])
    old=bound(record(path_for(kind,V4)/'accepted-build.json',HISTORY[kind]))
    assert old['source_revision']==R['V4'] and old['tests_passed'] is True
    assert old['publication_authorized'] is False
    base=old['per_depfile_source_hashes']
    assert old['source_hashes']==combine(base)
    assert len(old['source_hashes'])=={'native':341,'fleet':712}[kind]
    manifest=json.loads(blob(DONOR,PARENT+'source-manifest.json'))
    assert manifest['private_donor']==R['V4']
    additions={k:v for k,v in manifest['additions'].items() if not k.startswith('tools/horizon266-overlap-compare/')}
    assert len(additions)==4 and blobs(DONOR,additions)==additions
    aliases=json.loads(blob(DONOR,X['MAP']))['paths']
    assert len(aliases)==14
    names=set(old['additional_exact_tests'])
    executed(old['additional_exact_tests'],names)
    names.update(row['selector'] for row in json.loads(blob(DONOR,PARENT+'control-selectors.json'))[kind])
    assert len(names)=={'native':216,'fleet':73}[kind]
    maps={}
    for dep,src in base.items():
        m=src.copy()
        for name in aliases.keys()&m.keys():
            assert m[name]==aliases[name]['donor_sha256']
            m[name]=aliases[name]['compiled_sha256']
        if R['N']+'/verification_handoff.rs' in m:
            assert not (set(additions)&set(m))
            m.update(additions)
        maps[dep]=m
    assert len(combine(maps))=={'native':345,'fleet':716}[kind]
    return maps,names


def combine(maps):
    merged={}
    for src in maps.values():
        assert src
        for name,digest in src.items():
            assert merged.setdefault(name,digest)==digest
    return merged


def depfiles(kind,record):
    return record['compiled_depfiles' if kind=='collector' else 'per_depfile_source_hashes']


def expected(kind,previous,overlay):
    maps={}
    if kind=='collector':
        deps={'generate-overlap-visitor.d','horizon266-overlap-compare.d','libjetstreamer_horizon.d','overlap-tests.d'}
    elif kind=='native':deps={LIB,TEST,'horizon-native262-foundation-roster.d'}
    else:deps={LIB,'reader-tests.d','jetstreamer-r2.d'}
    assert set(previous)==deps
    assert set(overlay['changes'])==set(X['CHANGED'])
    assert overlay['new_module']['path']==NEW and overlay['test_fixture']==dict(path=DATA,sha256=DATA_SHA)
    extras=overlay['extensions']
    for dep,src in previous.items():
        m=src.copy()
        assert not ({DATA,NEW}|extras.keys())&src.keys()
        for name in set(X['CHANGED'])&src.keys():
            assert m[name]==SHA(blob(DONOR,name)),name
            m[name]=overlay['paths'][name]['compiled_sha256']
        if kind=='collector':
            assert (E['COMPARE'] in m)==(E['MAIN'] in m)==(dep in ('horizon266-overlap-compare.d','overlap-tests.d'))
            if E['COMPARE'] in m:
                for key in ['MODULE','DATA']:m[E[key]]=extras[E[key]]
            if dep=='overlap-tests.d':m[E['FIXTURE']]=extras[E['FIXTURE']]
        else:
            assert (R['ROUTES'] in m)==(dep in (LIB,TEST))==(R['ROSTER'] in m)==(E['REGISTRY'] in m)
            if R['ROUTES'] in m:
                m[NEW]=overlay['new_module']['sha256']
                for key in ['PEER','VERIFY']:m[E[key]]=extras[E[key]]
            if dep==TEST:m[DATA]=DATA_SHA
        maps[dep]=m
    assert len(combine(maps))=={'native':349,'collector':157,'fleet':719}[kind]
    return maps


def publish_map(hashes,overlay):
    public={}
    for name,h in hashes.items():
        row=overlay['paths'].get(name)
        if row is not None:
            assert row['compiled_sha256']==h
            name=row['compiled_copy']
        assert name not in public
        public[name]=h
    return public


def validate_map(role,accepted,maps,names,revision):
    assert accepted['source_revision']==revision and re.fullmatch(r'[0-9a-f]{40}',revision)
    assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
    assert depfiles(role,accepted)==maps
    assert accepted['source_hashes']==combine(maps)
    executed(accepted['additional_exact_tests'],names)
    suite=accepted['retained_tests'] if role=='collector' else [accepted['suite']]
    assert suite and all('test result: ok.' in row and '0 failed;' in row and 'running 0 tests' not in row for row in suite)
    assert role in ROLES


def compiler_identity(kit,a,launch,admission,drain):
    iid=a['invocation_id']
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert drain['invocation_id']==launch['owner']['InvocationID']==iid
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    assert drain['build']==a['native_build'] and drain['launch']==a['launch']
    assert drain['pid1_success']==a['pid1_success'] and a['pid1_success']
    assert drain['unit']==admission['unit']==unit(kit)
    assert admission['publication_authorized'] is False
    assert launch['admission']==a.get('admission',launch['admission'])
    assert admission['source']==a.get('inputs',admission['source'])
    owner=launch['owner']
    assert owner['ControlGroup']=='/system.slice/'+unit(kit) and int(owner['MainPID'])>1
    assert owner['AllowedCPUs']=='8-11' and owner['MemoryMax']==str(6<<30) and owner['MemorySwapMax']=='0'
    binding(a['native_build'],kit/'output/build.json')
    binding(a['launch'],kit/'launch.json')
    binding(launch['admission'],kit/'admission.json')
    binding(admission['source'],kit/'sources.json')


def compiler(role,reference,revision,maps,names,donor=False):
    kit=path_for(role,PREVIOUS if donor else PREFIX)
    a=bound(binding(reference,kit/'accepted-build.json'))
    validate_map(role,a,maps,names,revision)
    binding(a['artifact'],kit/'output'/ROOTS[role])
    launch=bound(a['launch'])
    admission=bound(launch['admission'])
    dep=bound(admission['source'])
    collector=role=='collector'
    assert dep['revision' if collector else 'source_revision']==revision
    assert (len(dep['commands']),len(dep['dependency_hashes']))==((5,56) if collector else (3,34))
    assert a['source_hashes'].items()<=dep['source_paths' if collector else 'sources'].items()
    receipt=ref(kit/'verified-drain.json')
    if donor:assert receipt['sha256']==DRAINS[role]
    drain=bound(receipt)
    compiler_identity(kit,a,launch,admission,drain)
    build=bound(a['native_build'])
    if collector:
        assert build['compiled_checkout']==build['final_checkout']==revision
        assert build['admission']==launch['admission'] and build['source_manifest']==admission['source']
        assert build['commands']==dep['commands'] and build['producer_admitted'] is build['publication_authorized'] is False
        assert build['invocation_id']==a['invocation_id'] and build['artifact']==a['artifact']
        assert build['source_inputs']==a['source_hashes'] and build['per_depfile_source_inputs']==maps
        assert build['tests']==a['retained_tests'] and build['additional_exact_tests']==a['additional_exact_tests']
    else:assert all(a[k]==v for k,v in build.items())
    check(a['artifact'])
    return a,dep,dict(acceptance=reference,drain=receipt,admission=launch['admission'],launch=a['launch'],
        unit=drain['unit'],invocation_id=a['invocation_id'],pid1_success=a['pid1_success'],physically_drained=True)


def release_fields(reference,native_ref,native,revision,prefix):
    release=bound(binding(reference,path_for('native',prefix)/RELEASE_NAME))
    assert release==dict(schema='foundation-private-verification-roster-release-v1',
        build=native_ref,roster=native['artifact'],source_revision=revision,producer_admitted=False,publication_authorized=False)
    return release


def old_builds(donor,tip):
    assert donor==E229
    assert set(donor['builds'])=={'native','fleet','collector'}
    validated={}
    for kind in ROLES:
        maps,names=baseline(kind)
        validated[kind]=compiler(kind,donor['builds'][kind],DONOR,maps,names,True)
    assert validated['native'][0]['invocation_id']!=validated['fleet'][0]['invocation_id']
    release_fields(donor['release'],donor['builds']['native'],validated['native'][0],DONOR,PREVIOUS)
    assert len({t[0]['invocation_id'] for t in validated.values()})==3
    all_maps=combine({kind:v[0]['source_hashes'] for kind,v in validated.items()})
    assert len(all_maps)==885 and blobs(DONOR,all_maps)==all_maps
    aliases=json.loads(blob(DONOR,X['MAP']))['paths']
    public=publish_map(all_maps,dict(paths=aliases))
    assert blobs(tip,public)==public
    return validated


def runtime_refs(profile_sha,startup_sha,accepted_guard):
    assert accepted_guard==GUARD_SHA
    profile=record(L['PROFILE_PATH'],profile_sha)
    startup=record(L['STARTUP_PATH'],startup_sha)
    guard_acceptance=record(L['GUARD_BUILD']/'accepted-build.json',accepted_guard)
    guard=bound(guard_acceptance)['guard']
    body=bound(profile)
    L['profile_fields'](body,startup,guard_acceptance,guard,bound(L['PREREQS']))
    _,_,dependencies=L['qualified_assets'](body,startup)
    return dict(profile=profile,startup_fixture=startup,guard_acceptance=guard_acceptance,guard=guard,
                dependencies=dependencies,prerequisites=L['PREREQS'])


def env(runtime,previous):
    additions={R['ENV'][key]:runtime[key]['sha256'] for key in DRIVER_BINDINGS}
    assert not additions.keys()&previous.keys() and len(previous)==3
    return dict(sorted({**previous,**additions}.items()))


def review_builds(overlay,revision,tip,runtime,donor,new_refs,release):
    assert set(new_refs)==set(ROLES)
    old=old_builds(donor,tip)
    builds={};receipts={}
    for kind in ROLES:
        before,desc,_=old[kind]
        maps=expected(kind,depfiles(kind,before),overlay)
        tests={t[0] for t in R['SELECTORS'][kind]}
        assert not tests&before['additional_exact_tests'].keys()
        names=tests|before['additional_exact_tests'].keys()
        current,spec,receipts[kind]=compiler(kind,new_refs[kind],revision,maps,names)
        if kind=='collector':
            for key in ('inputs','prior_commands','rustc','link'):assert spec[key]==desc[key]
        else:
            assert spec['additional_env']==env(runtime,desc['additional_env'])
            assert spec['compiler']==desc['compiler']
        assert spec['dependency_hashes']==desc['dependency_hashes']
        prior_root='/home/ubuntu/.jetstreamer-private/foundation229-99001853-controls-private-v1029-dec13'
        assert spec['commands']==[[arg.replace(prior_root,str(X['BUILD'])) for arg in cmd] for cmd in desc['commands']]
        assert bound(receipts[kind]['admission'])['roster_release']==donor['release']
        builds[kind]=current
    assert len({t['invocation_id'] for t in builds.values()})==3
    compiled=combine({role:row['source_hashes'] for role,row in builds.items()})
    assert blobs(revision,compiled)==compiled
    public=publish_map(compiled,overlay)
    assert blobs(tip,public)==public
    assert set(X['CHANGED'])|{NEW,DATA}<=compiled.keys()
    release_fields(release,new_refs['native'],builds['native'],revision,PREFIX)
    fleet=builds['fleet']
    prereq=bound(binding(fleet['native_registry_test_prerequisite'],path_for('fleet')/'native-registry-tests.json'))
    assert prereq['native_acceptance']==new_refs['native']
    return builds,receipts


def donor_from_report(reference):
    body=bound(reference)
    cfg=bound(body['configuration'])
    previous=cfg['after229_dispatches']
    assert body['controls']==previous['activation']['builds']==previous['builds']
    assert {k:cfg[k+'_acceptance'] for k in ('native','collector','fleet')}==body['controls']
    assert previous['review']['build']==DONOR and previous['review']['restored']==RESTORED
    assert E229==dict(builds=previous['builds'],release=previous['review']['release'])
    return E229


def cli(parser):
    parser.add_argument('--base',required=True)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--restored',required=True)
    parser.add_argument('--report',nargs=2,metavar=('PATH','SHA256'),required=True)
    parser.add_argument('--profile-sha',required=True)
    parser.add_argument('--startup-sha',required=True)
    parser.add_argument('--accepted-guard',required=True)


def context(args):
    assert args.profile_sha==L['PROFILE']['sha256'] and args.startup_sha==L['STARTUP']['sha256']
    for revision in (args.base,args.revision,args.restored):
        assert re.fullmatch('[0-9a-f]{40}',revision)
    tip=git('rev-parse','origin/account-updates').decode().strip()
    overlay=X['verify'](args.base,args.revision,args.restored,tip)
    assert git('rev-parse','HEAD',root=X['BUILD']).decode().strip()==args.revision
    assert not git('status','--porcelain','--untracked-files=all',root=X['BUILD'])
    runtime=runtime_refs(args.profile_sha,args.startup_sha,args.accepted_guard)
    report=record(*args.report)
    donor=donor_from_report(report)
    return dict(overlay=overlay,base=args.base,revision=args.revision,restored=args.restored,tip=tip,
                runtime=runtime,previous=donor,source_report=report)
