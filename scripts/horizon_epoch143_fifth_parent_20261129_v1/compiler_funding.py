"""Price the fixed fifth-143 compiler when the registered 169 lane is active."""

from pathlib import Path
import os
import runpy
import subprocess


RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
PRICES = RT / 'epoch162-first-hourly-completion-20261127-v2'
GIB = 1 << 30
MIB = 1 << 20
DRAW = 20_011_974_656
DRAIN170 = {
    'path': str(RT / 'epoch170-from-73794079-ram-20261128-v1/retry-v3/ROOT_UNARMED_DRAIN_92a13b2efe234c6b921b10b9d5e62198.json'),
    'sha256': '22ea422449ec09738eae69be21e4fccd6437bf8722b72f0ad0bc440d06462008',
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def deferred_output(whole, drain):
    """The compiler holds the admission lock until it exits. A queued replay cannot write meanwhile."""
    lane = whole['hourly170_from_73794079_accounting']
    owner = lane.get('actor') or {}
    actors = whole['base_169']['native']['observed_actors']
    guards = whole['held_guard_floor_comparisons']['observed'].values()
    if (drain is None or owner.get('phase') != 'terminal' or owner.get('release') or owner.get('guard_plan')
            or any(row['epoch'] == 170 for row in actors) or any(row['epoch'] == 170 for row in guards)):
        return 0
    terminal = drain['native_terminal']
    if (owner['actor'] != drain['owner'] or owner['native_terminal'] != terminal
            or owner['invocation'] != terminal['INVOCATION_ID'] or owner['unit'] != terminal['UNIT']):
        return 0
    need(drain['native_cgroups_drained'] and drain['permit_absent'] and drain['guard_never_armed']
         and drain['schema'] == 'horizon-170-unarmed-native-drain-v1' and terminal['_PID'] == '1'
         and not drain['resource_credit_bytes'], 'incomplete 170 terminal receipt')
    planned = whole['fifth162_simultaneous_runways']['epoch170']
    return planned if planned == lane['home_growth'] == 8 * GIB else 0


def price(whole, *, disk_new, available_home, available_ram, drain=None):
    prepared = whole['fifth143_preparation']
    joint = whole['fifth162_simultaneous_runways']
    need(not prepared['fifth_replay_admitted'] and not prepared['resource_credit_bytes']
         and prepared['physical_compiler_bytes'] + disk_new == 6 * GIB
         and prepared['future_compiler_bytes'] == disk_new + (256 * MIB)
         and prepared['future_control_bytes'] == 64 * MIB
         and joint['epoch143'] == prepared['future_home_bytes']
         and joint['total'] == sum(joint[k] for k in ('epoch143', 'epoch162', 'epoch169', 'epoch170')),
         'compiler allocation does not match accepted fifth preparation budget')
    need(not whole['resource_credit_bytes'] and not whole['preparation_only']
         and whole['fourth_hourly_143_accounting']['phase'] == 'drained', 'closed fourth custody changed')
    protected = max(whole['required_home'], whole['available_home'] - whole['home_margin'],
                    whole['epoch143_protected_runway_required_home'], whole['guard_floor'],
                    *(value for key, value in whole.items() if key.endswith('_joint_guard_requirement')))
    active_169 = [x for x in whole['base_169']['native']['observed_actors'] if x['epoch'] == 169]
    guards = whole['held_guard_floor_comparisons']['observed']
    if active_169:
        need(len(active_169) == 1, 'multiple executing epoch 169 owners')
        actor = active_169[0]
        bookings = [row for key, row in whole.items()
                    if key.startswith('checkpoint_169_') and key.endswith('_accounting')
                    and row['phase'] in ('held', 'bootstrap', 'worker')]
        need(len(bookings) == 1, 'expected one active registered epoch 169 checkpoint')
        lane = bookings[0]
        owner = lane['owner']
        guard = guards[actor['unit']]
        need(lane['charged'] and lane['writer_enrolled'] and owner['epoch'] == 169
             and owner['phase'] == lane['phase'] and owner['unit']['Id'] == actor['unit']
             and owner['unit']['InvocationID'] == owner['invocation_id'] == actor['invocation_id']
             and guard['epoch'] == 169 and guard['invocation'] == actor['invocation_id']
             and lane['observed_floor'] == guard['installed']
             and joint['epoch169'] == lane['remaining_output'], 'active 169 guard or remaining growth missing')
    # Keep the active guard floors, every other runway and the measured HOME
    # drawdown. The compiler image is already paid via epoch143 in the joint.
    sibling_floor = max([joint['minimum_floor'], *(row['installed'] for row in guards.values())]) + joint['total']
    audit = 2 * GIB
    checksum = whole['closed_167_suballocations']['checksum_read']
    pub = whole['publication167_allocation']
    need(pub['unit'] == 'horizon-retained-publish-167-20261129-v1.service'
         and pub['memory_max'] == 8 * GIB and not pub['resource_credit_bytes']
         and checksum['ram_bytes'] == 128 * MIB and checksum['home_evidence_bytes'] == 2 * MIB
         and checksum['cpu_micros_per_second'] == 250000, 'epoch 167 owner or independent check changed')
    deferred = deferred_output(whole, drain)
    floor = max(protected, sibling_floor) + DRAW
    if deferred:
        # Preserve every whole-roster requirement and installed guard. The 170
        # successor will take a fresh price after this serial build has drained.
        floor = max(protected, floor - deferred)
    floor += (64 + 16) * MIB + checksum['home_evidence_bytes']
    ram = min(whole['ram_margin'], min(whole['available_ram'], available_ram) - whole['required_ram'])
    ram -= (768 + 64) * MIB + audit + checksum['ram_bytes']
    cpu = min(whole[key]['remaining_donor_cpu_micros'] for key in ('third143_exit_recorder', 'fifth162_exit_recorder'))
    cpu -= 500000 + checksum['cpu_micros_per_second']
    available = min(whole['available_home'], available_home)
    return dict(fleet=whole['fleet'], provider=whole['package'], writer=whole['writer'], protected_floor=floor,
                available_home=available, available_for_input=available-floor,
                ram_after_other_bookings=ram, cpu_after_other_bookings=cpu,
                active169=active_169, charged_fifth_home=prepared['future_home_bytes'],
                charged_compiler_home=prepared['future_compiler_bytes'], drawdown=DRAW,
                deferred_170_output=deferred, terminal_170=DRAIN170 if deferred else None)


def current(api, disk_new):
    parents = api['current']()
    (_, provider), (_, writer) = parents
    pin = api['package'](provider)
    writer_ref = api['ref'](writer)
    active = api['read'](writer_ref)
    ready = api['read'](active['ready'])
    wd = Path(active['new']['program']).parent
    need(ready['package'] == api['package'](wd) and not active['producer_mutations'], 'invalid active cadence')
    whole = runpy.run_path(str(provider / 'capacity.py'))['complete_roster'](False, active143_for_retry=True)
    latest = max(RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'), key=lambda path: path.stat().st_mtime_ns)
    need(api['current']() == parents and whole['writer'] == writer_ref and whole['package'] == pin
         and whole['fleet'] == api['ref'](latest), 'price or writer replaced during the current roster check')
    f = os.statvfs('/home/sol')
    ram = next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()
               if line.startswith('MemAvailable:'))
    prefix = 'horizon-qualify-170-'
    native = subprocess.check_output(['systemctl', 'list-units', '--all', '--plain', '--no-legend',
                                      '--state=active,activating,deactivating', prefix + '*'], text=True, timeout=15)
    jobs = subprocess.check_output(['systemctl', 'list-jobs', '--plain', '--no-legend'], text=True, timeout=15)
    busy = native.strip() or any(fields[1].startswith(prefix) for fields in map(str.split, jobs.splitlines())
                                 if len(fields) >= 2)
    drain = None if busy else api['read'](DRAIN170)
    return whole, price(whole, disk_new=disk_new, available_home=f.f_bavail*f.f_frsize, available_ram=ram, drain=drain)
