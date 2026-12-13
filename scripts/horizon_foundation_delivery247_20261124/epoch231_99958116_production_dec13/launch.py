"""Production entry under the E231 startup scope, with a fresh focused quote for every attempt."""
from pathlib import Path
import fcntl
import json
import os
import re
import runpy
import sys
import time

HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operator.py'))
I,C,STATE,ROOT,UNIT,GUARD,WATCHER=(O[k] for k in ('I','C','STATE','ROOT','UNIT','GUARD','WATCHER'))
F=runpy.run_path(str(HERE/'fit.py'))
L=runpy.run_path(str(HERE/'lifecycle.py'))
LOCK=O['V']/'horizon-seven-publication-controller-v222/cycle.lock'
OWNER='Id,LoadState,ActiveState,SubState,InvocationID,MainPID,NRestarts,Result,Job,Restart,KillMode,Delegate,ControlGroup,MemoryMax,MemorySwapMax,ExecStart,AllowedCPUs'


def mask(value):
    result=set()
    for v in re.split('[ ,]+',value.strip()):
        first,_,last=v.partition('-')
        assert 0<=int(first)<=int(last or first)<128
        result.update(range(int(first),int(last or first)+1))
    assert result
    return result


def ops():
    return dict(props=lambda unit,fields=OWNER:I['props'](unit,fields.split(',')),run=I['run'],
             cpus=mask,bound=lambda ref,**kw:I['read'](ref))


def check(quote,p,config,held=False):
    return F['check_fit'](ops(),quote,p,{'preflight':O['PREFLIGHT']},config,held)


def assets(release):
    e=release['retained231_99958116']
    assert e['profile']==C['PROFILE'] and e['preflight']==O['PREFLIGHT']
    assert e['production_actor_qualification']==O['ACCEPTED']
    p=C['profile'](I['read'](C['PROFILE']))
    a=I['read'](O['ACCEPTED'])
    pre=I['read'](O['PREFLIGHT'])
    assert pre['production_namespace_qualification']==O['ACCEPTED']
    assert a['actor']==O['ACTOR']==I['ref'](C['ACTORS']/'startup.py')==pre['production_actor']
    assert a['production_sources']==pre['production_sources'] and set(a['production_sources'])==set(C['ACTOR_FILES'])
    for name,digest in a['production_sources'].items():
        assert I['ref'](C['ACTORS']/name)['sha256']==digest
    assert I['ref'](C['ACTORS']/'mount_namespace.py')==e['mount_helper']==C['ref'](C['ACTORS']/'mount_namespace.py',C['MOUNT_SHA'])
    node=O['N']['node_view'](p,a['node_exec_binding'])
    C['accepted']('actor-rehearsal',a,C['PROFILE'],node,a['actor'])
    assert I['ref'](node['path'])==p['node']
    for row in [*p['readonly_bindings'],node]:
        assert I['identity'](row['path'])=={k:row[k] for k in I['FIELDS']}
    assert a['profile']==pre['profile']==C['PROFILE'] and a['previous_actor']==pre['previous_actor']==C['ORIGINAL_ACCEPTED']
    return p,a


def layout():
    assert not os.path.lexists(ROOT)
    for name in ('tokens','bootstrap-proof','guard','guard-proof-readable','admitted','guard-plan.json',
                 'guard-release-fit.json','cadence-registration.json','terminal-watcher.json','terminal.json',
                 'startup-closure-failure.json','failed-startup.json'):
        assert not os.path.lexists(STATE/name)
    I['absent_units']([UNIT,GUARD,O['TIMER'],WATCHER])
    return I['no_consumers'](ROOT,C['NODE']['path'])


def directories(p):
    for name,gid,mode in [('admitted',1000,0o750),('tokens',1000,0o750),('bootstrap-proof',1000,0o2750),
                          ('guard',0,0o700),('guard-proof-readable',1000,0o2750)]:
        I['mkdir'](STATE/name,0,gid,mode)
    for rel in ('','ledger','scratch','ledger/compact-indexes','ledger/compact-indexes/230','ledger/compact-indexes/231'):
        I['mkdir'](ROOT/rel,1000,1000,0o700)
    for row in p['indices']:
        path=Path(row['target'])
        assert path.is_relative_to(ROOT/'ledger/compact-indexes')
        I['save'](path,b'',0o400,0)
    return L['empty_layout'](p)


def ticks(pid):
    return int((Path('/proc')/str(pid)/'stat').read_text().rsplit(') ',1)[1].split()[19])


def actor_owner(captured=None):
    owner=I['props'](UNIT,(OWNER+',ControlPID').split(','))
    if owner['ActiveState']!='active' or owner['MainPID']=='0':return None
    assert owner['Id']==UNIT and re.fullmatch('[0-9a-f]{32}',owner['InvocationID'])
    pid=int(owner['MainPID'])
    mount=I['namespace']('/proc/'+str(pid)+'/ns/mnt')
    identity=dict(unit=UNIT,pid=pid,invocation_id=owner['InvocationID'],private_mount_namespace=mount,
                  process_start_ticks=ticks(pid))
    if captured is not None:captured.update(identity)
    O['normalized'](owner)
    return dict(identity,owner=owner)


