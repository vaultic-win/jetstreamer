"""Synthetic in-memory peer proof. Does not open running services or payloads."""
from pathlib import Path
from copy import deepcopy
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'peer231.py'))
STATE,VERIFY,REG,WATCH,UNIT,WATCHER,GUARD,TIMER,GB,PROFILE,WORKER,NODE=(
    P[k] for k in ('STATE','VERIFY','REG','WATCH','UNIT','WATCHER','GUARD','TIMER','GUARD_BINARY','PROFILE','WORKER','NODE'))
pin=lambda p:dict(path=str(p),sha256='a'*64)

def fixture():
    inv='b'*32
    scope=dict(native=pin('/native'),collector=pin('/collector'),fleet=pin('/fleet'),roster_release=pin('/launcher'))
    original=pin(STATE/('dispatch-release-'+'a'*64+'.json'))
    package=dict(schema='foundation-231-99958116-retained-dispatch-release-retry-v3',
        native_builds=dict(roster=scope['native'],collector=scope['collector'],fleet=scope['fleet']),
        retained231_99958116=dict(profile=PROFILE,preflight=P['PREFLIGHT'],collector=pin('/monitor')),
        qualified_controls=pin(P['QUALIFIED']),native_release=scope['roster_release'],publication_authorized=False)
    s=dict(Id=UNIT,InvocationID=inv,MainPID='164',NRestarts='0',Result='success',LoadState='loaded',
           SubState='running',ActiveState='active',Job='',ControlGroup='/system.slice/'+UNIT,
           AllowedCPUs='16-19',MemoryMax=str(192<<30),MemorySwapMax='0')
    w=dict(s,Id=WATCHER,InvocationID='c'*32,MainPID='427',ControlGroup='/system.slice/'+WATCHER,
           AllowedCPUs='27',MemoryMax=str(2<<30))
    r=dict(schema=P['SCHEMA'],kind=P['KIND'],epoch=231,unit=UNIT,run_root=str(P['ROOT']),launched=True,diagnostic_only=True,
        canonical_epoch_publication_authorized=False,remote_mutations=False,r2_mutations=False,
        profile=PROFILE,worker=WORKER,node_path=NODE['path'],invocation_id=inv,main_pid=164,process_start_ticks=371,
        owner=dict(s,ControlPID='0'),evidence=dict(units=[dict(unit=UNIT,invocation_id=inv,main_pid=164,restarts=0,
        load_state='loaded',active_state='active',sub_state='running',result='success')]),dispatch_release=original,
        node_plan=pin(STATE/'admitted/node_plan.json'),admission=pin(STATE/'admitted/admission.json'),
        startup_scope=pin(STATE/'admitted/startup.json'),startup_bootstrap_proof=pin(STATE/'bootstrap-proof'/(inv+'.json')),
        launch_token=pin(STATE/'tokens'/inv/'guard-admission.json'),guard_release_fit=pin(STATE/'guard-release-fit.json'),
        guard_plan=pin(STATE/'guard-plan.json'),active_guard=pin(STATE/'guard'/('sample-'+'d'*32+'.json')))
    a=dict(admitted=True,replay_admitted=True,publication_authorized=False,profile=PROFILE,preflight=P['PREFLIGHT'],
        dispatch_release=original,producer_unit=UNIT,worker_sha256=WORKER['sha256'],node_sha256=NODE['sha256'],
        native_release=scope['roster_release'],minimum_free_bytes=25000000)
    h=dict(unit=WATCHER,registration=pin(REG),schema='foundation-epoch231-hourly-terminal-watcher-v1',
        publication_authorized=False,artifact=pin('/monitor'),acceptance=scope['collector'],
        private_verification_installed=pin(VERIFY/'installation.json'),
        watcher={k:w[k] for k in ('ActiveState','MainPID','InvocationID')})
    profile=json.loads((HERE.with_name('epoch231_99958116_enrollment_dec13')/'profile-contract.json').read_text())
    docs={str(REG):r,str(WATCH):h,PROFILE['path']:profile,r['admission']['path']:a,original['path']:package,
          str(P['QUALIFIED']):dict(scope_bindings=scope),
          str(VERIFY/'installation.json'):dict(scope=pin(VERIFY/'dispatch-scope.json'),publication_authorized=False,admission_issued=False),
          str(VERIFY/'dispatch-scope.json'):dict(producer=UNIT,roster_release=original,verification_roster=scope['native'],
                                                 guarded_replay_profile=PROFILE,publication_authorized=False)}
    owners={name:dict(systemd=row,memory_current_bytes=65536,process_start_ticks=ticks)
            for name,row,ticks in ((UNIT,s,371),(WATCHER,w,973))}
    owners['keep']={'test':True}
    g=dict(unit=GUARD,timer=TIMER,executable=GB,producer=dict(s),retained_guard_sample=r['active_guard'],
        plan=r['guard_plan'],maximum_root_physical_bytes=20<<30,minimum_free_bytes=25000000,timer_invocation_id='e'*32,
        latest_guard_sample=pin(STATE/'guard'/('sample-'+'f'*32+'.json')),
        guard_command='{ path='+GB['path']+' ; argv[]='+GB['path']+' '+r['guard_plan']['path']+
            ' --plan-sha256 '+'a'*64+' --self-sha256 '+GB['sha256']+' ; ignore_errors=no')
    c=dict(owners=owners,periodic_guards={'231':g,'227':{'keep':1}},active_hourly_231_registration=pin(REG),
        capacity=dict(required_hard_memory_bytes=345<<30,checkpoint_227_controller_memory_bytes=512<<20))
    return c,docs


