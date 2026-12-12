"""Bind actual joint controls to the archived builds, published sources and one fresh report.

Callers independently prove the current remote tip. The three historical readers are byte pinned.
No file, Git, PID or service is inspected during import.
"""
from datetime import datetime
from pathlib import Path
import hashlib
import json
import re
import subprocess
import time

if not __debug__:
    raise SystemExit('assertions required')

V = Path('/var/lib/jetstreamer')
REPO = '/home/ubuntu/workspace/jetstreamer'
OBSERVATIONS = Path('/home/ubuntu/.codex/diagnostics')
STEM = 'joint-264-229-v1012-dec12-v3'
ROLES = ('native', 'collector', 'fleet')
KIT = {k:V/f'horizon-{STEM}-{k}' for k in ROLES}
ARTIFACT = dict(native='horizon-native262-foundation-roster', collector='horizon266-overlap-compare', fleet='jetstreamer-r2')
LEDGER = 'scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3/prepared/startup3-relocations.json'
FOCUSED = 'jetstreamer-r2/src/fleet/focused_foundation.rs'
# EXPECTED tuples cover counts, source map, individual depfile maps, ordered test names,
# immutable compiler manifest and offline compiler actor. No run result is preselected.
PRIVATE = 'af822499d0b938a3631be6de889aa9202b0f2d95'
RESTORED = 'e81bf57d79cf37e8c6c09ccb665a11be9e243d41'
ORIGINAL = 'a179dd774a1402ca65030a77be93fcac734f9ba5'
CORRECTED = '29b99d4e6031fe63e5b298ef412a6db1ae534a03'
BASE = '08ccafa13c70dfc19b8acee7709ef0a98117809d'
LEDGER_SHA = 'e96e21d71d03d5bb29d27fd2973147c89b054b7e0288b537c2ed7572ca7e0326'
HISTORY = {'collector': ('horizon230-99698428-joint-controls-v1008-dec12-v1-collector',
               'dc99be7c8c5cebfbc25de61fee3fded132e17658f471bfe5b1dd3d155a2a9097',
               '08724c8b4e2f98b66f6c5c486c94467c586edd32eb77dc50fec975ad098f69ec'),
 'fleet': ('horizon230-99698428-joint-controls-v1008-dec12-v1-fleet',
           '2953dbcadbc2137932396fad0881a00acd218465e215ac9748be67f3e6d8bc8f',
           '23ac74fd35b90952415493c8825e9bac20d9bfca510bf43fe7f4b73340b42b7e'),
 'memory': ('horizon-joint-memory-v1011-dec12-v1-fleet',
            'b5e1f97e44ed765ac4d838089a6e69ba45db235d4bf7172e74b407b0670bddca',
            'f393441d7dbf757e8f613fa7081d68b1bff48be85bc63b24c1a37ae03a327694'),
 'native': ('horizon230-99698428-joint-controls-v1008-dec12-v1-native',
            'a79741c5253a6c8ac8772d84baf1b1c806e97e6b8ebe494c70da692f6295f360',
            '531276e19fcdd0f50f73a90324c005804a8b3062b7994b79153f3e43f4f1eab7')}
EXPECTED = {'collector': (139,
               308,
               '979952ec2442b02a61641e6c9a361af33584233c2887d9045241d91b8ae94002',
               '253f0a89525b7e7ff9fe0e33f23544aaea398d4d0acc9c6810bb47d28e54f29c',
               '4635f0e7d300e5815d94287c5acd9219cf7807150afaef5268cde38712bb0747',
               'a20bbdc9cd440106677adb971e8305c286a9442831fd56a48a97f99b88f7e249',
               '6f7bc61326954bf7bad57b0c17cff9e42ac009f9e68d1d8a83f245f34b408c2d'),
 'fleet': (695,
           62,
           'bedadeec1a0499b45a2ef7e2bee7338645de07417b129e192752a8f57597dc33',
           'aaecf91d72ad4bdd918325a30c3c5cdeae338bfd0c259a108954ab93b9952454',
           '078c5abcc3510b804ccad7521414aceceb8b5c7b8e4fedf5e31562d49e6dd25c',
           '030de1a1ef12d201fb194159089dbf886a17e76546631f8e182811f051da7da0',
           '7637ef073e5986a9dcc969ee8341e9851a6968f9aa94bbea774a5e94940d7f70'),
 'native': (322,
            162,
            '3144e05872659a1c6f4cbc59612d2a7d5e7ddf7047640570fa6a691d34be2473',
            '57509cfdb75a7407b5c4bc72d5470cfb4dc5c8c7584dce9b639e4f40a38b5f11',
            'ce802c29ff8852fc0709e6f471df174758e45279bd13c7c7dcd71a8e92928929',
            'd53775d93f713c7b34ee34daec7d2e112193224eddb28a7a8c9fc50703153bc1',
            '2dd794bea3e6150b388de80956f33aa3319da5ce4cbafbe7e7658f7107663b08')}
