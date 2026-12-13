"""Guarded startup in an exact service definition, preserving the prior namespace."""
from pathlib import Path
import os
import runpy
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
I,H,M,ROOT,HOST,TRACE=(C[k] for k in ('I','H','M','VISIBLE','HOST','TRACE'))
PHASE=next((p for p,k in C['FOLDERS'].items() if k==HERE),None)


def skeleton():
    I['mkdir'](HOST,1000,1000)
    for n in ('ledger','scratch','state','output','trace'):
        I['mkdir'](HOST/n,1000,1000)
    for n in ('ledger/compact-indexes','ledger/compact-indexes/229'):
        I['mkdir'](HOST/n,0,0,0o555)
    for n in M['DESTINATIONS']:
        (HOST/n).touch(mode=0o400,exist_ok=False)
    I['mkdir'](TRACE,1000,1000)
    I['mkdir'](HERE/'guard-receipts')
    I['mkdir'](HERE/'guard-alias')
    I['mkdir'](HERE/'observer',1000,1000)
    I['mkdir'](HERE/'bootstrap-proof',0,1000,0o2750)
    return dict(host_identity=I['namespace'](HOST),trace_identity=I['namespace'](HOST/'trace'),
                placeholder=I['namespace'](TRACE),directories=C['fresh_directories'](HOST))


def assemble(phase,original,assets,boot,mount,network,floor,fit,identities,save,read,now_ns,
             profile=None,release=None,proof=None):
    scope=dict(schema='foundation-229-parent-startup-v5',phase=phase,boot_id=boot,policy=C['policy'](phase),
               original_profile=original,profile=C['layout'](original,phase),actor_hashes=assets,
               host_mount_namespace=mount,host_network_namespace=network,floor=floor,fit=fit,prior=C['V4_DRAIN'],
               runtime_profile=profile,release=release,parent_rehearsal=proof,
               replay_admitted=phase==C['PRODUCTION'],publication_authorized=False,**identities)
    p=scope['profile']
    scope['argv']=C['execution_argv'](p,phase)
    a=dict(schema='foundation-229-cold-through-root-admission-v5',phase=phase,admitted=True,
           replay_admitted=scope['replay_admitted'],unit=C['UNITS'][phase],guard_unit=C['GUARDS'][phase],
           previous_runtime=C['OLD_PROFILE'],first_slot=98978469,last_slot=99001853,
           recorded_ns=now_ns,inputs=C['bindings'](p),node=p['node'],guard=p['guard'],
           host_root=str(HOST),run_root=str(ROOT),publication_authorized=False)
    for k in ('prior','actor_hashes','runtime_profile','parent_rehearsal','release','boot_id','floor',
              'policy','fit','host_identity','trace_identity','argv'):
        a[k]=scope[k]
    folder=C['FOLDERS'][phase]
    scope['admission']=save(folder/'admission.json',a)
    assert C['authorize'](scope,phase,read)==a
    return scope,save(folder/'scope.json',scope)


def owner_fields(m,phase):
    assert m['Id']==C['UNITS'][phase] and m['ActiveState']=='active' and m['SubState']=='running'
    assert int(m['MainPID'])>1 and C['exact'](m['InvocationID'],32)
    assert m['ControlGroup']=='/system.slice/'+m['Id'] and m['AllowedCPUs']=='0-5'
    assert m['MemoryMax']==str(192<<30) and m['MemorySwapMax']==m['NRestarts']=='0' and m['Restart']=='no'
    assert m['KillMode']=='control-group'
    return m


def owner():
    return owner_fields(I['props'](C['UNITS'][PHASE],['Id','ActiveState','SubState','InvocationID',
         'MainPID','AllowedCPUs','ControlGroup','MemoryMax','MemorySwapMax','Restart','NRestarts','KillMode']),PHASE)


def timer_active(phase):
    unit=C['GUARDS'][phase].replace('.service','.timer')
    return C['timer_id'](phase,I['props'](unit,['Id','ActiveState','Unit','InvocationID']))


def clock(phase,timer):
    assert timer_active(phase)==timer
    query=C['timer_query'](phase)
    reply=I['run'](*query)
    result=dict(timer=timer,observed_usec=time.monotonic_ns()//1000,deadline_usec=int(reply.split()[1]),
                query=query,reply=reply)
    C['clock_fields'](phase,result,timer)
    assert timer_active(phase)==timer
    return result


def start(scope,s,captured):
    assert PHASE==s['phase'] and I['read'](scope)==s
    assert C['authorize'](s,PHASE,I['read'])
    unit=C['UNITS'][PHASE]
    props=C['properties'](PHASE,s['profile'])
    env=s['profile']['environment']
    I['run']('systemd-run','--quiet','--unit='+unit,*('--property='+k+'='+v for k,v in props.items()),
             *('--setenv='+k+'='+v for k,v in env.items()),'--','/usr/bin/python3','-IB',HERE/'actor.py',
             'bootstrap',scope['sha256'],timeout=20)
    iid=C['exact'](I['props'](unit,['InvocationID'])['InvocationID'],32)
    captured.update(unit=unit,invocation=iid)
    ref,ready=received('ready',20)
    m=owner()
    captured['mount']=ready['namespace']
    assert ready['invocation']==m['InvocationID']==iid
    pid=ready['pid']
    assert pid==int(m['MainPID'])
    proc=Path('/proc')/str(pid)
    actor=runpy.run_path(str(HERE/'actor.py'))
    assert ready['ticks']==actor['ticks'](proc) and ready['scope_sha256']==scope['sha256']
    assert ready['namespace']==I['namespace'](proc/'ns/mnt')!=s['host_mount_namespace']
    assert ready['network_namespace']==I['namespace'](proc/'ns/net')
    assert (ready['network_namespace']!=s['host_network_namespace'])==(PHASE==C['REHEARSAL'])
    assert ready['view']==C['actor_view'](s,proc) and s['directories']==C['fresh_directories'](ROOT,proc)
    M['assert_dropped_credentials'](M['parse_status']((proc/'status').read_text()))
    assert os.sched_getaffinity(pid)==C['ACTOR_CPUS']
    assert (proc/'cgroup').read_text().strip()=='0::/system.slice/'+unit
    assert ready['remount']==I['ref'](HERE/'bootstrap-proof/remount.json')
    M['validate_proof'](I['read'](ready['remount']),s,scope['sha256'],iid,pid,ready['namespace'])
    assert actor['ticks'](proc)==ready['ticks'] and owner()==m
    return m,ref,ready


