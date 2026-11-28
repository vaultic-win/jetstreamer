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


def native_assignments(fleet):
    active, closed = prior.native_assignments(fleet)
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
