"""Source-only metadata tests. Synthetic positives are never operational receipts."""
import ast,copy,json,runpy,unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'));Q=runpy.run_path(str(HERE/'qualify.py'));F=runpy.run_path(str(HERE/'finalize.py'))

def ref(path):return dict(path=str(path),sha256='1'*64)
def parent():
    iid='0123456789abcdef0123456789abcdef';revision='2'*40;node=ref(M['PARENT']/'output/jetstreamer-node');prep=ref('/synthetic/preparation')
    d=dict(schema='foundation-epoch231-retained-99941839-parent-verified-drain-v2',unit='qa-foundation-231-99941839-retained-parent-build-dec11-v3.service',invocation=iid,source_revision=revision,parent=node,cgroup_drained=True,mount_drained=True,runtime_probes_run=False,replay_admitted=False,publication_authorized=False,passed_native_tests=M['TESTS'],features=M['FEATURES'],preparation=prep,native_registry_packages=1171,unique_cargo_files_rehashed_from_unmounted_ext4=901,pid1_success_cursor='s=synthetic',exact_runtime_namespace_preflight_pending=True)
    argv=M['parent_commands']()
    harness=ref('/work/target/release/deps/jetstreamer_node-0123456789abcdef')
    runs={name:ref(M['PARENT']/'output'/f'native-test-{index}.json') for index,name in enumerate(M['TESTS'])}
    d.update(test_harness=harness,test_runs=runs,cargo_command_count=2,cargo_build_stream_sha256='3'*64,cargo_test_stream_sha256='4'*64)
    b=dict(invocation_id=iid,source=revision,parent=node,worker_drain=M['WORKER_DRAIN'],tests={n:f'running 1 test\ntest {n} ... ok\ntest result: ok. 1 passed; 0 failed' for n in M['TESTS']},cargo_argv=argv[0],test_compile_argv=argv[1],test_harness=harness,test_runs=runs,test_cargo_artifacts=ref(M['PARENT']/'output/test-cargo-artifacts.json'))
    a=dict(revision=revision,manifest=prep);l=dict(owner=dict(InvocationID=iid));m=dict(exact_compiler_recipe=dict(parent=dict(test_selectors=M['TESTS'],resolved_features=M['FEATURES'],argv=argv,ignored_tests=[M['IGNORED_TEST']])))
    s=dict(invocation_id=iid,source=revision,resolved_node_features=M['FEATURES'],compiler_manifest=prep,registry_packages_verified=1171)
    for x in [d,b,a,s]:x.update(source_packet=M['SOURCE'],worker=M['WORKER'])
    return copy.deepcopy([d,b,a,l,m,s])

def harness_metadata():
    d,b,*_=parent()
    artifacts=[dict(package='synthetic-dependency',features=[],fresh=True,filenames=[]) for _ in range(900)]
    artifacts.append(dict(package='synthetic-parent',features=M['FEATURES'],fresh=False,filenames=[dict(image_relative_path=b['test_harness']['path'][len('/work/'):],sha256=b['test_harness']['sha256'])]))
    records={name:dict(invocation_id=d['invocation'],harness=b['test_harness'],exit_code=0,argv=M['parent_test_command'](b['test_harness']['path'],name),stdout=b['tests'][name],stderr='') for name in M['TESTS']}
    return copy.deepcopy([d,b,artifacts,records])

def layout():
    small={key:ref(M['V']/('small-'+key)/'evidence.json') for key in ['source','genesis','projection','checkpoint_table','bootstrap_terminal','bootstrap_verification']}
    source={key:ref(M['V']/('small-'+key)/'proof.json') for key in ['predecessor_terminal','predecessor_verification','predecessor_verified_drain','predecessor_accepted_overlap','previous_source']}
    donor=dict(prospect=ref('/donor'),small_inputs=small,indices=[dict(source='/retained/index'+str(n),target=M['OLD_ROOT']+'/ledger/compact-indexes/231/index'+str(n),identity=dict(device=1,inode=n,bytes=10,mtime_ns=1,ctime_ns=1)) for n in range(3)],snapshot=dict(target='/retained/snapshot',identity=dict(path='/retained/snapshot',sha256='1'*64)))
    return M['make_layout'](donor,source,parent()[0],ref(M['PARENT']/'verified-drain.json'))

