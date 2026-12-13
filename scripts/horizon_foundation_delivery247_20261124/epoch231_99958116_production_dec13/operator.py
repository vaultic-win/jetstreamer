"""Exact E231 production receipts for the already qualified adjacent parent."""
from pathlib import Path
import re
import runpy

if not __debug__: raise RuntimeError("assertions required")
HERE=Path(__file__).resolve().parent
CHECKOUT=HERE.name=='epoch231_99958116_production_dec13'
ADJ=HERE.with_name('epoch231_99958116_adjacent_actor_v3') if CHECKOUT else HERE
OLD=HERE.with_name('epoch231_99958116_launcher_v4') if CHECKOUT else HERE
I=runpy.run_path(str(OLD/'operator_io.py'))
T=runpy.run_path(str(ADJ/'production_fields.py'))
C,N,S=(T[key] for key in ('C','N','S'))
V,STATE,ROOT,UNIT,GUARD,WATCHER=(C[key] for key in ('V','STATE','ROOT','UNIT','GUARD_UNIT','WATCHER'))
TIMER=GUARD.removesuffix('.service')+'.timer'
OPERATOR=V/'horizon231-99958116-retained-production-launcher-dec13-v2'
VERIFY=V/'horizon231-99958116-retained-private-verification-dec13-v2'
DISPATCH='foundation-231-99958116-retained-verification-dispatch-dec13-v2.service'
COLLECTION='foundation-231-99958116-retained-verification-collect-dec13-v2.service'
STARTUP_SCOPE='foundation231-99958116-retained-startup-dec13-v2.scope'
FLAG='--retained231-99958116-retry-quote'
KIND='epoch231-private-hourly-checkpoint'
RAM=209916526592
DISK=26038239232
ACCEPTED=C['ref'](C['REHEARSAL']/'accepted-actor.json','3070b24df3896994e3b025f4e2f1d54ce5013264153fe8f16ea4794476431d42')
PREFLIGHT=C['ref'](STATE/'preflight.json','65fb085f2bc9eae936fa420fc0b9d6be322392e548bdc3c151d4de870bc64e2f')
ACTOR=C['ref'](C['ACTORS']/'startup.py','658e0fcb8cc4c7c922b14c4fad3092e11056c47099e1c7fd888615eeea803483')
ACTOR_PATH='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_dec13/verify_private.py'
RELEASE='foundation-231-99958116-retained-dispatch-release-retry-v3'
if not CHECKOUT: assert HERE==OPERATOR


def normalized(owner):
    """Use the exact wire form consumed by validate_diagnostic_launch."""
    assert owner['Id']==UNIT and owner['LoadState']=='loaded'
    assert owner['ActiveState']=='active' and owner['SubState']=='running'
    assert owner['NRestarts']=='0' and owner['Result']=='success'
    assert owner['AllowedCPUs']=='16-19' and owner['MemoryMax']==str(192<<30)
    assert owner['MemorySwapMax']=='0' and owner['ControlGroup']=='/system.slice/'+UNIT
    assert owner['Job']=='' and owner['ControlPID']=='0'
    iid,pid=owner['InvocationID'],int(owner['MainPID'])
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)>0 and pid>1
    return dict(unit=UNIT,invocation_id=iid,main_pid=pid,restarts=0,load_state='loaded',
                active_state='active',sub_state='running',result='success')


def admission(profile,release_ref,release,quote_ref,quote,remote,source_ref,fit_ref,seconds):
    e=release['retained231_99958116']
    assert e['profile']==C['PROFILE'] and e['preflight']==PREFLIGHT and e['production_actor_qualification']==ACCEPTED
    assert release['schema']==RELEASE and not release['admission_issued'] and not release['publication_authorized']
    assert release['boot_id']==C['BOOT'] and quote['focused_231_quote']['preflight']==PREFLIGHT
    assert quote['capacity']['candidate_total_memory_bytes']==RAM and quote['capacity']['candidate_disk_bytes']==DISK
    assert quote['capacity']['fits'] and not quote['admission_issued'] and not quote['publication_authorized']
    floor=quote['capacity']['guard_floor_bytes']
    return T['admission'](profile,ACCEPTED,PREFLIGHT,release_ref,quote_ref,release['native_release'],
                        quote['completion'],remote,source_ref,fit_ref,floor,seconds)


def assemble(profile,release_ref,release,quote_ref,quote,remote,source_ref,fit_ref,seconds,accepted,
             host,network,save=I['save'],read=I['read'],identity=I['identity']):
    assert C['sha'](C['encode'](accepted))==ACCEPTED['sha256'] and accepted['actor']==ACTOR
    a=admission(profile,release_ref,release,quote_ref,quote,remote,source_ref,fit_ref,seconds)
    ref=save(STATE/'admitted/admission.json',a)
    node=C['node_plan'](profile,ref,a['minimum_free_bytes'])
    C['adjacent'](profile,ref,a,node,seconds)
    node_ref=save(STATE/'admitted/node_plan.json',node)
    bindings=[dict(kind='metadata',destination=r['path'],**r,**identity(r['path'])) for r in (ref,node_ref)]
    scope=T['startup'](profile,accepted,a,ref,node_ref,bindings,host,network)
    assert S['authorize']('production',scope,profile,read,seconds)==a
    scope_ref=save(STATE/'admitted/startup.json',scope)
    assert read(scope_ref)==scope
    return a,ref,node_ref,scope,scope_ref


