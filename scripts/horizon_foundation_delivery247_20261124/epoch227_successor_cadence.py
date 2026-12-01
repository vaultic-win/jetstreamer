"""Enroll the retained-bootstrap epoch 227 successor on the current cadence."""

import hashlib
import json
import os
from pathlib import Path
import sys
import time


BASE = Path('/var/lib/jetstreamer')
CONTROL = BASE / 'horizon-seven-publication-controller-v222'
STATE = BASE / 'horizon227-checkpoint-98103492-production-v1'
UNIT = 'horizon-qualify-227-v1625-checkpoint-98103492-v1.service'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-v1')
BOUNDS = [98_063_465, 98_103_492]
PREVIOUS = BASE / 'horizon229-98947168-scratch96-fleet-v1/acceptance.json'
PREVIOUS_CYCLE = CONTROL / 'cycle-epoch229-98947168-scratch96-v1.py'
PREVIOUS_CYCLE_SHA = '319fa037fd39841cf2edf90a77348e28bf2b5eb9c028e690ea01b87926c22228'
CYCLE = CONTROL / 'cycle-epoch227-98103492-checkpoint-v1.py'
RELEASE = BASE / 'horizon227-checkpoint-98103492-fleet-v1/acceptance.json'


def launch():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

    path = STATE / 'launch.json'
    if not path.is_file():
        return None, None
    reference = sealed(path)
    value = bound(reference)
    assert value['schema'] == 'foundation-epoch227-checkpoint-98103492-launch-v1'
    assert (value['unit'], value['epoch'], value['run_root']) == (UNIT, 227, str(ROOT))
    assert value['publication_authorized'] is False
    return reference, value


def configuration():
    from ordinary249.delivery248 import props

    _, row = launch()
    if row is None:
        return []
    owner = props(UNIT, ['ActiveState', 'SubState', 'InvocationID', 'MainPID', 'ControlGroup', 'NRestarts'])
    if owner['ActiveState'] in ('inactive', 'failed', 'deactivating'):
        return []
    invocation = row['invocation_id']
    assert owner['ActiveState'] == 'active' and owner['SubState'] == 'running' and owner['NRestarts'] == '0'
    assert owner['InvocationID'] == invocation and int(owner['MainPID']) == row['main_pid']
    assert owner['ControlGroup'] == f'/system.slice/{UNIT}'
    assert (Path('/proc') / owner['MainPID'] / 'exe').samefile(row['executable']['path'])
    return [dict(range='227-227', controller_unit=UNIT, producer_unit=UNIT,
                 expected_controller_invocation_id=invocation, expected_producer_invocation_id=invocation,
                 scratch_path=str(ROOT), worker_executable_basename='historical-worker', append_log=row['append_log'])]


def closed_reference():
    from epoch258_retry_cadence import sealed

    path = STATE / 'terminal.json'
    return sealed(path) if path.is_file() else None


def await_closed_reference():
    from ordinary249.delivery248 import props

    _, row = launch()
    if row is None or props(UNIT, ['ActiveState'])['ActiveState'] == 'active':
        return None
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if reference := closed_reference():
            return reference
        time.sleep(0.25)
    return None


def register(plan):
    from ordinary249.delivery248 import bound, props

    reference, row = launch()
    if row is None:
        return None
    claim = dict(epoch=227, unit=UNIT, invocation_id=row['invocation_id'],
                 scratch_path=str(ROOT), launch_receipt=reference)
    existing = [item for item in plan['diagnostics'] if item['unit'] == UNIT]
    assert not existing or existing == [claim]
    if UNIT not in plan['tracked_units']:
        plan['tracked_units'].append(UNIT)
    gate = plan['gates']['227']
    for evidence in (reference, row['roster'], row['active_guard']):
        if evidence not in gate['evidence']:
            gate['evidence'].append(evidence)
    if terminal_ref := closed_reference():
        outcome = bound(terminal_ref)
        assert outcome['launch'] == reference and outcome['invocation_id'] == claim['invocation_id']
        assert outcome['producer_drained'] and outcome['guard_drained'] and not outcome['publication_authorized']
        if terminal_ref not in gate['evidence']:
            gate['evidence'].append(terminal_ref)
        if existing:
            plan['diagnostics'].remove(claim)
        if outcome['terminal_checkpoint_verified']:
            gate['next_action'] = 'Verify the successor and compare all 31,760 overlapping slot positions.'
        else:
            gate['state'] = 'failed-needs-repair'
            gate['next_action'] = 'Review the exact epoch 227 successor stop before another attempt.'
        return terminal_ref
    gate['next_action'] = 'Advance the guarded epoch 227 checkpoint through slot 98,103,492.'
    if not existing:
        for item in plan['diagnostics']:
            if item['epoch'] == 227:
                assert props(item['unit'], ['ActiveState'])['ActiveState'] in ('inactive', 'failed')
        plan['diagnostics'].append(claim)
    return reference


