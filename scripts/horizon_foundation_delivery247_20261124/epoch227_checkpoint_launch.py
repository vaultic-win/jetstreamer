"""Admit and supervise one private epoch 227 hourly checkpoint replay."""

import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time


BASE = Path('/var/lib/jetstreamer')
ASSETS = BASE / 'horizon227-checkpoint-98095759-runtime-assets-v1'
STATE = BASE / 'horizon227-checkpoint-98095759-production-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1')
UNIT = 'horizon-qualify-227-v1625-checkpoint-98095759-v1.service'
GUARD = 'horizon-227-checkpoint-98095759-protective-v1'
CONTROL = 'qa-227-checkpoint-98095759-controller-v1.service'
LOCK = BASE / 'horizon-seven-publication-controller-v222/cycle.lock'
DURATION = 21600
SCRATCH = 112 << 30
MEMORY = 160 << 30
HOME = (12 << 30) + (80 << 20)
END = 98_095_759
ACCOUNTS = '4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg'
BLOCKHASH = 'AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ'
ARTIFACT = ROOT / f'output/epoch-227-through-{END}.jet'
LOG = STATE / 'replay.log'
HELPER_SHA256 = 'b4f0e7c56b97a9e0c2fd95436d4476f707856b0e303e3f83878ed04e27b5c4e9'
SYSTEMD_SUCCESS = '7ad2d189f7e94e70a38c781354912448'
SOURCE = {
    'path': str(BASE / 'horizon227-checkpoint-98095759-source-v1/source.json'),
    'sha256': 'e3c128bd52e1ed92ffc86800678c0500bafa8f6121848ea703a5c7a2c054554f',
}
FIXTURE = BASE / 'horizon227-checkpoint-98095759-startup-fixture-v1/startup-fixture.json'
PREVIOUS_INDEXES = {
    'path': str(BASE / 'horizon227-split-runtime-assets-v1/envelope/qualification.json'),
    'sha256': '34eafbbc280c78ae68319ecbc7f5f5a222669d6ac9ffc195dfa1c104d120eaae',
}
SUCCESSOR = 98_103_492
SUCCESSOR_PROFILE_SHA256 = 'dc9cf4b3d5b8ed6d3eb0596a08f2fbb2dab94f18f681bf9741fd3449d34b1fe0'
NEXT = 98_111_185
NEXT_PROFILE_SHA256 = '83efce099c58b20661f10b763ae00bbcfeda31c8dc42738191cdf83e9e1e27c3'
FOLLOWING = 98_118_328
FOLLOWING_PROFILE_SHA256 = '4533ac11071e8457b61fc2d285927c5588c5cab48cfea649d9944d4c2256fee6'
EXTENSION = 98_125_998
EXTENSION_PROFILE_SHA256 = 'dbbcc9bc521bfcd1f52221a153dc74217762c68f275c6c70b1c2dc196259e959'

CHECKPOINT_98133478 = 98_133_478
CHECKPOINT_98133478_PROFILE_SHA256 = '265493ddb501cf3c6da1cdc4b02d5d346344c16a7abc087beec9f6d315c40fe1'
CHECKPOINT_98140845 = 98_140_845
CHECKPOINT_98140845_PROFILE_SHA256 = 'ffa0c39dd9d1b7afd20b6e6542843e87ae87ea71b08d61562b77ce00bdec9609'
CHECKPOINT_98148166 = 98_148_166
CHECKPOINT_98148166_PROFILE_SHA256 = '9b1af7f04b3d9f4f7f466aeae5ea16d3424fc2bd485f142ecc65bce81f251034'
CHECKPOINT_98155903 = 98_155_903
CHECKPOINT_98155903_PROFILE_SHA256 = '8fec35952c2f67a416a4d9fb33e14b26e97101d1fe63ac7f056c387064130b46'
CHECKPOINT_98163407 = 98_163_407
CHECKPOINT_98170549 = 98_170_549
CHECKPOINT_98178132 = 98_178_132
CHECKPOINT_98186081 = 98_186_081
CHECKPOINT_98193743 = 98_193_743
CHECKPOINT_98201772 = 98_201_772
CHECKPOINT_98209556 = 98_209_556
CHECKPOINT_98217355 = 98_217_355
CHECKPOINT_98225281 = 98_225_281
CHECKPOINT_98163407_PROFILE_SHA256 = 'cab896b68ebb059a2e103c13211fbd4718dd58bb31768d6f40ec171e418080c3'
VERIFIED_PREDECESSORS = {
    CHECKPOINT_98225281: (CHECKPOINT_98217355, None, 7_799, 7_100),
    CHECKPOINT_98217355: (CHECKPOINT_98209556, None, 53_653, 49_600),
    CHECKPOINT_98209556: (CHECKPOINT_98201772, 'c59c03137ec6860593a0d5f995e394c54554479203b4cf4d5678d6bd348e569b', 45_869, 42_400),
    CHECKPOINT_98201772: (CHECKPOINT_98193743, None, 37_840, 34_800),
    CHECKPOINT_98193743: (CHECKPOINT_98186081, None, 30_178, 27_600),
    CHECKPOINT_98186081: (CHECKPOINT_98178132, None, 22_229, 20_100),
    CHECKPOINT_98178132: (CHECKPOINT_98170549, None, 14_646, 13_200),
    CHECKPOINT_98170549: (CHECKPOINT_98163407, None, 7_504, 6_900),
    CHECKPOINT_98155903: (CHECKPOINT_98148166, CHECKPOINT_98155903_PROFILE_SHA256, 7_321, 6_600),
    CHECKPOINT_98163407: (CHECKPOINT_98155903, CHECKPOINT_98163407_PROFILE_SHA256, 7_737, 7_000),
}



def select_successor(end=SUCCESSOR):
    global ASSETS, STATE, ROOT, UNIT, GUARD, CONTROL, END, ACCOUNTS, BLOCKHASH, ARTIFACT, LOG, HELPER_SHA256
    END = end
    ASSETS = BASE / f'horizon227-checkpoint-{END}-runtime-assets-v1'
    STATE = BASE / f'horizon227-checkpoint-{END}-production-v1'
    ROOT = Path(f'/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{END}-v1')
    UNIT = f'horizon-qualify-227-v1625-checkpoint-{END}-v1.service'
    GUARD = f'horizon-227-checkpoint-{END}-protective-v1'
    CONTROL = f'qa-227-checkpoint-{END}-controller-v1.service'
    ACCOUNTS = 'BkuHgvXW17iDm9z6eKXfQ47aDfogn943RKrXPiHHbYrB'
    BLOCKHASH = '7EkyzSJACP2hz8ceXWJpKEnaKZqo9v8fBmPkVw55rpNT'
    ARTIFACT = ROOT / f'output/epoch-227-through-{END}.jet'
    LOG = STATE / 'replay.log'
    HELPER_SHA256 = '7501f7c4f39578534632e07a0fc02ac316f3177397c6151f4773bd64c76b8c6d'


