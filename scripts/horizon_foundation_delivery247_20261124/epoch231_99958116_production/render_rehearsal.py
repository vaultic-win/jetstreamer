"""Inert rehearsal assembly for the current root controller; no host actions.

Admission, identity and current fit bindings must come from the independent
controller. This renderer neither creates nor substitutes any of that evidence.
"""
from pathlib import Path
import re,runpy
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'));N=runpy.run_path(str(HERE/'namespace.py'))
R=runpy.run_path(str(HERE/'rehearsal.py'));need=C['need']


def render(profile,node,admission_ref,admission,node_plan_ref,node_plan,bindings,actor,helper,boot,mount_ns,network_ns,view,source):
    need(admission_ref['path']==str(C['REHEARSAL']/'admitted/admission.json')
         and node_plan_ref['path']==str(C['REHEARSAL']/'admitted/node_plan.json'), 'new admitted receipt paths only')
    for ref in (admission_ref,node_plan_ref,actor,helper):
        need(set(ref)=={'path','sha256'} and re.fullmatch('[0-9a-f]{64}',ref['sha256']), 'closed references')
    need(helper['sha256']==C['MOUNT_HELPER_SHA'], 'exact qualified private remount helper')
    need(node_plan['admission']==admission_ref and node_plan['worker']==profile['worker'], 'unexecuted bound node plan')
    need(admission['boot_id']==boot and admission['native_census'] and admission['full_roster_fit']
         and admission['accepted_observation'] and admission['native_release'] and admission['source_containment'],
         'actual external fit/source/report bindings, no synthetic authority')
    for key in ('native_census','full_roster_fit','accepted_observation','native_release','source_containment'):
        ref=admission[key];need(set(ref)=={'path','sha256'} and re.fullmatch('[0-9a-f]{64}',ref['sha256']), 'bound '+key)
    need(re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',boot), 'actual boot ID')
    for ns in (mount_ns,network_ns):need(set(ns)=={'device','inode'} and all(type(v) is int and v>0 for v in ns.values()), 'captured namespace identity')
    need([r['path'] for r in bindings]==[admission_ref['path'],node_plan_ref['path']], 'metadata view order')
    properties=N['properties'](profile,node,bindings,C['REHEARSAL'])
    properties.update(RuntimeMaxSec='90',TimeoutStartSec='60',TimeoutStopSec='20',RemainAfterExit='yes',
                      SuccessExitStatus='2',LimitFSIZE=str(4<<20),LimitCORE='0')
    s=dict(schema='foundation-231-99958116-startup-rehearsal-v1',unit=C['REHEARSAL_UNIT'],guard_unit=C['REHEARSAL_GUARD'],
           parent_view=R['PARENT_VIEW'],rejection_source=R['REJECTION_SOURCE'],production_profile=C['PROFILE'],
           production_namespace_qualification=None,node_exec_binding=node,actor=actor,mount_helper=helper,
           admission=admission_ref,node_plan=node_plan_ref,profile=dict(run_root=str(C['ROOT']),file_bindings=profile['readonly_bindings']+bindings),
           guarded_profile=profile['lifecycle'],argv=[profile['node']['path'],R['PROBE']],properties=properties,
           environment=profile['environment'],boot_id=boot,host_mount_namespace=mount_ns,host_network_namespace=network_ns,
           replay_admitted=False,publication_authorized=False)
    R['authority'](s,admission,view,source,profile)
    return s