def node_owner(ready,node,scope):
    owner=actor_owner()
    for name in ('unit','pid','invocation_id','private_mount_namespace','process_start_ticks'):
        assert owner and owner[name]==ready[name]
    proc=Path('/proc')/str(owner['pid'])
    st=(proc/'exe').stat()
    if (st.st_dev,st.st_ino)!=(node['device'],node['inode']):return None
    assert (proc/'cmdline').read_bytes()==b'\x00'.join(x.encode() for x in scope['argv'])+b'\x00'
    assert (proc/'cgroup').read_text().strip()=='0::/system.slice/'+UNIT
    status=dict(row.split(':',1) for row in (proc/'status').read_text().splitlines() if ':' in row)
    for key in ('Uid','Gid'):assert status[key].split()==['1000']*4
    for key in ('CapBnd','CapEff','CapInh','CapAmb','CapPrm'):assert int(status[key],16)==0
    assert status['NoNewPrivs'].strip()=='1'
    assert (proc/'exe').stat()==st and ticks(owner['pid'])==owner['process_start_ticks']
    return owner


def startup_scope():
    assert HERE==O['OPERATOR'] and os.geteuid()==0 and __debug__
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert cg.name==O['STARTUP_SCOPE'] and int((cg/'memory.max').read_text())==512<<20
    assert (cg/'memory.swap.max').read_text().strip()=='0' and len(os.sched_getaffinity(0))==os.cpu_count()


def systemd(unit,props,env,argv):
    return ['systemd-run','--quiet','--unit='+unit,*['--property='+k+'='+v for k,v in props.items()],
            *['--setenv='+k+'='+v for k,v in env.items()],'--',*argv]


def watcher_command(collector,registration):
    props=dict(Type='exec',AllowedCPUs='27',CPUAffinity='27',MemoryMax=str(2<<30),MemorySwapMax='0',
        OnSuccess=O['DISPATCH'],RuntimeMaxSec='32700',Restart='no',TasksMax='32',LimitCORE='0',UMask='0077',
        ProtectSystem='strict',ProtectHome='read-only',PrivateNetwork='yes',NoNewPrivileges='yes',ReadWritePaths=str(STATE))
    return systemd(WATCHER,props,{},[collector['path'],'monitor-hourly231-99958116-retained-retry-terminal',registration['sha256']])


def register(ready,node,scope,scope_ref,registration_fields,release):
    running=I['until'](lambda:node_owner(ready,node,scope),20)
    bootstrap=I['ref'](STATE/'bootstrap-proof'/(ready['invocation_id']+'.json'))
    proof=I['read'](bootstrap)
    assert proof['scope_sha256']==scope_ref['sha256'] and proof['pid']==ready['pid']
    assert proof['invocation']==ready['invocation_id'] and proof['guarded_token']==registration_fields['token_ref']
    assert proof['node_exec_binding']==node
    helper=runpy.run_path(str(C['ACTORS']/'mount_namespace.py'))
    helper['validate_proof'](proof,scope,scope_ref['sha256'],ready['invocation_id'],ready['pid'],ready['private_mount_namespace'])
    O['N']['validate_exec_mount'](node,proof['node_exec_mount'])
    assert len(proof['after'])==20 and all('noexec' in row['flags'] for row in proof['after'])
    assert node_owner(ready,node,scope)==running
    body=O['registration'](owner=running['owner'],ticks=running['process_start_ticks'],scope_ref=scope_ref,
                          bootstrap_ref=bootstrap,**registration_fields)
    return I['save'](STATE/'cadence-registration.json',body,0o400,0)


