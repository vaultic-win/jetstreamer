"""Test positive and negative focused-quote, peer and handler evidence without a live host."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'launch.py'))
B=runpy.run_path(str(HERE/'placement.py'))
R=runpy.run_path(str(HERE/'peer229.py'))
T=runpy.run_path(str(HERE/'test_launch.py'))
PROFILE=T['PROFILE']
RAM,DISK,CTRL=(B[k] for k in ('RAM','DISK','CTRL'))
FAIL=T['FAIL']


def price_example():
    owner=dict(systemd=dict(Id='alpha.service',MemoryMax=str(2<<30),MemorySwapMax='0'),
               process_start_ticks=49140,memory_current_bytes=1<<30)
    # Existing reserve includes the registered supervisor once, not twice.
    c=dict(fits=True,candidate_disk_bytes=DISK,required_disk_bytes=DISK+100,
           protected_existing_disk_bytes=100,checkpoint_227_controller_memory_bytes=512<<20,
           candidate_total_memory_bytes=RAM,combined_host_and_periodic_memory_reserve_bytes=8<<30,
           required_hard_memory_bytes=RAM+(10<<30),required_remaining_memory_bytes=RAM+(9<<30),
           host_total_memory_bytes=RAM+(14<<30),available_memory_bytes=RAM+(12<<30),
           available_disk_bytes=DISK+500)
    before=dict(capacity=c,owners={'alpha.service':owner},periodic_guards={'1':{'unit':'alpha-guard.service'}},
                candidate_held=False)
    after=deepcopy(before)
    after['owners'][CTRL]=dict(process_start_ticks=33434)
    mounts={'alpha.service':dict(active=True,application_ram_bytes=1<<30),
            'held.service':dict(active=False,application_ram_bytes=2<<30)}
    return dict(census=before,projected=after,profile=PROFILE,owners=('alpha.service',CTRL),
                guards=['alpha-guard.service'],mounts=mounts,charge=2<<30,supp_ram=512<<20,supp_disk=100,
                available={'MemTotal:':c['host_total_memory_bytes'],'MemAvailable:':c['available_memory_bytes']+1},
                actual_disk=DISK+450)


def peer_example():
    args,put=T['untrusted_start']()
    read=args['load']
    scope=args['scope']
    state=R['STATE']
    iid=args['ready']['invocation']
    plan=args['guard']['plan']
    started=put(state/'startup-release.json',A['startup_fields'](T['C'],**args))
    admission=put(state/'focused-admission.json',dict(profile=R['PROFILE'],preflight=R['PREFLIGHT'],
        first_slot=98978469,last_slot=99001853,admitted=True,publication_authorized=False,roster={'test':True}))
    release=put(state/'guard-release-fit.json',dict(startup_release=started,guard_plan=plan,invocation_id=iid,
                                                    roster=read(admission)['roster']))
    token=put(state/'tokens'/iid/'guard-admission.json',
              dict(guard_timer_invocation=args['timer']['InvocationID'],guard_plan=plan,admission=admission,
                   unit=R['UNIT'],invocation_id=iid))
    gid='d'*32
    first=dict(guard_invocation=gid,guard_success_cursor='s=example',timer=args['timer'],
               alias=put(state/'guard-alias'/(gid+'.json'),{}),sample=put(state/'guard-receipts'/('sample-'+gid+'.json'),{}),
               worker=dict(pid=7001,start_ticks=70001,parent_pid=3000,namespace=args['ready']['namespace'],
                           sha256=PROFILE['worker']['sha256'],allocated_bytes=1024,
                           relative_path='scratch/.historical-runtime/jetstreamer-historical-parent-a12B3c/bound-worker/historical-worker'))
    runner=dict(ActiveState='active',SubState='running',InvocationID=iid,MainPID='3000',NRestarts='0',
                LoadState='loaded',Result='success')
    row=A['registration'](args['s'],scope,PROFILE,args['ready'],args['guard'],token,admission,release,first,runner)
    registration=put(R['REG'],row)
    collector={'test':True}
    watch=put(R['WATCH'],dict(schema='foundation-epoch229-hourly-terminal-watcher-v1',unit=R['WATCHER'],
      registration=registration,publication_authorized=False,artifact=collector,watcher=dict(Id=R['WATCHER'],
       OnSuccess=R['DISPATCH'],ActiveState='active',SubState='running',NRestarts='0',MemoryMax=str(2<<30),
       MemorySwapMax='0',AllowedCPUs='7',InvocationID='e'*32,MainPID='8888',ControlGroup='/system.slice/'+R['WATCHER'])))
    bindings=dict(native={'test':1},collector={'test':2},fleet={'test':3},roster_release={'test':4})
    accepted=put(R['QUALIFIED'],dict(scope_bindings=bindings))
    deployment=dict(schema=A['RELEASE_SCHEMA'],admission_issued=False,publication_authorized=False,
        retained229_99001853_v5=dict(profile=R['PROFILE'],preflight=R['PREFLIGHT'],collector=collector),
        qualified_controls=accepted,native_release=bindings['roster_release'],native_builds=dict(
            roster=bindings['native'],collector=bindings['collector'],fleet=bindings['fleet']))
    # Synthetic documents here stand in for the later qualification only.
    def fixture(ref):
        if ref==R['PROFILE']:return deepcopy(PROFILE)
        if ref==row['release']:return deepcopy(deployment)
        return read(ref)
    return row,registration,watch,fixture


class Fit(unittest.TestCase):
    def test_full_reserve(self):
        example=price_example()
        self.assertEqual(B['cost'](**example),dict(hard_ram=1536<<20,available_ram=512<<20,disk=250))
        for name,value in [('owners',[CTRL]),('guards',[]),('charge',0),('charge',3<<30),
                           ('actual_disk',DISK),('supp_ram',2<<30),('supp_disk',500)]:
            with self.subTest(name=name):
                with self.assertRaises(FAIL):B['cost'](**dict(example,**{name:value}))
        for fld in ['required_hard_memory_bytes','candidate_total_memory_bytes','checkpoint_227_controller_memory_bytes',
                    'required_remaining_memory_bytes','required_disk_bytes','host_total_memory_bytes']:
            example=price_example()
            for v in ['census','projected']:example[v]['capacity'][fld]-=1
            with self.assertRaises(FAIL):B['cost'](**example)

    def test_time_and_completeness(self):
        c=dict(recorded_unix_seconds=100,completion={'stamp':'a'})
        f=dict(sampled=100,deadline=190,completion=c['completion'],margins={'disk':0,'hard_ram':1})
        B['fresh'](c,f,189.99)
        for clock,fit in [(99,f),(190,f),(170,dict(f,completion={})),(170,dict(f,deadline=170)),
                          (140,dict(f,margins={'ram':-1}))]:
            with self.assertRaises(FAIL):B['fresh'](c,fit,clock)

    def test_guard_service_may_exit_but_timer_must_match(self):
        owner=dict(Id='owner',MemoryMax='1024',InvocationID='a'*32)
        projected=dict(owners={'owner':dict(systemd=owner)},periodic_guards={'1':{'unit':'guard'}})
        check=B['permanent_owners']
        stable={'owner':owner}
        running=dict(stable,guard=dict(Id='guard'))
        for live in [stable,running]:
            self.assertEqual(check(projected,live,{'guard'}),stable)
        for live,timers in [(running,[]),(stable,{'foreign'}),({'guard':dict(Id='guard')},{'guard'}),
                (dict(stable,other=dict(Id='other')),{'guard'}),({'owner':dict(owner,MemoryMax='0')},{'guard'})]:
            with self.assertRaises(FAIL):check(projected,live,timers)

    def test_controller_identity(self):
        sample=price_example()
        before=sample['census']
        after=sample['projected']
        owner=dict(Id=CTRL,InvocationID='7'*32,MainPID='123',ActiveState='active',ControlGroup='/system.slice/'+CTRL,
                   MemoryMax=str(512<<20),AllowedCPUs='45',MemorySwapMax='0')
        witness=dict(invocations=[owner['InvocationID']],uids=['0']*4,cpus=[45],owner=owner,
                     process_start_ticks=921,end_start_ticks=921,cgroup='0::/system.slice/'+CTRL+'\n')
        before['checkpoint_227_controllers']=[owner]
        after['owners'][CTRL]=dict(systemd=owner,process_start_ticks=921)
        get=lambda item:dict(owner=owner,process_start_ticks=921)
        def invoke(witness=witness,after=after,get=get):
            B['controller_check'](before,after,witness,{'controller_launch':'receipt'},get)
        invoke()
        for key,bad in [('cpus',[44]),('end_start_ticks',920),('invocations',['8'*32]),('uids',['1000']*4),
                        ('cgroup','0::/wrong'),('owner',dict(owner,MainPID='9'))]:
            with self.assertRaises(FAIL):invoke(dict(witness,**{key:bad}))
        with self.assertRaises(FAIL):invoke(get=lambda r:dict(owner=owner,process_start_ticks=101))
        broken=deepcopy(after)
        broken['capacity']['required_hard_memory_bytes']-=512<<20
        with self.assertRaises(FAIL):invoke(after=broken)

    def test_report_shape(self):
        inventory=[dict(epoch=e,state='missing') for e in range(201,301)]
        stamp='2026-12-13T12:00:00Z'
        table={'done':dict(observer='obs',fleet='fleet'),'obs':dict(recorded_at_utc=stamp),
               'fleet':dict(first_epoch=201,last_epoch=300,inventory={'entries':inventory})}
        focused=dict(first_slot=98978469,first_recorded_slot=98978469,last_slot=99001853,
            candidate_cpus=list(range(6)),exclusive_online_cpus=sorted(B['PHYSICAL']),
            guard_cpu=6,control_cpu=7,candidate_memory_bytes=RAM,candidate_disk_bytes=DISK)
        census=dict(completion='done',observer='obs',fleet='fleet',epoch=229,remote_mutations=False,
            r2_mutations=False,admission_issued=False,publication_authorized=False,candidate_held=False,
            schema='foundation-epoch229-99001853-retained-disk-roster-v5',owners={},focused_229_quote=focused,capacity={})
        check=lambda view=census:B['report_fields']({'read':table.__getitem__},view)
        self.assertEqual(check(),(stamp,inventory[28]))
        for key,bad in [('remote_mutations',True),('active_diagnostic_229_registration',{'unit':'active'}),
                        ('active_delivery_253_launch',{'unit':'active'}),('schema','v1'),('epoch',227),
                        ('owners',{'foundation-227-verification-dispatch-v1.service':{}})]:
            with self.assertRaises(FAIL):check(dict(census,**{key:bad}))
        for key,bad in [('guard_cpu',5),('candidate_cpus',list(range(8))),('candidate_disk_bytes',DISK-1)]:
            with self.assertRaises(FAIL):check(dict(census,focused_229_quote=dict(focused,**{key:bad})))
        inventory[28]['state']='ready-pair'
        with self.assertRaises(FAIL):check()
        inventory[28]['state']='missing'
        inventory[99]=inventory[0]
        with self.assertRaises(FAIL):check()


    def test_all_three_pid1_lifetimes(self):
        scope=dict(drains={})
        docs,builds,expected={},{},{}
        def put(path,data):
            docs[str(path)]=data
            return A['reference'](path,A['encoded'](data))
        for no,role in enumerate(('native','collector','fleet'),1):
            root=B['CURRENT'].with_name(B['CURRENT'].name.removesuffix('native')+role)
            unit='qa-foundation-'+root.name.removeprefix('horizon')+'.service'
            iid=str(no)*32
            b=dict(invocation_id=iid,tests_passed=True,publication_authorized=False,
                launch=role+'-launch',native_build=role+'-build',pid1_success='s='+iid)
            scope[role]=put(root/'accepted-build.json',b)
            d=dict(invocation_id=iid,launch=b['launch'],build=b['native_build'],unit=unit,
                   publication_authorized=False,pid1_success=b['pid1_success'],physically_drained=True)
            scope['drains'][role]=put(root/'verified-drain.json',d)
            expected[iid]=unit
            builds[role]=b
        def success(unit,iid,boot):
            self.assertEqual('current',boot)
            self.assertEqual(unit,expected[iid])
            return {'__CURSOR':'s='+iid}
        io=dict(read=lambda r:docs[r['path']],closed=lambda u:u in expected.values(),success=success)
        def check(io=io):
            return B['compiler_drains'](io,scope,builds,'current')
        self.assertEqual(check(),expected)
        for role in ('native','collector','fleet'):
            key=scope['drains'][role]['path']
            original=docs[key]
            for field,value in [('invocation_id','1'*31),('physically_drained',False),('publication_authorized',True),
                             ('unit','foreign.service'),('launch','other'),('build','changed'),('pid1_success','wrong')]:
                docs[key]=dict(original,**{field:value})
                with self.assertRaises(FAIL):check()
            docs[key]=original
        with self.assertRaises(FAIL):check(dict(io,closed=lambda unit:False))
        with self.assertRaises(FAIL):check(dict(io,success=lambda *a:{'__CURSOR':'mismatch'}))

    def test_own_guard_freeze(self):
        from types import FunctionType,SimpleNamespace
        from unittest.mock import MagicMock
        path=A['STATE']/'guard-receipts'/('sample-'+'b'*32+'.json')
        raw=b'{"input":true}'
        meta=dict(mode=0o600,device=66305,inode=8001,uid=0,gid=0,size=len(raw),ctime_ns=2,mtime_ns=1)
        info=dict(st_dev=66305,st_ino=8001,st_mode=0o100600,st_nlink=1,st_uid=0,st_gid=0,st_size=len(raw))
        def freeze(props=info,body=raw,p=path):
            kernel=MagicMock()
            kernel.open.return_value=3
            kernel.pread.return_value=body
            kernel.fstat.return_value=SimpleNamespace(**props)
            def identity(_):
                if kernel.fchmod.called:return dict(meta,mode=0o400,ctime_ns=3)
                return meta
            io=dict(identity=identity,ref=lambda src:A['reference'](src,raw),read=lambda r:json.loads(raw))
            f=A['completed_sample']
            check=FunctionType(f.__code__,dict(f.__globals__,os=kernel))
            self.assertEqual(check(io,p,meta,raw),A['reference'](p,raw))
            kernel.fchmod.assert_called_once_with(3,0o400)
            kernel.fsync.assert_called_once_with(3)
            kernel.close.assert_called_once_with(3)
        freeze()
        for key,bad in [('st_ino',8002),('st_uid',1000),('st_nlink',2),('st_mode',0o100400)]:
            with self.assertRaises(FAIL):freeze(dict(info,**{key:bad}))
        with self.assertRaises(FAIL):freeze(body=b'changed')
        with self.assertRaises(FAIL):freeze(p=path.parent.parent/path.name)

    def test_handlers(self):
        scope=dict(path=str(A['VERIFY']/'dispatch-scope.json'),sha256='d'*64)
        for unit,action in [(A['DISPATCH'],'dispatch '+scope['sha256']),(A['COLLECT'],'collect')]:
            argv=f"argv[]=/usr/bin/python3 -IB {A['VERIFY']}/verify-private.py {action} ;"
            row=dict(Id=unit,LoadState='loaded',ActiveState='inactive',ControlPID='0',MainPID='0',Job='',
                  Restart='no',NeedDaemonReload='no',Type='exec',DropInPaths='',MemoryMax=str(1<<30),
                  MemorySwapMax='0',AllowedCPUs='7',PrivateNetwork='yes',ExecStart='{ '+argv+' }',
                  FragmentPath=str(A['VERIFY']/unit))
            A['validate_handler'](row,unit,scope)
            for key,bad in [('Id','wrong'),('ControlPID','1'),('DropInPaths','override'),('NeedDaemonReload','yes'),
                            ('ExecStart',argv+argv),('ExecStart',argv.replace('-v5','-v1')),('MemorySwapMax','1'),
                            ('MemoryMax',str(2<<30)),('AllowedCPUs','0-1'),('PrivateNetwork','no')]:
                with self.assertRaises(FAIL):A['validate_handler'](dict(row,**{key:bad}),unit,scope)

    @unittest.skipUnless(os.environ.get('RUN_AUTHORIZED_METADATA')=='1','named V5 receipts only')
    def test_claim_and_watcher(self):
        row,reg,watch,read=peer_example()
        claimed=R['claim'](row,read)
        self.assertEqual(R['watcher'](claimed,reg,watch,read),read(watch))
        for k,v in [('main_pid',4000),('profile',{}),('invocation_id','a'*31),('epoch',230),('launched',False),
                    ('publication_authorized',True),('run_root',str(A['VISIBLE'])),('target_slot',98994104),
                    ('active_guard',{}),('guard_release_fit',{}),('bootstrap_custody',{}),('runner_plan',{})]:
            with self.assertRaises(FAIL):R['claim'](dict(row,**{k:v}),read)
        for k,v in [('OnSuccess','other'),('MemoryMax',str(1<<30)),('InvocationID',row['invocation_id']),('AllowedCPUs','0-1')]:
            bad=read(watch)
            bad['watcher'][k]=v
            with self.assertRaises(FAIL):R['watcher'](claimed,reg,watch,lambda r:bad if r==watch else read(r))


if __name__=='__main__':unittest.main()
