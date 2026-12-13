"""Validate only the actual finalized RPC capture and original-index comparison."""
from pathlib import Path
import hashlib
import json
import re
import runpy
import stat


if not __debug__:
    raise RuntimeError('Assertions required')
RPC_ROOT = Path('/home/ubuntu/.jetstreamer-private/epoch212-after91692166-to-91720454-headers-dec13-v1')
RPC = dict(path=str(RPC_ROOT / 'rpc.json'), sha256='45a6fb0fb5bc0361dbff809e7d764496d1f1a171c105e00041336a45fb74a867')
INDEX = 'f5886877bd9205d7873e13e566b6138757f84a605b1abecf4bc85d8949366c9f'
BITS = 'a2ec8ec282fb4bbe1cb82257d6e91465bbab416f8e49892c6327d8140ddf920c'
NAMES = '9977cbfb0d652961e285eb9377ed7d5cf8edca005b881d7438e09f74157a18fe'
SUMMARY = dict(checkpoint_block_counts={'91699179':6000, '91706305':12300, '91713367':18500, '91720454':24700},
               finalized=True, first_new=91692167, full_blocks=74100, full_positions=84913, full_skips=10813,
               index_comparison_pending=True, new_blocks=24700, new_positions=28288, new_skips=3588,
               terminal_blockhash='4ymuHKynQVKEMbEj61wGE58MhAHhdbAZcdpDwqUfuqAu')
BASE = Path('/var/lib/jetstreamer')
BUILD = BASE / 'horizon212-after91692166-source-build-dec13-v1'
COMPARE = BASE / 'horizon212-after91692166-91720454-source-compare-dec13-v1'
KITS = dict(build=BUILD, compare=COMPARE)
UNITS = {op: 'qa-foundation-' + dest.name.removeprefix('horizon') + '.service'
         for op, dest in KITS.items()}
PACKAGE = Path('scripts/horizon_foundation_delivery247_20261124/epoch212_after91692166_source')
RUST = 'tools/horizon257-source-profile/src/bin/epoch212_after91692166_retained_source.rs'
POLICY = {
    'basis.json': '605d8a3975f1f83706715467498eeec2dc9c7b0e7644b7ace32e5273269a7e25',
    'qualification.py': 'd82beeef0e595a99a5b89bcf4f0b0da9aca5b9ada3aca8baeab9534656a69c86',
    'review_capture.py': '42892cb35a17e1bfaf081d8d83c105085600a80510a050459eda300e96d7a274',
    'contract.py': '162b64570dc13616efca8599d81f57f866e2269bb0d9694e842f2ec6b3e16ac5',
    'v5b-history.json': 'd0fc213d891dc1e73cdcbe37aa33f20ddabbf7e5f55e583ef69fd56a5384d28e',
}
SOURCE_SHA = '506f242f1e98604cf4474aa033b1853e72523ef4f1743234112e81adf2e87aa1'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(st):
    # Reading an old file can change its access time.
    return (st.st_dev, st.st_ino, st.st_size, st.st_uid, st.st_gid, st.st_mode, st.st_nlink,
            st.st_mtime_ns, st.st_ctime_ns)


def stable(path, limit, *, uid=None, mode=None):
    path = Path(path)
    st = path.lstat()
    assert path.is_absolute() and path.resolve(strict=True) == path
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and 0 < st.st_size <= limit
    assert uid is None or st.st_uid == uid
    assert mode is None or stat.S_IMODE(st.st_mode) == mode
    data = path.read_bytes()
    assert len(data) == st.st_size and identity(path.lstat()) == identity(st)
    return data


def package(tree):
    folder = Path(tree) / PACKAGE
    for name, expected in POLICY.items():
        assert digest(stable(folder / name, 1 << 20)) == expected
    assert digest(stable(Path(tree) / RUST, 1 << 20)) == SOURCE_SHA
    return folder


def rpc_review(tree):
    module = runpy.run_path(str(package(tree) / 'review_capture.py'))
    info = RPC_ROOT.lstat()
    assert RPC_ROOT.resolve() == RPC_ROOT and stat.S_ISDIR(info.st_mode)
    assert info.st_uid == 1000 and stat.S_IMODE(info.st_mode) == 0o700
    sizes, index = {}, {}

    def read(ref):
        path = Path(ref['path'])
        assert path.parent == RPC_ROOT and path.name not in index
        data = stable(path, 1 << 20, uid=1000, mode=0o400)
        assert ref == dict(path=str(path), sha256=digest(data))
        sizes[path.name] = len(data)
        index[path.name] = ref['sha256']
        assert sum(sizes.values()) <= 32 << 20
        return json.loads(data)

    receipt = read(RPC)
    checked = module['validate'](91720454, receipt, read, pages_only=True)
    assert checked == dict(SUMMARY, source_qualified=False, publication_authorized=False,
                           original_index_comparison_required=True, closure_recheck_required=True)
    assert len(receipt['pages']) == 57 and len(receipt['boundaries']) == 6
    assert len(index) == 127 and digest(json.dumps(index, sort_keys=True, separators=(',', ':')).encode()) == INDEX
    assert RPC_ROOT.lstat().st_ino == info.st_ino
    return receipt, dict(rpc=RPC, summary=SUMMARY, files=127, bytes=sum(sizes.values()),
                         index_sha256=INDEX, gcs_required=False, source_qualified=False)


