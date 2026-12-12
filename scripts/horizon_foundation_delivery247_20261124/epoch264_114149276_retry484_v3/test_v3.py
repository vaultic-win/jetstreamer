"""Pure v3 guard-access and exec-child models; never mounts or starts a worker."""
import ast,copy,hashlib,os,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
N=runpy.run_path(str(HERE/'test_namespace.py'));I=N['I'];M=N['M']
G=runpy.run_path(str(HERE/'guard_proof.py'));F=runpy.run_path(str(HERE/'failure_policy.py'))

def exec_model(profile):
    root=Path(profile['run_root']);dev=66305
    parent=dict(target=str(root/'scratch'),mount_id=100,parent_id=90,device=f'{os.major(dev)}:{os.minor(dev)}',filesystem='ext4',flags=['rw','nosuid','noexec','relatime'],optional=[],root=str(root/'scratch'),source='/dev/test-only')
    child=dict(parent,target=str(root/'scratch/worker-execution-proof'),mount_id=101,parent_id=100,flags=['rw','nosuid','nodev','relatime'])
    identity=dict(device=dev,inode=123,uid=1000,gid=1000,mode=0o700)
    return dict(schema='foundation-264-114149276-private-exec-child-v3',namespace=dict(device=4,inode=12),path=child['target'],bind_flags=M['MS_BIND'],remount_flags=M['EXEC_REMOUNT_FLAGS'],before_identity=identity,after_identity=identity,parent_before=parent,parent_after=parent,prior_covering=parent,child_mount=child,child_previously_unmounted=True,empty_before=True)

def guard_model(kit,scope,profile):
    iid='d'*32;guard='e'*32
    original=dict(path=str(kit/f'guard/sample-{guard}.json'),sha256='b'*64)
    readable=dict(path=str(kit/'guard-proof-readable/sample.json'),sha256='b'*64)
    before=dict(device=66305,inode=111,size=123,mtime_ns=10,ctime_ns=20,uid=0,gid=0,mode=0o600)
    frozen=dict(before,mode=0o400,ctime_ns=21);copied=dict(frozen,inode=222,uid=0,gid=1000,mode=0o440)
    ready=dict(invocation=iid,pid=123,scope_sha256=scope)
    plan=dict(path=str(kit/'guard-plan.json'),sha256='c'*64)
    proof=dict(schema='foundation-264-114149276-readable-guard-proof-v3',scope_sha256=scope,producer_invocation=iid,producer_pid=123,original=original,readable=readable,original_before_freeze=before,original_identity=frozen,readable_identity=copied,original_directory_unchanged=True,publication_authorized=False)
    sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',producer_invocation_id=iid,producer=dict(invocation_id=iid,pid=123,cgroup='/system.slice/'+profile['unit']),plan=plan['path'],plan_sha256=plan['sha256'],guard_sha256=profile['guard']['sha256'],producer_stop_enabled=True,trip_reason=None,workers=[],root_physical_observation=dict(exceeds_budget=False),root_physical_observation_error=None,worker_observation_error=None,r2_mutations=False,remote_mutations=False,scratch_deleted=False,guard_invocation_id=guard)
    return proof,ready,plan,sample