def select_next():
    global DURATION, HOME, ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(NEXT)
    # At the predecessor's measured rate, replay from the retained bootstrap takes about seven hours.
    DURATION = 8 * 3600
    HOME = (16 << 30) + (80 << 20)
    ACCOUNTS = '9xe79aZqFEQHSMhPH6AGjxoPzmmCBvRPCmJ8vWUqKdhV'
    BLOCKHASH = '6AWbGaBSDZngx78WNTxakdPvZyz66CJbt2CxtjkAGxNz'
    HELPER_SHA256 = 'adea545b992af4fb07094f506a3c55789ee94d9b3a943293b2a79467d8e07511'


def select_following():
    global DURATION, HOME, ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(FOLLOWING)
    # The previous 47,721-position replay took 6h 51m. This interval adds 7,143 positions.
    DURATION = 10 * 3600
    HOME = (20 << 30) + (80 << 20)
    ACCOUNTS = '9XbkdN33j5DFHWZjLXw1uDQkh6fxHAgMdfsL3Mc7X6sh'
    BLOCKHASH = '7LA8VSJbkSdM7UPNL4W2e8LovzXZxxmdeEahocwUsHjK'
    HELPER_SHA256 = '99d783dce5f322152f554bce8cfc6e0af7336221b1ddd14395b0ca5098958a28'


def select_extension():
    global DURATION, HOME, ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(EXTENSION)
    DURATION = 11 * 3600
    HOME = (24 << 30) + (80 << 20)
    ACCOUNTS = '3tts4nryVCV8MQbmVcJbgyGyJtGENeX4MtATaunDJG6q'
    BLOCKHASH = '9CZypmwoMpuxQCM3z3bQHSnGparSs4dKBW1BHykcjxD3'
    HELPER_SHA256 = '1dd6b5d34d22c5fa6a34ed178b70716b05d002718448a81ac9cfe12a5ad842da'


def select_98133478():
    global DURATION, HOME, ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(CHECKPOINT_98133478)
    # Replay repeats the retained prefix and adds 7,480 positions.
    DURATION = 12 * 3600
    HOME = (28 << 30) + (80 << 20)
    ACCOUNTS = '3dKNe3J9L62WvNP5n99p1iUF4XYusHX14iNEkg7SMEKw'
    BLOCKHASH = '8CdRdVgEThoGb1krwjumGrKbBCu6N9MnK2DrWCju4F6E'
    HELPER_SHA256 = '726f11b01dd65f02c9c31fddf9b61a7e09f47a70d9e3d143306f2626c757c448'


def select_98140845():
    global DURATION, HOME, ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(CHECKPOINT_98140845)
    DURATION = 14 * 3600
    HOME = (32 << 30) + (80 << 20)
    ACCOUNTS = '5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH'
    BLOCKHASH = '7bvf5y6jqGRc2XPpUA2CjcLjuZpw9TzzByxoZTh3Ghdi'
    HELPER_SHA256 = '91def164b0d6f13f03f2cf0e298f152636e1201952a878c42f01f8c8e5a6db18'


def select_98148166():
    global DURATION, HOME, ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(CHECKPOINT_98148166)
    DURATION = 6 * 3600
    HOME = (6 << 30) + (80 << 20)
    ACCOUNTS = 'EeYVqCcspTsunPFJ2MbfH5RhNkdL8Vu3sPtMCMLt53MH'
    BLOCKHASH = '8QQPKgUTmoeFHspPQCMH81K7bnS17enPH8bzs9oqA1vV'
    HELPER_SHA256 = '598d663786b539e5c6bc1f358c85658a0e9b3183b6fa72f438584824ebb01cd9'


def select_98155903():
    global DURATION, HOME, ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(CHECKPOINT_98155903)
    DURATION = 6 * 3600
    HOME = (6 << 30) + (80 << 20)
    ACCOUNTS = 'DpzMP8bCaUC4SshjszgXMKDRry76GNbrEwd3vVoYBv5D'
    BLOCKHASH = 'CxG5PttMyQBJHUMsPDuqAFPZMDt8i7g7EHtHFZ1StrEQ'
    HELPER_SHA256 = 'f69736e1d66556b971fd80186e776ddc91603bcd6404e7e133781a6f94081074'


def select_98163407():
    global DURATION, HOME, ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(CHECKPOINT_98163407)
    DURATION = 6 * 3600
    HOME = (6 << 30) + (80 << 20)
    ACCOUNTS = '2imhM9KbgYLnChgraFHUkgXUUBPfnRxCWbgDFSCy5xrq'
    BLOCKHASH = '97Z8wnRB8KSLkJ8xjecvnM5LsFktyx5yCNFjWivf2DWw'
    HELPER_SHA256 = 'c3b8cd703901c6c3ac412ff6d012820ef3935c07162f1da072594fafd97b0a17'


def select_98170549():
    global ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(CHECKPOINT_98170549)
    ACCOUNTS = '2PPjavsUQk7jCz8xbJiGFG3AGxgcut5TYyLaUrXSVrnL'
    BLOCKHASH = 'CkCu7X1NfBQXnUX2nRaLDpbpH926QLMSX9Ndmti4nxt1'
    HELPER_SHA256 = '304d9f38820462da05bfd09a42a7020987b9eb11d592e93f701cb177dadbe6fc'


def select_98178132():
    global ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(CHECKPOINT_98178132)
    ACCOUNTS = '5XJeWShpdaYFHRvLb6PsmTqMQ1aRrfRKvFo1FxQW8vt'
    BLOCKHASH = 'GA24ijbYeKZLK2sL45Xd5ysbFUwifHEPxmBD2gXEHjL3'
    HELPER_SHA256 = '704f3d0cf1ad9149b72d678b8660582df90930c6a0b7b1b094354f61f865b137'


def select_98186081():
    global ACCOUNTS, BLOCKHASH, HELPER_SHA256
    select_successor(CHECKPOINT_98186081)
    ACCOUNTS = 'A6cjhemhtY3vWHZ1BHAsuHVC6zRzkv4yQT8gYwV2ARu3'
    BLOCKHASH = 'BBm6d8qvQ8BobBRhwbfTov6eVakF3aYPxY365AeQycr7'
    HELPER_SHA256 = '70fa809b35d3bc704b8f5b36fd131566410231b2a640440227447c6b93a43909'


def select_98193743():
    global ACCOUNTS, BLOCKHASH, DURATION, HELPER_SHA256
    select_successor(CHECKPOINT_98193743)
    # The proven predecessor ran for just under five hours. The retained
    # replay repeats its 30,178 positions before recording 7,662 more.
    DURATION = 8 * 3600
    ACCOUNTS = '2mWsk6GaQiwa1uMd15hMJo4XMZ15JNkV9j8w3gZ7dd8v'
    BLOCKHASH = '7whYRyrqF1SdvU5F4gGbKqw6ocPiG8ZTdwgoYM5D7wRQ'
    HELPER_SHA256 = '1698a48ff6906ca43c8b8df840e90b335b580aff298f658d8a430767942f17c9'


