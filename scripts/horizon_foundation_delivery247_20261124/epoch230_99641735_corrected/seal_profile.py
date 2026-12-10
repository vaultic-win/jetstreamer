"""Seal the corrected 99,633,917–99,641,735 private replay from qualified local receipts."""
from hashlib import file_digest
from pathlib import Path
import argparse
import json
import os
import stat

if not __debug__:
    raise RuntimeError("This launcher requires Python assertions")

STATE = Path('/var/lib/jetstreamer/horizon230-99641735-corrected-disk-v1')
BASE = STATE.parent
RUN_ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-230-99641735-demotion-disk-v1')
UNIT = 'horizon-qualify-230-99641735-corrected-disk-v1.service'
GUARD = 'horizon-230-99641735-corrected-disk-protective-v1'
TERMINAL = 'epoch230-99641735-corrected-disk-terminal-v1.service'
FIRST, END = 99_633_917, 99_641_735
FIXTURE = BASE/'horizon230-99641735-corrected-workerless-dec10-v1'
BANK = BASE/'horizon230-99641735-corrected-bank-dec10-v1'
PARENT = BASE/'horizon230-99641735-parent-cargo-dec10-v2'
OLD = BASE/'horizon230-99641735-stock-disk-v1'
GIB = 1 << 30

def identity(path):
    stamp = path.lstat()
    if not stat.S_ISREG(stamp.st_mode):
        raise ValueError(f'Expected regular file at {path}')
    return dict(device=stamp.st_dev, inode=stamp.st_ino, size=stamp.st_size,
                ctime_ns=stamp.st_ctime_ns, mtime_ns=stamp.st_mtime_ns)

def reference(path, expected=None):
    path = Path(path)
    before = identity(path)
    with path.open('rb') as stream:
        digest = file_digest(stream, 'sha256').hexdigest()
    if before != identity(path) or (expected is not None and digest != expected):
        raise ValueError(f'File identity changed at {path}')
    return dict(path=str(path), sha256=digest)

def document(item):
    reference(item['path'], item['sha256'])
    return json.loads(Path(item['path']).read_bytes())

def save(path, obj):
    data = (json.dumps(obj, indent=2, sort_keys=True) + '\n').encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f'Existing {path} differs')
    else:
        with path.open('xb') as stream:
            os.fchmod(stream.fileno(), 0o440)
            os.fchown(stream.fileno(), 0, 1000)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    return reference(path)

