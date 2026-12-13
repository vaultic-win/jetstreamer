"""Run a single, guarded, postincident V4 view and copied-worker test."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'admission.py'))
R=runpy.run_path(str(HERE/'receipts.py'))
C,H,I,KIT=(A[k] for k in ('C','H','I','KIT'))
M,HOST,TRACE,ROOT,UNIT,GUARDS=(C[k] for k in ('M','HOST','TRACE','VISIBLE','UNIT','GUARDS'))
OBS=KIT/'observer'
GUARD=KIT/'guard'
BOOT=C['BOOT']
ABSENT=('guard','observer','bootstrap-proof','fit.json','scope.json','verified-drain.json','before.json',
        'during.json','before-guard.json','during-guard.json','guard-plan.json','consumed-fixture-root',
        'consumed-trace-placeholder')


def settings(layout):
    assert layout['unit']==UNIT
    inputs=C['bindings'](layout)
    index='ledger/compact-indexes'
    readonly=[f'{HOST}:{HOST}:norbind',f'{HOST/index}:{ROOT/index}:norbind']+[r['path']+':'+r['destination']+':norbind' for r in inputs]
    env=['Environment='+k+'='+v for k,v in sorted(layout['environment'].items())]
    return env+['Type=exec','RemainAfterExit=yes','User=0','Group=0','PrivateMounts=yes','MountFlags=private','PrivateNetwork=yes',
                'CapabilityBoundingSet='+M['CAPABILITY_NAMES'],'AmbientCapabilities='+M['CAPABILITY_NAMES'],
                'AllowedCPUs=0','CPUAffinity=0','MemoryMax=2G','MemorySwapMax=0','RuntimeMaxSec=90','TasksMax=48',
                'KillMode=control-group','OOMPolicy=kill','Restart=no','UMask=0077','NoNewPrivileges=yes',
                'ProtectSystem=strict','ProtectHome=read-only','PrivateDevices=yes','LimitFSIZE=16M',
                'UnsetEnvironment=HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL',
                f'BindPaths={HOST}:{ROOT}:norbind {HOST}/trace:{TRACE}:norbind',
                'BindReadOnlyPaths='+' '.join(readonly),
                f'ExecPaths={ROOT}','NoExecPaths='+str(HOST)+' /tmp /var/tmp '+' '.join(r['destination'] for r in inputs),
                f'ReadOnlyPaths={HOST} {ROOT/index} /tmp /var/tmp',
                f'ReadWritePaths={KIT}/bootstrap-proof {OBS} {ROOT} {TRACE}']


def guard_settings():
    return ['Type=exec','User=0','Group=0','AllowedCPUs=6','CPUAffinity=6','MemoryMax=1G','MemorySwapMax=0',
            'RuntimeMaxSec=20','PrivateMounts=yes','MountFlags=private','ProtectHome=read-only','ProtectSystem=strict',
            f'BindReadOnlyPaths={HOST}:{ROOT}:norbind',f'ReadWritePaths={GUARD}','Restart=no','UMask=0077']


def systemd(unit,properties,*args,wait=False):
    assert unit in (UNIT,*GUARDS) and wait==(unit in GUARDS)
    I['run']('systemd-run','--quiet',*(['--wait'] if wait else []),'--unit='+unit,
             *('--property='+line for line in properties),'--','/usr/bin/python3','-IB',KIT/'actor.py',*args,timeout=30)


def old_units():
    keys=['Id','MainPID','NRestarts','ControlGroup','ControlPID','Job','InvocationID','Result','ExecMainStatus','ActiveState','SubState']
    table={n:I['props'](n,keys) for n in H['FAILED'].keys()|H['INACTIVE']}
    H['observed_units'](table)
    for name,row in table.items():
        assert row['ControlPID']=='0' and not row['Job'] and I['closed'](name)
    assert I['props'](H['TIMER'],['Id','ActiveState','Job'])==dict(Id=H['TIMER'],ActiveState='inactive',Job='')
    return table


def prior_drained():
    for version,prior in (('-v3',C['refusal'](I['read'])),('-v2',I['read'](C['EARLIER']))):
        for unit,desc in prior['units'].items():
            assert I['props'](unit,list(desc['identity']))==desc['identity']
            assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
        I['absent_units']((GUARDS[1].replace('-v4',version),))
        assert I['identity'](prior['copy']['path'])==prior['identity']
        assert I['ref'](prior['copy']['path'])==prior['copy']
    return C['REFUSAL']


def vacant():
    prior_drained()
    I['absent_units']((UNIT,*GUARDS,*C['PRODUCTION']))
    assert not any(os.path.lexists(p) for p in (HOST,TRACE,C['STATE'],*(KIT/k for k in ABSENT)))
    for p in [ROOT,ROOT/'ledger/compact-indexes',*(ROOT/x for x in M['DESTINATIONS'])]:
        # Do not rely on systemd creating a destination inside archived evidence.
        assert p.resolve(strict=True)==p
    return old_units()


def checked(sha):
    ref=C['at'](KIT/'request.json',sha)
    request=I['read'](ref)
    assert request['prior_refusal']==prior_drained()
    seal=I['ref'](KIT/'deployment-seal-receipt.json')
    hashes=R['seal_fields'](request,ref,I['read'](seal))
    root=Path(request['source_tree'])
    expected,bridge,tip=A['published'](root,request['revision'])
    assert expected==request['operator_hashes'] and bridge==request['bridge']
    for name,digest in hashes.items():
        assert A['trusted'](KIT/name)==C['at'](KIT/name,digest)
    assert H['summary']()==request['history'] and C['old_host']()==request['old_host']
    old=H['validate']()
    C['held'](old)
    assert request['profile']==C['layout'](old)
    return ref,request,seal,root,tip


def skeleton():
    I['mkdir'](HOST,1000,1000)
    for n in ('ledger','scratch','state','output','trace'):
        I['mkdir'](HOST/n,1000,1000)
    for n in ('ledger/compact-indexes','ledger/compact-indexes/229'):
        I['mkdir'](HOST/n,0,0,0o555)
    for n in M['DESTINATIONS']:
        (HOST/n).touch(mode=0o400,exist_ok=False)
    I['mkdir'](TRACE,1000,1000)
    I['mkdir'](GUARD)
    I['mkdir'](OBS,1000,1000)
    I['mkdir'](KIT/'bootstrap-proof',0,1000,0o2750)
    return dict(host_identity=I['namespace'](HOST),trace_identity=I['namespace'](HOST/'trace'),
                placeholder=I['namespace'](TRACE),directories=C['fresh_directories'](HOST))


def owner():
    fields=['ActiveState','SubState','InvocationID','MainPID','AllowedCPUs','ControlGroup',
            'MemoryMax','MemorySwapMax','Restart','NRestarts']
    return R['owner_fields'](I['props'](UNIT,fields))


def closed(unit,iid):
    assert I['closed'](unit) and I['props'](unit,['ActiveState'])==dict(ActiveState='inactive')
    return I['success'](unit,iid,BOOT)['__CURSOR']


def received(name,timeout):
    path=OBS/(name+'.json')
    I['until'](path.exists,timeout)
    info=I['identity'](path)
    assert info['mode']==0o400 and info['uid']==info['gid']==1000 and 0<info['size']<=128<<10
    ref=I['ref'](path)
    data=I['read'](ref,1000)
    receipt=C['record'](KIT/(name+'-attested.json'),data,0o400)
    assert receipt['sha256']==ref['sha256']
    return receipt,data


def watch(phase,scope,s,ready,m,plan,child=None):
    unit=GUARDS[int(phase=='during')]
    assert owner()==m and (child is None)==(phase=='before')
    systemd(unit,guard_settings(),'guard',scope['sha256'],plan['sha256'],phase,wait=True)
    alias=I['ref'](GUARD/('alias-'+phase+'.json'))
    a=I['read'](alias)
    iid=C['exact'](a['invocation'],32)
    assert a['scope_sha256']==scope['sha256'] and a['unit']==unit and a['plan']==plan
    assert a['namespace'] not in (ready['namespace'],s['host_mount_namespace'])
    assert a['view']['host_identity']==s['host_identity'] and a['view']['root']['target']==str(ROOT)
    assert 'ro' in a['view']['root']['flags']
    path=GUARD/('sample-'+iid+'.json')
    info=I['identity'](path)
    assert info['mode']==0o600 and info['uid']==0 and 0<info['size']<=1<<20
    original=I['ref'](path)
    sample=I['save'](KIT/(phase+'-guard.json'),path.read_bytes())
    assert I['ref'](path)==original and sample['sha256']==original['sha256']
    data=C['guard_sample'](I['read'](sample),s,m,plan,child)
    assert data['guard_invocation_id']==iid and time.time()-12<=data['recorded_unix_seconds']<=time.time()
    cursor=closed(unit,iid)
    assert owner()==m
    release=C['record'](KIT/(phase+'.json'),dict(ready=ready,plan=plan,sample=sample,child=child))
    return dict(unit=unit,invocation=iid,pid1_success_cursor=cursor,original=original,alias=alias,release=release)


def probe(scope,s):
    systemd(UNIT,settings(s['profile']),'bootstrap',scope['sha256'])
    iid=I['props'](UNIT,['InvocationID'])['InvocationID']
    try:
        C['exact'](iid,32)
        rr,ready=received('ready',20)
        m=owner()
        pid=ready['pid']
        assert ready['invocation']==m['InvocationID']==iid and pid==int(m['MainPID'])
        proc=Path('/proc')/str(pid)
        actor=runpy.run_path(str(KIT/'actor.py'))
        assert ready['scope_sha256']==scope['sha256'] and ready['ticks']==actor['ticks'](proc)
        assert ready['namespace']==I['namespace'](proc/'ns/mnt')
        M['assert_dropped_credentials'](M['parse_status']((proc/'status').read_text()))
        assert ready['view']==C['actor_view'](s,proc)
        assert s['directories']==C['fresh_directories'](ROOT,proc)
        assert ready['remount']==I['ref'](KIT/'bootstrap-proof/remount.json')
        M['validate_proof'](I['read'](ready['remount']),s,scope['sha256'],iid,pid,ready['namespace'])
        plan=C['record'](KIT/'guard-plan.json',C['guardspec'](s,iid))
        g=s['profile']['guard']
        static=json.loads(I['run'](g['path'],plan['path'],'--plan-sha256',plan['sha256'],
                                   '--self-sha256',g['sha256'],'--validate-plan-only'))
        assert static['validated'] is True and static['plan_sha256']==plan['sha256'] and static['unit']==UNIT
        before=watch('before',scope,s,ready,m,plan)
        cr,child=received('child',6)
        R['child_fields'](child,s,ready)
        assert I['identity'](C['PROBE_HOST'])==child['copy']['identity']
        live=Path('/proc')/str(child['pid'])
        assert actor['ticks'](live)==child['start_ticks']
        assert I['namespace'](live/'ns/mnt')==ready['namespace']
        assert (live/'cgroup').read_text().strip()=='0::/system.slice/'+UNIT
        status=M['parse_status']((live/'status').read_text())
        M['assert_dropped_credentials'](status)
        assert int(status['PPid'])==pid and (live/'exe').samefile(C['PROBE_HOST'])
        during=watch('during',scope,s,ready,m,plan,child)
        result,r=received('result',7)
        R['execution'](r,child,ready,before['release'],during['release'],s)
        keys=['ActiveState','SubState','InvocationID','Result','ExecMainStatus','MainPID']
        exited=I['until'](lambda:(v if (v:=I['props'](UNIT,keys))['SubState']=='exited' else None),5)
        assert exited==dict(ActiveState='active',SubState='exited',Result='success',InvocationID=iid,ExecMainStatus='0',MainPID='0')
    finally:
        current=I['props'](UNIT,['InvocationID','ActiveState'])
        if current['ActiveState'] in ('active','activating','deactivating'):
            assert current['InvocationID']==C['exact'](iid,32)
            I['run']('systemctl','stop',UNIT)
    return dict(owner=m,ready=rr,child=cr,result=result,guards=[before,during],plan=plan,
                pid1_success_cursor=closed(UNIT,iid),static=static)


def retain(s,d):
    assert I['namespace'](HOST)==s['host_identity']!=H['OLD_ROOT'] and I['namespace'](TRACE)==s['placeholder']
    assert C['directory_fields'](HOST)==s['directories']
    assert I['namespace'](HOST/'trace')==s['trace_identity'] and not list(TRACE.iterdir())
    assert I['identity'](C['PROBE_HOST'])==I['read'](d['child'])['copy']['identity']
    assert I['ref'](C['PROBE_HOST'])['sha256']==H['WORKER_SHA']
    probe=C['PROBE_HOST'].relative_to(HOST)
    expected=set(map(Path,M['DESTINATIONS']))|{probe,*probe.parents,Path('ledger/compact-indexes/229'),
             Path('ledger/compact-indexes'),Path('ledger'),Path('state'),Path('output'),Path('trace')}
    for name in expected:
        path=HOST/name
        assert path.resolve(strict=True)==path
        if name==probe:
            continue
        if str(name) in M['DESTINATIONS']:
            assert I['identity'](path)['size']==0
        else:
            assert path.is_dir()
            assert {p.relative_to(HOST) for p in path.iterdir()}=={p for p in expected if p.parent==name and p!=name}
    result={}
    for key,path,name in [('retained_root',HOST,'consumed-fixture-root'),('retained_trace',TRACE,'consumed-trace-placeholder')]:
        identity=I['namespace'](path)
        C['noreplace'](path,KIT/name)
        assert I['namespace'](KIT/name)==identity and not os.path.lexists(path)
        result[key]=dict(path=str(KIT/name),identity=identity)
    return result


def qualify(sha):
    assert __debug__ and os.geteuid()==0 and HERE==KIT
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert cg.name==C['CONTROLLER'] and int((cg/'memory.max').read_text())==512<<20
    assert int((cg/'memory.swap.max').read_text())==0
    A['unpinned']()
    host=I['namespace']('/proc/1/ns/mnt')
    assert I['namespace']('/proc/self/ns/mnt')==host and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==BOOT
    ref,r,seal,root,tip=checked(sha)
    old=vacant()
    j=A['selected'](r,I['read'])
    pair=A['review'](j,r['report'],root,r['control_activation'])
    assert pair['original']['checked_source']==tip
    census,basis=A['census'](j,pair)
    with C['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert checked(sha)==(ref,r,seal,root,tip)
        assert A['review'](j,r['report'],root,r['control_activation'])==pair
        assert vacant()==old
        idle=[I['no_consumers'](HOST,TRACE),I['no_consumers'](ROOT,H['OLD_TRACE'])]
        fit=A['fit_then_pin'](lambda:A['price'](j,pair,basis))
        floor=basis['capacity']['required_disk_bytes']
        f=C['record'](KIT/'fit.json',dict(fit=fit,policy=C['policy'](),report=r['report'],release=r['release'],
                      pair=pair,census=census,minimum_free_bytes=floor,replay_admitted=False,publication_authorized=False),0o400)
        s=dict(schema='foundation-229-postincident-view-scope-v4',policy=C['policy'](),request=ref,fit=f,
               floor=floor,host_mount_namespace=host,profile=r['profile'],boot_id=BOOT,**skeleton())
        scope=C['record'](KIT/'scope.json',s)
        assert I['read'](scope)==s and os.sched_getaffinity(0)==C['CPUS']
        j['J']['fresh'](basis,time.time())
        A['window'](pair,time.time())
        d=probe(scope,s)
        ns=[I['read'](d['ready'])['namespace'],*(I['read'](g['alias'])['namespace'] for g in d['guards'])]
        closure=[I['no_consumers'](HOST,TRACE,n) for n in ns]
        I['no_consumers'](ROOT,H['OLD_TRACE'])
        assert C['old_host']()==r['old_host'] and old_units()==old
        C['held'](H['validate']())
        for g in d['guards']:
            assert g['original']==I['ref'](g['original']['path'])
            assert closed(g['unit'],g['invocation'])==g['pid1_success_cursor']
        assert closed(UNIT,d['owner']['InvocationID'])==d['pid1_success_cursor']
        retained=retain(s,d)
        doc=dict(d,**retained,schema='foundation-229-postincident-view-verified-drain-v4',unit=UNIT,seal=seal,
                 prior_refusal=prior_drained(),scope=scope,request=ref,old_host=C['old_host'](),failed_units_before_after=old,fit=f,
                 idle=idle,closure=closure,producer_drained=True,guard_drained=True,fixture_drained=True,
                 production_authorized=False,replay_admitted=False,publication_authorized=False,
                 reclaimed_bytes=0,capacity_credit_bytes=0)
        R['verify'](doc,I['read'])
        print(json.dumps(C['record'](KIT/'verified-drain.json',doc,0o400)))


if __name__=='__main__':
    qualify(*sys.argv[1:])