class Test(unittest.TestCase):
    def check(self,c,d):
        return P['project'](c,pin(REG),lambda r:d[r['path']],pin)
    def test_reversible_original_and_reference_pack(self):
        c,d=fixture();before=deepcopy(c)
        view,e=self.check(c,d)
        self.assertEqual(view['owners'],{'keep':{'test':True}})
        self.assertEqual(view['periodic_guards'],{'227':{'keep':1}})
        self.assertEqual(e['cpus']+e['siblings'],[16,17,18,19,26,27,80,81,82,83,90,91])
        explicit=dict(registration=pin(REG),watcher=pin(WATCH))
        self.assertEqual(P['project'](c,explicit,lambda r:d[r['path']]),(view,e))
        self.assertEqual(view['capacity'],c['capacity'])
        e['producer'].clear();view['capacity'].clear()
        self.assertEqual(c,before)
    def test_owner_mutations(self):
        for unit in (UNIT,WATCHER):
            for key in ('InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','ActiveState','Job'):
                c,d=fixture();c['owners'][unit]['systemd'][key]='foreign'
                with self.assertRaises((AssertionError,ValueError)):self.check(c,d)
    def test_guard_mutations(self):
        for k in ('unit','timer','timer_invocation_id','guard_command','producer','maximum_root_physical_bytes',
                  'minimum_free_bytes','plan','latest_guard_sample','executable','retained_guard_sample'):
            c,d=fixture();c['periodic_guards']['231'][k]='0'
            with self.assertRaises((AssertionError,ValueError,TypeError)):self.check(c,d)
    def test_control_mutations(self):
        for location,keys in ((REG,['profile','node_path','worker','diagnostic_only','process_start_ticks','evidence']),
                (WATCH,['acceptance','artifact','publication_authorized','registration']),
                (VERIFY/'dispatch-scope.json',['verification_roster','guarded_replay_profile','producer','roster_release']),
                (STATE/'admitted/admission.json',['native_release','producer_unit','preflight','publication_authorized'])):
            for key in keys:
                c,d=fixture();d[str(location)][key]=None
                with self.assertRaises((AssertionError,ValueError,TypeError)):self.check(c,d)

if __name__=='__main__':unittest.main()