def select_98201772():
    global ACCOUNTS, BLOCKHASH, DURATION, HELPER_SHA256, HOME
    select_successor(CHECKPOINT_98201772)
    DURATION = 8 * 3600
    HOME = (16 << 30) + (80 << 20)
    ACCOUNTS = '4T75rrrnH2La2jZVAvQuESV9WqLvphYCnAGVpS34FsM2'
    BLOCKHASH = 'GnLycogaJQF7mbXdBo6EEnu1f9CtnhYa1gFh2birtfSH'
    HELPER_SHA256 = '37261a57916b090ffc093c8e062fc93ed6a459c058b00635a793e4557a26e920'


def select_98209556():
    global ACCOUNTS, BLOCKHASH, DURATION, HELPER_SHA256, HOME
    select_successor(CHECKPOINT_98209556)
    DURATION = 8 * 3600
    HOME = (18 << 30) + (80 << 20)
    ACCOUNTS = 'BZ9RjNr5F4UWUdwNxyvAtKMsiSt4E6Rn2h8A7ho32s16'
    BLOCKHASH = 'BQP6HGzHpXbTraah2hEqsraRVZbwoWBBjEDyN9upTWY2'
    HELPER_SHA256 = '100a7bde39e42995e7e31947507a2dcd05b890034bc9a907cda651a9739b6c77'


def select_98217355():
    global ACCOUNTS, ARTIFACT, BLOCKHASH, DURATION, HELPER_SHA256, HOME
    select_successor(CHECKPOINT_98217355)
    DURATION = 4 * 3600
    HOME = (5 << 30) + (80 << 20)
    ACCOUNTS = 'GMLRDt8rv3XhPHMeYmPq1d2pvHR3sKHz7MRfig37v9Wx'
    BLOCKHASH = '94ZrM3DhWKJxH7wKcEKFLbNLmWi6sJbrtRuscD1DY24F'
    ARTIFACT = ROOT / f'output/epoch-227-slots-{CHECKPOINT_98209556 + 1}-{END}.jet'
    HELPER_SHA256 = '9b417aa1e27cad15ee644fe5f5de171db350a0afe5f7a3af358f6c472492ecbb'


def select_98225281():
    global ACCOUNTS, ARTIFACT, BLOCKHASH, DURATION, HELPER_SHA256, HOME
    select_successor(CHECKPOINT_98225281)
    DURATION = 4 * 3600
    HOME = (5 << 30) + (80 << 20)
    ACCOUNTS = '2HCeDH3SU3imgarsF5A8KgrzKrHfVhWdM2cyWZmPnpBU'
    BLOCKHASH = '88zJQRufYCP1NV2hDmKRqT63SqDobR9GTNuqhz4dKZw3'
    ARTIFACT = ROOT / f'output/epoch-227-slots-{CHECKPOINT_98217355 + 1}-{END}.jet'
    HELPER_SHA256 = 'a9d788444924e339e8abcbd0122ae3784de5dbca40f409cddc2648407521bdbf'


def helpers():
    directory = BASE / f'horizon227-checkpoint-{END}-fixture-tools-v1' if END in (NEXT, FOLLOWING, EXTENSION, CHECKPOINT_98133478, CHECKPOINT_98140845, CHECKPOINT_98148166, *VERIFIED_PREDECESSORS) else ASSETS
    path = directory / 'fixture_support.py'
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == 0 and not meta.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == HELPER_SHA256
    spec = importlib.util.spec_from_file_location('split227_mount', path)
    shared = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(shared)
    assert (shared.ROOT, shared.UNIT, shared.SCRATCH, shared.HOME) == (ROOT, UNIT, SCRATCH, HOME)
    shared.STATE = STATE
    shared.GUARD = GUARD
    return shared


def immutable(path):
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222
    return shared.ref(path)


def check_ref(reference):
    assert immutable(Path(reference['path'])) == reference
    return shared.read(reference)


def stamp(path):
    item = path.stat()
    return [item.st_dev, item.st_ino, item.st_size, item.st_ctime_ns, item.st_mtime_ns]


def index_projections():
    previous = check_ref(PREVIOUS_INDEXES)
    assert previous['writable_directory_uid'] == 1000
    inputs = []
    for row in previous['read_only_projections']:
        original, old_target = map(Path, (row['source'], row['destination']))
        key = 'ledger/compact-indexes'
        relative = old_target.relative_to(Path(previous['configuration']['run_root']) / key)
        assert original.resolve(strict=True) == original and row['read_only'] is True
        assert original.stat().st_uid == 1000 and original.stat().st_nlink == 1
        binding = [row[k] for k in ('device', 'inode', 'bytes', 'ctime_ns', 'mtime_ns')]
        assert stamp(original) == binding, original
        inputs.append({'source': str(original), 'target': str(ROOT / key / relative), 'stamp': binding})
    assert len(inputs) == 3
    return inputs


