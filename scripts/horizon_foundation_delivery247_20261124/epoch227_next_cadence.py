"""Track the 98,111,185 checkpoint in the existing Foundation cadence."""

import hashlib
from pathlib import Path
import sys
import time


BASE = Path('/var/lib/jetstreamer')
CONTROL = BASE / 'horizon-seven-publication-controller-v222'
STATE = BASE / 'horizon227-checkpoint-98111185-production-v1'
UNIT = 'horizon-qualify-227-v1625-checkpoint-98111185-v1.service'
ROOT = '/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98111185-v1'
PREVIOUS = CONTROL / 'cycle-epoch229-retained-258-native-status-v1.py'
PREVIOUS_SHA = '5d18568772ad3c85527905e790e6dfcc08a88e5f3776db33da7b349fcbbda8f6'
CYCLE = CONTROL / 'cycle-epoch227-98111185-v1.py'
ADAPTER = CONTROL / 'epoch227_next_cadence.py'
RELEASE = BASE / 'horizon227-checkpoint-98111185-cadence-v1/acceptance.json'


def reference(name):
    from epoch258_retry_cadence import sealed

    path = STATE / name
    return sealed(path) if path.is_file() else None


def launch():
    from ordinary249.delivery248 import bound

    binding = reference('launch.json')
    if binding is None:
        return None, None
    row = bound(binding)
    assert row['schema'] == 'foundation-epoch227-checkpoint-98111185-launch-v1'
    assert (row['unit'], row['epoch'], row['run_root']) == (UNIT, 227, ROOT)
    assert row['publication_authorized'] is False
    return binding, row


def configuration():
    from ordinary249.delivery248 import props

    _, row = launch()
    if row is None:
        return []
    owner = props(UNIT, ['ActiveState', 'SubState', 'InvocationID', 'MainPID', 'ControlGroup', 'NRestarts'])
    if owner['ActiveState'] in ('inactive', 'failed', 'deactivating'):
        return []
    assert owner == {'ActiveState':'active', 'SubState':'running', 'InvocationID':row['invocation_id'],
                     'MainPID':str(row['main_pid']), 'ControlGroup':f'/system.slice/{UNIT}', 'NRestarts':'0'}
    assert (Path('/proc') / owner['MainPID'] / 'exe').samefile(row['executable']['path'])
    return [dict(range='227-227', controller_unit=UNIT, producer_unit=UNIT,
                 expected_controller_invocation_id=row['invocation_id'],
                 expected_producer_invocation_id=row['invocation_id'],
                 scratch_path=ROOT, worker_executable_basename='historical-worker', append_log=row['append_log'])]


def closed_reference():
    return reference('terminal.json')


def await_closed_reference():
    from ordinary249.delivery248 import props

    _, row = launch()
    if row is None or props(UNIT, ['ActiveState'])['ActiveState'] == 'active':
        return None
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if terminal := closed_reference():
            return terminal
        time.sleep(0.25)
    return None


def register(plan):
    from ordinary249.delivery248 import bound, props

    binding, row = launch()
    if row is None:
        return None
    claim = dict(epoch=227, unit=UNIT, invocation_id=row['invocation_id'],
                 scratch_path=ROOT, launch_receipt=binding)
    existing = [item for item in plan['diagnostics'] if item['unit'] == UNIT]
    assert not existing or existing == [claim]
    if UNIT not in plan['tracked_units']:
        plan['tracked_units'].append(UNIT)
    gate = plan['gates']['227']
    for evidence in (binding, row['roster'], row['active_guard']):
        if evidence not in gate['evidence']:
            gate['evidence'].append(evidence)
    if terminal := closed_reference():
        outcome = bound(terminal)
        assert outcome['launch'] == binding and outcome['invocation_id'] == claim['invocation_id']
        assert outcome['producer_drained'] and outcome['guard_drained'] and not outcome['publication_authorized']
        if terminal not in gate['evidence']:
            gate['evidence'].append(terminal)
        if existing:
            plan['diagnostics'].remove(claim)
        if outcome['terminal_checkpoint_verified']:
            gate['next_action'] = 'Verify the checkpoint and compare the 39,493 retained positions.'
        else:
            gate['state'] = 'failed-needs-repair'
            gate['next_action'] = 'Review the guarded stop at the epoch 227 checkpoint.'
        return terminal
    if not existing:
        for previous in plan['diagnostics']:
            if previous['epoch'] == 227:
                assert props(previous['unit'], ['ActiveState'])['ActiveState'] in ('inactive', 'failed')
        plan['diagnostics'].append(claim)
    gate['next_action'] = 'Advance the guarded epoch 227 checkpoint through slot 98,111,185.'
    return binding


