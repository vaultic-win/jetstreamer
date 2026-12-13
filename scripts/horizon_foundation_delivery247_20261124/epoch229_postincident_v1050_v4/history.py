"""Read the exact incident, original placement, retained boot and predecessor records.

Metadata only. The current host, runtime approval, fresh fit and execution evidence
are deliberately outside this historical check.
"""
import hashlib
import json
import re
import stat
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOOT = '6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
PRIVATE = Path('/home/ubuntu/.jetstreamer-private')
OLD = PRIVATE/'qualification-229-99001853-retained-disk-v1'
OLD_STATE = Path('/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1')
OLD_TRACE = PRIVATE/'qualification-229-99001853-retained-evidence-v1'
OLD_ROOT = dict(device=66305, inode=6845959)
PIN_SHA = '9d92e2a3ba552a86dcbdc1a883dea795fb1807019eb34560f627e1b188be8f84'
PARENT_REV = '020072ed000f238993ace34744ea21f4d6ef6195'
PARENT_SHA = '62ab70dd94d3936426185900690eaf8667692a441fb6b76b6994b69119be33c7'
WORKER_SHA = 'eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017'
GUARD_SHA = '12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'
ORIGINAL = '92c5bbb0ccd6446095137ac7780dead9'
PRODUCER = 'horizon-qualify-229-99001853-retained-disk-v1.service'
GUARD = 'horizon-229-99001853-retained-disk-protective-v1.service'
WATCHER = 'epoch229-99001853-retained-disk-terminal-v1.service'
DISPATCH = 'foundation-229-99001853-retained-verification-dispatch-v1.service'
FAILED = {PRODUCER:'adaa597fe2e642fe9d113729312a7523', WATCHER:'99c169d9ec65434d992c363ed92986c1',
          DISPATCH:'aa3bf19ade9a45b4b2071811998ee209', GUARD:'2bbe79dd63ef43aba81d2f218ed709f3'}
INACTIVE = {'foundation-229-99001853-retained-strict-prefix-v1.service',
            'foundation-229-99001853-retained-verification-collect-v1.service',
            'qa-foundation-229-99001853-retained-private-verification-v1.service'}
TIMER = GUARD.removesuffix('.service')+'.timer'
KINDS = ('bootstrap','genesis','checkpoint_names','compact_slot_to_cid','compact_cid_to_offset','historical_worker')
CHECK = {'slot','bank_hash','accounts_hash','last_blockhash','capitalization','tick_height',
         'transaction_count','next_write_version','write_count','slot_complete'}
RAW = (114826385320,114850359924,114874997569)
REPAIRS = [98979572,98981869,98984299,98985338,98989414,98989675]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pins():
    content = (HERE/'history.json').read_bytes()
    assert __debug__ and digest(content) == PIN_SHA
    return json.loads(content)


