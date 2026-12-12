"""Small recorded control documents and in-memory fixtures only. No image or service access."""
import ast
import copy
import json
import runpy
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
Q=M['Q']
read=lambda name:json.loads((HERE/name).read_bytes())


class CacheContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d,cls.products,cls.prior,cls.protocol=M['lineage']()
        cls.writer=M['seed_tools']()['cache_writer']

    def synthetic(self):
        proof=self.prior
        image=dict(proof['image'],path=str(M['IMAGE']),filesystem_uuid=M['IMAGE_UUID'],inode=999999999)
        result=dict(proof,schema='foundation-229-98994104-bank98989675-private-cache-copy-v1',
            scope=M['SCOPE'],scope_iid='a'*32,operator_revision='b'*40,
            capture_common=M['ref'](HERE/'common.py'),seed_actor=M['ref'](HERE/'seed_cache.py'),
            prior_copy=M['PRIOR_COPY'],authority=M['PARENT_RECEIPT'],
            seed_seal=M['ref'](M['SEED_TOOLS']/'deployment-seal-receipt.json'),
            cache_writer=M['ref'](M['SEED_TOOLS']/'cache_writer.py'),
            capture_actor=M['ref'](M['SEED_TOOLS']/'custody.py'),image=image,
            fit=dict(proof['fit'],cpus=[0,1,2,3],siblings=[64,65,66,67]),
            release=Q['RELEASE'],qualified_controls=dict(release=Q['RELEASE'],checked_prior_inputs=823))
        return copy.deepcopy(result)

    def test_genuine_product_map_and_both_generations(self):
        self.assertEqual(self.writer['inventory'](self.products),self.prior['cache_readback'])
        self.assertEqual(len(self.products),1847)
        self.assertEqual(self.protocol['donor'],M['CACHE_DONOR'])
        self.assertEqual(self.protocol['compiler_predecessor']['donor'],M['COMPILER_DONOR'])
        for path,digest in self.protocol['artifacts'].items():
            self.assertEqual(self.products[path],digest)
            self.assertNotEqual(digest,self.protocol['compiler_predecessor']['artifacts'][path])
        for name in ('target/release/jetstreamer-node',*self.protocol['artifacts']):
            altered=dict(self.products)
            altered[name]='1'*64
            with self.assertRaises(AssertionError):self.writer['inventory'](altered)
            del altered[name]
            with self.assertRaises(AssertionError):self.writer['inventory'](altered)

    def test_clone_field_drift(self):
        self.assertTrue(M['recorded_copy'](self.synthetic(),self.d,self.prior))
        for key,bad in [('donor',M['COMPILER_DONOR']),('original_sha256','0'*64),
            ('clone_sha256_before_uuid_change','1'*64),('scope_iid','0'*32),
            ('scope',self.prior['scope']),('protocol_binding_sha256','7'*64),
            ('cache_readback.files_checked',1846),('cache_readback.map_sha256','a'*64),
            ('fit.cpus',[0,1]),('fit.siblings',[64,66]),('fit.ram_bytes',0),
            ('fit.margins.disk',-1),('fit.persistent_bytes',12<<30),
            ('consumer_check.loops',1),('consumer_check.matching_consumers',1),
            ('image.inode',self.prior['original_image']['inode']),
            ('image.inode',self.prior['image']['inode']),('image.filesystem_uuid',M['SEED_UUID']),
            ('image.filesystem_uuid',self.prior['image']['filesystem_uuid']),
            ('image.path',self.prior['image']['path']),('image.mode',0o100644),
            ('original_image.mtime_ns',1),('image.links',2),('image.allocated_bytes',0),
            ('qualified_controls.checked_prior_inputs',822),('publication_authorized',True)]:
            current=self.synthetic()
            parts=key.split('.')
            owner=current
            for part in parts[:-1]:owner=owner[part]
            owner[parts[-1]]=bad
            with self.subTest(field=key),self.assertRaises(AssertionError):
                M['recorded_copy'](current,self.d,self.prior)

    def test_recipe_is_exact_donor_extension(self):
        donor=M['bound'](M['DONOR_MANIFEST'])
        self.assertEqual(M['ref'](HERE/'recipe.json')['sha256'],M['RECIPE_SHA'])
        self.assertTrue(M['recipe_fields'](read('recipe.json'),donor))
        for change in (lambda r:r['proposal'].update(logical_cpu_ids=[60,61]),
                       lambda r:r['proposal'].update(physical_siblings=[65,66,67]),
                       lambda r:r['proposal'].update(wall_seconds=1201),
                       lambda r:r['argv'][0].remove('--frozen'),
                       lambda r:r['argv'][1].remove('--exact'),
                       lambda r:r['post_build'].update(capability_schema='previous'),
                       lambda r:r['resolved_features'].pop(),
                       lambda r:r['late_bound_environment'].clear(),
                       lambda r:r['environment'].update(CARGO_NET_OFFLINE='false'),
                       lambda r:r['static_rocksdb'].update(sha256='0'*64)):
            recipe=read('recipe.json')
            change(recipe)
            with self.assertRaises(AssertionError):M['recipe_fields'](recipe,donor)

    def test_no_early_affinity_no_cleanup_or_seed_overwrite(self):
        src=(HERE/'seed_cache.py').read_text()
        self.assertLess(src.index("fit=fitter['live']"),src.index('os.sched_setaffinity'))
        self.assertLess(src.index('os.sched_setaffinity'),src.index('proof,readback=original_evidence'))
        self.assertIn("'--sparse=always','--reflink=never'",src)
        self.assertIn("source_sha==copy_sha==M['SEED_SHA']",src)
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

    def test_candidate_depfile_layout_from_historical_names(self):
        # Source-only simulation. The actual dependency paths and five watches
        # must independently be present in the new closed release image.
        W=runpy.run_path(str(HERE/'source_watches.py'))
        inputs=self.d['native_registered_checkout_inputs']
        self.assertEqual(len(inputs),198)
        root=M['REPO']
        scope={r['file']:r for r in read('parent-sources.json')['parent_sources']}
        names=sorted(inputs)+sorted(W['WATCHES'])
        dep=('/work/target/release/jetstreamer-node: '+' '.join(str(root/n) for n in names)+'\n').encode()
        output=('cargo:rustc-env=JETSTREAMER_BUILD_REVISION='+M['REV']+'\n'+'\n'.join(
            'cargo:rerun-if-changed='+n for n in sorted(W['EMITTED']))+'\n').encode()
        proof=W['validate'](dep,scope,root,M['REV'],output)
        self.assertEqual(proof['native_registered_checkout_inputs'],{name:scope[name]['sha256'] for name in inputs})
        self.assertEqual(len(proof['native_git_watches'])+len(proof['native_directory_watches']),5)
        cached=runpy.run_path(str(HERE/'retained_protocol.py'))
        old=cached['OLD_ROOT']
        alias=str(old/cached['ALIAS'])
        masked=dep.replace(str(root/cached['SCHEMA']).encode(),alias.encode())
        current=[dict(package=cached['package'](root),fresh=True,features=[],
            filenames=[dict(image_relative_path=p,sha256=d) for p,d in cached['ARTIFACTS'].items()])]
        verified={Path(p):d for p,d in self.protocol['artifacts'].items()}
        fixture=dict(M,CONTROL=M['SEED_TOOLS'])
        result=cached['validate'](masked,scope,root,M['REV'],output,W,fixture,current,verified)
        self.assertEqual(result['native_registered_checkout_inputs'],proof['native_registered_checkout_inputs'])
        self.assertEqual(result['retained_protocol_dependency']['original_include_path'],alias)
        verified[next(iter(verified))]='0'*64
        with self.assertRaises(AssertionError):
            cached['validate'](masked,scope,root,M['REV'],output,W,fixture,current,verified)

    def test_admission_must_bind_exact_pair_and_clone(self):
        verify=runpy.run_path(str(HERE/'verify-drain.py'))['admission_fields']
        launch=dict(owner=dict(ControlGroup='/system.slice/'+M['UNIT'],AllowedCPUs='0-3',
                    MemoryMax=str(28<<30),MemorySwapMax='0',MainPID='15'))
        custody=dict(path=str(M['CUSTODY_REF']),sha256='5'*64)
        args=dict(schema='foundation-229-98994104-bank98989675-parent-compiler-admission-v1',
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

    def test_pair_is_optional_and_never_partial(self):
        self.assertIsNone(M['selection']([]))
        for n in (1,2,3,5):
            with self.assertRaises(AssertionError):M['selection'](['x']*n)
        self.assertEqual(M['selection'](['/native','i','/fleet','j']),
            [dict(path='/native',sha256='i'),dict(path='/fleet',sha256='j')])
        self.assertEqual((HERE/'qualification.py').read_bytes(),
            (HERE.parent/'epoch229_98989675_worker/qualification.py').read_bytes())

if __name__=='__main__':
    unittest.main()
