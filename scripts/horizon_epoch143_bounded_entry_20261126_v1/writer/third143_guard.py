"""Read the standalone epoch 143 guard's invocation-named, root-private telemetry."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

NAME = re.compile(r'sample-([0-9a-f]{32})\.json')
LIMIT = 256 * 1024
BASE = Path('/var/lib/jetstreamer/horizon_runtime_data/epoch143-third-hourly-20261128-v1')
RECEIPTS = BASE / 'guard-receipts'
RETRY = BASE / 'guard-retry-v2'
UNIT = 'horizon-qualify-143-third-hourly-20261128-v1.service'
GUARD = 'horizon-guard-143-third-hourly-20261128-v1'
IMAGE = '5f5903d2327980f688589b7361abddf483b3a8327fbfd375b232e87cb157be16'
FIRST = 'sample-2dd06a29a1c840dca5c7cb01f12d5d63.json'
FIRST_DIGEST = 'e1e1e9b7ca23565df67a7c92a5a61b06175d3654908015ae46414dca7d294946'
OLD_IID = 'f973c5d6cf1343779f34fab5007ef0e0'
TREE = 60 << 30


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def file_state(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def private_dir(directory):
    need(directory.is_absolute() and directory.resolve(strict=True) == directory,
         'indirect native guard directory')
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        st = os.fstat(fd)
        need(st.st_uid == st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o700
             and os.path.samestat(st, directory.lstat()), 'untrusted native guard directory')
    except Exception:
        os.close(fd)
        raise
    return fd


def sample(directory, path, expected=None, inode=None):
    """Hash and parse the same bounded read. A concurrent rename invalidates the sample."""
    match = NAME.fullmatch(path.name)
    need(path.parent == directory and match is not None, 'unexpected native guard filename')
    dfd = private_dir(directory)
    try:
        fd = os.open(path.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dfd)
        with os.fdopen(fd, 'rb') as stream:
            st = os.fstat(fd)
            need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600 and st.st_nlink == 1
                 and st.st_uid == st.st_gid == 0 and 0 < st.st_size <= LIMIT, 'unsafe native guard sample')
            identity = [st.st_dev, st.st_ino]
            need(inode is None or inode == identity, 'native guard inode changed')
            raw = stream.read(LIMIT + 1)
            pin = dict(path=str(path), sha256=sha256(raw).hexdigest())
            need(len(raw) == st.st_size and file_state(st) == file_state(os.fstat(fd))
                 == file_state(os.stat(path.name, dir_fd=dfd, follow_symlinks=False))
                 and os.path.samestat(os.fstat(dfd), directory.lstat())
                 and directory.resolve(strict=True) == directory, 'native guard changed during read')
            need(expected is None or pin == expected, 'native guard digest changed')
            data = json.loads(raw)
            need(data['schema'] == 'jetstreamer-horizon-standalone-guard-sample-v1'
                 and data['guard_invocation_id'] == match[1] and data['guard_sha256'] == IMAGE,
                 'foreign native guard invocation or image')
            return pin, data, identity
    finally:
        os.close(dfd)


def check(row, iid, pid, plan, floor):
    physical = row['root_physical_observation']
    need(row['producer_invocation_id'] == row['producer']['invocation_id'] == iid
         and row['producer']['pid'] == pid and row['producer']['cgroup'] == '/system.slice/' + UNIT
         and row['producer']['active'] == 'active' and row['producer']['sub'] == 'running'
         and (row['plan'], row['plan_sha256']) == (plan['path'], plan['sha256'])
         and row['producer_stop_enabled'] is True and row['minimum_free_bytes'] == floor
         and row['available_bytes'] >= floor and row['maximum_worker_vmas'] == 3_500_000
         and physical['maximum_physical_bytes'] == row['maximum_root_physical_bytes'] == TREE
         and 0 < min(physical[k]['physical_bytes'] for k in ('first','second'))
         <= physical['conservative_physical_bytes'] <= TREE and physical['exceeds_budget'] is False
         and row['root_physical_observation_error'] is row['worker_observation_error'] is row['trip_reason'] is None,
         'native guard does not cover this producer, plan and floor')


def latest(actor, plan, *, directory=RECEIPTS):
    need(not os.path.lexists(directory/'stop-intent.json') and not os.path.lexists(directory/'stop-completion.json'),
         'native guard is stopping the producer')
    pin = actor['first_guard']
    first = sample(directory, Path(pin['path']), pin, actor.get('first_guard_inode'))
    check(first[1], actor['producer_invocation_id'], actor['producer_pid'], actor['guard_plan'], plan['minimum_free_bytes'])
    omit = {FIRST} if actor['producer_invocation_id'] != OLD_IID else set()
    paths = (p for p in directory.glob('sample-*.json') if p.name not in omit)
    # Native samples are written atomically, one new file for each guard invocation.
    path = max(paths, key=lambda p: p.lstat().st_mtime_ns)
    result = first if str(path) == pin['path'] else sample(directory, path)
    check(result[1], actor['producer_invocation_id'], actor['producer_pid'], actor['guard_plan'], plan['minimum_free_bytes'])
    need(result[1]['recorded_unix_seconds'] >= first[1]['recorded_unix_seconds'], 'guard sample predates first sample')
    return result[:2]


# Immutable evidence left by the failed real post-guard admission.
HISTORY = {
    'owner': ('HELD_OWNER.json', '23e1d6cfe4d7b0fa1841fb2d8c7c95d7ce292d5b1ff800c2b384fc169eff6a7d'),
    'booking': ('BOOKING_1795886833255857182.json', 'c723cc8d50bbe19bcc2ab807cde71583ef2918b9c0312612aba12ce2f5db2486'),
    'native_plan': ('NATIVE_PLAN.json', '7d4a20e0db3771a857ffbc56ae78776e540dbab879ae564ff487336fbf8bb990'),
    'guard_plan': ('ACTUAL_GUARD_PLAN.json', 'f9184e68f2eeef41f5f4a3eb45325e32aaf9b70f86e59de899d16496e7af9909'),
    'prestart': ('PRESTART_SCREEN.json', 'bb0c16c06adb039af5f2d70ffa5a07a14c3baf9ff8906e90795e5d8f4ef190aa'),
    'refusal': ('ROOT_143_POSTGUARD_REFUSAL_f973c5d6.json', '1faacb49285bf569ba8454e7d9ade261a2ced4cc19b6409ae845054e4c52bcf9'),
}
CONTRACT = dict(path=str(BASE/'contract-v2/LAUNCH_PROFILE.json'),
                sha256='3fa9a2627b30442c69cec0c7741bc4bc9a7b57a02dee33927eec2832418b0d0e')


def history_refs():
    return {name: dict(path=str(BASE / file), sha256=digest) for name,(file,digest) in HISTORY.items()}


def archived(read):
    refs = history_refs()
    actor = read(refs['owner'])
    booking = read(refs['booking'])
    plan = read(refs['guard_plan'])
    native = read(refs['native_plan'])
    pre = read(refs['prestart'])
    refusal = read(refs['refusal'])
    contract = read(CONTRACT)
    expect = dict(path=str(RECEIPTS/FIRST), sha256=FIRST_DIGEST)
    first, row, inode = sample(RECEIPTS, RECEIPTS/FIRST, expect)
    check(row, OLD_IID, actor['producer_pid'], refs['guard_plan'], plan['minimum_free_bytes'])
    need(actor['producer_invocation_id'] == plan['invocation_id'] == OLD_IID and actor['unit'] == plan['unit'] == UNIT
         and actor['first_guard'] == first == refusal['first_guard'] and actor['booking'] == refs['booking']
         and refs['booking'] == refusal['booking'] and actor['guard_plan'] == refs['guard_plan']
         and actor['contract'] == booking['contract'] == CONTRACT and booking['unit'] == UNIT
         and actor['closure'] == booking['closure'] == contract['prefix_acceptance']
         and plan['receipt_directory'] == str(RECEIPTS) and plan['minimum_free_bytes'] == native['minimum_free_bytes']
         and pre['fits'] and min(pre['ram_margin'],pre['home_margin']) > 0 and pre['fleet'] == booking['fleet']
         and pre['writer'] == booking['writer'] and pre['package'] == booking['price_seal']
         and (refusal['owner'],refusal['prestart']) == (refs['owner'],refs['prestart'])
         and not refusal['permit_created'] and not row['workers'] and actor['producer_pid'] == 1467372,
         'unauthenticated predecessor attempts or native transport')
    for relative in ('barrier/allow','POST_GUARD_SCREEN.json','FIRST_PROTECTED_PROGRESS.json'):
        need(not os.path.lexists(BASE/relative), 'failed predecessor acquired a release or output')
    return dict(receipts=refs, first_guard=first, first_guard_inode=inode, producer_iid=OLD_IID,
                producer_pid=actor['producer_pid'], timer_iid=actor['guard_timer_invocation_id'],
                guard_iid=row['guard_invocation_id'], boot=actor['boot_id'].replace('-',''))


def scope_data(read, scope):
    need(scope['path'] == str(RETRY/'contract-v1/RETRY.json'), 'unregistered epoch 143 retry scope')
    data = read(scope)
    need(data['schema'] == 'horizon-143-third-guard-retry-v1' and data['history'] == archived(read)
         and data['contract'] == CONTRACT and data['unit'] == UNIT and data['guard_timer'] == GUARD+'.timer'
         and data['evidence_directory'] == str(RETRY) and data['native_guard_directory'] == str(RECEIPTS)
         and data['first_slot'] == 61_794_628 and data['last_slot'] == 61_801_662
         and not data['resource_credit_bytes'] and not data['publication_authorized'],
         'different retry scope or failed predecessor')
    return data


def immutable(pin):
    path = Path(pin['path'])
    need(path.resolve(strict=True) == path, 'indirect immutable reference')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as source:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == 0
             and not before.st_mode & 0o222 and 0 < before.st_size <= 16 << 20, 'unsealed static evidence')
        data = source.read((16 << 20) + 1)
        need(len(data) == before.st_size and sha256(data).hexdigest() == pin['sha256']
             and file_state(before) == file_state(os.fstat(fd)) == file_state(path.lstat()),
             'changed static evidence')
        return json.loads(data)
