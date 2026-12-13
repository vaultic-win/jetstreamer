"""Root-owned E231 production launch after genuine actor and joint-control qualification."""
from pathlib import Path
import fcntl,hashlib,json,os,re,runpy,stat,sys,time
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];N=T['N'];STATE=C['STATE'];ROOT=C['ROOT'];UNIT=C['UNIT'];GUARD=C['GUARD_UNIT'];WATCHER=C['WATCHER']
I=runpy.run_path(str(HERE/'operator_io.py'));L=runpy.run_path(str(HERE/'lifecycle.py'))
F=runpy.run_path(str(HERE/'fit.py'));B=runpy.run_path(str(HERE/'controls.py'))
P=runpy.run_path(str(HERE/'preflight.py'));TOKEN=runpy.run_path(str(HERE/'token.py'))
LOCK=C['V']/'horizon-seven-publication-controller-v222/cycle.lock'
OWNER='Id,LoadState,ActiveState,SubState,InvocationID,MainPID,NRestarts,Result,Job,Restart,KillMode,Delegate,ControlGroup,MemoryMax,MemorySwapMax,ExecStart,AllowedCPUs'

def read(ref,binary=False):
    if not binary:return I['read'](ref)
    p=Path(ref['path']);s=p.lstat()
    assert s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222 and s.st_size<=32<<20
    assert I['ref'](p)==ref
    return p.read_bytes()

def ops():
    return dict(props=lambda unit,fields=OWNER:I['props'](unit,fields.split(',')),run=I['run'],
                cpus=mask,bound=lambda ref,**kw:read(ref))

def mask(value):
    result=set()
    for v in re.split('[ ,]+',value.strip()):
        first,_,last=v.partition('-');assert 0<=int(first)<=int(last or first)<128
        result.update(range(int(first),int(last or first)+1))
    assert result
    return result

def assets(release):
    p=read(C['PROFILE']);enrolled=release['retained231_99958116']
    pf=enrolled['preflight'];assert pf['path']==str(STATE/'production-preflight.json')
    preflight=read(pf)
    expected,accepted,source=P['qualify'](preflight['production_namespace_qualification'],read)
    assert preflight==expected and preflight['profile']==C['PROFILE']
    assert source['actor']==accepted['actor']==I['ref'](STATE/'production/startup.py')
    for name,reference in source['production_sources'].items():
        assert reference['path']==str(STATE/'production'/name) and I['ref'](reference['path'])==reference
        assert I['ref'](T['PRODUCTION']/name)['sha256']==reference['sha256']
    for row in p['readonly_bindings']:assert I['identity'](row['path'])=={k:row[k] for k in I['FIELDS']}
    node=accepted['node_exec_binding'];N['node_view'](p,node)
    assert I['identity'](node['path'])=={k:node[k] for k in I['FIELDS']}
    assert enrolled['profile']==C['PROFILE'] and enrolled['production_actor_qualification']==preflight['production_namespace_qualification']
    helper=enrolled['mount_helper'];assert helper['sha256']==C['MOUNT_HELPER_SHA'] and I['ref'](helper['path'])==helper
    return p,pf,preflight,accepted,source

def layout():
    p=read(C['PROFILE']);checked=L['empty_layout'](p)
    assert not (STATE/'cadence-registration.json').exists() and not (STATE/'admitted').exists()
    for name in ('tokens','bootstrap-proof','guard-receipts','guard-proof-readable'):assert not (STATE/name).exists()
    I['absent_units']([UNIT,GUARD,GUARD.removesuffix('.service')+'.timer',WATCHER])
    return checked

def directories():
    for name,gid,mode in [('admitted',1000,0o750),('tokens',1000,0o750),('bootstrap-proof',1000,0o2750),
                          ('guard-receipts',0,0o700),('guard-proof-readable',1000,0o2750)]:
        I['mkdir'](STATE/name,0,gid,mode)

def actor_owner():
    row=I['props'](UNIT,(OWNER+',ControlPID').split(','))
    if row['ActiveState']!='active' or row['MainPID']=='0':return None
    assert row['Id']==UNIT and re.fullmatch('[a-f0-9]{32}',row['InvocationID'])
    assert row['AllowedCPUs']=='16-19' and row['MemoryMax']==str(192<<30) and row['MemorySwapMax']=='0'
    assert row['ControlGroup']=='/system.slice/'+UNIT and row['ControlPID']=='0'
    return dict(owner=row,pid=int(row['MainPID']),invocation_id=row['InvocationID'],private_mount_namespace=I['namespace']('/proc/'+row['MainPID']+'/ns/mnt'))

