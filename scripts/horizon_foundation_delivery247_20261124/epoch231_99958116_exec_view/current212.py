"""Exact qualified E212 bridge after the E253 observation cut.

The predecessor observation remains historical. The fresh native census owns
actual E212 accounting. A later incompatible report/control generation refuses.
"""
from pathlib import Path
import copy,runpy,time
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer');STEM='horizon212-91685157-controls-v1018-dec12-v1'
BUILD='ddefcbe91f9987f8fbe0a0a6ea7aa18786264712'
RESTORED='985ced9abacd882aa8fc4c256f1cefef150ba65a'
def ref(p,h):return dict(path=str(p),sha256=h)
ACCEPTANCES={role:ref(V/(STEM+'-'+role)/'accepted-build.json',sha) for role,sha in dict(native='75935ce41f4ed5febc06f7e3e82f2140d57598abf60bcef55e84d641890bb260',collector='4650db702b13e7ee67781b5d16b03dec1f259e251a39c6a8856f00ff4cb47725',fleet='6d0df277a72b996c33fc9809eec5b4eed424aed980335a3e27de9ccae51db3c8').items()}
DRAINS={role:ref(V/(STEM+'-'+role)/'verified-drain.json',sha) for role,sha in dict(native='fae870128488f97bd02ba44cbe7ca1a81e3c686345acdcd80a23a9c703515c90',collector='68431813804639a011b3d533816dc3c17bfe14da721d2b917b7d02f4d4cee977',fleet='9c90c3ec044c97f68e49fa935a7be59c6b777fba53fc039c8bbb68e61508cc99').items()}
RELEASE=ref(V/(STEM+'-native/native-roster-release.json'),'dd81c4e8f23efc46c282c14edd3755a62d6f82453709eda74fd1d047dae0a21a')
OLD_RELEASE=ref(V/'horizon253-delivery-controls-v1017-dec12-v1-native/native-roster-release.json','fe94056e8fc800869cbe84a0c8fea64aebd1bf8b55066179237f73c094cb43ca')
ROOT=V/'horizon212-91685157-retained-disk-dec12-v1'
HANDOFF=ref(ROOT/'qualified-controls-handoff.json','ffb02868399a80f83a0e53f2249e0474a43d1724aaa91c1fac0ce2a0fa884a97')
REGISTRATION=ref(ROOT/'cadence-registration.json','b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce')
UNIT='horizon-qualify-212-91685157-retained-disk-v1.service'
WATCHER='epoch212-91685157-retained-disk-terminal-v1.service'
GUARD='horizon-212-91685157-retained-disk-protective-v1'
IID='81595794aea3435482d5e644561d7f1f'

def actual_builds(C):
    R=runpy.run_path(str(HERE/'current212_review.py'))
    builds={role:C['bound'](r) for role,r in ACCEPTANCES.items()}
    union={}
    for role,b in builds.items():
        assert b['source_revision']==BUILD and b['tests_passed'] is True and b['publication_authorized'] is False
        assert len(b['source_hashes'])==dict(native=329,collector=145,fleet=702)[role]
        assert len(b['additional_exact_tests'])==dict(native=185,collector=317,fleet=64)[role]
        for name,out in b['additional_exact_tests'].items():
            assert out.splitlines().count('test '+name+' ... ok')==1 and 'test result: ok. 1 passed; 0 failed; 0 ignored;' in out
        drain=C['bound'](DRAINS[role])
        assert drain['physically_drained'] is True and drain['publication_authorized'] is False
        assert drain['unit']=='qa-foundation-'+STEM.removeprefix('horizon')+'-'+role+'.service'
        for k in ('invocation_id','pid1_success','launch'):assert drain[k]==b[k]
        assert drain['build']==b['native_build']
        assert all(union.setdefault(p,h)==h for p,h in b['source_hashes'].items())
        old,_=R['donor'](role);R['compare_compiled'](role,old,b,BUILD)
    assert len(union)==863
    release=C['bound'](RELEASE)
    assert release['build']==ACCEPTANCES['native'] and release['roster']==builds['native']['artifact']
    assert release['source_revision']==BUILD and release['producer_admitted'] is release['publication_authorized'] is False
    registry=C['bound'](builds['fleet']['native_registry_test_prerequisite'])
    assert registry['native_acceptance']==ACCEPTANCES['native'] and registry['native_launch']==builds['native']['launch'] and registry['native_release']==RELEASE
    assert registry['compiled_input_count']==329 and registry['fleet_test_execution_claimed'] is False
    assert len(registry['selectors'])==146 and all(name in builds['native']['additional_exact_tests'] for name in registry['selectors'])
    return R,builds,union,release

