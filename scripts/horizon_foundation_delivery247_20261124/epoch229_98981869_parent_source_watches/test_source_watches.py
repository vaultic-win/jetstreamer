"""Source/metadata tests only. No image, compiler, node, service or network calls."""
import ast,copy,hashlib,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=runpy.run_path(str(HERE/'source_watches.py'))
C=Path('/var/lib/jetstreamer/horizon229-98981869-parent-build-dec10-v2/controls')
ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation229-parent-98981869-source-dec10')
REV='f4d114d157fcfc38cf71c288e168914413ce6916'
class Watches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=json.loads((C/'parent-sources.json').read_bytes());cls.scope={r['file']:r for r in d['parent_sources']}
        names=sorted(cls.scope)[:197];required='historical-runtime/protocol-schema/src/lib.rs'
        if required in names:names.remove(required);names.append(sorted(cls.scope)[197])
        cls.names=sorted(names+[required]);assert len(set(cls.names))==198
        # These are synthetic dependency tokens from the real immutable source map.
        # They exercise real directory/Git metadata without claiming actual Cargo acceptance.
        cls.dep=(' /work/target/release/jetstreamer-node: '+' '.join(str(ROOT/n) for n in cls.names+sorted(W['WATCHES']))+'\n').lstrip().encode()
        cls.output=('cargo:rustc-env=JETSTREAMER_BUILD_REVISION='+REV+'\n'+'\n'.join('cargo:rerun-if-changed='+n for n in sorted(W['EMITTED']))+'\n').encode()
    def validate(self,dep=None,scope=None,output=None):return W['validate'](dep or self.dep,scope or self.scope,ROOT,REV,output or self.output)
    def test_real_worktree_metadata_and_full_tracked_directory_coverage(self):
        result=self.validate();self.assertEqual(len(result['native_registered_checkout_inputs']),198)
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
    def test_actual_include_aliases_preserve_every_regular_source_hash(self):
        emitted=json.loads((HERE/'actual-depfile-spellings.json').read_bytes())
        aliases={row['normalized']:row['original'] for row in emitted}
        self.assertEqual(len(W['INCLUDE_ALIASES']),3)
        for alias,canonical in W['INCLUDE_ALIASES'].items():
            self.assertEqual(aliases[str(ROOT/canonical)],str(ROOT/alias))
            self.assertIn(canonical,self.names)
        paths=[aliases.get(str(ROOT/name),str(ROOT/name)) for name in self.names+sorted(W['WATCHES'])]
        data=('/work/target/release/jetstreamer-node: '+' '.join(paths)+'\n').encode()
        self.assertEqual(self.validate(dep=data)['native_registered_checkout_inputs'],self.validate()['native_registered_checkout_inputs'])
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
    def test_original_compiler_and_artifact_gates_remain_byte_identical(self):
        original=(C/'verify-drain.py').read_text();new=(HERE/'verify-drain.py').read_text()
        self.assertEqual(hashlib.sha256(original.encode()).hexdigest(),'258600cc2e8e88413ac09c8ab55cad67e5f8496b3962e3a4a06c4fcdc882c39a')
        before=original[original.index('    launch=read('):original.index('    destination,sources=')]
        self.assertIn(before,new)
        after=original[original.index('    assert custody_helpers'):original.index("    path=KIT/'verified-drain.json'")]
        self.assertIn(after,new)
        tail=original[original.index("    path=KIT/'verified-drain.json'"):]
        self.assertTrue(new.endswith(tail))
        self.assertIn("schema='foundation-epoch229-cold-98981869-parent-verified-drain-v1'",new)
        self.assertIn("WATCH_HELPER_SHA='"+hashlib.sha256((HERE/'source_watches.py').read_bytes()).hexdigest()+"'",new)
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
if __name__=='__main__':unittest.main()