REGISTRY = ('foundation-registry229-native-tests-prerequisite-v1',
 '525e213ba9bb3da3b72fad12d0d849ec40dcda4a468502e57f8a92798a3ac2d8')
PREVIOUS_RELEASE = {'path': '/var/lib/jetstreamer/horizon230-99698428-joint-controls-v1008-dec12-v1-native/native-roster-release.json',
 'sha256': 'ca6e3aff37d0939463fc6b7cc90633f640cd87753092be330c1a545df7c1bb46'}


def digest(x):
    return hashlib.sha256(x).hexdigest()


def fingerprint(x):
    return digest(json.dumps(x, sort_keys=True, separators=(',', ':')).encode())


def identifier(value, length=64):
    assert isinstance(value, str) and re.fullmatch('[0-9a-f]{%d}' % length, value) and int(value,16)
    return value


def link(path, sha):
    return {'path':str(path), 'sha256':identifier(sha)}


def arguments(native, collector, fleet, release, native_drain, collector_drain, fleet_drain):
    values=locals().copy()
    assert len(set(values.values()))==7
    result={'release':link(KIT['native']/'native-roster-release.json',release)}
    for role in ROLES:
        result[role]=link(KIT[role]/'accepted-build.json',values[role])
        key=role+'_drain'
        result[key]=link(KIT[role]/'verified-drain.json',values[key])
    return result


def checked(refs):
    assert arguments(**{k:r['sha256'] for k,r in refs.items()})==refs


def git(*args, data=None):
    return subprocess.check_output(['/usr/bin/git','--no-replace-objects','-c','safe.directory='+REPO,'-C',REPO,*args],
                                   input=data, env={'PATH':'/usr/bin:/bin','GIT_OPTIONAL_LOCKS':'0'}, timeout=60)


def blobs(revision, rows):
    identifier(revision,40)
    paths=sorted(rows)
    assert paths and all(re.fullmatch('[a-zA-Z0-9_./+@-]+',p) and not p.startswith(('/','-')) and '..' not in p.split('/') for p in paths)
    for start in range(0,len(paths),32):
        group=paths[start:start+32]
        raw=git('cat-file','--batch',data=''.join(revision+':'+p+'\n' for p in group).encode())
        i=0
        for name in group:
            end=raw.index(b'\n',i)
            oid,kind,length=raw[i:end].split()
            assert len(oid)==40 and kind==b'blob'
            i=end+1
            size=int(length)
            assert digest(raw[i:i+size])==rows[name],(revision,name)
            i+=size
            assert raw[i:i+1]==b'\n'
            i+=1
        assert i==len(raw)


def merge_rows(groups):
    result={}
    for rows in groups:
        for name,sha in rows.items():
            assert result.setdefault(name,sha)==sha
    return result


