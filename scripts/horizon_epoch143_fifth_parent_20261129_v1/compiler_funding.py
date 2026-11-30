"""Price the fixed fifth-143 compiler when the registered 169 lane is active."""

from pathlib import Path
import os
import runpy
import time


RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
PRICES = RT / 'epoch162-first-hourly-completion-20261127-v2'
GIB = 1 << 30
MIB = 1 << 20
DRAW = 20_011_974_656
PHYSICAL_HELPER_SHA = '418e5e12bb523314ee0e897ea6940215b7d02e63f0d75d86352087a128d04f32'


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def compiler_disk(api, provider, whole):
    """Charge the remaining growth of each guarded tree and each outstanding auxiliary write."""
    module = provider / 'physical169_checkpoint.py'
    need(api['ref'](module)['sha256'] == PHYSICAL_HELPER_SHA, 'unqualified physical pricing helper')
    helper = runpy.run_path(str(module))
    core = helper['common']
    actors = whole['base_169']['native']['observed_actors']
    guards = whole['held_guard_floor_comparisons']['observed']
    now = time.time()
    need(len(actors) == len(guards) and {actor['unit'] for actor in actors} == set(guards)
         and 0 <= now - whole['recorded_unix_seconds'] <= 90, 'incomplete or stale native roster')
    need(whole['fits'] == (whole['home_margin'] >= 0 and whole['ram_margin'] >= 0),
         'fleet admission has an additional constraint')
    fleet = api['read'](whole['fleet'])
    inventory = core['century_reserve'](fleet)
    lanes = []
    for actor in actors:
        unit, iid = actor['unit'], actor['invocation_id']
        # The shared reader checks native identity and the protected tree sample.
        # A held epoch 170 with no sample is charged its entire measured booking.
        lane = helper['sibling_budget'](actor, whole, fleet, now, 25 * 60)
        guard = guards[unit]
        need(lane['unit'] == unit and lane['invocation'] == iid == guard['invocation']
             and guard['epoch'] == actor['epoch'] and lane['minimum_free'] == guard['installed'],
             'changed replay owner or guard for ' + unit)
        # Budget the entire remaining cap over the build, including startup and drain.
        lanes.append(dict(lane, overlap_growth=lane['remaining_cap']))
    writes = helper['named_writes'](whole)
    # The measured background drawdown and control allowance cover writes outside the replay trees.
    writes['background_drawdown'] = DRAW
    writes['audit_and_control'] = 80 * MIB
    _, live_floor, required = core['physical_floor'](inventory, 0, writes, lanes)
    return dict(required=required, live_floor=live_floor, inventory=inventory, lanes=lanes, writes=writes)


def price(whole, *, disk_new, available_home, available_ram, physical):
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
    audit = 2 * GIB
    checksum = whole['closed_167_suballocations']['checksum_read']
    pub = whole['publication167_allocation']
    need(pub['unit'] == 'horizon-retained-publish-167-20261129-v1.service'
         and pub['memory_max'] == 8 * GIB and not pub['resource_credit_bytes']
         and checksum['ram_bytes'] == 128 * MIB and checksum['home_evidence_bytes'] == 2 * MIB
         and checksum['cpu_micros_per_second'] == 250000, 'epoch 167 owner or independent check changed')
    floor = physical['required']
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
                physical=physical)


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
    physical = compiler_disk(api, provider, whole)
    f = os.statvfs('/home/sol')
    ram = next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()
               if line.startswith('MemAvailable:'))
    return whole, price(whole, disk_new=disk_new, available_home=f.f_bavail*f.f_frsize,
                        available_ram=ram, physical=physical)