def prepare():
    source = check_ref(SOURCE)
    assert source['epoch'] == 227 and source['ending_checkpoint']['accounts_hash'] == ACCOUNTS
    fixture = check_ref(immutable(FIXTURE))
    parent_plan = immutable(ASSETS / 'parent-acceptance.json')
    parent = check_ref(parent_plan)
    capability = immutable(ASSETS / 'capability.json')
    selected = check_ref(capability)
    node = immutable(ASSETS / 'jetstreamer-node')
    worker = immutable(Path(selected['worker_path']))
    guard_plan = immutable(ASSETS / 'guard-acceptance.json')
    guard = immutable(ASSETS / 'guard')
    runner = immutable(ASSETS / 'epoch227_checkpoint_startup.py')
    issuer = immutable(ASSETS / 'epoch227_split_startup.py')
    assert node['sha256'] == parent['node']['sha256'] and capability['sha256'] == parent['capability']['sha256']
    assert worker['sha256'] == selected['worker_sha256']
    assert guard == check_ref(guard_plan)['guard'] == fixture['guard']
    assert fixture['fixture_drained'] and fixture['runner_sha256'] == runner['sha256']
    assert fixture['issuer_sha256'] == issuer['sha256'] and not fixture['actual_historical_worker_started']
    assert not selected['worker_started'] and not selected['publication_authorized']
    assert [selected[key] for key in ('bootstrap_slot', 'first_archive_slot', 'terminal_slot')] == [98063464, 98064000, END]
    assert [selected[key] for key in ('terminal_accounts_hash', 'terminal_blockhash')] == [ACCOUNTS, BLOCKHASH]
    checkpoints = immutable(BASE / 'horizon227-checkpoint-98095759-runtime-inputs-v1/epoch-hashes.txt')
    assert checkpoints['sha256'] == source['checkpoint_names']['sha256']
    bootstrap = Path(source['bootstrap']['path'])
    bootstrap_stamp = stamp(bootstrap)
    assert immutable(bootstrap)['sha256'] == source['bootstrap']['sha256'] and stamp(bootstrap) == bootstrap_stamp
    assert bootstrap_stamp[2] == source['bootstrap']['bytes']
    inputs = index_projections()
    genesis = Path('/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-split-v1/ledger/genesis.tar.bz2')
    assert genesis.stat().st_size == 20144 and genesis.resolve(strict=True) == genesis
    genesis_copy = immutable(ASSETS / 'genesis.tar.bz2')
    assert genesis_copy['sha256'] == shared.ref(genesis)['sha256']
    prepare_state()
    return shared.document(STATE / 'profile.json', {
        'schema': 'foundation-epoch227-checkpoint-98095759-profile-v1', 'epoch': 227,
        'unit': UNIT, 'run_root': str(ROOT), 'argv': [node['path'], *selected['argv']],
        'bootstrap_slot': 98063464, 'first_replay_slot': 98063465, 'first_archive_slot': 98064000,
        'terminal_slot': END, 'node': node, 'worker': worker, 'guard': guard, 'runner': runner, 'issuer': issuer,
        'parent_acceptance': parent_plan, 'capability': capability, 'guard_acceptance': guard_plan,
        'startup_fixture': immutable(FIXTURE), 'source': SOURCE, 'checkpoint_names': checkpoints,
        'inputs': inputs, 'genesis': genesis_copy, 'bootstrap_stamp': bootstrap_stamp,
        'publication_authorized': False,
    })


def prepare_state():
    STATE.mkdir(mode=0o755)
    STATE.chmod(0o755)
    (STATE / 'startup').mkdir(mode=0o755)
    (STATE / 'startup').chmod(0o755)
    (STATE / 'guard-receipts').mkdir(mode=0o700)


def prepare_successor():
    prepared_path = ASSETS / 'prepared-profile.json'
    prepared_ref = immutable(prepared_path)
    assert prepared_ref['sha256'] == SUCCESSOR_PROFILE_SHA256
    profile = check_ref(prepared_ref)
    assert profile['terminal_slot'] == END and profile['unit'] == UNIT
    assert profile['producer_uid_capability_verified'] and not profile['launch_admitted']
    assert not profile['publication_authorized'] and not ROOT.exists()
    predecessor_state = BASE / 'horizon227-checkpoint-98095759-production-v1'
    terminal = immutable(predecessor_state / 'terminal.json')
    verification_path = BASE / 'horizon227-checkpoint-98095759-private-verification-v1/verification.json'
    verified = check_ref(immutable(verification_path))
    ending = check_ref(terminal)
    assert verified['terminal'] == terminal and ending['launch'] == profile['predecessor_launch']
    assert verified['replay_invocation'] == ending['invocation_id'] and verified['full_poh_verified']
    assert verified['slots'] == [98_064_000, 98_095_759] and verified['positions'] == 31_760
    assert ending['exit_status'] == 0 and ending['terminal_checkpoint_verified']
    assert ending['producer_drained'] and ending['guard_drained'] and ending['protective_stop'] is None
    assert verified['archive'] == ending['private_output'] and not verified['publication_authorized']
    assert immutable(Path(verified['archive']['path'])) == verified['archive']
    for name in ('qa-227-checkpoint-98095759-controller-v1.service',
                 'epoch227-98095759-private-verification-v1.service'):
        assert shared.props(name, 'ActiveState,MainPID,ControlGroup,Job') == {
            'ActiveState': 'inactive', 'MainPID': '0', 'ControlGroup': '', 'Job': '',
        }, name
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        prepare_state()
        result = shared.publish(STATE / 'profile.json', prepared_path.read_bytes())
        assert result['sha256'] == SUCCESSOR_PROFILE_SHA256
        return result


