"""In-memory admission and historical receipts only. No host lifecycle calls."""
from pathlib import Path
from copy import deepcopy
import json
import os
import runpy
import unittest
HERE=Path(__file__).resolve().parent
Z=HERE.with_name('epoch231_99958116_enrollment_dec13')
O=runpy.run_path(str(HERE/'operator.py'))
L=runpy.run_path(str(HERE/'launch.py'))
H=runpy.run_path(str(HERE/'prepare_verification.py'))
V=runpy.run_path(str(Z/'verify_private.py'))
C=O['C']
STATE=C['STATE']
P=json.loads((Z/'profile-contract.json').read_bytes())
IID='b'*32
GID='c'*32
REF=lambda path:C['ref'](STATE/path,'d'*64)
OWNER=dict(Id=C['UNIT'],LoadState='loaded',ActiveState='active',SubState='running',NRestarts='0',
    Result='success',AllowedCPUs='16-19',MemorySwapMax='0',MemoryMax=str(192<<30),InvocationID=IID,
    MainPID='21234',ControlGroup='/system.slice/'+C['UNIT'],Job='',ControlPID='0')
QUOTE=dict(completion=REF('observation'),focused_231_quote=dict(preflight=O['PREFLIGHT']),capacity=dict(fits=True,guard_floor_bytes=1234567,
    candidate_total_memory_bytes=O['RAM'],candidate_disk_bytes=O['DISK']),admission_issued=False,publication_authorized=False)
RELEASE=dict(schema=O['RELEASE'],admission_issued=False,publication_authorized=False,boot_id=C['BOOT'],
    retained231_99958116=dict(profile=C['PROFILE'],preflight=O['PREFLIGHT'],production_actor_qualification=O['ACCEPTED']),
    native_release=REF('release'),accepted_observation=REF('observation'))


