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
ROLES=('native','fleet')
PREFIX='horizon227-98265248-replay-build-dec13-v1-'
PREVIOUS='horizon229-99001853-controls-v1029-dec13-v1-'
PARENT=D+'epoch229_99001853_retained/prepared/'
ROOTS={'native':'horizon-native262-foundation-roster','fleet':'jetstreamer-r2'}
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


def expected(kind,previous,overlay):
    """Only the native test uses include_bytes! on source-preparation.json."""
    maps={}
    assert set(previous)==({LIB,TEST,'horizon-native262-foundation-roster.d'} if kind=='native'
                            else {LIB,'reader-tests.d','jetstreamer-r2.d'})
    assert set(overlay['changes'])==set(X['CHANGED'])
    assert overlay['new_module']['path']==NEW and overlay['test_fixture']==dict(path=DATA,sha256=DATA_SHA)
    for dep,src in previous.items():
        m=src.copy()
        assert not {DATA,NEW}&m.keys()
        for name in set(X['CHANGED'])&src.keys():
            assert m[name]==(R['ROOTS'][DONOR] if name==R['ROSTER'] else R['ORIGINAL'][name])
            m[name]=overlay['paths'][name]['compiled_sha256']
        assert (R['ROUTES'] in m)==(dep in (LIB,TEST))==(R['ROSTER'] in m)
        if R['ROUTES'] in m:
            m[NEW]=overlay['new_module']['sha256']
        if dep==TEST:
            m[DATA]=DATA_SHA
        maps[dep]=m
    assert len(combine(maps))=={'native':347,'fleet':717}[kind]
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
    assert accepted['per_depfile_source_hashes']==maps
    assert accepted['source_hashes']==combine(maps)
    executed(accepted['additional_exact_tests'],names)
    assert 'test result: ok.' in accepted['suite'] and '0 failed;' in accepted['suite']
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
    assert launch['admission']==a['admission'] and admission['source']==a['inputs']
    owner=launch['owner']
    assert owner['ControlGroup']=='/system.slice/'+unit(kit) and int(owner['MainPID'])>1
    assert owner['AllowedCPUs']=='8-11' and owner['MemoryMax']==str(6<<30) and owner['MemorySwapMax']=='0'
    binding(a['native_build'],kit/'output/build.json')
    for key,file in [('launch','launch.json'),('admission','admission.json'),('inputs','sources.json')]:
        binding(a[key],kit/file)


def compiler(role,reference,revision,maps,names,donor=False):
    kit=path_for(role,PREVIOUS if donor else PREFIX)
    a=bound(binding(reference,kit/'accepted-build.json'))
    validate_map(role,a,maps,names,revision)
    binding(a['artifact'],kit/'output'/ROOTS[role])
    launch=bound(a['launch'])
    admission=bound(a['admission'])
    dep=bound(a['inputs'])
    assert dep['source_revision']==revision
    assert len(dep['commands'])==3 and len(dep['dependency_hashes'])==34
    assert a['source_hashes'].items()<=dep['sources'].items()
    receipt=ref(kit/'verified-drain.json')
    if donor:assert receipt['sha256']==DRAINS[role]
    drain=bound(receipt)
    compiler_identity(kit,a,launch,admission,drain)
    build=bound(a['native_build'])
    assert all(a[k]==v for k,v in build.items())
    check(a['artifact'])
    return a,dep,dict(acceptance=reference,drain=receipt,admission=a['admission'],launch=a['launch'],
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
    c=bound(binding(donor['builds']['collector'],BASE/(PREVIOUS+'collector')/'accepted-build.json'))
    assert c['source_revision']==DONOR and c['tests_passed'] is True and c['publication_authorized'] is False
    assert len(c['source_hashes'])==154 and len(c['additional_exact_tests'])==368
    assert not (set(c['source_hashes'])&set(X['CHANGED']))
    assert not ({NEW,DATA}&c['source_hashes'].keys())
    assert c['source_hashes']==combine(c['compiled_depfiles'])
    executed(c['additional_exact_tests'],set(c['additional_exact_tests']))
    previous=bound(record(BASE/(PREVIOUS+'collector')/'verified-drain.json',DRAINS['collector']))
    assert previous['invocation_id']==c['invocation_id'] and previous['physically_drained'] is True
    assert previous['pid1_success']==c['pid1_success'] and c['pid1_success']
    assert previous['launch']==c['launch'] and previous['publication_authorized'] is False
    all_maps=combine({**{kind:v[0]['source_hashes'] for kind,v in validated.items()},'collector':c['source_hashes']})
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
        maps=expected(kind,before['per_depfile_source_hashes'],overlay)
        tests={t[0] for t in R['SELECTORS'][kind]}
        assert not tests&before['additional_exact_tests'].keys()
        names=tests|before['additional_exact_tests'].keys()
        current,spec,receipts[kind]=compiler(kind,new_refs[kind],revision,maps,names)
        assert spec['additional_env']==env(runtime,desc['additional_env'])
        assert spec['dependency_hashes']==desc['dependency_hashes'] and spec['compiler']==desc['compiler']
        assert bound(current['admission'])['roster_release']==donor['release']
        builds[kind]=current
    assert builds['native']['invocation_id']!=builds['fleet']['invocation_id']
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