def actual_node(ready,node):
    owner=actor_owner()
    assert owner is not None and owner['pid']==ready['pid'] and owner['invocation_id']==ready['invocation_id']
    assert owner['private_mount_namespace']==ready['private_mount_namespace']
    p=Path('/proc')/str(ready['pid'])
    try:s=(p/'exe').stat()
    except FileNotFoundError:return None
    if (s.st_dev,s.st_ino)!=(node['device'],node['inode']):return None
    return owner

def startup_scope():
    assert HERE==T['OPERATOR'] and os.geteuid()==0 and __debug__
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert cg.name==T['STARTUP_SCOPE'] and int((cg/'memory.max').read_text())==512<<20
    assert (cg/'memory.swap.max').read_text().strip()=='0' and len(os.sched_getaffinity(0))==os.cpu_count()

def start(release_ref,release,p,pf,preflight,accepted,source,quote_ref,quote,remote):
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();host=I['namespace']('/proc/1/ns/mnt')
    assert I['namespace']('/proc/self/ns/mnt')==host
    current=F['check_fit'](ops(),quote,p,{'preflight':pf})
    directories()
    source_ref=I['save'](STATE/'admitted/source-containment.json',dict(source,operator_release=release_ref,producer_control_release=release['producer_control_release']))
    fit_ref=I['save'](STATE/'admitted/full-roster-fit.json',dict(quote=quote_ref,fit=current))
    admission=T['admission'](p,pf,preflight,release_ref,quote_ref,quote,remote,source_ref,fit_ref,boot,int(time.time()),release['producer_control_release'])
    admission_ref=I['save'](STATE/'admitted/admission.json',admission)
    node=T['node_plan'](p,admission_ref,admission);node_ref=I['save'](STATE/'admitted/node_plan.json',node)
    bindings=[dict(kind='metadata',destination=r['path'],**r,**I['identity'](r['path'])) for r in (admission_ref,node_ref)]
    scope=T['startup'](p,accepted,source['actor'],release['retained231_99958116']['mount_helper'],
        admission_ref,admission,node_ref,bindings,boot,host,I['namespace']('/proc/1/ns/net'))
    scope_ref=I['save'](STATE/'admitted/startup.json',scope)
    ready=None;guard_started=False;token_ref=None;node_observed=False;token_release_attempted=False
    try:
        I['run']('systemd-run','--quiet','--unit='+UNIT,*['--property='+k+'='+v for k,v in scope['properties'].items()],
            *['--setenv='+k+'='+v for k,v in scope['environment'].items()],
            '--','/usr/bin/python3','-IB',scope['actor']['path'],'bootstrap',scope_ref['sha256'],timeout=30)
        ready=I['until'](actor_owner,10);assert ready['private_mount_namespace']!=host
        plan=I['save'](STATE/'guard-plan.json',dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=UNIT,
            invocation_id=ready['invocation_id'],filesystem='/home/ubuntu',minimum_free_bytes=admission['minimum_free_bytes'],
            worker_root=str(ROOT),maximum_root_physical_bytes=20<<30,maximum_worker_vmas=3500000,
            receipt_directory=str(STATE/'guard-receipts')))
        guard_started=True;L['guard_start'](plan)
        sample_ref,sample=I['until'](L['first_guard'],20)
        I['success'](GUARD,sample['guard_invocation_id'],boot)
        held=F['check_fit'](ops(),quote,p,{'preflight':pf},held=True)
        released=I['save'](STATE/'guard-release-fit.json',dict(schema='foundation-epoch231-hourly-guard-release-fit-v1',
            invocation_id=ready['invocation_id'],roster=quote_ref,guard_plan=plan,node_plan=node_ref,fit=held,publication_authorized=False))
        token_release_attempted=True
        token_ref=TOKEN['token'](admission_ref,ready,plan,sample_ref,sample,scope)
        running=I['until'](lambda:actual_node(ready,accepted['node_exec_binding']),20)
        node_observed=True
        bootstrap=I['ref'](STATE/'bootstrap-proof'/(ready['invocation_id']+'.json'));proof=read(bootstrap)
        assert proof['scope_sha256']==scope_ref['sha256'] and proof['pid']==ready['pid']
        assert proof['invocation']==ready['invocation_id'] and proof['guarded_token']==token_ref
        body=T['registration'](p,running['owner'],admission_ref,node_ref,plan,sample_ref,token_ref,released,scope_ref,bootstrap,release_ref,release['producer_control_release'])
        raw=(Path('/proc')/str(ready['pid'])/'stat').read_text().rsplit(') ',1)[1].split()
        body['process_start_ticks']=int(raw[19]);assert body['process_start_ticks']>0
        registration=I['save'](STATE/'cadence-registration.json',body)
        collector=release['retained231_99958116']['collector']
        props=dict(Type='exec',AllowedCPUs='27',CPUAffinity='27',MemoryMax=str(2<<30),MemorySwapMax='0',
            OnSuccess=T['DISPATCH'],RuntimeMaxSec='32700',Restart='no',TasksMax='32',LimitCORE='0',UMask='0077',
            ProtectSystem='strict',ProtectHome='read-only',PrivateNetwork='yes',NoNewPrivileges='yes',ReadWritePaths=str(STATE))
        I['run']('systemd-run','--quiet','--unit='+WATCHER,*['--property='+k+'='+v for k,v in props.items()],
            '--',collector['path'],'monitor-hourly231-99958116-retained-terminal',registration['sha256'],timeout=20)
        watcher=I['props'](WATCHER,['ActiveState','InvocationID','MainPID'])
        assert watcher['ActiveState']=='active' and int(watcher['MainPID'])>0
        I['save'](STATE/'terminal-watcher.json',dict(schema='foundation-epoch231-hourly-terminal-watcher-v1',unit=WATCHER,
            registration=registration,artifact=collector,watcher=watcher,acceptance=release['native_builds']['collector'],
            private_verification_installed=I['ref'](C['VERIFY']/'installation.json'),publication_authorized=False))
        return registration
    except BaseException as error:
        failure=T['failure_state'](ready,scope_ref,admission_ref,token_ref,node_observed,error,token_release_attempted)
        try:
            # A failed startup cannot authorize a verifier: no accepted terminal exists.
            if not I['closed'](WATCHER):I['run']('systemctl','stop',WATCHER,timeout=30)
            closure=L['physical_close'](ready,guard_started)
        except BaseException as closing:
            I['save'](STATE/'startup-closure-failure.json',dict(failure=failure,error=str(closing),protection_retirement_verified=False),0o400)
            raise
        I['save'](STATE/'failed-startup.json',dict(failure=failure,closure=closure,publication_authorized=False),0o400)
        raise

