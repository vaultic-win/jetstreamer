"""Review only the old small pinned controls. Never opens held inputs or archives."""
from pathlib import Path
import os
import runpy
import stat

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / 'contract.py'))
P = HERE.with_name('epoch231_closed264_v1046') / 'current266.py'
assert C['sha'](P.read_bytes()) == '9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b'
V = runpy.run_path(str(P))
K = Path('/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1')
A = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
pin = V['pin']
PROFILE = pin(K / 'profile.json', '32181df1e7e5ede8e8734421e221769acbe049bff10d9e5fec01b56ae09ba8e0')
PREFLIGHT = pin(K / 'preflight.json', '98c0e8d83820885bc3bb997390318ccb876c9868188f60044af2b104640a7bfc')
LISTING = pin(A / '264-ny5-hourly-metadata-frt.json',
              '61518b2ab20ea10dc2cd4b1573b45ce72b3d52ee08a7d111e4db1c3ccbdc5419')
SEAM_RPC = pin(A / '264-next-114156709/retained-source-dec12-v1/rpc/114156709-response.json',
               '3583b05cc050f9eaa6743cb18fe8d1b81a1b98871dd9e257f3e67a785081ab7a')
INDEX_DIGEST = 'c3f2979e58799fae329aa06e4aa93633f08143299b833bbd90df6b1851395511'
SCHEMA = 'foundation-264-114163221-retained-basis-v1'


def read(ref):
    path = Path(ref['path'])
    st = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    assert 0 < st.st_size <= (1 << 20)
    if ref == LISTING:
        # An older inventoried user-owned listing has mode 0600. Its exact
        # historical SHA and an independent new authenticated lookup are required.
        assert st.st_uid == 1000 and stat.S_IMODE(st.st_mode) == 0o600
    else:
        assert st.st_uid == 0 and not st.st_mode & 0o222
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        assert os.fstat(fd) == st
        b = f.read((1 << 20) + 1)
        assert len(b) == st.st_size and C['sha'](b) == ref['sha256']
    after = path.lstat()
    for k in ('st_dev', 'st_ino', 'st_uid', 'st_nlink', 'st_mode', 'st_size', 'st_mtime_ns', 'st_ctime_ns'):
        assert getattr(st, k) == getattr(after, k)
    return C['decode'](b)


def closure(read):
    h = V['H']
    terminal = read(h['TERMINAL'])
    assert terminal['state'] == 'checkpoint-verified' and terminal['failure'] is None
    assert terminal['producer_drained'] is terminal['guard_drained'] is True
    assert terminal['invocation_id'] == h['PRODUCER_IID'] and terminal['recorded_positions'] == 28173
    assert terminal['publication_authorized'] is False
    producer, guard = terminal['producer'], terminal['guard']
    assert producer['Result'] == 'success' and producer['ExecMainStatus'] == '0'
    assert guard['InvocationID'] == h['GUARD_IID'] and guard['ExecMainStatus'] == '1'
    assert guard['Result'] == 'exit-code'
    elapsed = int(producer['ExecMainExitTimestampMonotonic']) - int(producer['ExecMainStartTimestampMonotonic'])
    late = int(guard['ExecMainExitTimestampMonotonic']) - int(producer['ExecMainExitTimestampMonotonic'])
    assert elapsed == 15026269033 and late == 57323353
    failed = read(h['FAILURE'])
    assert failed['invocation_id'] == h['DISPATCH_IID'] and failed['physically_drained'] is True
    assert failed['admission_issued'] is failed['verifier_started'] is failed['verification_accepted'] is False
    assert failed['actual_schema'] == terminal['schema'] and failed['expected_schema'] != terminal['schema']
    dispatch = read(V['DRAIN264'])
    assert dispatch['invocation_id'] == '77d2067d3b48424a9a92d25878550741'
    assert dispatch['dispatch_success'] is dispatch['physically_drained'] is dispatch['verifier_started'] is True
    admission, launch = read(V['ADMISSION264']), read(V['LAUNCH264'])
    assert admission['dispatch'] == dispatch['dispatch']
    assert dispatch['launch'] == V['LAUNCH264'] and dispatch['admission'] == V['ADMISSION264']
    assert failed['terminal'] == admission['terminal'] == launch['terminal'] == dispatch['terminal'] == h['TERMINAL']
    assert launch['owner']['InvocationID'] == V['VERIFY_IID']
    verified = V['verification264'](read)
    assert verified == V['CLOSURE264'] and read(verified['full'])['reader'] == admission['verifier']
    return dict(terminal=h['TERMINAL'], invocation=terminal['invocation_id'], producer_elapsed_us=elapsed,
                guard_invocation=h['GUARD_IID'], guard_exit_code=1, guard_after_producer_us=late,
                failed_dispatch=h['FAILURE'], repaired_dispatch=V['DRAIN264'], admission=V['ADMISSION264'],
                launch=V['LAUNCH264'], verification=verified, verifier_invocation=V['VERIFY_IID'],
                collector_invocation=V['COLLECT_IID'], previous_strict_positions=20740,
                previous_full_positions=28173, current_live_owner_recheck=False)


