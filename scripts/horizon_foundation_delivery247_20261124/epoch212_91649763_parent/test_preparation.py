"""Metadata/source tests only: no compiler, image, resource census, service or payload access."""
import ast,copy,datetime,hashlib,json,os,runpy,tempfile,tomllib,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))

def document(p):return json.loads(Path(p).read_bytes())
class Preparation(unittest.TestCase):
    def setUp(self):
        self.recipe=document(HERE/'recipe.json')
        self.d=dict(schema='foundation-epoch229-cold-98984299-parent-verified-drain-v1',unit='qa-foundation-229-98984299-parent-build-dec11-v2.service',invocation='1'*32,
          admission={'path':'/receipt/admission','sha256':'2'*64},cgroup_drained=True,mount_drained=True,causal_bank_test_run=False,publication_authorized=False,replay_admitted=False,
          image_filesystem_uuid=M['IMAGE_UUID'],original_target_custody={'path':'/receipt/custody','sha256':'3'*64},source_revision='5d3f48f4f6bc2259063aa832e0a9f0cd6a173ef9',parent={'path':'/receipt/parent','sha256':'5'*64},
          features=M['DONOR_FEATURES'],passed_native_tests=M['DONOR_TESTS'],unique_cargo_files_rehashed_from_unmounted_ext4=1840,native_registry_packages=1171,
          target_image_postexit_allocated_bytes=5<<30,boot_id='fixture-boot')
        self.launch=dict(owner={'InvocationID':'1'*32},admission=self.d['admission'])
        self.admission=dict(unit=self.d['unit'],target_image=str(M['IMAGE']),target_custody=self.d['original_target_custody'],revision='5d3f48f4f6bc2259063aa832e0a9f0cd6a173ef9')
        self.build=dict(invocation_id='1'*32,source='5d3f48f4f6bc2259063aa832e0a9f0cd6a173ef9',parent=self.d['parent'],tests={n:'running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;' for n in M['DONOR_TESTS']})
    def valid(self):M['donor_fields'](self.d,self.launch,self.admission,self.build)
    def test_future_donor_requires_exact_successful_epoch229_family(self):self.valid()
    def test_old_native_donor_is_not_future_cache_release(self):
        path=Path('/var/lib/jetstreamer/horizon229-98981869-parent-build-dec10-v2/verified-drain.json')
        d=document(path)
        with self.assertRaises(AssertionError):
            M['donor_fields'](d,document(d['launch']['path']),document(d['admission']['path']),document(d['build']['path']))
    def test_foreign_incomplete_or_mixed_donor_is_rejected(self):
        cases=[('d','schema','old'),('d','unit','qa-foundation-229-98979572-parent.service'),('d','invocation','0'*32),('d','cgroup_drained',False),
          ('d','mount_drained',False),('d','causal_bank_test_run',True),('d','publication_authorized',True),('d','image_filesystem_uuid','other'),
          ('d','features',[]),('d','passed_native_tests',M['DONOR_TESTS'][:-1]),('d','unique_cargo_files_rehashed_from_unmounted_ext4',900),
          ('d','native_registry_packages',1170),('admission','target_image','/tmp/foreign'),('build','invocation_id','6'*32),('build','source','7'*40)]
        for obj,key,value in cases:
            self.setUp();getattr(self,obj)[key]=value
            with self.subTest(obj=obj,key=key),self.assertRaises((AssertionError,KeyError)):self.valid()
        self.setUp();self.build['tests'][M['DONOR_TESTS'][0]]='running 0 tests'
        with self.assertRaises(AssertionError):self.valid()
    def release(self):
        r={'path':'/receipt/drain','sha256':'8'*64}
        c=dict(schema='foundation-212-parent-cache-release-custody-v1',donor=r,donor_invocation='1'*32,boot_id='fixture-boot',direct_consumers=0,current_loop_devices=0,replay_admitted=False,
          image=dict(path=str(M['IMAGE']),filesystem_uuid=M['IMAGE_UUID'],device=66305,inode=6275088,bytes=12<<30,mode=0o100600,uid=0,gid=0,links=1,allocated_bytes=5<<30,mtime_ns=1,ctime_ns=2),
          consumer_check={'matching_consumers':0,'loops':0},unmounted_filesystem_check='fixture pass',
          capture_actor={'path':'/fixture/custody.py','sha256':'a'*64},capture_common={'path':'/fixture/common.py','sha256':'b'*64})
        return r,c
    def test_separate_future_cache_custody_is_not_a_stale_original_receipt(self):
        r,c=self.release();M['released_fields'](c,r,self.d)
        for field,value in [('inode',6275089),('allocated_bytes',4<<30),('bytes',11<<30),('links',2),('mode',0o100640),('mtime_ns',0)]:
            r,c=self.release();c['image'][field]=value
            with self.subTest(field=field),self.assertRaises(AssertionError):M['released_fields'](c,r,self.d)
        r,c=self.release();c['donor_invocation']='9'*32
        with self.assertRaises(AssertionError):M['released_fields'](c,r,self.d)
    def test_actual_retained_worker_bounds_and_exact_finalized_window(self):
        cap=document(M['CAPABILITY']['path']);source=document(M['SOURCE']['path']);M['worker_fields'](cap,source)
        for field,value in [('first',91635541),('last',91649764),('positions',14221),('total_blocks',12501),('new_positions',7114),('new_blocks',6299),('overlap_positions',7108)]:
            changed=copy.deepcopy(source);changed[field]=value
            with self.subTest(field=field),self.assertRaises(AssertionError):M['worker_fields'](cap,changed)
        changed=copy.deepcopy(source);changed['finalized_slots'][100]=91638123
        with self.assertRaises(AssertionError):M['worker_fields'](cap,changed)
        changed=copy.deepcopy(cap);changed['package']['worker_sha256']='0'*64
        with self.assertRaises(AssertionError):M['worker_fields'](changed,source)
    def test_exact_default_feature_cargo_vectors_and_no_229_environment(self):
        donor=document('/var/lib/jetstreamer/horizon266-115121901-generic-parent-cargo-dec10-v1/output/build.json')
        self.assertEqual(self.recipe['argv'],donor['cargo_commands'])
        self.assertEqual(self.recipe['resolved_features'],[])
        self.assertEqual(tomllib.loads((M['REPO']/'jetstreamer-node/Cargo.toml').read_text())['features']['default'],[])
        self.assertFalse(any(k.startswith('JETSTREAMER_EPOCH229_') for k in self.recipe['environment']))
        self.assertEqual(self.recipe['worker'],M['WORKER'])
        self.assertEqual(len(self.recipe['tests']),6)
        self.assertEqual(self.recipe['ignored_tests'],['epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry'])
    def test_precise_correction_source_is_unchanged(self):
        self.assertEqual(self.recipe['commit'],'54be2ded8a514dcf6bc66f0f352e85272276ce81')
        source=(M['REPO']/'jetstreamer-node/src/epoch212_presence.rs').read_text()
        for marker in ('91_638_123','91_635_542','91_642_648','91_649_763','91_647_491','COMPACT_SHA256','proven_collision_does_not_change_adjacent_presence'):
            self.assertIn(marker,source)
        self.assertIn('epoch212_presence::present',(M['REPO']/'jetstreamer-node/src/main.rs').read_text())
    def test_source_group_covers_real_source_and_exact_manifest_hashes(self):
        data=document(HERE/'parent-sources.json');self.assertEqual(data['source_revision'],M['REV'])
        names={r['file'] for r in data['parent_sources']};self.assertIn('jetstreamer-node/src/epoch212_presence.rs',names)
        self.assertIn('historical-runtime/protocol-schema/src/lib.rs',names)
        for row in data['parent_sources']:
            p=M['REPO']/row['file'];body=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
            self.assertEqual((len(body),hashlib.sha256(body).hexdigest()),(row['bytes'],row['sha256']),row['file'])
    def test_fitter_and_image_consumer_logic_are_inherited_exactly(self):
        def body(p,name):return ast.dump(next(n for n in ast.parse(Path(p).read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name))
        prior=Path('/home/ubuntu/.jetstreamer-private/foundation229-parent-98981869-preparation-dec10/scripts/horizon_foundation_delivery247_20261124/epoch229_98981869_parent')
        self.assertEqual(body(HERE/'fit.py','live'),body(prior/'fit.py','live'))
        for name in ('no_consumers','mount_can_expose_image','is_image_stat','metadata'):
            self.assertEqual(body(HERE/'custody.py',name),body(prior/'custody.py',name))
    def test_window_covers_compiler_and_independent_verification(self):
        self.assertEqual(M['MAXIMUM'],1200)
        self.assertEqual(M['CUSTODY_ALLOWANCE'],180)
        self.assertEqual(self.recipe['proposal']['wall_seconds'],1200)
        b=dict(maximum_seconds=1200,next_routine_not_before_utc='2026-12-11T00:38:31+00:00');deadline=datetime.datetime.fromisoformat(b['next_routine_not_before_utc']).timestamp()
        M['check_window'](b,deadline-1381)
        for now in (deadline-1380,deadline-1200,deadline):
            with self.assertRaises(AssertionError):M['check_window'](b,now)
        b['maximum_seconds']=1500
        with self.assertRaises(AssertionError):M['check_window'](b,deadline-1800)
    def test_control_paths_parse_without_runtime_access(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
        launch=runpy.run_path(str(HERE/'launch.py'));prep=runpy.run_path(str(HERE/'prepare.py'))
        self.assertEqual(launch['MEMBERS'],prep['MEMBERS']);self.assertEqual(launch['UNIT'],M['UNIT'])
        self.assertEqual(prep['member']('parent-link.py')['mode'],0o555)
        for n in launch['MEMBERS']:self.assertTrue((HERE/n).is_file(),n)
    def test_real_image_alias_detection_uses_inode_not_name(self):
        c=runpy.run_path(str(HERE/'custody.py'))
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'synthetic';a.write_bytes(b'not an image');b=Path(d)/'alias';os.link(a,b)
            identity=c['metadata'](a);self.assertTrue(c['is_image_stat'](b.stat(),identity))
            identity['inode']+=1;self.assertFalse(c['is_image_stat'](b.stat(),identity))

    def test_private_probe_parent_and_transcripts_precede_gate(self):
        tree=ast.parse((HERE/'build.py').read_text())
        source=(HERE/'build.py').read_text()
        self.assertIn("probe_parent.mkdir(mode=0o700)",source)
        self.assertIn("root=probe_parent/'run';root.mkdir(mode=0o700)",source)
        self.assertLess(source.index("route_transcript=save("),source.index("assert result.returncode!=0"))
        self.assertIn("['--ignored'] if name in recipe['ignored_tests'] else []",source)
        self.assertIn("assert len(tests)==6",source)
    def test_cached_protocol_adapter_preserves_donor_proof(self):
        old=Path('/var/lib/jetstreamer/horizon212-91642648-parent-independent-verifier-dec11-v3/retained_protocol.py').read_text()
        expected=old.replace('/home/ubuntu/.jetstreamer-private/epoch212-91642648-prepare.o66pESkd/tree',str(M['REPO']))
        self.assertEqual((HERE/'retained_protocol.py').read_text(),expected)
        a=runpy.run_path(str(HERE/'retained_protocol.py'))
        old_path=str(a['OLD_ROOT']/a['ALIAS']);head='/work/target/release/jetstreamer-node: '
        normalized=a['normalize_depfile']((head+str(M['REPO']/'Cargo.lock')+' '+old_path+'\n').encode())
        self.assertIn(str(M['REPO']/a['SCHEMA']).encode(),normalized)
        for extra in [old_path+' '+old_path, '/tmp/foreign.rs',old_path+' '+str(M['REPO']/a['SCHEMA'])]:
            with self.assertRaises(AssertionError):a['normalize_depfile']((head+extra+'\n').encode())
    def test_new_checkpoint_names_and_fixture_are_exact(self):
        raw=(HERE/'epoch-hashes.txt').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),self.recipe['checkpoint_names']['sha256'])
        self.assertEqual(raw.decode().splitlines(),['snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst','snapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst'])
        self.assertEqual(hashlib.sha256(Path(self.recipe['source_census']['path']).read_bytes()).hexdigest(),self.recipe['source_census']['sha256'])

