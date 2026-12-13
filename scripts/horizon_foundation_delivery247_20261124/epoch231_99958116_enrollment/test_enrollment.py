"""Offline metadata/source tests; no command, payload, or host-state reads."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
V=runpy.run_path(str(HERE/'verify_private.py'))
P=runpy.run_path(str(HERE/'prepare_verification.py'))

class Enrollment(unittest.TestCase):
    def test_verifier_roles_and_hard_deadline(self):
        units=P['render']('a'*64)
        self.assertEqual(set(units),{V['DISPATCH'],V['COLLECTION']})
        for data in units.values():
            self.assertIn('AllowedCPUs=27\n',data)
            self.assertIn('MemoryMax=1G\n',data)
            self.assertIn('RuntimeMaxSec=180\n',data)
        for digest in ('','../bad','A'*64,'a'*63):
            with self.assertRaises(ValueError):P['render'](digest)
        source=(HERE/'verify_private.py').read_text()
        self.assertNotIn('[38,39,40,41]',source)
        self.assertNotIn('timeout=800',source)
        self.assertIn('RuntimeMaxSec=7200',source)
        self.assertIn('verification_timeout(4200)',source)
        self.assertIn('verification_timeout(2700)',source)
    def test_monotonic_deadline_caps_both_phases(self):
        fn=V['verification_timeout'];g=fn.__globals__;old=g['VERIFY_DEADLINE']
        try:
            g['VERIFY_DEADLINE']=1200
            with patch.object(g['time'],'monotonic',return_value=1100):
                self.assertEqual(fn(4200),100)
                self.assertEqual(fn(10),10)
            with patch.object(g['time'],'monotonic',return_value=1200):
                with self.assertRaises(AssertionError):fn(1)
        finally:g['VERIFY_DEADLINE']=old
    def test_inert_scope_preserves_extent_and_cpu_group(self):
        release={'schema':'foundation-231-99958116-retained-dispatch-release-v1',
                 'native_builds':{'roster':{'path':'/fixture/native','sha256':'n'*64}}}
        bindings={'helper':lambda:{},'verification_roster':lambda *a:None,
                  'plan':lambda **k:{'reader':{'path':'/fixture/reader','sha256':'b'*64}},
                  **{k:V[k] for k in ('PRODUCER','DISPATCH','COLLECTION')}}
        h={'bound':lambda r:release,'reference':lambda p:{'path':str(p),'sha256':'c'*64}}
        scope=P['prepare_scope'](bindings,h,'d'*64,'e'*40,{'path':'/fixture/actor','sha256':'f'*64})
        self.assertEqual(scope['verifier_cpus'],[16,17,18,19])
        self.assertEqual(scope['admin_cpu'],27)
        self.assertEqual((scope['timeout_seconds'],scope['memory_bytes']),(7200,16<<30))
        self.assertEqual((scope['full_positions'],scope['strict_positions']),(38742,30675))
        self.assertEqual(scope['raw_write_range'],[118278697028,118376056735])
        self.assertEqual(scope['checkpoint_slots'],[99919374,99926737,99934488,99941839,99950049,99958116])
    def synthetic_mapping(self):
        revision='a'*40;tip='b'*40;donor=V['PRIVATE_DONOR'];blobs={};rows={};hashes={}
        sha=lambda b:hashlib.sha256(b).hexdigest()
        for i,path in enumerate(V['MAPPED_PATHS']):
            p=Path(path);compiled=(str(i)+' compiled').encode();old=(str(i)+' old').encode();historic=(str(i)+' historic').encode()
            alias=str(p.with_name(p.stem+'_retained231_99958116.rs'))
            before=str(p.with_name(p.stem+'_before.rs'));retained=str(p.with_name(p.stem+'_historic.rs'))
            rows[path]=dict(compiled_copy=alias,compiled_sha256=sha(compiled),original_sha256=sha(old),
                            donor_copy=before,donor_sha256=sha(old),retained={before:sha(old),retained:sha(historic)})
            for rev,name,data in [(revision,path,compiled),(tip,path,old),(tip,alias,compiled),
                                  (donor,path,old),(tip,before,old),(tip,retained,historic)]:blobs[(rev,name)]=data
            hashes[path]=sha(compiled)
        other='scripts/unchanged.py';blobs[(revision,other)]=blobs[(tip,other)]=b'unchanged';hashes[other]=sha(b'unchanged')
        raw=json.dumps({'paths':rows}).encode();blobs[(revision,V['ALIASES'])]=blobs[(tip,V['ALIASES'])]=raw
        def git(*a):
            if a[:2]==('merge-base','--is-ancestor'):return b''
            if a==('show','-s','--format=%P',revision):return (donor+'\n').encode()
            if a[0]=='show':return blobs[tuple(a[1].split(':',1))]
            raise AssertionError(a)
        return git,blobs,dict(source_revision=revision,source_hashes=hashes),tip
    def test_source_mapping_accepts_exact_nine_rows(self):
        git,blobs,build,tip=self.synthetic_mapping()
        self.assertTrue(V['compare_published_sources'](git,build,tip))
    def test_source_mapping_rejects_every_changed_compiled_or_retained_body(self):
        git,blobs,build,tip=self.synthetic_mapping()
        for key in list(blobs):
            old=blobs[key];blobs[key]=old+b'changed'
            with self.assertRaises((AssertionError,ValueError,KeyError),msg=str(key)):
                V['compare_published_sources'](git,build,tip)
            blobs[key]=old
    def test_source_mapping_rejects_missing_and_extra_rows(self):
        git,blobs,build,tip=self.synthetic_mapping();revision=build['source_revision']
        raw=blobs[(revision,V['ALIASES'])];doc=json.loads(raw)
        for remove in (True,False):
            bad=copy.deepcopy(doc)
            if remove:bad['paths'].pop(next(iter(bad['paths'])))
            else:bad['paths']['foreign.rs']=next(iter(bad['paths'].values()))
            for rev in (revision,tip):blobs[(rev,V['ALIASES'])]=json.dumps(bad).encode()
            with self.assertRaises(AssertionError):V['compare_published_sources'](git,build,tip)
    def test_preserved_profile_and_parent_only_authority(self):
        profile=(HERE/'profile-contract.json').read_bytes()
        self.assertEqual(hashlib.sha256(profile).hexdigest(),'591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313')
        p=json.loads(profile);v=json.loads((HERE/'parent-view-fixture.json').read_bytes())
        self.assertTrue(v['verdict']['accepted']);self.assertFalse(v['verdict']['production_actor_qualified'])
        self.assertFalse(p['production_namespace_qualified']);self.assertFalse(p['terminal_metadata_authority']['fresh_metadata_authenticated'])
        fresh=json.loads((HERE/'terminal-metadata-fixture.json').read_bytes())
        self.assertTrue(fresh['matched']);self.assertTrue(fresh['metadata_only'])
        self.assertEqual(fresh['prior'],p['source'])
    def test_python_sources_parse(self):
        for path in HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
if __name__=='__main__':unittest.main()