def build():
    fixture_ref = reference(FIXTURE/'verified-drain.json', 'ea1cd08c71567f36b478964700838d969de526233fd286d5fc0464a49fa6bd6d')
    bank_ref = reference(BANK/'verified-drain.json', '7380cd3f379e7055aef0ef8a1f984c54050eda3264bf121465f749871db55c45')
    build_ref = reference(PARENT/'verified-drain.json', 'd1f50e3a5d1d43f0214df9172774825b0860d7280630b3031df28d230274792c')
    old_ref = reference(OLD/'profile.json', '4b2d1e7b51ce2cf71754c3f361f847ae2cded4b884c8b90836126dd0b70f8446')
    merged_ref = reference(STATE/'source-equivalence.json','cb4c37c377834f916ef0aad2920f3072dbb298a8b65a239b337d9fc840908c3c')
    fixture, bank, parent, old, merged = map(document, (fixture_ref, bank_ref, build_ref, old_ref, merged_ref))
    assert fixture['fixture_drained'] and fixture['namespace_preflight_passed'] and not fixture['worker_started']
    assert bank['producer_drained'] and bank['guard_drained'] and not bank['publication_authorized']
    assert bank['result']['comparison']['consensus_match'] and bank['result']['replay_entries_processed'] == 0
    assert bank['result']['checkpoint']['next_write_version'] == 117206087111 and bank['result']['checkpoint']['write_count'] == 0
    assert bank['result']['reference']['next_write_version'] == 117191783242
    assert merged['revision'] == '8c843ad183f9a0d0b66fd3bfa98101e4aac36ad5'
    assert merged['parent'] == parent['parent'] == fixture['parent']
    assert merged['worker'] == parent['worker'] == fixture['worker']
    scope = document(fixture['fixture_scope'])['profile']
    source = document(scope['source'])
    assert (source['first_slot'], source['last_slot'], source['positions'], source['finalized_blocks']) == (FIRST, END, 7819, 7400)
    for key in ('terminal', 'verified_drain', 'strict_overlap_drain'):
        document(source[key])
    assert source['terminal'] == old['predecessor_terminal'] and source['verified_drain'] == old['predecessor_poh_drain']
    assert source['strict_overlap_drain'] == old['predecessor_overlap']
    assert source['bootstrap_checkpoint'] == bank['result']['reference']
    node = reference(FIXTURE/'node', parent['parent']['sha256'])
    worker = reference(FIXTURE/'worker', parent['worker']['sha256'])
    assert not Path(node['path']).stat().st_mode & 0o222 and not Path(worker['path']).stat().st_mode & 0o222
    members = list(scope['readonly_bindings'])
    assert len({r['destination'] for r in members}) == 4
    for r in members:
        before = identity(Path(r['path']))
        assert before == {k: r[k] for k in before}
        assert Path(r['destination']).is_relative_to(RUN_ROOT/'ledger')
    worker_path = RUN_ROOT/'ledger/historical-worker'
    members.append(dict(kind='historical-worker', destination=str(worker_path), **worker, **identity(Path(worker['path']))))
    bootstrap = next(row for row in members if row['kind'] == 'bootstrap')
    assert bootstrap['size'] == 10459933072 and bootstrap['sha256'] == '47659a6831411044e7b5f7c0e071610ed9918bca051a8d98882889ce8a394cd7'
    hashes = scope['checkpoint_names']; reference(hashes['path'],hashes['sha256'])
    for ref in (scope['guard'],scope['ext4_layout_helper'],scope['bootstrap_custody']):reference(ref['path'],ref['sha256'])
    env = dict(scope['environment'])
    for key in ('JETSTREAMER_HISTORICAL_POH_THREADS','JETSTREAMER_REPLAY_THREADS','RAYON_NUM_THREADS','SOLANA_RAYON_THREADS'):
        env[key] = '6'
    env['TOKIO_WORKER_THREADS'] = '2'
    assert env['JETSTREAMER_HISTORICAL_WORKER_EPOCH230_HOURLY_TRANSACTION_DEMOTION'] == str(worker_path)
    argv = scope['argv']
    assert argv[0] == node['path'] and argv[1] == '230' and argv[2]==str(RUN_ROOT/'ledger')
    assert f"--epoch-hashes={hashes['path']}" in argv and f"--snapshot-archive={bootstrap['destination']}" in argv
    assert f'--qualification-end-slot={END}' in argv
    archive = RUN_ROOT/'output'/f'epoch-230-slots-{FIRST}-{END}.jet'
    assert f'--horizon-output={archive}' in argv
    assert parent['capability']['runtime_profile'] == bank['result']['worker_handshake']['backend_id']
    disk = 256*GIB
    return {
        'schema':'foundation-epoch230-99641735-corrected-disk-profile-v1','epoch':230,
        'unit':UNIT,'guard_unit':GUARD,'terminal_unit':TERMINAL,'state':str(STATE),'run_root':str(RUN_ROOT),
        'first_slot':FIRST,'last_slot':END,'recorded_first_slot':FIRST,'bootstrap_slot':FIRST-1,'slots':[FIRST,END],
        'expected_positions':7819,'expected_recorded_positions':7819,'expected_warmup_positions':0,
        'expected_poh_blocks':7400,'expected_terminal_accounts_hash':'CTdEjkNvkFLXmqmyenxcURgMKw79pHcUbCcV2etWLeVC',
        'expected_terminal_blockhash':source['terminal_blockhash'],'retained_predecessor_write_cursor':117191783242,
        'expected_restored_write_cursor':117206087111,'archive':str(archive),'argv':argv,'environment':env,
        'node':node,'worker':worker,'compiled_source':merged_ref,'source_revision':merged['revision'],
        'prepared_source':scope['source'],'source':source['source'],'extent':old['extent'],'producer_deployment':build_ref,
        'guard_fixture':fixture_ref,'fixture_pid1_drain':fixture_ref,'bootstrap_bank_witness':bank_ref,
        'bootstrap_custody':scope['bootstrap_custody'],'predecessor_terminal':source['terminal'],
        'predecessor_poh_drain':source['verified_drain'],'predecessor_overlap':source['strict_overlap_drain'],
        'checkpoint_names':hashes,'readonly_bindings':members,'readonly_directories':['ledger/compact-indexes'],
        'ext4_layout_helper':scope['ext4_layout_helper'],'guard':scope['guard'],'scratch_fstype':'ext4','swap_bytes':0,
        'tmpfs_bytes':0,'kernel_tree_quota':False,'disk_bytes_whole_tree':disk,'snapshot_copy_included_in_whole_tree_bytes':bootstrap['size'],
        'filesystem_guard_sampling_allowance_bytes':10*GIB,'disk_bytes_evidence':128<<20,'placement_home_bytes':disk+10*GIB+(128<<20),
        'cpu_selection':{'producer':list(range(32,38)),'guard':38,'terminal':39},'guard_cpu':38,'terminal_cpu':39,
        'exclusive_cpus':sorted({*range(32,40),*range(96,104)}),'producer_ram_bytes':144*GIB,'guard_ram_bytes':GIB,
        'terminal_ram_bytes':2*GIB,'startup_controller_ram_bytes':512<<20,'runtime_maximum_seconds':21600,
        'properties':{'AllowedCPUs':'32-37','MemorySwapMax':'0','PrivateNetwork':'no','ProtectHome':'read-only','ProtectSystem':'strict'},
        'filesystem_device':STATE.stat().st_dev,'retained_input_bytes_to_transfer':0,'production_admitted':False,'publication_authorized':False}