def read(ref):
    path = Path(ref['path'])
    assert path.is_absolute() and path.resolve(strict=True) == path and path.suffix == '.json'
    def identity():
        st = path.lstat()
        assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0
        assert st.st_mode & 0o222 == 0 and 0 < st.st_size <= 5<<20
        return tuple(getattr(st,k) for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'))
    before = identity()
    data = path.read_bytes()
    assert identity() == before and digest(data) == ref['sha256'], path
    return json.loads(data)


def observed_units(census):
    for name in FAILED.keys() | INACTIVE:
        x = census[name]
        assert x['Id'] == name and x['MainPID'] == x['NRestarts'] == '0' and x['ControlGroup'] == ''
        assert x['InvocationID'] == FAILED.get(name,'')
        if name in FAILED:
            assert (x['ActiveState'],x['SubState'],x['Result'],x['ExecMainStatus']) == ('failed','failed','exit-code','1')
        else:
            assert (x['ActiveState'],x['SubState'],x['Result'],x['ExecMainStatus']) == ('inactive','dead','success','0')


def incident(d,p):
    c, fleet = d['report'], d['fleet']
    assert c['configuration'] == p['configuration'] and c['fleet'] == p['fleet']
    linked = d['configuration']['evidence_additions']['229']
    for key in ('profile','registration','watcher','admission','runner','guard_plan','guard_fit',
                'guard_admission','startup','runtime_seal','assets_seal','preflight','release',
                'dispatch','dispatch_seal','install','incident','orphan'):
        assert p[key] in linked, key
    assert [x['state'] for x in fleet['epochs'] if x['epoch'] == 229] == ['failed-needs-repair']
    observed_units(fleet['unit_census'])
    original, orphan = d['incident'], d['orphan']
    assert original['boot_id'] == orphan['boot_id'] == BOOT
    assert original['all_interrupted_drained'] is True and original['guard_drain'] == p['orphan']
    assert original['reclaimed_bytes'] == 0 and original['verification_accepted'] is original['publication_authorized'] is False
    x, g = original['epochs']['229'], orphan['guards']['229']
    assert x['epoch'] == 229 and x['publication_authorized'] is False
    assert x['physically_drained'] is x['guard_drained'] is x['watcher']['physically_drained'] is True
    assert x['original_iid'] == d['registration']['invocation_id'] == ORIGINAL
    assert x['original_pid'] == d['registration']['main_pid'] == 1111726
    assert x['registration'] == g['registration'] == p['registration']
    assert x['watcher']['original_iid'] == d['watcher']['watcher']['InvocationID'] == 'b88fbf7132174ec695549e898f191354'
    assert x['watcher']['registration'] == p['watcher'] and d['watcher']['registration'] == p['registration']
    assert x['replacement_iid'] == FAILED[PRODUCER] and x['watcher']['replacement_iid'] == FAILED[WATCHER]
    assert x['dispatch']['invocation_id'] == FAILED[DISPATCH]
    assert g['guard'] == p['guard_plan'] and g['producer'] == x['exit_properties'] and g['guard_after'] == x['guard_exit']
    for name, row in ((PRODUCER,g['producer']), (GUARD,g['guard_after']),
                      (WATCHER,x['watcher']['exit_properties']), (DISPATCH,x['dispatch']['exit_properties'])):
        assert row['Id'] == name and row['InvocationID'] == FAILED[name]
        assert row['ControlPID'] == row['MainPID'] == '0' and row['Job'] == row['ControlGroup'] == ''
        assert row['ActiveState'] == 'failed' and row['ExecMainStatus'] == '1'
    for row in (g['timer_after'], x['timer_exit']):
        assert row['ActiveState'] == 'inactive' and row['Id'] == TIMER and row['Job'] == ''
    assert d['dispatch']['producer'] == PRODUCER and d['dispatch']['registration'] == p['registration']
    assert d['install']['registration'] == p['registration'] and d['install']['scope'] == p['dispatch']
    assert d['install']['original_files_unchanged'] is True and d['install']['seal'] == p['dispatch_seal']


def historical_placement(d,p):
    a, r, g, ready = (d[k] for k in ('admission','registration','guard_plan','startup'))
    profile = d['profile']
    assert a['admitted'] is True and a['publication_authorized'] is False and a['preflight'] == p['preflight']
    assert a['profile'] == r['profile'] == d['runner']['profile'] == d['preflight']['profile'] == p['profile']
    assert r['admission'] == p['admission'] and r['runner_plan'] == p['runner'] and r['guard_release_fit'] == p['guard_fit']
    assert r['guard_plan'] == ready['guard_plan'] == p['guard_plan']
    assert r['unit'] == profile['unit'] == g['unit'] == PRODUCER
    assert r['run_root'] == profile['run_root'] == g['worker_root'] == str(OLD)
    assert profile['trace_directory'] == str(OLD_TRACE) and profile['trace_backing'] == str(OLD/'trace')
    assert profile['state_root'] == str(OLD_STATE) and profile['argv'] == d['runner']['argv']
    assert profile['guard']['sha256'] == GUARD_SHA and profile['guard'] == d['runner']['guard']
    assert profile['guard_timer'] == TIMER and profile['terminal_unit'] == WATCHER
    assert g['invocation_id'] == ready['producer']['producer_invocation_id'] == ORIGINAL
    assert g['maximum_root_physical_bytes'] == profile['disk_bytes_whole_tree'] == 384<<30
    assert profile['producer_ram_bytes'] == 192<<30 and profile['total_candidate_hard_memory_bytes'] == 209916526592
    assert profile['placement_home_bytes'] == 423188496384 and profile['swap_bytes'] == 0
    assert profile['runtime_maximum_seconds'] == 14400 and profile['exclusive_cpus'] == [*range(8),*range(64,72)]
    rows = profile['readonly_bindings']
    assert tuple(x['kind'] for x in rows) == KINDS and len({x['inode'] for x in rows}) == 6
    assert len({x['destination'] for x in rows}) == 6
    view = ready['disk_layout']
    assert view['writable'][str(OLD)] == OLD_ROOT and view['filesystem'] == 'ext4'
    assert view['owner']['InvocationID'] == ORIGINAL and view['process_start_ticks'] == r['process_start_ticks'] == 27089142
    assert set(view['readonly']) == {row['destination'] for row in rows}
    for row in rows:
        meta = d['kernel_result']['bindings'][row['kind']]
        assert {k:v for k,v in row.items() if k not in ('kind','path','destination','sha256')} == meta
        assert row['device'] == 66305 and row['size'] > 0 and row['mode'] & 0o222 == 0
        assert Path(row['destination']).is_relative_to(OLD) and not Path(row['path']).is_relative_to(OLD)
        assert all(view['readonly'][row['destination']][k] == row[k] for k in ('device','inode'))
    assert {k:v for k,v in rows[0].items() if k not in ('kind','destination')} == d['bootstrap_custody']['file']
    assert rows[-1]['size'] == 9129360 and rows[-1]['mode'] == 0o555
    assert {k:rows[-1][k] for k in ('path','sha256')} == profile['worker'] == r['worker']


def boot_chain(d,p):
    profile, src, terminal = d['profile'], d['finalized_source'], d['predecessor_terminal']
    output, cold = terminal['private_output'], d['bootstrap_bank_witness']
    for k in ('bootstrap_bank_witness','bootstrap_custody','predecessor_terminal'):
        assert d['admission'][k] == profile[k] == p[k]
    assert d['bootstrap_custody']['generation'] == '1633247235421525'
    assert d['bootstrap_custody']['file']['size'] == 10186258800
    assert cold['producer_drained'] is cold['guard_drained'] is True and cold['publication_authorized'] is False
    probe = cold['result']
    assert probe['replay_entries_processed'] == 0 and probe['publication_authorized'] is False
    assert probe['comparison'] == dict(consensus_match=True,differing_consensus_fields=[],write_version_cursor_match=False)
    checkpoint, warm = probe['checkpoint'], probe['reference']
    assert checkpoint == output['bootstrap_checkpoint'] and set(checkpoint) == set(warm) == CHECK
    assert all(checkpoint[k] == warm[k] for k in CHECK-{'next_write_version','write_count'})
    assert (checkpoint['slot'],checkpoint['next_write_version'],checkpoint['write_count']) == (98978468,RAW[0],0)
    assert (warm['next_write_version'],warm['write_count']) == (114805666667,2792)
    assert terminal['state'] == 'checkpoint-verified' and terminal['failure'] is None
    assert terminal['producer_drained'] is terminal['guard_drained'] is output['native_manifest_complete_verified'] is True
    assert terminal['publication_authorized'] is False and terminal['recorded_positions'] == 15636
    assert terminal['invocation_id'] == '4e443ceac5174d4c891b2501ceae5f84'
    assert terminal['first_slot'] == 98978469 and terminal['last_slot'] == 98994104
    poh, drain = d['predecessor_poh'], d['predecessor_poh_drain']
    assert poh['terminal'] == p['predecessor_terminal'] and drain['completion'] == p['predecessor_poh']
    assert poh['launch'] == drain['launch'] and poh['producer_invocation'] == terminal['invocation_id']
    assert poh['verifier_invocation'] == drain['verifier_invocation'] == '108ccdc5787343da9f968ada1337cbb8'
    assert poh['full_poh_verified'] is drain['guarded_producer_closed'] is True and drain['pid1_success_cursor']
    assert (poh['positions'], poh['blocks'], poh['skipped_slots']) == (15636,14500,1136)
    assert poh['publication_authorized'] is drain['publication_authorized'] is False
    closed = profile['closed_predecessor']
    assert closed == src['closed_predecessor'] == d['startup_prerequisites']['closed']
    assert all(poh[k] == output[k] == closed[k] for k in ('archive','manifest'))
    strict = d['predecessor_strict_drain']
    result = strict['result']
    assert strict['strict_overlap_verified'] is result['strict_overlap_accepted'] is True and strict['pid1_success_cursor']
    assert result['normalized_history_accepted'] is strict['publication_authorized'] is result['publication_authorized'] is False
    assert (result['first_slot'],result['last_slot'],result['positions'],result['blocks'],result['skips']) == (98978469,98986209,7741,7200,541)
    assert (result['raw_write_start'],result['raw_write_end_exclusive']) == RAW[:2]
    assert result['successor'] == p['predecessor_terminal'] and result['successor_invocation'] == terminal['invocation_id']
    assert result['successor_drain'] == p['predecessor_poh_drain'] and result['successor_full_poh'] == p['predecessor_poh']
    checks = profile['retained_checkpoints']
    assert checks == [result['checkpoint'],output['terminal_checkpoint']] == d['startup_prerequisites']['checkpoints']
    for check,slot,cursor in zip(checks,(98986209,98994104),RAW[1:],strict=True):
        assert set(check) == CHECK and check['slot'] == slot and check['slot_complete'] is True and check['next_write_version'] == cursor
    assert profile['strict_overlap_required'] == src['overlap']
    overlap = src['overlap']
    assert overlap['checkpoint'] == checks[1] and overlap['history_exception_allowed'] is False
    assert overlap['strict_comparison_required'] is overlap['all_ten_checkpoint_fields_required'] is True
    assert (overlap['first'],overlap['last'],overlap['positions'],overlap['blocks'],overlap['skips']) == (98978469,98994104,15636,14500,1136)
    assert (overlap['raw_write_start'],overlap['raw_write_end_exclusive']) == (RAW[0],RAW[2])
    assert src['new_segment'] == profile['new_segment'] == dict(first=98994105,last=99001853,positions=7749,blocks=7300,skips=449)
    assert [profile['expected_'+k] for k in ('positions','blocks','skips')] == [src[k] for k in ('positions','blocks','skips')] == [23385,21800,1585]
    assert profile['causal_repairs_preserved'] == src['causal_repairs_preserved'] == REPAIRS
    assert profile['required_signed_repair_count'] == src['required_signed_repair_count'] == 21
    assert profile['signed_registry_sha256'] == '3e95f53e66d81e9554bd6628d0a56bd94cc4f19582e98f08949f591a987101b3'
    assert profile['expected_restored_write_cursor'] == profile['expected_worker_restore_cursor'] == RAW[0]


def executables(d,p):
    profile, ready = d['profile'], d['startup_prerequisites']
    parent, confirm, worker = d['compiler_drain'], d['parent_confirmation'], d['worker_compiler_drain']
    eof, denied, kernel = d['copied_worker_eof_drain'], d['exact_disk_namespace_fixture'], d['kernel_result']
    assert parent['source_revision'] == profile['parent_source_revision'] == PARENT_REV
    assert parent['parent'] == confirm['parent'] == ready['parent_image'] == eof['parent']
    assert ready['sealed_node'] == profile['node'] and profile['node']['sha256'] == parent['parent']['sha256'] == PARENT_SHA
    assert profile['worker'] == parent['worker'] == confirm['worker'] == worker['worker'] == eof['worker']
    assert profile['worker']['sha256'] == WORKER_SHA and ready['worker'] == p['worker_compiler_drain']
    assert confirm['verified_drain'] == ready['parent'] == eof['parent_drain'] == p['compiler_drain']
    assert eof['confirmation'] == ready['confirmation'] == p['parent_confirmation']
    assert confirm['readback_physically_drained'] is parent['cgroup_drained'] is parent['mount_drained'] is True
    assert parent['pid1_success_cursor'] and confirm['readback_pid1_success_cursor'] and worker['pid1_success_cursor']
    assert len(set(parent['passed_native_tests'])) == 5
    assert parent['probe_exit_codes'] == {'correct-worker':0,'foreign-epoch':2,'wrong-worker':2}
    assert worker['producer_cgroup_drained'] is worker['final_stdio_fixture_checked_retained_executable'] is True
    assert kernel['errno'] == 'EACCES' and kernel['invocation'] == denied['invocation']
    assert re.fullmatch(re.escape(str(OLD))+r'/scratch/\.historical-runtime/jetstreamer-historical-parent-[A-Za-z0-9]+/bound-worker/historical-worker',kernel['denied_path'])
    assert denied['evidence']['result.json'] == ready['kernel_result']['sha256'] == p['kernel_result']['sha256']
    assert denied['guard_drained'] is denied['mount_drained'] is denied['producer_drained'] is True
    assert kernel['worker_started'] is denied['worker_started'] is False
    assert d['fixture_retirement']['drain_sha256'] == p['exact_disk_namespace_fixture']['sha256'] and d['fixture_retirement']['image_absent'] is True
    assert eof['negative_fixture'] == ready['denial'] == p['exact_disk_namespace_fixture']
    assert ready['eof'] == p['copied_worker_eof_drain'] and ready['source'] == p['finalized_source']
    assert eof['producer_drained'] is eof['guard_drained'] is eof['fixture_drained'] is True
    assert eof['copied_worker_eof_qualified'] is eof['privileges_dropped'] is eof['worker_started'] is ready['guarded_copy_exit_verified'] is True
    assert eof['stdin_bytes_sent'] == 0 and eof['initialize_request_sent'] is eof['replay_requested'] is False
    assert all(d[name]['publication_authorized'] is False for name in ('compiler_drain','parent_confirmation','worker_compiler_drain','copied_worker_eof_drain','exact_disk_namespace_fixture','kernel_result'))
    assert all(profile[name] == p[name] for name in ('compiler_drain','parent_confirmation','worker_compiler_drain','copied_worker_eof_drain',
               'exact_disk_namespace_fixture','fixture_retirement','predecessor_poh_drain','predecessor_strict_drain','finalized_source','startup_prerequisites'))


def validate(reader=read):
    assert __debug__
    p = pins()
    d = {name:reader(ref) for name,ref in p.items()}
    incident(d,p)
    historical_placement(d,p)
    boot_chain(d,p)
    executables(d,p)
    return d['profile']


def summary():
    profile = validate()
    return dict(schema='foundation-229-postincident-prerequisites-v1', pins_sha256=PIN_SHA,
                evidence=pins(), old_attempt=ORIGINAL, old_boot=BOOT, failed_units=FAILED,
                inactive_units=sorted(INACTIVE), old_root=OLD_ROOT, current_live_state_checked=False,
                retained_boot=98978468, prior_verified_through=98994104, target=99001853,
                raw_cursors=list(RAW), total_positions=23385, strict_overlap_positions=15636,
                new_segment=profile['new_segment'], held_file_count=6,
                held_bytes=sum(row['size'] for row in profile['readonly_bindings']),
                namespace_requalification_required=True, replay_admitted=False,
                publication_authorized=False, reclaimed_bytes=0, capacity_credit_bytes=0)


if __name__ == '__main__':
    print(json.dumps(summary(),sort_keys=True))
