"""Prove the E266 native/fleet pair directly against the original E212 verifier.

The E256 receipts authenticate the intermediate source overlay. No intermediate
E212 installation is assumed. Q is the digest-pinned historical proof module.
"""
import json
from pathlib import Path

if not __debug__:
    raise SystemExit('Assertions must be enabled')

BASE='c00f4e7e9705cbda678fd9ec2130ee17ff33c16f'
BUILD='2aff9ff02acea8985b1e385402c757bffba634d4'
RESTORED='3a2ffd4a1032ee8880826dca72629abad97d0840'
CURRENT='7bf98ddd9a94565b1984548363c472847bb3de4d'
V=Path('/var/lib/jetstreamer')
STEM='horizon266-115161723-controls-production-v1003-dec12-v1-'
RUNTIME=V/'horizon266-115161723-retained-disk-dec12-v1'
PRODUCER='horizon-qualify-266-115161723-retained-disk-v1.service'
WATCHER='epoch266-115161723-retained-disk-terminal-v1.service'
GUARD='horizon-266-115161723-retained-disk-protective-v1.service'
VERIFIERS=('foundation-266-115161723-retained-verification-dispatch-v1.service',
           'qa-foundation-266-115161723-retained-private-verification-v1.service',
           'foundation-266-115161723-retained-verification-collect-v1.service')


def pin(path,digest):
    return dict(path=str(path),sha256=digest)


NATIVE=pin(V/(STEM+'native')/'native-roster-release.json',
           '8ad3e9b3a0c28eb4e4487e8a2b44c875c7ac3be77e39f08feb9c0b8d56695553')
ACCEPTED={
    'native':pin(V/(STEM+'native')/'accepted-build.json',
                 '44687f430f26ad402393cfde8f470d89a29fbf0ed332bb9b5c2f859c53b83c63'),
    'fleet':pin(V/(STEM+'fleet')/'accepted-build.json',
                'cbfc65550b283fad14902bfe4f9eac53c4e71f9fb7f88637d608f18ffe89e99c'),
}
REGISTRY=pin(V/(STEM+'fleet')/'native-registry-tests.json',
             '0bb909d1c0be018a0a684f9cc54ebfbe3be3c025acae555c6232ccb1a8b9afa0')
FLEET_CORRECTION=pin(Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')/
                     '266-next-115161723/production-v1003-dec12-v1/compilers/fleet-per-depfile-correction.json',
                     '01db7f94dbe0074501ac904a3ec2e7d99b4010cdc0f4c508c18b87d278e0a35d')
PROFILE=pin(RUNTIME/'profile.json','e67d673d1c7ad2025b4879115788f62a7313ad7f5172ba781ec3dcc786de17b8')
PREFLIGHT=pin(RUNTIME/'preflight.json','7cd5a378dba80ce825cc9f6d92760170e93f4f8ba1211d466e142314c7144e08')
SCRIPTS='scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_retained/'
ROOT='tools/singleton211-launch/src/native262/foundation_roster'
FLEET='jetstreamer-r2/src/fleet/focused_foundation.rs'
MODULE=ROOT+'.rs'
HANDOFF=ROOT+'/verification_handoff.rs'
CHANGED={
    MODULE:'6708a0e938d4f312d461b917ef7a8f163f60786f13b720de23b750e918f61897',
    ROOT+'/disk230.rs':'d6d7b2654344d768ea080bb437c11888110797385ca10bfddb09e116912a6d27',
    ROOT+'/focused.rs':'eca1bacbd1acd5f28002980357a0dcb5ca80edba1b09d7aeeb574b91b2a0ea8e',
    HANDOFF:'4269d8cfbf7b14aa22bff2e5caabc367649a45ee3d7819e8d65bef1383f12fe7',
    FLEET:'c43b3547b5205c1e137a452990fe438dc3b417c0235a65270a5428f59e1741ff',
}
COPIES={name:name[:-3]+'_production266_115161723.rs' for name in CHANGED}
CONTRACT={
    SCRIPTS+'contract.rs':'e6ee3f874dbdea81457450f7006e01258ec2be2af5106362d82bb96b45bc267f',
    SCRIPTS+'production-contract.json':'9d6fff8f15bf5c44de4a45b1ad98c23612cc4367f259f1b2063c07f6128843d4',
}
ROUTE=ROOT+'/retained266_115161723.rs'
ADDED=CONTRACT|{
    SCRIPTS+'verify_private.py':'ce82de7c6fc31409aa3414894ab61549461072cfc34901ae4189abfba4ca1816',
    ROUTE:'10fa1405d5adb3c6a334cf8a7f2fb3c7d26de36ca89a2c36b87206645272a5c0',
}
MAP=SCRIPTS+'source-relocations.json'
MAP_SHA='30fd9da3c870d862196a1f44642fce543a0a268074a5a5950403c04482d7977b'
NAMESPACE='native262::foundation_roster::'
CONTRACT_TEST='contract266_115161723::tests::complete_checkpoint_chain_rejects_every_field_and_missing_seam'
TESTS={
    'native':{NAMESPACE+'retained266_115161723::tests::'+suffix for suffix in (
        'retained_266_worker_execution_rejects_noexec_source_or_unreaped_child',
        'retained_266_production_release_rejects_mount_or_privilege_drift',
        'retained_266_live_receipt_schemas_match_the_launcher',
        'retained_266_rejects_consensus_and_cursor_drift',
        'retained_266_accepts_the_verified_predecessor_and_workerless_fixture',
        'retained_266_115161723_quote_emits_the_guard_floor_and_profile_lineage',
    )}|{NAMESPACE+CONTRACT_TEST,
        NAMESPACE+'focused::tests::retained230_retry_v2_terminal_closes_exact_v1002_actor_and_rejects_v1',
        NAMESPACE+'verification_handoff::tests::retained266_next_lifecycle_preserves_212_230_and_delivery256_cpu_disjointness'},
    'fleet':{'fleet::focused_foundation::'+CONTRACT_TEST,
             'fleet::focused_foundation::tests::latest_retained_recorder_266_binds_the_measured_bank_and_rejects_foreign_profile_and_cold_cursor'},
}