def verify_sources(tip, current, previous):
    identifier(tip,40)
    for lo,hi in [(ORIGINAL,CORRECTED),(CORRECTED,BASE),(BASE,PRIVATE),(PRIVATE,RESTORED),(RESTORED,tip)]:
        git('merge-base','--is-ancestor',lo,hi)
    record=git('show',RESTORED+':'+LEDGER)
    assert digest(record)==LEDGER_SHA
    aliases=json.loads(record)
    assert aliases['private']==PRIVATE and aliases['base']==BASE
    assert aliases['previous_live_copies_preserved'] is True and len(aliases['canonical'])==8
    compiled=merge_rows(current[k]['source_hashes'] for k in ROLES)
    original=merge_rows(previous[k]['source_hashes'] for k in ROLES)
    changed=previous['memory']['source_hashes']
    assert changed==previous['fleet']['source_hashes']|{FOCUSED:changed[FOCUSED]}
    assert original[FOCUSED]!=changed[FOCUSED]
    assert len(original)==849 and len(compiled)==852
    blobs(ORIGINAL,original)
    blobs(CORRECTED,original|changed)
    blobs(PRIVATE,compiled)
    old=original.copy()
    new=compiled.copy()
    for name,row in aliases['canonical'].items():
        assert new.pop(name)==row['sha256'] and row['compiled'] not in new
        new[row['compiled']]=row['sha256']
        assert old.pop(name)==row['previous_sha256']
        old[row['previous_copy']]=row['previous_sha256']
        old[name]=row['canonical_sha256']
    old[FOCUSED[:-3]+'_joint_memory_v1011.rs']=changed[FOCUSED]
    blobs(BASE,old)
    combined=merge_rows((old,new,{LEDGER:LEDGER_SHA}))
    for rev in {RESTORED,tip}:
        blobs(rev,combined)
    return len(compiled)


def validate_maps(role,b):
    assert b['source_revision']==PRIVATE and b['tests_passed'] is True and b['publication_authorized'] is False
    maps=b['compiled_depfiles' if role=='collector' else 'per_depfile_source_hashes']
    tests=b['additional_exact_tests']
    sources=b['source_hashes']
    assert EXPECTED[role][:5]==(len(sources),len(tests),fingerprint(sources),fingerprint(maps),fingerprint(sorted(tests)))
    assert merge_rows(maps.values())==sources
    for name,result in tests.items():
        assert result.splitlines().count('test '+name+' ... ok')==1
        assert '1 passed; 0 failed; 0 ignored' in result


def acceptance(role,reference,drain_ref,bound,ref,success,boot,current):
    root=Path(reference['path']).parent
    b=bound(reference)
    assert b['tests_passed'] is True and b['publication_authorized'] is False
    assert b['artifact']==ref(root/'output'/ARTIFACT[role])
    assert b['launch']==ref(root/'launch.json') and b['native_build']==ref(root/'output/build.json')
    launch=bound(b['launch'])
    assert launch['admission']==ref(root/'admission.json')
    admission=bound(launch['admission'])
    build=bound(b['native_build'])
    assert build['admission']==launch['admission'] and build['artifact']==b['artifact']
    assert build['publication_authorized'] is admission['publication_authorized'] is False
    done=bound(drain_ref)
    unit='qa-foundation-'+root.name.removeprefix('horizon').removeprefix('-')+'.service'
    iid=identifier(b['invocation_id'],32)
    assert done['unit']==unit==admission['unit'] and done['physically_drained'] is True
    assert done['publication_authorized'] is False and done['pid1_success']==b['pid1_success'] and b['pid1_success']
    assert done['launch']==b['launch'] and done['build']==b['native_build']
    own=launch['owner']
    assert own['ControlGroup']=='/system.slice/'+unit and int(own['MainPID'])>1
    assert done['invocation_id']==own['InvocationID']==build['invocation_id']==iid
    if current:
        validate_maps(role,b)
        assert own['AllowedCPUs']=='20-23' and own['MemoryMax']==str(6<<30) and own['MemorySwapMax']=='0'
        assert admission['roster_release']==PREVIOUS_RELEASE
        inputs=link(root/'sources.json',EXPECTED[role][5])
        assert admission['source']==inputs==ref(root/'sources.json')
        assert admission['actor']==link(root/'build.py',EXPECTED[role][6])==ref(root/'build.py')
        if role=='collector':
            assert build['source_manifest']==inputs and build['compiled_checkout']==build['final_checkout']==PRIVATE
            assert build['source_inputs']==b['source_hashes'] and build['per_depfile_source_inputs']==b['compiled_depfiles']
            assert build['tests']==b['retained_tests'] and build['additional_exact_tests']==b['additional_exact_tests']
            assert build['tests'] and all('test result: ok.' in t and '0 failed;' in t and 'running 0 tests' not in t for t in build['tests'])
        else:
            assert b==dict(build,launch=b['launch'],native_build=b['native_build'],pid1_success=b['pid1_success'])
            assert build['inputs']==inputs and '0 failed;' in build['suite']
    success(unit,iid,b['pid1_success'],boot)
    return b


