"""Handoff the existing clock and every incumbent assignment, including the closed 169 held gate."""
from pathlib import Path
from evidence import BASE,bound,checked,need
from transition import clock
import transition_v87 as prior
import checkpoint169_73265924_retry_route as route
import closed169_gate as gate

OWNER = None
PACKAGE = None
READY = None
CLOSURE = None
V87_SHA=OWNER['sha256']
V87_SEAL=PACKAGE['sha256']
assembly=prior.assembly


def native_assignments(fleet):
    live,closed=prior.native_assignments(fleet)
    row=route.live.current(fleet)
    need(gate.UNIT not in live and closed[gate.UNIT]==gate.IID and row['phase']=='terminal'
         and route.unreleased(row)==CLOSURE and row['held_owner']==gate.HELD and row['producer_invocation_id']==gate.IID,
         'unregistered 169 held-gate terminal')
    return live,closed


def ready(api,head,seal):
    latest=max(BASE.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns)
    old=Path(PACKAGE['path']).parent
    current=api['CURRENT'].parent
    active=checked(OWNER)
    inherited=checked(READY)
    need(head==bound(latest) and active['ready']==READY and inherited['package']==PACKAGE
         and active['new']['program']==str(old/'status_cycle.py') and inherited['fifth162_retry_interface']
         and inherited['third143_guard_retry'] and inherited['adjacent_hourly170_interface']
         and inherited['publication168'] and all(inherited[k]==v for k,v in route.ready_fields(old).items()),
         'different previous writer, protected assignments, or fleet')
    fleet=checked(head)
    live,closed=native_assignments(fleet)
    cfg,timer=fleet['sole_next_observer'],fleet['sole_next_timer']
    sample=clock(api,fleet,api['sealed'](cfg),timer,cfg)
    copies={k:bound(current/Path(v['path']).name) for k,v in inherited.items() if k!='package' and isinstance(v,dict)
            and 'path' in v and Path(v['path']).parent==old}
    return inherited|copies|route.ready_fields(current)|dict(package=seal,old_owner=OWNER,fleet=head,config=cfg,timer=timer,
            completed_sample=sample,protected_private_assignments=live,terminal_private_invocations=closed,
            epoch167_assembly_owner=assembly.owner_binding(),closed169_retry=CLOSURE,closed169_retry_reader=bound(current/'closed169_gate.py'))


def validate(api,proposed,seal):
    fresh=ready(api,proposed['fleet'],seal)
    need(fresh==proposed or proposed['completed_sample'] is None and fresh['completed_sample'] is not None
         and dict(fresh,completed_sample=None)==proposed,'changed observer or protected 169 terminal')