def owns(row, fleet):
    if row.get('producer', {}).get('Id') != UNIT:
        return False
    assert row['epoch'] == 227 and row['phase'] == 'diagnostic-qualification'
    assert row['bounds'] == BOUNDS and row['ordinary_replay_claim'] is False
    assert row['producer'] == fleet['unit_census'][UNIT]
    claim, = [item for item in fleet['diagnostics'] if item['unit']['Id'] == UNIT]
    assert claim['live'] is True and claim['launch_invocation_id'] == row['producer']['InvocationID']
    assert claim['launch_receipt_sha256'] == row['launch_receipt_sha256']
    return True


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch229_boundary_cadence as boundary

    previous = boundary.checked_release()
    row = bound(sealed(RELEASE))
    assert row['schema'] == 'foundation-epoch227-98103492-fleet-release-v1'
    assert row['previous_release'] == sealed(PREVIOUS) and row['previous_fleet'] == previous['fleet']
    assert row['previous_cycle'] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA) == previous['cycle']
    assert row['cycle'] == sealed(CYCLE) and row['adapter'] == sealed(Path(__file__))
    assert row['admission_authorized'] is False and row['publication_authorized'] is False
    return row


def render(raw):
    assert hashlib.sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    code = raw.decode()

    def replace(before, after):
        nonlocal code
        assert code.count(before) == 1, before
        code = code.replace(before, after)

    anchor = 'boundary229.checked_release()\nimport epoch258_delivery_cadence'
    replace(anchor, 'boundary229.checked_release()\nimport epoch227_successor_cadence as successor227\nsuccessor227.checked_release()\nimport epoch258_delivery_cadence')
    anchor = "cfg['diagnostic_replays'] += sixth229.configuration()\n"
    replace(anchor, anchor + "cfg['diagnostic_replays'] += successor227.configuration()\n")
    anchor = '    active_private_intervals = set()\n'
    replace(anchor, '''    successor_release = successor227.checked_release()
    assert publication_handoff.checked_image(successor_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(successor_release["fleet"]))
    successor_ref = successor227.register(plan)
    if successor_ref:
        cohort += "-22798103492-" + successor_ref["sha256"]
''' + anchor)
    anchor = '    ordinary = [r for r in ordinary if r not in checkpoint_replays]\n'
    replace(anchor, '''    successor_replays = [r for r in ordinary if successor227.owns(r, f)]
    assert len(checkpoint_replays + successor_replays) <= 1
    ordinary = [r for r in ordinary if r not in checkpoint_replays + successor_replays]
''')
    anchor = '            sixth_before = sixth229.closed_reference()\n'
    replace(anchor, anchor + '            successor_before = successor227.closed_reference()\n')
    anchor = '                    or (sixth_before is None and sixth229.await_closed_reference())'
    replace(anchor, anchor + '\n                    or (successor_before is None and successor227.await_closed_reference())')
    replace('    cmd = [sys.executable, "-B", boundary229.__file__,',
            '    cmd = [sys.executable, "-B", successor227.__file__,')
    compile(code, str(CYCLE), 'exec')
    return code.encode()


def run_native_binding(previous, version):
    import epoch227_checkpoint_status as prior
    import epoch229_boundary_cadence as boundary

    checked_release()
    original = prior.owns
    try:
        prior.owns = lambda row, fleet: original(row, fleet) or owns(row, fleet)
        boundary.run_native_binding(previous, version)
    finally:
        prior.owns = original


if __name__ == '__main__':
    assert __debug__ and len(sys.argv) == 4
    command, previous, destination = sys.argv[1:]
    if command == '--run-native-binding':
        assert os.geteuid() == 0
        run_native_binding(previous, destination)
    else:
        assert command == '--cycle'
        with Path(destination).open('xb') as stream:
            stream.write(render(Path(previous).read_bytes()))
            stream.flush()
            os.fsync(stream.fileno())
