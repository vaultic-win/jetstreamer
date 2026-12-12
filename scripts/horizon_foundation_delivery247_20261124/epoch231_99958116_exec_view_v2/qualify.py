"""Scoped root operator for one rejected-argv parent execution-view qualification."""
from pathlib import Path
import fcntl,json,os,re,runpy,subprocess,sys,time
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];KIT=T['KIT'];UNIT=T['UNIT'];GUARD=T['GUARD_UNIT'];TIMER=GUARD.removesuffix('.service')+'.timer'
I=runpy.run_path(str(HERE/'operator_io.py'));X=runpy.run_path(str(HERE/'current212.py'))
LOCK=C['V']/'horizon-seven-publication-controller-v222/cycle.lock'
SCOPE='foundation231-99958116-exec-view-controller-dec12-v2.scope'
PID_FIELDS=['Id','InvocationID','ExecMainPID','Result','ExecMainCode','ExecMainStatus','MainPID','ControlPID','ControlGroup','ActiveState','SubState','Job']

def callbacks(request):
    tree=Path(request['source_tree']);git=['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    def tip():return I['run'](*git,'rev-parse','origin/account-updates')
    return dict(ref=I['ref'],bound=I['read'],sha=lambda p:I['ref'](p)['sha256'],tip=tip)

def checked(digest):
    assert __debug__ and os.geteuid()==0 and HERE==KIT and re.fullmatch('[0-9a-f]{64}',digest)
    reference=C['ref'](KIT/'request.json',digest);r=I['read'](reference)
    assert r['schema']=='foundation-231-99958116-exec-view-root-request-v1'
    assert r['replay_admitted'] is r['publication_authorized'] is False
    assert r['previous_refusal']=={'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-exec-view-v1019-dec12-v1/consumer-refusal.json', 'sha256': 'aa41113ec16e9cdd9ec262a07eea3566e1287efda29f498e6cf21e3a3bd527de'}
    old=I['read'](r['previous_refusal'])
    assert old['scope_drained'] and old['before_census'] and not old['admitted']
    assert old['request']['sha256']=='450f57245b708e57e4085b74c91006727397a85b5bcb18252f39ea586063a5d3'
    assert I['read'](old['request'])['profile']==C['PROFILE']
    assert r['original_profile_seal']==C['ref'](C['STATE']/'deployment-seal-receipt.json','08a3ee8112fcdbb6075d006994f757d4ec6f38045d43bb2bde01e5a79e0f638a')
    assert I['read'](r['original_profile_seal'])['plan_sha256']=='f99b430b484ca2165c4fcac58710c3e3f33b4ac5396e226cbba59e3106059d97'
    I['absent_units'](list(old['unit_states']))
    assert r['profile']==C['PROFILE'] and r['parent_confirmation']==C['PARENT']
    assert (r['proposed_memory_bytes'],r['proposed_disk_bytes'])==(T['TOTAL_RAM'],T['DISK'])
    for name,sha in r['operator_hashes'].items():assert I['ref'](KIT/name)['sha256']==sha
    tree=Path(r['source_tree']);git=['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    assert I['run'](*git,'rev-parse','HEAD')==r['revision'] and not I['run'](*git,'status','--porcelain')
    tip=callbacks(r)['tip']();subprocess.run([*git,'merge-base','--is-ancestor',r['revision'],tip],check=True)
    remote=I['run']('/usr/sbin/runuser','-u','ubuntu','--','/usr/bin/git','--no-replace-objects','-C','/home/ubuntu/workspace/jetstreamer','ls-remote','origin','refs/heads/account-updates')
    assert remote==tip+'\trefs/heads/account-updates'
    for name,sha in r['operator_hashes'].items():
        if name in ('source-contract.json','mount_namespace.py'):continue
        origin=r['source_subdirectory']+'/'+name
        if name.startswith('production/'):origin=str(Path(r['source_subdirectory']).with_name('epoch231_99958116_production')/Path(name).name)
        for revision in (r['revision'],tip):assert __import__('hashlib').sha256(subprocess.check_output([*git,'show',revision+':'+origin])).hexdigest()==sha
    profile=I['read'](C['PROFILE']);parent=I['read'](C['PARENT'])
    assert parent['parent']==profile['node_copy_source'] and parent['parent']['sha256']==C['NODE_SHA']
    for row in profile['readonly_bindings']:assert I['identity'](row['path'])=={k:row[k] for k in I['FIELDS']}
    for item in (r['fitter'],r['projector'],r['sealer'],C['GUARD']):assert I['ref'](item['path'])==item
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert cg.name==SCOPE and int((cg/'memory.max').read_text())==512<<20 and (cg/'memory.swap.max').read_text().strip()=='0'
    # Keep controller affinity broad while the admitted actor/guard get exact
    # disjoint CPUs. The full fitter rejects hidden pinned controller threads.
    assert len(os.sched_getaffinity(0))==os.cpu_count()
    return reference,r,profile,dict(revision=r['revision'],current_tip=tip,operator_hashes=r['operator_hashes'])

def full_fit(r,selected,census_ref):
    census=I['read'](census_ref);project=runpy.run_path(r['projector']['path'])['projected']
    projected,witness=project(census);assert projected['capacity']==census['capacity']
    fitter=runpy.run_path(r['fitter']['path']);fitter['live'].__globals__['KIT']=Path(r['fitter']['path']).parent
    fit=fitter['live'](projected,KIT,{16,26},T['TOTAL_RAM'],T['DISK'])
    assert project(census)[1]==witness;fit['registered_controller_227']=witness
    X['fresh'](callbacks(r),census,selected,fit)
    assert time.time()+150<selected['deadline']
    return census,fit

def seal_image(r,p):
    assert not (C['STATE']/'images').exists()
    plan=I['read'](r['image_plan'])
    assert plan==dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(C['STATE']/'images'),members=[dict(name='jetstreamer-node',source=p['node_copy_source']['path'],sha256=C['NODE_SHA'],mode=0o555)])
    argv=['/usr/bin/setpriv','--regid','1000','--clear-groups','--',r['sealer']['path'],r['image_plan']['path'],'--plan-sha256',r['image_plan']['sha256'],'--self-sha256',r['sealer']['sha256']]
    subprocess.run(argv,check=True,timeout=30)
    seal=I['ref'](C['STATE']/'images/deployment-seal-receipt.json');doc=I['read'](seal)
    assert doc['plan_sha256']==r['image_plan']['sha256'] and doc['sealer_sha256']==r['sealer']['sha256']
    node=dict(kind='node-exec',path=p['node']['path'],destination=p['node']['path'],sha256=C['NODE_SHA'],**I['identity'](p['node']['path']))
    T['N']['node_view'](p,node);assert I['ref'](node['path'])==p['node']
    return node,seal

def directories(p):
    assert not C['ROOT'].exists()
    I['mkdir'](C['ROOT'],1000,1000)
    for rel in ('ledger','scratch','ledger/compact-indexes','ledger/compact-indexes/230','ledger/compact-indexes/231'):
        I['mkdir'](C['ROOT']/rel,1000,1000)
    for row in p['readonly_bindings']:
        target=Path(row['destination'])
        if target.is_relative_to(C['ROOT']):
            assert target.parent.is_dir();fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o400);os.close(fd)
    for name,uid,gid,mode in [('guard',0,0,0o700),('guard-proof-readable',0,1000,0o2750),('bootstrap-proof',0,1000,0o2750),('observer',1000,1000,0o700),('admitted',0,1000,0o750)]:I['mkdir'](KIT/name,uid,gid,mode)