def require_packet(packet, basis, rpc):
    assert packet['schema'] == 'foundation-212-after91692166-original-comparison-v1'
    for key in ('source_qualified', 'authenticated_gcs_checked', 'successor_native_ready',
                'successor_full_poh_verified', 'successor_strict_overlap_verified',
                'replay_admitted', 'publication_authorized', 'raw_write_translation'):
        assert packet[key] is False, key
    assert {'objects', 'gcs_not_before_unix', 'rpc', 'source', 'closure_binding'}.isdisjoint(packet)
    for key in ('original_index_full_presence_verified', 'original_suffix_sections_verified',
                'held_input_identities_rechecked', 'predecessor_full_poh_verified',
                'predecessor_strict_overlap_verified', 'predecessor_collector_reconciled',
                'predecessor_pid1_and_physical_closure_verified', 'strict_all_record_fields_required'):
        assert packet[key] is True, key
    assert packet['epoch'] == 212 and packet['bootstrap_slot'] == 91635541
    assert (packet['first_slot'],packet['last_slot'])==(91635542,91720454)
    assert packet['profile']==basis['references']['profile'] and packet['registration']==basis['references']['launch']
    assert packet['held_bootstrap']==basis['prior']['bootstrap_custody']
    assert packet['held_bank']==basis['prior']['bootstrap_bank_witness']
    assert packet['source_bounds'] == [91635542, 91720454] and packet['new_bounds'] == [91692167, 91720454]
    assert packet['capture'] == RPC and packet['rpc_summary'] == rpc['summary'] == SUMMARY
    assert packet['summary'] == dict(SUMMARY, index_comparison_pending=False)
    for k in ('new_blocks','new_skips','new_positions','full_blocks','full_skips','full_positions'):
        assert packet[k] == SUMMARY[k]
    assert packet['headers'] == {s: b['result'] for s, b in rpc['boundaries'].items()}
    assert packet['target_blockhash'] == SUMMARY['terminal_blockhash']
    assert packet['all_exclusions'] == basis['prefix']['exclusions']
    assert packet['compact_only_new'] == packet['unresolved_compact_candidates'] == []
    assert packet['compact_correction'] == basis['prefix']['compact_correction']
    assert packet['checkpoint_obligations'] == basis['prefix']['checkpoint_obligations']
    assert packet['prior_failed_guard_after_exit'] == basis['prior']['guard_after_producer']
    assert packet['held_inputs'] == basis['prior']['held_inputs']
    closed=packet['closed_predecessor']
    for key,source in [('terminal','terminal'),('full_poh','full_poh'),('strict_overlap','strict'),
        ('completion','verification_completion'),('drain','verification'),('collector','collector_closure'),
        ('launch','verification_launch'),('admission','verification_admission')]:
        assert closed[key]==basis['references'][source]
    for receipt in [*basis['references'].values(),packet['capture'],closed['pid1_exit'],closed['watcher'],
                    basis['prefix']['finalized_bitmap'],basis['prefix']['checkpoint_names'],
                    basis['prefix']['source_rows'],basis['prefix']['manifest'],basis['prior']['held_inputs'][2],
                    basis['prior']['bootstrap_custody'],basis['prior']['bootstrap_bank_witness']]:
        assert packet['source_refs'][receipt['path']]==receipt['sha256']
    assert packet['verified_archive'] == basis['prefix']['archive']
    assert packet['verified_manifest'] == basis['prefix']['manifest']
    assert type(packet['snapshot_payload_bytes_to_transfer']) is int and packet['snapshot_payload_bytes_to_transfer']==0
    assert (packet['future_strict_positions'],packet['future_strict_blocks'],packet['future_strict_skips']) == (56625,49400,7225)
    assert packet['future_strict_raw_range'] == dict(start=92024232604,end_exclusive=92150856689)
    future = packet['new_checkpoint_requirements']
    assert set(future) == set(SUMMARY['checkpoint_block_counts'])
    for slot, row in future.items():
        obj = basis['gcs_metadata_candidates']['checkpoint-' + slot]
        assert obj['name'] == f"91583512/hourly/snapshot-{slot}-{row['accounts_hash']}.tar.zst"
        header = packet['headers'][slot]
        assert row == dict(slot=int(slot),accounts_hash=row['accounts_hash'],last_blockhash=header['blockhash'],
                           block_height=header['blockHeight'],native_ten_field_tuple_observed=False)
    assert packet['terminal_accounts_hash'] == future['91720454']['accounts_hash']
    assert packet['finalized_bitmap'] == dict(path=str(COMPARE/'output/finalized.bits'),sha256=BITS)
    assert packet['checkpoint_names'] == dict(path=str(COMPARE/'output/epoch-hashes.txt'),sha256=NAMES)
    assert packet['source_rows']['path'] == str(COMPARE/'output/compact-candidates.json')
    assert re.fullmatch('[a-f0-9]{64}',packet['source_rows']['sha256']) and int(packet['source_rows']['sha256'],16)
    for record in [*rpc['pages'],*rpc['boundaries'].values()]:
        for part in ('request','response'):
            receipt=record[part]
            assert packet['source_refs'][receipt['path']]==receipt['sha256']