class Launch(unittest.TestCase):
    def registration(self,owner=OWNER):
        return O['registration'](P,owner,1234,*[REF(p) for p in (
            'admitted/admission.json','admitted/node_plan.json','guard-plan.json','guard/sample-'+GID+'.json',
            'tokens/'+IID+'/guard-admission.json','guard-release-fit.json','admitted/startup.json',
            'bootstrap-proof/'+IID+'.json','release')])

    def test_normalized_and_raw_owner_both_present(self):
        r=self.registration()
        self.assertEqual(r['owner'],OWNER)
        self.assertEqual(r['evidence']['units'],[dict(unit=C['UNIT'],invocation_id=IID,main_pid=21234,
               load_state='loaded',active_state='active',sub_state='running',restarts=0,result='success')])
        self.assertNotEqual(r['worker']['path'],C['WORKER']['path'])
        self.assertEqual(r['worker']['sha256'],C['WORKER_SHA'])
        for name in OWNER:
            with self.subTest(name=name), self.assertRaises((AssertionError,ValueError)):
                self.registration(dict(OWNER,**{name:'invalid'}))

    def test_quote_limits_and_held_worker(self):
        def build(q):
            return O['admission'](P,REF('release'),RELEASE,REF('quote'),q,
                    dict(epoch=231,state='missing'),REF('source'),REF('fit'),100)
        self.assertEqual(build(QUOTE)['worker_sha256'],C['WORKER_SHA'])
        for k in QUOTE['capacity']:
            q=deepcopy(QUOTE)
            q['capacity'][k]=0
            with self.assertRaises(AssertionError):build(q)

    def test_production_token_and_legacy_guard_evidence(self):
        ready=dict(unit=C['UNIT'],invocation_id=IID,pid=21234)
        scope=dict(unit=C['UNIT'],admission=REF('admitted/admission.json'))
        body=C['guard_plan']('production',IID,1234567)
        plan=C['ref'](STATE/'guard-plan.json',C['sha'](C['encode'](body)))
        timer=dict(Id=O['TIMER'],ActiveState='active',Unit=O['GUARD'],InvocationID='e'*32,
                   typed_deadline_reply='t 4000000',observed_monotonic_usec=1_000_000,next_elapse_monotonic_usec=4_000_000)
        completed=dict(Id=O['GUARD'],InvocationID=GID,Result='success',ExecMainStatus='0',MainPID='0',ActiveState='inactive')
        sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',root_physical_observation=dict(exceeds_budget=False),
            root_physical_observation_error=None,worker_observation_error=None,remote_mutations=False,r2_mutations=False,
            scratch_deleted=False,guard_invocation_id=GID,producer_invocation_id=IID,producer=dict(invocation_id=IID,
            pid=21234,cgroup='/system.slice/'+C['UNIT']),trip_reason=None,workers=[],producer_stop_enabled=True,
            guard_sha256=C['GUARD']['sha256'],plan=plan['path'],plan_sha256=plan['sha256'])
        def token(s=sample,t=timer,now=1_100_000):
            return O['guard_token'](scope,ready,plan,body,REF('guard/sample-'+GID+'.json'),s,completed,t,
                        REF('guard-proof-readable/sample.json'),C['ref'](STATE/'guard-proof-readable/plan.json',plan['sha256']),now)
        grant=token()
        self.assertEqual(grant['guard_plan'],plan)
        self.assertEqual(grant['guard_timer_invocation'],timer['InvocationID'])
        for k,v in (('workers',[[23456,55]]),('plan_sha256','e'*64),('guard_invocation_id','b'*32),('trip_reason','trip')):
            with self.assertRaises(AssertionError):token(dict(sample,**{k:v}))
        with self.assertRaises(AssertionError):token(now=4_000_001)
        with self.assertRaises(AssertionError):token(t=dict(timer,observed_monotonic_usec=10))
        with self.assertRaises(AssertionError):token(t=dict(timer,Id='foreign.timer'))

    def test_units_and_automatic_dispatch(self):
        self.assertEqual(V['PRODUCER'],C['UNIT'])
        self.assertEqual(V['DISPATCH'],O['DISPATCH'])
        self.assertEqual(V['STATE'],O['VERIFY'])
        self.assertEqual(V['WATCHER'],O['WATCHER'])
        for name,digest in V['PROJECTORS'].items():
            self.assertEqual(C['sha']((HERE.with_name('epoch227_98265248_after256_peers_v1')/name).read_bytes()),digest)
        argv=L['watcher_command'](REF('collector'),REF('reg'))
        self.assertIn('--property=OnSuccess='+V['DISPATCH'],argv)
        self.assertEqual(argv[-2],'monitor-hourly231-99958116-retained-retry-terminal')
        self.assertEqual(argv[-1],REF('reg')['sha256'])
        self.assertEqual(set(H['render']('a'*64)),{V['DISPATCH'],V['COLLECTION']})

    @unittest.skipUnless(os.getenv('METADATA_V1051')=='1','requires the named V3 receipt')
    def test_real_v3_to_adjacent_plan_and_startup(self):
        data={}
        def save(path,doc):
            ref=C['ref'](path,C['sha'](C['encode'](doc)))
            data[str(path)]=(ref,deepcopy(doc))
            return ref
        def read(ref):
            row=data[ref['path']]
            self.assertEqual(row[0],ref)
            return deepcopy(row[1])
        accepted=O['I']['read'](O['ACCEPTED'])
        data[O['ACCEPTED']['path']]=(O['ACCEPTED'],accepted)
        def identity(path):
            return dict(ctime_ns=1,mtime_ns=1,device=66305,inode=len(path),
                        uid=0,gid=1000,mode=0o440,size=len(C['encode'](data[path][1])))
        a,ref,node,scope,scope_ref=O['assemble'](P,REF('release'),RELEASE,REF('quote'),QUOTE,
            dict(epoch=231,state='missing'),REF('source'),REF('fit'),100,accepted,{}, {},save,read,identity)
        self.assertEqual(set(read(node)),C['FIELDS'])
        self.assertEqual(scope['actor'],O['ACTOR'])
        self.assertEqual(len(scope['profile']['file_bindings']),20)
        self.assertEqual(read(ref),a)
        self.assertEqual(read(scope_ref),scope)
        for key in ('actor','production_sources','node_exec_binding','previous_actor','parent_view','replay_admitted'):
            with self.assertRaises((AssertionError,TypeError)):
                O['S']['authorize']('production',dict(scope,**{key:None}),P,read,100)


if __name__=='__main__':unittest.main()
