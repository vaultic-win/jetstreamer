"""Small recorded control documents and in-memory fixtures only. No image or service access."""
import ast
import copy
import json
import runpy
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent/'parent'
M=runpy.run_path(str(HERE/'common.py'))
Q=M['Q']
read=lambda name:json.loads(M['resource'](name).read_bytes())


class CacheContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        local=M['WORK'].parent/'epoch212_91677935_parent'
        parsers={k:runpy.run_path(str(local/(k+'.py'))) for k in ('cache_writer','retained_protocol')}
        _,cls.old_files,_,cls.old_binding=M['inherited'](parsers)
        cls.d,cls.products,cls.prior,cls.protocol=M['latest'](cls.old_files,cls.old_binding)
        cls.writer=M['WRITER']

    def synthetic(self):
        proof=self.prior
        image=dict(proof['image'],path=str(M['IMAGE']),filesystem_uuid=M['IMAGE_UUID'],inode=999999999)
        result=dict(proof,schema='foundation-229-99001853-retained-private-cache-copy-v1',
            scope=M['SCOPE'],scope_iid='a'*32,operator_revision='b'*40,
            capture_common=M['ref'](HERE/'common.py'),seed_actor=M['ref'](HERE/'seed_cache.py'),
            prior_copy=M['PRIOR_COPY'],authority=M['CACHE_DONOR'],
            cache_writer=M['ref'](HERE/'cache_writer.py'),image=image,
            protocol_binding_sha256=M['PROTOCOL_SHA'],writer_custody=self.d['original_target_custody'],
            cache_readback=self.writer['INVENTORY'],donor=M['CACHE_DONOR'],donor_invocation=self.writer['IID'],
            original_image=self.writer['AFTER']|dict(filesystem_uuid=self.writer['UUID']),
            original_sha256='b'*64,clone_sha256_before_uuid_change='b'*64,selected_pair=None,
            fit=dict(proof['fit'],cpus=[0,1],siblings=[64,65]),
            release=Q['RELEASE'],qualified_controls=dict(release=Q['RELEASE'],checked_prior_inputs=863,checked_published_inputs=893,
                accepted=Q['ACCEPTED'],after212_installation=Q['INSTALL'],dispatch_only=Q['DISPATCH_ONLY']))
        return copy.deepcopy(result)

    def test_retained_original_and_latest_writer_inventory(self):
        self.assertEqual(self.writer['inventory'](self.products),self.writer['INVENTORY'])
        self.assertEqual(len(self.products),1852)
        self.assertEqual(len(self.old_files),1847)
        self.assertEqual(self.protocol['donor'],M['CACHE_DONOR'])
        self.assertEqual(self.protocol['compiler_predecessor']['donor'],M['FIFTH_DONOR'])
        self.assertEqual(self.protocol['compiler_predecessor']['compiler_predecessor']['donor'],M['COMPILER_DONOR'])
        self.assertEqual(self.protocol['artifacts'],self.writer['ARTIFACTS'])
        self.assertEqual(len(set(self.products)-set(self.old_files)),5)
        self.assertEqual(sum(self.products[k]!=v for k,v in self.old_files.items()),66)
        for path,digest in self.protocol['artifacts'].items():
            self.assertEqual(self.products[path],digest)
            self.assertNotEqual(digest,self.protocol['compiler_predecessor']['artifacts'][path])
        for name in ('target/release/jetstreamer-node',*self.protocol['artifacts']):
            altered=dict(self.products)
            altered[name]='1'*64
            with self.assertRaises(AssertionError):self.writer['inventory'](altered)
            del altered[name]
            with self.assertRaises(AssertionError):self.writer['inventory'](altered)

    def test_readback_rejects_inherited_drift(self):
        # Pure reader whose values are the expected hash strings, without opening any target.
        class Reader:
            def __init__(self,values):
                self.values=values;self.keys=[]
            def sha(self,name):
                self.keys.append(name)
                return self.values[str(name)]
        reader=Reader(self.products)
        self.assertEqual(self.writer['readback'](self.products,reader),self.writer['INVENTORY'])
        self.assertEqual(len(set(reader.keys)),1852)
        for name in list(self.writer['ARTIFACTS'])+['build-'+self.writer['IID']+'.jsonl','sealed-native/librocksdb.a']:
            with self.assertRaises(AssertionError):
                self.writer['readback'](self.products,Reader(self.products|{name:'0'*64}))

    def test_writer_rejects_a_mutable_predecessor(self):
        source=M['bound'](self.d['build'])
        cases=[(self.writer['DRAIN'],{'mount_drained':False}),
            (self.writer['DRAIN'],{'target_image_postexit_allocated_bytes':self.writer['BEFORE']['allocated_bytes']}),
            (self.writer['CONFIRMED'],{'readback_physically_drained':False}),
            (self.d['build'],{'worker_pin_value':'0'*64}),(self.d['admission'],{'swap_bytes':1}),
            (self.d['build'],{'cargo_argv':['cargo']}),(self.d['launch'],{'command_properties':[]}),
            (source['source_receipt'],{'registry_packages_verified':0})]
        for reference,values in cases:
            def changed(ref):
                x=M['bound'](ref)
                return x|values if ref==reference else x
            with self.assertRaises(AssertionError):self.writer['metadata'](changed,self.old_files,self.old_binding)

    def test_clone_field_drift(self):
        self.assertTrue(M['copy_fields'](self.synthetic(),self.d,self.prior))
        for key,bad in [('donor',M['COMPILER_DONOR']),('original_sha256','0'*64),
            ('clone_sha256_before_uuid_change','1'*64),('scope_iid','0'*32),
            ('scope',self.prior['scope']),('protocol_binding_sha256','7'*64),
            ('cache_readback.files_checked',1846),('cache_readback.map_sha256','a'*64),
            ('fit.cpus',[0,1,2,3]),('fit.siblings',[64,66]),('fit.ram_bytes',0),
            ('fit.margins.disk',-1),('fit.persistent_bytes',12<<30),
            ('consumer_check.loops',1),('consumer_check.matching_consumers',1),
            ('image.inode',self.prior['original_image']['inode']),
            ('image.inode',self.prior['image']['inode']),('image.filesystem_uuid',M['SEED_UUID']),
            ('image.filesystem_uuid',self.prior['image']['filesystem_uuid']),
            ('image.path',self.prior['image']['path']),('image.mode',0o100644),
            ('original_image.mtime_ns',1),('image.links',2),('image.allocated_bytes',0),
            ('qualified_controls.checked_prior_inputs',822),('qualified_controls.checked_published_inputs',890),('selected_pair',[]),('release',Q['DISPATCH_ONLY']),('authority',M['FIFTH_DONOR']),('publication_authorized',True)]:
            current=self.synthetic()
            parts=key.split('.')
            owner=current
            for part in parts[:-1]:owner=owner[part]
            owner[parts[-1]]=bad
            with self.subTest(field=key),self.assertRaises(AssertionError):
                M['copy_fields'](current,self.d,self.prior)


    def test_real_sources_and_manifest_fields(self):
        prepare=runpy.run_path(str(HERE/'prepare.py'))
        checker=runpy.run_path(str(M['WORK']/'check_closed.py'))
        closed=checker['closed']()
        for key in ('source_gate','compiler_gate','evidence_gate'):
            checker[key](closed)
        donor=M['bound'](M['DONOR_MANIFEST'])
        self.assertEqual(M['DONOR_MANIFEST'],self.d['preparation'])
        parent=M['recipe_fields'](read('recipe.json'),donor)
        synthetic_worker=dict(worker_revision=M['REV'],twenty_six_native_fixtures_passed=True,
            native_tests=read('worker-recipe.json')['test_selectors'],worker={'sha256':'3'*64})
        def create(closure):
            return prepare['manifest_fields'](donor,parent,read('parent-sources.json'),
                synthetic_worker,Q['RESTORED'],closure)
        result=create(closed)
        self.assertEqual([v['slot'] for v in result['retained_checkpoints']],[98986209,98994104])
        self.assertEqual(result['strict_overlap']['positions'],15636)
        self.assertEqual(result['new_segment']['positions'],7749)
        self.assertEqual(result['working_trial']['output_positions'],23385)
        self.assertFalse(result['publication_authorized'] or result['replay_admitted'])
        self.assertEqual(result['checkpoint_names']['sha256'],M['ref'](M['resource']('epoch-hashes.txt'))['sha256'])
        for key,value in (('history_exception_allowed',True),('positions',7741),('raw_write_end_exclusive',0),
                          ('checkpoint',result['previous_checkpoint']),('strict_comparison_required',False)):
            altered=copy.deepcopy(closed)
            altered['proposal']['overlap'][key]=value
            with self.assertRaises(AssertionError):create(altered)

    def test_v1020_and_dispatch_only(self):
        ref=Q['pin'](Q['DIAGNOSTICS']/'horizon-foundation-seven-lane-v1020/completion.json',
                     'a281fac05dafd9c5dabe4876b5cb19a6f7839ec0e95c2297dc4e9ed9081826ed')
        self.assertEqual(Q['report'](ref,Q['ACCEPTED'],1797117031),'2026-12-12T23:40:31Z')
        c=M['bound'](ref)
        cfg=M['bound'](c['configuration']);obs=M['bound'](c['observer']);fleet=M['bound'](c['fleet'])
        for offset in (-1,1800):
            with self.assertRaises(AssertionError):
                Q['report_fields'](ref,c,obs,fleet,Q['ACCEPTED'],1797117031+offset)
        self.assertEqual(set(Q['records']()),{'native','collector','fleet','dispatch_native','dispatch_fleet'})
        self.assertEqual(c['controls'],Q['ACCEPTED'])
        for key,value in [('after212_dispatch230',{}),('native_acceptance',Q['AFTER']['native']),
                          ('fleet_acceptance',Q['AFTER']['fleet']),('collector_acceptance',Q['DISPATCH_ONLY']),
                          ('delivery253',dict(claim=Q['INSTALL']))]:
            with self.assertRaises((AssertionError,KeyError)):Q['configuration'](cfg|{key:value})

if __name__=='__main__':unittest.main()