def require_sections(packet, rpc, rows):
    assert len(rows) == 24701
    previous = 0
    for slot, row in zip([91692166, *rpc['finalized_slots']], rows, strict=True):
        pos, offset, length, key = row
        assert type(pos) is type(offset) is type(length) is int and pos == slot
        assert 0 < length < (1 << 24) and previous <= offset < (1 << 48)
        assert re.fullmatch('01711220[0-9a-f]{64}', key)
        previous = offset + length
        if slot == 91692166:
            assert previous == packet['car_start'] == 61151135096
    assert previous == packet['car_end_exclusive'] > packet['car_start']
    assert packet['indexed_new_bytes'] == previous - 61151135096
    assert packet['indexed_full_bytes'] == packet['indexed_new_bytes'] + 32161430836


def require_tests(row, text):
    names = row['required_selectors']
    assert type(row['required_passed']) is int and len(set(names)) == len(names) == row['required_passed']
    ignored = row['required_ignored']
    assert text.count('test result: ok.') == 1
    assert f'test result: ok. {len(names)} passed; 0 failed; {ignored} ignored;' in text
    passed = [s[5:-7] for s in text.splitlines() if s.startswith('test ') and s.endswith(' ... ok')]
    assert sorted(passed) == sorted(names)


def recipes(tree):
    policy = runpy.run_path(str(package(tree) / 'qualification.py'))
    build = policy['recipe']()
    step = policy['action']('compare', 91720454, RPC['sha256'])
    assert build['commands'][-1]['argv'][-1] == step['argv'][0] == str(BUILD / 'output/source')
    assert step['argv'] == [str(BUILD / 'output/source'), 'compare', str(Path(tree) / PACKAGE / 'basis.json'),
                           '91720454', RPC['sha256'], str(COMPARE / 'output')]
    return dict(build=build, compare=step)


def readback(tree, output):
    assert output == COMPARE / 'output'
    expected = {'original-comparison.json', 'compact-candidates.json', 'epoch-hashes.txt', 'finalized.bits'}
    assert {p.name for p in output.iterdir()} in (expected, expected | {'build.json'})
    rpc, _ = rpc_review(tree)
    basis = json.loads(stable(package(tree) / 'basis.json', 1 << 20))
    raw = stable(output/'original-comparison.json', 1 << 20, uid=0, mode=0o400)
    packet = json.loads(raw)
    require_packet(packet, basis, rpc)
    assert packet['basis'] == dict(path=str(Path(tree)/PACKAGE/'basis.json'),sha256=POLICY['basis.json'])
    for key in ('finalized_bitmap', 'checkpoint_names', 'source_rows'):
        item = packet[key]
        body = stable(item['path'], 16 << 20, uid=0, mode=0o400)
        assert digest(body) == item['sha256']
        if key == 'source_rows':
            require_sections(packet, rpc, json.loads(body))
    return dict(path=str(output/'original-comparison.json'),sha256=digest(raw))


def accepted_build(control, spec):
    assert control['mode'] == 'build' and control['unit'] == UNITS['build']
    assert control['schema'] == 'foundation-e212-after91692166-source-bounded-v1'
    assert control['source_sha256'] == SOURCE_SHA and control['rpc'] == RPC
    assert control['tests_passed'] is control['physically_drained'] is True
    assert control['authenticated_gcs_checked'] is control['original_index_comparison'] is False
    assert control['proposal'] is control['compiler_acceptance'] is None
    assert control['source_qualified'] is control['publication_authorized'] is control['replay_admitted'] is False
    assert control['artifact']['path'] == str(BUILD/'output/source')
    assert control['commands'] == spec['recipes']['build']['commands']
    assert control['pid1_success'].startswith('s=')
    assert re.fullmatch('[0-9a-f]{32}', control['invocation_id']) and int(control['invocation_id'],16)
    assert set(control['depfiles']) == {'source.d','source-tests.d'}
    assert control['normal_test_count'] == 14 and control['ignored_selected_count'] == 1
    for command, result in zip(control['commands'], control['command_results'], strict=True):
        assert command['phase'] == result['phase'] and command['argv'] == result['argv']
        assert result['exit_code'] == 0
        if 'required_passed' in command:
            require_tests(command, result['stdout'])
