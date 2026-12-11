"""Source/metadata tests only. No image, compiler, node, service or network calls."""
import ast,copy,hashlib,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=runpy.run_path(str(HERE/'source_watches.py'))
C=Path('/home/ubuntu/.jetstreamer-private/foundation212-parent-91642648-preparation-dec10/scripts/horizon_foundation_delivery247_20261124/epoch212_91642648_parent')
ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation212-retained-91649763-source-dec11')
REV='54be2ded8a514dcf6bc66f0f352e85272276ce81'
class Watches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=json.loads((HERE/'parent-sources.json').read_bytes());cls.scope={r['file']:r for r in d['parent_sources']}
        cls.names=sorted(W['REQUIRED_REGULAR'] | set(sorted(cls.scope)[:37]))
        # These are synthetic dependency tokens from the real immutable source map.
        # They exercise real directory/Git metadata without claiming actual Cargo acceptance.
        cls.dep=(' /work/target/release/jetstreamer-node: '+' '.join(str(ROOT/n) for n in cls.names+sorted(W['WATCHES']))+'\n').lstrip().encode()
        cls.output=('cargo:rustc-env=JETSTREAMER_BUILD_REVISION='+REV+'\n'+'\n'.join('cargo:rerun-if-changed='+n for n in sorted(W['EMITTED']))+'\n').encode()
    def validate(self,dep=None,scope=None,output=None):return W['validate'](dep or self.dep,scope or self.scope,ROOT,REV,output or self.output)
    def test_real_worktree_metadata_and_full_tracked_directory_coverage(self):
        result=self.validate();self.assertEqual(len(result['native_registered_checkout_inputs']),len(self.names))
        self.assertEqual(result['native_regular_dependency_count'],len(self.names))
        self.assertEqual(result['native_watch_dependency_count'],5)
        self.assertEqual(set(result['native_directory_watches']),W['DIRECTORIES'])
        self.assertEqual(set(result['native_git_watches']),W['GIT_WATCHES'])
        self.assertEqual(len(result['native_absent_git_watch_paths']),2)
        for name,row in result['native_directory_source_coverage'].items():self.assertGreaterEqual(row['tracked_files'],row['registered_files'])
    def test_unknown_foreign_duplicate_and_noncanonical_paths_are_rejected(self):
        for old,new in [(str(ROOT/self.names[0]),'/etc/passwd'),(str(ROOT/self.names[0]),str(ROOT/'unknown.rs')),
          (str(ROOT/self.names[0]),str(ROOT/'jetstreamer-node/..'/self.names[0])),
          (str(ROOT/self.names[0]),str(ROOT/self.names[1]))]:
            with self.subTest(new=new),self.assertRaises((AssertionError,ValueError)):W['depfile_paths'](self.dep.replace(old.encode(),new.encode(),1),ROOT,self.scope)
    def test_all_five_watches_are_required(self):
        for name in W['WATCHES']:
            paths=[str(ROOT/n) for n in self.names+sorted(W['WATCHES']) if n!=name]
            data=('/work/target/release/jetstreamer-node: '+' '.join(paths)+'\n').encode()
            with self.subTest(name=name),self.assertRaises(AssertionError):W['depfile_paths'](data,ROOT,self.scope)
    def test_exact_cargo_watch_spellings_are_supported(self):
        paths=[]
        for name in self.names+sorted(W['WATCHES']):
            if name in W['WATCHES']:
                emitted='src' if name=='jetstreamer-node/src' else '../'+name
                paths.append(str(ROOT/'jetstreamer-node')+'/'+emitted)
            else:paths.append(str(ROOT/name))
        data=('/work/target/release/jetstreamer-node: '+' '.join(paths)+'\n').encode()
        self.assertEqual(set(W['depfile_paths'](data,ROOT,self.scope)),set(W['depfile_paths'](self.dep,ROOT,self.scope)))
    def test_source_declared_protocol_alias_preserves_regular_hashes(self):
        self.assertEqual(W['INCLUDE_ALIASES'],{'historical-runtime/protocol-current/../protocol-schema/src/lib.rs':'historical-runtime/protocol-schema/src/lib.rs'})
        declaration=(ROOT/'historical-runtime/protocol-current/src/lib.rs').read_text()
        self.assertIn('env!("CARGO_MANIFEST_DIR")',declaration)
        self.assertIn('"/../protocol-schema/src/lib.rs"',declaration)
        dep=self.dep
        for alias,canonical in W['INCLUDE_ALIASES'].items():
            dep=dep.replace(str(ROOT/canonical).encode(),str(ROOT/alias).encode())
        self.assertEqual(self.validate(dep=dep)['native_registered_checkout_inputs'],self.validate()['native_registered_checkout_inputs'])
    def test_foreign_229_fixture_alias_is_not_accepted(self):
        canonical='historical-runtime/fixtures/epoch229-98979572-tx1060.bin'
        alias='jetstreamer-node/src/called_program_demotion/../../../'+canonical
        dep=self.dep.rstrip()+b' '+str(ROOT/alias).encode()+b'\n'
        with self.assertRaises(AssertionError):W['depfile_paths'](dep,ROOT,self.scope)
    def test_required_epoch212_regular_inputs_are_not_optional(self):
        for name in W['REQUIRED_REGULAR']:
            with self.subTest(name=name),self.assertRaises(AssertionError):
                self.validate(dep=self.dep.replace(str(ROOT/name).encode(),b''))
    def test_unlisted_include_alias_variants_are_rejected(self):
        for alias,canonical in W['INCLUDE_ALIASES'].items():
            valid=self.dep.replace(str(ROOT/canonical).encode(),str(ROOT/alias).encode(),1)
            W['depfile_paths'](valid,ROOT,self.scope)
            variants=[alias.replace('../','./../',1),alias.replace('../','unused/../../',1),alias.replace('/','//',1)]
            for variant in variants:
                data=self.dep.replace(str(ROOT/canonical).encode(),(str(ROOT)+'/'+variant).encode(),1)
                with self.subTest(alias=alias,variant=variant),self.assertRaises(AssertionError):W['depfile_paths'](data,ROOT,self.scope)
    def test_changed_registered_bytes_fail_the_production_hash_gate(self):
        scope=copy.deepcopy(self.scope);scope['historical-runtime/protocol-schema/src/lib.rs']['sha256']='0'*64
        with self.assertRaises(AssertionError):self.validate(scope=scope)
    def test_missing_relevant_directory_manifest_source_is_rejected(self):
        scope=copy.deepcopy(self.scope);scope['historical-runtime/nonexistent.rs']={'file':'historical-runtime/nonexistent.rs','sha256':'0'*64,'bytes':1}
        with self.assertRaises(AssertionError):self.validate(scope=scope)
    def test_build_output_must_bind_exact_revision_and_six_watches(self):
        for data in [self.output.replace(REV.encode(),b'0'*40),self.output+b'cargo:rerun-if-changed=foreign\n',self.output.replace(b'cargo:rerun-if-changed=../.git/HEAD\n',b''),self.output+b'cargo:rerun-if-changed=src\n']:
            with self.assertRaises(AssertionError):W['verify_build_output'](data,REV)
    def test_build_output_path_is_selected_from_the_exact_package(self):
        event={'reason':'build-script-executed','package_id':'path+'+(ROOT/'jetstreamer-node').as_uri()+'#0.9.0','out_dir':'/work/target/release/build/jetstreamer-node-0123456789abcdef/out'}
        self.assertEqual(str(W['output_path']([event],ROOT)),'target/release/build/jetstreamer-node-0123456789abcdef/output')
        for events in [[],[event,event],[event|{'out_dir':'/work/../outside/out'}],[event|{'package_id':'foreign'}]]:
            with self.assertRaises(AssertionError):W['output_path'](events,ROOT)
    def test_git_metadata_change_during_validation_is_rejected(self):
        fn=W['validate'];globals_=fn.__globals__;original=globals_['snapshot'];count=0
        def racing(path):
            nonlocal count
            result=original(path)
            if Path(path).name=='index':
                count+=1
                if count==2:return result[0],result[1]|{'sha256':'0'*64},result[2]
            return result
        globals_['snapshot']=racing
        try:
            with self.assertRaises(AssertionError):self.validate()
        finally:globals_['snapshot']=original
    def test_original_compiler_artifact_and_drain_gates_remain_exact(self):
        donor=HERE.parent/'epoch212_91642648_parent'
        self.assertEqual((HERE/'cargo_readback.py').read_bytes(),(donor/'cargo_readback.py').read_bytes())
        self.assertEqual((HERE/'source_watches.py').read_bytes(),(donor/'source_watches.py').read_bytes())
        old=(donor/'verify-drain.py').read_text()
        new=(HERE/'verify-drain.py').read_text().replace('foundation-212-91649763-parent-','foundation-212-91642648-parent-')
        new=new.replace('source_watch_validation(depfile,scope,TREE,REV,build_output,W,reader,build)',"W['validate'](depfile,scope,TREE,REV,build_output)")
        def fn(text,name):return ast.dump(next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name))
        self.assertEqual(fn(new,'validate'),fn(old,'validate'))
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
if __name__=='__main__':unittest.main()
