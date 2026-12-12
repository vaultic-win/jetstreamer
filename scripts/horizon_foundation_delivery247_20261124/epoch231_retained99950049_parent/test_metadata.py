"""Metadata-only regressions: no compiler, census, cache mount or service."""
import ast,copy,hashlib,json,runpy,unittest,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'));M=runpy.run_path(str(HERE/'common.py'))
R=json.loads((HERE/'recipe-template.json').read_bytes())
W=json.loads((HERE/'worker-recipe-template.json').read_bytes());W.update(commit='1'*40,tree='2'*40)
ART=runpy.run_path(str(HERE/'worker_artifact_custody.py'))

def worker_fixture():
    def record(path,sha,inode,mode):return dict(path=path,sha256=sha,bytes=16,identity=dict(st_dev=1,st_ino=inode,st_size=16,st_mtime_ns=10,st_ctime_ns=10,st_mode=stat.S_IFREG|mode,st_uid=1000,st_gid=1000,st_nlink=1))
    retained=record(ART['RETAINED'],'3'*64,2,0o500);original=record(ART['COMPANION'],'3'*64,1,0o755);companion=record(ART['COMPANION'],'4'*64,3,0o755)
    worker=dict(path='/var/lib/jetstreamer/horizon231-99950049-retained-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20',sha256='3'*64)
    rec=dict(schema='foundation-epoch231-99950049-historical-worker-build-v1',source='1'*40,features=['epoch231-retained-99950049'],invocation_id='4'*32,admission_sha256='5'*64,production_artifact=dict(source_command_index=1,copied_from=original,retained=retained),stdio_artifact=dict(command_index=4,environment_key=ART['ENV_KEY'],environment_value=ART['RETAINED'],before=copy.deepcopy(retained),after=copy.deepcopy(retained),exit_code=0),cargo_companion=companion,cargo_companion_same_as_production=False,candidate_build_sha256='3'*64,worker_sha256='3'*64,worker_bytes=16,retained_production_binary_unchanged=True,production_source_unchanged=True,command_results=[dict(index=i,argv=a,scope=W['command_scopes'][i],exit_code=0,stdio_environment={ART['ENV_KEY']:ART['RETAINED']} if i==4 else {}) for i,a in enumerate(W['argv'])],native_tests_sha256='6'*64,native_tests_passed=4,native_test_selectors=W['test_selectors'],backend='solana-v1.6.20-epoch231-checkpoint-continuation-candidate',publication_authorized=False,toolchain='rustc 1.51.0 (2fd73fabe 2021-03-23)')
    d=dict(schema='foundation-231-99950049-candidate-worker-drain-v1',invocation_id='4'*32,admission={'sha256':'5'*64},worker=worker,test_transcript={'sha256':'6'*64},producer_cgroup_drained=True,compiler_private_work_tmpfs_drained=True,retained_output_tmpfs_drained=True,final_stdio_fixture_checked_retained_executable=True,parent_started=False,replay_admitted=False,publication_authorized=False,retained_production_artifact=rec['production_artifact'],stdio_artifact=rec['stdio_artifact'],cargo_companion=rec['cargo_companion'])
    launch={'owner':dict(InvocationID='4'*32,MemoryMax=str(24<<30),MemorySwapMax='0'),'admission':{'sha256':'5'*64}}
    admit=dict(source_revision='1'*40,unit='qa-foundation-231-99950049-retained-worker-build-dec12-v1.service',maximum_seconds=1000,memory_max_bytes=24<<30,no_swap=True,replay_admitted=False,publication_authorized=False)
    txt='\n'.join('running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed' for n in W['test_selectors'])
    return d,rec,launch,admit,copy.deepcopy(W),txt,worker

