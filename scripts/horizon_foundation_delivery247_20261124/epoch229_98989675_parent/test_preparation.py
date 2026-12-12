"""Metadata tests only; never invoke a compiler, resource fit, mount, or service."""
import ast, copy, datetime, hashlib, json, os, runpy, tomllib, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
V=Path('/var/lib/jetstreamer')

class Metadata(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((HERE/'worker-recipe.json').read_bytes())
        tests=[v[v.index('--')-1] for v in self.r['argv'] if v[1]=='test']
        self.text='\n'.join('test '+n+' ... ok\ntest result: ok. 1 passed; 0 failed' for n in tests)
        self.d=dict(schema='foundation-229-98994104-bank98989675-candidate-worker-drain-v1',producer_cgroup_drained=True,
          compiler_private_work_tmpfs_drained=True,retained_output_tmpfs_drained=True,final_stdio_fixture_checked_retained_executable=True,
          publication_authorized=False,replay_admitted=False,invocation_id='1'*32,admission={'sha256':'2'*64},worker={'sha256':'3'*64},test_transcript={'sha256':'4'*64})
        self.rec=dict(invocation_id='1'*32,admission_sha256='2'*64,source=M['REV'],features=[M['WORKER_FEATURE']],
          worker_sha256='3'*64,native_tests_sha256='4'*64,native_tests_passed=25,backend='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate',
          publication_authorized=False,toolchain='rustc 1.51.0 (2fd73fabe 2021-03-23)')
        self.rec.update(schema='foundation-epoch229-98994104-bank98989675-historical-worker-build-v1',native_test_selectors=self.r['test_selectors'], command_results=[dict(argv=a,scope=self.r['command_scopes'][i],index=i,exit_code=0) for i,a in enumerate(self.r['argv'])], candidate_build_sha256='3'*64,retained_production_binary_unchanged=True,production_source_restored=True,dependency_test_overlay=self.r['dependency_test_overlay'])
        artifact_fixture=runpy.run_path(str(HERE/'fixture_worker.py'))['fixture_receipt'](self.r)
        self.rec.update(artifact_fixture)
        self.rec.update(cache=self.r['locked_cache'],verified_source_files=291,checked_registry_archives=['x'],used_registry_archives=['x'])
        self.d.update(retained_production_artifact=copy.deepcopy(self.rec['production_artifact']),stdio_artifact=copy.deepcopy(self.rec['stdio_artifact']),cargo_companion=copy.deepcopy(self.rec['cargo_companion']))
        self.launch=dict(owner=dict(AllowedCPUs='0-3',InvocationID='1'*32,MemoryMax=str(24<<30),MemorySwapMax='0'),admission={'sha256':'2'*64})
        self.admit=dict(cpus=[0,1,2,3],fit={'cpus':[0,1,2,3],'siblings':[64,65,66,67]},source_revision=M['REV'],unit='qa-foundation-229-98994104-bank98989675-worker-build-dec12-v1.service',maximum_seconds=1440,memory_max_bytes=24<<30,no_swap=True,replay_admitted=False,publication_authorized=False)
    def valid(self):return M['worker_fields'](self.d,self.rec,self.launch,self.admit,self.r,self.text)
    def test_exact_twenty_five_future_worker_metadata(self):
        self.assertEqual(len(self.valid()),25)
    def test_foreign_or_incomplete_worker_is_rejected(self):
        cases=[('d','producer_cgroup_drained',False),('d','compiler_private_work_tmpfs_drained',False),('d','retained_output_tmpfs_drained',False),
          ('d','final_stdio_fixture_checked_retained_executable',False),('d','invocation_id','0'*32),('d','replay_admitted',True),
          ('d','schema','foundation-229-old-worker-drain-v1'),('rec','native_tests_passed',10),('rec','source','a'*40),
          ('rec','features',['epoch229-hourly-window-98986209-bank98979572']),('rec','worker_sha256','0'*64),
          ('rec','production_source_restored',False),('rec','retained_production_binary_unchanged',False),('rec','candidate_build_sha256','5'*64),('rec','schema','foreign-worker'),('rec','native_test_selectors',[]),('rec','command_results',[]),('rec','dependency_test_overlay',{}),('rec','stdio_artifact',{}),('rec','production_artifact',{}),('rec','cargo_companion',{}),('d','stdio_artifact',{}),('rec','toolchain','unknown'),('rec','native_tests_sha256','5'*64),('admit','unit','wrong.service'),('admit','maximum_seconds',1000),('admit','no_swap',False),('admit','memory_max_bytes',25<<30),('admit','replay_admitted',True),('admit','publication_authorized',True),('d','invocation_id','2'*32),('rec','verified_source_files',290),('rec','used_registry_archives',['wrong']),('admit','cpus',[60,61]),('rec','cache',{})]
        for which,key,value in cases:
            self.setUp();getattr(self,which)[key]=value
            with self.subTest(which=which,key=key),self.assertRaises((AssertionError,KeyError)):self.valid()
    def test_transcript_selection_and_final_stdio(self):
        self.text=self.text.replace(' ... ok',' ... FAILED',1)
        with self.assertRaises(AssertionError):self.valid()
        self.setUp();idx=[i for i,v in enumerate(self.r['argv']) if v[1]=='test'];a,b=idx[-1],idx[-2];self.r['argv'][a],self.r['argv'][b]=self.r['argv'][b],self.r['argv'][a]
        with self.assertRaises(AssertionError):self.valid()
    def test_inherited_eight_feature_union(self):
        source=M['REPO']/'jetstreamer-node/Cargo.toml'
        table=tomllib.loads(source.read_text())['features'];found=set()
        def expand(n):
            if n in found:return
            found.add(n)
            for child in table[n]:
                self.assertIn(child,table);expand(child)
        expand(M['FEATURE']);self.assertEqual(found,set(M['FEATURES']))
        self.assertEqual(json.loads((HERE/'recipe.json').read_bytes())['resolved_features'],M['FEATURES'])
    def test_donor_compiler_vectors_and_environment_retained(self):
        donor=M['bound'](M['DONOR_MANIFEST'])['exact_compiler_recipe']['parent']
        new=json.loads((HERE/'recipe.json').read_bytes())
        self.assertEqual(new['argv'],[[M['FEATURE'] if x==donor['feature'] else x for x in v] for v in donor['argv']])
        for key in ('environment','toolchain','static_rocksdb','link_wrapper'):
            self.assertEqual(new[key],donor[key])
        self.assertEqual(new['post_build']['expected_slots'],donor['post_build']['expected_slots'][:3]+[98994104])
        self.assertEqual(new['proposal']['wall_seconds'],1200)
        self.assertTrue(new['proposal']['candidate_timing_approval_pending'])
    def test_build_keeps_original_first_causal_slot_and_new_pin(self):
        s=(HERE/'build.py').read_text();self.assertIn('JETSTREAMER_EPOCH229_98989675_WORKER_SHA256',s)
        self.assertNotIn('JETSTREAMER_EPOCH229_98979572_WORKER_SHA256',s)
        self.assertNotIn('JETSTREAMER_EPOCH229_98981869_WORKER_SHA256',s)
        self.assertIn("set(cmds['resolved_features'])",s)
        self.assertIn('foundation-epoch229-retained-98994104-bank98989675-parent-capability-v1',s)
        node=(M['REPO']/'jetstreamer-node/src/called_program_demotion/epoch229_cold_98979572.rs').read_text()
        self.assertIn('DIVERGENT_SLOT: u64 = 98_979_572;',node)
        self.assertIn('qualification-229-98994104-bank98989675-disk-v1',node)
    def test_fitter_uses_the_sealed_corrective_fleet_actor(self):
        fit=runpy.run_path(str(HERE/'fit.py'))
        worker=HERE.parent/'epoch229_98989675_worker/fit.py'
        self.assertEqual(worker.read_text(),(HERE/'fit.py').read_text())
        self.assertEqual(hashlib.sha256(fit['HELPER'].read_bytes()).hexdigest(),'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
    def test_window_strictly_covers_compiler_and_verification(self):
        b=dict(maximum_seconds=1200,next_routine_not_before_utc='2026-12-10T23:38:09+00:00')
        deadline=datetime.datetime.fromisoformat(b['next_routine_not_before_utc']).timestamp()
        M['check_window'](b,deadline-1381)
        for now in (deadline-1380,deadline-1200,deadline):
            with self.assertRaises(AssertionError):M['check_window'](b,now)
    def test_image_consumer_identity_detects_foreign_bind_name(self):
        c=runpy.run_path(str(HERE/'custody.py'))
        from types import SimpleNamespace
        original={'device':66305,'inode':4084181}
        for dev,ino,expected in ((66305,4084181,True),(66305,4084182,False),(5,4084181,False)):
            path=SimpleNamespace(st_dev=dev,st_ino=ino)
            self.assertEqual(c['is_image_stat'](path,original),expected)
    def test_mount_device_filter_retains_all_same_filesystem_aliases(self):
        c=runpy.run_path(str(HERE/'custody.py'))
        identity={'device':os.makedev(259,1),'inode':4084181}
        for root,target in [('/','/'),('/private/target.raw','/unrelated/name'),('/private/target.raw','/hidden')]:
            self.assertTrue(c['mount_can_expose_image'](['1','0','259:1',root,target,'rw'],identity))
        self.assertFalse(c['mount_can_expose_image'](['1','0','0:202','/','/run/credentials/systemd-networkd.service','ro'],identity))
        for device in ('bad','259',':1','259:x'):
            with self.assertRaises(AssertionError):c['mount_can_expose_image'](['1','0',device,'/','/x','ro'],identity)
    def test_source_group_exact_git_bytes_and_blobs(self):
        group=json.loads((HERE/'parent-sources.json').read_bytes());self.assertEqual(len(group['parent_sources']),765)
        M['Q']['blobs'](M['REV'],{r['file']:r['sha256'] for r in group['parent_sources']})
        for row in group['parent_sources']:
            path=M['REPO']/row['file']
            data=os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),row['sha256'],row['file'])
            self.assertEqual(len(data),row['bytes'])
    def test_every_source_parses_without_execution(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
        launch=runpy.run_path(str(HERE/'launch.py'))
        self.assertEqual(launch['UNIT'],M['UNIT']);self.assertEqual(launch['CONTROL'],M['CONTROL'])
    def test_linker_mode_and_guard_source_only(self):
        text=(HERE/'prepare.py').read_text()
        self.assertIn("mode=0o555 if name=='parent-link.py' else 0o444",text)
        wrapper=(HERE/'parent-link.py').read_text()
        self.assertIn('assert rustc==expected',wrapper)
        self.assertIn("if is_node or is_test:",wrapper)
        recipe=json.loads((HERE/'recipe.json').read_bytes())
        self.assertEqual(M['ref'](HERE/'parent-link.py')['sha256'],recipe['link_wrapper']['sha256'])
    def test_current_native_release_and_actual_donor_chain(self):
        self.assertTrue(M['Q']['RELEASE']['sha256'].startswith('4c596a03'))
        self.assertTrue(M['Q']['ACCEPTED']['fleet']['sha256'].startswith('0c653b67'))
        d,products,prior,binding=M['lineage']()
        self.assertEqual(d['invocation'],'2ce6c3f71b004f828120751cdba97ecd')
        self.assertEqual(len(products),1847)
        self.assertEqual(prior['original_image']['allocated_bytes'],5816406016)
        self.assertEqual(prior['original_sha256'],M['SEED_SHA'])
        self.assertEqual(binding['compiler_predecessor']['donor'],M['COMPILER_DONOR'])
        self.assertEqual(binding['artifacts'],runpy.run_path(str(HERE/'retained_protocol.py'))['ARTIFACTS'])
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
        self.assertIn("Q['seal'](bound(plan),plan)",ast.get_source_segment(text,guards[0]))
        self.assertIn("parser.add_argument('--stage'",text)

if __name__=='__main__':unittest.main()