def lineage(C):
    h=C['bound'](HANDOFF);r=C['bound'](REGISTRATION)
    assert h['source_revision']==BUILD and h['native_builds']==dict(roster=ACCEPTANCES['native'],collector=ACCEPTANCES['collector'],fleet=ACCEPTANCES['fleet'])
    assert h['producer_admitted'] is h['publication_authorized'] is False
    assert r['unit']==UNIT and r['invocation_id']==IID and r['main_pid']==113318 and r['process_start_ticks']==24623810
    assert r['epoch']==212 and r['bootstrap_slot']==91635541 and r['first_replay_slot']==91635542 and r['terminal_slot']==91685157
    assert r['canonical_epoch_publication_authorized'] is r['r2_mutations'] is r['remote_mutations'] is False
    assert r['dispatch_release']==h['release'] and r['private_verification_installed']==h['installation']
    admission=C['bound'](r['admission']);assert admission['dispatch_release']==r['dispatch_release'] and admission['profile']==r['profile']
    assert admission['admitted'] is True and admission['publication_authorized'] is False
    guard=C['bound'](r['guard_plan'])
    assert guard['unit']==UNIT and guard['invocation_id']==IID and guard['maximum_root_physical_bytes']==160<<30
    assert guard['worker_root']==r['run_root']
    return r

def selections(C,release_ref,report_ref):
    assert release_ref==RELEASE
    old=runpy.run_path(str(HERE/'current_controls.py'))
    predecessor=old['selections'](C,OLD_RELEASE,report_ref)
    R,builds,union,release=actual_builds(C);aliases=R['aliases']();tip=C['tip']()
    assert R['blobs'](R['TREE'],BUILD,union)==union
    translated={aliases[p]['compiled_copy'] if p in aliases else p:h for p,h in union.items()}
    assert len(translated)==len(union)
    for rev in (RESTORED,tip):assert R['blobs'](R['TREE'],rev,translated)==translated
    R['git'](R['TREE'],'merge-base','--is-ancestor',RESTORED,tip)
    assert C['ref'](release['roster']['path'])==release['roster']
    reg=lineage(C)
    assert tip==C['tip']() and predecessor['shared_revision']==tip
    return dict(release=RELEASE,artifact=release['roster'],build=ACCEPTANCES['native'],drain=DRAINS['native'],report=report_ref,
        deadline=predecessor['deadline'],shared_revision=tip,fleet_acceptance=ACCEPTANCES['fleet'],collector_acceptance=ACCEPTANCES['collector'],compiled_source_count=863,
        predecessor=predecessor,current_controls=dict(schema='foundation-current-controls-after212-v1',route='qualified-E212-after-E253-observation',handoff=HANDOFF,registration=REGISTRATION,builds=ACCEPTANCES,drains=DRAINS,published=RESTORED,private=BUILD,aliases=aliases),publication_authorized=False)

def fresh(C,census,selection,fit):
    assert selections(C,selection['release'],selection['report'])==selection
    old=runpy.run_path(str(HERE/'current_controls.py'))
    old['fresh'](C,census,selection['predecessor'],fit)
    live212(census,lineage(C))

def live212(census,r):
    owners=census['owners'];g=census['periodic_guards']['212']
    assert census['active_hourly_212_registration']==REGISTRATION
    live=owners[UNIT]['systemd'];watch=owners[WATCHER]['systemd']
    assert live['InvocationID']==IID and live['MainPID']==str(r['main_pid']) and owners[UNIT]['process_start_ticks']==r['process_start_ticks']
    assert live['AllowedCPUs']=='20-23' and live['MemoryMax']==str(144<<30) and live['MemorySwapMax']=='0'
    assert watch['AllowedCPUs']=='25' and watch['MemoryMax']==str(2<<30) and watch['MemorySwapMax']=='0'
    assert g['unit']==GUARD+'.service' and g['timer']==GUARD+'.timer' and g['maximum_root_physical_bytes']==160<<30
    assert g['producer']['InvocationID']==IID and g['producer']['MainPID']==live['MainPID']
    assert g['executable']==ref(V/'horizon229-98947168-scratch96-guard-v1/guard','12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9')
    assert all(row['systemd']['ActiveState']=='active' for row in (owners[UNIT],owners[WATCHER]))
    assert not any('212-91685157' in name for name in census['verification_handoffs'])
