"""Metadata tests only; never invoke a compiler, resource fit, mount, or service."""
import ast, copy, datetime, hashlib, json, os, runpy, subprocess, tempfile, tomllib, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
V=Path('/var/lib/jetstreamer')

class Metadata(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((HERE/'worker-recipe.json').read_bytes())
        tests=[v[v.index('--')-1] for v in self.r['argv'][1:]]
        self.text='\n'.join('test '+n+' ... ok\ntest result: ok. 1 passed; 0 failed' for n in tests)
        self.d=dict(schema='foundation-229-98981869-candidate-worker-drain-v1',producer_cgroup_drained=True,
          compiler_private_work_tmpfs_drained=True,retained_output_tmpfs_drained=True,final_stdio_fixture_checked_retained_executable=True,
          publication_authorized=False,replay_admitted=False,invocation_id='1'*32,admission={'sha256':'2'*64},worker={'sha256':'3'*64},test_transcript={'sha256':'4'*64})
        self.rec=dict(invocation_id='1'*32,admission_sha256='2'*64,source=M['REV'],features=[M['WORKER_FEATURE']],
          worker_sha256='3'*64,native_tests_sha256='4'*64,native_tests_passed=6,backend='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate',
          publication_authorized=False,toolchain='rustc 1.51.0 (2fd73fabe 2021-03-23)')
        self.launch=dict(owner=dict(InvocationID='1'*32,MemoryMax=str(24<<30),MemorySwapMax='0'),admission={'sha256':'2'*64})
        self.admit=dict(source_revision=M['REV'],unit='qa-foundation-229-98981869-worker-build-dec10-v1.service')
    def valid(self):return M['worker_fields'](self.d,self.rec,self.launch,self.admit,self.r,self.text)
    def test_exact_six_test_future_worker_metadata(self):
        self.assertEqual(len(self.valid()),6)
    def test_foreign_or_incomplete_worker_is_rejected(self):
        cases=[('d','producer_cgroup_drained',False),('d','compiler_private_work_tmpfs_drained',False),('d','retained_output_tmpfs_drained',False),
          ('d','final_stdio_fixture_checked_retained_executable',False),('d','invocation_id','0'*32),('d','replay_admitted',True),
          ('d','schema','foundation-229-old-worker-drain-v1'),('rec','native_tests_passed',5),('rec','source','a'*40),
          ('rec','features',['epoch229-hourly-window-98986209-bank98979572']),('rec','worker_sha256','0'*64),
          ('rec','toolchain','unknown'),('rec','native_tests_sha256','5'*64),('admit','unit','wrong.service')]
        for which,key,value in cases:
            self.setUp();getattr(self,which)[key]=value
            with self.subTest(which=which,key=key),self.assertRaises((AssertionError,KeyError)):self.valid()
    def test_transcript_selection_and_final_stdio(self):
        self.text=self.text.replace(' ... ok',' ... FAILED',1)
        with self.assertRaises(AssertionError):self.valid()
        self.setUp();self.r['argv'][-1],self.r['argv'][-2]=self.r['argv'][-2],self.r['argv'][-1]
        with self.assertRaises(AssertionError):self.valid()
    def test_inherited_feature_union_exactly_three(self):
        source=Path(M['REPO'])/'jetstreamer-node/Cargo.toml'
        table=tomllib.loads(source.read_text())['features'];found=set()
        def expand(n):
            if n in found:return
            found.add(n)
            for child in table[n]:
                self.assertIn(child,table);expand(child)
        expand(M['FEATURE']);self.assertEqual(found,set(M['FEATURES']))
        self.assertEqual(json.loads((HERE/'recipe.json').read_bytes())['resolved_features'],M['FEATURES'])
    def test_donor_compiler_vectors_and_environment_retained(self):
        donor=json.loads((V/'horizon229-98979572-compiler-preparation-dec10-v2/compiler-manifest.json').read_bytes())['exact_compiler_recipe']['parent']
        new=json.loads((HERE/'recipe.json').read_bytes())
        self.assertEqual(new['argv'],[[M['FEATURE'] if x==donor['feature'] else x for x in v] for v in donor['argv']])
        for key in ('environment','toolchain','static_rocksdb','link_wrapper'):
            self.assertEqual(new[key],donor[key])
        self.assertEqual(new['post_build']['expected_slots'],donor['post_build']['expected_slots'])
        self.assertEqual(new['proposal']['wall_seconds'],1200)
        self.assertTrue(new['proposal']['candidate_timing_approval_pending'])
    def test_build_keeps_original_first_causal_slot_and_new_pin(self):
        s=(HERE/'build.py').read_text();self.assertIn('JETSTREAMER_EPOCH229_98981869_WORKER_SHA256',s)
        self.assertNotIn('JETSTREAMER_EPOCH229_98979572_WORKER_SHA256',s)
        self.assertIn("set(cmds['resolved_features'])",s)
        self.assertIn('foundation-epoch229-cold-98981869-parent-capability-v1',s)
        node=(Path(M['REPO'])/'jetstreamer-node/src/called_program_demotion/epoch229_cold_98979572.rs').read_text()
        self.assertIn('DIVERGENT_SLOT: u64 = 98_979_572;',node)
        self.assertIn('qualification-229-98986209-bank98981869-disk-v1',node)
    def test_actual_live_fitter_ast_unchanged(self):
        def func(p):return next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='live')
        self.assertEqual(ast.dump(func(HERE/'fit.py')),ast.dump(func(V/'horizon264-114128536-consumer-native-build-dec10-v1/admit.py')))
    def test_window_strictly_covers_compiler_and_verification(self):
        b=dict(maximum_seconds=1200,next_routine_not_before_utc='2026-12-10T23:38:09+00:00')
        deadline=datetime.datetime.fromisoformat(b['next_routine_not_before_utc']).timestamp()
        M['check_window'](b,deadline-1381)
        for now in (deadline-1380,deadline-1200,deadline):
            with self.assertRaises(AssertionError):M['check_window'](b,now)
    def test_image_consumer_identity_detects_foreign_bind_name(self):
        c=runpy.run_path(str(HERE/'custody.py'))
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'image';a.write_bytes(b'fixture');b=Path(d)/'unrelated';os.link(a,b)
            row=c['metadata'](a)
            self.assertTrue(c['is_image_stat'](b.stat(),row))
            row['inode']+=1;self.assertFalse(c['is_image_stat'](b.stat(),row))
    def test_mount_device_filter_retains_all_same_filesystem_aliases(self):
        c=runpy.run_path(str(HERE/'custody.py'))
        identity={'device':os.makedev(259,1),'inode':6275088}
        for root,target in [('/','/'),('/private/target.raw','/unrelated/name'),('/private/target.raw','/hidden')]:
            self.assertTrue(c['mount_can_expose_image'](['1','0','259:1',root,target,'rw'],identity))
        self.assertFalse(c['mount_can_expose_image'](['1','0','0:202','/','/run/credentials/systemd-networkd.service','ro'],identity))
        for device in ('bad','259',':1','259:x'):
            with self.assertRaises(AssertionError):c['mount_can_expose_image'](['1','0',device,'/','/x','ro'],identity)
    def test_source_group_exact_git_bytes_and_blobs(self):
        group=json.loads((HERE/'parent-sources.json').read_bytes());self.assertEqual(len(group['parent_sources']),428)
        for row in group['parent_sources']:
            p=Path(M['REPO'])/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),row['sha256'],row['file'])
            self.assertEqual(len(data),row['bytes'])
    def test_every_source_parses_without_execution(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
        launch=runpy.run_path(str(HERE/'launch.py'))
        self.assertEqual(launch['UNIT'],M['UNIT']);self.assertEqual(launch['CONTROL'],M['CONTROL'])
    def test_deployed_linker_executes_and_rejects_foreign_compiler(self):
        prep=runpy.run_path(str(HERE/'prepare.py'))
        plan=prep['member']('parent-link.py')
        with tempfile.TemporaryDirectory() as d:
            wrapper=Path(d)/'parent-link.py';wrapper.write_bytes(Path(plan['source']).read_bytes())
            wrapper.chmod(plan['mode'])
            result=subprocess.run([str(wrapper),'/bin/false'],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('AssertionError',result.stderr)
            wrapper.chmod(0o444)
            with self.assertRaises(PermissionError):subprocess.run([str(wrapper),'/bin/false'],capture_output=True)

if __name__=='__main__':unittest.main()
