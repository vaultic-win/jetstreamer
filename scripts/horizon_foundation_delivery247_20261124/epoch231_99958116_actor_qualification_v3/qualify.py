"""One root-owned, guarded execution of the real startup actor with rejected argv.

This controller never supplies a replay-capable plan or starts a replay worker.
Only root may execute it after sealing, source publication and current admission.
"""
from pathlib import Path
import fcntl,hashlib,json,os,re,runpy,stat,subprocess,sys,time
HERE=Path(__file__).resolve().parent
I=runpy.run_path(str(HERE/'operator_io.py'))
C=runpy.run_path(str(HERE/'production/contract.py'))
R=runpy.run_path(str(HERE/'production/rehearsal.py'))
N=runpy.run_path(str(HERE/'production/namespace.py'))
L=runpy.run_path(str(HERE/'lifecycle.py'))
B=runpy.run_path(str(HERE/'bridge.py'))
P=runpy.run_path(str(HERE/'projection.py'))
KIT=P['PHYSICAL'];LOGICAL=P['LOGICAL'];UNIT=C['REHEARSAL_UNIT'];GUARD=C['REHEARSAL_GUARD'];TIMER=GUARD.removesuffix('.service')+'.timer'
LOCK=C['V']/'horizon-seven-publication-controller-v222/cycle.lock'
SCOPE='foundation231-99958116-production-actor-controller-dec13-v3.scope'
PID_FIELDS=['Id','InvocationID','ExecMainPID','Result','ExecMainCode','ExecMainStatus','MainPID','ControlPID','ControlGroup','ActiveState','SubState','Job']
PRODUCTION_NAMES=('startup.py','contract.py','namespace.py','rehearsal.py','render_rehearsal.py')

