"""Pure policy regressions; never calls measure(), systemctl, census or launch."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('recovery',HERE/'recovery.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
PLAN=json.loads((HERE/'recovery-plan.json').read_bytes())

class RecoveryTests(unittest.TestCase):
    def test_complete_owner_set_refuses_unknown_missing_or_misclassified_owner(self):
        owners={x['unit'] for x in PLAN['producers']}|{PLAN['watcher']['owner']['Id']}
        guards={x['guard_unit'] for x in PLAN['producers']}
        r.owner_set(owners|guards,owners,guards,set())
        for actual in [owners|guards|{'qa-unregistered.service'}, owners-{next(iter(owners))}, owners|{'horizon-foreign.service'}]:
            with self.assertRaises(ValueError):r.owner_set(actual,owners,guards,set())

    def test_exact_owner_identity_and_hard_limits(self):
        expected=PLAN['producers'][0]['owner'];r.stable_props(expected,expected)
        for key,value in [('InvocationID','f'*32),('MainPID','1'),('ControlGroup','/foreign'),('MemoryMax','infinity'),('MemorySwapMax','1'),('AllowedCPUs','30'),('NRestarts','1'),('ActiveState','inactive')]:
            changed=expected|{key:value}
            with self.subTest(key=key),self.assertRaises(ValueError):r.stable_props(changed,expected)

    def test_guard_latest_proof_rejects_stale_and_identity_drift(self):
        row=PLAN['producers'][0]
        sample={'schema':'jetstreamer-horizon-standalone-guard-sample-v1','recorded_unix_seconds':100,
                'plan_sha256':row['guard_plan']['sha256'],'plan':row['guard_plan']['path'],
                'guard_sha256':row['guard']['sha256'],'producer_invocation_id':row['owner']['InvocationID'],
                'producer':{'pid':int(row['owner']['MainPID']),'cgroup':row['owner']['ControlGroup']},
                'maximum_worker_vmas':3500000,'producer_stop_enabled':True,'trip_reason':None,'worker_observation_error':None,'root_physical_observation_error':None,
                'maximum_root_physical_bytes':row['tree_cap'],'minimum_free_bytes':row['floor'],
                'root_physical_observation':{'conservative_physical_bytes':1000},'workers':[[row['worker_pid'],59]],'guard_invocation_id':'a'*32}
        r.guard_value(sample,row,101)
        for key,value in [('recorded_unix_seconds',-20),('recorded_unix_seconds',103),('plan_sha256','0'*64),('guard_sha256','0'*64),('producer_invocation_id','b'*32),('producer_stop_enabled',False),('trip_reason','disk'),('maximum_worker_vmas',3500001),('canary_target_error','error'),('target_handoff_error','error'),('worker_observation_error','missing'),('maximum_root_physical_bytes',row['tree_cap']+1),('minimum_free_bytes',0),('workers',[]),('guard_invocation_id','')]:
            with self.subTest(key=key),self.assertRaises(ValueError):r.guard_value(sample|{key:value},row,101)
        changed=copy.deepcopy(sample);changed['producer']['pid']+=1
        with self.assertRaises(ValueError):r.guard_value(changed,row,101)
        changed=copy.deepcopy(sample);changed['root_physical_observation']['conservative_physical_bytes']=row['tree_cap']+1
        with self.assertRaises(ValueError):r.guard_value(changed,row,101)

    def test_conservative_live_caps_and_held_mounts_count_once(self):
        caps=[int(x['owner']['MemoryMax']) for x in PLAN['producers']]+[int(PLAN['watcher']['owner']['MemoryMax'])]
        held=26<<30
        positive=r.resource_fit(PLAN,{'MemTotal':2<<40,'MemAvailable':2<<40},4<<40,held,caps)
        expected=sum(caps)+3*(1<<30)+held+PLAN['host_reserve_bytes']+(6<<30)
        self.assertEqual(positive['required_hard_memory_bytes'],expected)
        self.assertEqual(positive['required_available_memory_bytes'],expected)
        for memory,available in [({'MemTotal':expected-1,'MemAvailable':2<<40},4<<40),({'MemTotal':2<<40,'MemAvailable':expected-1},4<<40),({'MemTotal':2<<40,'MemAvailable':2<<40},positive['required_disk_bytes']-1)]:
            with self.assertRaises(ValueError):r.resource_fit(PLAN,memory,available,held,caps)

    def test_smt_and_pinned_affinity_collisions(self):
        reserved={30,31,94,95};r.topology(reserved,reserved,set(range(128)));r.clear_cpu(reserved,{20,21,84,85})
        for actual,online in [({30,31,62,63},set(range(128))),(reserved,set(range(94)))]:
            with self.assertRaises(ValueError):r.topology(actual,reserved,online)
        for assigned in [{30},{31},{94},{95}]:
            with self.assertRaises(ValueError):r.clear_cpu(reserved,assigned)

    def test_bound_mode_and_hash_drift_reject(self):
        # A temporary metadata file under this trusted checkout, not /tmp's writable ancestor.
        with tempfile.TemporaryDirectory(prefix='.recovery-test-',dir=HERE) as d:
            p=Path(d)/'receipt.json';p.write_bytes(b'{}\n');p.chmod(0o400)
            ref={'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
            self.assertEqual(r.bound(ref,True),b'{}\n')
            p.chmod(0o600)
            with self.assertRaises(ValueError):r.bound(ref,True)
            p.chmod(0o400)
            with self.assertRaises(ValueError):r.bound(ref|{'sha256':'0'*64},True)
            with self.assertRaises(ValueError):r.bound(ref|{'mode':0o444},True)

    def test_process_reuse_or_foreign_cgroup_is_rejected(self):
        fake=mock.MagicMock();fake.__truediv__.return_value=fake
        fake.read_text.return_value='0::/system.slice/x.service'
        fake.read_bytes.return_value=b'/binary\0'
        with mock.patch.object(r,'Path',return_value=fake),mock.patch.object(r.os,'readlink',return_value='/binary'),mock.patch.object(r,'digest',return_value='a'*64),mock.patch.object(r,'ticks',side_effect=[123,123]):
            r.process(1,123,{'sha256':'a'*64},'/system.slice/x.service',argv=['/binary'],executable='/binary')
        with mock.patch.object(r,'Path',return_value=fake),mock.patch.object(r.os,'readlink',return_value='/binary'),mock.patch.object(r,'digest',return_value='a'*64),mock.patch.object(r,'ticks',side_effect=[123,124]):
            with self.assertRaises(ValueError):r.process(1,123,{'sha256':'a'*64},'/system.slice/x.service')
        with mock.patch.object(r,'Path',return_value=fake),mock.patch.object(r,'ticks',return_value=123):
            with self.assertRaises(ValueError):r.process(1,123,{'sha256':'a'*64},'/system.slice/foreign.service')

    def test_kernel_limits_and_cpuset_reject_drift(self):
        actual=PLAN['producers'][1]['owner']
        cap=int(actual['MemoryMax'])//4096*4096
        fake=mock.MagicMock();fake.__truediv__.return_value=fake
        baseline=[str(cap),'0','1000','8-15','143455 144596']
        with mock.patch.object(r,'Path',return_value=fake),mock.patch.object(r.os,'sysconf',return_value=4096):
            fake.read_text.side_effect=baseline
            r.kernel_owner(actual,{143455,144596})
            for index,value in [(0,str(cap+4096)),(1,'1'),(2,str(cap+1)),(3,'8-14'),(4,'143455 144596 1')]:
                changed=baseline.copy();changed[index]=value;fake.read_text.side_effect=changed
                with self.subTest(index=index),self.assertRaises(ValueError):r.kernel_owner(actual,{143455,144596})

    def test_plan_exact_static_routes_and_unrun_authority(self):
        self.assertFalse(PLAN['generic_census_accepted'])
        self.assertEqual([x['epoch'] for x in PLAN['producers']],[229,253,256])
        self.assertEqual({x['guard_unit'] for x in PLAN['producers']},{'horizon-229-98986209-bank98984299-disk-protective-v1.service','horizon-253-singleton-protective-v1.service','horizon-256-singleton-protective-v1.service'})
        self.assertEqual(PLAN['source_revision'],'aef32d54eb6bd62320a47b51da3c66c8eea8ebef')

if __name__=='__main__':unittest.main()