def prepare_checkpoint_predecessor():
    prior_slot, profile_sha, positions, blocks = VERIFIED_PREDECESSORS[END]
    path = STATE / 'profile.json' if END == CHECKPOINT_98209556 else ASSETS / 'prepared-profile.json'
    prepared = immutable(path)
    if profile_sha is not None:
        assert prepared['sha256'] == profile_sha
    scope = check_ref(prepared)
    assert scope['unit'] == UNIT and scope['run_root'] == str(ROOT)
    assert scope['terminal_slot'] == END and scope['maximum_root_physical_bytes'] == HOME
    assert scope['producer_uid_capability_verified'] and not scope['launch_admitted']
    assert not scope['publication_authorized'] and not ROOT.exists()
    prior = BASE / f'horizon227-checkpoint-{prior_slot}-production-v1'
    verification = immutable(prior / 'verification-run-v1/completion.json')
    assert verification == scope['predecessor_verification']
    proof = check_ref(verification)
    assert proof['terminal'] == immutable(prior / 'terminal.json')
    terminal = check_ref(proof['terminal'])
    assert proof['schema'] == 'foundation-epoch227-adjacent-private-verification-completion-v1'
    assert proof['verified'] and proof['positions'] == positions and proof['blocks'] == blocks
    assert terminal['launch'] == scope['predecessor_launch']
    assert proof['producer_invocation'] == terminal['invocation_id'] and terminal['terminal_checkpoint_verified']
    assert not proof['publication_authorized'] and terminal['guard_drained'] and terminal['producer_drained']
    assert all(proof['archive'][key] == terminal['private_output'][key] for key in ('path', 'sha256'))
    assert scope['predecessor_manifest'] == immutable(
        BASE / f'horizon227-checkpoint-{END}-runtime-inputs-v1/predecessor-segment.json')
    assert scope['predecessor_manifest']['sha256'] == proof['manifest']['sha256']
    if END == CHECKPOINT_98225281:
        window = check_ref(scope['source'])
        assert scope['source']['sha256'] == '7f3a8de4e0c2b0c4779f2fb13ee00ceff7e3a41897f6643b56c3cdd580cc74c3'
        drain = check_ref(window['predecessor_poh'])
        assert drain['completion'] == verification and drain['pid1_success_cursor']
        assert window['predecessor_terminal'] == proof['terminal']
        assert window['predecessor_manifest'] == scope['predecessor_manifest']
        assert check_ref(scope['predecessor_manifest'])['terminal'] == window['sealed_bootstrap_checkpoint']
        custody = check_ref(window['custody'])
        assert custody['copy_drained'] and custody['whole_file_sha256_verified_by_restore']
        assert custody['input'] == scope['bootstrap']
    if END == CHECKPOINT_98217355:
        window = check_ref(scope['source'])
        assert scope['source']['sha256'] == '7e68b7a83c3613940faeefdfd9b491c5272980e36e87f0067f0bc4f7c70153b6'
        assert window['predecessor_poh'] == verification and window['predecessor_terminal'] == proof['terminal']
        assert window['predecessor_manifest'] == scope['predecessor_manifest']
        assert check_ref(scope['predecessor_manifest'])['terminal'] == window['sealed_bootstrap_checkpoint']
    if END in (CHECKPOINT_98170549, CHECKPOINT_98178132, CHECKPOINT_98186081, CHECKPOINT_98193743, CHECKPOINT_98201772, CHECKPOINT_98209556):
        window = check_ref(scope['source'])
        retained_source_sha = {
            CHECKPOINT_98170549: '7bedda89d67c6bc6b3db6d86475d87e3faa51d48aa59b8644e972fd6929aeeb7',
            CHECKPOINT_98178132: '913c65b6e93af635845f82bb822de6d27b576919c8e7ef117bb438b52b6a6213',
            CHECKPOINT_98186081: '7d8cc8419d137c6b46957e7275e451c70d2eafbb70508d7fb3a820f58ac229e3',
            CHECKPOINT_98193743: '15075e0a919177bf3aee7c49fce48c3dc603a06ab22182a0a1ff391919117b9f',
            CHECKPOINT_98201772: 'd54224fe9c9204288a2a5dcd206afd82744b426fd0e7218d5717a3b2dfef6911',
            CHECKPOINT_98209556: 'ebc4c6232702edb6319722bada94c037c4c60058c7bf861f1583ee16f5a7ba1c',
        }
        assert scope['source']['sha256'] == retained_source_sha[END]
        assert window['prior_full_poh'] == verification
        assert check_ref(scope['capability'])['overlap_checkpoint'] == window['overlap_checkpoint']
        assert check_ref(scope['predecessor_manifest'])['terminal'] == window['overlap_checkpoint']
    predecessor = f'horizon-qualify-227-v1625-checkpoint-{prior_slot}-v1.service'
    guard = f'horizon-227-checkpoint-{prior_slot}-protective-v1'
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for unit in (predecessor, guard + '.service', f'qa-227-checkpoint-{prior_slot}-controller-v1.service',
                     f'qa-foundation-227-{prior_slot}-private-verification-v1.service'):
            owner = shared.props(unit, 'ActiveState,MainPID,ControlGroup,Job')
            assert owner['ActiveState'] in ('inactive', 'failed') and owner['MainPID'] == '0'
            assert owner['ControlGroup'] == owner['Job'] == ''
        assert shared.props(guard + '.timer', 'ActiveState,Job') == {'ActiveState': 'inactive', 'Job': ''}
        ready = STATE / 'profile.json'
        if ready.exists():
            assert immutable(ready)['sha256'] == prepared['sha256']
            return immutable(ready)
        prepare_state()
        result = shared.publish(ready, path.read_bytes())
        assert result['sha256'] == prepared['sha256']
        return result


def prepare_next():
    predecessors = {
        NEXT: (NEXT_PROFILE_SHA256, f'{SUCCESSOR}-repair', f'{SUCCESSOR}-repair-private-verification-v1',
               'foundation-227-repair-checkpoint-verification-v1.service', SUCCESSOR, 31_760),
        FOLLOWING: (FOLLOWING_PROFILE_SHA256, str(NEXT), f'{NEXT}-private-verification-v2',
                    f'foundation-227-{NEXT}-checkpoint-verification-v1.service', NEXT, 39_493),
        EXTENSION: (EXTENSION_PROFILE_SHA256, str(FOLLOWING), f'{FOLLOWING}-private-verification-v1',
                    f'foundation-227-{FOLLOWING}-checkpoint-verification-v1.service', FOLLOWING, 47_186),
        CHECKPOINT_98133478: (
            CHECKPOINT_98133478_PROFILE_SHA256, str(EXTENSION), f'{EXTENSION}-private-verification-v1',
            f'foundation-227-{EXTENSION}-checkpoint-verification-v1.service', EXTENSION, 54_329),
        CHECKPOINT_98140845: (
            CHECKPOINT_98140845_PROFILE_SHA256, str(CHECKPOINT_98133478),
            f'{CHECKPOINT_98133478}-private-verification-v1',
            f'foundation-227-{CHECKPOINT_98133478}-checkpoint-verification-v1.service',
            CHECKPOINT_98133478, 61_999),
        CHECKPOINT_98148166: (
            CHECKPOINT_98148166_PROFILE_SHA256, str(CHECKPOINT_98140845), f'{CHECKPOINT_98140845}-private-verification-v1',
            f'foundation-227-{CHECKPOINT_98140845}-checkpoint-verification-v1.service',
            CHECKPOINT_98140845, 69_479),
    }
    expected_profile, predecessor_slug, predecessor_label, verifier, predecessor_end, overlap = predecessors[END]
    path = ASSETS / 'prepared-profile.json'
    prepared = immutable(path)
    assert prepared['sha256'] == expected_profile
    scope = check_ref(prepared)
    assert scope['unit'] == UNIT and scope['run_root'] == str(ROOT)
    assert scope['maximum_root_physical_bytes'] == HOME and scope['terminal_slot'] == END
    assert scope['producer_uid_capability_verified'] and not scope['launch_admitted']
    assert not scope['publication_authorized'] and not ROOT.exists()
    verification = BASE / f'horizon227-checkpoint-{predecessor_label}/verification.json'
    assert verification.is_file(), f'Awaiting verified epoch 227 predecessor at {verification}'
    proof = check_ref(immutable(verification))
    terminal = check_ref(proof['terminal'])
    assert terminal['launch'] == scope['predecessor_launch'] and terminal['terminal_checkpoint_verified']
    assert proof['archive'] == terminal['private_output'] and not proof['publication_authorized']
    assert proof['positions'] == predecessor_end - 98_064_000 + 1
    assert proof['overlap_positions'] == overlap
    if END == CHECKPOINT_98148166:
        assert scope['predecessor_verification'] == immutable(verification)
        assert scope['predecessor_manifest'] == immutable(
            BASE / 'horizon227-checkpoint-98148166-runtime-inputs-v1/predecessor-segment.json')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        guard = f'horizon-227-checkpoint-{predecessor_slug}-protective-v1'
        for name in (f'horizon-qualify-227-v1625-checkpoint-{predecessor_slug}-v1.service',
                     f'qa-227-checkpoint-{predecessor_slug}-controller-v1.service',
                     guard + '.service', verifier):
            owner = shared.props(name, 'ActiveState,MainPID,ControlGroup,Job')
            expected = {'ActiveState':'inactive','MainPID':'0','ControlGroup':'','Job':''}
            if END == CHECKPOINT_98148166 and name == guard + '.service':
                assert terminal['guard_drained'] is True and terminal['guard_drain'] == owner
                assert owner['ActiveState'] in ('inactive', 'failed')
                expected['ActiveState'] = owner['ActiveState']
            assert owner == expected, name
        assert shared.props(guard + '.timer', 'ActiveState,Job') == {'ActiveState': 'inactive', 'Job': ''}
        ready_path = STATE / 'profile.json'
        if ready_path.exists():
            result = immutable(ready_path)
        else:
            prepare_state()
            result = shared.publish(ready_path, path.read_bytes())
        assert result['sha256'] == expected_profile
        return result