def request():
    return dict(schema='foundation-231-99941839-runtime-request-v1',source=M['SOURCE'],worker=M['WORKER'],worker_drain=M['WORKER_DRAIN'],worker_recipe=M['WORKER_RECIPE'],runtime_proposal=M['PROPOSAL'],source_revision='2'*40,replay_admitted=False,publication_authorized=False,namespace_verified=False,parent_drain=ref(M['PARENT']/'verified-drain.json'),layout=layout())

class Metadata(unittest.TestCase):
    def test_parent_synthetic_positive(self):M['parent_fields'](*parent())
    def test_parent_each_field_rejects(self):
        for key in parent()[0]:
            p=parent();p[0][key]=None
            with self.subTest(key=key),self.assertRaises((AssertionError,TypeError,KeyError,AttributeError)):M['parent_fields'](*p)
    def test_parent_test_count_output_and_feature_negatives(self):
        for edit in [lambda p:p[1]['tests'].pop(M['TESTS'][0]),lambda p:p[1]['tests'].update({M['TESTS'][0]:'running 0 tests\n0 passed; 0 failed'}),lambda p:p[5].update(resolved_node_features=M['FEATURES'][:-1]),lambda p:p[4]['exact_compiler_recipe']['parent'].update(argv=[['cargo','foreign']]),lambda p:p[1].update(worker_drain=ref('/wrong')),lambda p:p[3]['owner'].update(InvocationID='3'*32)]:
            p=parent();edit(p)
            with self.assertRaises((AssertionError,KeyError)):M['parent_fields'](*p)
    def test_single_harness_metadata_positive_and_artifact_negatives(self):
        M['parent_harness_fields'](*harness_metadata())
        edits=[lambda p:p[2].clear(),lambda p:p[2].append(copy.deepcopy(p[2][-1])),lambda p:p[2][-1].update(features=[]),lambda p:p[2][-1]['filenames'][0].update(sha256='0'*64),lambda p:p[2][-1]['filenames'][0].update(image_relative_path='target/elsewhere')]
        for edit in edits:
            p=harness_metadata();edit(p)
            with self.assertRaises((AssertionError,TypeError,KeyError)):M['parent_harness_fields'](*p)

    def test_single_harness_every_run_identity_and_output_negative(self):
        for name in M['TESTS']:
            for key in ('invocation_id','harness','exit_code','argv','stdout','stderr'):
                p=harness_metadata();p[3][name][key]=None
                with self.subTest(name=name,key=key),self.assertRaises((AssertionError,TypeError,KeyError)):M['parent_harness_fields'](*p)
            p=harness_metadata();p[3].pop(name)
            with self.assertRaises(AssertionError):M['parent_harness_fields'](*p)
        p=harness_metadata();p[3][M['IGNORED_TEST']]['argv'].remove('--ignored')
        with self.assertRaises(AssertionError):M['parent_harness_fields'](*p)
        p=harness_metadata();p[3][M['TESTS'][0]]['argv'].insert(2,'--ignored')
        with self.assertRaises(AssertionError):M['parent_harness_fields'](*p)
        p=harness_metadata();p[3][M['TESTS'][0]]['exit_code']=False
        with self.assertRaises(AssertionError):M['parent_harness_fields'](*p)

    def test_v1_commands_duplicate_receipts_and_harness_path_rejected(self):
        edits=[lambda p:p[0].update(schema='foundation-epoch231-retained-99941839-parent-verified-drain-v1'),lambda p:p[0].update(cargo_command_count=13),lambda p:p[1].update(test_compile_argv=['cargo','test']),lambda p:p[4]['exact_compiler_recipe']['parent'].update(ignored_tests=[]),lambda p:p[1]['test_runs'].update({M['TESTS'][1]:p[1]['test_runs'][M['TESTS'][0]]}),lambda p:p[1]['tests'].update({M['TESTS'][0]:p[1]['tests'][M['TESTS'][0]]*2})]
        for edit in edits:
            p=parent();edit(p)
            with self.assertRaises((AssertionError,TypeError,KeyError)):M['parent_fields'](*p)
        for path in ['/work/target/release/node','/elsewhere/deps/node','/work/target/release/deps/../node','/work/target/release/deps/','/work/target/release/deps/.']:
            p=parent();p[0]['test_harness']=p[1]['test_harness']=dict(path=path,sha256='1'*64)
            with self.assertRaises(AssertionError):M['parent_fields'](*p)

    def test_actual_v2_parent_contract_commands_and_selectors(self):
        contract=runpy.run_path('/home/ubuntu/.jetstreamer-private/foundation231-parent-single-harness-dec11/scripts/horizon_foundation_delivery247_20261124/epoch231_retained99941839_parent/contract.py')
        self.assertEqual(M['parent_commands'](),contract['commands']())
        self.assertEqual(M['TESTS'],contract['TESTS'])
        self.assertEqual(M['FEATURES'],contract['FEATURES'])
        for name in M['TESTS']:
            self.assertEqual(M['parent_test_command']('/work/target/release/deps/jetstreamer_node-0123456789abcdef',name),contract['test_command']('/work/target/release/deps/jetstreamer_node-0123456789abcdef',name))

    def test_layout_exact_namespace(self):M['request_fields'](request())
    def test_root_alias_and_target_escape_negatives(self):
        for edit in [lambda r:r['layout'].update(run_root=M['OLD_ROOT']),lambda r:r['layout']['indices'][0].update(target=str(M['ROOT']/'ledger/compact-indexes/../escape')),lambda r:r['layout']['indices'][0].update(target='/elsewhere'),lambda r:r['layout']['images']['node'].update(path='/old/node'),lambda r:r['layout']['small_inputs'].update(checkpoint_table=ref('/old/table')),lambda r:r['layout'].update(metadata_aliases=[]),lambda r:r['layout'].update(metadata_overlay_roots=['/var/lib/jetstreamer'])]:
            r=request();edit(r)
            with self.assertRaises(AssertionError):M['request_fields'](r)
    def test_metadata_private_aliases_keep_hardcoded_paths(self):
        l=layout();a=l['metadata_aliases'];self.assertEqual(len(a),11)
        for row in a:
            self.assertEqual(row['original'],l['small_inputs'][row['name']]);self.assertEqual(row['original']['sha256'],row['copy']['sha256']);self.assertTrue(Path(row['copy']['path']).is_relative_to(M['KIT']))
        self.assertEqual(l['metadata_overlay_roots'],sorted(set(l['metadata_overlay_roots'])))
    def test_metadata_alias_paths_cannot_escape(self):
        for p in ['/var/lib/jetstreamer/x/../bad','/tmp/bad','relative','/var/lib/jetstreamer']:
            with self.subTest(p=p),self.assertRaises(AssertionError):M['metadata_aliases']({'x':ref(p)})
    def test_all_rebound_metadata_paths_explicitly_noexec(self):
        value=layout();properties=Q['options'](value)
        denied=set(next(p for p in properties if p.startswith('NoExecPaths=')).split('=',1)[1].split())
        aliases={r['original']['path'] for r in value['metadata_aliases']}
        self.assertEqual(len(aliases),11)
        self.assertTrue(aliases <= denied)
        required={r['target'] for r in value['indices']} | {value['snapshot']['target']} | {r['path'] for r in value['images'].values()} | aliases
        self.assertEqual(denied,required)
        # Rebinding one metadata file must carry its new absolute target to NoExecPaths.
        changed=copy.deepcopy(value);changed['metadata_aliases'][0]['original']['path']='/var/lib/jetstreamer/rebound/input.json'
        next_denied=set(next(p for p in Q['options'](changed) if p.startswith('NoExecPaths=')).split('=',1)[1].split())
        self.assertIn('/var/lib/jetstreamer/rebound/input.json',next_denied)

    def test_options_readonly_noexec_private_no_swap(self):
        l=layout();opts=Q['options'](l);self.assertIn('PrivateNetwork=yes',opts);self.assertIn('User=1000',opts);self.assertIn('MemorySwapMax=0',opts)
        mounts=next(x for x in opts if x.startswith('BindReadOnlyPaths=')).partition('=')[2].split()
        denied=next(x for x in opts if x.startswith('NoExecPaths=')).partition('=')[2].split()
        for row in l['metadata_aliases']:self.assertIn(row['copy']['path']+':'+row['original']['path'],mounts)
        for p in l['metadata_overlay_roots']:self.assertIn('TemporaryFileSystem='+p+':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0',opts)
        for row in l['images'].values():self.assertIn(row['path'],denied)
    def test_checkpoint_table_keeps_all_four(self):
        self.assertEqual(len(M['CHECKPOINT_BYTES'].splitlines()),4)
        for n in M['CHECKPOINTS']:self.assertIn(str(n).encode(),M['CHECKPOINT_BYTES'])
    def test_profile_candidate_has_no_admission_authority(self):
        p=F['candidate'](request(),ref('/synthetic/namespace-completion'))
        self.assertTrue(p['candidate_only']);self.assertTrue(p['consumer_qualification_pending']);self.assertFalse(p['guard_qualified']);self.assertFalse(p['replay_admitted']);self.assertFalse(p['publication_authorized'])
        self.assertEqual((p['positions'],p['blocks'],p['skips'],p['strict_overlap_required_positions']),(22465,20700,1765,15114));self.assertEqual(p['metadata_aliases'],request()['layout']['metadata_aliases'])
    def test_live_fitter_ast_unchanged(self):
        donor=HERE.parent/'epoch231_retained99941839_parent/fit.py'
        def function(p,n):return ast.dump(next(x for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef) and x.name==n),include_attributes=False)
        self.assertEqual(function(HERE/'fit.py','live'),function(donor,'live'))
        for n in ['auxiliary.py','prepare-230.py']:self.assertEqual((HERE/n).read_bytes(),(donor.parent/n).read_bytes())
    def test_namespace_uses_the_qualified_ready_226_census_route(self):
        tree=ast.parse((HERE/'qualify.py').read_text())
        commands=[n.args[0] for n in ast.walk(tree) if isinstance(n,ast.Call)
                  and isinstance(n.func,ast.Attribute) and n.func.attr=='run'
                  and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess'
                  and n.args and isinstance(n.args[0],ast.List)]
        self.assertEqual(len(commands),1)
        self.assertEqual(ast.literal_eval(commands[0].elts[-1]),'--active-census-ready-226')
        donor=HERE.parent/'epoch231_retained99941839_parent/launch.py'
        self.assertIn("folder,'--active-census-ready-226'",donor.read_text())

    def test_fitter_rejects_outside_quote_and_other_nonclosed_states(self):
        fitter=runpy.run_path(str(HERE/'fit.py'))
        class ReachedFilesystem(Exception):pass
        class NoHostRead:
            def stat(self):raise ReachedFilesystem()
        census=dict(schema='foundation-active-capacity-census-v1',recorded_unix_seconds=100,filesystem_device=1,
                    capacity=dict(fits=True,protected_226_suffix_state='verified-closed'))
        with patch.dict(fitter['live'].__globals__,time=SimpleNamespace(time=lambda:101)):
            with self.assertRaises(ReachedFilesystem):fitter['live'](census,NoHostRead(),{7},640<<20,128<<20)
            for state in ['outside-quote','candidate','live','pending','unknown',None]:
                changed=copy.deepcopy(census);changed['capacity']['protected_226_suffix_state']=state
                with self.subTest(state=state),self.assertRaises(AssertionError):
                    fitter['live'](changed,NoHostRead(),{7},640<<20,128<<20)
            changed=copy.deepcopy(census);changed['capacity']['fits']=False
            with self.assertRaises(AssertionError):fitter['live'](changed,NoHostRead(),{7},640<<20,128<<20)

    def test_only_parent_test_and_feature_contract(self):
        contract=runpy.run_path(str(HERE.parent/'epoch231_retained99941839_parent/contract.py'))
        self.assertEqual(M['TESTS'],contract['TESTS'])
    def test_python_sources_parse(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))

if __name__=='__main__':unittest.main()
