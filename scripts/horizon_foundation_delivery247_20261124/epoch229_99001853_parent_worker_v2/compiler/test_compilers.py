"""Metadata tests only; never invoke a compiler, resource fit, mount, or service."""
import ast, copy, datetime, hashlib, json, os, runpy, tomllib, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
HERE=HERE/'parent'
M=runpy.run_path(str(HERE/'common.py'))
Q=M['Q']
read=lambda name:json.loads(M['resource'](name).read_bytes())
V=Path('/var/lib/jetstreamer')

class Metadata(unittest.TestCase):
    def setUp(self):
        self.r=json.loads(M['resource']('worker-recipe.json').read_bytes())
        tests=[v[v.index('--')-1] for v in self.r['argv'] if v[1]=='test']
        self.text='\n'.join('test '+n+' ... ok\ntest result: ok. 1 passed; 0 failed' for n in tests)
        self.d=dict(schema='foundation-229-99001853-retained-candidate-worker-drain-v1',producer_cgroup_drained=True,
          compiler_private_work_tmpfs_drained=True,retained_output_tmpfs_drained=True,final_stdio_fixture_checked_retained_executable=True,
          publication_authorized=False,replay_admitted=False,invocation_id='1'*32,admission={'sha256':'2'*64},worker={'sha256':'3'*64},test_transcript={'sha256':'4'*64})
        self.rec=dict(invocation_id='1'*32,admission_sha256='2'*64,source=M['REV'],features=[M['WORKER_FEATURE']],
          worker_sha256='3'*64,native_tests_sha256='4'*64,native_tests_passed=26,backend='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate',
          publication_authorized=False,toolchain='rustc 1.51.0 (2fd73fabe 2021-03-23)')
        self.rec.update(schema='foundation-epoch229-99001853-retained-historical-worker-build-v1',native_test_selectors=self.r['test_selectors'], command_results=[dict(argv=a,scope=self.r['command_scopes'][i],index=i,exit_code=0) for i,a in enumerate(self.r['argv'])], candidate_build_sha256='3'*64,retained_production_binary_unchanged=True,production_source_restored=True,dependency_test_overlay=self.r['dependency_test_overlay'])
        artifact_fixture=runpy.run_path(str(HERE/'fixture_worker.py'))['fixture_receipt'](self.r)
        self.rec.update(artifact_fixture)
        self.rec.update(cache=self.r['locked_cache'],verified_source_files=291,checked_registry_archives=['x'],used_registry_archives=['x'])
        self.d.update(retained_production_artifact=copy.deepcopy(self.rec['production_artifact']),stdio_artifact=copy.deepcopy(self.rec['stdio_artifact']),cargo_companion=copy.deepcopy(self.rec['cargo_companion']))
        self.launch=dict(owner=dict(AllowedCPUs='0-3',InvocationID='1'*32,MemoryMax=str(24<<30),MemorySwapMax='0'),admission={'sha256':'2'*64})
        self.admit=dict(cpus=[0,1,2,3],fit={'cpus':[0,1,2,3],'siblings':[64,65,66,67]},source_revision=M['REV'],unit='qa-foundation-229-99001853-retained-worker-build-dec12-v2.service',maximum_seconds=1440,memory_max_bytes=24<<30,no_swap=True,replay_admitted=False,publication_authorized=False)
    def valid(self):return M['worker_fields'](self.d,self.rec,self.launch,self.admit,self.r,self.text)
    def test_exact_twenty_six_future_worker_metadata(self):
        self.assertEqual(len(self.valid()),26)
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
    def test_four_cores_preserve_the_accepted_job_limit(self):
        for role in ('parent','worker'):
            proposed=Q['recipe_changes'](role)
            self.assertEqual(proposed['proposal']['logical_cpu_ids'],[0,1,2,3])
            self.assertEqual(proposed['proposal']['physical_siblings'],[64,65,66,67])
            self.assertEqual(proposed['environment']['CARGO_BUILD_JOBS'],'2')
            self.assertEqual(proposed['proposal']['cargo_jobs'],2)

    def test_inherited_nine_feature_union(self):
        source=M['REPO']/'jetstreamer-node/Cargo.toml'
        table=tomllib.loads(source.read_text())['features'];found=set()
        def expand(n):
            if n in found:return
            found.add(n)
            for child in table[n]:
                self.assertIn(child,table);expand(child)
        expand(M['FEATURE']);self.assertEqual(found,set(M['FEATURES']))
        self.assertEqual(json.loads(M['resource']('recipe.json').read_bytes())['resolved_features'],M['FEATURES'])
    def test_window_strictly_covers_compiler_and_verification(self):
        b=dict(maximum_seconds=1200,next_routine_not_before_utc='2026-12-10T23:38:09+00:00')
        deadline=datetime.datetime.fromisoformat(b['next_routine_not_before_utc']).timestamp()
        M['check_window'](b,deadline-1381)
        for now in (deadline-1380,deadline-1200,deadline):
            with self.assertRaises(AssertionError):M['check_window'](b,now)
    def test_no_early_affinity_no_cleanup_or_seed_overwrite(self):
        src=(HERE/'seed_cache.py').read_text()
        self.assertLess(src.index("fit=fitter['live']"),src.index('os.sched_setaffinity'))
        self.assertLess(src.index('os.sched_setaffinity'),src.index('proof,readback=original_evidence'))
        self.assertIn("'--sparse=always','--reflink=never'",src)
        self.assertIn("source_sha==copy_sha and int(source_sha,16)",src)
        self.assertIn("os.fsencode(directory),1)",src)
        self.assertNotIn('unlink(',src)
        self.assertNotIn('rmdir(',src)
        verifier=(HERE/'verify-drain.py').read_text()
        self.assertLess(verifier.index("fit=fitter['live']"),verifier.index('os.sched_setaffinity'))
        self.assertIn("pass_fds=(fd.fileno(),)",verifier)
        for file in ('seed_cache.py','verify-drain.py','launch.py'):
            text=(HERE/file).read_text()
            self.assertIn('LOCK',text)
            self.assertIn('fcntl.LOCK_EX|fcntl.LOCK_NB',text)
            ast.parse(text)

    def test_admission_must_bind_exact_pair_and_clone(self):
        verify=runpy.run_path(str(HERE/'verify-drain.py'))['admission_fields']
        launch=dict(owner=dict(ControlGroup='/system.slice/'+M['UNIT'],AllowedCPUs='0-3',
                    MemoryMax=str(28<<30),MemorySwapMax='0',MainPID='15'))
        custody=dict(path=str(M['CUSTODY_REF']),sha256='5'*64)
        args=dict(schema='foundation-229-99001853-retained-parent-compiler-admission-v1',
            revision=M['REV'],unit=M['UNIT'],cpus=[0,1,2,3],fit=dict(cpus=[0,1,2,3],siblings=[64,65,66,67]),
            time_limit=1200,swap_bytes=0,hard_memory_bytes=28<<30,scratch_tmpfs_bytes=8<<30,
            hard_image_bytes=12<<30,executable_and_evidence_limit_bytes=256<<20,
            actor='compiler',linker_wrapper='link',worker_binding='evidence',worker_drain='worker-drain',
            worker='new-worker',released_custody=custody,target_custody={'sha256':'5'*64},
            copy_pid1_success_cursor='pid1',manifest='manifest',target_image=str(M['IMAGE']),
            replay_admitted=False,publication_authorized=False)
        binding=dict(controls={'build.py':'compiler','parent-link.py':'link'},
            metadata_files={'verified-worker-input.json':'evidence','compiler-manifest.json':'manifest'},
            worker_binding=dict(worker='new-worker'),worker_drain='worker-drain',released_custody=custody,
            copy_pid1_success_cursor='pid1')
        self.assertTrue(verify(launch,args,binding))
        for change in (dict(worker='old-worker'),dict(worker_drain='other'),dict(cpus=[60,61]),
             dict(target_image=str(M['SEED_IMAGE'])),dict(copy_pid1_success_cursor=''),
             dict(target_custody={'sha256':'4'*64}),dict(artifact='x',actor='other'),
             dict(swap_bytes=1),dict(publication_authorized=True),dict(hard_image_bytes=0)):
            with self.assertRaises(AssertionError):verify(launch,args|change,binding)


    def test_fixed_pair_and_budgets(self):
        self.assertIsNone(M['selection']([]))
        for length in range(1,6):
            with self.assertRaises(AssertionError):
                M['selection'](['x']*length)
        worker=runpy.run_path(str(HERE.parent/'worker/launch.py'))
        deadline='2026-12-12T23:40:31Z'
        stamp=datetime.datetime.fromisoformat(deadline).timestamp()
        args=dict(next_routine_not_before_utc=deadline)
        worker['check_window'](args,stamp-1621)
        with self.assertRaises(AssertionError):worker['check_window'](args,stamp-1620)
        for limit in (M['COPY_SECONDS'],M['CUSTODY_ALLOWANCE']):
            M['clock'](deadline,limit,stamp-limit-1)
            with self.assertRaises(AssertionError):M['clock'](deadline,limit,stamp-limit)
        self.assertEqual((worker['MEMORY'],worker['EVIDENCE'],worker['HANDBACK']),(24<<30,64<<20,64<<20))
        self.assertEqual((M['MEMORY'],M['EVIDENCE'],M['IMAGE_BYTES']),(28<<30,256<<20,12<<30))
        self.assertEqual(M['CPUS'],{0,1,2,3})

    def test_exact_parent_vectors(self):
        donor_path=M['WORK'].parent/'epoch229_98989675_parent/recipe.json'
        donor=dict(exact_compiler_recipe=dict(parent=json.loads(donor_path.read_bytes())))
        self.assertEqual(M['ref'](M['resource']('recipe.json'))['sha256'],M['RECIPE_SHA'])
        self.assertTrue(M['recipe_fields'](read('recipe.json'),donor))
        for change in (lambda r:r['proposal'].update(logical_cpu_ids=[60,61]),
                       lambda r:r['proposal'].update(physical_siblings=[65,66,67]),
                       lambda r:r['proposal'].update(wall_seconds=1201),
                       lambda r:r['argv'][0].remove('--frozen'),
                       lambda r:r['argv'][1].remove('--exact'),
                       lambda r:r['argv'][-1].pop(),
                       lambda r:r['argv'].pop(),
                       lambda r:r['post_build'].update(capability_schema='previous'),
                       lambda r:r['resolved_features'].pop(),
                       lambda r:r['late_bound_environment'].clear(),
                       lambda r:r['environment'].update(CARGO_NET_OFFLINE='false'),
                       lambda r:r['static_rocksdb'].update(sha256='0'*64)):
            recipe=read('recipe.json')
            change(recipe)
            with self.assertRaises(AssertionError):M['recipe_fields'](recipe,donor)

    def test_worker_vectors_and_materialized_overlay(self):
        contract=runpy.run_path(str(HERE.parent/'worker/test_contract.py'))
        self.assertTrue(contract['validate_recipe'](self.r))
        for change in (lambda v:v['argv'].pop(),lambda v:v['test_selectors'].pop(-2),
                       lambda v:v['artifact_contract'].update(stdio_command_index=25),
                       lambda v:v['argv'][8].append('--example')):
            trial=copy.deepcopy(self.r)
            change(trial)
            with self.assertRaises(AssertionError):contract['validate_recipe'](trial)
        scope=M['REPO']/'historical-runtime/v1_6_20'
        orig={k:(scope/k).read_bytes() for k in ('Cargo.lock','Cargo.toml')}
        overlays=contract['overlay_bytes'](M['WORK'].parent/'epoch229_98989675_worker',self.r,orig)
        self.assertTrue(contract['validate_overlay'](orig['Cargo.toml'],orig['Cargo.lock'],overlays['Cargo.toml'],overlays['Cargo.lock']))

    def test_preparation_members(self):
        common=Q['expected_files']('parent')
        worker=Q['expected_files']('worker')
        shared={k for k in common.keys()&worker.keys() if common[k]==worker[k]}
        self.assertEqual(shared,{'qualification.py','artifact_custody.py','bridge.json','fit.py',
                                 'current_capacity.py','account_controller.py','dispatch230.py'})
        files=Q['operator_files']()
        for kind in ('parent','worker'):
            src=HERE.parent/kind
            prep=runpy.run_path(str(src/'prepare.py'))
            self.assertEqual(prep['M']['CONTROL'].parent,prep['M']['KIT'])
            launch=runpy.run_path(str(src/'launch.py'))
            self.assertEqual(set(Q['expected_files'](kind)),launch['MEMBERS'])
            for name,rel in Q['expected_files'](kind).items():
                self.assertEqual(Path(name).name,name)
                self.assertEqual(files[rel],M['ref'](M['OPERATOR']/rel)['sha256'])
            self.assertNotEqual(Q['expected_files'](kind)['recipe.json'],Q['expected_files'](kind)['bridge.json'])
            for n in ('build.py','launch.py'):
                text=(src/n).read_text()
                self.assertIn(launch['UNIT'] if n=='build.py' else 'UNIT',text)
                self.assertNotIn('CPUs=0-1',text)
                self.assertNotIn('[0,1]',text)
            src_txt=(src/'launch.py').read_text()
            self.assertIn('AllowedCPUs=0-3',src_txt)
            self.assertIn('CPUAffinity=0-3',src_txt)
            self.assertIn('MemorySwapMax=0',src_txt)
            self.assertIn('LOCK_EX|',src_txt.replace(' ',''))
        self.assertEqual(M['ref'](M['resource']('parent-link.py'))['sha256'],read('recipe.json')['link_wrapper']['sha256'])
        self.assertTrue("mode=0o555 if name=='parent-link.py' else 0o444" in (HERE/'prepare.py').read_text())
        self.assertIn(M['ref'](M['resource']('retained_protocol.py'))['sha256'],(HERE/'verify-drain.py').read_text())
        self.assertIn(M['ref'](M['resource']('source_watches.py'))['sha256'],(HERE/'verify-drain.py').read_text())
        fit=runpy.run_path(str(HERE.parent/'fit.py'))
        self.assertEqual(fit['PROJECT_SHA'],files[common['account_controller.py']])
        self.assertEqual(fit['FITTER_SHA'],'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')

    def test_cross_module_loads(self):
        for path in HERE.parent.rglob('*.py'):
            ast.parse(path.read_bytes())
        self.assertTrue(runpy.run_path(str(HERE/'seed_cache.py'))['WRITER']['UUID']==M['SEED_UUID'])
        self.assertTrue(runpy.run_path(str(HERE/'confirm.py'))['KIT']==M['KIT'])
        self.assertEqual(runpy.run_path(str(HERE/'verify-drain.py'))['CONTROLS'],M['CONTROL'])
        self.assertEqual(M['WRITER']['DRAIN'],M['CACHE_DONOR'])
        self.assertEqual(M['WRITER']['REV'],Q['PREVIOUS'])
        self.assertEqual(M['WORKER_KIT'],runpy.run_path(str(HERE.parent/'worker/launch.py'))['KIT'])
        for path in ('common.py','launch.py','build.py','confirm.py','verify-drain.py','prepare.py','seed_cache.py'):
            body=(HERE/path).read_text()
            self.assertNotIn("0-1'",body)
            self.assertNotIn("98994104-bank98989675-parent-build-dec12-v1",body)

    def test_retained_include(self):
        rp=runpy.run_path(str(HERE/'retained_protocol.py'))
        self.assertEqual(rp['ARTIFACTS'],M['WRITER']['ARTIFACTS'])
        self.assertEqual(rp['DONOR'],M['CACHE_DONOR'])
        self.assertEqual(rp['OLD_ROOT'],M['WRITER']['OLD_ROOT'])
        self.assertEqual(rp['NEW_ROOT'],M['REPO'])
        old=rp['OLD_ROOT']/rp['ALIAS']
        new=rp['NEW_ROOT']/rp['SCHEMA']
        prefix='/work/target/release/jetstreamer-node: '
        self.assertEqual(rp['normalize_depfile']((prefix+str(old)).encode()).decode().strip(),prefix+str(new))
        for paths in [str(old)+' '+str(new),str(old)+' '+str(old),str(old)+'x',str(new)]:
            with self.assertRaises(AssertionError):rp['normalize_depfile']((prefix+paths).encode())

if __name__=='__main__':unittest.main()
