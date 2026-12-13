"""One root-timed admission and drain. This controller has no replay branch."""
from pathlib import Path
import ctypes
import fcntl
import json
import os
import runpy
import sys
import time

if not __debug__:
    raise RuntimeError('assertions required')

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
X=P['X']
M,G,I,A,C,N,R,H,Q=(X[k] for k in ('M','G','I','A','C','N','R','H','Q'))
E=runpy.run_path(str(HERE/'evidence.py'))
S,L=E['S'],E['L']
VIEW,REHEARSAL=C['PHASES']
LOCK=Q['LOCK']


def inspected(request,context):
    r=M['bound'](request)
    phase=r['phase']
    assert phase==L['PHASE'] and HERE==C['KITS'][phase]
    C['exact'](request,HERE/'request.json')
    expected,p,layout,source,_,tip,pair=P['model'](phase,Path(r['source_tree']),r['revision'],r['report'],
                                                 r['negative'],r['eof'],r['parent_view'],context)
    assert r==expected
    for leaf in ('guard','guard-proof-readable','bootstrap-proof','tokens','admitted','stdout','stderr',
                 'terminal.json','physical-closure.json','accepted-actor.json','verified-drain.json','consumed-fixture-root'):
        assert not os.path.lexists(HERE/leaf)
    I['absent_units']([L['UNIT'],L['GUARD'],L['TIMER'],C['UNIT'],C['GUARD_UNIT'],C['WATCHER']])
    assert not os.path.lexists(C['ROOT'])
    ctl=P['seals'](HERE,r['operator_hashes']|r['helpers']|{'request.json':request['sha256']})
    assets=P['runtime'](r,p,source)
    return r,p,layout,tip,pair,ctl,assets


def fit_then_pin(phase,price,get=os.sched_getaffinity,set_mask=os.sched_setaffinity,count=os.cpu_count):
    verify=A['REPAIR']['unrestricted']
    budget=C['budget'](phase)
    unrestricted=verify(get,count)
    fit=price()
    assert verify(get,count)==unrestricted
    assert fit['cpus']==budget['cpus'] and fit['siblings']==budget['siblings']
    assert fit['ram_bytes']==budget['ram_bytes'] and fit['persistent_bytes']==budget['home_bytes']
    assert min(fit['margins'].values())>=0
    cpus=set(fit['cpus'])
    set_mask(0,cpus)
    assert get(0)==cpus
    return fit,dict(before_and_after_price=sorted(unrestricted),pinned_after_price=sorted(cpus),
                    fitter=A['REPAIR']['FITTER'],fit_without_exclusions=True,
                    ram_bytes=512<<20,swap_bytes=0)


def directories(p):
    for leaf,gid,mode in [('guard',0,0o700),('guard-proof-readable',1000,0o2750),
                          ('bootstrap-proof',1000,0o2750),('admitted',1000,0o750),('tokens',1000,0o750)]:
        I['mkdir'](HERE/leaf,0,gid,mode)
    root=C['ROOT']
    for rel in ('','ledger','scratch','ledger/compact-indexes','ledger/compact-indexes/230','ledger/compact-indexes/231'):
        I['mkdir'](root/rel,1000,1000,0o700)
    for row in p['indices']:
        path=Path(row['target'])
        assert path.is_relative_to(root/'ledger/compact-indexes')
        I['save'](path,b'',0o400,0)
    return L['empty_layout'](p)


def assemble(phase,p,node,request,r,absence,source,pricing,fit,identity,boot,host,net,save=M['save'],stat=M['identity'],read=M['bound']):
    kit=C['KITS'][phase]
    unit,guard=C['UNITS'][phase],C['GUARDS'][phase]
    folder=kit/'admitted'
    a=dict(schema='foundation-231-99958116-'+phase+'-admission-retry-v2',admitted=True,producer_unit=unit,
           guard_unit=guard,request=request,run_root=str(C['ROOT']),first_slot=C['FIRST'],last_slot=C['LAST'],
           boot_id=boot,node_sha256=C['NODE_SHA'],worker_sha256=C['WORKER_SHA'],profile=r['profile'],
           root_identity=identity,parent_view=r['parent_view'],production_namespace_qualification=None,
           budget=r['budget'],guard_retained_until_physical_drain=True,native_release=r['release'],
           native_census=pricing['census'],full_roster_fit=fit,accepted_observation=r['report'],
           source_containment=source,producer_absence=absence,replay_admitted=False,publication_authorized=False)
    ref=save(folder/'admission.json',a)
    extra=[]
    plan=None
    if phase==REHEARSAL:
        plan=save(folder/'node_plan.json',S['rejection_plan'](ref,p))
        extra=[dict(kind='metadata',destination=v['path'],**v,**stat(v['path'])) for v in (ref,plan)]
    actor='view.py' if phase==VIEW else 'startup.py'
    scope=dict(schema='foundation-231-99958116-'+phase+'-startup-retry-v2',phase=phase,unit=unit,guard_unit=guard,
               parent_view=r['parent_view'],rejection_source=r['rejection_source'],node_exec_binding=node,
               production_profile=r['profile'],guarded_profile=p['lifecycle'],environment=p['environment'],
               actor=C['ref'](S['actor_path'](phase),r['operator_hashes'][actor]),admission=ref,node_plan=plan,
               argv=[node['path'],C['PROBE']],boot_id=boot,host_mount_namespace=host,host_network_namespace=net,
               production_sources=r['production_sources'],mount_helper=C['ref'](C['ACTORS']/'mount_namespace.py',C['MOUNT_SHA']),
               profile=dict(run_root=str(C['ROOT']),file_bindings=p['readonly_bindings']+extra),
               properties=N['properties'](p,node,extra,kit),production_namespace_qualification=None,
               publication_authorized=False,replay_admitted=False)
    assert S['authorize'](phase,scope,p,read)==a
    return scope,save(folder/'startup.json',scope)