def guard_token(scope,ready,plan,body,sample_ref,sample,completed,timer,readable,copy,now):
    iid,pid=ready['invocation_id'],ready['pid']
    assert ready['unit']==UNIT and completed['InvocationID']==sample['guard_invocation_id']
    assert timer['Id']==TIMER and timer['Unit']==GUARD
    deadline=timer['next_elapse_monotonic_usec']
    assert 1_500_000<=deadline-timer['observed_monotonic_usec']<=3_100_000
    assert timer['observed_monotonic_usec']<=now<deadline
    assert plan==C['ref'](STATE/'guard-plan.json',C['sha'](C['encode'](body)))
    assert sample_ref==C['ref'](STATE/'guard'/('sample-'+sample['guard_invocation_id']+'.json'),readable['sha256'])
    assert copy['sha256']==plan['sha256']
    token=dict(schema='foundation-231-99958116-first-guard-token-v2',epoch=231,unit=UNIT,invocation_id=iid,
               admission=scope['admission'],completed_guard=completed,guard_timer=timer,guard_plan=plan,
               guard_timer_invocation=timer['InvocationID'],guard_sample_readable=readable,
               guard_plan_readable=copy,next_guard_monotonic_usec=deadline,publication_authorized=False)
    S['guard_token']('production',token,sample,body,scope,iid,pid,now)
    return token


def registration(profile,owner,ticks,admission_ref,node_ref,guard_ref,active_guard,
                 token_ref,release_fit,scope_ref,bootstrap_ref,release_ref):
    normalized_owner=normalized(owner)
    iid,pid=normalized_owner['invocation_id'],normalized_owner['main_pid']
    assert type(ticks) is int and ticks>0
    assert profile['node']==C['NODE'] and profile['worker']['sha256']==C['WORKER_SHA']
    assert profile['worker']==profile['node_plan_inputs']['worker']
    assert profile['worker']['path']==str(C['NEGATIVE']/'images'/'jetstreamer-historical-worker-v1-6-20')
    for ref,name in ((admission_ref,'admitted/admission.json'),(node_ref,'admitted/node_plan.json'),
                     (guard_ref,'guard-plan.json'),(release_fit,'guard-release-fit.json'),
                     (token_ref,f'tokens/{iid}/guard-admission.json'),(scope_ref,'admitted/startup.json'),
                     (bootstrap_ref,'bootstrap-proof/'+iid+'.json')):
        C['exact'](ref,STATE/name)
    assert Path(active_guard['path']).parent==STATE/'guard'
    assert re.fullmatch('sample-[a-f0-9]{32}[.]json',Path(active_guard['path']).name)
    return dict(schema='jetstreamer-historical-performance-launch-receipt-v1',kind=KIND,epoch=231,
        unit=UNIT,run_root=str(ROOT),invocation_id=iid,main_pid=pid,process_start_ticks=ticks,
        node_path=profile['node']['path'],worker=profile['worker'],profile=C['PROFILE'],owner=owner,
        admission=admission_ref,node_plan=node_ref,guard_plan=guard_ref,active_guard=active_guard,launch_token=token_ref,
        guard_release_fit=release_fit,startup_scope=scope_ref,startup_bootstrap_proof=bootstrap_ref,
        dispatch_release=release_ref,evidence=dict(units=[normalized_owner]),launched=True,diagnostic_only=True,
        canonical_epoch_publication_authorized=False,remote_mutations=False,r2_mutations=False)


def failure_state(ready,scope_ref,admission_ref,token_ref,node_observed,error,token_attempted):
    return dict(error=type(error).__name__,message=str(error),ready=ready,scope=scope_ref,
        admission=admission_ref,admission_issued=True,guard_token_publication_confirmed=token_ref is not None,
        guard_token=token_ref,guard_token_release_attempted=token_attempted,node_exec_observed=node_observed,
        replay_may_have_started=bool(token_attempted or token_ref is not None),publication_authorized=False)


PREFIX='scripts/horizon_foundation_delivery247_20261124/'
PACKAGE=PREFIX+'epoch231_99958116_production_dec13/'
ENROLLMENT=PREFIX+'epoch231_99958116_enrollment_dec13/'
PRIOR=PREFIX+'epoch231_99958116_launcher_v4/'
ADJACENT=PREFIX+'epoch231_99958116_adjacent_actor_v3/'
GATE_DIR=PREFIX+'epoch229_99001853_postincident_enrollment_v5/'
ACTOR_ALIAS=ENROLLMENT+'verify_private_after231_retained229_v5_dec13.py'
ORIGINAL_ACTOR_SHA='b58af55bd1a23e9e59a3af3cb26de4ad4dd2b19b4f96b982cff87405e473b5cc'
JOINT_ACTOR_SHA='98ab2ca20df374ff24151e7fc8a39dac14f9cfa927878c448440dc633d201989'
MEMBERS={
    **{n:PACKAGE+n for n in ('operator.py','launch.py','lifecycle.py','fit.py','controls.py','prepare_deployment.py',
                            'seal_release.py','finish_controls.py','prepare_verification.py','source_cache.py','peer227.py')},
    **{n:ADJACENT+n for n in ('contract.py','namespace.py','startup.py','production_fields.py')},
    'operator_io.py':PRIOR+'operator_io.py',
    'source_gate.py':GATE_DIR+'source_gate.py',
}
SEALER=C['ref'](V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment',C['SEALER_SHA'])