def settings(profile):
    if END == CHECKPOINT_98225281:
        producer_cpus = '40-47'
    else:
        producer_cpus = '48-55' if END in (CHECKPOINT_98170549, CHECKPOINT_98178132, CHECKPOINT_98186081, CHECKPOINT_98193743, CHECKPOINT_98201772, CHECKPOINT_98209556, CHECKPOINT_98217355) else '24-31'
    properties = [
        'Type=exec', 'User=1000', 'Group=1000', 'UMask=0077', 'Restart=no', 'KillMode=control-group',
        f'AllowedCPUs={producer_cpus}', f'CPUAffinity={producer_cpus}', 'CPUQuota=800%', 'TasksMax=512',
        f'MemoryMax={MEMORY}', 'MemorySwapMax=0', 'OOMPolicy=kill', 'OOMScoreAdjust=1000',
        f'RuntimeMaxSec={DURATION}', 'TimeoutStopSec=60', 'ProtectSystem=strict', 'ProtectHome=read-only',
        'ProtectControlGroups=yes', 'PrivateTmp=yes', 'NoNewPrivileges=yes', 'LimitCORE=0', f'LimitFSIZE={SCRATCH}',
        'RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6', 'CapabilityBoundingSet=',
        'UnsetEnvironment=HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL '
        'JETSTREAMER_ROOT_COHORT_RESUME_RUN JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR JETSTREAMER_LOAD_FROM_DIR '
        'JETSTREAMER_COMPACT_INDEX_BASE_URL JETSTREAMER_ARCHIVE_BASE JETSTREAMER_HTTP_BASE_URL',
        f'ReadWritePaths={ROOT}', f'WorkingDirectory={ROOT}', f'StandardOutput=append:{LOG}', 'StandardError=inherit',
        f'ReadOnlyPaths={ROOT}/ledger/compact-indexes',
        f'TemporaryFileSystem={ROOT}/scratch:rw,size={SCRATCH},nr_inodes=1048576,mode=0700,uid=1000,gid=1000,nosuid,nodev,exec,noswap',
    ]
    properties.extend(f'BindReadOnlyPaths={row["source"]}:{row["target"]}' for row in profile['inputs'])
    environment = {
        'RUST_LOG': 'info', 'RUST_MIN_STACK': '134217728', 'JETSTREAMER_NETWORK': 'mainnet',
        'JETSTREAMER_RIPGET_THREADS': '1', 'JETSTREAMER_ALLOW_CANDIDATE_RUNTIME': '1',
        'JETSTREAMER_CLEAR_ACCOUNTS_ON_START': '1', 'JETSTREAMER_ENFORCE_ARCHIVE_HASH': '1',
        'JETSTREAMER_PRUNE_EPOCH_SNAPSHOTS': '0', 'JETSTREAMER_SKIP_SNAPSHOT_VERIFY': '0',
        'JETSTREAMER_VERIFY_SNAPSHOTS': '1', 'JETSTREAMER_FORCE_LEGACY_INDEX': '1',
        'JETSTREAMER_PRIVATE_RUN_ROOT': str(ROOT / 'state'), 'TMPDIR': str(ROOT / 'scratch'),
        'JETSTREAMER_HISTORICAL_WORKER_V1_6_25': profile['worker']['path'],
        'SOLANA_RAYON_THREADS': '8', 'RAYON_NUM_THREADS': '8', 'JETSTREAMER_HISTORICAL_POH_THREADS': '8',
        'TOKIO_WORKER_THREADS': '8', 'JETSTREAMER_REPLAY_THREADS': '8', 'MALLOC_ARENA_MAX': '2',
    }
    if END in (CHECKPOINT_98148166, CHECKPOINT_98155903, CHECKPOINT_98163407, CHECKPOINT_98217355, CHECKPOINT_98225281):
        manifest = Path(profile['predecessor_manifest']['path'])
        assert manifest == BASE / f'horizon227-checkpoint-{END}-runtime-inputs-v1/predecessor-segment.json'
        assert immutable(manifest) == profile['predecessor_manifest']
        environment['JETSTREAMER_EPOCH227_ADJACENT_PREDECESSOR_SHA256'] = profile['predecessor_manifest']['sha256']
    return [f'--property={value}' for value in properties] + [f'--setenv={key}={value}' for key,value in environment.items()]


def verify_peers(roster):
    assert 0 <= time.time() - roster['recorded_unix_seconds'] <= 120
    space = os.statvfs(ROOT.parent)
    assert space.f_bavail * space.f_frsize >= roster['capacity']['required_disk_bytes']
    keys = 'Id,ActiveState,SubState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax'
    for unit, booking in roster['owners'].items():
        assert all(value == booking['systemd'][key] for key, value in shared.props(unit, keys).items()), unit
    for guard in roster['periodic_guards'].values():
        assert shared.props(guard['timer'], 'ActiveState,InvocationID,Unit') == {
            'ActiveState': 'active', 'InvocationID': guard['timer_invocation_id'], 'Unit': guard['unit'],
        }


def make_tree(profile):
    ROOT.mkdir(mode=0o700)
    os.chown(ROOT, 1000, 1000)
    for leaf in ('scratch', 'output', 'receipts', 'state', 'ledger', 'ledger/compact-indexes',
                 'ledger/compact-indexes/226', 'ledger/compact-indexes/227'):
        directory = ROOT / leaf
        directory.mkdir(mode=0o700)
        os.chown(directory, 1000, 1000)
    for item in profile['inputs']:
        Path(item['target']).touch(mode=0o444, exist_ok=False)
    shared.publish(ROOT / 'ledger/genesis.tar.bz2', Path(profile['genesis']['path']).read_bytes(), 0o444)
    with LOG.open('xb') as stream:
        os.fchmod(stream.fileno(), 0o400)


def verify_mounts(proc, profile):
    rows = {line.split()[4]: line.split()[5].split(',') for line in (proc / 'mountinfo').read_text().splitlines()}
    for item in profile['inputs']:
        dest = item['target']
        assert 'ro' in rows[dest] and 'rw' not in rows[dest]
        assert stamp(proc / 'root' / dest.lstrip('/')) == item['stamp']


def stop_guard():
    shared.run('systemctl', 'stop', GUARD + '.timer')
    return shared.wait(shared.guard_drained, 25, '227 guard did not drain')