PACKAGES={
    'cpu266.py':('epoch212_91677935_to_266_cpu','f9cf790ffa189ab74b94d7e4ea92ff37f67a254ee65852374b062335997b2d45'),
    'delivery_pair.py':('epoch212_91677935_delivery_transition','3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553'),
    'controls266.py':('epoch212_91677935_to_266','0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723'),
}


def predecessors(tip):
    """The sealed copies and original checkout use the same three pinned readers."""
    from types import SimpleNamespace
    import runpy
    here=Path(__file__).resolve().parent
    def reader(name):
        folder,pin=PACKAGES[name]
        source=f'scripts/horizon_foundation_delivery247_20261124/{folder}/{name}'
        path=here/name
        if not path.exists():
            path=here.parents[2]/source
        assert path.resolve(strict=True)==path and digest(path.read_bytes())==pin==digest(git('show',tip+':'+source))
        return SimpleNamespace(**runpy.run_path(str(path)))
    x,d,n=map(reader,PACKAGES)
    refs=x.arguments('445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5',
                     'd5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f',
                     '97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3')
    result=x.controls(d,n,tip,refs)
    assert result['checked_source']==tip and x.bindings(result)==refs
    assert len(result['ledger'])==9 and result['cpu_correction']['restored_inputs']==836 and result['reader_path_count']==77
    return result


def controls(refs,tip,bound,ref,success,boot):
    checked(refs)
    historical=predecessors(tip)
    prior={}
    ledger={}
    for generation,(root,a,d) in HISTORY.items():
        role='fleet' if generation=='memory' else generation
        accepted=link(V/root/'accepted-build.json',a)
        drained=link(V/root/'verified-drain.json',d)
        old=acceptance(role,accepted,drained,bound,ref,success,boot,False)
        assert old['source_revision']==(CORRECTED if generation=='memory' else ORIGINAL)
        prior[generation]=old
        ledger[generation]={'acceptance':accepted,'drain':drained}
    previous=bound(PREVIOUS_RELEASE)
    assert previous['build']==ledger['native']['acceptance'] and previous['roster']==prior['native']['artifact']
    builds={k:acceptance(k,refs[k],refs[k+'_drain'],bound,ref,success,boot,True) for k in ROLES}
    release=bound(refs['release'])
    assert release==dict(schema='foundation-private-verification-roster-release-v1',build=refs['native'],
                         roster=builds['native']['artifact'],source_revision=PRIVATE,producer_admitted=False,publication_authorized=False)
    registry=builds['fleet']['native_registry_test_prerequisite']
    assert registry==ref(KIT['fleet']/'native-registry-tests.json')
    suite=bound(registry)
    names=suite['selectors']
    assert (suite['schema'],fingerprint(names))==REGISTRY and len(set(names))==len(names)==123
    assert set(names)<=builds['native']['additional_exact_tests'].keys()
    assert suite['source_revision']==suite['native_source_revision']==PRIVATE and suite['native_launch']==builds['native']['launch']
    assert suite['native_release']==refs['release'] and suite['native_acceptance']==refs['native']
    assert suite['fleet_test_execution_claimed'] is False and suite['compiled_input_count']==322
    count=verify_sources(tip,builds,prior)
    return dict(checked_source=tip,controls={k:refs[k] for k in ROLES},release=refs['release'],roster=release['roster'],
                drains={k:refs[k+'_drain'] for k in ROLES},history=ledger,registry=registry,
                ledger=historical["ledger"],reader_path_count=77,original_sources=836,
                private=PRIVATE,restored=RESTORED,compiled_unique=count,publication_authorized=False)


def timestamp(value):
    stamp=datetime.fromisoformat(value.replace('Z','+00:00'))
    assert stamp.utcoffset().total_seconds()==0
    return stamp.timestamp()


