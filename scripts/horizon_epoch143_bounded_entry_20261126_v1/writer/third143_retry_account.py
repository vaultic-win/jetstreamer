"""Replacement native owner observation composed into the sealed third-143 price module."""

def guarded_owner(unit, attempt, *, retry_scope=None):
    telemetry = runpy.run_path(str(Path(__file__).with_name('third143_guard.py')))
    actor_path = attempt / 'HELD_OWNER.json'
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
    need(plan['receipt_directory'] == str(telemetry['RECEIPTS']) and plan['maximum_worker_vmas'] == 3_500_000
         and booking['unit'] == UNIT and actor['booking']['path'].startswith(str(attempt)+'/BOOKING_')
         and Path(actor['booking']['path']).parent == attempt
         and actor['guard_plan']['path'] == str(attempt/'ACTUAL_GUARD_PLAN.json'), 'foreign third 143 guard scope')
    if retry_scope is not None:
        need(actor['retry_scope'] == booking['retry_scope'] == retry_scope and iid != telemetry['OLD_IID']
             and actor['producer_pid'] > 1 and actor['start_ticks'] > 0 and actor['first_guard_inode']
             and actor['first_guard']['path'] != str(telemetry['RECEIPTS']/telemetry['FIRST']),
             'held gate does not belong to the registered retry')
    if unit['ActiveState'] in ('inactive', 'failed'):
        need(unit['MainPID'] == unit['ControlPID'] == '0' and not unit['Job'] and not unit['ControlGroup'],
             'third 143 is still draining')
        return dict(phase='drained', unit=UNIT, iid=iid, actor=actor_ref, floor=0, physical=0)
    timer = manager(GUARD + '.timer')
    guard = manager(GUARD + '.service')
    _, sample = telemetry['latest'](actor, plan)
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
    permit = attempt / 'barrier/allow'
    phase = 'released' if permit.exists() else 'held'
    if phase == 'released':
        ref(permit)
        need(permit.read_text() == iid, 'third 143 release names another invocation')
    return dict(phase=phase, unit=UNIT, iid=iid, actor=actor_ref, floor=plan['minimum_free_bytes'], physical=lowest)


def native():
    telemetry = runpy.run_path(str(Path(__file__).with_name('third143_guard.py')))
    telemetry['scope_data'](read, RETRY_SCOPE)
    unit = manager(UNIT)
    attempt = telemetry['RETRY']
    if (attempt/'HELD_OWNER.json').exists():
        return guarded_owner(unit, attempt, retry_scope=RETRY_SCOPE)
    history = guarded_owner(unit, BASE)
    need(history and history['phase'] == 'drained' and history['iid'] == telemetry['OLD_IID']
         and history['actor'] == telemetry['history_refs']()['owner'], 'predecessor is not drained')
    return None
