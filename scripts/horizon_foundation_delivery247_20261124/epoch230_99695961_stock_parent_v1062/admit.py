"""Independent, sequential E230 clone, compiler and readback admissions. No replay operation."""
from contextlib import contextmanager
from pathlib import Path
import argparse
import fcntl
import json
import os
import runpy
import subprocess
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
A=runpy.run_path(str(HERE/'cache.py'))
R=runpy.run_path(str(HERE/'readback.py'))
P=runpy.run_path(str((HERE if HERE==C['CONTROL'] else HERE.with_name('epoch230_99695961_stock_after229_v1063'))/'fit.py'))
I=runpy.run_path(str((HERE if HERE==C['CONTROL'] else HERE.with_name('epoch231_99958116_launcher_v4'))/'operator_io.py'))
ROLES=C['ROLES']
V=C['V']
FIELDS=('Id','ActiveState','MainPID','ControlPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax',
        'MemorySwapMax','TasksMax','NRestarts','Restart','KillMode','NoNewPrivileges','LoadState','SubState','Job','Result')
MAX_OUTPUT=4<<20


def save(path,data):
    return I['save'](path,data,0o400,0)


def once(path,data):
    if os.path.lexists(path):
        ref=I['ref'](path)
        assert I['read'](ref)==data and I['identity'](path)['mode']==0o400
        return ref
    return save(path,data)


