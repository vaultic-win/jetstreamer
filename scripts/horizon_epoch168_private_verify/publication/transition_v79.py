"""Carry the V78 roster and its sole observer into the admitted 168 publication."""
from pathlib import Path

from evidence import BASE, bound, checked, need
from transition import clock
import publication168
import transition_v78 as prior

V78_SHA = '2913e5b37d8fd11f5cda48ea27b88e33789dc3a11987a06357f2f00c1ea863c1'
V78_SEAL = '943df6a853da0092d1cb421680712a730671f7fc633ef136fdf0e2530496d140'
V78_READY = 'ccef4cbaae5e3d49a6175bedbb17d0f6e73e724b14d54edce1c5385295b1ae9f'
assembly = prior.assembly
native_assignments = prior.native_assignments


def ready(api, head, seal):
    root = api['ROOT']
    old = root / api['failed166_package'](78)
    owner = dict(path=str(root / 'FAILED166_CADENCE_V78_ACTIVE.json'), sha256=V78_SHA)
    previous = checked(owner)
    inherited = checked(previous['ready'])
    latest = max(BASE.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'), key=lambda p: p.stat().st_mtime_ns)
    need(head == bound(latest) and previous['new']['program'] == str(old / 'status_cycle.py')
         and previous['ready']['sha256'] == V78_READY
         and inherited['package'] == dict(path=str(old / 'deployment-seal-receipt.json'), sha256=V78_SEAL),
         'different incumbent status writer, fleet or enrollment')
    fleet = checked(head)
    active, closed = native_assignments(fleet)
    config, timer = fleet['sole_next_observer'], fleet['sole_next_timer']
    sample = clock(api, fleet, api['sealed'](config), timer, config)
    current = api['CURRENT'].parent
    copies = {k: bound(current / Path(v['path']).name) for k, v in inherited.items()
              if k != 'package' and isinstance(v, dict) and 'path' in v and Path(v['path']).parent == old}
    return inherited | copies | dict(package=seal, old_owner=owner, fleet=head, config=config, timer=timer,
        completed_sample=sample, protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), publication168=publication168.registration(),
        publication168_reader=bound(current / 'publication168.py'))


def validate(api, proposed, seal):
    fresh = ready(api, proposed['fleet'], seal)
    need(fresh == proposed or proposed['completed_sample'] is None and fresh['completed_sample'] is not None
         and dict(fresh, completed_sample=None) == proposed, 'observer or protected roster changed during handoff')
