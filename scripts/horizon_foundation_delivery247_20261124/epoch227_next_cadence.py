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
NEXT = 98_111_185
FOLLOWING = 98_118_328
FOLLOWING_CYCLE = CONTROL / 'cycle-epoch227-98118328-v1.py'
FOLLOWING_ADAPTER = CONTROL / 'epoch227_following_cadence_v1.py'
FOLLOWING_PREVIOUS = CONTROL / 'cycle-epoch271-ordinary-delivery-v2.py'
FOLLOWING_PREVIOUS_SHA = 'dfd0b0ce40a707a11ade815b136bc43dbcfd64a3f7c05bc61e77a7c67837765c'
FOLLOWING_RELEASE = BASE / 'horizon227-checkpoint-98118328-cadence-v1/acceptance.json'


def route(end):
    if end == NEXT:
        return STATE, UNIT, ROOT
    assert end == FOLLOWING
    return (BASE / f'horizon227-checkpoint-{end}-production-v1',
            f'horizon-qualify-227-v1625-checkpoint-{end}-v1.service',
            f'/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{end}-v1')


def reference(name, end=NEXT):
    from epoch258_retry_cadence import sealed

    path = route(end)[0] / name
    return sealed(path) if path.is_file() else None


def launch(end=NEXT):
    from ordinary249.delivery248 import bound

    _, unit, root = route(end)
    binding = reference('launch.json', end)
    if binding is None:
        return None, None
    row = bound(binding)
    assert row['schema'] == f'foundation-epoch227-checkpoint-{end}-launch-v1'
    assert (row['unit'], row['epoch'], row['run_root']) == (unit, 227, root)
    assert row['publication_authorized'] is False
    return binding, row


def configuration(end=NEXT):
    from ordinary249.delivery248 import props

    _, unit, root = route(end)
    _, row = launch(end)
    if row is None:
        return []
    owner = props(unit, ['ActiveState', 'SubState', 'InvocationID', 'MainPID', 'ControlGroup', 'NRestarts'])
    if owner['ActiveState'] in ('inactive', 'failed', 'deactivating'):
        return []
    assert owner == {'ActiveState':'active', 'SubState':'running', 'InvocationID':row['invocation_id'],
                     'MainPID':str(row['main_pid']), 'ControlGroup':f'/system.slice/{unit}', 'NRestarts':'0'}
    assert (Path('/proc') / owner['MainPID'] / 'exe').samefile(row['executable']['path'])
    return [dict(range='227-227', controller_unit=unit, producer_unit=unit,
                 expected_controller_invocation_id=row['invocation_id'],
                 expected_producer_invocation_id=row['invocation_id'],
                 scratch_path=root, worker_executable_basename='historical-worker', append_log=row['append_log'])]


def closed_reference(end=NEXT):
    return reference('terminal.json', end)


def await_closed_reference(end=NEXT):
    from ordinary249.delivery248 import props

    _, unit, _ = route(end)
    _, row = launch(end)
    if row is None or props(unit, ['ActiveState'])['ActiveState'] == 'active':
        return None
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if terminal := closed_reference(end):
            return terminal
        time.sleep(0.25)
    return None


def register(plan, end=NEXT):
    from ordinary249.delivery248 import bound, props

    _, unit, root = route(end)
    binding, row = launch(end)
    if row is None:
        return None
    claim = dict(epoch=227, unit=unit, invocation_id=row['invocation_id'],
                 scratch_path=root, launch_receipt=binding)
    existing = [item for item in plan['diagnostics'] if item['unit'] == unit]
    assert not existing or existing == [claim]
    if unit not in plan['tracked_units']:
        plan['tracked_units'].append(unit)
    gate = plan['gates']['227']
    for evidence in (binding, row['roster'], row['active_guard']):
        if evidence not in gate['evidence']:
            gate['evidence'].append(evidence)
    if terminal := closed_reference(end):
        outcome = bound(terminal)
        assert outcome['launch'] == binding and outcome['invocation_id'] == claim['invocation_id']
        assert outcome['producer_drained'] and outcome['guard_drained'] and not outcome['publication_authorized']
        if terminal not in gate['evidence']:
            gate['evidence'].append(terminal)
        if existing:
            plan['diagnostics'].remove(claim)
        if outcome['terminal_checkpoint_verified']:
            prior_positions = 47_186 if end == FOLLOWING else 39_493
            gate['next_action'] = f'Verify the checkpoint and compare the {prior_positions:,} retained positions.'
        else:
            gate['state'] = 'failed-needs-repair'
            gate['next_action'] = 'Review the guarded stop at the epoch 227 checkpoint.'
        return terminal
    if not existing:
        for previous in plan['diagnostics']:
            if previous['epoch'] == 227:
                assert props(previous['unit'], ['ActiveState'])['ActiveState'] in ('inactive', 'failed')
        plan['diagnostics'].append(claim)
    gate['next_action'] = f'Advance the guarded epoch 227 checkpoint through slot {end:,}.'
    return binding


