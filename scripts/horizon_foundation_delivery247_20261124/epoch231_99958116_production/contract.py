"""Pure source contract for the next retained 231 replay; no host observations."""
from pathlib import Path
import copy
import hashlib
import json

V = Path('/var/lib/jetstreamer')
STATE = V / 'horizon231-99958116-retained-runtime-dec12-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec12-v1')
UNIT = 'horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service'
GUARD_UNIT = 'horizon-231-99958116-retained-protective-dec12-v1.service'
WATCHER = 'epoch231-99958116-retained-terminal-dec12-v1.service'
VERIFY = V / 'horizon231-99958116-retained-private-verification-v1'
REHEARSAL = V / 'horizon231-99958116-production-actor-qualification-dec13-v1'
REHEARSAL_UNIT = 'horizon-qualify-231-99958116-production-actor-dec13-v1.service'
REHEARSAL_GUARD = 'horizon-231-99958116-production-actor-protective-dec13-v1.service'
PRODUCER_CPUS = [16, 17, 18, 19]
GUARD_CPU, WATCHER_CPU = 26, 27
EXCLUSIVE_CPUS = [*PRODUCER_CPUS, GUARD_CPU, WATCHER_CPU]
SIBLINGS = [cpu + 64 for cpu in EXCLUSIVE_CPUS]
FIRST, LAST, BOOTSTRAP = 99_919_375, 99_958_116, 99_919_374
POSITIONS, BLOCKS, SKIPS = 38_742, 35_600, 3_142
OVERLAP_POSITIONS, OVERLAP_BLOCKS, OVERLAP_SKIPS = 30_675, 28_000, 2_675
CHECKPOINTS = [99_919_374, 99_926_737, 99_934_488, 99_941_839, 99_950_049, 99_958_116]
RAW_RANGE = [118_278_697_028, 118_376_056_735]
CHECKPOINT_FIELDS = ['accounts_hash', 'bank_hash', 'capitalization', 'last_blockhash',
                     'next_write_version', 'slot', 'slot_complete', 'tick_height',
                     'transaction_count', 'write_count']
NODE_SHA = 'fbb854ac96633712478a19bbfdecc9d7ed6a1d89ad906f4f8761c840cdd1c987'
WORKER_SHA = 'f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773'
PARENT_REVISION = '54c4e0424910287e903488eb549609ed4367aca5'
HISTORICAL_SHA = 'b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
END_ACCOUNTS = 'EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY'
END_BLOCKHASH = 'HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU'


def ref(path, digest):
    return {'path': str(path), 'sha256': digest}


SOURCE = ref(V / 'horizon231-99958116-retained-source-build-dec12-v1/output/source-candidate.json',
             '42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7')
PARENT = ref(V / 'horizon231-99958116-retained-parent-build-dec12-v1/qualified-parent.json',
             '6d52b6ba2b8c237c83728dd0be2a10fde606fccd6f6139094402f0b54e96750b')
NEGATIVE = ref(V / 'horizon231-99958116-workerless-joint-dec12-v5/verified-drain.json',
               '45ae27f7b86e532019b8dfbf125b5f256139b1de1a09b65cd46c4b06aedc0f96')
EOF = ref(V / 'horizon231-99958116-worker-eof-joint-dec12-v6/verified-drain.json',
          'e6506598afee50e5c4a58ae14f280d79b766e8456a4c9ac455683a00fbcaa3fd')
EOF_STDOUT = ref(V / 'horizon231-99958116-worker-eof-joint-dec12-v6/stdout',
                 '19205ab9c68973e13bf7925228e8817e90000b88238beca2243f655742a0386f')
EOF_SCOPE = ref(V / 'horizon231-99958116-worker-eof-joint-dec12-v6/scope.json',
                '74f603b0705353e523c70613637a3640890ffb8e389716bf9e2f85dad69c4305')
PREDECESSOR = ref(V / 'horizon231-99950049-retained-runtime-dec12-v1/terminal.json',
                  'cc4accae3b660047f10df512fe78affbfdf473d1c7c045aeab53f6afe25bd1c9')
COMPOSITE = ref(V / 'horizon231-99950049-strict-recovery-dec12-v1/root-accepted-composite.json',
                '1d040182389e40b8939487b4b8bf5b38e578245271a7504cd77cc84491eea503')
