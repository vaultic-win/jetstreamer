"""Charge the third 143 interval against the closed interval's existing allocation."""

from hashlib import file_digest
import json
from pathlib import Path
import re
import stat
import subprocess
import time


GIB = 1 << 30
EVIDENCE = 64 << 20
TREE = 60 * GIB
RETAINED = 5 * GIB
REBOOK_RAM = 36 * GIB
BASE = Path('/var/lib/jetstreamer/horizon_runtime_data/epoch143-third-hourly-20261128-v1')
RUN = Path('/home/sol/.jetstreamer-private/epoch143-third-hourly-20261128-v1')
UNIT = 'horizon-qualify-143-third-hourly-20261128-v1.service'
GUARD = 'horizon-guard-143-third-hourly-20261128-v1'
FIELD = 'current_private143_third_hourly'
UNITS = {UNIT, GUARD + '.service', GUARD + '.timer'}
CONTRACT = {'path': str(BASE / 'contract-v2/LAUNCH_PROFILE.json'),
            'sha256': '3fa9a2627b30442c69cec0c7741bc4bc9a7b57a02dee33927eec2832418b0d0e'}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def ref(path):
    metadata = path.lstat()
    need(path.resolve() == path and stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0
         and metadata.st_nlink == 1 and not metadata.st_mode & 0o222, 'unsealed 143 read ' + str(path))
    with path.open('rb') as source:
        return dict(path=str(path), sha256=file_digest(source, 'sha256').hexdigest())


def read(reference):
    path = Path(reference['path'])
    need(ref(path) == reference, 'changed 143 sealed receipt ' + str(path))
    return json.loads(path.read_bytes())


def manager(unit):
    fields = 'ActiveState,SubState,MainPID,ControlPID,ControlGroup,InvocationID,Job,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec,BindsTo'
    output = subprocess.check_output(['/usr/bin/systemctl', 'show', unit, '-p', fields], text=True, timeout=15)
    return dict(line.split('=', 1) for line in output.splitlines())


def native():
    unit = manager(UNIT)
    actor_path = BASE / 'HELD_OWNER.json'
    if not actor_path.exists():
        need(unit['ActiveState'] == 'inactive' and not unit['Job'] and unit['MainPID'] == '0',
             'unregistered third 143 native owner')
        return None
    actor_ref = ref(actor_path)
    actor = read(actor_ref)
    booking = read(actor['booking'])
    plan = read(actor['guard_plan'])
    contract = read(CONTRACT)
    iid = actor['producer_invocation_id']
    need(actor['schema'] == 'horizon-epoch143-third-hourly-held-owner-v1' and actor['unit'] == UNIT
         and actor['contract'] == booking['contract'] == CONTRACT and actor['closure'] == contract['prefix_acceptance']
         and actor['boot_id'] == Path('/proc/sys/kernel/random/boot_id').read_text().strip()
         and re.fullmatch('[a-f0-9]{32}', iid) and booking['recording_authorized'] and booking['native_census_enrolled']
         and booking['RAM_bytes'] == RETAINED + REBOOK_RAM and booking['HOME_bytes'] == TREE + EVIDENCE
         and booking['cpu_quota_micros'] == 3_000_000 and not booking['archive_publication_authorized']
         and plan['unit'] == UNIT and plan['invocation_id'] == iid and plan['worker_root'] == str(RUN)
         and plan['maximum_root_physical_bytes'] == TREE and plan['filesystem'] == '/home/sol',
         'different third 143 guarded booking')
    if unit['ActiveState'] in ('inactive', 'failed'):
        need(unit['MainPID'] == unit['ControlPID'] == '0' and not unit['Job'] and not unit['ControlGroup'],
             'third 143 is still draining')
        return dict(phase='drained', unit=UNIT, iid=iid, actor=actor_ref, floor=0, physical=0)
    timer = manager(GUARD + '.timer')
    guard = manager(GUARD + '.service')
    sample_path = max((BASE / 'guard-receipts').glob('sample-*.json'), key=lambda path: path.stat().st_mtime_ns)
    sample = read(ref(sample_path))
    physical = sample['root_physical_observation']
    lowest = min(physical[key]['physical_bytes'] for key in ('first', 'second'))
    pid = actor['producer_pid']
    need(unit['ActiveState'] == 'active' and unit['InvocationID'] == iid and unit['MainPID'] == str(pid)
         and unit['ControlPID'] == '0' and unit['ControlGroup'] == '/system.slice/' + UNIT and not unit['Job']
         and (unit['MemoryMax'], unit['MemorySwapMax'], unit['CPUQuotaPerSecUSec']) == (str(40 * GIB), '0', '2s')
         and timer['ActiveState'] == 'active' and timer['BindsTo'] == UNIT and not timer['Job']
         and timer['InvocationID'] == actor['guard_timer_invocation_id']
         and (guard['MemoryMax'], guard['MemorySwapMax'], guard['CPUQuotaPerSecUSec']) == (str(GIB), '0', '1s')
         and sample['producer_invocation_id'] == iid and sample['producer']['pid'] == pid
         and sample['plan_sha256'] == actor['guard_plan']['sha256'] and sample['producer_stop_enabled']
         and sample['minimum_free_bytes'] == plan['minimum_free_bytes'] and 0 < lowest < TREE
         and not physical['exceeds_budget'] and sample['trip_reason'] is None
         and sample['root_physical_observation_error'] is None and sample['worker_observation_error'] is None
         and 0 <= time.time() - sample['recorded_unix_seconds'] <= 120,
         'third 143 owner or its native guard is unverified')
    permit = BASE / 'barrier/allow'
    phase = 'released' if permit.exists() else 'held'
    if phase == 'released':
        ref(permit)
        need(permit.read_text() == iid, 'third 143 release names another invocation')
    return dict(phase=phase, unit=UNIT, iid=iid, actor=actor_ref, floor=plan['minimum_free_bytes'], physical=lowest)