def extend(source):
    """Expand individual depfiles according to their actual compilation roots."""
    assert not (set(source)&(set(ADDED)|set(COPIES.values())))
    result=dict(source)
    if MODULE in source:
        assert (set(CHANGED)-{FLEET})<=set(source)
        result.update(ADDED)
    if FLEET in source:
        result.update(CONTRACT)
    for path,digest in CHANGED.items():
        if path in source:
            assert source[path]!=digest
            result[path]=digest
    return result


def upgraded(Q,kind,previous,current):
    assert kind in ACCEPTED and previous['source_revision']==Q.BUILD
    assert current['source_revision']==BUILD
    assert current['source_hashes']==extend(previous['source_hashes'])
    exact={name:extend(values) for name,values in previous['per_depfile_source_hashes'].items()}
    assert current['per_depfile_source_hashes']==exact
    assert set(current['additional_exact_tests'])==set(previous['additional_exact_tests'])|TESTS[kind]
    Q.selector_outputs(current)
    assert len(current['source_hashes'])=={'native':311,'fleet':684}[kind]
    assert len(current['additional_exact_tests'])=={'native':136,'fleet':53}[kind]
    assert all(current['source_hashes'][p]==h for values in exact.values() for p,h in values.items())
    assert {p for values in exact.values() for p in values}==set(current['source_hashes'])
    if kind=='fleet':
        for name in ('reader-tests.d','jetstreamer-r2.d'):
            assert set(exact[name]).intersection(ADDED)==set(CONTRACT)
        assert 'fleet::focused_foundation::tests::private_mount_bootstrap_is_limited_to_exact_following_266_unit' in current['additional_exact_tests']
    assert set(exact['libhorizon_singleton211_launch.d']).intersection(ADDED)==set(ADDED)


def registry(Q,release,selected,prior,gate):
    n,f=selected['native'],selected['fleet']
    assert Q.release_fields(release,NATIVE,n,f,gate)==BUILD
    assert release['build']==ACCEPTED['native'] and f['native_registry_test_prerequisite']==REGISTRY
    assert gate['schema']==prior['schema']=='foundation-registry229-native-tests-prerequisite-v1'
    assert gate['source_revision']==BUILD and gate['fleet_test_execution_claimed'] is False
    assert gate['compiled_input_count']==len(n['source_hashes'])==311
    tests=gate['selectors']
    assert len(tests)==len(set(tests))==97
    assert set(tests)==set(prior['selectors'])|TESTS['native']
    assert Q.ADDITIONAL<=set(tests)<=n['additional_exact_tests'].keys()
    assert all(s in tests for s in n['additional_exact_tests'] if '91677935' in s)