DONOR_PROFILE = ref(V / 'horizon231-99950049-retained-runtime-dec12-v1/profile.json',
                    '437b8fa0784b3b49204b9b4b68add43227cd4cac3759c73dd70370708cc48447')
MOUNT_HELPER_SHA = '158b4f3833c87439e74e26f83181788e874cbe89372c5197fec75f369feaf340'
PROFILE = ref(STATE / 'profile.json', '591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313')
GUARD = ref(V / 'horizon229-98947168-scratch96-guard-v1/guard',
            '12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def source_fields(source):
    need(source['schema'] == 'foundation-231-99958116-retained-source-candidate-v1', 'source schema')
    need(tuple(source[k] for k in ('epoch', 'bootstrap_slot', 'first_slot', 'last_slot', 'positions', 'blocks', 'skips'))
         == (231, BOOTSTRAP, FIRST, LAST, POSITIONS, BLOCKS, SKIPS), 'source extent')
    need(source['new_segment'] == dict(first=99_950_050, last=LAST, positions=8067, blocks=7600, skips=467), 'new segment')
    overlap = source['strict_overlap']
    need(tuple(overlap[k] for k in ('positions', 'blocks', 'skips')) == (OVERLAP_POSITIONS, OVERLAP_BLOCKS, OVERLAP_SKIPS), 'strict extent')
    need([overlap['raw_write_start'], overlap['raw_write_end_exclusive']] == RAW_RANGE, 'raw cursors')
    need(overlap['all_record_fields_required'] is True and overlap['all_ten_checkpoint_fields_required'] is True, 'raw comparison scope')
    need(overlap['cursor_normalization_authorized'] is False and source['normalization_authorized'] is False, 'normalization prohibited')
    checkpoints = overlap['intermediate_checkpoints'] + [overlap['checkpoint']]
    need([v['slot'] for v in checkpoints] == CHECKPOINTS[1:-1], 'all overlap checkpoints')
    need(all(sorted(v) == CHECKPOINT_FIELDS and v['slot_complete'] is True for v in checkpoints), 'ten checkpoint fields')
    need(source['predecessor_composite'] == COMPOSITE and source['new_snapshot_payload_bytes'] == 0, 'retained predecessor/input')
    need(source['original_unit_succeeded'] is False, 'historical verifier failure retained')
    for key in ('publication_authorized', 'replay_admitted', 'new_replay_verified', 'new_full_poh_verified', 'new_strict_overlap_verified'):
        need(source[key] is False, key)
    metadata = source['target_snapshot']['row']['metadata']
    need((metadata['bucket'], metadata['generation'], metadata['size']) ==
         ('mainnet-beta-ledger-us-ny5', '1633715442173132', '10297474046'), 'terminal GCS identity')
    need(metadata['name'] == f'99791404/hourly/snapshot-{LAST}-{END_ACCOUNTS}.tar.zst', 'terminal snapshot name')
    need(source['target_snapshot']['fresh_metadata_authenticated'] is False, 'historical authority must remain labelled')
    return overlap


def predecessor_fields(terminal, composite, source):
    output = terminal['private_output']
    need(terminal['invocation_id'] == '5670c9bfb7a4471da5d00afa034563bb', 'predecessor invocation')
    need(terminal['failure'] is None and terminal['producer_drained'] is True and terminal['guard_drained'] is True, 'predecessor drain')
    need(terminal['last_slot'] == 99_950_049 and terminal['recorded_positions'] == OVERLAP_POSITIONS, 'predecessor extent')
    need(output['terminal_checkpoint'] == source['strict_overlap']['checkpoint'], 'predecessor terminal Bank')
    need([v['checkpoint'] for v in output['intermediate_checkpoints']] == source['strict_overlap']['intermediate_checkpoints'], 'predecessor intermediate Banks')
    need(composite['original_unit_succeeded'] is False and composite['normalization_authorized'] is False, 'recovery history')
    need(composite['full_poh_verified'] is True and composite['strict_overlap_verified'] is True and composite['collector_drained'] is True, 'accepted recovered prior closure')
    need((composite['positions'], composite['overlap_positions']) == (OVERLAP_POSITIONS, 22465), 'old overlap is not new overlap')
    need(composite['full_poh_invocation'] == 'ce2a5958bffe4d188f0219a43bf45cac'
         and composite['overlap_invocation'] == 'e20f7c36408148048816956df0ca4781', 'recovery invocations')
    need(output['archive']['sha256'] == 'fdf09e931b21c09b3d164f1f5d9fd2a560685d5b83568caeb5a9a727668b3b9d', 'retained overlap archive')
    return output['archive']


def fixture_fields(negative, eof, stdout, scope, parent):
    for value, phase in ((negative, 'workerless'), (eof, 'worker-eof')):
        need(value['schema'] == 'foundation-231-99958116-namespace-drain-v1' and value['phase'] == phase, 'fixture schema/phase')
        need(all(value[k] is True for k in ('producer_drained', 'guard_drained', 'scratch_drained')), 'actual fixture drains')
        need(value['parent_confirmation'] == PARENT and value['mount_helper']['sha256'] == MOUNT_HELPER_SHA, 'qualified namespace source')
        need(value['replay_admitted'] is False and value['publication_authorized'] is False, 'fixture is not replay')
    need(eof['negative'] == NEGATIVE and eof['scope'] == EOF_SCOPE and eof['stdout'] == EOF_STDOUT, 'exact fixture chain')
    need(eof['producer']['InvocationID'] == stdout['invocation'] == '66a8bc85820748fbb3dd92f788754ff6', 'EOF invocation')
    need(eof['guard_invocation'] == '1503ceedee2845e989996138586b92f9', 'EOF guard invocation')
    need(stdout['scope'] == EOF_SCOPE and stdout['parent_started'] is False and stdout['replay_started'] is False, 'no prior production')
    need(stdout['worker_started'] is True and stdout['protocol_frames_sent'] == 0, 'EOF only')
    need(parent['source_revision'] == PARENT_REVISION and parent['parent']['sha256'] == NODE_SHA
         and parent['worker']['sha256'] == WORKER_SHA and parent['physical_readback_scope_drained'] is True, 'qualified images')
    d = scope['profile']
    need(d['parent']['confirmation'] == PARENT and d['parent']['source'] == SOURCE and d['parent']['revision'] == PARENT_REVISION, 'profile parent/source')
    need(d['parent']['parent_copy_source'] == dict(file='jetstreamer-node/src/historical.rs', sha256=HISTORICAL_SHA), 'compiled worker-copy source')
    need(d['root'] == d['run_root'] == str(ROOT) and d['scratch_bytes'] == 96 << 30, 'namespace root')
    need(d['node']['sha256'] == NODE_SHA and d['worker']['sha256'] == WORKER_SHA, 'fixture images')
    rows = d['file_bindings']
    need(len(rows) == 18 and len({r['destination'] for r in rows}) == len(rows), 'exact file bindings')
    need(sum(r['kind'] == 'index' for r in rows) == 3 and sum(r['kind'] == 'snapshot' for r in rows) == 1, 'single-copy inputs')
    proof = stdout['worker_exec_proof']
    need(proof['parent_confirmation'] == PARENT and proof['source_candidate'] == SOURCE, 'worker proof lineage')
    need(proof['source_mount_flags'] == ['ro', 'nosuid', 'nodev', 'noexec'], 'source remains noexec')
    need(proof['copy']['sha256'] == WORKER_SHA and proof['copy']['identity']['size'] == 8972784, 'copied image')
    need(proof['copy']['identity'] == proof['child_executable_identity'], 'actual executed inode')
    need(proof['child_cgroup'] == '0::/system.slice/' + eof['unit'], 'EOF child owner')
    need(proof['child_mount_namespace'] == proof['producer_mount_namespace'], 'EOF child namespace')
    need(all(proof[k] == 0 for k in ('stdin_bytes_sent', 'returncode', 'stdout_bytes', 'stderr_bytes')), 'zero-frame successful EOF')
    need(proof['child_reaped'] is True and proof['initialize_request_sent'] is False and proof['replay_requested'] is False, 'EOF lifecycle')
    attestation = proof['child_exec_attestation']
    expected = (proof['copy']['path'] + '\0').encode()
    need(attestation['matched_observations'] == [dict(start_ticks=proof['child_start_ticks'], cmdline_bytes=len(expected),
        cmdline_sha256=hashlib.sha256(expected).hexdigest())] * 2, 'two exact same-child observations')
    return copy.deepcopy(d)
