"""Pure production launcher receipts; no host actions on import."""
from pathlib import Path
import runpy,re
HERE=Path(__file__).resolve().parent
PRODUCTION=HERE/'production' if (HERE/'production').is_dir() else HERE.with_name('epoch231_99958116_production')
C=runpy.run_path(str(PRODUCTION/'contract.py'))
N=runpy.run_path(str(PRODUCTION/'namespace.py'))
STATE=C['STATE'];ROOT=C['ROOT'];UNIT=C['UNIT'];GUARD=C['GUARD_UNIT'];WATCHER=C['WATCHER']
OPERATOR=C['V']/'horizon231-99958116-retained-producer-width-dec13-v2'
VERIFY=C['VERIFY'];DISPATCH='foundation-231-99958116-retained-verification-dispatch-v1.service'
COLLECTION='foundation-231-99958116-retained-verification-collect-v1.service'
STARTUP_SCOPE='foundation231-99958116-retained-startup-width-dec13-v2.scope'
KIND='epoch231-private-hourly-checkpoint'
FLAG='--retained231-99958116-quote'
RAM=209916526592;DISK=26038239232
OPERATOR_FILES=('contract.py','controls.py','fit.py','launch.py','lifecycle.py','operator_io.py','preflight.py','token.py','projection.py','projection_v3.py','prepare_deployment.py','seal_release.py','width_contract.py','after_trigger.py')
need=C['need']

def admission(profile,preflight_ref,preflight,release_ref,quote_ref,quote,remote,source_ref,fit_ref,boot,recorded_unix_seconds,producer_control_release):
    floor=quote['capacity']['guard_floor_bytes'];inputs=profile['node_plan_inputs']
    need(type(floor) is int and floor>0 and remote['epoch']==231 and remote['state']=='missing','private missing epoch only')
    need(quote['focused_231_quote']['preflight']==preflight_ref and preflight['profile']==C['PROFILE'],'exact preflight')
    need(quote['capacity']['candidate_total_memory_bytes']==RAM and quote['capacity']['candidate_disk_bytes']==DISK,'complete candidate')
    return dict(schema='jetstreamer-epoch231-adjacent-admission-v1',epochs=[231],first_slot=C['FIRST'],last_slot=C['LAST'],
        producer_unit=UNIT,run_root=str(ROOT),node_sha256=C['NODE_SHA'],worker_sha256=C['WORKER_SHA'],minimum_free_bytes=floor,
        hourly_source_sha256=inputs['hourly_source']['sha256'],scratch_mount_bytes=96<<30,snapshot_sha256=inputs['snapshot']['sha256'],
        index_projection_sha256=inputs['index_projection']['sha256'],predecessor_terminal=inputs['predecessor_terminal'],
        predecessor_verification=inputs['predecessor_verification'],profile=C['PROFILE'],preflight=preflight_ref,roster=quote_ref,
        remote_inventory=remote,production_namespace_qualification=preflight['production_namespace_qualification'],
        source_containment=source_ref,full_roster_fit=fit_ref,dispatch_release=release_ref,producer_control_release=producer_control_release,boot_id=boot,
        recorded_unix_seconds=recorded_unix_seconds,complete_fleet_and_century_floor_bound=True,
        actual_guard_and_owner_qualified=True,admitted=True,publication_authorized=False)

def node_plan(profile,admission_ref,admitted):
    need(admitted['admitted'] is True and admitted['producer_unit']==UNIT and admitted['publication_authorized'] is False,'actual admission')
    return dict(profile['node_plan_inputs'],schema='jetstreamer-private-epoch231-adjacent-plan-v1',producer_unit=UNIT,
        run_root=str(ROOT),node_sha256=C['NODE_SHA'],admission=admission_ref,minimum_free_bytes=admitted['minimum_free_bytes'])

def startup(profile,accepted,actor,helper,admission_ref,admitted,node_ref,bindings,boot,mount_ns,net_ns):
    need(accepted['production_actor_qualified'] is accepted['accepted'] is True and accepted['replay_started'] is False,'real actor acceptance')
    need(accepted['actor']==actor and accepted['profile']==C['PROFILE'] and accepted['guarded_profile']==profile['lifecycle'],'qualified same actor/profile')
    need(actor['path']==str(STATE/'production/startup.py') and helper['sha256']==C['MOUNT_HELPER_SHA'],'canonical images')
    node=accepted['node_exec_binding'];N['node_view'](profile,node)
    props=N['properties'](profile,node,bindings)
    argv=[profile['node']['path'],'231',str(ROOT/'ledger'),'--verify','--checkpoint-continuation-plan='+node_ref['path'],
          '--checkpoint-continuation-plan-sha256='+node_ref['sha256']]
    return dict(schema='foundation-231-99958116-guarded-startup-v1',unit=UNIT,guard_unit=GUARD,
        production_profile=C['PROFILE'],production_namespace_qualification=admitted['production_namespace_qualification'],
        node_exec_binding=node,actor=actor,mount_helper=helper,admission=admission_ref,node_plan=node_ref,
        profile=dict(run_root=str(ROOT),file_bindings=profile['readonly_bindings']+bindings),guarded_profile=profile['lifecycle'],
        argv=argv,properties=props,environment=profile['environment'],boot_id=boot,host_mount_namespace=mount_ns,
        host_network_namespace=net_ns,publication_authorized=False)

def registration(profile,owner,admission_ref,node_ref,guard_ref,active_guard,token_ref,release_fit,scope_ref,bootstrap_ref,release_ref,producer_control_release):
    iid=owner['InvocationID'];pid=int(owner['MainPID'])
    need(re.fullmatch('[0-9a-f]{32}',iid) and pid>1 and owner['Id']==UNIT and owner['ActiveState']=='active','real producer')
    need(owner['AllowedCPUs']=='16-19' and owner['MemoryMax']==str(192<<30) and owner['MemorySwapMax']=='0','producer envelope')
    need(bootstrap_ref['path']==str(STATE/'bootstrap-proof'/(iid+'.json')),'exact startup proof')
    return dict(schema='jetstreamer-historical-performance-launch-receipt-v1',kind=KIND,epoch=231,unit=UNIT,run_root=str(ROOT),
        invocation_id=iid,main_pid=pid,node_path=profile['node']['path'],worker=profile['worker'],profile=C['PROFILE'],
        admission=admission_ref,node_plan=node_ref,guard_plan=guard_ref,active_guard=active_guard,launch_token=token_ref,
        guard_release_fit=release_fit,startup_scope=scope_ref,startup_bootstrap_proof=bootstrap_ref,dispatch_release=release_ref,producer_control_release=producer_control_release,
        evidence=dict(units=[owner]),launched=True,diagnostic_only=True,canonical_epoch_publication_authorized=False,
        remote_mutations=False,r2_mutations=False)


def failure_state(ready,scope_ref,admission_ref,token_ref,node_observed,error,token_release_attempted=False):
    # A failure after token publication may already have started native replay.
    return dict(error=type(error).__name__,message=str(error),ready=ready,scope=scope_ref,admission=admission_ref,
        admission_issued=True,guard_token_publication_confirmed=token_ref is not None,guard_token=token_ref,
        guard_token_release_attempted=bool(token_release_attempted),node_exec_observed=bool(node_observed),
        replay_may_have_started=bool(token_release_attempted or token_ref is not None),
        publication_authorized=False)