def checked(digest):
    assert __debug__ and os.geteuid()==0 and HERE==KIT and re.fullmatch('[0-9a-f]{64}',digest)
    reference=C['ref'](KIT/'request.json',digest);r=I['read'](reference)
    assert r['schema']=='foundation-231-99958116-production-actor-root-request-v3'
    assert r['replay_admitted'] is r['publication_authorized'] is False
    assert r['profile']==C['PROFILE'] and r['parent_view']==R['PARENT_VIEW']
    assert (r['proposed_memory_bytes'],r['proposed_disk_bytes'])==(B['RAM'],B['DISK'])
    for name,h in r['operator_hashes'].items():
        p=KIT/name
        assert p.is_relative_to(KIT) and '..' not in Path(name).parts
        assert I['ref'](p)['sha256']==h and not p.stat().st_mode&0o222 and p.stat().st_uid==0
    tree=Path(r['source_tree']);git=['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    assert I['run'](*git,'rev-parse','HEAD')==r['revision'] and not I['run'](*git,'status','--porcelain')
    tip=I['run'](*git,'rev-parse','origin/account-updates')
    subprocess.run([*git,'merge-base','--is-ancestor',r['revision'],tip],check=True)
    remote=I['run']('/usr/sbin/runuser','-u','ubuntu','--','/usr/bin/git','--no-replace-objects','-C','/home/ubuntu/workspace/jetstreamer','ls-remote','origin','refs/heads/account-updates')
    assert remote==tip+'\trefs/heads/account-updates'
    assert set(r['source_files'])==set(r['operator_hashes'])
    for name,path in r['source_files'].items():
        assert not Path(path).is_absolute() and '..' not in Path(path).parts
        for rev in (r['revision'],tip):
            assert hashlib.sha256(subprocess.check_output([*git,'show',rev+':'+path])).hexdigest()==r['operator_hashes'][name]
    assert r['prior_failed_attempt']==P['FAILED']
    P['failure'](I['read'](P['FAILED']))
    p=I['read'](C['PROFILE']);view=I['read'](R['PARENT_VIEW']);src=I['read'](R['REJECTION_SOURCE'])
    assert view['verdict']['accepted'] and not view['verdict']['production_actor_qualified']
    node=view['verdict']['node_exec_binding'];N['node_view'](p,node)
    assert I['identity'](node['path'])=={k:node[k] for k in I['FIELDS']}
    for row in p['readonly_bindings']:assert I['identity'](row['path'])=={k:row[k] for k in I['FIELDS']}
    production={name:C['ref'](C['STATE']/'production'/name,r['operator_hashes']['production/'+name]) for name in PRODUCTION_NAMES}
    for name,ref in production.items():
        assert I['ref'](ref['path'])==ref
        st=Path(ref['path']).stat();assert st.st_uid==0 and not st.st_mode&0o222
    for ref in (r['fitter'],r['projector'],C['GUARD']):assert I['ref'](ref['path'])==ref
    assert r['mount_helper']==C['ref'](KIT/'mount_namespace.py',C['MOUNT_HELPER_SHA'])
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert cg.name==SCOPE and int((cg/'memory.max').read_text())==512<<20 and (cg/'memory.swap.max').read_text().strip()=='0'
    assert len(os.sched_getaffinity(0))==os.cpu_count()
    source=dict(revision=r['revision'],current_tip=tip,operator_hashes=r['operator_hashes'],profile=C['PROFILE'],
                actor=production['startup.py'],production_sources=production,publication_authorized=False)
    return reference,r,p,view,src,node,source

def directories():
    for name,uid,gid,mode in [('guard',0,0,0o700),('guard-proof-readable',0,1000,0o2750),
                             ('bootstrap-proof',0,1000,0o2750),('admitted',0,1000,0o750),('tokens',0,1000,0o750)]:
        I['mkdir'](KIT/name,uid,gid,mode)

def start(scope,scope_ref):
    props=dict(scope['properties'],StandardOutput='append:'+str(KIT/'stdout'),StandardError='append:'+str(KIT/'stderr'))
    I['run']('systemd-run','--quiet','--unit='+UNIT,*['--property='+k+'='+v for k,v in props.items()],
             *['--setenv='+k+'='+v for k,v in scope['environment'].items()],
             '--','/usr/bin/python3','-IB',scope['actor']['path'],'rehearsal-bootstrap',scope_ref['sha256'],timeout=30)

def observed_owner():
    owner=I['props'](UNIT,['Id','InvocationID','MainPID','ActiveState','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])
    if owner['ActiveState']!='active' or owner['MainPID']=='0':return None
    assert owner['Id']==UNIT and re.fullmatch('[0-9a-f]{32}',owner['InvocationID'])
    assert owner['AllowedCPUs']=='16-19' and owner['MemoryMax']==str(192<<30) and owner['MemorySwapMax']=='0'
    assert owner['ControlGroup']=='/system.slice/'+UNIT
    pid=int(owner['MainPID']);assert pid>1
    return dict(invocation_id=owner['InvocationID'],pid=pid,unit=UNIT,
                private_mount_namespace=I['namespace']('/proc/'+str(pid)+'/ns/mnt'),owner=owner)

def token(admission,ready,plan,sample_ref,sample,scope):
    completed=I['props'](GUARD,['Id','InvocationID','Result','ExecMainStatus','MainPID','ActiveState'])
    timer=L['timer_window'](8_000_000)
    ready['guard_deadline']=timer['next_elapse_monotonic_usec']
    readable=I['save'](KIT/'guard-proof-readable/sample.json',Path(sample_ref['path']).read_bytes())
    assert readable['sha256']==sample_ref['sha256']
    readable_plan=I['save'](KIT/'guard-proof-readable/plan.json',Path(plan['path']).read_bytes())
    assert readable_plan['sha256']==plan['sha256']
    value=dict(schema='foundation-231-99958116-first-guard-token-v1',epoch=231,unit=UNIT,
        invocation_id=ready['invocation_id'],admission=admission,completed_guard=completed,
        guard_timer=timer,guard_sample_readable=P['logical'](readable),guard_plan_readable=P['logical'](readable_plan),
        next_guard_monotonic_usec=ready['guard_deadline'],publication_authorized=False)
    R['guard_token'](value,sample,I['read'](plan),scope,ready['invocation_id'],ready['pid'],time.monotonic_ns()//1000)
    dest=KIT/'tokens'/ready['invocation_id'];I['mkdir'](dest,0,1000,0o750)
    temp=I['save'](dest/'guard-admission.pending',value)
    os.rename(temp['path'],dest/'guard-admission.json')
    fd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return P['logical'](I['ref'](dest/'guard-admission.json'))

def collect_guards(plan,ready,boot):
    events=[json.loads(v) for v in I['run']('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+GUARD).splitlines() if v]
    events=[v for v in events if v.get('_PID')=='1' and v.get('_UID')=='0' and v.get('UNIT')==GUARD and v.get('_BOOT_ID')==boot.replace('-','')]
    journal=I['save'](KIT/'guard-pid1.json',events,0o400)
    refs=[];samples=[]
    for p in sorted((KIT/'guard').glob('sample-*.json')):
        ref,row=L['freeze_guard'](p)
        assert row['plan_sha256']==plan['sha256'] and row['guard_sha256']==C['GUARD']['sha256']
        assert row['producer_invocation_id']==ready['invocation_id']
        assert I['pid1'](GUARD,row['guard_invocation_id'],boot)
        refs.append(ref);samples.append(row)
    invocations={v['INVOCATION_ID'] for v in events if v.get('INVOCATION_ID')}
    assert invocations==P['PRIOR_GUARDS']|{v['guard_invocation_id'] for v in samples}
    invocations-=P['PRIOR_GUARDS']
    assert P['FAILED_IID']!=ready['invocation_id']
    return refs,samples,journal,sorted(invocations)

def qualify(digest):
    request,r,p,view,src,node,source=checked(digest)
    assert not (KIT/'admitted').exists()
    P['retire_failed_units'](I)
    layout=L['empty_layout'](p)
    I['absent_units']([UNIT,GUARD,TIMER,C['UNIT'],C['GUARD_UNIT'],C['WATCHER']])
    absence=I['no_consumers'](C['ROOT'],node['path'])
    selected=B['selected'](r,source['current_tip'])
    assert time.time()+150<selected['deadline']
    folder=C['V']/('horizon262-foundation-roster-231-production-actor-'+str(time.time_ns()))
    census_ref=json.loads(I['run'](selected['artifact']['path'],folder,'--active-census-ready-226',timeout=90))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert checked(digest)[1]==r
        census,fit=B['fit'](r,selected,census_ref)
        assert layout==L['empty_layout'](p)
        directories()
        source_ref=I['save'](KIT/'admitted/source-containment.json',source)
        absence_ref=I['save'](KIT/'admitted/producer-absence.json',absence)
        fit_ref=I['save'](KIT/'admitted/full-roster-fit.json',dict(census=census_ref,selected=selected,fit=fit))
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();host=I['namespace']('/proc/1/ns/mnt')
        assert I['namespace']('/proc/self/ns/mnt')==host
        a=dict(schema='foundation-231-99958116-production-actor-rehearsal-admission-v1',admitted=True,
            producer_unit=UNIT,guard_unit=GUARD,run_root=str(C['ROOT']),first_slot=C['FIRST'],last_slot=C['LAST'],
            boot_id=boot,node_sha256=C['NODE_SHA'],worker_sha256=C['WORKER_SHA'],profile=C['PROFILE'],
            parent_view=R['PARENT_VIEW'],production_namespace_qualification=None,
            producer_cpus=C['PRODUCER_CPUS'],guard_cpu=26,excluded_siblings=C['SIBLINGS'],
            producer_memory_bytes=192<<30,total_memory_bytes=B['RAM'],disk_bytes=B['DISK'],runtime_seconds=90,swap_bytes=0,
            guard_retained_until_physical_drain=True,native_release=r['release'],native_census=census_ref,
            full_roster_fit=fit_ref,accepted_observation=r['report'],source_containment=source_ref,producer_absence=absence_ref,
            replay_admitted=False,publication_authorized=False)
        admission=P['logical'](I['save'](KIT/'admitted/admission.json',a))
        node_plan=dict(schema='foundation-231-99958116-parser-rejection-node-plan-v1',admission=admission,
                       worker=p['worker'],plan_opening_authorized=False,replay_admitted=False,publication_authorized=False)
        node_plan_ref=P['logical'](I['save'](KIT/'admitted/node_plan.json',node_plan))
        bindings=[dict(kind='metadata',destination=x['path'],**x,**I['identity'](P['physical'](x)['path'])) for x in (admission,node_plan_ref)]
        renderer=runpy.run_path(str(KIT/'production/render_rehearsal.py'))
        scope=renderer['render'](p,node,admission,a,node_plan_ref,node_plan,bindings,source['actor'],r['mount_helper'],
                                 boot,host,I['namespace']('/proc/1/ns/net'),view,src)
        mirrors=P['prepare_mirrors'](I)
        scope['properties']=P['properties'](scope['properties'],mirrors)
        scope['metadata_mirrors']=mirrors
        scope_ref=P['logical'](I['save'](KIT/'admitted/startup.json',scope))
        ready=None;guard_started=False;failure=None;terminal_ref=None
        try:
            start(scope,scope_ref)
            ready=I['until'](observed_owner,10)
            assert ready['private_mount_namespace']!=host
            helper=runpy.run_path(str(KIT/'mount_namespace.py'))
            projection_observation=I['save'](KIT/'projection-mount-observation.json',
                P['observed_projection'](I,ready,scope,helper['parse_mountinfo']),0o400)
            guard_plan=dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=UNIT,invocation_id=ready['invocation_id'],
                filesystem='/home/ubuntu',minimum_free_bytes=census['capacity']['required_disk_bytes'],worker_root=str(C['ROOT']),
                maximum_root_physical_bytes=20<<30,maximum_worker_vmas=3500000,receipt_directory=str(KIT/'guard'))
            plan=I['save'](KIT/'guard-plan.json',guard_plan)
            guard_started=True;L['guard_start'](plan)
            sample_ref,sample=I['until'](L['first_guard'],20)
            initial_guard=I['success'](GUARD,sample['guard_invocation_id'],boot)
            token_ref=token(admission,ready,plan,sample_ref,sample,scope)
            terminal=I['until'](lambda:(v if (v:=I['props'](UNIT,PID_FIELDS))['MainPID']=='0' and v['SubState'] in ('exited','failed','dead') else None),55)
            terminal_ref=I['save'](KIT/'terminal.json',terminal,0o400)
        except BaseException as error:
            failure=dict(exception=type(error).__name__,message=str(error),scope=scope_ref,ready=ready,replay_started=False,publication_authorized=False)
            raise
        finally:
            try:
                closure=L['physical_close'](ready,guard_started)
                closure_ref=I['save'](KIT/'physical-closure.json',closure,0o400)
            except BaseException as error:
                I['save'](KIT/'closure-failure.json',dict(error=type(error).__name__,message=str(error),failure=failure,
                    protection_retirement_verified=False,publication_authorized=False),0o400)
                raise
            if failure:I['save'](KIT/'failed-attempt.json',dict(failure=failure,closure=closure),0o400)
        assert terminal_ref is not None and closure['deadline_satisfied'],'actual guarded closure exceeded first timer window'
        P['closure_policy'](closure,ready['invocation_id'],ready['pid'])
        actor_event=I['success'](UNIT,ready['invocation_id'],boot)
        for name in ('stdout','stderr'):os.chmod(KIT/name,0o400)
        attempt_ref=I['ref'](KIT/'stdout');attempt=I['read'](attempt_ref);stderr=(KIT/'stderr').read_bytes()
        assert attempt['guarded_token']==token_ref and attempt['pid']==ready['pid']
        assert attempt['private_mount_namespace']==ready['private_mount_namespace']
        guard_refs,samples,journal,invocations=collect_guards(plan,ready,boot)
        for row in p['readonly_bindings']:assert I['identity'](row['path'])=={k:row[k] for k in I['FIELDS']}
        assert I['identity'](node['path'])=={k:node[k] for k in I['FIELDS']}
        drain=dict(schema='foundation-231-99958116-production-actor-physical-drain-v1',producer_unit=UNIT,
            producer_invocation_id=ready['invocation_id'],guard_unit=GUARD,root=str(C['ROOT']),producer_cgroup_absent=True,
            guard_cgroup_absent=True,guard_timer_stopped=True,all_tasks_absent=True,scratch_mount_absent=True,
            private_namespace_absent=True,original_inputs_unchanged=True,parent_inode_unchanged=True,
            journal_guard_invocations=invocations,closure=closure)
        verdict=R['finish'](scope_ref,scope,attempt,stderr,terminal,drain,samples)
        evidence=dict(scope=scope_ref,attempt=attempt_ref,stderr=I['ref'](KIT/'stderr'),
            terminal=terminal_ref,drain=I['save'](KIT/'physical-drain.json',drain,0o400),
            guard_samples=guard_refs,source_containment=source_ref)
        projection=P['receipt'](I,ready['invocation_id'],mirrors,projection_observation,closure_ref)
        result=dict(verdict,request=request,admission=admission,fit=fit_ref,producer_pid1=actor_event,
            metadata_projection=projection,prior_failed_attempt=P['FAILED'],
            initial_guard_pid1=initial_guard,guard_journal=journal,execution_evidence=evidence)
        print(json.dumps(I['save'](KIT/'accepted-actor.json',result,0o440)))
if __name__=='__main__':
    assert len(sys.argv)==2;qualify(sys.argv[1])
