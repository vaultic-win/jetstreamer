"""Prepare the immutable runtime profile for the retained-bootstrap 227 successor."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile


BASE = Path('/var/lib/jetstreamer')
PREDECESSOR = BASE / 'horizon227-checkpoint-98095759-production-v1'
PREPARATION = BASE / 'horizon227-after-98095759-source-preparation-v1'
PARENT = BASE / 'horizon227-checkpoint-98103492-parent-prepared-v1'
GUARD = BASE / 'horizon227-checkpoint-98103492-guard-prepared-v1'
ASSETS = BASE / 'horizon227-checkpoint-98103492-runtime-assets-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-v1')
CONTROL = BASE / 'horizon-seven-publication-controller-v222/cycle.lock'
UNIT = 'horizon-qualify-227-v1625-checkpoint-98103492-v1.service'
END = 98_103_492
ACCOUNTS = 'BkuHgvXW17iDm9z6eKXfQ47aDfogn943RKrXPiHHbYrB'
BLOCKHASH = '7EkyzSJACP2hz8ceXWJpKEnaKZqo9v8fBmPkVw55rpNT'


def stamped(meta):
    return [meta.st_dev, meta.st_ino, meta.st_size, meta.st_ctime_ns, meta.st_mtime_ns]


def read_bound(path, expected=None, document=False):
    before = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode), path
    assert before.st_uid == 0 and before.st_nlink == 1 and not before.st_mode & 0o222, path
    with path.open('rb') as stream:
        data = stream.read() if document else None
        digest = hashlib.sha256(data) if document else hashlib.file_digest(stream, 'sha256')
        assert stamped(before) == stamped(os.fstat(stream.fileno())) == stamped(path.lstat()), path
    sha = digest.hexdigest()
    assert expected is None or expected == sha, path
    ref = {'path': str(path), 'sha256': sha}
    return (ref, json.loads(data)) if document else ref


def checked(ref, document=False):
    return read_bound(Path(ref['path']), ref['sha256'], document)


def require_source(rev, paths):
    repo = Path(__file__).resolve().parents[2]
    subprocess.run(['git', '-C', repo, 'merge-base', '--is-ancestor', rev, 'origin/account-updates'],
                   check=True, timeout=10)
    subprocess.run(['git', '-C', repo, 'diff', '--quiet', rev, 'origin/account-updates', '--', *paths],
                   check=True, timeout=10)


def qualified_profile():
    prep_ref, prep = read_bound(PREPARATION / 'retained-bootstrap-preparation.json',
                                '7c777d1a7818523516ad0eacdee3fae4d018a290c129b70687de68ebd2dbbda0', True)
    source_ref, source = checked(prep['source'], True)
    _, seam = checked(prep['seam'], True)
    assert prep['full_replay_slots'] == [98_063_465, END] and prep['required_overlap_positions'] == 31_760
    assert source['last_slot'] == END and source['terminal_blockhash'] == BLOCKHASH
    assert seam['source'] == source_ref and seam['finalized_links_directly']
    _, launch = checked(source['predecessor_launch'], True)
    assert launch['invocation_id'] == source['predecessor_invocation_id'] == prep['predecessor']['InvocationID']
    assert Path(launch['profile']['path']) == PREDECESSOR / 'profile.json'
    _, previous_profile = checked(launch['profile'], True)
    _, previous_source = checked(source['predecessor_source'], True)

    parent_ref, parent = checked(prep['parent'], True)
    guard_ref, guard = checked(prep['guard'], True)
    child = checked(parent['node'])
    capability_ref, capability = checked(parent['capability'], True)
    fixture_ref, fixture = checked(prep['startup_fixture'], True)
    assert Path(child['path']).parent == PARENT and Path(guard_ref['path']).parent == GUARD
    assert parent['source_revision'] == 'bb51bb7035d82d3ac756faa149d7c71f64b153c4'
    assert guard['source_revision'] == '12d3f96062a1e054d40c884ece73684413a654c2'
    require_source(parent['source_revision'], ['jetstreamer-node/src/epoch227_checkpoint.rs'])
    require_source(guard['source_revision'], [
        'jetstreamer-utils/src/horizon_standalone_guard_bin.rs',
        'jetstreamer-utils/src/horizon_standalone_guard_split227.rs',
        'scripts/horizon_foundation_delivery247_20261124/epoch227_split_startup.py',
    ])
    worker = checked(previous_profile['worker'])
    assert capability['worker_path'] == worker['path'] and capability['worker_sha256'] == worker['sha256']
    assert capability['schema'] == f'jetstreamer-private-epoch227-{END}-capability-v1'
    assert capability['terminal_slot'] == END and not capability['worker_started']
    assert capability['terminal_accounts_hash'] == ACCOUNTS and capability['terminal_blockhash'] == BLOCKHASH
    checkpoints = checked(parent['epoch_hashes'])
    bootstrap = previous_source['bootstrap']
    bootstrap_path = Path(bootstrap['path'])
    # The predecessor already checked the complete snapshot hash. The same immutable inode and
    # stamp let us prepare the successor without rescanning a large input while replay is active.
    bootstrap_stat = bootstrap_path.lstat()
    assert bootstrap_path.resolve(strict=True) == bootstrap_path and stat.S_ISREG(bootstrap_stat.st_mode)
    assert bootstrap_stat.st_uid == 0 and bootstrap_stat.st_nlink == 1 and not bootstrap_stat.st_mode & 0o222
    assert stamped(bootstrap_stat) == previous_profile['bootstrap_stamp'] and bootstrap_stat.st_size == bootstrap['bytes']
    checked(bootstrap['native_restore'], True)
    assert capability['argv'] == [
        '227', str(ROOT / 'ledger'), '--verify', f'--qualification-end-slot={END}',
        f'--snapshot-archive={bootstrap_path}', f'--epoch-hashes={checkpoints["path"]}',
        f'--horizon-output={ROOT}/output/epoch-227-through-{END}.jet', f'--replay-scratch={ROOT}/scratch',
    ]
    index_root = Path(previous_profile['run_root']) / 'ledger/compact-indexes'
    inputs = []
    for item in previous_profile['inputs']:
        original = Path(item['source'])
        info = original.lstat()
        assert original.resolve(strict=True) == original and stat.S_ISREG(info.st_mode)
        assert info.st_uid == 1000 and info.st_nlink == 1 and stamped(info) == item['stamp'], original
        relative = Path(item['target']).relative_to(index_root)
        inputs.append({**item, 'target': str(ROOT / 'ledger/compact-indexes' / relative)})
    assert len(inputs) == 3 and len({row['target'] for row in inputs}) == 3
    runner = read_bound(ASSETS / 'epoch227_checkpoint_startup.py', fixture['runner_sha256'])
    issuer = read_bound(ASSETS / 'epoch227_split_startup.py', fixture['issuer_sha256'])
    guard_image = read_bound(ASSETS / 'guard', guard['guard']['sha256'])
    assert fixture['guard'] == guard_image and fixture['release']['producer']['unit'] == UNIT
    assert fixture['fixture_drained'] and fixture['original_run_root_reusable']
    assert fixture['initial_output_empty'] and not fixture['actual_historical_worker_started']
    return child, {
        'schema': f'foundation-epoch227-checkpoint-{END}-prepared-profile-v1',
        'epoch': 227, 'unit': UNIT, 'run_root': str(ROOT),
        'bootstrap_slot': 98_063_464, 'first_replay_slot': 98_063_465, 'first_archive_slot': 98_064_000,
        'terminal_slot': END, 'argv': [str(ASSETS / 'jetstreamer-node'), *capability['argv']],
        'node': {'path': str(ASSETS / 'jetstreamer-node'), 'sha256': child['sha256']},
        'worker': worker, 'guard': guard_image, 'runner': runner, 'issuer': issuer,
        'genesis': checked(previous_profile['genesis']), 'checkpoint_names': checkpoints,
        'inputs': inputs, 'bootstrap': bootstrap, 'bootstrap_stamp': stamped(bootstrap_stat),
        'source': source_ref, 'preparation': prep_ref, 'capability': capability_ref,
        'parent_acceptance': parent_ref, 'guard_acceptance': guard_ref, 'startup_fixture': fixture_ref,
        'predecessor_launch': source['predecessor_launch'],
        'launch_admitted': False, 'publication_authorized': False,
    }


def install_file(target, mode, write):
    with tempfile.NamedTemporaryFile(dir=target.parent) as stream:
        write(stream)
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
        os.link(stream.name, target)
    directory = os.open(target.parent, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def main():
    assert os.geteuid() == 0 and __debug__
    assert sys.argv[1:] in (['--check'], ['--install'])
    child, profile = qualified_profile()
    if sys.argv[1:] == ['--check']:
        print(json.dumps(profile, indent=2, sort_keys=True))
        return

    target = Path(profile['node']['path'])
    assert not ROOT.exists()
    with CONTROL.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fit_ref, fit = read_bound(ASSETS / 'fixture-fit.json',
                                  '095912f19fe51894244dd6467ba27bfeb2c5cb70cced92c62e220175902d27da', True)
        booking_ref, booking = checked(fit['booking'], True)
        assert booking['capacity']['fits'] and not booking['admission_issued']
        assert ASSETS.stat().st_dev == ROOT.parent.stat().st_dev == booking['filesystem_device']
        disk = os.statvfs(ASSETS)
        protected_bytes = booking['capacity']['required_disk_bytes']
        staging_reserve = 64 << 20
        assert disk.f_frsize * disk.f_bavail >= protected_bytes + staging_reserve
        assert Path(child['path']).stat().st_size < staging_reserve
        if not target.exists():
            def copy_node(destination):
                with Path(child['path']).open('rb') as source:
                    shutil.copyfileobj(source, destination, 1 << 20)
            install_file(target, 0o555, copy_node)
        assert checked(profile['node']) == profile['node']
        result = subprocess.check_output([
            '/usr/sbin/runuser', '-u', 'ubuntu', '--', target, f'--epoch227-{END}-capability',
        ], env={
            'PATH': '/usr/bin:/bin',
            'JETSTREAMER_ALLOW_CANDIDATE_RUNTIME': '1',
            'JETSTREAMER_HISTORICAL_WORKER_V1_6_25': profile['worker']['path'],
        }, timeout=10)
        _, capability = checked(profile['capability'], True)
        assert json.loads(result) == capability
        disk_after = os.statvfs(ASSETS)
        profile['runtime_asset_fit'] = {
            'fixture_fit': fit_ref, 'preserved_booking': booking_ref, 'staging_reserve_bytes': staging_reserve,
            'protected_home_bytes': protected_bytes,
            'available_before_bytes': disk.f_frsize * disk.f_bavail,
            'available_after_bytes': disk_after.f_frsize * disk_after.f_bavail,
        }
        profile['producer_uid_capability_verified'] = True
        destination = ASSETS / 'prepared-profile.json'
        install_file(destination, 0o400, lambda stream: stream.write(
            (json.dumps(profile, sort_keys=True, indent=2) + '\n').encode()))
        print(json.dumps(read_bound(destination)))


if __name__ == '__main__':
    main()
