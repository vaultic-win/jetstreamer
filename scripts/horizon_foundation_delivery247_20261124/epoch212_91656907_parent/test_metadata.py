"""Metadata-only production-predicate tests. No compiler, image, census or service."""
import ast,copy,datetime,hashlib,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'));C=runpy.run_path(str(HERE/'contract.py'))
OLD=HERE.parent/'epoch212_91649763_parent'
def doc(p):return json.loads(Path(p).read_bytes())
def function(path,name):return ast.dump(next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name))

class Metadata(unittest.TestCase):
    def setUp(self):
        self.recipe=doc(HERE/'recipe-template.json')
        self.d=dict(schema='foundation-epoch231-retained-99941839-parent-verified-drain-v2',unit=M['DONOR_CONTRACT']['unit'],
            invocation=M['DONOR_CONTRACT']['invocation'],admission={'path':'/synthetic/admission','sha256':'2'*64},source_revision=M['DONOR_CONTRACT']['source_revision'],parent={'path':'/synthetic/parent','sha256':'4'*64},
            worker={'path':'/synthetic/worker','sha256':'5'*64},cgroup_drained=True,mount_drained=True,causal_bank_test_run=False,runtime_probes_run=False,
            publication_authorized=False,replay_admitted=False,image_filesystem_uuid=M['IMAGE_UUID'],original_target_custody={'path':'/synthetic/custody','sha256':'6'*64},
            features=M['DONOR_FEATURES'],passed_native_tests=M['DONOR_TESTS'],source_packet=M['DONOR_CONTRACT']['source_packet'],
            unique_cargo_files_rehashed_from_unmounted_ext4=1840,native_registry_packages=1171,target_image_postexit_allocated_bytes=5<<30,
            native_registered_checkout_inputs={'synthetic.rs':'7'*64},native_directory_watches={'src':'8'*40},native_git_watches={'HEAD':'9'*64},boot_id='synthetic-boot')
        self.launch=dict(owner={'InvocationID':self.d['invocation']},admission=self.d['admission'])
        self.admission=dict(unit=self.d['unit'],target_image=str(M['IMAGE']),target_custody=self.d['original_target_custody'],revision=self.d['source_revision'],
            source_packet=self.d['source_packet'],worker=self.d['worker'])
        self.build=dict(invocation_id=self.d['invocation'],source=self.d['source_revision'],parent=self.d['parent'],source_packet=self.d['source_packet'],worker=self.d['worker'],
            cargo_argv=M['DONOR_CONTRACT']['argv'][0],test_compile_argv=M['DONOR_CONTRACT']['argv'][1],
            tests={n:'running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;' for n in M['DONOR_TESTS']})
        harness={'path':'/work/target/release/deps/jetstreamer_node-0123456789abcdef','sha256':'a'*64}
        runs={n:{'path':'/synthetic/test-'+str(i),'sha256':hashlib.sha256(n.encode()).hexdigest()} for i,n in enumerate(M['DONOR_TESTS'])}
        self.build.update(test_harness=harness,test_runs=runs)
        self.d.update(test_harness=harness,test_runs=runs,cargo_command_count=2,cargo_build_stream_sha256='b'*64,cargo_test_stream_sha256='c'*64,independent_verifier=M['DONOR_CONTRACT']['independent_verifier'])
        self.d.update({key:copy.deepcopy(M['DONOR_CONTRACT'][key]) for key in ('build','source_watch_helper','validator_recovery')})
        self.d['native_symbolic_head_custody']=copy.deepcopy(M['DONOR_CONTRACT']['symbolic_head'])
    def donor(self):M['donor_fields'](self.d,self.launch,self.admission,self.build)
    def test_future_next231_donor_contract(self):self.donor()
    def test_foreign_failed_or_mixed_donor_is_rejected(self):
        changes=[('schema','foundation-epoch229-cold-98984299-parent-verified-drain-v1'),('unit','foreign.service'),('invocation','0'*32),
            ('source_revision','0'*40),('source_revision','a'*40),('cgroup_drained',False),('mount_drained',False),('publication_authorized',True),
            ('replay_admitted',True),('causal_bank_test_run',True),('runtime_probes_run',True),('features',[]),('passed_native_tests',[]),
            ('image_filesystem_uuid','foreign'),('target_image_postexit_allocated_bytes',12<<30),('native_registered_checkout_inputs',{}),
            ('source_packet',{'path':'/foreign','sha256':'1'*64}),('worker',{'path':'/foreign','sha256':'1'*64})]
        for key,value in changes:
            self.setUp();self.d[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):self.donor()
    def test_test_execution_not_selector_presence_is_required(self):
        for text in ('running 0 tests\ntest result: ok. 0 passed; 0 failed;', 'running 1 test\ntest result: FAILED. 0 passed; 1 failed;'):
            self.setUp();self.build['tests'][M['DONOR_TESTS'][0]]=text
            with self.assertRaises(AssertionError):self.donor()
        self.setUp();self.build['test_compile_argv']=self.build['test_compile_argv'][:-1]
        with self.assertRaises(AssertionError):self.donor()
    def test_old_or_unbound_single_harness_donor_rejected(self):
        for field,value in [('schema','foundation-epoch231-retained-99941839-parent-verified-drain-v1'),('cargo_command_count',13),('test_harness',{}),('test_runs',{}),('cargo_test_stream_sha256','0'*64),('independent_verifier',{})]:
            self.setUp();self.d[field]=value
            with self.subTest(field=field),self.assertRaises((AssertionError,KeyError)):self.donor()
    def test_each_harness_run_binds_exact_selector_invocation_and_transcript(self):
        for name in M['DONOR_TESTS']:
            argv=[self.build['test_harness']['path'],name]+(['--ignored'] if name in M['DONOR_CONTRACT']['ignored_tests'] else [])+['--exact','--test-threads=1']
            r=dict(invocation_id=self.build['invocation_id'],harness=self.build['test_harness'],exit_code=0,argv=argv,stdout=self.build['tests'][name],stderr='')
            M['donor_test_run_fields'](name,r,self.build)
            for key,value in [('invocation_id','2'*32),('harness',{}),('exit_code',1),('argv',argv[:-1]),('stdout','running 0 tests'),('stderr','changed')]:
                bad=copy.deepcopy(r);bad[key]=value
                with self.subTest(name=name,key=key),self.assertRaises(AssertionError):M['donor_test_run_fields'](name,bad,self.build)
    def test_future_cache_custody_rejects_identity_or_donor_drift(self):
        r={'path':'/synthetic/drain','sha256':'a'*64}
        c=dict(schema='foundation-212-parent-cache-release-custody-v1',donor=r,boot_id=self.d['boot_id'],donor_invocation=self.d['invocation'],
            direct_consumers=0,current_loop_devices=0,replay_admitted=False,
            image=dict(path=str(M['IMAGE']),filesystem_uuid=M['IMAGE_UUID'],device=66305,inode=6275088,bytes=12<<30,mode=0o100600,uid=0,gid=0,links=1,allocated_bytes=5<<30,mtime_ns=1,ctime_ns=2),
            consumer_check={'matching_consumers':0,'loops':0},unmounted_filesystem_check='synthetic pass',
            capture_actor={'sha256':'b'*64},capture_common={'sha256':'c'*64})
        M['released_fields'](c,r,self.d)
        for key,val in [('inode',6275089),('allocated_bytes',4<<30),('bytes',11<<30),('links',2),('mode',0o100640),('mtime_ns',0)]:
            bad=copy.deepcopy(c);bad['image'][key]=val
            with self.subTest(key=key),self.assertRaises(AssertionError):M['released_fields'](bad,r,self.d)
        bad=copy.deepcopy(c);bad['donor_invocation']='d'*32
        with self.assertRaises(AssertionError):M['released_fields'](bad,r,self.d)
    def test_actual_source_packet_and_checkpoint_cursor_mutations(self):
        source=doc(HERE.parent/'epoch212_91656907_source/prepared/source-prospect.json')
        C['source_fields'](M['SOURCE'],source)
        for key in ['first','last','total_blocks','overlap_positions','normalized_history_accepted','replay_admitted','completed_predecessor','required_new_strict_overlap']:
            bad=copy.deepcopy(source);bad[key]=None
            with self.subTest(key=key),self.assertRaises(AssertionError):C['source_fields'](M['SOURCE'],bad)
        for slot in ['91635541','91642648','91649763']:
            for key in source['checkpoint_obligations'][slot]:
                bad=copy.deepcopy(source);bad['checkpoint_obligations'][slot][key]=None
                with self.subTest(slot=slot,key=key),self.assertRaises(AssertionError):C['source_fields'](M['SOURCE'],bad)
    def test_retained_worker_capability_no_rebuild_for_bounds(self):
        cap=doc(M['CAPABILITY']['path']);source=doc(HERE.parent/'epoch212_91656907_source/prepared/source-prospect.json')
        M['worker_fields'](cap,source)
        bad=copy.deepcopy(cap);bad['worker_internal_guard']['maximum_slot_exclusive']=91656907
        with self.assertRaises(AssertionError):M['worker_fields'](bad,source)
    def test_exact_two_cargo_vectors_and_ten_native_selectors(self):
        old=doc(OLD/'recipe.json');C['recipe_fields'](self.recipe,template=True)
        self.assertEqual(self.recipe['argv'],old['argv']);self.assertEqual(self.recipe['tests'][:6],old['tests'])
        self.assertEqual((len(self.recipe['tests']),len(self.recipe['ignored_tests'])),(10,2))
        for key,val in [('tests',self.recipe['tests'][:-1]),('ignored_tests',self.recipe['ignored_tests'][:1]),('resolved_features',['default'])]:
            bad=copy.deepcopy(self.recipe);bad[key]=val
            with self.subTest(key=key),self.assertRaises(AssertionError):C['recipe_fields'](bad,template=True)
    def test_recipe_has_no_fake_future_revision(self):
        for key in ('commit','tree','cwd'):self.assertIsNone(self.recipe[key])
        with self.assertRaises((AssertionError,TypeError)):C['recipe_fields'](self.recipe)
        r=copy.deepcopy(self.recipe);r.update(commit='1'*40,tree='2'*40,cwd='/synthetic/checkout');r['cargo_lock']['path']='/synthetic/checkout/Cargo.lock'
        C['recipe_fields'](r)
    def test_all_four_checkpoint_names_and_exact_scope(self):
        names=(HERE/'epoch-hashes.txt').read_bytes();self.assertEqual(hashlib.sha256(names).hexdigest(),self.recipe['checkpoint_names']['sha256'])
        self.assertEqual([int(s.split('-')[1]) for s in names.decode().splitlines()],[91635541,91642648,91649763,91656907])
        self.assertEqual(self.recipe['window']['strict_overlap_positions'],14222)
    def test_window_retains_full_compiler_and_custody_bounds(self):
        end=datetime.datetime.fromisoformat('2026-12-11T11:00:00+00:00').timestamp()
        binding=dict(maximum_seconds=1200,next_routine_not_before_utc='2026-12-11T11:00:00+00:00')
        M['check_window'](binding,end-1381)
        for now in (end-1380,end-1200,end):
            with self.assertRaises(AssertionError):M['check_window'](binding,now)
    def test_fitter_and_no_consumer_lifecycle_unchanged(self):
        self.assertEqual(function(HERE/'fit.py','live'),function(OLD/'fit.py','live'))
        for name in ('no_consumers','metadata','mount_can_expose_image','is_image_stat'):
            self.assertEqual(function(HERE/'custody.py',name),function(OLD/'custody.py',name))
        self.assertEqual((HERE/'cargo_readback.py').read_bytes(),(OLD/'cargo_readback.py').read_bytes())
    def test_sealed_members_dynamic_settings_and_no_automatic_seal(self):
        launch=runpy.run_path(str(HERE/'launch.py'));prep=runpy.run_path(str(HERE/'prepare.py'))
        self.assertEqual(launch['MEMBERS'],prep['MEMBERS'])
        self.assertEqual(prep['DYNAMIC'],{'runtime-settings.json','recipe.json','parent-sources.json','protocol-cache-binding.json'})
        for name in launch['MEMBERS']-prep['DYNAMIC']:self.assertTrue((HERE/name).is_file(),name)
        self.assertEqual(runpy.run_path(str(HERE/'fit.py'))['KIT'],M['CONTROL'])
        self.assertIsNone(M['REV']);self.assertEqual(M['REPO'],HERE.parents[2])
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
    def test_private_workerless_probes_and_native_tests_record_before_gate(self):
        s=(HERE/'build.py').read_text()
        for token in ("probe_parent.mkdir(mode=0o700)","root=probe_parent/'run';root.mkdir(mode=0o700)","assert len(tests)==10","--qualification-end-slot=91656907","['--ignored'] if name in recipe['ignored_tests'] else []"):
            self.assertIn(token,s)
        self.assertLess(s.index('route_transcript=save('),s.index('assert result.returncode!=0'))
        self.assertIn('snapshot_intentionally_absent=True',s)
    def test_cfg_test_source_and_packet_are_explicit_manifest_roots(self):
        s=(HERE/'contract.py').read_text()
        self.assertIn("roots.update({'vendor/solana-runtime-3.1.12',SOURCE_DIR,PARENT_DIR})",s)
        self.assertIn('jetstreamer-node/src/epoch212_presence_retained91656907.rs',s)
        self.assertIn("SOURCE_DIR+'prepared/source-prospect.json'",s)

if __name__=='__main__':unittest.main()
