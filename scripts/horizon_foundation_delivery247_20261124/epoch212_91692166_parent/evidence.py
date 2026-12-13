"""Accept only an independently corrected source and genuinely closed prefix."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat

if not __debug__:
    raise SystemExit('assertions required')

V=Path('/var/lib/jetstreamer')
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
STATE=V/'horizon212-91685157-retained-disk-dec12-v1'
VERIFY=V/'horizon212-91685157-retained-private-verification-v1'
DIAG=V/'horizon212-91692166-compact-diagnostic-build-dec13-v1'
HDR=A/'212-slot-91686820-finalized-headers-v1032-v1'
VALIDATOR='tools/horizon257-source-profile/src/bin/epoch212_91692166_retained_source_v2.rs'
VALIDATOR_SHA='79771a8f548a4bc9b26d13bfdb4f4e6c278f67e534836129262f1de6a69c090b'
VALIDATOR_COMMIT='1bba5dae8eed89b8d3b6c0e1242badc4505e25f1'
QUALIFICATION='scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_corrected_qualification/'
VALIDATOR_PACKAGE_COMMIT='c9fa9f7b098c987cd6abb052db189d042751a2fb'
VALIDATOR_RECIPE_SHA='4499dc26651a0d5e55a7d10e906676b04c90728ac8be2545c341027de8f0e1d6'
COMPILE_ROOT=V/'horizon212-91692166-retained-source-build-dec13-v2'
CLOSE_ROOT=V/'horizon212-91692166-retained-source-close-dec13-v2'
VALIDATOR_TESTS={
    'tests::exact_ten_field_checkpoint_rejects_missing_extra_and_incomplete',
    'tests::successful_unit_requires_exact_identity_and_complete_drain',
    'tests::only_exact_post_exit_guard_event_is_explainable',
    'tests::exact_full_strict_completion_joins_are_required',
    'tests::successful_archive_cannot_substitute_for_real_drain_or_completion',
    'tests::raw_and_normalized_gcs_require_every_provided_identity_and_hash_alias',
    'tests::compact_bounds_and_unknown_layouts_fail_closed',
    'tests::full_byte_prefix_bitmap_tail_is_valid_without_shift_overflow',
    'tests::four_exclusions_are_exact_and_preserve_all_produced_slots',
    'tests::exact_low_24_bit_collision_only',
    'tests::independent_headers_require_both_edges_and_actual_alternate',
    'tests::missing_slot_error_cannot_prove_a_gap_alone',
    'tests::diagnostic_grants_no_replay_or_correction_authority',
    'tests::retired_units_require_absence_and_independent_pid1_exit',
}
EXCLUSIONS=[91638123,91647491,91659980,91686820]
WORKER='3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a'
FIRST,SEAM,END=91635542,91685157,91692166
PRODUCER='81595794aea3435482d5e644561d7f1f'
VERIFIER='1433ce1d17854b6b8c108e38cd382319'
COLD,THROUGH=92024232604,92134885252
NAMES_SHA='07d88b9f2e919548df44ee436376afc933d531fbf67fa038a18f6f69d1f19265'
SEAM_FIELDS=dict(slot=SEAM,slot_complete=True,next_write_version=THROUGH,write_count=381,
    bank_hash='sAPQnUjyMThLt43kbpFJQHD9V5dRKTFQFTGYbvLCnWa',
    accounts_hash='GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG',
    last_blockhash='5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS',
    tick_height=5867850112,capitalization=501828342304546011,transaction_count=24022442487)


def pin(path,digest):
    assert Path(path).is_absolute() and re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
    return dict(path=str(path),sha256=digest)


def expect(reference,path):
    assert reference==pin(path,reference['sha256'])
    return reference


COMPILER=pin(COMPILE_ROOT/'accepted-build.json','55402290a0a04059a001623b2bc13a5e235e7b84cd2eaf437f9c3d02c5f8f272')
STATIC=pin(COMPILE_ROOT/'output/static-source.json','a45070886213f80e9cc61f713c9ee2ed282c10d248a70794506069579c393907')
CLOSURE=pin(CLOSE_ROOT/'accepted-build.json','a299523660f06c161ea3b99ce95c68ef3ed3729996d2fcaf335ad70dceb3d8bf')
CANDIDATE=pin(CLOSE_ROOT/'output/source-candidate.json','4f18d832821d0f57cb30f334b89fa79ba45caba987ecb78db1fcba9d98ebdf8e')
BITMAP=pin(COMPILE_ROOT/'output/finalized.bits','1a5bc1b59341948d9a70ee00139b7ceff4bea164259779083eb75d8f9c10d199')
RECORDS=pin(COMPILE_ROOT/'output/compact-candidates.json','d8ed93cb77c76e9d1fbc8eb808cf8e3569f4ec049e674f25561d555ccafd5c5f')
VALIDATOR_RELEASE=pin(V/'horizon227-98265248-replay-build-dec13-v1-native/native-roster-release.json',
    'c6debbda30b2e6b8232253e4862c7c57a6bba5b1a9234e2e7d7fa88c5447f317')
REQUEST=pin(A/'metadata-212-91692166-1032-v1/static-request.json','2e4886cc10735391ccde4f56e0dd17a3c1fa47ba755378351b469466c0d3a450')
FROZEN=pin(A/'212-91685157-physical-closure-v1033-v2/receipts.json','9f50bf64eb0b85eea85a1e48dca3e19217675b9711a79c5f3c9fb3b0d9fdb64f')
FAILURE=pin(A/'212-91692166-v1-failure-v1032/failure.json','16a73690bb5245a4122bcc0b5ce59b4ac5b5e24702e35795913ddb4a5c28b928')
DIAGNOSTIC=pin(DIAG/'output/diagnostic.json','04210de64ca8d944af1cd43a4d6ffdabd4005d83ce155f385afba3deddd1af75')
ACCEPTED=pin(DIAG/'accepted-build.json','4fdc5560070d53310adbfdb7b9ed5dcec495c04f11469c4177d3f1dfedaf18d9')
DIAGNOSTIC_DRAIN=pin(DIAG/'verified-drain.json','447d7123ab77f299521d458292b17a7775005d41f12e96a63c3788ba330266f0')
GAP=pin(HDR/'verified.json','4076ab7512d93888fe88d42d261e49551930656ad8d7a612750e033bb0f332b8')
RETRIEVAL=pin(HDR/'retrieval.json','30548fe2e1471101fd5e0264f13a7f9cf2ab8fc699b8b4d3b8d0aecf26294bb1')
CORRECTION=dict(query_slot=91686820,matching_key=91751825,verified_headers=GAP,retrieval=RETRIEVAL,
    diagnostic=DIAGNOSTIC,accepted_diagnostic_build=ACCEPTED,diagnostic_drain=DIAGNOSTIC_DRAIN,original_failure=FAILURE,
    truncated_hash=5974270,cid='017112202716f39ab75563c15da5733e4f0b1248fe492592be6bfc58e5e757c644239d61',
    bucket=6,row=2366545,payload_read=False)
CAPTURE=pin('/home/ubuntu/.jetstreamer-private/epoch212-91692166-header-capture-dec13-v1/retrieval.json',
    '3082c4ba50fdd57045a66ce598a56598ea21ad01b82ff12c344d6d9feb766ee6')
PROFILE=pin(STATE/'profile.json','489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40')
REG=pin(STATE/'cadence-registration.json','b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce')
PRIOR=pin('/home/ubuntu/.jetstreamer-private/epoch212-91685157-source-dec12-v1/source.json',
    'b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10')
CLOSED={
    'terminal':pin(STATE/'terminal.json','b32b82d43f6b270b5344234f115920fda3d6697abfc5c87cdddfc91e46bf3b12'),
    'watcher':pin(STATE/'terminal-watcher.json','7fb1739ab70785a7b398e4e63e8141927f2776770d8326ba70e2751f3342f6a9'),
    'pid1_exit':pin(STATE/'exit/pid1-exit.json','12659fb37403478113b4c4bf860e71b8767f03f4e933938b34588576fd196751'),
    'launch':pin(VERIFY/'launch.json','469c8a82ac206a79efc2f1e57e332eed9c7a8a888b3e7b81adca157dfd94296c'),
    'admission':pin(VERIFY/'admission.json','5f5df9790be9db22d8639f7a26eed0d4eefff72d2caa709114fb95d5681766b5'),
    'completion':pin(VERIFY/'completion.json','13b25315c3719c523836f956f220efce417031647074b498d9fa4403df87029d'),
    'full_poh':pin(VERIFY/'poh-completion.json','1cb63e018b249cf906b36de16a80fa459ff87a204820e006579fd7bc67dd22a0'),
    'strict_overlap':pin(VERIFY/'strict-overlap.json','f18d4cfa625e6ee36acff577bd57633147089d4600a75c759c3743c045a2cec9'),
    'drain':pin(VERIFY/'verified-drain.json','5c96c79b0ec78cbd8762ce16e9fff17d8d68147d98a7babce76cee2092a21c7b')}


def gap_proof(read):
    failed=read(FAILURE)
    assert failed['failure']=='Error: new compact-only slot needs independent correction qualification'
    assert failed['physically_drained'] is True and failed['source_accepted'] is False
    diagnostic=read(DIAGNOSTIC)
    accepted=read(ACCEPTED)
    assert accepted['verified_drain']==DIAGNOSTIC_DRAIN and accepted['normal_test_count']==10
    assert accepted['invocation_id']=='a96bef4e87eb46759bb7e318cc167704'
    assert accepted['proposal']==DIAGNOSTIC and accepted['pid1_success']
    assert accepted['physically_drained'] is accepted['diagnostic_completed'] is accepted['tests_passed'] is True
    assert diagnostic['failure']==FAILURE and diagnostic['capture']==CAPTURE
    assert diagnostic['candidate_count']==1 and diagnostic['all_compact_only_slots']==EXCLUSIONS
    assert diagnostic['new_compact_only_slots']==[91686820] and diagnostic['collision_search_positions']==432000
    item,=diagnostic['candidates']
    assert item['query_slot']==91686820 and item['candidate_absent_from_finalized_census'] is True
    a,b=item['same_cid_query_keys_in_full_epoch']
    assert (a['query_slot'],b['query_slot'])==(91686820,91751825)
    assert a['full_hash']!=b['full_hash'] and a['truncated_hash']==b['truncated_hash']==5974270
    assert a['hash_width_bytes']==b['hash_width_bytes']==3 and a['bucket_number']==b['bucket_number']==6
    assert a['matched']==b['matched'] and a['matched']['row_offset']==2366545
    assert a['matched']['cid_hex']==CORRECTION['cid']
    gap=read(GAP)
    assert gap['diagnostic']==DIAGNOSTIC and gap['retrieval']==RETRIEVAL and gap['original_failure']==FAILURE
    assert gap['linked_headers_verified'] is True and gap['neighbor_slots']==[91686815,91686824]
    assert (gap['slot'],gap['matching_key'],gap['block_error'])==(91686820,91751825,-32009)
    retrieved=read(RETRIEVAL)
    for row in (diagnostic,accepted,gap,retrieved):
        assert row['source_accepted'] is row['correction_authorized'] is False
    assert retrieved['diagnostic']==DIAGNOSTIC and retrieved['payload_read'] is False
    records=retrieved['records']
    headers=(91686815,91686820,91686824,91751825)
    queries={f'header-{slot}':('getBlock',[slot,dict(commitment='finalized',transactionDetails='none',
        rewards=False,maxSupportedTransactionVersion=0)]) for slot in headers}
    for first,last in ((91686815,91686824),(91751821,91751829)):
        queries[f'group-{first}']=('getBlocks',[first,last,dict(commitment='finalized')])
    assert set(records)==set(queries)
    result={}
    for key,(method,params) in queries.items():
        r=records[key]
        req=read(expect(r['request'],HDR/(key+'.request.json')))
        resp=read(expect(r['response'],HDR/(key+'.response.json')))
        assert req==dict(id=key,jsonrpc='2.0',method=method,params=params)
        assert resp['jsonrpc']=='2.0' and resp['id']==key
        if key=='header-91686820':
            assert 'result' not in resp and resp['error']['code']==-32009
        else:
            assert 'error' not in resp
            result[key]=resp['result']
    assert result['group-91686815']==[91686815,91686824]
    assert 91751825 in result['group-91751821'] and result['header-91751825']['blockhash']
    left=result['header-91686815'];right=result['header-91686824']
    assert right['parentSlot']==91686815 and right['previousBlockhash']==left['blockhash']
    assert right['blockHeight']==left['blockHeight']+1
    return diagnostic


def closure_fields(source,terminal,full,strict,completion,drain,checkpoints):
    assert terminal['launch']==REG and terminal['state']=='checkpoint-verified' and terminal['failure'] is None
    assert terminal['producer_drained'] is terminal['guard_drained'] is True
    assert terminal['invocation_id']==completion['producer_invocation']==full['producer_invocation']==PRODUCER
    assert completion['verifier_invocation']==drain['verifier_invocation']==full['verifier_invocation']==VERIFIER
    assert terminal['pid1_exit']==CLOSED['pid1_exit']
    assert drain['completion']==CLOSED['completion'] and drain['launch']==CLOSED['launch']
    assert drain['guarded_producer_closed'] is True and drain['pid1_success_cursor']
    assert completion['terminal']==CLOSED['terminal'] and completion['full_poh']==CLOSED['full_poh']
    assert completion['strict_overlap']==CLOSED['strict_overlap']
    assert completion['full_poh_verified'] is completion['strict_overlap_verified'] is True
    assert full['full_poh_verified'] is strict['strict_overlap_accepted'] is True
    assert (full['positions'],full['blocks'],full['skipped_slots'])==(49616,43300,6316)
    assert (strict['positions'],strict['blocks'],strict['skipped_slots'])==(42394,37000,5394)
    assert strict['raw_write_start']==COLD and strict['raw_write_end_exclusive']==92118811955
    assert source['future_strict_raw_range']==dict(start=COLD,end_exclusive=THROUGH)
    assert (source['future_strict_positions'],source['future_strict_blocks'],source['future_strict_skips'])==(49616,43300,6316)
    assert len(checkpoints)==7 and source['checkpoint_obligations']==dict(checkpoints,**{'91685157':SEAM_FIELDS})
    assert terminal['private_output']['terminal_checkpoint']==SEAM_FIELDS
    assert terminal['private_output']['bootstrap_checkpoint']==checkpoints['91635541']
    for key in ('archive','manifest'):
        assert source['verified_'+key]==terminal['private_output'][key]==full[key]==completion[key]
    assert source['predecessor_full_poh_verified'] is source['predecessor_strict_overlap_verified'] is True
    assert source['predecessor_pid1_and_physical_closure_verified'] is source['strict_all_record_fields_required'] is True
    assert source['raw_write_translation'] is source['successor_native_ready'] is False
    assert source['snapshot_payload_bytes_to_transfer']==0


def outputs(source):
    for key in ('archive','manifest'):
        record=source['verified_'+key]
        path=Path(record['path'])
        st=path.lstat()
        assert path.resolve(strict=True)==path and stat.S_ISREG(st.st_mode) and st.st_nlink==1
        assert record['identity']==dict(device=st.st_dev,inode=st.st_ino,bytes=st.st_size,
                                        ctime_ns=st.st_ctime_ns,mtime_ns=st.st_mtime_ns)
        if key=='manifest':
            assert st.st_size<1<<20 and hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256']
    # The archive is never opened. Its complete stat identity remains bound to the old PoH.


def correction_fields(prepared,candidate):
    assert prepared['schema']=='foundation-212-91692166-static-source-v2'
    assert candidate['schema']=='foundation-212-91692166-retained-source-candidate-v2'
    for doc in (prepared,candidate):
        assert doc['compact_correction']==CORRECTION and doc['unresolved_compact_candidates']==[]
        assert doc['compact_correction']['payload_read'] is False
    for ref in (DIAGNOSTIC,ACCEPTED,DIAGNOSTIC_DRAIN,FAILURE,RETRIEVAL,GAP,CAPTURE,PRIOR,PROFILE,prepared['request']):
        assert prepared['source_refs'].get(ref['path'])==ref['sha256']
    for ref in (candidate['source'],candidate['closure_binding'],REG,PROFILE,*candidate['closed_predecessor'].values()):
        assert candidate['source_refs'].get(ref['path'])==ref['sha256']


def physical_fields(physical,late,terminal):
    assert physical['schema']=='foundation-212-91685157-physical-closure-v2'
    assert physical['terminal']==CLOSED['terminal'] and physical['verification_drain']==CLOSED['drain']
    assert physical['producer_invocation']==PRODUCER and physical['verifier_invocation']==VERIFIER
    assert physical['publication_authorized'] is physical['producer_pid_alive'] is False
    assert physical['remaining_cgroup_members']==physical['remaining_mounts']==[]
    assert physical['producer_pid']==terminal['producer_pid']==113318
    assert physical['absent_pids']==[113318,113374,968016]
    assert physical['boot_id']==terminal['boot_id']==late['_BOOT_ID']=='6d947943ee2d44eaa0b5bf86f46c9f1f'
    for key in ('producer','guard','timer'):assert terminal[key]==physical[key]
    guard=physical['guard']
    assert guard['InvocationID']==late['_SYSTEMD_INVOCATION_ID']=='f7a887374881495bb31ba194c79171bd'
    assert guard['Id']==late['_SYSTEMD_UNIT']=='horizon-212-91685157-retained-disk-protective-v1.service'
    assert guard['ActiveState']=='failed' and guard['Result']=='exit-code' and guard['ExecMainStatus']=='1'
    assert guard['MainPID']==guard['ControlPID']=='0' and guard['ControlGroup']==guard['Job']==''
    assert late['MESSAGE']=='guarded producer disappeared without a stop intent' and late['__CURSOR'].startswith('s=')
    exit_time=int(physical['producer']['ExecMainExitTimestampMonotonic'])
    start=int(guard['ExecMainStartTimestampMonotonic'])
    assert 0<exit_time<start<=int(late['__MONOTONIC_TIMESTAMP'])<=int(guard['ExecMainExitTimestampMonotonic'])


def accepted_fields(accepted,mode,read):
    """Validate the original build, launch and independent drain as one invocation."""
    assert mode in ('compile','close') and accepted['mode']==mode
    assert accepted['schema']=='foundation-212-91692166-bounded-source-build-v2'
    assert accepted['source_sha256']==VALIDATOR_SHA
    iid=accepted['invocation_id']
    assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert accepted['physically_drained'] is accepted['metadata_qualification_succeeded'] is True
    assert accepted['publication_authorized'] is accepted['replay_admitted'] is False
    assert accepted['pid1_success'].startswith('s=')
    assert re.fullmatch('[0-9a-f]{40}',accepted['source_revision']) and int(accepted['source_revision'],16)
    assert re.fullmatch('[0-9a-f]{64}',accepted['source_sha256']) and int(accepted['source_sha256'],16)
    root=Path(accepted['build']['path']).parent.parent
    assert root==(COMPILE_ROOT if mode=='compile' else CLOSE_ROOT)
    assert accepted['unit']=='qa-foundation-'+root.name.removeprefix('horizon')+'.service'
    launch=read(expect(accepted['launch'],root/'launch.json'))
    drain=read(expect(accepted['verified_drain'],root/'verified-drain.json'))
    build=read(expect(accepted['build'],root/'output/build.json'))
    assert launch['owner']['InvocationID']==drain['invocation_id']==iid
    assert launch['admission']==accepted['admission'] and drain['unit']==accepted['unit']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    for key in ('launch','build','pid1_success'):
        assert drain[key]==accepted[key]
    fields={'build','launch','pid1_success','physically_drained','verified_drain'}
    assert build=={k:v for k,v in accepted.items() if k not in fields}
    spec=read(expect(accepted['source'],root/'sources.json'))
    admission=read(expect(accepted['admission'],root/'admission.json'))
    assert spec['schema']=='foundation-212-91692166-source-qualification-inputs-v2' and spec['cohort']=='e227'
    assert admission['source']==accepted['source'] and admission['unit']==accepted['unit']
    assert admission['roster_release']==spec['native_release']==VALIDATOR_RELEASE
    assert admission['publication_authorized'] is False
    assert admission['duration_seconds']==spec['duration_seconds']==120
    assert admission['persistent_bytes']==spec['persistent_bytes']==128<<20
    assert admission['ram_bytes']==spec['ram_bytes']==(1<<30 if mode=='compile' else 512<<20)
    assert admission['actor']==pin(root/'build.py',spec['operator_hashes']['build.py'])
    assert admission['report']==spec['report']==accepted['report']
    assert admission['dispatch_release']==spec['dispatch_release']==accepted['dispatch_release']
    assert spec['published_revision']==accepted['source_revision'] and spec['mode']==mode
    assert spec['publication_authorized'] is False and accepted['commands']==spec['recipe']['commands']
    assert accepted['commands'] and len(accepted['commands'])==len(accepted['command_results'])
    for command,out in zip(accepted['commands'],accepted['command_results'],strict=True):
        assert command['argv']==out['argv'] and command['phase']==out['phase'] and out['exit_code']==0
    if mode=='compile':
        assert accepted['tests_passed'] is True and accepted['compiler_acceptance'] is None
        assert spec['source_request']==REQUEST
        commands=accepted['commands']
        assert [x['phase'] for x in commands]==['test-compile','tests','source-compile','actual-static-source-validation']
        assert commands[1]['argv']==[str(root/'output/source-tests'),'--test-threads=1']
        source=str(Path(spec['source_tree'])/VALIDATOR)
        assert Path(source).is_absolute()
        for command,name in [(commands[0],'source-tests'),(commands[2],'source')]:
            assert command['argv'].count(source)==1 and command['argv'][-2:]==['-o',str(root/'output'/name)]
            assert command['argv'][0]==spec['recipe']['rustc']['path']
        request=spec['source_request']
        assert commands[3]['argv']==[str(root/'output/source'),'prepare',request['path'],request['sha256'],str(root/'output')]
        selectors=commands[1]['required_selectors']
        assert VALIDATOR_TESTS==set(selectors) and commands[1]['required_passed']==len(selectors)
        assert len(set(selectors))==len(selectors)==accepted['normal_test_count'] ==14
        stdout=accepted['command_results'][1]['stdout']
        for name in selectors:assert stdout.splitlines().count('test '+name+' ... ok')==1
        assert f'test result: ok. {len(selectors)} passed; 0 failed; 0 ignored;' in stdout
        expect(accepted['proposal'],root/'output/static-source.json')
        expect(accepted['artifact'],root/'output/source')
    else:
        assert accepted['compiler_acceptance']==spec['compiler_acceptance']
        expect(accepted['compiler_acceptance'],COMPILE_ROOT/'accepted-build.json')
        expect(accepted['artifact'],COMPILE_ROOT/'output/source')
        request=spec['closure_references']
        static=spec['static_source']
        assert len(accepted['commands'])==1 and accepted['commands'][0]['phase']=='actual-closure-validation'
        assert accepted['commands'][0]['argv']==[accepted['artifact']['path'],'close',static['path'],static['sha256'],
            request['path'],request['sha256'],str(root/'output/source-candidate.json')]
        assert accepted['tests_passed'] is False and accepted['normal_test_count']==0
        expect(accepted['proposal'],root/'output/source-candidate.json')
    assert json.loads(accepted['command_results'][-1]['stdout'])==accepted['proposal']
    return root


def packet_fields(prepared,candidate,diagnostic,profile):
    correction_fields(prepared,candidate)
    assert prepared['request']==diagnostic['request']==REQUEST
    assert prepared['source_rows']==RECORDS and prepared['finalized_bitmap']==BITMAP
    assert (prepared['car_start'],prepared['car_end_exclusive'])==(57098682501,61151135096)
    assert prepared['indexed_new_bytes']==4052452595 and prepared['indexed_full_bytes']==32161430836
    assert prepared['old_source']==PRIOR and prepared['capture']==CAPTURE
    assert prepared['source_bounds']==[FIRST,END] and prepared['new_bounds']==[SEAM+1,END]
    assert prepared['raw_cold_start']==COLD and prepared['original_warm_cursor']==92000597123
    assert prepared['held_input_identities_rechecked'] is prepared['original_index_full_presence_verified'] is True
    assert prepared['original_suffix_sections_verified'] is True and prepared['predecessor_independent_closed'] is False
    assert prepared['compact_only_new']==[91686820]
    assert candidate['registration']==REG and (candidate['first_slot'],candidate['last_slot'])==(FIRST,END)
    assert candidate['target_blockhash']=='61dUtY75QELp8WJ9kGZ6kmu5PvEQyv1ChjN5hCWX931d'
    assert candidate['terminal_accounts_hash']=='5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t'
    assert candidate['target_blockhash']==prepared['headers'][str(END)]['blockhash']
    assert candidate['held_inputs']==diagnostic['held_inputs']==profile['readonly_bindings']
    assert profile['worker']['sha256']==WORKER and profile['source']==PRIOR
    assert len(candidate['held_inputs'])==4 and candidate['held_bootstrap']==profile['bootstrap_custody']
    assert candidate['held_bank']==profile['bootstrap_bank_witness']
    for field in ('profile','held_inputs','held_bootstrap','held_bank','finalized_bitmap','source_rows','checkpoint_names'):
        assert candidate[field]==prepared[field]
    for doc in (prepared,candidate):
        assert doc['epoch']==212 and doc['bootstrap_slot']==FIRST-1 and doc['profile']==PROFILE
        assert doc['all_exclusions']==EXCLUSIONS
        assert (doc['full_positions'],doc['full_blocks'],doc['full_skips'])==(56625,49400,7225)
        assert (doc['new_positions'],doc['new_blocks'],doc['new_skips'])==(7009,6100,909)
        assert doc['successor_full_poh_verified'] is doc['successor_strict_overlap_verified'] is False
        assert doc['replay_admitted'] is doc['publication_authorized'] is False
    assert prepared['checkpoint_names']['sha256']==NAMES_SHA
    assert prepared['headers']=={k:v['result'] for k,v in diagnostic['authenticated_boundaries'].items()}


def bitmap_fields(bits):
    # Prefix ends on a byte boundary. Exactly one low-order presence bit belongs to the final byte.
    assert len(bits)==7079 and bits[-1]==1
    assert hashlib.sha256(bits[:6202]).hexdigest()=='541e885f1c1c0b1ca1e147bd8f968263a60557a0473b36315c74ffda5eec0e8b'
    assert sum(b.bit_count() for b in bits)==49400
    def present(s):
        i=s-FIRST
        return bool(bits[i//8]&(1<<(i%8)))
    assert all(not present(slot) for slot in EXCLUSIONS)
    assert all(present(slot) for slot in (FIRST,SEAM,SEAM+1,91686815,91686824,END))
    assert not any(present(slot) for slot in range(91686816,91686824))


def metadata(acceptance,read):
    assert acceptance==CLOSURE
    diagnostic=gap_proof(read)
    closed=read(expect(acceptance,CLOSE_ROOT/'accepted-build.json'))
    close_root=accepted_fields(closed,'close',read)
    expect(acceptance,close_root/'accepted-build.json')
    assert closed['compiler_acceptance']==COMPILER and closed['proposal']==CANDIDATE
    compiler=read(COMPILER)
    assert compiler['proposal']==STATIC
    static_root=accepted_fields(compiler,'compile',read)
    expect(closed['compiler_acceptance'],static_root/'accepted-build.json')
    assert static_root!=close_root and compiler['invocation_id']!=closed['invocation_id']
    assert compiler['artifact']==closed['artifact'] and compiler['source_sha256']==closed['source_sha256']
    assert compiler['commands'][-1]['argv'][0]==closed['commands'][0]['argv'][0]==compiler['artifact']['path']
    candidate=read(closed['proposal'])
    prepared=read(compiler['proposal'])
    assert candidate['source']==compiler['proposal']==read(closed['source'])['static_source']
    assert prepared['request']==read(compiler['source'])['source_request']
    assert candidate['closure_binding']==read(closed['source'])['closure_references']
    profile=read(PROFILE)
    packet_fields(prepared,candidate,diagnostic,profile)
    manifest=read(candidate['closure_binding'])
    assert manifest['prepared']==compiler['proposal'] and manifest['publication_authorized'] is False
    assert candidate['closed_predecessor']==manifest['receipts']==read(FROZEN)
    for key,reference in CLOSED.items():assert manifest['receipts'][key]==reference
    assert manifest['schema']=='foundation-212-91692166-closure-references-v1'
    assert set(manifest['receipts'])==set(CLOSED)|{'physical_closure','guard_late_event'}
    receipts=manifest['receipts']
    assert receipts['physical_closure']['sha256']=='bea4eab28a5bc63e7a81171cbd819360170539e46192a6b7d732f6f4de3689bf'
    assert receipts['guard_late_event']['sha256']=='36bea8167200442afd887ee143e7253876858a82dfd41a9599f010c629506ef4'
    physical,late=(read(receipts[key]) for key in ('physical_closure','guard_late_event'))
    assert physical['guard_late_event']==receipts['guard_late_event']
    terminal,full,strict,completion,drain=(read(CLOSED[k]) for k in (
        'terminal','full_poh','strict_overlap','completion','drain'))
    physical_fields(physical,late,terminal)
    closure_fields(candidate,terminal,full,strict,completion,drain,profile['checkpoint_obligations'])
    return compiler,closed,prepared,candidate


def verify(acceptance,read,file):
    compiler,closed,prepared,candidate=metadata(acceptance,read)
    file(compiler['artifact'])
    outputs(candidate)
    static_root=COMPILE_ROOT
    for key,name in (('checkpoint_names','epoch-hashes.txt'),('source_rows','compact-candidates.json'),
                     ('finalized_bitmap','finalized.bits')):
        path=file(expect(candidate[key],static_root/'output'/name))
        if key=='finalized_bitmap':bitmap_fields(path.read_bytes())
    return dict(gap=GAP,retrieval=RETRIEVAL,diagnostic=DIAGNOSTIC,diagnostic_acceptance=ACCEPTED,
        original_failure=FAILURE,static=compiler['proposal'],static_acceptance=closed['compiler_acceptance'],
        acceptance=acceptance,candidate=closed['proposal'],compiler_drain=compiler['verified_drain'],
        close_drain=closed['verified_drain'],closure_binding=candidate['closure_binding'],verified_prefix=CLOSED['drain'],
        validator=VALIDATOR,validator_revision=compiler['source_revision'],close_revision=closed['source_revision'],validator_sha256=compiler['source_sha256'])