def correction(Q,fleet,record):
    assert record['schema']=='foundation-266-fleet-direct-contract-proof-v1'
    assert record['compiler_repeated'] is record['publication_authorized'] is False
    assert record['source_revision']==BUILD and record['all_684_sources_match'] is True
    assert record['unit']=='qa-foundation-'+STEM.removeprefix('horizon')+'fleet.service'
    assert record['build']==fleet['native_build']
    for name in ('launch','invocation_id','pid1_success'):
        assert record[name]==fleet[name]
    for name in ('source_review','original_qualifier','reviewed_correction'):
        Q.file(record[name])
    assert Q.git('show',BUILD+':'+SCRIPTS+'review_production.py')==Path(record['source_review']['path']).read_bytes()
    expected={}
    for name,mapping in fleet['per_depfile_source_hashes'].items():
        direct=sorted(CONTRACT) if name in ('reader-tests.d','jetstreamer-r2.d') else []
        assert (FLEET in mapping)==bool(direct)
        expected[name]=dict(size=len(mapping),original_prediction=len(mapping)-len(direct),
                            direct_fleet_dependencies=direct,
                            source_sha256=Q.sha(json.dumps(mapping,sort_keys=True).encode()))
    assert expected==record['exact_depfiles']


def verify_handoff(old,updated):
    """The new module inserts one 15-line route and one 17-line test only."""
    lines=updated.splitlines(keepends=True)
    assert b''.join(lines[:340]+lines[355:976]+lines[993:])==old
    scope=b''.join(lines[340:355]).decode()
    for value in (*VERIFIERS, SCRIPTS+'verify_private.py','admin_cores: ("63", "63,127")',
                  'verify_cores: ("56-57", "56-57,120-121")','digest_admission: false'):
        assert value in scope
    assert b'fn retained266_next_lifecycle_preserves_212_230_and_delivery256_cpu_disjointness()' in b''.join(lines[976:993])
    assert b'admin_cores: ("25", "25,89")' in old and b'verify_cores: ("20-21", "20-21,84-85")' in old


def routes(Q,profile,preflight):
    assert preflight['profile']==PROFILE
    assert preflight['production_admitted'] is preflight['publication_authorized'] is False
    assert profile['state']==str(RUNTIME) and profile['unit']==PRODUCER and profile['terminal_unit']==WATCHER
    assert profile['guard_unit']+'.service'==GUARD and profile['guard_timer']==GUARD.removesuffix('.service')+'.timer'
    assert profile['cpu_selection']==dict(guard=62,producer=list(range(56,62)),terminal=63)
    assert profile['exclusive_cpus']==[*range(56,64),*range(120,128)]
    assert profile['producer_ram_bytes']==192<<30 and profile['terminal_ram_bytes']==2<<30
    assert profile['guard_ram_bytes']==1<<30 and profile['startup_controller_ram_bytes']==1<<29
    assert profile['swap_bytes']==0 and profile['placement_home_bytes']==182670327808
    assert (profile['first_slot'],profile['last_slot'],profile['expected_positions'],profile['expected_blocks'])==(115133734,115161723,27990,22400)
    assert (profile['strict_overlap_positions'],profile['strict_overlap_blocks'],profile['strict_overlap_skips'])==(21683,17200,4483)
    def source(name):
        return Q.git('show',BUILD+':'+name).decode()
    focus=source(ROOT+'/focused.rs')
    for text in ('guard_cpu: 62, terminal_cpu: 63','return retained266_115161723::preflight();',
                 'return retained266_115161723::live(n);','RETAINED_115161723_266','retained212_91677935::UNIT'):
        assert text in focus
    fleet=source(FLEET)
    live=source(ROUTE)
    for text in (PROFILE['sha256'],PREFLIGHT['sha256'],PRODUCER):
        assert text in fleet and text in live
    for text in (GUARD.removesuffix('.service'),WATCHER,'56-63,120-127','RAM: u64 = 192 << 30;'):
        assert text in live
    for text in ('mod retained266_115161723;', 'mod contract266_115161723;',
                 'retained266_115161723::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY',
                 'retained266_115161723::TREE + retained266_115161723::SAMPLING + disk266::RECEIPTS'):
        assert text in source(MODULE)


