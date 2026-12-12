"""Metadata tests only; never invoke a compiler, resource fit, mount, or service."""
import ast, copy, datetime, hashlib, json, os, runpy, subprocess, tempfile, tomllib, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
V=Path('/var/lib/jetstreamer')

class Metadata(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((HERE/'worker-recipe.json').read_bytes())
        tests=[v[v.index('--')-1] for v in self.r['argv'] if v[1]=='test']
        self.text='\n'.join('test '+n+' ... ok\ntest result: ok. 1 passed; 0 failed' for n in tests)
        self.d=dict(schema='foundation-229-98994104-bank98989414-candidate-worker-drain-v1',producer_cgroup_drained=True,
          compiler_private_work_tmpfs_drained=True,retained_output_tmpfs_drained=True,final_stdio_fixture_checked_retained_executable=True,
          publication_authorized=False,replay_admitted=False,invocation_id='1'*32,admission={'sha256':'2'*64},worker={'sha256':'3'*64},test_transcript={'sha256':'4'*64})
        self.rec=dict(invocation_id='1'*32,admission_sha256='2'*64,source=M['REV'],features=[M['WORKER_FEATURE']],
          worker_sha256='3'*64,native_tests_sha256='4'*64,native_tests_passed=20,backend='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate',
          publication_authorized=False,toolchain='rustc 1.51.0 (2fd73fabe 2021-03-23)')
        self.rec.update(schema='foundation-epoch229-98994104-bank98989414-historical-worker-build-v1',native_test_selectors=self.r['test_selectors'], command_results=[dict(argv=a,scope=self.r['command_scopes'][i],index=i,exit_code=0) for i,a in enumerate(self.r['argv'])], candidate_build_sha256='3'*64,retained_production_binary_unchanged=True,production_source_restored=True,dependency_test_overlay=self.r['dependency_test_overlay'])
        artifact_fixture=runpy.run_path(str(HERE.parent/'epoch229_98989414_parent/fixture_worker.py'))['fixture_receipt'](self.r)
        self.rec.update(artifact_fixture)
        self.d.update(retained_production_artifact=copy.deepcopy(self.rec['production_artifact']),stdio_artifact=copy.deepcopy(self.rec['stdio_artifact']),cargo_companion=copy.deepcopy(self.rec['cargo_companion']))
        self.launch=dict(owner=dict(InvocationID='1'*32,MemoryMax=str(24<<30),MemorySwapMax='0'),admission={'sha256':'2'*64})
        self.admit=dict(source_revision=M['REV'],unit='qa-foundation-229-98994104-bank98989414-worker-build-dec12-v1.service',maximum_seconds=1200,memory_max_bytes=24<<30,no_swap=True,replay_admitted=False,publication_authorized=False)
    def valid(self):return M['worker_fields'](self.d,self.rec,self.launch,self.admit,self.r,self.text)
    def test_exact_twenty_test_future_worker_metadata(self):
        self.assertEqual(len(self.valid()),20)
    def test_foreign_or_incomplete_worker_is_rejected(self):
        cases=[('d','producer_cgroup_drained',False),('d','compiler_private_work_tmpfs_drained',False),('d','retained_output_tmpfs_drained',False),
          ('d','final_stdio_fixture_checked_retained_executable',False),('d','invocation_id','0'*32),('d','replay_admitted',True),
          ('d','schema','foundation-229-old-worker-drain-v1'),('rec','native_tests_passed',10),('rec','source','a'*40),
          ('rec','features',['epoch229-hourly-window-98986209-bank98979572']),('rec','worker_sha256','0'*64),
          ('rec','production_source_restored',False),('rec','retained_production_binary_unchanged',False),('rec','candidate_build_sha256','5'*64),('rec','schema','foreign-worker'),('rec','native_test_selectors',[]),('rec','command_results',[]),('rec','dependency_test_overlay',{}),('rec','stdio_artifact',{}),('rec','production_artifact',{}),('rec','cargo_companion',{}),('d','stdio_artifact',{}),('rec','toolchain','unknown'),('rec','native_tests_sha256','5'*64),('admit','unit','wrong.service'),('admit','maximum_seconds',1000),('admit','no_swap',False),('admit','memory_max_bytes',25<<30),('admit','replay_admitted',True),('admit','publication_authorized',True),('d','invocation_id','2'*32)]
        for which,key,value in cases:
            self.setUp();getattr(self,which)[key]=value
            with self.subTest(which=which,key=key),self.assertRaises((AssertionError,KeyError)):self.valid()
    def test_transcript_selection_and_final_stdio(self):
        self.text=self.text.replace(' ... ok',' ... FAILED',1)
        with self.assertRaises(AssertionError):self.valid()
        self.setUp();idx=[i for i,v in enumerate(self.r['argv']) if v[1]=='test'];a,b=idx[-1],idx[-2];self.r['argv'][a],self.r['argv'][b]=self.r['argv'][b],self.r['argv'][a]
        with self.assertRaises(AssertionError):self.valid()
    def test_inherited_six_feature_union(self):
        source=HERE.parents[2]/'jetstreamer-node/Cargo.toml'
        table=tomllib.loads(source.read_text())['features'];found=set()
        def expand(n):
            if n in found:return
            found.add(n)
            for child in table[n]:
                self.assertIn(child,table);expand(child)
        expand(M['FEATURE']);self.assertEqual(found,set(M['FEATURES']))
        self.assertEqual(json.loads((HERE/'recipe.json').read_bytes())['resolved_features'],M['FEATURES'])
    def test_donor_compiler_vectors_and_environment_retained(self):
        donor=json.loads((V/'horizon229-98985338-parent-build-dec11-v1/controls/compiler-manifest.json').read_bytes())['exact_compiler_recipe']['parent']
        new=json.loads((HERE/'recipe.json').read_bytes())
        self.assertEqual(new['argv'],[[M['FEATURE'] if x==donor['feature'] else x for x in v] for v in donor['argv']])
        for key in ('environment','toolchain','static_rocksdb','link_wrapper'):
            self.assertEqual(new[key],donor[key])
        self.assertEqual(new['post_build']['expected_slots'],donor['post_build']['expected_slots'][:3]+[98994104])
        self.assertEqual(new['proposal']['wall_seconds'],1200)
        self.assertTrue(new['proposal']['candidate_timing_approval_pending'])
    def test_build_keeps_original_first_causal_slot_and_new_pin(self):
        s=(HERE/'build.py').read_text();self.assertIn('JETSTREAMER_EPOCH229_98989414_WORKER_SHA256',s)
        self.assertNotIn('JETSTREAMER_EPOCH229_98979572_WORKER_SHA256',s)
        self.assertNotIn('JETSTREAMER_EPOCH229_98981869_WORKER_SHA256',s)
        self.assertIn("set(cmds['resolved_features'])",s)
        self.assertIn('foundation-epoch229-retained-98994104-bank98989414-parent-capability-v1',s)
        node=(HERE.parents[2]/'jetstreamer-node/src/called_program_demotion/epoch229_cold_98979572.rs').read_text()
        self.assertIn('DIVERGENT_SLOT: u64 = 98_979_572;',node)
        self.assertIn('qualification-229-98994104-bank98989414-disk-v1',node)
    def test_fitter_uses_the_sealed_corrective_fleet_actor(self):
        fit=runpy.run_path(str(HERE/'fit.py'))
        worker=M['WORKER_KIT']/'controls/fit.py'
        self.assertEqual(worker.read_text().replace('{20,21}','{60,61}'),(HERE/'fit.py').read_text())
        self.assertEqual(hashlib.sha256(fit['HELPER'].read_bytes()).hexdigest(),'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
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
        identity={'device':os.makedev(259,1),'inode':4084181}
        for root,target in [('/','/'),('/private/target.raw','/unrelated/name'),('/private/target.raw','/hidden')]:
            self.assertTrue(c['mount_can_expose_image'](['1','0','259:1',root,target,'rw'],identity))
        self.assertFalse(c['mount_can_expose_image'](['1','0','0:202','/','/run/credentials/systemd-networkd.service','ro'],identity))
        for device in ('bad','259',':1','259:x'):
            with self.assertRaises(AssertionError):c['mount_can_expose_image'](['1','0',device,'/','/x','ro'],identity)
    def test_source_group_exact_git_bytes_and_blobs(self):
        group=json.loads((HERE/'parent-sources.json').read_bytes());self.assertEqual(len(group['parent_sources']),764)
        for row in group['parent_sources']:
            data=subprocess.check_output(['git','-C',str(HERE.parents[2]),'show',M['REV']+':'+row['file']])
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

    def test_current_native_release_and_image_custodian_are_exact(self):
        fit=runpy.run_path(str(HERE/'fit.py'))
        self.assertEqual(str(M['RELEASE']),'/var/lib/jetstreamer/horizon231-99950049-controls-dec12-v3-native/native-roster-release.json')
        c=runpy.run_path(str(HERE/'custody.py'))
        receipt=V/'horizon212-91671049-parent-build-dec12-v1/verified-drain.json'
        self.assertEqual(hashlib.sha256(receipt.read_bytes()).hexdigest(),c['DONOR_SHA'])
        body=json.loads(receipt.read_bytes())
        self.assertEqual(c['EXPECTED']['allocated_bytes'],body['target_image_postexit_allocated_bytes'])
        self.assertEqual(c['EXPECTED']['allocated_bytes'],5605908480)
        self.assertEqual(M['DONOR_IID'],body['invocation'])
        self.assertEqual(c['EXPECTED']['mtime_ns'],1797051491544664475)
    def test_new_verifier_retains_hardened_source_watch_protocol(self):
        self.assertEqual(hashlib.sha256((HERE/'source_watches.py').read_bytes()).hexdigest(),'eaa08f4811926e3415e0e27b03cb76ad7b14f417b2b07e76f8548811f0a9b960')
        text=(HERE/'verify-drain.py').read_text()
        for token in ['unique_cargo_files_rehashed_from_unmounted_ext4','native_absent_git_watch_paths','native_directory_source_coverage',"assert checked_source_watches()", "assert ref(__file__)==independent_verifier", "binding['controls']['verify-drain.py']==independent_verifier"]:
            self.assertIn(token,text)
        self.assertNotIn('independent-verifier-source-watch-refusal.json',text)
        self.assertNotIn('b633715f0a8849bf92fb172cdae1298a',text)
    def test_preparation_is_plan_only_without_explicit_seal(self):
        text=(HERE/'prepare.py').read_text();node=ast.parse(text)
        main=next(n for n in node.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        guards=[n for n in ast.walk(main) if isinstance(n,ast.If) and isinstance(n.test,ast.Attribute) and n.test.attr=='seal']
        self.assertEqual(len(guards),1)
        self.assertIn('subprocess.run([str(sealer)',ast.get_source_segment(text,guards[0]))
        self.assertIn("parser.add_argument('--stage'",text)

if __name__=='__main__':unittest.main()
