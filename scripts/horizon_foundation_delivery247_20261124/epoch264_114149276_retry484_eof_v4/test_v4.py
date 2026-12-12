"""Offline v4 source/parser checks; actual v3 denial, synthetic EOF in memory."""
import ast,copy,json,os,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch264_114149276_retry484_v3')
N=runpy.run_path(str(OLD/'test_namespace.py'));P=runpy.run_path(str(HERE/'prepare.py'))
I=P['I'];F=runpy.run_path(str(HERE/'failure_policy.py'));M=runpy.run_path(str(HERE/'mount_namespace.py'));W=runpy.run_path(str(HERE/'worker_exec_probe.py'))
V3=runpy.run_path(str(OLD/'test_v3.py'))

def kit_model():
    N['NamespaceTests'].setUpClass();t=N['NamespaceTests']()
    kits=P['render'](N['REPORT'],'a'*40,P['TREE'],t.worker)
    assert set(kits)=={'eof'}
    kit,files=kits['eof'];plan=json.loads(files['namespace-plan.json'])
    return t,kit,files,plan['profile']

def exec_model(profile,parent_root=False):
    root=Path(profile['run_root']);dev=66305
    parent=dict(target=str(root if parent_root else root/'scratch'),mount_id=100,parent_id=90,device=f'{os.major(dev)}:{os.minor(dev)}',filesystem='ext4',flags=['rw','nosuid','noexec','relatime'],super_flags=['rw','discard'],optional=[],root=str(root),source='/dev/test-only')
    child=dict(parent,target=str(root/'scratch/worker-execution-proof'),mount_id=101,parent_id=100,flags=['rw','nosuid','relatime'])
    identity=dict(device=dev,inode=123,uid=1000,gid=1000,mode=0o700)
    return dict(schema='foundation-264-114149276-private-exec-child-v4',namespace=dict(device=4,inode=12),path=child['target'],method='systemd-ExecPaths-only-child',mount_syscalls_for_exec=0,before_identity=identity,after_identity=identity,parent_before=parent,parent_after=parent,child_mount=child,empty_before=True)

def eof_model():
    t,kit,files,profile=kit_model();scope_sha='a'*64;iid='d'*32
    scope=dict(schema='foundation-264-114149276-eof-namespace-v1',profile=profile,negative_fixture=F['NEGATIVE'],host_mount_namespace=dict(device=4,inode=11),boot_id='12345678-1234-1234-1234-123456789abc')
    guard,ready,plan,sample=V3['guard_model'](kit,scope_sha,profile)
    drain=dict(schema='foundation-264-114149276-eof-namespace-drain-v1',fixture_drained=True,namespace_preflight_passed=True,privileges_dropped=True,worker_started=True,copied_worker_eof_qualified=True,production_admitted=False,publication_authorized=False,source_acceptance=profile['source_acceptance'],source_candidate=profile['source'],negative_fixture=F['NEGATIVE'],prior_namespace_failure=F['FAILURE'],prior_eof_failure=F['EOF_FAILURE'],fixture_scope=dict(path=str(kit/'scope.json'),sha256=scope_sha),producer=dict(InvocationID=iid,MainPID='123'),pid1_success_cursor='s=offline-v4-only',guard_sample=guard['original'],guard_copy=guard,guard_plan=plan,guard_copy_helper=dict(path=str(kit/'guard_proof.py'),sha256=P['sha']((HERE/'guard_proof.py').read_bytes())),runner=dict(path=str(kit/'fixture.py'),sha256=P['sha']((HERE/'fixture_eof.py').read_bytes())),mount_helper=dict(path=str(kit/'mount_namespace.py'),sha256=P['sha']((HERE/'mount_namespace.py').read_bytes())),stdout=dict(path=str(kit/'stdout'),sha256='1'*64),remount_proof=dict(path=str(kit/'bootstrap-proof/remount.json'),sha256='2'*64))
    rows=[*profile['readonly_bindings'],profile['worker_binding']]
    mounts=[dict(mount_id=200+i,parent_id=90,device=f"{os.major(r['device'])}:{os.minor(r['device'])}",root=r['path'],target=r['destination'],flags=['ro','nosuid','nodev','noexec'],super_flags=['rw'],optional=[],filesystem='ext4',source='/dev/test-only') for i,r in enumerate(rows)]
    remount=dict(schema='foundation-264-114149276-private-bind-remount-v1',scope_sha256=scope_sha,invocation=iid,pid=123,host_mount_namespace=scope['host_mount_namespace'],private_mount_namespace=dict(device=4,inode=12),boot_id=scope['boot_id'],remount_flags=M['REMOUNT_FLAGS'],root_propagation_private=True,identities=[{k:r[k] for k in M['FIELD_NAMES']} for r in rows],before=mounts,after=mounts,exec_child=exec_model(profile))
    worker=t.proof();source,route=W['policy'](profile)
    worker.update(unit=profile['unit'],worker_execution_route=route,source_binding=source,guard_release=guard['original'],runner_plan_sha256=scope_sha,child_cgroup='0::/system.slice/'+profile['unit'],copy_mount=remount['exec_child']['child_mount'],copy_mount_flags=remount['exec_child']['child_mount']['flags'])
    worker['copy']['path']=route['probe_directory']+'/bound-worker/historical-worker'
    result=dict(scope=scope_sha,invocation=iid,exit=0,worker_started=True,copied_worker_eof_qualified=True,privileges_dropped=True,worker_exec_proof=worker,remount_proof=drain['remount_proof'])
    ref=dict(path=str(kit/'verified-drain.json'),sha256='e'*64)
    data={ref['path']:drain,drain['fixture_scope']['path']:scope,drain['stdout']['path']:result,drain['remount_proof']['path']:remount,guard['original']['path']:sample,guard['readable']['path']:sample,profile['slot_ranges']['path']:json.loads(files['slot-ranges.json'])}
    def read(row):return copy.deepcopy(data[row['path']]) if row['path'] in data else I['bound'](row)
    return F['NEGATIVE'],ref,data,read