def main():
    assert __debug__ and os.geteuid()==0 and len(sys.argv)==3 and sys.argv[1] in ('check','quote','launch')
    if sys.argv[1]=='launch':startup_scope()
    reference,release=B['producer_release'](sys.argv[2])
    p,pf,preflight,accepted,source=assets(release);empty=layout()
    if sys.argv[1]=='check':
        print(json.dumps(dict(profile=C['PROFILE'],preflight=pf,static_scope_verified=True,admission_issued=False,worker_started=False)))
        return
    folder=C['V']/('horizon262-foundation-roster-231-99958116-launch-'+str(time.time_ns()))
    quote_ref=json.loads(I['run'](release['producer_roster']['path'],folder,T['FLAG'],timeout=90));quote=read(quote_ref)
    assert quote_ref==I['ref'](folder/'roster.json')
    fleet=read(quote['fleet']);remote,=[r for r in fleet['inventory']['entries'] if r['epoch']==231]
    assert remote['state']=='missing'
    F['check_fit'](ops(),quote,p,{'preflight':pf})
    if sys.argv[1]=='quote':print(json.dumps(dict(quote=quote_ref,replay_admitted=False)));return
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert B['producer_release'](sys.argv[2])==(reference,release)
        assert empty==layout();assets(release)
        print(json.dumps(start(reference,release,p,pf,preflight,accepted,source,quote_ref,quote,remote)))
if __name__=='__main__':main()