def finish(child, launch_ref, identity):
    exit_status = child.wait(timeout=DURATION + 120)
    group = '/sys/fs/cgroup/system.slice/' + UNIT
    assert not Path(group).exists()
    assert shared.props(UNIT, 'MainPID,ControlGroup,Job') == {'MainPID':'0', 'ControlGroup':'', 'Job':''}
    drained = stop_guard()
    invocation = identity['producer_invocation_id']
    pid1 = subprocess.check_output([
        'journalctl', '-b', '--no-pager', '-o', 'json', '_PID=1', '_UID=0',
        f'UNIT={UNIT}', f'INVOCATION_ID={invocation}',
    ], timeout=20)
    assert pid1
    proof = shared.publish(STATE / 'pid1.jsonl', pid1)
    clean = any(json.loads(row).get('MESSAGE_ID') == SYSTEMD_SUCCESS for row in pid1.splitlines())
    stop = STATE / 'guard-receipts/stop-completion.json'
    protective_stop = immutable(stop) if stop.exists() else None
    checkpoint = False
    marker = re.compile(rf'historical checkpoint slot={END} .*accounts_hash={ACCOUNTS} last_blockhash={BLOCKHASH} .*complete=true')
    with LOG.open() as stream:
        checkpoint = any(marker.search(line) for line in stream)
    output = None
    if ARTIFACT.exists():
        assert ARTIFACT.resolve(strict=True) == ARTIFACT and ARTIFACT.stat().st_nlink == 1
        os.chown(ARTIFACT.parent, 0, 0)
        ARTIFACT.parent.chmod(0o500)
        os.chown(ARTIFACT, 0, 0)
        ARTIFACT.chmod(0o400)
        output = immutable(ARTIFACT)
    passed = clean and exit_status == 0 and protective_stop is None and checkpoint and output is not None
    return shared.document(STATE / 'terminal.json', {
        'schema': f'foundation-epoch227-checkpoint-{END}-terminal-v1', 'epoch': 227, 'unit': UNIT,
        'invocation_id': invocation, 'launch': launch_ref, 'producer_drained': True, 'guard_drained': True,
        'guard_drain': drained, 'exit_status': exit_status, 'terminal_checkpoint_verified': passed,
        'terminal_accounts_hash': ACCOUNTS if passed else None, 'terminal_blockhash': BLOCKHASH if passed else None,
        'protective_stop': protective_stop, 'pid1': proof, 'private_output': output, 'replay_log': immutable(LOG),
        'publication_authorized': False,
    })


def record_first_progress(child, launch_ref, invocation, initial_guard):
    pattern = re.compile(rf'progress slot (\d+)/{END}\b')
    prior = None
    with LOG.open() as stream:
        while child.poll() is None:
            line = stream.readline()
            if not line:
                time.sleep(1)
                continue
            found = pattern.search(line)
            if not found:
                continue
            slot = int(found[1])
            start = {
                CHECKPOINT_98148166: CHECKPOINT_98140845 + 1,
                CHECKPOINT_98155903: CHECKPOINT_98148166 + 1,
                CHECKPOINT_98163407: CHECKPOINT_98155903 + 1,
                CHECKPOINT_98170549: CHECKPOINT_98155903 + 1,
                CHECKPOINT_98178132: CHECKPOINT_98155903 + 1,
                CHECKPOINT_98186081: CHECKPOINT_98155903 + 1,
                CHECKPOINT_98193743: CHECKPOINT_98155903 + 1,
                CHECKPOINT_98201772: CHECKPOINT_98155903 + 1,
                CHECKPOINT_98209556: CHECKPOINT_98155903 + 1,
                CHECKPOINT_98217355: CHECKPOINT_98209556 + 1,
                CHECKPOINT_98225281: CHECKPOINT_98217355 + 1,
            }.get(END, 98_063_465)
            if not start <= slot <= END:
                continue
            if prior is None:
                prior = slot
            elif slot > prior:
                if shared.props(UNIT, 'InvocationID')['InvocationID'] != invocation:
                    return None
                if shared.props(GUARD + '.timer', 'ActiveState')['ActiveState'] != 'active':
                    return None
                return shared.document(STATE / 'first-protected-progress.json', {
                    'schema': f'foundation-epoch227-checkpoint-{END}-first-progress-v1',
                    'epoch': 227, 'invocation_id': invocation, 'launch': launch_ref,
                    'initial_guard': initial_guard, 'first_slot': prior, 'second_slot': slot,
                    'publication_authorized': False,
                })
    return None