def preflight(profile):
    fixture = document(profile['fixture_pid1_drain'])
    fixture_run = document(fixture['stdout'])
    bank = document(profile['bootstrap_bank_witness'])
    pred = document(profile['predecessor_terminal'])
    poh = document(profile['predecessor_poh_drain'])
    overlap = document(document(profile['predecessor_overlap'])['result'])
    custody = document(profile['bootstrap_custody'])
    result = bank['result']
    assert pred['state']=='checkpoint-verified' and pred['guard_drained'] and pred['producer_drained']
    assert pred['last_slot']==FIRST-1 and pred['private_output']['native_manifest_complete_verified']
    assert poh['full_poh_verified'] and poh['producer_terminal']==profile['predecessor_terminal']
    assert overlap['strict_overlap_accepted'] and overlap['positions']==22820
    assert custody['whole_file_sha256_verified_by_restore'] and custody['bootstrap_slot']==FIRST-1 and custody['copy_drained']
    assert fixture_run['bound_snapshot_prefix_bytes']==16777216
    assert fixture_run['exit']==-25 and fixture_run['copied_worker_mount_noexec'] and not fixture_run['worker_started']
    assert fixture_run['verified_bound_worker_sha256']==profile['worker']['sha256']
    assert fixture_run['capability']['worker_sha256']==profile['worker']['sha256']
    assert fixture_run['capability']['runtime_profile']==result['worker_handshake']['backend_id']
    assert result['checkpoint']['bank_hash']==result['reference']['bank_hash']
    assert result['checkpoint']['accounts_hash']==result['reference']['accounts_hash']
    assert result['checkpoint']['next_write_version']==117206087111 and result['reference']['next_write_version']==117191783242
    assert Path(profile['archive']).parent==RUN_ROOT/'output'
    assert profile==document(reference(STATE/'profile.json'))
    return {
        'schema':'foundation-epoch230-99641735-corrected-disk-preflight-v1','profile':reference(STATE/'profile.json'),
        'first_slot':FIRST,'last_slot':END,'exact_disk_namespace_fixture':profile['fixture_pid1_drain'],
        'corrected_parent_and_worker_proof':profile['producer_deployment'],'compiled_source':profile['compiled_source'],
        'restored_bank':profile['bootstrap_bank_witness'],'bootstrap_custody':profile['bootstrap_custody'],
        'fixture_pid1_drain':profile['fixture_pid1_drain'],'qualified_namespace_stdout':fixture['stdout'],
        'predecessor_terminal':profile['predecessor_terminal'],'predecessor_poh_drain':profile['predecessor_poh_drain'],
        'predecessor_overlap':profile['predecessor_overlap'],'prepared_source':profile['prepared_source'],
        'native_mount_and_cli_preflight_passed':True,'cold_next_write_version':117206087111,'retained_next_write_version':117191783242,
        'worker_started':False,'production_admitted':False,'publication_authorized':False}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seal',action='store_true')
    parser.add_argument('--preflight',action='store_true')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    data=build()
    name='profile.json'
    if args.preflight:
        data=preflight(data)
        name='preflight.json'
    if args.seal:
        print(json.dumps(save(STATE/name,data)))
    else:
        print(json.dumps(data,indent=2))
