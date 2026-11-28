"""Preserve the writer clock and register the fifth private 162 worker and retained fourth image."""
from pathlib import Path

from evidence import BASE, bound, checked, need
from transition import clock
import transition_v82 as prior
import fifth162_route as route

OWNER = None
PACKAGE = None
READY = None
assembly = prior.assembly


def adjacent_170(fleet, active, closed):
    """Count the guarded 170 if it was released between two cadence samples."""
    receiver=prior.route
    contract=receiver.contract
    scope=receiver.interface()
    gate=receiver.gap
    unit=receiver.UNIT
    if not Path(scope['actor_path']).exists():
        gate.native.idle(unit)
        need(unit not in active and unit not in closed
             and not any(Path(scope[k]).exists() for k in ('release_path','barrier','plan_path','enrollment_path')),
             'unregistered adjacent 170 at the cutover')
        return
    contract.stopped_owner(fleet)
    checkpoint=contract.checkpoint(contract.interface())
    ref,actor=gate.read_actor()
    props=gate.native.props(unit,gate.PROPS)
    release,grant=gate.release(scope,ref,actor,checkpoint)
    iid=actor['producer_invocation_id']
    if props['ActiveState'] in ('inactive','failed'):
        native=gate.terminal(actor)
        need(not gate.CGROUP.exists() and unit not in active and closed.get(unit,iid)==iid
             and native['INVOCATION_ID']==iid,'different adjacent 170 terminal')
        closed[unit]=iid
        return
    processes,worker,phase=gate.live(scope,props,actor,grant is not None)
    need(grant and release and phase in ('bootstrap','worker') and props['InvocationID']==iid
         and str(actor['producer_pid'])==props['MainPID'] and unit not in closed,'adjacent 170 is crossing its guarded release')
    guard,guarded=gate.guard(scope,actor,worker,grant)
    need(guard['plan']==grant['guard_plan'] and not (Path(scope['guard_receipts'])/'stop-intent.json').exists()
         and gate.native.props(unit,gate.PROPS)==props and [gate.process(p[0]) for p in processes]==processes,
         'adjacent 170 changed during the native handoff')
    actual=dict(unit=unit,iid=iid,pid=props['MainPID'],intent=ref)
    need(active.get(unit,actual)==actual,'recorded and native 170 disagree')
    active[unit]=actual


def third_143(fleet, active, closed):
    """Bind a registered 143 attempt made after the last completed fleet."""
    from types import SimpleNamespace
    import ram_retry143 as previous
    import third_hourly143 as third
    profile = third.PROFILE
    held = profile.base / "HELD_OWNER.json"
    if fleet.get(profile.field) is not None or not held.exists():
        return
    actor = checked(bound(held))
    head = checked(actor["booking"])["fleet"]
    need(checked(head) == fleet, "unrecorded third 143 belongs to another fleet")
    context = SimpleNamespace(fleet=fleet, fleet_ref=head, sample_ref=fleet["observer"])
    row = third.census(context, fleet.get(previous.PROFILE.field))
    unit, iid = profile.unit, actor["producer_invocation_id"]
    need(row and row["held_owner"] == bound(held) and row["actor"] == actor
         and unit not in active and unit not in closed, "different unrecorded third 143")
    third.recheck(row, profile)
    if row["phase"] == "terminal":
        need(row["native_terminal"]["invocation_id"] == iid, "third 143 native terminal changed")
        closed[unit] = iid
    else:
        need(row["phase"] in ("held","bootstrap","worker") and row["guard"]
             and row["unit"]["InvocationID"] == iid, "third 143 has lost its native guard")
        active[unit] = dict(unit=unit, iid=iid, pid=row["unit"]["MainPID"], intent=row["held_owner"])


def native_assignments(fleet):
    active, closed = prior.native_assignments(fleet)
    adjacent_170(fleet,active,closed)
    third_143(fleet,active,closed)
    old = route.fourth_terminal(fleet)
    need(closed.get(old['unit']['Id']) == route.IID, 'missing accepted fourth 162')
    row = route.fifth.current(fleet)
    if row:
        unit, iid = row['unit']['Id'], row['producer_invocation_id']
        need(unit == route.UNIT and unit not in active and unit not in closed
             and checked(row['held_owner']) == row['actor'] and row['actor']['producer_invocation_id'] == iid,
             'foreign fifth 162 producer')
        if row['phase'] == 'terminal':
            need(row['terminal'] == route.fifth.native_end(route.fifth.api(),row['actor']), 'different fifth 162 terminal')
            closed[unit] = iid
        else:
            need(row['phase'] in ('bootstrap','worker') and row['release'] and row['guard']
                 and row['unit']['InvocationID'] == iid, 'fifth 162 has not crossed its guard')
            active[unit] = dict(unit=unit,iid=iid,pid=row['unit']['MainPID'],intent=row['held_owner'])
    return active, closed


def ready(api, head, seal):
    latest = max(BASE.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns)
    owner = checked(OWNER)
    inherited = checked(owner['ready'])
    old, current = Path(PACKAGE['path']).parent, api['CURRENT'].parent
    need(head == bound(latest) and owner['ready']['sha256'] == READY and inherited['package'] == PACKAGE
         and owner['new']['program'] == str(old/'status_cycle.py') and inherited['adjacent_hourly170_interface']
         and inherited['third_hourly143_contract'] and inherited['successor169_interface']
         and all(inherited[k] == v for k,v in route.prior.ready_fields(old).items()), 'different shared writer or checkpoint')
    fleet = checked(head)
    active, closed = native_assignments(fleet)
    need(not fleet.get(route.fifth.FIELD) and not route.fifth.current(fleet) and route.UNIT not in active,
         'fifth 162 is already occupied')
    config, timer = fleet['sole_next_observer'],fleet['sole_next_timer']
    sample = clock(api,fleet,api['sealed'](config),timer,config)
    copies = {k:bound(current/Path(v['path']).name) for k,v in inherited.items()
              if k != 'package' and isinstance(v,dict) and 'path' in v and Path(v['path']).parent == old}
    return inherited | copies | route.ready_fields(current) | dict(
        package=seal,old_owner=OWNER,fleet=head,config=config,timer=timer,completed_sample=sample,
        protected_private_assignments=active,terminal_private_invocations=closed,epoch167_assembly_owner=assembly.owner_binding())


def validate(api, proposed, seal):
    fresh = ready(api,proposed['fleet'],seal)
    need(fresh == proposed or proposed['completed_sample'] is None and fresh['completed_sample'] is not None
         and dict(fresh,completed_sample=None) == proposed, 'writer or protected assignments changed')
