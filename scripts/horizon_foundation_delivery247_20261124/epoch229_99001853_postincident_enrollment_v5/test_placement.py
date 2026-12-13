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