def actor_start(scope):
    props=dict(scope['properties'],StandardOutput='append:'+str(KIT/'stdout'),StandardError='append:'+str(KIT/'stderr'),LimitFSIZE=str(4<<20),LimitCORE='0')
    I['run']('systemd-run','--quiet','--unit='+UNIT,*['--property='+k+'='+v for k,v in props.items()],'--','/usr/bin/python3','-IB',KIT/'fixture.py','bootstrap',I['ref'](KIT/'scope.json')['sha256'],timeout=30)

def guard_start(plan):
    argv=[C['GUARD']['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['GUARD']['sha256']]
    I['run'](*argv,'--validate-plan-only')
    properties=dict(Type='exec',User='0',Group='0',AllowedCPUs='26',CPUAffinity='26',MemoryMax=str(1<<30),MemorySwapMax='0',RuntimeMaxSec='20',TimeoutStopSec='20',KillMode='control-group',Restart='no',UMask='0077',LimitCORE='0')
    I['run']('systemd-run','--quiet','--unit='+GUARD,'--on-active=1s','--on-unit-inactive=3s','--timer-property=AccuracySec=100ms',*['--property='+k+'='+v for k,v in properties.items()],'--',*argv,timeout=30)

def timer_active():
    row=I['props'](TIMER,['ActiveState','Unit','InvocationID'])
    assert row['ActiveState']=='active' and row['Unit']==GUARD and re.fullmatch('[0-9a-f]{32}',row['InvocationID'])
    return row

def first_guard():
    files=sorted((KIT/'guard').glob('sample-*.json'))
    if not files or not I['closed'](GUARD):return None
    assert len(files)==1,'unexpected extra guard before first release'
    ref=I['ref'](files[0]);sample=I['read'](ref)
    return ref,sample

def physical_close(ready,guard_started):
    # All success and failure paths leave protection armed until real producer
    # task, cgroup, private namespace and mount drain has been established.
    if not I['closed'](UNIT):I['run']('systemctl','stop',UNIT,timeout=30)
    I['until'](lambda:I['closed'](UNIT),25)
    private=ready['private_mount_namespace'] if ready else None
    rows=I['no_consumers'](C['ROOT'],C['STATE']/'images/jetstreamer-node',private)
    drained_us=time.monotonic_ns()//1000
    timer=timer_active() if guard_started else None
    if guard_started:
        I['run']('systemctl','stop',TIMER,timeout=30)
        if not I['closed'](GUARD):I['run']('systemctl','stop',GUARD,timeout=30)
        I['until'](lambda:I['closed'](GUARD),25)
        assert I['props'](TIMER,['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
    I['no_consumers'](C['ROOT'],C['STATE']/'images/jetstreamer-node',private)
    return dict(rows=rows,producer_drained_monotonic_usec=drained_us,protection_retired_monotonic_usec=time.monotonic_ns()//1000,armed_at_producer_drain=timer)

def qualify(digest):
    request,r,p,source=checked(digest)
    assert not C['ROOT'].exists() and not (KIT/'admitted').exists() and not (C['STATE']/'images').exists()
    I['absent_units']([UNIT,GUARD,TIMER]);absence=I['no_consumers'](C['ROOT'],C['STATE']/'images/jetstreamer-node')
    selected=X['selections'](callbacks(r),r['release'],r['report'])
    assert time.time()+150<selected['deadline']
    folder=C['V']/('horizon262-foundation-roster-231-exec-view-'+str(time.time_ns()))
    census_ref=json.loads(I['run'](selected['artifact']['path'],folder,'--active-census-ready-226',timeout=90))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert checked(digest)[1]==r
        census,fit=full_fit(r,selected,census_ref)
        node,image_seal=seal_image(r,p);directories(p)
        source_ref=I['save'](KIT/'admitted/source-containment.json',source)
        absence_ref=I['save'](KIT/'admitted/producer-absence.json',absence)
        fit_ref=I['save'](KIT/'admitted/full-roster-fit.json',dict(census=census_ref,selected=selected,fit=fit))
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();host=I['namespace']('/proc/1/ns/mnt')
        assert I['namespace']('/proc/self/ns/mnt')==host
        policy=dict(schema='foundation-231-99958116-guard-policy-v1',plan=dict(unit=UNIT,filesystem='/home/ubuntu',minimum_free_bytes=census['capacity']['required_disk_bytes'],worker_root=str(C['ROOT']),maximum_root_physical_bytes=T['DISK'],maximum_worker_vmas=3500000,receipt_directory=str(KIT/'guard')),replay_admitted=False,publication_authorized=False)
        policy_ref=I['save'](KIT/'guard-policy.json',policy)
        a=dict(schema='foundation-231-99958116-parent-exec-view-admission-v1',admitted=True,replay_admitted=False,publication_authorized=False,unit=UNIT,guard_unit=GUARD,boot_id=boot,node_exec_binding=node,profile=C['PROFILE'],producer_cpus=[16],guard_cpus=[26],excluded_siblings=[80,90],total_ram_bytes=T['TOTAL_RAM'],disk_bytes=T['DISK'],runtime_seconds=T['RUNTIME'],swap_bytes=0,not_after_monotonic_usec=time.monotonic_ns()//1000+120_000_000,guard_retained_until_physical_drain=True,native_release=r['release'],native_census=census_ref,full_roster_fit=fit_ref,accepted_observation=r['report'],source_containment=source_ref,producer_absence=absence_ref)
        admission=I['save'](KIT/'admitted/admission.json',a)
        metadata=dict(admission=admission,guard_policy=policy_ref,boot_id=boot,host_mount_namespace=host,host_network_namespace=I['namespace']('/proc/1/ns/net'),native_release_sha256=r['release']['sha256'])
        hashes={name:r['operator_hashes'][name] for name in ('fixture.py','production/namespace.py','mount_namespace.py','source-contract.json')}
        s=runpy.run_path(str(KIT/'render.py'))['render'](p,node,metadata,hashes);scope=I['save'](KIT/'scope.json',s)
        T['admission'](a,s,time.monotonic_ns()//1000)
        ready=None;guard_started=False;failure=None
        try:
            actor_start(s)
            ready=I['until'](lambda:I['read'](I['ref'](KIT/'observer/ready.json'),uid=1000) if (KIT/'observer/ready.json').exists() else None,25)
            T['ready'](ready,scope['sha256'])
            owner=I['props'](UNIT,['Id','InvocationID','MainPID','ActiveState','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])
            assert owner==dict(Id=UNIT,InvocationID=ready['invocation_id'],MainPID=str(ready['pid']),ActiveState='active',AllowedCPUs='16',MemoryMax=str(T['RAM']),MemorySwapMax='0',ControlGroup='/system.slice/'+UNIT)
            assert I['namespace']('/proc/'+str(ready['pid'])+'/ns/mnt')==ready['private_mount_namespace']!=host
            plan=I['save'](KIT/'guard-plan.json',dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',invocation_id=ready['invocation_id'],**T['guard_policy'](policy)))
            guard_started=True;guard_start(plan)
            sample_ref,sample=I['until'](first_guard,20);initial_guard=I['success'](GUARD,sample['guard_invocation_id'],boot)
            sample_raw=Path(sample_ref['path']).read_bytes();readable=I['save'](KIT/'guard-proof-readable/sample.json',sample_raw)
            assert readable['sha256']==sample_ref['sha256'];timer=timer_active()
            release=dict(schema='foundation-231-99958116-parent-exec-view-release-v1',scope_sha256=scope['sha256'],ready=ready,admission=admission,producer_invocation_id=ready['invocation_id'],producer_pid=ready['pid'],not_after_monotonic_usec=time.monotonic_ns()//1000+5_000_000,guard_invocation_id=sample['guard_invocation_id'],guard_policy=policy_ref,guard_plan=plan,guard_sample_readable=readable,guard_timer_armed=True,guard_retained_until_physical_drain=True,replay_admitted=False,publication_authorized=False)
            T['guarded_release'](release,sample,ready,s,time.monotonic_ns()//1000,policy,I['read'](plan));release_ref=I['save'](KIT/'release.json',release)
            terminal=I['until'](lambda:(v if (v:=I['props'](UNIT,PID_FIELDS))['MainPID']=='0' and v['SubState'] in ('exited','failed','dead') else None),55)
        except BaseException as error:
            failure=dict(exception=type(error).__name__,message=str(error),scope=scope,ready=ready,replay_started=False,publication_authorized=False)
            raise
        finally:
            try:closure=physical_close(ready,guard_started)
            except BaseException as close_error:
                I['save'](KIT/'closure-failure.json',dict(error=type(close_error).__name__,message=str(close_error),failure=failure,protection_retirement_verified=False,publication_authorized=False),0o400)
                raise
            if failure:I['save'](KIT/'failed-attempt.json',dict(failure=failure,closure=closure),0o400)
        actor_event=I['success'](UNIT,ready['invocation_id'],boot)
        for name in ('stdout','stderr'):os.chmod(KIT/name,0o400)
        stdout=I['ref'](KIT/'stdout');attempt=I['read'](stdout);stderr=(KIT/'stderr').read_bytes()
        assert attempt['guard_release']==release_ref and I['ref'](sample_ref['path'])==sample_ref and I['ref'](readable['path'])==readable
        guard_events=[json.loads(v) for v in I['run']('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+GUARD).splitlines() if v]
        guard_events=[v for v in guard_events if v.get('_PID')=='1' and v.get('_UID')=='0' and v.get('UNIT')==GUARD and v.get('_BOOT_ID')==boot.replace('-','')]
        guard_journal=I['save'](KIT/'guard-pid1.json',guard_events,0o400)
        guards=[]
        for file in sorted((KIT/'guard').glob('sample-*.json')):
            sr=I['ref'](file);v=I['read'](sr)
            assert v['plan_sha256']==plan['sha256'] and v['guard_sha256']==C['GUARD']['sha256'] and v['producer_invocation_id']==ready['invocation_id']
            events=I['pid1'](GUARD,v['guard_invocation_id'],boot);assert events
            guards.append(dict(invocation_id=v['guard_invocation_id'],sample=sr,pid1_events=events))
        assert {x['invocation_id'] for x in guards}=={v['INVOCATION_ID'] for v in guard_events if v.get('INVOCATION_ID')}
        assert len({x['invocation_id'] for x in guards})==len(guards) and sample['guard_invocation_id'] in {x['invocation_id'] for x in guards}
        for row in p['readonly_bindings']:assert I['identity'](row['path'])=={k:row[k] for k in I['FIELDS']}
        assert I['identity'](node['path'])=={k:node[k] for k in I['FIELDS']}
        d=dict(schema='foundation-231-99958116-parent-exec-view-physical-drain-v1',producer_unit=UNIT,producer_invocation_id=ready['invocation_id'],guard_unit=GUARD,root=str(C['ROOT']),producer_terminal_state_retained=True,producer_cgroup_absent=True,guard_cgroup_absent=True,guard_timer_stopped=True,all_tasks_absent=True,scratch_mount_absent=True,private_namespace_absent=True,producer_stopped_before_guard=True,matching_mounts=closure['rows']['matching_mounts'],remaining_pids=closure['rows']['namespace_pids'],guard_invocation_id=sample['guard_invocation_id'],guard_invocations=guards,closure=closure)
        verdict=T['finish'](s,ready,attempt,stderr,terminal,d)
        receipt=dict(schema='foundation-231-99958116-parent-exec-view-verified-drain-v1',request=request,scope=scope,admission=admission,image_seal=image_seal,fit=fit_ref,ready=ready,release=release_ref,stdout=stdout,stderr=I['ref'](KIT/'stderr'),producer_pid1=actor_event,initial_guard_pid1=initial_guard,guard_journal=guard_journal,timer_at_release=timer,drain=d,verdict=verdict,publication_authorized=False)
        print(json.dumps(I['save'](KIT/'verified-drain.json',receipt,0o400)))
if __name__=='__main__':
    assert len(sys.argv)==2;qualify(sys.argv[1])