class V4(unittest.TestCase):
    def test_real_failure_and_passed_negative(self):
        F['validate_eof'](I['bound'](F['EOF_FAILURE']));d=I['bound'](F['NEGATIVE'])
        self.assertTrue(d['fixture_drained']);self.assertFalse(d['worker_started'])
        self.assertEqual(d['producer']['InvocationID'],'802f1725acd74a11b9c1ff61882c1b4a')
    def test_eof_only_preparation_preserves_actual_negative(self):
        _,kit,files,profile=kit_model();self.assertEqual(kit,I['POSITIVE'])
        binding=json.loads(files['source-binding.json']);self.assertEqual(binding['negative_fixture'],F['NEGATIVE'])
        self.assertEqual(binding['prior_eof_failure'],F['EOF_FAILURE'])
        self.assertTrue(profile['unit'].endswith('worker-eof-dec12-v4.service'))
    def test_covering_parent_both_forms_and_distinct_child(self):
        _,_,_,profile=kit_model()
        for parent_root in (False,True):
            proof=exec_model(profile,parent_root);M['validate_exec_child'](proof,profile,proof['namespace'])
        for field in ('inherited','sameid','noexec','readonly','suid','supernoexec','wrongparent','widenedparent','inode','mutation'):
            proof=copy.deepcopy(exec_model(profile,True))
            if field=='inherited':proof['child_mount']['target']=proof['parent_before']['target']
            if field=='sameid':proof['child_mount']['mount_id']=100
            if field=='noexec':proof['child_mount']['flags'].append('noexec')
            if field=='readonly':proof['child_mount']['flags'].append('ro')
            if field=='suid':proof['child_mount']['flags'].remove('nosuid')
            if field=='supernoexec':proof['child_mount']['super_flags'].append('noexec')
            if field=='wrongparent':proof['child_mount']['parent_id']=90
            if field=='widenedparent':proof['parent_before']['flags'].remove('noexec')
            if field=='inode':proof['after_identity']=dict(proof['after_identity'],inode=1)
            if field=='mutation':proof['mount_syscalls_for_exec']=1
            with self.subTest(field=field),self.assertRaises(AssertionError):M['validate_exec_child'](proof,profile,proof['namespace'])
    def test_exact_successful_settings_and_diagnostics(self):
        raw=(HERE/'fixture_eof.py').read_text()
        self.assertIn("f'ExecPaths={RUN}/scratch/worker-execution-proof'",raw)
        self.assertIn("f'ReadWritePaths={RUN}/ledger {RUN}/state {RUN}/scratch",raw)
        self.assertNotIn("ReadWritePaths={RUN} ",raw)
        self.assertNotIn('worker-execution-proof {KIT}',raw)
        helper=(HERE/'mount_namespace.py').read_text();self.assertNotIn('mount_call(child',helper)
        self.assertIn('effective execution mount diagnostics',helper)
        self.assertIn("file=sys.stderr,flush=True",helper)
    def test_worker_source_flags_stay_strict(self):
        n,e,data,read=eof_model();d=data[e['path']];s=read(d['fixture_scope']);out=read(d['stdout'])
        W['validate_receipt'](out['worker_exec_proof'],s['profile'],d['fixture_scope']['sha256'],'d'*32,123)
        for flag in ('ro','nosuid','nodev','noexec'):
            bad=copy.deepcopy(out['worker_exec_proof']);bad['source_mount_flags'].remove(flag)
            with self.subTest(flag=flag),self.assertRaises(AssertionError):W['validate_receipt'](bad,s['profile'],'a'*64,'d'*32,123)
    def test_production_requires_actual_negative_and_new_eof(self):
        r=runpy.run_path(str(HERE.with_name('epoch264_114149276_production484')/'render_profile.py'))
        n,e,data,read=eof_model();r['fixture_pair'](n,e,read)
        for field in ('negative','eofpath','failure','runner','mount','worker_mount'):
            n,e,data,read=eof_model()
            if field=='negative':n=dict(n,sha256='f'*64)
            if field=='eofpath':e=dict(e,path=e['path'].replace('dec12-v4','dec12-v3'))
            if field=='failure':data[e['path']]['prior_eof_failure']=dict(F['EOF_FAILURE'],sha256='f'*64)
            if field=='runner':data[e['path']]['runner']['sha256']='f'*64
            if field=='worker_mount':
                out=data[data[e['path']]['stdout']['path']];out['worker_exec_proof']['copy_mount']=dict(out['worker_exec_proof']['copy_mount'],mount_id=999)
            if field=='mount':data[data[e['path']]['remount_proof']['path']]['exec_child']['child_mount']['flags'].append('noexec')
            with self.subTest(field=field),self.assertRaises(AssertionError):r['fixture_pair'](n,e,read)
    def test_python_parses(self):
        for f in HERE.glob('*.py'):ast.parse(f.read_text())
if __name__=='__main__':unittest.main()