def observed(phase,captured=None):
    # Remember PID1's exact invocation even when a stricter ownership
    # check subsequently refuses the candidate.

    unit=C['UNITS'][phase]
    owner=I['props'](unit,['Id','InvocationID','MainPID','ActiveState','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])
    assert owner['Id']==unit and M['digest'](owner['InvocationID'],32)
    if captured is not None:
        captured.update(unit=unit,invocation_id=owner['InvocationID'],owner=owner)
    assert owner['ActiveState']=='active' and int(owner['MainPID'])>1
    assert owner['ControlGroup']=='/system.slice/'+unit and owner['MemorySwapMax']=='0'
    assert owner['AllowedCPUs']==('16' if phase==VIEW else '16-19')
    assert owner['MemoryMax']==str(C['budget'](phase)['producer_memory_bytes'])
    return dict(invocation_id=owner['InvocationID'],pid=int(owner['MainPID']),unit=unit,owner=owner,
                private_mount_namespace=I['namespace']('/proc/'+owner['MainPID']+'/ns/mnt'))


def release(phase,scope,ready,plan,sample_ref,sample,armed):
    guard=C['GUARDS'][phase]
    completed=I['props'](guard,['Id','InvocationID','Result','ExecMainStatus','MainPID','ActiveState'])
    timer=L['timer_window'](8_000_000)
    assert all(timer[k]==v for k,v in armed.items())
    assert observed(phase)==ready
    ready['guard_deadline']=timer['next_elapse_monotonic_usec']
    readable=M['save'](HERE/'guard-proof-readable/sample.json',M['stable'](sample_ref['path']))
    copy=M['save'](HERE/'guard-proof-readable/plan.json',M['stable'](plan['path']))
    assert readable['sha256']==sample_ref['sha256'] and copy['sha256']==plan['sha256']
    token=dict(schema='foundation-231-99958116-first-guard-token-v2',epoch=231,unit=ready['unit'],
               invocation_id=ready['invocation_id'],admission=scope['admission'],completed_guard=completed,
               guard_timer=timer,guard_sample_readable=readable,guard_plan_readable=copy,
               next_guard_monotonic_usec=ready['guard_deadline'],publication_authorized=False)
    S['guard_token'](phase,token,sample,M['bound'](plan),scope,ready['invocation_id'],ready['pid'],time.monotonic_ns()//1000)
    dest=HERE/'tokens'/ready['invocation_id']
    I['mkdir'](dest,0,1000,0o750)
    assert ready['guard_deadline']-time.monotonic_ns()//1000>7_000_000
    return M['publish_once'](dest/'guard-admission.json',token,0)

def execute(phase,scope,scope_ref,minimum):
    unit,guard=C['UNITS'][phase],C['GUARDS'][phase]
    ready=armed=failure=None
    captured={}
    props=dict(scope['properties'],StandardOutput='append:'+str(HERE/'stdout'),StandardError='append:'+str(HERE/'stderr'))
    command=['/usr/bin/python3','-IB',scope['actor']['path'],
             'bootstrap' if phase==VIEW else 'rehearsal-bootstrap',scope_ref['sha256']]
    try:
        I['run']('systemd-run','--quiet','--unit='+unit,*['--property='+k+'='+v for k,v in props.items()],
                 *['--setenv='+k+'='+v for k,v in scope['environment'].items()],'--',*command,timeout=30)
        ready=observed(phase,captured)
        iid=ready['invocation_id']
        assert ready['private_mount_namespace']!=scope['host_mount_namespace']
        plan=M['save'](HERE/'guard-plan.json',C['guard_plan'](phase,iid,minimum))
        L['guard_start'](plan,phase)
        armed=L['timer_active']()
        sample_ref,sample=I['until'](L['first_guard'],20)
        R['T']['validate_sample'](sample,dict(invocation=iid,pid=ready['pid']),unit,plan,C['GUARD'])
        initial=I['success'](guard,sample['guard_invocation_id'],C['BOOT'])
        token=release(phase,scope,ready,plan,sample_ref,sample,armed)
        terminal=I['until'](lambda:L['held_terminal'](ready),6)
        terminal_ref=M['save'](HERE/'terminal.json',terminal,0o400)
    except BaseException as error:
        failure=dict(exception=type(error).__name__,message=str(error),scope=scope_ref,owner=ready or captured,
                     armed=armed,publication_authorized=False)
        raise
    finally:
        # Never stop a unit based on its name alone. Preserve the exact failed
        # attempt if the independently captured invocation cannot be established.
        try:
            if ready is not None:
                closed=L['physical_close'](ready,armed)
                closure_ref=M['save'](HERE/'physical-closure.json',closed,0o400)
            elif captured:
                Q['stop_owned'](unit,captured['invocation_id'])
                I['until'](lambda:I['closed'](unit),25)
        except BaseException as error:
            M['save'](HERE/'closure-failure.json',dict(error=type(error).__name__,message=str(error),
                owner=ready,armed=armed,scope=scope_ref,protection_retirement_verified=False),0o400)
            raise
        finally:
            if failure:
                M['save'](HERE/'failed-attempt.json',failure,0o400)
    E['closure'](phase,closed,iid,ready['pid'],M['bound'](token))
    assert closed['retained_terminal']==terminal
    producer=I['success'](unit,iid,C['BOOT'])
    M['closed'](unit,iid,producer['__CURSOR'],C['BOOT'])
    M['closed'](guard,sample['guard_invocation_id'],initial['__CURSOR'],C['BOOT'])
    assert I['success'](guard,sample['guard_invocation_id'],C['BOOT'])==initial
    journal=[json.loads(line) for line in I['run']('journalctl','-b','--no-pager','-o','json','_PID=1',
                                                   'UNIT='+guard).splitlines() if line]
    assert {e['INVOCATION_ID'] for e in journal if e.get('INVOCATION_ID')}=={sample['guard_invocation_id']}
    assert list((HERE/'guard').glob('sample-*.json'))==[Path(sample_ref['path'])]
    assert M['bound'](sample_ref)==sample
    for stream in ('stdout','stderr'):
        path=HERE/stream
        before=I['identity'](path)
        assert before['uid']==0 and 0<before['size']<=4<<20
        with path.open('rb') as handle:
            assert os.fstat(handle.fileno()).st_ino==before['inode'] and I['identity'](path)==before
            os.fchmod(handle.fileno(),0o400)
            os.fsync(handle.fileno())
    return dict(guard_invocation=sample['guard_invocation_id'],guard_sample=sample_ref,
                guard_journal=M['save'](HERE/'guard-pid1.json',journal,0o400),
                guard_plan=plan,guarded_token=token,initial_guard_pid1=initial,producer_pid1=producer,
                bootstrap_proof=M['ref'](HERE/'bootstrap-proof'/(iid+'.json')),physical_closure=closure_ref,
                attempt=M['ref'](HERE/'stdout'),stderr=M['ref'](HERE/'stderr'),terminal=terminal_ref,
                invocation_id=iid,pid=ready['pid'],owner=ready['owner'],private_mount_namespace=ready['private_mount_namespace'])


def verdict(phase,r,scope,scope_ref,request,node,pricing_ref,retained,ctl,assets,image,execution,idle):
    return dict(schema='foundation-231-99958116-retry-exec-verdict-v2',phase=phase,unit=scope['unit'],
        guard_unit=scope['guard_unit'],accepted=True,production_actor_qualified=(phase==REHEARSAL),
        profile=r['profile'],production_sources=r['production_sources'],rejection_source=r['rejection_source'],
        parent_view=r['parent_view'],scope_confirmation=r['scope_confirmation'],producer_absence=idle,
        actor=scope['actor'],scope=scope_ref,node_exec_binding=node,source_mounts_noexec=True,
        parent_view_exec_proven=True,producer_drained=True,guard_drained=True,mounts_drained=True,
        replay_started=False,worker_started=False,replay_admitted=False,publication_authorized=False,
        guarded_profile=scope['guarded_profile'],same_pid_exec=True,guard_kept_until_physical_drain=True,
        original_view_count=18,parent_sha256=C['NODE_SHA'],parser_exit=2,request=request,admission=scope['admission'],
        fit=pricing_ref,retained_root=retained,controller_seal=ctl,runtime_seals=assets,image_seal=image,**execution)


def qualify(digest):
    phase=L['PHASE']
    assert phase in C['PHASES'] and os.geteuid()==0 and HERE==C['KITS'][phase]
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert cg.name==P['controller'](phase) and int((cg/'memory.max').read_text())==512<<20
    assert int((cg/'memory.swap.max').read_text())==0
    A['REPAIR']['unrestricted']()
    context=A['qualified_helpers'](C['TRANSITION'])
    q,common,j,_,witness=context
    assert common['LOCK']==LOCK
    request=C['ref'](HERE/'request.json',digest)
    before=inspected(request,context)
    r,p,layout,tip,pair,ctl,assets=before
    folder=C['V']/('horizon262-foundation-roster-231-99958116-'+phase+'-retry-'+str(time.time_ns()))
    release_doc=q['native'](r['release'],common['bound'],common['ref'],common['success'])
    census,basis=q['census'](release_doc,folder,common)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert inspected(request,context)==before
        idle=I['no_consumers'](C['ROOT'],C['NODE']['path'])
        assert idle==R['ABSENT']
        fit,placement=fit_then_pin(phase,lambda:X['check_fit'](context,r,basis,pair))
        pricing=dict(control_pair=pair,fit=fit,census=census,budget=r['budget'],controller_placement=placement,
                     minimum_free_bytes=basis['capacity']['required_disk_bytes'])
        E['fit_policy'](pricing,r)
        if phase==VIEW:
            assert not os.path.lexists(C['STATE']/'images')
            I['run'](*P['seal_command'](r['image_plan'],1000),timeout=30)
        node,img=P['check_node'](r,p)
        if phase==REHEARSAL:
            assert M['bound'](r['parent_view'])['node_exec_binding']==node
        skeleton=directories(p)
        identity=list(skeleton[str(C['ROOT'])][:2])
        folder=HERE/'admitted'
        source=M['save'](folder/'source-containment.json',dict(revision=r['revision'],current_tip=tip,
            operator_hashes=r['operator_hashes'],production_sources=r['production_sources'],runtime_seals=assets,
            parent_confirmation=C['EVIDENCE'],verified264=witness['verified264'],publication_authorized=False))
        absence=M['save'](folder/'producer-absence.json',idle)
        fit_ref=M['save'](folder/'full-roster-fit.json',pricing,0o400)
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        host=I['namespace']('/proc/1/ns/mnt')
        assert host==I['namespace']('/proc/self/ns/mnt') and boot==C['BOOT']
        scope,scope_ref=assemble(phase,p,node,request,r,absence,source,pricing,fit_ref,identity,
                                 boot,host,I['namespace']('/proc/1/ns/net'))
        assert os.sched_getaffinity(0)==set(r['budget']['cpus'])
        assert L['empty_layout'](p)==skeleton
        assert M['bound_views'](layout)==layout and P['check_node'](r,p)==(node,img)
        j['J']['fresh'](basis,time.time())
        A['window'](pair,time.time())
        execution=execute(phase,scope,scope_ref,pricing['minimum_free_bytes'])
        assert M['bound_views'](layout)==layout and P['check_node'](r,p)==(node,img)
        assert L['empty_layout'](p)==skeleton
        assert I['no_consumers'](C['ROOT'],C['NEGATIVE']/'images')==idle
        retained=archive(C['ROOT'],identity)
        result=verdict(phase,r,scope,scope_ref,request,node,fit_ref,retained,ctl,assets,img,execution,idle)
        destination=E['target'](phase)
        ref=C['ref'](destination,C['sha'](C['encode'](result)))
        E['check'](ref,phase,r,p,node,lambda x:result if x==ref else M['bound'](x))
        assert M['save'](destination,result)==ref and E['check'](ref,phase,r,p,node)==result
        print(json.dumps(ref))



def archive(root,identity):
 # The new producer path must be absent after qualification. Retain this
 # exact empty skeleton by inode without ever replacing a prior attempt.
 Q['empty'](root,identity)
 dest=HERE/'consumed-fixture-root'
 assert not os.path.lexists(dest)
 libc=ctypes.CDLL(None,use_errno=True)
 if libc.renameat2(-100,os.fsencode(root),-100,os.fsencode(dest),1):
  code=ctypes.get_errno()
  raise OSError(code,os.strerror(code))
 for directory in [root.parent,dest.parent]:
  fd=os.open(directory,os.O_DIRECTORY|os.O_RDONLY)
  try:os.fsync(fd)
  finally:os.close(fd)
 assert not os.path.lexists(root)
 Q['empty'](dest,identity)
 return dict(path=str(dest),device=identity[0],inode=identity[1])



if __name__=='__main__':
    assert len(sys.argv)==2
    qualify(sys.argv[1])