class Repair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        N['NamespaceTests'].setUpClass();cls.t=N['NamespaceTests']();cls.p=cls.t.profile
    def test_real_failed_v2_receipt(self):
        d=I['bound'](F['FAILURE']);F['validate'](d)
        for key in ('producer_drained','guard_drained','worker_started','publication_authorized'):
            bad=copy.deepcopy(d);bad[key]=not bad[key]
            with self.subTest(key=key),self.assertRaises(AssertionError):F['validate'](bad)
        bad=copy.deepcopy(d);bad['guard']['manager_events'][-1]['INVOCATION_ID']='a'*32
        with self.assertRaises(AssertionError):F['validate'](bad)
    def test_exec_child_exact_positive_and_each_gate(self):
        p=exec_model(self.p);M['validate_exec_child'](p,self.p,p['namespace'])
        for key in ('inherited','noexec','readonly','suid','nodev','same_mount','wrong_parent','changed_parent','inode','uid','path','private','nonempty'):
            p=copy.deepcopy(exec_model(self.p))
            if key=='inherited':p['child_mount']['target']=str(Path(self.p['run_root'])/'scratch')
            if key=='noexec':p['child_mount']['flags'].append('noexec')
            if key=='readonly':p['child_mount']['flags'].append('ro')
            if key=='suid':p['child_mount']['flags'].remove('nosuid')
            if key=='nodev':p['child_mount']['flags'].remove('nodev')
            if key=='same_mount':p['child_mount']['mount_id']=p['parent_before']['mount_id']
            if key=='wrong_parent':p['child_mount']['parent_id']+=1
            if key=='changed_parent':p['parent_after']=dict(p['parent_after'],flags=['rw'])
            if key=='inode':p['after_identity']=dict(p['after_identity'],inode=456)
            if key=='uid':p['before_identity']=p['after_identity']=dict(p['after_identity'],uid=0)
            if key=='path':p['path']='/wrong'
            if key=='private':p['child_mount']['optional']=['shared:4']
            if key=='nonempty':p['empty_before']=False
            with self.subTest(key=key),self.assertRaises(AssertionError):M['validate_exec_child'](p,self.p,p['namespace'])
    def test_guard_transport_and_mutations(self):
        kit=I['POSITIVE'];scope='a'*64
        proof,ready,plan,sample=guard_model(kit,scope,self.p)
        G['validate_transport'](proof,kit,ready,scope);G['validate_sample'](sample,ready,self.p['unit'],plan,self.p['guard'])
        for key in ('copy_mode','copy_owner','source_frozen','same_inode','hash','path','invocation','scope','authority'):
            p=copy.deepcopy(proof)
            if key=='copy_mode':p['readable_identity']['mode']=0o600
            if key=='copy_owner':p['readable_identity']['uid']=1000
            if key=='source_frozen':p['original_identity']['mode']=0o600
            if key=='same_inode':p['readable_identity']['inode']=p['original_identity']['inode']
            if key=='hash':p['readable']['sha256']='f'*64
            if key=='path':p['readable']['path']='/wrong'
            if key=='invocation':p['producer_invocation']='f'*32
            if key=='scope':p['scope_sha256']='f'*64
            if key=='authority':p['publication_authorized']=True
            with self.subTest(key=key),self.assertRaises(AssertionError):G['validate_transport'](p,kit,ready,scope)
    def test_every_declared_inside_path_readable(self):
        plan=runpy.run_path(str(HERE/'permission_plan.py'));access=plan['plan'](self.p,I['POSITIVE'])
        for key in ('public_read','group_read','bound_input_read'):
            for row in access[key]:self.assertTrue(plan['can_read'](row['mode'],row['uid'],row['gid']),row)
        for row in access['group_directories']:
            self.assertEqual((row['uid'],row['gid'],row['mode']),(0,1000,0o2750));self.assertTrue(row['mode']&0o010)
        self.assertTrue(access['root_only_original_guard']['inside_must_not_open'])
        self.assertEqual(access['eof_copy']['copy_mode'],0o555)
    def test_fixture_order_and_no_execpaths(self):
        for phase in ('workerless','eof'):
            s=(HERE/('fixture_'+phase+'.py')).read_text();ast.parse(s)
            self.assertNotIn("sample=bound(release['guard_sample'])",s)
            self.assertIn("transport['readable']",s);self.assertIn("transport['recheck']",s)
            self.assertIn("mkdir(KIT/'guard-proof-readable',0o2750,0,1000)",s)
            self.assertNotIn("f'ExecPaths=",s)
        helper=(HERE/'mount_namespace.py').read_text()
        self.assertLess(helper.index("mount_call('/',MS_REC|MS_PRIVATE)"),helper.index('execution=exec_child_bootstrap'))
        self.assertIn('mount_call(child,MS_BIND,source=child)',helper)
        self.assertIn('mount_call(child,EXEC_REMOUNT_FLAGS)',helper)
    def test_proven_transport_core_unchanged(self):
        prior=HERE.with_name('epoch266_115161723_namespace_v2')/'guard_proof.py'
        old=prior.read_text();new=(HERE/'guard_proof.py').read_text()
        for name,next_name in [('copy_bytes','validate_transport'),('validate_sample','copy_bytes'),('readable','recheck')]:
            left=old[old.index('def '+name+'('):old.index('def '+next_name+'(')]
            right=new[new.index('def '+name+'('):new.index('def '+next_name+'(')]
            self.assertEqual(left,right)
if __name__=='__main__':unittest.main()