class Metadata(unittest.TestCase):
    def test_recipe_and_actual_feature_closure(self):
        self.assertTrue(C['recipe_fields'](R,template=True))
        self.assertEqual(C['feature_closure']((HERE.parents[2]/'jetstreamer-node/Cargo.toml').read_text()),C['FEATURES'])
        self.assertEqual(len(C['FEATURES']),8)
    def test_recipe_wrong_features_tools_ignored_and_limits_rejected(self):
        mutations=[lambda r:r['resolved_features'].pop(),lambda r:r['argv'][0].__setitem__(0,'/vanished/run/cargo'),lambda r:r['ignored_tests'].clear(),lambda r:r['proposal'].update(wall_seconds=800),lambda r:r['late_bound_environment'].pop('JETSTREAMER_EPOCH231_99950049_WORKER_SHA256'),lambda r:r.update(post_build={})]
        for mutate in mutations:
            r=copy.deepcopy(R);mutate(r)
            with self.assertRaises((AssertionError,ValueError)):C['recipe_fields'](r,template=True)
    def test_real_source_metadata_and_scope_negatives(self):
        p=Path('/var/lib/jetstreamer/horizon231-99950049-retained-source-build-dec11-v1/output/source-candidate.json');data=p.read_bytes();self.assertEqual(hashlib.sha256(data).hexdigest(),C['SOURCE']['sha256']);source=json.loads(data)
        self.assertTrue(C['source_fields'](C['SOURCE'],source))
        for key in ['positions','last_slot','skips','blocks','bootstrap_slot']:
            wrong=copy.deepcopy(source);wrong[key]+=1
            with self.assertRaises(AssertionError):C['source_fields'](C['SOURCE'],wrong)
    def test_native_result_requires_actual_ignored_test_and_no_duplicate(self):
        recipe=copy.deepcopy(R);recipe.update(commit='1'*40,tree='2'*40,cwd='/synthetic')
        results={n:'running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed' for n in C['TESTS']}
        self.assertTrue(C['test_results'](recipe,results))
        for change in [lambda r:r.pop(C['IGNORED'][0]),lambda r:r.update({C['TESTS'][0]:'running 0 tests\ntest result: ok. 0 passed; 0 failed'}),lambda r:r.update({C['TESTS'][0]:r[C['TESTS'][0]]*2})]:
            rows=copy.deepcopy(results);change(rows)
            with self.assertRaises(AssertionError):C['test_results'](recipe,rows)
    def test_actual_worker_shape_distinct_companion(self):
        self.assertEqual(M['worker_fields'](*worker_fixture()),W['test_selectors'])
    def test_worker_foreign_or_incomplete_custody_rejected(self):
        mutations=[lambda v:v[0].update(invocation_id='0'*32),lambda v:v[0].update(retained_output_tmpfs_drained=False),lambda v:v[0].update(parent_started=True),lambda v:v[1].update(native_tests_passed=16),lambda v:v[1]['command_results'].pop(),lambda v:v[1]['stdio_artifact'].update(environment_value=ART['COMPANION']),lambda v:v[1].update(dependency_test_overlay={}),lambda v:v[2]['owner'].update(MemorySwapMax='100'),lambda v:v[3].update(unit='qa-foundation-229-98985338-worker-build-dec11-v1.service'),lambda v:v[6].update(sha256='9'*64)]
        for mutate in mutations:
            v=list(copy.deepcopy(worker_fixture()));mutate(v)
            with self.assertRaises((AssertionError,KeyError)):M['worker_fields'](*v)
    def test_time_window_retains_full_bound_and_custody_allowance(self):
        binding=dict(next_routine_not_before_utc='1970-01-01T00:30:00Z',maximum_seconds=900)
        M['check_window'](binding,719)
        with self.assertRaises(AssertionError):M['check_window'](binding,720)
    def test_exact_donor_fitter_and_helpers(self):
        donor=HERE.parent/'epoch229_98985338_parent'
        def function(path,name):return ast.dump(next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
        self.assertEqual(function(HERE/'fit.py','live'),function(HERE.parent/'epoch229_98994104_worker/fit.py','live'))
        self.assertEqual(function(HERE/'custody.py','no_consumers'),function(donor/'custody.py','no_consumers'))
        for name in ['auxiliary.py','prepare-230.py','parent-link.py']:self.assertEqual((HERE/name).read_bytes(),(donor/name).read_bytes())
    def test_operator_paths_and_helper_hashes(self):
        launch=runpy.run_path(str(HERE/'launch.py'));self.assertEqual(str(launch['KIT']),'/var/lib/jetstreamer/horizon231-99950049-retained-parent-build-dec12-v1')
        self.assertEqual(launch['MEMBERS']-{'runtime-settings.json','recipe.json','worker-recipe.json','parent-sources.json'},set(n for n in launch['MEMBERS'] if (HERE/n).is_file()))
        verifier=runpy.run_path(str(HERE/'verify-drain.py'))
        self.assertEqual(verifier['WATCH_HELPER_SHA'],hashlib.sha256((HERE/'source_watches.py').read_bytes()).hexdigest())
        self.assertIn(repr(hashlib.sha256((HERE/'retained_protocol.py').read_bytes()).hexdigest()),(HERE/'verify-drain.py').read_text())
        for p in HERE.glob('*.py'):ast.parse(p.read_text())
    def test_single_harness_contract_rejects_foreign_or_missing_executable(self):
        row=dict(reason='compiler-artifact',package_id='node',executable='/work/target/release/deps/jetstreamer_node-example',target={'name':'jetstreamer-node'},profile={'test':True},features=C['FEATURES'],filenames=['/work/target/release/deps/jetstreamer_node-example'])
        messages=[row,{'reason':'build-finished','success':True}]
        self.assertEqual(str(C['harness_artifact'](messages,'node',C['FEATURES'])),row['executable'])
        for mutation in [lambda r:r.update(executable='/tmp/foreign'),lambda r:r['profile'].update(test=False),lambda r:r.update(features=[]),lambda r:r.update(package_id='other'),lambda r:r.update(filenames=[])]:
            wrong=copy.deepcopy(messages);mutation(wrong[0])
            with self.assertRaises((AssertionError,ValueError)):C['harness_artifact'](wrong,'node',C['FEATURES'])
        with self.assertRaises(AssertionError):C['harness_artifact']([row,row,messages[-1]],'node',C['FEATURES'])
        self.assertEqual(len(C['commands']()),2)
        self.assertIn('--no-run',C['commands']()[1])
        for name in C['TESTS']:
            cmd=C['test_command'](row['executable'],name)
            self.assertEqual('--ignored' in cmd,name in C['IGNORED'])
            self.assertNotIn('cargo',cmd[0])

    def test_cache_identity_fails_on_each_drift(self):
        c=runpy.run_path(str(HERE/'custody.py'))
        row=c['EXPECTED']
        self.assertTrue(c['cache_matches'](row))
        for key in row:
            wrong=row.copy();wrong[key]=None
            self.assertFalse(c['cache_matches'](wrong),key)

if __name__=='__main__':unittest.main()