def owns(row, fleet, end=NEXT):
    _, unit, _ = route(end)
    if row.get('producer', {}).get('Id') != unit:
        return False
    assert row['epoch'] == 227 and row['phase'] == 'diagnostic-qualification'
    assert row['bounds'] == [98_063_465, end] and row['ordinary_replay_claim'] is False
    assert row['producer'] == fleet['unit_census'][unit]
    claim, = [item for item in fleet['diagnostics'] if item['unit']['Id'] == unit]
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


def checked_following_release():
    tools = str(BASE / 'horizon249-delivery-v214-tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

    row = bound(sealed(FOLLOWING_RELEASE))
    assert row['schema'] == 'foundation-epoch227-98118328-cadence-v1'
    assert row['previous_cycle'] == sealed(FOLLOWING_PREVIOUS, FOLLOWING_PREVIOUS_SHA)
    assert row['cycle'] == sealed(FOLLOWING_CYCLE) and row['adapter'] == sealed(FOLLOWING_ADAPTER)
    assert row['fleet'] == sealed(Path(row['fleet']['path']))
    assert row['admission_authorized'] is False and row['publication_authorized'] is False
    return row


def render_following_cycle(raw):
    assert hashlib.sha256(raw).hexdigest() == FOLLOWING_PREVIOUS_SHA
    code = raw.decode()

    def replace(before, after):
        nonlocal code
        assert code.count(before) == 1, before
        code = code.replace(before, after)

    anchor = 'import epoch227_next_cadence as next227\nnext227.checked_release()\n'
    replace(anchor, anchor + f'import {FOLLOWING_ADAPTER.stem} as following227\nfollowing227.checked_following_release()\n')
    anchor = "cfg['diagnostic_replays'] += next227.configuration()\n"
    replace(anchor, anchor + "cfg['diagnostic_replays'] += following227.configuration(following227.FOLLOWING)\n")
    anchor = '    if checkpoint_ref:\n        cohort += "-22798095759-"'
    replace(anchor, '''    following_ref = following227.register(plan, following227.FOLLOWING)
    if following_ref:
        release = following227.checked_following_release()
        assert publication_handoff.checked_image(release["previous_fleet"]) == str(fleet_image)
        fleet_image = Path(publication_handoff.checked_image(release["fleet"]))
        cohort += "-22798118328-" + following_ref["sha256"]
''' + anchor)
    replace('or next227.owns(r, f)]', 'or next227.owns(r, f) or following227.owns(r, f, following227.FOLLOWING)]')
    anchor = '            next_before = next227.closed_reference()\n'
    replace(anchor, anchor + '            following_before = following227.closed_reference(following227.FOLLOWING)\n')
    anchor = '                    or (next_before is None and next227.await_closed_reference())'
    replace(anchor, anchor + '\n                    or (following_before is None and following227.await_closed_reference(following227.FOLLOWING))')
    replace('str(T / "epoch271_delivery_cadence_v2.py"),\n           "--run-native-binding",',
            f'str(T / "{FOLLOWING_ADAPTER.name}"),\n           "--run-native-following",')
    compile(code, str(FOLLOWING_CYCLE), 'exec')
    return code.encode()


def run_following_native_binding(previous, version):
    import epoch227_next_cadence as next227
    import epoch271_delivery_cadence_v2 as predecessor

    checked_following_release()
    original = next227.owns
    try:
        next227.owns = lambda row, fleet: original(row, fleet) or owns(row, fleet, FOLLOWING)
        predecessor.run_native_binding(previous, version)
    finally:
        next227.owns = original


if __name__ == '__main__':
    assert __debug__ and len(sys.argv) == 4
    action, previous, output = sys.argv[1:]
    if action == '--run-native-binding':
        run_native_binding(previous, output)
    elif action == '--run-native-following':
        run_following_native_binding(previous, output)
    else:
        assert action in ('--cycle', '--cycle-following')
        renderer = render_following_cycle if action == '--cycle-following' else render
        value = renderer(Path(previous).read_bytes())
        with Path(output).open('xb') as stream:
            stream.write(value)