def live(owner):
    return owner is not None and owner['phase'] in ('held', 'released')


def tree_bytes():
    output = subprocess.check_output(['/usr/bin/du', '-xs', '-B1', str(RUN)], text=True, timeout=20)
    return int(output.split()[0])


def reserve(whole, owner, *, prospective=False, measured=None):
    """Replace the dormant runway and retained compute while keeping prior custody."""
    need(whole['closed143_compute_return']['retained_ram'] == RETAINED
         and whole['closed143_compute_return']['returned_ram'] == REBOOK_RAM
         and not whole['resource_credit_bytes'] and not whole['preparation_only'], 'missing exact 143 compute return')
    if not owner and not prospective:
        whole['third_hourly_143_accounting'] = dict(phase='prepared', charged=False, resource_credit_bytes=0)
        return whole
    need(not (owner and prospective), 'third 143 cannot own both a future and a native booking')
    phase = owner['phase'] if owner else 'prospective'
    dormant = whole['epoch143_dormant_tree']['physical_bytes']
    prior_runway = whole['epoch143_remaining_replay_home']
    need(prior_runway == 64 * GIB - dormant, 'different retained second 143 tree allocation')
    occupied = owner['physical'] if live(owner) else (tree_bytes() if measured is None else measured)
    need(0 < occupied < TREE, 'third 143 tree exceeds the paid cap')
    runway = TREE - occupied
    added_home = max(0, runway - prior_runway) + EVIDENCE
    future_floor = max(whole['epoch143_protected_sibling_floor'], whole['required_home'] - prior_runway + EVIDENCE)
    required_home = max(whole['required_home'] + added_home, future_floor + runway)
    available = whole['available_home']
    if live(owner):
        future_floor = max(future_floor, owner['floor'])
        required_home = max(required_home, owner['floor'] + runway)
    whole['home_margin'] = min(whole['home_margin'] - added_home, available - required_home)
    whole['required_home'] = required_home
    whole['required_ram'] += REBOOK_RAM
    whole['ram_margin'] = whole['available_ram'] - whole['required_ram']
    whole['fits'] = whole['fits'] and min(whole['home_margin'], whole['ram_margin']) > 0
    whole['third_hourly_143_accounting'] = dict(phase=phase, charged=True, owner=owner,
        prior_tree=64 * GIB, retained_prior_tree=dormant, current_tree=occupied, remaining_runway=runway,
        additional_home=added_home, additional_ram=REBOOK_RAM, additional_cpu=0, minimum_sibling_floor=future_floor,
        resource_credit_bytes=0)
    return whole