def owns(row, fleet):
    if row.get('producer', {}).get('Id') != UNIT:
        return False
    assert row['epoch'] == 227 and row['phase'] == 'diagnostic-qualification'
    assert row['bounds'] == [98_063_465, 98_111_185] and row['ordinary_replay_claim'] is False
    assert row['producer'] == fleet['unit_census'][UNIT]
    claim, = [item for item in fleet['diagnostics'] if item['unit']['Id'] == UNIT]
    assert claim['live'] is True and claim['launch_invocation_id'] == row['producer']['InvocationID']
    assert claim['launch_receipt_sha256'] == row['launch_receipt_sha256']
    return True


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

    row = bound(sealed(RELEASE))
    assert row['schema'] == 'foundation-epoch227-98111185-cadence-v1'
    assert row['previous'] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert row['cycle'] == sealed(CYCLE) and row['adapter'] == sealed(ADAPTER)
    assert row['fleet'] == sealed(Path(row['fleet']['path']))
    assert row['admission_authorized'] is False and row['publication_authorized'] is False
    return row


def render(raw):
    assert hashlib.sha256(raw).hexdigest() == PREVIOUS_SHA
    code = raw.decode()

    def replace(before, after):
        nonlocal code
        assert code.count(before) == 1, before
        code = code.replace(before, after)

    anchor = 'repair227.checked_release()\nimport epoch229_retained98962939'
    replace(anchor, 'repair227.checked_release()\nimport epoch227_next_cadence as next227\n'
            'next227.checked_release()\nimport epoch229_retained98962939')
    anchor = "cfg['diagnostic_replays'] += repair227.configuration()\n"
    replace(anchor, anchor + "cfg['diagnostic_replays'] += next227.configuration()\n")
    anchor = '    active_private_intervals = set()\n'
    replace(anchor, '''    next_ref = next227.register(plan)
    if next_ref:
        next_release = next227.checked_release()
        assert next_release["previous_fleet"] == retained_release["fleet"]
        fleet_image = Path(publication_handoff.checked_image(next_release["fleet"]))
        cohort += "-22798111185-" + next_ref["sha256"]
''' + anchor)
    replace('or repair227.owns(r, f)]', 'or repair227.owns(r, f) or next227.owns(r, f)]')
    anchor = '            repair_before = repair227.closed_reference()\n'
    replace(anchor, anchor + '            next_before = next227.closed_reference()\n')
    anchor = '                    or (repair_before is None and repair227.await_closed_reference())'
    replace(anchor, anchor + '\n                    or (next_before is None and next227.await_closed_reference())')
    replace(str(CONTROL / 'epoch258_recovery_native_status.py'), str(ADAPTER))
    compile(code, str(CYCLE), 'exec')
    return code.encode()


def run_native_binding(previous, version):
    import epoch227_repair_cadence as repair
    import epoch258_recovery_native_status as status

    checked_release()
    original = repair.owns
    try:
        repair.owns = lambda row, fleet: original(row, fleet) or owns(row, fleet)
        status.run_native_binding(previous, version)
    finally:
        repair.owns = original


if __name__ == '__main__':
    assert __debug__ and len(sys.argv) == 4
    action, previous, output = sys.argv[1:]
    if action == '--run-native-binding':
        run_native_binding(previous, output)
    else:
        assert action == '--cycle'
        value = render(Path(previous).read_bytes())
        with Path(output).open('xb') as stream:
            stream.write(value)