def basis(read=read):
    historical = read(LISTING)
    listing = C['listing'](historical['rows'])
    assert historical['uri'] == C['PATTERN'] and listing['unique_rows'] == 60
    p, pre = read(PROFILE), read(PREFLIGHT)
    assert pre['profile'] == PROFILE and p['source'] == pre['source']
    assert pre['native_mount_and_cli_preflight_passed'] is pre['copied_worker_eof_qualified'] is True
    assert pre['restored_bank'] == p['bootstrap_bank_witness']
    assert pre['bootstrap_custody'] == p['bootstrap_custody']
    assert p['source']['sha256'] == 'e95089e3bc8784c735ef8e7cbdbc09de5ad0a4caffe8a138214b046d2713548b'
    s = read(p['source'])
    assert s['raw_write_translation'] is False and s['strict_all_record_fields_required'] is True
    assert s['full'] == C['PRIOR'] and s['target_blockhash'] == C['SEAM']['blockhash']
    assert s['source_refs'][SEAM_RPC['path']] == SEAM_RPC['sha256']
    assert read(SEAM_RPC)['result'] == C['SEAM']
    seam_metadata = C['identity']('seam', read(s['terminal_metadata']))
    assert (str(s['terminal_generation']), s['terminal_size']) == (seam_metadata['generation'], seam_metadata['size'])
    history = closure(read)
    out = read(history['terminal'])['private_output']
    assert out['native_manifest_complete_verified'] is True
    assert out['bootstrap_checkpoint'] == p['checkpoint_obligations']['114128536']
    old = dict(p['checkpoint_obligations'], **{'114156709': out['terminal_checkpoint']})
    assert sorted(map(int, old)) == list(C['NAMES'])[:-1]
    fields = {'slot', 'accounts_hash', 'bank_hash', 'capitalization', 'last_blockhash', 'next_write_version',
              'slot_complete', 'tick_height', 'transaction_count', 'write_count'}
    for slot, checkpoint in old.items():
        assert set(checkpoint) == fields and checkpoint['slot'] == int(slot)
        assert checkpoint['slot_complete'] is True
        assert C['NAMES'][int(slot)] == f"snapshot-{slot}-{checkpoint['accounts_hash']}.tar.zst"
    assert old['114156709']['last_blockhash'] == C['SEAM']['blockhash']
    assert old['114128536']['next_write_version'] == 182944945730
    assert old['114156709']['next_write_version'] == 183083200142
    held = p['readonly_bindings']
    assert len(held) == 7 and sum(x['size'] for x in held) == 26961723602
    assert len({(x['device'], x['inode']) for x in held}) == 7
    for row, prior in zip(held, s['held_inputs'], strict=True):
        assert row == dict(prior, destination=row['destination'])
    assert held[3]['sha256'] == INDEX_DIGEST and held[3]['size'] == 5184000
    assert read(s['finalized_index'])['raw_index'] == pin(Path(held[3]['path']), INDEX_DIGEST)
    assert held[0]['size'] == C['PINNED'][C['BOOT']]['size']
    names = ''.join(n + '\n' for n in C['NAMES'].values()).encode()
    assert names == (HERE / 'epoch-hashes.txt').read_bytes()
    assert names.startswith((HERE.with_name('epoch264_114156709_production') / 'epoch-hashes.txt').read_bytes())
    proposed_root = '/home/ubuntu/.jetstreamer-private/qualification-264-114163221-retained-v1'
    proposed = []
    for row in held:
        dest = Path(row['destination']).relative_to(p['run_root'])
        proposed.append(dict(row, destination=str(Path(proposed_root) / dest)))
    return dict(schema=SCHEMA, prior_profile=PROFILE, prior_preflight=PREFLIGHT, prior_history=history,
                historical_listing=LISTING, historical_as_of=historical['time'], historical_candidate=listing,
                current_generation_authenticated=False, terminal_generation=None, terminal_size=None,
                baseline_header=SEAM_RPC, baseline_metadata=s['terminal_metadata'], prior_index=s['finalized_index'],
                intended_run_root=proposed_root, proposed_readonly_bindings=proposed,
                original_archive=out['archive'], original_manifest=out['manifest'],
                expected_checkpoints=old, checkpoint_names_sha256=C['sha'](names),
                strict=dict(C['PRIOR'], first_slot=C['BOOT']+1, last_slot=C['PREV'],
                            raw_write_start=182944945730, raw_write_end_exclusive=183083200142,
                            all_record_fields=True, raw_write_translation=False),
                new=dict(first_slot=C['PREV']+1, last_slot=C['LAST'], positions=C['LAST']-C['PREV']),
                full=dict(first_slot=C['BOOT']+1, last_slot=C['LAST'], positions=C['LAST']-C['BOOT']),
                **{k: p[k] for k in ('source', 'source_acceptance', 'bootstrap_custody',
                                      'bootstrap_bank_witness', 'node', 'worker')},
                transfer_bytes=0, current_held_inputs_revalidated=False, current_fit=False,
                source_qualified=False, reserved=False, admission_issued=False, publication_authorized=False)
