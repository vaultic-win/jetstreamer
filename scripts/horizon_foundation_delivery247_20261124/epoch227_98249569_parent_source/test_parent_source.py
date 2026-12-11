"""Source and captured metadata checks only; no Cargo, image or live observation."""
from pathlib import Path
import hashlib,json,re,runpy,tomllib,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
ORIGINAL=ROOT/'scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_retained_source'
P=json.loads((ORIGINAL/'source-preparation.json').read_bytes())
R=ROOT/'jetstreamer-node/src/epoch227_checkpoint.rs';A=R.parent/'epoch227_checkpoint/adjacent.rs';M=A.parent/'retained_98249569.rs'
NEW='epoch227-v1-6-25-retained-98249569';BASE='epoch227-v1-6-25-checkpoint-98095759'
OLD='epoch227-v1-6-25-retained-98241655'
HELP=runpy.run_path(str(ORIGINAL/'test_source_preparation.py'))
class ParentSource(unittest.TestCase):
 def test_feature_closure_and_mixed_endpoint_guard(self):
  features=tomllib.loads((ROOT/'jetstreamer-node/Cargo.toml').read_text())['features']
  self.assertEqual(features[NEW],[BASE]);self.assertEqual(features[BASE],[])
  guard=re.search(r'#\[cfg\(([^]]*?)\)\]\s*compile_error!\(',R.read_text(),re.S)
  tree=HELP['parse_cfg'](guard[1]);ev=HELP['evaluates'];self.assertFalse(ev(tree,{NEW,BASE}))
  for feature in features:
   if feature.startswith('epoch227-') and feature not in (NEW,BASE):self.assertTrue(ev(tree,{NEW,BASE,feature}),feature)
  self.assertFalse(ev(tree,{OLD,BASE}))

 def test_all_five_canonical_names_and_four_complete_prior_objects(self):
  rows=json.loads((A.parent/'retained_98249569-checkpoints.json').read_bytes());self.assertEqual(rows,P['observed_retained_checkpoints'])
  self.assertEqual(len(rows),4)
  for row in rows.values():self.assertEqual(set(row),set(P['checkpoint_comparison_obligation']['all_observed_fields']))
  self.assertIn('actual == expected',M.read_text());self.assertIn('verify_prior_checkpoint(checkpoint)?',R.read_text())
  for slot in P['checkpoint_slots']:
   self.assertIn(str(slot),(ORIGINAL/'checkpoint-names.txt').read_text())
  self.assertIn('snapshot-98249569-'+P['next_checkpoint']['canonical_accounts_hash'],R.read_text())
  self.assertIn(P['next_checkpoint']['canonical_last_blockhash'],R.read_text())

 def test_genuine_predecessor_raw_bounds_and_identity(self):
  raw=(A.parent/'retained_98249569-predecessor.json').read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),P['evidence']['predecessor_manifest']['sha256'])
  m=json.loads(raw);self.assertEqual(m['bootstrap'],P['observed_retained_checkpoints']['98217355']);self.assertEqual(m['terminal'],P['observed_retained_checkpoints']['98241655'])
  self.assertEqual(m['output_slot_count'],24300);self.assertEqual(m['emitted_raw_write_versions'],P['required_strict_overlap']['raw_write_versions'])
  self.assertIn(P['predecessor']['worker_sha256'],A.read_text());self.assertIn(P['predecessor']['archive']['sha256'],M.read_text())
  self.assertIn('validate_predecessor(&manifest)?',A.read_text());self.assertNotIn('saturating_sub',M.read_text());self.assertNotIn('wrapping_sub',M.read_text())

 def test_include_paths_root_worker_and_native_selectors(self):
  for name in re.findall(r'include_str!\("([^"]+)"\)',M.read_text()):self.assertTrue((M.parent/name).is_file(),name)
  self.assertIn('qualification-227-v1625-retained-98249569-v1',R.read_text())
  self.assertIn('option_env!("JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256")',R.read_text())
  self.assertIn('verify_worker(actual).unwrap()',M.read_text())
  self.assertIn('if RETAINED_98249569 { 98_241_655 } else { 98_233_224 }',R.read_text())
  for name in ['retained_98249569_keeps_bootstrap_five_names_and_all_previous_checkpoints','retained_98249569_rejects_every_prior_field_and_raw_cursor_mutation','retained_98249569_rejects_predecessor_shortening_and_foreign_identity']:
   self.assertIn('fn '+name+'()',M.read_text())
  self.assertIn('"slot",',M.read_text());self.assertIn('112_106_315_547',M.read_text())
  self.assertIn(NEW,(ROOT/'jetstreamer-node/src/main.rs').read_text())

if __name__=='__main__':unittest.main()