def received(name,timeout):
    path=HERE/'observer'/(name+'.json')
    I['until'](path.exists,timeout)
    info=I['identity'](path)
    assert info['mode']==0o400 and info['uid']==info['gid']==1000 and 0<info['size']<=128<<10
    ref=I['ref'](path)
    data=I['read'](ref,1000)
    receipt=C['record'](HERE/(name+'-attested.json'),data,0o400)
    assert receipt['sha256']==ref['sha256'] and I['identity'](path)==info
    return receipt,data


def initial():
    g=C['GUARDS'][PHASE]
    files=sorted((HERE/'guard-receipts').glob('sample-*.json'))
    if not files or not I['closed'](g):
        return None
    assert len(files)==1
    src=files[0]
    meta=I['identity'](src)
    assert meta['mode']==0o600 and meta['uid']==0 and 0<meta['size']<=1<<20
    original=I['ref'](src)
    copy=I['save'](HERE/'initial-guard.json',src.read_bytes())
    assert I['ref'](src)==original and I['identity'](src)==meta and copy['sha256']==original['sha256']
    sample=I['read'](copy)
    iid=C['exact'](sample['guard_invocation_id'],32)
    assert src==HERE/'guard-receipts'/('sample-'+iid+'.json')
    proof=HERE/'guard-alias'/(iid+'.json')
    alias=I['ref'](proof)
    content=I['read'](alias)
    assert alias['sha256']==C['record'](HERE/'initial-alias.json',content)['sha256']
    return original,copy,alias,sample


def arm(scope,s,ready,m,captured):
    assert owner()==m
    plan=C['record'](HERE/'guard-plan.json',C['guardspec'](s,m['InvocationID']))
    binary=s['profile']['guard']
    import json
    result=json.loads(I['run'](binary['path'],plan['path'],'--plan-sha256',plan['sha256'],
                        '--self-sha256',binary['sha256'],'--validate-plan-only'))
    assert result['validated'] is True and result['plan_sha256']==plan['sha256'] and result['unit']==m['Id']
    g=C['GUARDS'][PHASE]
    props=C['guard_properties'](PHASE)
    I['run']('systemd-run','--quiet','--unit='+g,'--on-active=1s','--on-unit-inactive=10s',
             '--timer-property=AccuracySec=100ms','--timer-property=RandomizedDelaySec=0',
             *('--property='+k+'='+v for k,v in props.items()),'--','/usr/bin/python3','-IB',HERE/'actor.py',
             'guard',scope['sha256'],plan['sha256'],timeout=20)
    timer=timer_active(PHASE)
    captured['timer']=timer
    original,copy,alias,sample=I['until'](initial,20)
    assert 0<=time.time()-sample['recorded_unix_seconds']<=12
    identity=C['exact'](sample['guard_invocation_id'],32)
    event=I['success'](g,identity,H['BOOT'])
    done=I['props'](g,['Id','ActiveState','MainPID','ExecMainStatus','Result'])
    token=dict(schema='foundation-229-startup-guard-token-v5',ready=ready,plan=plan,sample=copy,
               alias=I['ref'](HERE/'initial-alias.json'),timer=timer,clock=clock(PHASE,timer),admission=s['admission'],
               completed_guard=done,guard_success_cursor=event['__CURSOR'],publication_authorized=False)
    deadline=C['validate_release'](s,scope['sha256'],ready,token,I['read'])
    assert owner()==m and timer_active(PHASE)==timer
    assert time.monotonic_ns()//1000<deadline-6_000_000
    ref=C['record'](HERE/'guard-admission.json',token)
    return dict(guard_invocation=identity,guard_success_cursor=event['__CURSOR'],plan=plan,
                release=ref,alias=alias,initial_sample=original,static_guard_result=result)


def stop_owner(captured):
    assert captured['unit']==C['UNITS'][C['REHEARSAL']]
    unit=captured['unit']
    if not I['closed'](unit):
        assert I['props'](unit,['InvocationID'])==dict(InvocationID=C['exact'](captured['invocation'],32))
        I['run']('systemctl','stop',unit,timeout=25)
    I['until'](lambda:I['closed'](unit),20)


def stop_timer(captured):
    if 'timer' in captured:
        timer=captured['timer']
        assert timer_active(C['REHEARSAL'])==timer and I['closed'](captured['unit'])
        I['run']('systemctl','stop',timer['Id'],timeout=20)
        I['until'](lambda:I['closed'](timer['Unit']),20)
        assert I['props'](timer['Id'],['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