def report_fields(reference,refs,completion,observer,fleet,now):
    checked(refs)
    path=Path(reference['path'])
    assert reference==link(path,reference['sha256'])
    match=re.fullmatch(r'horizon-foundation-seven-lane-v([1-9][0-9]+)',path.parent.name)
    assert path.parent.parent==OBSERVATIONS and path.name=='completion.json' and match and int(match[1])>=1014
    assert completion['controls']=={k:refs[k] for k in ('native','fleet')}
    assert completion['observer']['path']==str(OBSERVATIONS/f'horizon-resume-observer-20261120-v{match[1]}.json')
    assert completion['fleet']['path']==str(path.with_name('fleet.json'))
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(completion['observer']['path'],completion['observer']['sha256'])
    assert (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert fleet['sampled_at_utc']==observer['recorded_at_utc']
    cadence=observer['cadence']
    assert cadence['observation_reason']=='routine' and cadence['routine_minimum_interval_enforced'] is True
    assert cadence['minimum_interval_seconds']==1800
    start=timestamp(observer['recorded_at_utc'])
    deadline=cadence['next_routine_observation_not_before_utc']
    assert timestamp('2026-12-12T19:25:29Z')<=start<=now<timestamp(deadline)==start+1800
    return deadline


def report(report_ref,refs,bound):
    completion=bound(report_ref)
    return report_fields(report_ref,refs,completion,bound(completion['observer']),bound(completion['fleet']),time.time())


G=1<<30
PUBLISHER='horizon-upload-256-current-reader-v1.service'
PUBLISHER_REF=link(V/'horizon256-current-reader-delivery-v1/launch.json',
                   '678c1a08d9c791edfb26b6585b4d0ca014152965304e4f0a0b0e71f387a32756')
CONTROLLER='qa-227-checkpoint-98257605-retained-controller-v1.service'
GUARD=link(V/'horizon229-98947168-scratch96-guard-v1/guard','12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9')
# Generation, producer cores, watcher, worker GiB, guarded tree GiB and verifier cores.
LANES={
    '229':('229-98994104-bank98989675','v1','0-5','7',192,256,'0-1'),
    '230':('230-99698428-retained','v2','38-43','45',192,384,'38-39'),
    '264':('264-114149276-retained','v3','28-33','35',144,484,'28-29'),
    '266':('266-115161723-retained','v1','56-61','63',192,160,'56-57')}
EXISTING={
    '230':('bce15d953843a6b20afbf74870cb60fa2f620c955d1f188d7d635e540f6722e5','3f780e3592e74c52b5a00d43f6e3ca02'),
    '266':('1dc92be5f33265239b44b82cdcb34685a6cb77aa33f3ed5dda9616969cf054dc','959a191fbefc4e09a9f068b90aeeb84a')}


def owner(owners,name,cpus,ram):
    row=owners[name]
    unit=row['systemd']
    assert unit['Id']==name and unit['AllowedCPUs']==cpus and unit['MemoryMax']==str(ram*G)
    assert unit['ActiveState']=='active' and unit['ControlGroup']=='/system.slice/'+name and unit['MemorySwapMax']=='0'
    assert int(unit['MainPID'])>1 and row['process_start_ticks']>0
    identifier(unit['InvocationID'],32)
    return unit


def stages(census):
    owners=census['owners']
    proofs=census['verification_handoffs']
    assert set(proofs)<=owners.keys()
    expected=0
    for e,(name,version,cpus,admin,ram,tree,worker) in LANES.items():
        producer=f'horizon-qualify-{name}-disk-{version}.service'
        watcher=f'epoch{name}-disk-terminal-{version}.service'
        guard=f'horizon-{name}-disk-protective-{version}'
        active=producer in owners
        g=census['periodic_guards'].get(e)
        reg=census.get('active_hourly_'+e+'_registration')
        assert active==(g is not None)==(reg is not None)==(watcher in owners)
        assert sum(row['unit']==guard+'.service' for row in census['periodic_guards'].values())==int(active)
        if active:
            unit=owner(owners,producer,cpus,ram)
            owner(owners,watcher,admin,2)
            suffix='dec12-'+version if e in EXISTING else version
            assert reg==link(V/f'horizon{name}-disk-{suffix}/cadence-registration.json',reg['sha256'])
            if e in EXISTING:
                assert (reg['sha256'],unit['InvocationID'])==EXISTING[e]
            assert g['unit']==guard+'.service' and g['timer']==guard+'.timer'
            assert g['maximum_root_physical_bytes']==tree*G and g['executable']==GUARD
            identifier(g['timer_invocation_id'],32)
            for key in ('Id','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','InvocationID','MainPID'):
                assert g['producer'][key]==unit[key]
        state=V/f'horizon{name}-private-verification-{version}'
        phases=(f'foundation-{name}-verification-dispatch-{version}.service',
                f'qa-foundation-{name}-private-verification-{version}.service',
                f'foundation-{name}-verification-collect-{version}.service')
        for index,key in enumerate(phases):
            assert (key in owners)==(key in proofs)
            if key not in owners:
                continue
            assert not active
            verifier=index==1
            unit=owner(owners,key,worker if verifier else admin,5 if verifier else 1)
            basename=(f"dispatch-{unit['InvocationID']}.json",'admission.json','completion.json')[index]
            homes=[state]
            if e=='266' and index==0:
                homes.append(V/'horizon266-115161723-retained-joint-dispatch-v1')
            assert proofs[key] in [link(root/basename,proofs[key]['sha256']) for root in homes]
            expected+=(64 if verifier else 4)<<20
    assert census['capacity']['verification_handoff_disk_bytes']>=expected
    upload=PUBLISHER in owners
    assert census.get('active_delivery_256_launch')==(PUBLISHER_REF if upload else None)
    evidence=census['capacity'].get('active_delivery_256_evidence_bytes',0)
    assert type(evidence) is int and evidence==(G if upload else 0)
    if upload:
        assert owner(owners,PUBLISHER,'48-51',32)['InvocationID']=='aa101df9e40c4467a671fe4e113de5f6'


def mask(value):
    result=set()
    for chunk in re.split('[ ,]+',value.strip()):
        first,_,last=chunk.partition('-')
        assert 0<=int(first)<=int(last or first)<128
        result.update(range(int(first),int(last or first)+1))
    assert result
    return result


def check_fit(census,fit,report_ref,bound,cpus,ram,disk):
    """Reconcile the already authenticated 2755ff6a projection and e38a73d5 live fit."""
    assert set(cpus) in ({16,17},{20,21}) and ram>0 and disk>0
    c=bound(report_ref)
    assert census['completion']==report_ref and census['observer']==c['observer'] and census['fleet']==c['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations'))
    cap=census['capacity']
    assert cap['fits'] is True and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    stages(census)
    owners=census['owners']
    ctl=census['checkpoint_227_controllers']
    assert not ctl or (len(ctl)==1 and ctl[0]['Id']==CONTROLLER and cap['checkpoint_227_controller_memory_bytes']>0)
    assert CONTROLLER not in owners and (fit['registered_controller_227'] is not None)==bool(ctl)
    assert fit['owners']==sorted(set(owners)|{row['Id'] for row in ctl})
    assert fit['guards']==sorted(row['unit'] for row in census['periodic_guards'].values())
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={name for name,row in held.items() if row['active']}
    assert fit['cpus']==sorted(cpus) and fit['siblings']==sorted(i+64 for i in cpus)
    forbidden=set(cpus)|set(fit['siblings'])
    for row in [*[entry['systemd'] for entry in owners.values()],*ctl,*fit['auxiliary'].values()]:
        assert forbidden.isdisjoint(mask(row['AllowedCPUs']))
    hard=growth=cap['combined_host_and_periodic_memory_reserve_bytes']
    for name,entry in owners.items():
        unit=entry['systemd']
        maximum=int(unit['MemoryMax'])
        current=entry['memory_current_bytes']
        assert 0<=current<=maximum and unit['MemorySwapMax']=='0' and unit['Id']==name
        hard+=maximum
        growth+=maximum-current
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    extras=sum(row['application_ram_bytes'] for name,row in held.items() if not row['active'] or name not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extras>=0
    assert fit['ram_bytes']==ram and fit['persistent_bytes']==disk and fit['extra_266_disk']>=0
    margins=fit['margins']
    assert margins['hard_ram']==cap['host_total_memory_bytes']-hard-ram-extras
    assert 0<=margins['available_ram']<=cap['available_memory_bytes']-growth-ram-extras
    assert 0<=margins['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-disk-fit['extra_266_disk']
    assert min(margins.values())>=0
    return fit