class CargoAliases(unittest.TestCase):
    def setUp(self):
        self.r=runpy.run_path(str(HERE/'cargo_readback.py'));self.fn=self.r['artifact_readback'];self.g=self.fn.__globals__
        self.exe=Path('target/release/jetstreamer-node');self.harness=Path('target/release/deps/jetstreamer_node-1111111111111111')
        self.alias=Path('target/release/libfixture.rlib');self.copy=Path('target/release/deps/libfixture-2222222222222222.rlib')
        owner=('same-package','fixture',('lib',),('rlib',))
        self.release={self.exe:'a'*64,self.alias:'b'*64,self.copy:'b'*64};self.tests={self.harness:'c'*64,self.alias:'d'*64}
        self.ro={p:owner for p in self.release};self.to={p:owner for p in self.tests}
        self.build={'artifacts':{'release':{},'test':{}},'cargo_commands':{'release':[],'test':[]},'parent':{'sha256':'a'*64},'test_harness':{'image_relative_path':str(self.harness),'sha256':'c'*64}}
        test=self
        class Reader:
            def sha(_,p):return (test.release|test.tests)[p]
        self.reader=Reader()
        def cargo_pass(kind,*args):
            return (self.release,self.ro,self.exe,{}) if kind=='release' else (self.tests,self.to,self.harness,{})
        self.g['cargo_pass']=cargo_pass
    def test_production_alias_policy_accepts_only_authenticated_old_sibling(self):
        out=self.fn(self.build,self.reader,'1'*32);self.assertEqual(out['profile_alias_turnovers'][0]['earlier_copy'],str(self.copy))
    def test_changed_hashed_path_or_owner_or_missing_copy_is_rejected(self):
        self.tests[self.copy]='e'*64;self.to[self.copy]=self.ro[self.copy]
        with self.assertRaises(ValueError):self.fn(self.build,self.reader,'1'*32)
        self.setUp();self.to[self.alias]=('foreign',)
        with self.assertRaises(ValueError):self.fn(self.build,self.reader,'1'*32)
        self.setUp();del self.release[self.copy]
        with self.assertRaises(ValueError):self.fn(self.build,self.reader,'1'*32)
    def test_parent_and_harness_cannot_be_interchanged(self):
        self.build['test_harness']['image_relative_path']=str(self.exe)
        with self.assertRaises(ValueError):self.fn(self.build,self.reader,'1'*32)

if __name__=='__main__':unittest.main()
