"""Pure production receipt builders. A separate launcher must prove the complete current fit."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
N=runpy.run_path(str(HERE/'namespace.py'))
S=runpy.run_path(str(HERE/'startup.py'))
ROOT,STATE=C['ROOT'],C['STATE']


def admission(p,accepted_ref,preflight_ref,release_ref,census_ref,native_ref,observation,remote,source,fit,floor,seconds):
    C['profile'](p)
    C['exact'](accepted_ref,C['REHEARSAL']/'accepted-actor.json')
    C['exact'](preflight_ref,STATE/'preflight.json')
    inputs=p['node_plan_inputs']
    assert remote['epoch']==231 and remote['state']=='missing'
    assert all(Path(r['path']).is_absolute() and C['exact'](r,Path(r['path'])) for r in
               (release_ref,census_ref,native_ref,observation,source,fit))
    assert type(seconds) is int and seconds>0 and type(floor) is int and floor>0
    return dict(schema=C['ADJACENT'],epochs=[231],first_slot=C['FIRST'],last_slot=C['LAST'],
        producer_unit=C['UNIT'],guard_unit=C['GUARD_UNIT'],run_root=str(ROOT),node_sha256=C['NODE_SHA'],
        worker_sha256=C['WORKER_SHA'],minimum_free_bytes=floor,hourly_source_sha256=inputs['hourly_source']['sha256'],
        scratch_mount_bytes=96<<30,snapshot_sha256=inputs['snapshot']['sha256'],
        index_projection_sha256=inputs['index_projection']['sha256'],predecessor_terminal=inputs['predecessor_terminal'],
        predecessor_verification=inputs['predecessor_verification'],profile=C['PROFILE'],preflight=preflight_ref,
        roster=census_ref,native_census=census_ref,native_release=native_ref,accepted_observation=observation,
        remote_inventory=remote,production_namespace_qualification=accepted_ref,parent_view=C['VIEW_VERIFIED'],
        previous_actor=C['ORIGINAL_ACCEPTED'],source_containment=source,full_roster_fit=fit,dispatch_release=release_ref,
        boot_id=C['BOOT'],recorded_unix_seconds=seconds,complete_fleet_and_century_floor_bound=True,
        actual_guard_and_owner_qualified=True,admitted=True,replay_admitted=True,publication_authorized=False)


def startup(p,accepted,admitted,ref,node_ref,bindings,mount_ns,net_ns):
    C['exact'](ref,STATE/'admitted/admission.json')
    C['exact'](node_ref,STATE/'admitted/node_plan.json')
    assert admitted['production_namespace_qualification']==C['ref'](C['REHEARSAL']/'accepted-actor.json',
                                                                    C['sha'](C['encode'](accepted)))
    actor=accepted['actor']
    node=N['node_view'](p,accepted['node_exec_binding'])
    C['accepted']('actor-rehearsal',accepted,C['PROFILE'],node,actor)
    assert accepted['guarded_profile']==p['lifecycle'] and accepted['previous_actor']==C['ORIGINAL_ACCEPTED']
    assert accepted['parent_view']==C['VIEW_VERIFIED']
    assert set(accepted['production_sources'])==set(C['ACTOR_FILES'])
    assert actor==C['ref'](C['ACTORS']/'startup.py',accepted['production_sources']['startup.py'])
    assert accepted['production_sources']['mount_namespace.py']==C['MOUNT_SHA']
    argv=[p['node']['path'],'231',str(ROOT/'ledger'),'--verify','--checkpoint-continuation-plan='+node_ref['path'],
          '--checkpoint-continuation-plan-sha256='+node_ref['sha256']]
    return dict(schema='foundation-231-99958116-production-startup-retry-v3',phase='production',unit=C['UNIT'],
        guard_unit=C['GUARD_UNIT'],production_profile=C['PROFILE'],previous_actor=C['ORIGINAL_ACCEPTED'],
        production_namespace_qualification=admitted['production_namespace_qualification'],parent_view=C['VIEW_VERIFIED'],
        rejection_source=None,production_sources=accepted['production_sources'],node_exec_binding=node,actor=actor,
        mount_helper=C['ref'](C['ACTORS']/'mount_namespace.py',C['MOUNT_SHA']),admission=ref,node_plan=node_ref,
        profile=dict(run_root=str(ROOT),file_bindings=p['readonly_bindings']+bindings),guarded_profile=p['lifecycle'],
        argv=argv,properties=N['properties'](p,node,bindings),environment=p['environment'],boot_id=C['BOOT'],
        host_mount_namespace=mount_ns,host_network_namespace=net_ns,publication_authorized=False,replay_admitted=True)