def relocation(Q,tip,selected):
    assert Q.MODULE==MODULE and Q.HANDOFF==HANDOFF
    assert Q.git('rev-parse',BUILD+'^').decode().strip()==BASE
    assert Q.git('rev-parse',RESTORED+'^').decode().strip()==BUILD
    assert Q.git('diff','--name-only',BUILD,RESTORED).decode().splitlines()==sorted(CHANGED)
    chain=[Q.CURRENT,BASE,BUILD,RESTORED,CURRENT,tip]
    for before,after in zip(chain,chain[1:]):
        Q.git('merge-base','--is-ancestor',before,after)
    assert json.loads(Q.git('show',BUILD+':'+MAP))==COPIES
    pristine={}
    for acceptance in Q.ACCEPTED.values():
        for name,digest in Q.bound(acceptance)['source_hashes'].items():
            assert pristine.setdefault(name,digest)==digest
    assert len(pristine)==823 and pristine[MODULE]==Q.LEGACY
    enabled=pristine|{Q.SIBLING:Q.OVERLAY,Q.ACTOR:Q.PUB}
    Q.blobs(BASE,enabled)
    copies={COPIES[p]:h for p,h in CHANGED.items()}
    assert len(copies)==5 and not set(copies)&(set(enabled)|set(ADDED))
    entire=enabled|ADDED|copies
    assert len(entire)==834
    built=entire|CHANGED
    for role in ('native','fleet','collector'):
        assert all(built[p]==h for p,h in selected[role]['source_hashes'].items())
    assert Q.git('show',BUILD+':'+Q.SIBLING)==Q.git('show',Q.BUILD+':'+MODULE)
    verify_handoff(Q.git('show',Q.OLD+':'+HANDOFF),Q.git('show',BUILD+':'+HANDOFF))
    Q.blobs(BUILD,built|{MAP:MAP_SHA})
    for revision in dict.fromkeys((RESTORED,CURRENT,tip)):
        Q.blobs(revision,entire|{MAP:MAP_SHA})
    return dict(build_revision=BUILD,restoration_revision=RESTORED,preserved_revision=BASE,
                minimum_revision=CURRENT,restored_unique_inputs=len(entire),map_sha256=MAP_SHA,
                exact_copies={p:dict(published=COPIES[p],compiled=CHANGED[p],original=pristine[p]) for p in sorted(CHANGED)},
                added=ADDED)


def controls(Q,tip):
    base=Q.controls(tip)
    selected={name:Q.build_proof(name,item) for name,item in ACCEPTED.items()}
    previous={kind:Q.bound(binding) for kind,binding in base['controls'].items()}
    selected['collector']=previous['collector']
    assert base['controls']['collector']==Q.ACCEPTED['collector']
    for kind in ACCEPTED:
        upgraded(Q,kind,previous[kind],selected[kind])
        record=selected[kind]
        assert record==Q.bound(record['native_build'])|{k:record[k] for k in ('launch','native_build','pid1_success')}
    correction(Q,selected['fleet'],Q.bound(FLEET_CORRECTION))
    registry(Q,Q.bound(NATIVE),selected,Q.bound(base['registry']),Q.bound(REGISTRY))
    assert selected['native']['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']==selected['fleet']['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']
    source=relocation(Q,tip,selected)
    routes(Q,Q.bound(PROFILE),Q.bound(PREFLIGHT))
    ledger={('delivery_'+name if name in ACCEPTED else name):value for name,value in base['ledger'].items()}
    for kind,receipt in ACCEPTED.items():
        b=selected[kind]
        ledger[kind]=dict(accepted=receipt,drain=Q.ref(Path(receipt['path']).with_name('verified-drain.json')),
                          owner=b['invocation_id'],artifact=b['artifact'],tests=len(b['additional_exact_tests']),
                          compiled_inputs=len(b['source_hashes']))
    assert len(ledger)==len({x['owner'] for x in ledger.values()})==7
    extra=[base['native_release'],base['handoff'],base['registry'],base['controls']['native'],base['controls']['fleet'],
           PROFILE,PREFLIGHT,FLEET_CORRECTION,*[x['drain'] for x in ledger.values()]]
    return base|dict(controls=base['controls']|ACCEPTED,artifacts={k:v['artifact'] for k,v in selected.items()},
                     native_release=NATIVE,handoff=ACCEPTED['native'],registry=REGISTRY,
                     ledger=ledger,production266=source,production266_selectors={k:sorted(v) for k,v in TESTS.items()},
                     delivery_qualification=base['handoff'],retained_evidence=extra)