def start(release_ref,release,p,accepted,source,quote_ref,quote,remote,config,deadline):
    host=I['namespace']('/proc/1/ns/mnt')
    assert I['namespace']('/proc/self/ns/mnt')==host
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==C['BOOT']
    current=check(quote,p,config)
    assert time.time()<deadline
    identity=directories(p)
    source_ref=I['save'](STATE/'admitted/source-containment.json',dict(source,operator_release=release_ref))
    fit_ref=I['save'](STATE/'admitted/full-roster-fit.json',dict(quote=quote_ref,fit=current,paths=identity))
    a,admission,node_ref,scope,scope_ref=O['assemble'](p,release_ref,release,quote_ref,quote,remote,
        source_ref,fit_ref,int(time.time()),accepted,host,I['namespace']('/proc/1/ns/net'))
    assert L['empty_layout'](p)==identity
    ready=armed=token_ref=watcher=None
    node_observed=token_attempted=False
    captured={}
    try:
        command=systemd(UNIT,scope['properties'],scope['environment'],
                        ['/usr/bin/python3','-IB',scope['actor']['path'],'bootstrap',scope_ref['sha256']])
        I['run'](*command,timeout=30)
        ready=I['until'](lambda:actor_owner(captured),10)
        assert ready['private_mount_namespace']!=host
        plan=I['save'](STATE/'guard-plan.json',C['guard_plan']('production',ready['invocation_id'],a['minimum_free_bytes']),0o400,0)
        awaiting=check(quote,p,config,True)
        assert awaiting['registered_controller_227']==current['registered_controller_227']
        assert actor_owner()==ready
        L['guard_start'](plan)
        armed=L['timer_active']()
        sample_ref,sample=I['until'](L['first_guard'],20)
        held=F['guarded'](ops(),quote,config,awaiting)
        assert held['registered_controller_227']==current['registered_controller_227']
        assert actor_owner()==ready and L['timer_active']()==armed
        released=I['save'](STATE/'guard-release-fit.json',dict(schema='foundation-epoch231-hourly-guard-release-fit-v1',
            invocation_id=ready['invocation_id'],roster=quote_ref,guard_plan=plan,node_plan=node_ref,
            fit=held,publication_authorized=False),0o400,0)
        assert time.time()<deadline and 0<=time.time()-quote["recorded_unix_seconds"]<90
        token_attempted=True
        token_ref=L['publish_token'](scope,ready,plan,sample_ref,sample,armed)
        fields=dict(profile=p,admission_ref=admission,node_ref=node_ref,guard_ref=plan,active_guard=sample_ref,
                    token_ref=token_ref,release_fit=released,release_ref=release_ref)
        reg=register(ready,accepted['node_exec_binding'],scope,scope_ref,fields,release)
        node_observed=True
        collector=release['retained231_99958116']['collector']
        I['run'](*watcher_command(collector,reg),timeout=20)
        watcher=I['props'](WATCHER,['ActiveState','InvocationID','MainPID'])
        assert watcher['ActiveState']=='active' and int(watcher['MainPID'])>1
        assert re.fullmatch('[0-9a-f]{32}',watcher['InvocationID'])
        owner=I['props'](WATCHER,['InvocationID','AllowedCPUs','MemoryMax','MemorySwapMax','OnSuccess','ExecStart'])
        assert owner['InvocationID']==watcher['InvocationID'] and owner['AllowedCPUs']=='27'
        assert owner['MemoryMax']==str(2<<30) and owner['MemorySwapMax']=='0' and owner['OnSuccess']==O['DISPATCH']
        assert collector['path'] in owner['ExecStart'] and reg['sha256'] in owner['ExecStart']
        I['save'](STATE/'terminal-watcher.json',dict(schema='foundation-epoch231-hourly-terminal-watcher-v1',unit=WATCHER,
            registration=reg,artifact=collector,watcher=watcher,acceptance=release['native_builds']['collector'],
            private_verification_installed=I['ref'](O['VERIFY']/'installation.json'),publication_authorized=False),0o400,0)
        return reg
    except BaseException as error:
        failure=O['failure_state'](ready or captured,scope_ref,admission,token_ref,node_observed,error,token_attempted)
        try:
            if not I['closed'](WATCHER):
                assert watcher and watcher['InvocationID']==I['props'](WATCHER,['InvocationID'])['InvocationID']
                I['run']('systemctl','stop',WATCHER,timeout=30)
                I['until'](lambda:I['closed'](WATCHER),25)
            closure=L['physical_close'](ready or captured,armed)
        except BaseException as closing:
            I['save'](STATE/'startup-closure-failure.json',dict(failure=failure,error=str(closing),
                protection_retirement_verified=False,publication_authorized=False),0o400)
            raise
        I['save'](STATE/'failed-startup.json',dict(failure=failure,closure=closure,publication_authorized=False),0o400)
        raise


def main():
    assert __debug__ and os.geteuid()==0 and HERE==O['OPERATOR']
    assert len(sys.argv)==3 and sys.argv[1] in ('check','quote','launch')
    if sys.argv[1]=='launch':startup_scope()
    controls=runpy.run_path(str(HERE/'controls.py'))
    reference,release,source=controls['producer_release'](sys.argv[2])
    p,accepted=assets(release)
    absent=layout()
    if sys.argv[1]=='check':
        print(json.dumps(dict(profile=C['PROFILE'],preflight=O['PREFLIGHT'],static_scope_verified=True,
                              admission_issued=False,worker_started=False)))
        return
    folder=O['V']/('horizon262-foundation-roster-231-99958116-retry-'+str(time.time_ns()))
    reply=json.loads(I['run'](release['roster']['path'],folder,O['FLAG'],timeout=90))
    assert reply==I['ref'](folder/'roster.json')
    quote=I['read'](reply)
    remote,deadline=F['report_bound'](quote,I['read'],time.time())
    config=F['authorized_config'](quote,release)
    check(quote,p,config)
    if sys.argv[1]=='quote':
        print(json.dumps(dict(quote=reply,replay_admitted=False)))
        return
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        controls['confirm_current'](reference,release,source,quote)
        assert absent==layout() and assets(release)==(p,accepted)
        print(json.dumps(start(reference,release,p,accepted,source,reply,quote,remote,config,deadline)))


if __name__=='__main__':main()
