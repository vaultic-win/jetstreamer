"""Metadata-only tests for actual source and image, worker and report contracts."""
import copy,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'));C=M['C'];D=runpy.run_path(str(HERE/'donor.py'))
P=runpy.run_path(str(HERE/'retained_protocol.py'))
class Contract(unittest.TestCase):
    def test_vectors_feature_and_custody(self):
        recipe=copy.deepcopy(C['TEMPLATE']);C['recipe_fields'](recipe,True)
        C['feature_closure']((HERE.parents[2]/'jetstreamer-node/Cargo.toml').read_text())
        self.assertEqual(len(recipe['tests']),14)
        self.assertEqual(len(recipe['ignored_tests']),2)
        self.assertIsNone(recipe['worker']['sha256'])
        self.assertEqual(len([s for s in recipe['tests'] if 'retained_98257605::' in s]),3)
        self.assertEqual(recipe['window']['positions'],40250)
        self.assertEqual(recipe['window']['strict_overlap_positions'],32214)
        for k in ['--frozen','--no-default-features','--message-format=json-render-diagnostics']:
            modified=copy.deepcopy(recipe);modified['argv']['release'].remove(k)
            with self.assertRaises(AssertionError):C['recipe_fields'](modified,True)
    def test_accepted_worker_must_be_nonzero_and_in_environment(self):
        recipe=copy.deepcopy(C['TEMPLATE'])
        recipe.update(commit='a'*40,tree='b'*40,cwd='/synthetic')
        recipe['cargo_lock']['path']='/synthetic/Cargo.lock'
        for k in ('worker','worker_acceptance'):recipe[k]['sha256']='c'*64
        var='JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256'
        recipe['environment'][var]=recipe['worker']['sha256'];C['recipe_fields'](recipe)
        for k,value in [('worker','0'*64),('worker_acceptance','z'*64),('worker','b'*64)]:
            bad=copy.deepcopy(recipe);bad[k]['sha256']=value
            with self.assertRaises(AssertionError):C['recipe_fields'](bad)
    def test_report_window(self):
        b=dict(next_routine_not_before_utc='1970-01-01T00:30:00Z',maximum_seconds=1200)
        M['check_window'](b,419)
        for t in [-1,420,1801]:
            with self.assertRaises(AssertionError):M['check_window'](b,t)
    def test_replay_uses_literal_held_inputs(self):
        s=json.loads((HERE/'source-preparation.json').read_bytes());C['source_fields'](C['SOURCE'],s)
        self.assertFalse(s['fresh_target_authenticated'])
        self.assertEqual(s['observed_checkpoints']['98249569']['slot'],98249569)
        self.assertEqual(s['new_segment']['positions'],8036)
        self.assertEqual(C['TEMPLATE']['predecessor_segment']['sha256'],s['predecessor_manifest']['sha256'])
    def test_alias_scope(self):
        root=Path('/test/current');old='/test/original/'+P['ALIAS'];binding=dict(original_include_path=old)
        b=f'/work/target/release/jetstreamer-node: {root}/Cargo.lock {old}\n'.encode()
        self.assertIn(str(root/P['SCHEMA']).encode(),P['normalize_depfile'](b,root,binding))
        for changed in [b.replace(old.encode(),b'/other/lib.rs'),b+b' '+old.encode(),b+b' '+str(root/P['SCHEMA']).encode()]:
            with self.assertRaises(AssertionError):P['normalize_depfile'](changed,root,binding)
    def test_sealed_admission_contract(self):
        l=runpy.run_path(str(HERE/'launch.py'))
        self.assertEqual(l['UNIT'],'qa-foundation-227-98257605-parent-build-dec12-v1.service')
        self.assertEqual((M['MAXIMUM'],M['MEMORY'],M['IMAGE_BYTES'],M['EVIDENCE']),(1200,28<<30,12<<30,256<<20))
        prepare=runpy.run_path(str(HERE/'prepare.py'))
        for n in l['MEMBERS']-prepare['DYNAMIC']:self.assertTrue((HERE/n).is_file(),n)
        self.assertTrue(l['CONTROL'].is_relative_to(l['KIT']))
if __name__=='__main__':unittest.main()
