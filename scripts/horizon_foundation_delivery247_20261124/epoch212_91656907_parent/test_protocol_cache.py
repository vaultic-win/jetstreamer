"""Synthetic metadata contracts only; future231 receipts and cache are never accessed."""
import copy,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'retained_protocol.py'))

class ProtocolCache(unittest.TestCase):
    def setUp(self):
        self.old=Path('/synthetic/donor231');self.root=Path('/synthetic/next212')
        self.reference={'path':'/synthetic/drain','sha256':'a'*64}
        self.d=dict(schema='foundation-epoch231-retained-99941839-parent-verified-drain-v2',source_revision='1'*40,invocation='2'*32,
            cgroup_drained=True,mount_drained=True,build={'path':'/synthetic/build','sha256':'b'*64},preparation={'path':'/synthetic/prep','sha256':'c'*64},
            native_registered_checkout_inputs={P['SCHEMA']:P['SOURCE_HASHES'][P['SCHEMA']]},cargo_source_depfile_sha256='3'*64)
        self.b=dict(source='1'*40,invocation_id='2'*32,cargo_artifacts={'path':'/synthetic/artifacts','sha256':'d'*64})
        self.prep=dict(exact_compiler_recipe={'parent':{'cwd':str(self.old),'commit':'1'*40}},checkout_source_groups={'path':'/synthetic/sources','sha256':'e'*64})
        stem='target/release/deps/libjetstreamer_historical_protocol_current-0123456789abcdef'
        self.artifacts={stem+'.rlib':'4'*64,stem+'.rmeta':'5'*64}
        self.rows=[dict(package=P['package'](self.old),features=[],fresh=False,filenames=[dict(image_relative_path=p,sha256=s) for p,s in self.artifacts.items()])]
        self.sources=dict(source_revision='1'*40,parent_sources=[dict(file=n,sha256=s) for n,s in P['SOURCE_HASHES'].items()])
    def prepare(self):return P['prepare_binding'](self.reference,self.d,self.b,self.prep,self.rows,self.sources)
    def test_direct_actual_donor_shape_yields_only_its_exact_alias(self):
        binding=self.prepare();self.assertEqual(binding['artifacts'],self.artifacts)
        self.assertEqual(binding['original_include_path'],str(self.old/P['ALIAS']))
        self.assertIsNone(binding['inherited_provenance'])
    def inherited(self):
        oldroot=Path('/synthetic/inherited229')
        self.rows[0]['fresh']=True
        self.d['retained_protocol_dependency']=dict(canonical_source_path=str(self.old/P['SCHEMA']),source_hashes=P['SOURCE_HASHES'],artifacts=self.artifacts,
            raw_depfile_sha256=self.d['cargo_source_depfile_sha256'],original_include_path=str(oldroot/P['ALIAS']),new_artifact_fresh=True,
            source_identities={str(root/rel):[dict(path=str(root/rel),sha256=sha),dict(st_dev=1,st_ino=2,st_size=3,st_ctime_ns=4,st_mtime_ns=5)] for root in (self.old,oldroot) for rel,sha in P['SOURCE_HASHES'].items()})
        return oldroot
    def test_inherited_alias_requires_actual_donor_provenance(self):
        root=self.inherited();binding=self.prepare()
        self.assertEqual(binding['original_include_path'],str(root/P['ALIAS']))
        for field,value in [('canonical_source_path','/foreign'),('artifacts',{}),('source_hashes',{}),('raw_depfile_sha256','0'*64),('new_artifact_fresh',False),('original_include_path','/foreign/not-an-alias')]:
            self.setUp();self.inherited();self.d['retained_protocol_dependency'][field]=value
            with self.subTest(field=field),self.assertRaises((AssertionError,KeyError)):self.prepare()
    def test_alias_normalization_rejects_foreign_duplicate_and_current_input(self):
        binding=self.prepare();prefix='/work/target/release/jetstreamer-node: '
        old=binding['original_include_path'];good=(prefix+str(self.root/'Cargo.lock')+' '+old+'\n').encode()
        normalized=P['normalize_depfile'](good,self.root,binding)
        self.assertIn(str(self.root/P['SCHEMA']).encode(),normalized)
        for names in ['/foreign/schema.rs',old+' '+old,old+' '+str(self.root/P['SCHEMA']),str(self.old/P['SCHEMA']),old.replace('/../','/./../')]:
            with self.subTest(names=names),self.assertRaises(AssertionError):P['normalize_depfile']((prefix+names+'\n').encode(),self.root,binding)
    def test_wrong_donor_revision_invocation_source_or_artifact_shape_rejects(self):
        for field,value in [('schema','old229'),('source_revision','9'*40),('invocation','8'*32),('mount_drained',False)]:
            self.setUp();self.d[field]=value
            with self.subTest(field=field),self.assertRaises(AssertionError):self.prepare()
        self.setUp();self.sources['parent_sources'][0]['sha256']='0'*64
        with self.assertRaises(AssertionError):self.prepare()
        for mutate in ('foreign-package','features','path','missing','duplicate','zero-hash'):
            self.setUp()
            if mutate=='foreign-package':self.rows[0]['package']='foreign'
            elif mutate=='features':self.rows[0]['features']=['unexpected']
            elif mutate=='path':self.rows[0]['filenames'][0]['image_relative_path']='target/release/libunrelated.rlib'
            elif mutate=='missing':self.rows[0]['filenames'].pop()
            elif mutate=='duplicate':self.rows[0]['filenames'][1]=self.rows[0]['filenames'][0]
            else:self.rows[0]['filenames'][0]['sha256']='0'*64
            with self.subTest(mutate=mutate),self.assertRaises(AssertionError):self.prepare()
    def test_same_production_artifact_parser_handles_both_new_cargo_maps(self):
        row=dict(package=P['package'](self.root),features=[],fresh=True,files=[dict(image_path=p,sha256=s) for p,s in self.artifacts.items()])
        self.assertTrue(P['retained_artifacts'](row,self.root,self.artifacts))
        row['files'][0]['sha256']='6'*64
        with self.assertRaises(AssertionError):P['retained_artifacts'](row,self.root,self.artifacts)

if __name__=='__main__':unittest.main()
