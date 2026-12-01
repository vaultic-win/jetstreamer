"""Register the guarded 227 hourly replay with the existing Foundation observer."""

import hashlib
from pathlib import Path
import sys


BASE = Path('/var/lib/jetstreamer')
CONTROL = BASE / 'horizon-seven-publication-controller-v222'
STATE = BASE / 'horizon227-checkpoint-98095759-production-v1'
UNIT = 'horizon-qualify-227-v1625-checkpoint-98095759-v1.service'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1')
GUARD = 'horizon-227-checkpoint-98095759-protective-v1'
PREVIOUS = BASE / 'horizon258-retry-fleet-v1/acceptance.json'
PRIOR_CYCLE = CONTROL / 'cycle-epoch258-current-reader-delivery-v2.py'
PRIOR_CYCLE_SHA = '14a073b4a560341596082da6f95c25fbbd7b386253717b6ac96c5be093fa3706'
CYCLE = CONTROL / 'cycle-epoch227-98095759-checkpoint-v1.py'
RELEASE = BASE / 'horizon227-checkpoint-98095759-fleet-v1/acceptance.json'


def launch():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

    path = STATE / 'launch.json'
    if not path.is_file():
        return None, None
    reference = sealed(path)
    value = bound(reference)
    assert value['schema'] == 'foundation-epoch227-checkpoint-98095759-launch-v1'
    assert value['unit'] == UNIT and value['epoch'] == 227 and value['run_root'] == str(ROOT)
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
    assert owner['ActiveState'] == 'active' and owner['SubState'] == 'running' and owner['NRestarts'] == '0'
    invocation = row['invocation_id']
    assert owner['InvocationID'] == invocation and int(owner['MainPID']) == row['main_pid']
    assert owner['ControlGroup'] == f'/system.slice/{UNIT}'
    assert (Path('/proc') / owner['MainPID'] / 'exe').samefile(row['executable']['path'])
    return [dict(range='227-227', controller_unit=UNIT, producer_unit=UNIT,
                 expected_controller_invocation_id=invocation, expected_producer_invocation_id=invocation,
                 scratch_path=str(ROOT), worker_executable_basename='historical-worker', append_log=row['append_log'])]


def register(plan):
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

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
    for reference in (reference, row['roster'], row['active_guard']):
        if reference not in gate['evidence']:
            gate['evidence'].append(reference)
    terminal = STATE / 'terminal.json'
    if terminal.is_file():
        terminal_ref = sealed(terminal)
        outcome = bound(terminal_ref)
        assert outcome['launch'] == claim['launch_receipt'] and outcome['invocation_id'] == claim['invocation_id']
        assert outcome['producer_drained'] and outcome['guard_drained'] and not outcome['publication_authorized']
        if terminal_ref not in gate['evidence']:
            gate['evidence'].append(terminal_ref)
        if existing:
            plan['diagnostics'].remove(claim)
        if outcome['terminal_checkpoint_verified']:
            gate['next_action'] = 'Verify the private checkpoint output and bind the next independent interval.'
        else:
            gate['state'] = 'failed-needs-repair'
            gate['next_action'] = 'Review the exact private checkpoint stop and prepare the next qualified attempt.'
        return terminal_ref
    gate['next_action'] = 'Advance and verify the private epoch 227 checkpoint through slot 98,095,759.'
    if not existing:
        plan['diagnostics'].append(claim)
    return claim['launch_receipt']


def classify_replay_owners(code):
    previous = '    ordinary = [r for r in ordinary if r.get("producer", {}).get("Id") != split227_unit]\n'
    assert code.count(previous) == 1
    return code.replace(previous, previous + '''    checkpoint_replays = [r for r in ordinary if r.get("producer", {}).get("Id") == checkpoint227.UNIT]
    assert len(checkpoint_replays) <= 1
    assert all(r["epoch"] == 227 and r["phase"] == "diagnostic-qualification"
               and r["bounds"] == [98063465, 98095759] and r["ordinary_replay_claim"] is False
               for r in checkpoint_replays)
    ordinary = [r for r in ordinary if r not in checkpoint_replays]
''')


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

    row = bound(sealed(RELEASE))
    assert row['schema'] == 'foundation-epoch227-98095759-fleet-release-v1'
    assert row['previous_release'] == sealed(PREVIOUS)
    assert row['previous_cycle'] == sealed(PRIOR_CYCLE, PRIOR_CYCLE_SHA)
    assert row['cycle'] == sealed(CYCLE) and row['adapter'] == sealed(Path(__file__))
    assert not row['admission_authorized'] and not row['publication_authorized']
    return row


def render(raw):
    assert hashlib.sha256(raw).hexdigest() == PRIOR_CYCLE_SHA
    code = raw.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    replace('import epoch258_retry_cadence as retry258\nretry258.checked_release()\n',
            'import epoch258_retry_cadence as retry258\nretry258.checked_release()\n'
            'import epoch227_checkpoint_cadence as checkpoint227\n'
            'checkpoint227.checked_release()\n')
    replace('cfg[\'diagnostic_replays\'] += fourth229.configuration()\n',
            'cfg[\'diagnostic_replays\'] += fourth229.configuration()\n'
            'cfg[\'diagnostic_replays\'] += checkpoint227.configuration()\n')
    replace('    fourth_closed = fourth229.register(plan)\n',
            '    checkpoint_release = checkpoint227.checked_release()\n'
            '    assert checkpoint_release["previous_fleet"] == retry_release["fleet"]\n'
            '    fleet_image = Path(publication_handoff.checked_image(checkpoint_release["fleet"]))\n'
            '    checkpoint_ref = checkpoint227.register(plan)\n'
            '    fourth_closed = fourth229.register(plan)\n')
    replace("    binding=record(out/f'seven-owner-plan-{cohort}.json',plan)\n",
            '    if checkpoint_ref:\n'
            '        cohort += "-22798095759-" + checkpoint_ref["sha256"]\n'
            '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
            "    binding=record(out/f'seven-owner-plan-{cohort}.json',plan)\n")
    code = classify_replay_owners(code)
    compile(code, str(CYCLE), 'exec')
    return code.encode()


if __name__ == '__main__':
    assert __debug__ and len(sys.argv) == 3
    source, destination = map(Path, sys.argv[1:])
    rendered = render(source.read_bytes())
    with destination.open('xb') as stream:
        stream.write(rendered)