def launch(native):
    own = shared.props(CONTROL, 'InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax')
    assert own == {'InvocationID': os.environ['INVOCATION_ID'], 'MainPID': str(os.getpid()),
                   'AllowedCPUs': '8', 'MemoryMax': '536870912', 'MemorySwapMax': '0'}
    profile_ref = immutable(STATE / 'profile.json')
    profile = shared.read(profile_ref)
    for key in ('node', 'worker', 'guard', 'runner', 'issuer', 'checkpoint_names', 'genesis'):
        assert immutable(Path(profile[key]['path'])) == profile[key], key
    issuer = shared.load_issuer(profile)
    assert index_projections() == profile['inputs']
    bootstrap = profile['bootstrap'] if END in (SUCCESSOR, NEXT, FOLLOWING, EXTENSION, CHECKPOINT_98133478, CHECKPOINT_98140845, CHECKPOINT_98148166, *VERIFIED_PREDECESSORS) else check_ref(SOURCE)['bootstrap']
    expected_stamp = profile['bootstrap_stamp']
    if END == CHECKPOINT_98155903:
        # This sealed profile records the intake stamp in mtime, ctime order.
        device, inode, length, mtime, ctime = expected_stamp
        expected_stamp = [device, inode, length, ctime, mtime]
    assert stamp(Path(bootstrap['path'])) == expected_stamp
    quote_dir = BASE / (f'horizon262-foundation-roster-227-{END}-launch-' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    shared.run(str(native), str(quote_dir), f'--checkpoint227-{END}-quote', profile_ref['path'], profile_ref['sha256'])
    roster_ref = immutable(quote_dir / 'roster.json')
    roster = shared.read(roster_ref)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        quote = roster['epoch227_checkpoint_quote']
        assert roster['schema'] == f'foundation-epoch227-checkpoint-{END}-roster-v1' and roster['capacity']['fits']
        assert quote['unit'] == UNIT and quote['run_root'] == str(ROOT)
        assert quote['inputs']['profile'] == profile_ref and quote['terminal_slot'] == END
        floor = roster['capacity']['guard_floor_bytes']
        assert quote['minimum_free_bytes'] == floor
        assert roster['capacity']['candidate_total_memory_bytes'] == MEMORY + (1 << 30) + (512 << 20)
        assert roster['capacity']['candidate_disk_bytes'] == HOME + (16 << 20)
        verify_peers(roster)
        make_tree(profile)
        plan = shared.document(STATE / 'runner-plan.json', {
            'schema':f'foundation-epoch227-checkpoint-{END}-startup-v1', 'unit': UNIT, 'run_root': str(ROOT),
            'startup_seconds': 90, 'argv': profile['argv'], 'node_sha256': profile['node']['sha256'],
            'minimum_free_bytes': floor, 'guard_plan_path': str(STATE / 'guard-plan.json'),
            'guard_sha256': profile['guard']['sha256'], 'release_root': str(STATE / 'startup'),
        }, 0o444)
        child = subprocess.Popen(['systemd-run', '--quiet', '--wait', f'--unit={UNIT}', *settings(profile),
                                  '/usr/bin/python3', '-IB', profile['runner']['path'], plan['path'], plan['sha256']])
        timer = False
        try:
            shared.wait((ROOT / 'receipts/startup-ready.json').is_file, 14, '227 startup readiness missing')
            identity = issuer.producer_identity(UNIT)
            invocation, pid = identity['producer_invocation_id'], identity['main_pid']
            proc = Path('/proc') / str(pid)
            verify_mounts(proc, profile)
            guard = shared.guard_plan(proc, identity, floor)
            destination = STATE / 'startup' / invocation
            destination.mkdir(mode=0o755)
            destination.chmod(0o755)
            shared.run('systemd-run','--quiet',f'--unit={GUARD}','--on-active=150ms','--on-unit-inactive=8s',
                       '--timer-property=AccuracySec=100ms','--property=Type=oneshot','--property=AllowedCPUs=10',
                       '--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=RuntimeMaxSec=20',
                       '--property=StartLimitIntervalSec=0',profile['guard']['path'],guard['path'],
                       '--plan-sha256',guard['sha256'],'--self-sha256',profile['guard']['sha256'])
            timer = True
            verify_peers(roster)
            release = issuer.issue(guard, profile['guard'], profile['runner'], plan, GUARD + '.timer', STATE / 'startup')
            assert release['producer'] == identity
            release_ref = shared.document(STATE / 'startup-release.json', {**release, 'guard_plan': guard})

            def protected_worker():
                status = child.poll()
                if status is not None:
                    raise RuntimeError(f'227 node exited with status {status} before its protected worker started. See {LOG}')
                return shared.worker_sample(invocation, guard, issuer, profile)

            sample = shared.wait(protected_worker, 85, '227 guard did not observe the build-pinned worker')
            assert proc.joinpath('cmdline').read_bytes() == b''.join(os.fsencode(arg)+b'\0' for arg in profile['argv'])
            info = LOG.stat()
            launch_ref = shared.document(STATE / 'launch.json', {
                'schema':f'foundation-epoch227-checkpoint-{END}-launch-v1', 'epoch':227, 'unit':UNIT, 'run_root':str(ROOT),
                'invocation_id':invocation, 'main_pid':pid, 'process_start_ticks':identity['main_pid_start_ticks'],
                'roster':roster_ref, 'profile':profile_ref, 'executable':profile['node'], 'argv':profile['argv'],
                'startup_release':release_ref, 'guard_plan':guard, 'active_guard':sample,
                'append_log':{'path':str(LOG), 'device':info.st_dev, 'inode':info.st_ino},
                'publication_authorized':False,
            })
            print(json.dumps(launch_ref), flush=True)
        except BaseException:
            shared.run('systemctl', 'stop', UNIT)
            child.wait(timeout=90)
            if timer:
                stop_guard()
            raise
    try:
        progress = record_first_progress(child, launch_ref, invocation, sample)
        if progress:
            print(json.dumps(progress), flush=True)
    finally:
        print(json.dumps(finish(child, launch_ref, identity)), flush=True)


if __name__ == '__main__':
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    if sys.argv[1:2] in (['--prepare-98225281'], ['--launch-98225281']):
        select_98225281()
    elif sys.argv[1:2] in (['--prepare-98217355'], ['--launch-98217355']):
        select_98217355()
    elif sys.argv[1:2] in (['--prepare-98209556'], ['--launch-98209556']):
        select_98209556()
    elif sys.argv[1:2] in (['--prepare-98201772'], ['--launch-98201772']):
        select_98201772()
    elif sys.argv[1:2] in (['--prepare-98193743'], ['--launch-98193743']):
        select_98193743()
    elif sys.argv[1:2] in (['--prepare-98186081'], ['--launch-98186081']):
        select_98186081()
    elif sys.argv[1:2] in (['--prepare-98178132'], ['--launch-98178132']):
        select_98178132()
    elif sys.argv[1:2] in (['--prepare-98170549'], ['--launch-98170549']):
        select_98170549()
    elif sys.argv[1:2] in (['--prepare-98163407'], ['--launch-98163407']):
        select_98163407()
    elif sys.argv[1:2] in (['--prepare-98155903'], ['--launch-98155903']):
        select_98155903()
    elif sys.argv[1:2] in (['--prepare-98148166'], ['--launch-98148166']):
        select_98148166()
    elif sys.argv[1:2] in (['--prepare-98140845'], ['--launch-98140845']):
        select_98140845()
    elif sys.argv[1:2] in (['--prepare-98133478'], ['--launch-98133478']):
        select_98133478()
    elif sys.argv[1:2] in (['--prepare-extension'], ['--launch-extension']):
        select_extension()
    elif sys.argv[1:2] in (['--prepare-following'], ['--launch-following']):
        select_following()
    elif sys.argv[1:2] in (['--prepare-next'], ['--launch-next']):
        select_next()
    elif sys.argv[1:2] in (['--prepare-successor'], ['--launch-successor']):
        select_successor()
    shared = helpers()
    if sys.argv[1:] == ['--prepare']:
        print(json.dumps(prepare()))
    elif sys.argv[1:] == ['--prepare-successor']:
        print(json.dumps(prepare_successor()))
    elif len(sys.argv) == 2 and sys.argv[1] in {f'--prepare-{slot}' for slot in VERIFIED_PREDECESSORS}:
        print(json.dumps(prepare_checkpoint_predecessor()))
    elif sys.argv[1:] in (['--prepare-next'], ['--prepare-following'], ['--prepare-extension'], ['--prepare-98133478'], ['--prepare-98140845'], ['--prepare-98148166']):
        print(json.dumps(prepare_next()))
    elif len(sys.argv) == 3 and sys.argv[1] in ('--launch', '--launch-successor', '--launch-next', '--launch-following', '--launch-extension', '--launch-98133478', '--launch-98140845', '--launch-98148166', *(f'--launch-{slot}' for slot in VERIFIED_PREDECESSORS)):
        launch(Path(sys.argv[2]))
    else:
        raise SystemExit('expected --prepare[-CHECKPOINT] or --launch[-CHECKPOINT] NATIVE_ROSTER')