@contextmanager
def lease():
    with C['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def configure(role,allocation):
    """Change the exact candidate debit only. Never alter membership or incumbent debits."""
    b=C['budget'](role,allocation)
    C.update(b)
    target=P['C']
    for key in ('BASE','MASK','CPUS','PHYSICAL','SOURCE','V'):
        assert C[key]==target[key]
    target.update(b,ROOT=C['ROOT'])
    assert P['live'].__globals__['C'] is target
    return dict(ram=b['RAM'],persistent=b['DISK'],duration=b['LIMIT'],headroom=b['CUSTODY'],service=b['SERVICE_RAM'])


def properties(role):
    folder=C['state'](role)
    opts=['User=root','Group=root','AllowedCPUs='+C['MASK'],'CPUAffinity='+C['MASK'],
        'MemoryMax='+str(C['SERVICE_RAM']),'MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(C['LIMIT']),
        'UMask=0077','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
        'PrivateNetwork=yes','PrivateDevices=yes','CapabilityBoundingSet=CAP_DAC_READ_SEARCH','Restart=no',
        'KillMode=control-group','OOMPolicy=kill','RestrictSUIDSGID=yes']
    if role=='clone':
        opts+=['ReadWritePaths='+str(C['IMAGE'].parent),'LimitFSIZE='+str(12<<30)]
    elif role=='compiler':
        opts+=['TemporaryFileSystem=/tmp:size=8G,noswap,nodev,nosuid,mode=1777',
            'MountImages='+str(C['IMAGE'])+':/work:nosuid,nodev','ReadWritePaths=/work',
            'ReadWritePaths='+str(folder/'output'),'LimitFSIZE=2147483648']
    else:assert role=='readback'
    return opts


def command(role,admission):
    assert admission==C['pin'](C['state'](role)/'admission.json',admission['sha256'])
    return ['/usr/bin/systemd-run','--quiet','--service-type=exec','--wait','--pipe',
        '--unit='+C['unit'](role),*['--property='+opt for opt in properties(role)],
        '--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+admission['sha256'],'--','/usr/bin/python3','-IB',
        str(C['CONTROL']/'entry.py'),role]


def manager(role,row):
    unit=C['unit'](role)
    assert row.keys()==set(FIELDS)
    assert row['Id']==unit and row['ControlGroup']=='/system.slice/'+unit
    assert C['fixed'](row['InvocationID'],32) and int(row['MainPID'])>1 and row['ControlPID']=='0'
    assert (row['ActiveState'],row['LoadState'],row['SubState'],row['Job'])==('active','loaded','running','')
    assert row['NRestarts']=='0' and row['Result']=='success' and row['Restart']=='no'
    assert row['KillMode']=='control-group' and row['NoNewPrivileges']=='yes'
    assert row['AllowedCPUs']==C['MASK'] and row['TasksMax']=='160'
    assert row['MemoryMax']==str(C['SERVICE_RAM']) and row['MemorySwapMax']=='0'
    return row


def inert(role):
    p=I['props'](C['unit'](role),list(FIELDS))
    if p['LoadState']=='not-found' or p['ActiveState']=='activating' or p.get('Job'):return None
    return manager(role,p)


def runtime(role,run):
    unit=C['unit'](role)
    escaped=''.join(c if c.isalnum() else '_'+format(ord(c),'02x') for c in unit)
    value=run('/usr/bin/busctl','--system','get-property','org.freedesktop.systemd1',
        '/org/freedesktop/systemd1/unit/'+escaped,'org.freedesktop.systemd1.Service','RuntimeMaxUSec')
    limit=C['LIMITS'][role][2]*1_000_000
    assert value=='t '+str(limit)
    return limit


def actor(role,owner):
    assert manager(role,owner)==owner
    p=Path('/proc')/owner['MainPID']
    ticks=lambda:int((p/'stat').read_text().rsplit(') ',1)[1].split()[19])
    before=ticks()
    assert (p/'cgroup').read_text().strip()=='0::'+owner['ControlGroup']
    assert os.sched_getaffinity(int(p.name))==set(C['CPUS'])
    assert (p/'exe').resolve(strict=True)==Path('/usr/bin/python3').resolve(strict=True)
    assert (p/'cmdline').read_bytes()==b'\0'.join(v.encode() for v in
        ('/usr/bin/python3','-IB',str(HERE/'entry.py'),role))+b'\0'
    uid=next(x.split()[1:] for x in (p/'status').read_text().splitlines() if x.startswith('Uid:'))
    assert uid==['0']*4
    namespace=I['namespace'](p/'ns/mnt')
    assert namespace!=I['namespace']('/proc/1/ns/mnt')
    assert ticks()==before>0 and inert(role)==owner
    return dict(owner=owner,start_ticks=before,private_namespace=namespace,runtime_max_usec=runtime(role,I['run']))


def still_current(census,fit,role,new_owner):
    """No widening after the fit. The inert interpreter is the only additional unit."""
    names=set(fit['owners'])|set(fit['guards'])|set(fit['auxiliary'])|{C['unit'](role)}
    prefix=('horizon-','epoch','foundation-','qa-','archive-','jetstreamer-','checkpoint-foundation-','gent-foundation')
    running={r.split()[0] for r in I['run']('systemctl','list-units','--type=service',
        '--state=running,activating','--plain','--no-pager','--no-legend').splitlines() if r.startswith(prefix)}
    assert C['unit'](role) in running and running<=names
    owners=dict(census['owners'])
    controller,=census['checkpoint_227_controllers']
    owners[P['CTRL']]=dict(systemd=controller,process_start_ticks=fit['registered_controller_227']['process_start_ticks'])
    assert set(owners)==set(fit['owners'])
    for unit,entry in owners.items():
        s=entry['systemd']
        keys=['Id','InvocationID','MainPID','ControlGroup','ActiveState','AllowedCPUs','MemoryMax','MemorySwapMax']
        assert I['props'](unit,keys)=={k:s[k] for k in keys}
        assert int((Path('/proc')/s['MainPID']/'stat').read_text().rsplit(') ',1)[1].split()[19])==entry['process_start_ticks']
    for g in census['periodic_guards'].values():
        assert I['props'](g['timer'],['ActiveState','InvocationID','Unit'])==dict(
            ActiveState='active',InvocationID=g['timer_invocation_id'],Unit=g['unit'])
        assert C['PHYSICAL'].isdisjoint(P['mask'](I['props'](g['unit'],['AllowedCPUs'])['AllowedCPUs']))
    for tid in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            mask=os.sched_getaffinity(int(tid.name))
            if len(mask)==128 or mask.isdisjoint(C['PHYSICAL']) or not (tid/'cmdline').read_bytes():continue
            assert tid.name==new_owner['MainPID'] and mask==set(C['CPUS'])
            assert (tid/'cgroup').read_text().strip()=='0::'+new_owner['ControlGroup']
        except (FileNotFoundError,ProcessLookupError):
            continue
    cap=census['capacity']
    mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
    fs=os.statvfs(C['ROOT'])
    required=cap['required_remaining_memory_bytes']+C['RAM']+fit['held_and_auxiliary_ram_bytes']
    disk=cap['required_disk_bytes']+C['DISK']+fit['extra_266_disk']
    assert min(mem,cap['available_memory_bytes'])>=required
    assert min(fs.f_bavail*fs.f_frsize,cap['available_disk_bytes'])>=disk


def control():
    b,reference,seal=C['envelope'](I)
    assert b['donor']==A['metadata'](I['read'])
    C['worker_kit'](I)
    return b,reference,seal


def checked_budget(role,image):
    return configure(role,image['allocated_bytes'] if role=='compiler' else 0)


def output_proof(role,row,a,owner,admission,permit):
    assert row['admission']==admission and row['start']==permit
    assert row['unit']==a['unit']==owner['Id'] and row['role']==role
    assert row['iid']==owner['InvocationID'] and row['pid']==int(owner['MainPID'])
    assert row['policy']==a['policy']==C['POLICY']
    assert 0<row['elapsed_ns']<C['LIMIT']*10**9
    return row['result']


def receipt(role,kit,finish=False):
    """Reconcile current closed-unit metadata, sealed controls, historical owner snapshot and exact output."""
    b,reference,seal=kit
    f=C['state'](role)
    unit=C['unit'](role)
    read=I['read']
    ref=I['ref']
    assert I['closed'](unit)
    admission=ref(f/'admission.json')
    a=read(admission)
    assert a['schema']=='foundation-e230-parent-admission-v1'
    assert a['policy']==C['POLICY'] and (a['binding'],a['seal'])==(reference,seal)
    assert a['role']==role and a['unit']==unit and a['boot']==P['BOOT']
    assert a['catalog']==b['catalog']==C['EXPECTED'] and a['source_revision']==C['BUILD']
    assert a['donor']==b['donor'] and a['native_release']==P['RELEASE']
    assert a['budget']==checked_budget(role,a['image']) and a['properties']==properties(role)
    permit=ref(f/'start.json')
    v=read(permit)
    assert v['unit']==unit and v['admission']==admission and v['argv']==command(role,admission)
    assert v['start_ticks']>0 and v['private_namespace']['inode']>0
    assert v['runtime_max_usec']==C['LIMIT']*1_000_000
    owner=manager(role,v['owner'])
    report=P['report'](a['report']['completion'],read)
    assert a['report']==report
    census=read(a['census'])
    P['confirm'](I,census,report,a['fit'],saved=True)
    assert a['created']<=v['authorized']
    for ts in (a['created'],v['authorized']):P['fresh'](census,report,ts)
    iid=owner['InvocationID']
    cursor=I['success'](unit,iid,a['boot'])
    exited=int(cursor['__REALTIME_TIMESTAMP'])/1e6
    assert v['authorized']<=exited<=report['deadline'] and cursor['__CURSOR']
    end=ref(f/'exit.json')
    status=read(end)
    assert status==dict(admission=admission,exit=0,output=ref(f/'output.json'),stderr=ref(f/'stderr.log'))
    row=read(status['output'],limit=MAX_OUTPUT)
    result=output_proof(role,row,a,owner,admission,permit)
    image=artifact=None
    expected=a['worker']
    if role=='clone':
        assert a['image']==C['SEED_FIELDS'] and expected is None and a['clone'] is a['compiler'] is None
        image=A['check_copy'](result,b['donor'])
        if finish:
            assert A['donor']()==a['image']
            assert A['inspect'](image) and result['clean_check']
            assert list(C['IMAGE'].parent.iterdir())==[C['IMAGE']]
    else:
        assert C['worker'](I,expected['acceptance'])==expected
        assert a['clone']==ref(C['state']('clone')/'accepted.json')
        clone=read(a['clone'])
        assert clone['role']=='clone' and clone['physical_drain'] and clone['result']['image']==clone['image']
        assert all(a['image'][k]==clone['image'][k] for k in ('device','inode','links','uid','gid','mode','bytes','path'))
        if role=='compiler':
            assert a['compiler'] is None and a['image']==clone['image']
            artifact=R['output'](result,expected,iid,C['catalog'](I))
            image=A['blocks'](C['IMAGE'])
            assert all(a['image'][k]==image[k] for k in ('device','inode','links','uid','gid','mode','bytes','path'))
            if finish:A['consumers'](image)
        else:
            assert role=='readback'
            assert a['compiler']==ref(C['state']('compiler')/'accepted.json')==result['compiler']
            previous=read(a['compiler'])
            assert previous['role']=='compiler' and previous['physical_drain'] is True
            assert previous['image']==a['image']==result['image']==A['blocks'](C['IMAGE'])
            assert previous['iid']==result['iid'] and previous['worker']==result['worker']==expected
            artifact=R['output'](previous['result'],expected,previous['iid'],C['catalog'](I))
            assert artifact==previous['artifact']==result['artifact']
            assert result['tests']==C['TESTS'] and result['features']==[]
            assert result['probes']==[x[0] for x in C['probes'](C['catalog'](I))]
            assert result['registry']==C['REGISTRY'] and result['total_products']>900
            assert result['uuid']==C['IMAGE_UUID'] and result['fsck'] and result['private_source']==C['BUILD']
            assert result['watches']['native_registered_checkout_inputs']['Cargo.lock']==C['CARGO']
            assert result['namespace_pending'] is True and not result['historical_cause_proven']
            assert result['publication_authorized'] is result['replay_admitted'] is False
            assert C['fixed'](result['map_sha256']) and C['fixed'](result['depfile'])
            image=result['image']
            if finish:A['consumers'](image)
    assert I['closed'](unit)
    body=dict(schema='foundation-e230-stock-parent-accepted-v1',role=role,unit=unit,iid=iid,
        boot=a['boot'],admission=admission,start=permit,output=status['output'],exit=end,result=result,
        seal=seal,binding=reference,catalog=b['catalog'],prior_clone=a['clone'],prior_compiler=a['compiler'],
        source=C['BUILD'],operator=b['operator_revision'],pid1_success_cursor=cursor['__CURSOR'],
        finished=exited,physical_drain=True,image=image,artifact=artifact,worker=expected,
        namespace_pending=True,parent_qualified=role=='readback',policy=C['POLICY'])
    path=f/'accepted.json'
    if finish:return once(path,body)
    accepted=ref(path)
    assert read(accepted)==body
    return accepted


def prerequisites(role,kit,worker_sha):
    read=I['read']
    result=dict(worker=None,clone=None,compiler=None,image=C['SEED_FIELDS'],donor=kit[0]['donor'])
    if role=='clone':
        assert worker_sha is None and not os.path.lexists(C['IMAGE'])
    else:
        assert worker_sha
        expected=C['pin'](C['ACCEPTANCE'],worker_sha)
        result['worker']=C['worker'](I,expected)
        result['clone']=receipt('clone',kit)
        result['image']=read(result['clone'])['image']
        if role=='readback':
            result['compiler']=receipt('compiler',kit)
            previous=read(result['compiler'])
            assert previous['worker']==result['worker'] and previous['prior_clone']==result['clone']
            result['image']=previous['image']
    result['budget']=checked_budget(role,result['image'])
    return result


def pending(role,report_ref,kit,worker_sha):
    assert all(not os.path.lexists(C['state'](r)) for r in ROLES[ROLES.index(role):])
    I['absent_units']([C['unit'](role)])
    prior=prerequisites(role,kit,worker_sha)
    report=P['report'](report_ref,I['read'])
    C['window'](report['deadline'],time.time())
    verified=P['checked_controls'](I)
    assert I['ref'](verified[1]['roster']['path'])==verified[1]['roster']
    if role!='clone':
        cat=C['catalog'](I)
        C['tools'](cat)
        C['checkout'](I['read'](C['pin'](HERE/'parent-sources.json',cat['source']['sha256'])),cat)
    C['window'](report['deadline'],time.time())
    return prior,report,verified


def execute(role,report_ref,kit,worker_sha):
    prior,report,verified=pending(role,report_ref,kit,worker_sha)
    folder=C['state'](role)
    unit=C['unit'](role)
    scratch=V/('horizon262-foundation-roster-'+C['SERIES']+'-'+role+'-'+str(time.time_ns()))
    assert not os.path.lexists(scratch)
    roster=verified[1]['roster']
    native=json.loads(I['run'](roster['path'],scratch,'--active-census-ready-226',timeout=120))
    assert native==C['pin'](scratch/'roster.json',native['sha256'])
    census=I['read'](native)
    with lease():
        assert control()==kit and prerequisites(role,kit,worker_sha)==prior
        I['absent_units']([unit])
        fit=P['live'](I,census,report,verified)
        if role=='clone':
            assert A['donor']()==prior['image']
        else:
            assert A['inspect'](prior['image'])
        P['fresh'](census,report,time.time())
        I['mkdir'](folder,mode=0o700)
        if role=='clone':I['mkdir'](C['IMAGE'].parent)
        if role=='compiler':I['mkdir'](folder/'output')
        a=dict(schema='foundation-e230-parent-admission-v1',role=role,unit=unit,
            binding=kit[1],seal=kit[2],catalog=C['EXPECTED'],source_revision=C['BUILD'],
            native_release=P['RELEASE'],census=native,fit=fit,report=report,policy=C['POLICY'],
            properties=properties(role),boot=P['BOOT'],created=time.time(),**prior)
        P['fresh'](census,report,a['created'])
        entry=save(folder/'admission.json',a)
        argv=command(role,entry)
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            holder=I['until'](lambda:inert(role),20)
            checked=actor(role,holder)
            still_current(census,fit,role,holder)
            assert actor(role,holder)==checked and I['read'](native)==census
            assert P['report'](report_ref,I['read'])==report
            assert C['envelope'](I,owner=False)==kit
            if role=='clone':assert A['stamp'](C['SEED'])==a['image']
            else:
                assert I['ref'](a['worker']['worker']['path'])==a['worker']['worker']
                assert I['identity'](a['worker']['worker']['path'])==a['worker']['identity']
                for k in ('device','inode','links','uid','gid','mode','bytes','path'):
                    assert A['blocks'](C['IMAGE'])[k]==a['image'][k]
            P['confirm'](I,census,report,fit)
            now=time.time()
            P['fresh'](census,report,now)
            save(folder/'start.json',dict(checked,admission=entry,unit=unit,authorized=now,argv=argv))
        except BaseException:
            out,err=process.communicate(timeout=C['LIMIT']+120)
            save(folder/'startup-failure.json',dict(unit=unit,admission=entry,exit=process.returncode,
                stdout=save(folder/'failed-stdout.log',out),stderr=save(folder/'failed-stderr.log',err)))
            raise
    print(json.dumps(dict(unit=unit,invocation=holder['InvocationID'],admission=entry)),flush=True)
    out,err=process.communicate(timeout=C['LIMIT']+120)
    assert len(out)<=MAX_OUTPUT and len(err)<=8<<20
    if process.returncode!=0:
        detail=save(folder/'failure.json',dict(unit=unit,exit=process.returncode,admission=entry,
            stdout=save(folder/'failed-stdout.log',out),stderr=save(folder/'failed-stderr.log',err)))
        raise RuntimeError(str(detail))
    assert out==C['encode'](json.loads(out))
    save(folder/'exit.json',dict(admission=entry,exit=0,output=save(folder/'output.json',out),
                                 stderr=save(folder/'stderr.log',err)))
    with lease():
        assert control()==kit
        return receipt(role,kit,finish=True)


def main():
    assert os.getuid()==os.geteuid()==0 and HERE==C['CONTROL']
    args=argparse.ArgumentParser()
    args.add_argument('action',choices=('check','run','finish','verify'))
    args.add_argument('role',choices=ROLES)
    args.add_argument('--completion',nargs=2,metavar=('PATH','SHA256'))
    args.add_argument('--worker',help='Actual accepted worker receipt SHA-256')
    a=args.parse_args()
    kit=control()
    if a.action in ('finish','verify'):
        assert not a.completion and not a.worker
        with lease():
            for earlier in ROLES[:ROLES.index(a.role)]:receipt(earlier,kit)
            result=receipt(a.role,kit,finish=a.action=='finish')
    else:
        assert a.completion
        r=C['pin'](*a.completion)
        if a.action=='check':
            prior,cut,_=pending(a.role,r,kit,a.worker)
            result=dict(prior=prior,report=cut,no_fit=True)
        else:result=execute(a.role,r,kit,a.worker)
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
