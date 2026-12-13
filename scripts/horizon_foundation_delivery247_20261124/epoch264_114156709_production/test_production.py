"""Offline metadata cases; no payload opens, generated command execution or staging."""
from pathlib import Path
import copy,json,runpy,unittest
C=runpy.run_path(str(Path(__file__).with_name('contract.py')))
P=runpy.run_path(str(Path(__file__).with_name('profile.py')))
def selection(tree=640,ram=160):return dict(schema=C['BUDGET_SCHEMA'],epoch=264,last_slot=C['LAST'],tree_gib=tree,producer_ram_gib=ram,runtime_seconds=21600,reclamation_credited_bytes=0,new_snapshot_transfer_bytes=0,existing_closed_tree_is_baseline=True,shared_inputs_counted_once=True,reserved=False,admission_issued=False,publication_authorized=False,final_closed_tree_measurement_available=False,selection_reason='Synthetic offline test choice only',forecast_uncertainty_acknowledged=True)
class Production(unittest.TestCase):
 def test_actual_source_and_two_fixture_receipts(self):
  src,old,fs=C['inputs']();self.assertEqual(src['overlap']['positions'],20740);self.assertEqual(len(fs),2)
 def test_each_budget_choice_counts_new_tree_once_and_does_not_reserve(self):
  for tree in [640,672,688,704]:
   for ram in [144,160,176]:
    b=C['budget'](selection(tree,ram));self.assertEqual(b['placement'],(tree+10)*(1<<30)+(128<<20));self.assertEqual(b['ram'],ram<<30)
 def test_budget_requires_explicit_selection_and_no_reclamation(self):
  for key,val in [('tree_gib',None),('tree_gib',484),('tree_gib',True),('producer_ram_gib',0),('reclamation_credited_bytes',1),('reserved',True),('admission_issued',True),('shared_inputs_counted_once',False),('forecast_uncertainty_acknowledged',False),('selection_reason','')]:
   s=selection();s[key]=val
   with self.assertRaises((AssertionError,TypeError)):C['budget'](s)
 def test_render_has_new_scope_and_preserves_all_four_checkpoint_tuples(self):
  s=selection();ref=C['pin']('/synthetic-test-only/selection.json',C['sha'](C['encode'](s)));out=P['render'](s,ref)
  p=json.loads(out['profile.json']);pre=json.loads(out['preflight.json']);src=C['bound'](C['CANDIDATE'])
  self.assertEqual(p['checkpoint_obligations'],{str(src[k]['slot']):src[k] for k in ('cold','older_intermediate','intermediate','seam')})
  self.assertEqual(p['strict_overlap_required']['positions'],20740);self.assertEqual(p['strict_overlap_required']['raw_write_end_exclusive'],183047151723)
  self.assertEqual(pre['profile']['sha256'],C['sha'](out['profile.json']))
  self.assertEqual(p['properties']['MemoryMax'],str(160<<30));self.assertEqual(p['disk_bytes_whole_tree'],640<<30)
  self.assertNotIn('retry_after',p);self.assertFalse(p['production_admitted'])
 def test_namespace_quote_is_not_production_budget_authority(self):
  s=selection(704,144);p=json.loads(P['render'](s,C['pin']('/synthetic-test-only/selection.json',C['sha'](C['encode'](s))))['profile.json'])
  self.assertEqual(p['producer_ram_bytes'],144<<30);self.assertEqual(p['disk_bytes_whole_tree'],704<<30)
 def test_mutated_fixture_or_source_is_rejected(self):
  for reference,key,value in [(C['CANDIDATE'],'raw_write_translation',True),(C['FIXTURES']['workerless'],'fixture_drained',False),(C['FIXTURES']['eof'],'negative_fixture',None)]:
   def read(r):
    v=C['bound'](r)
    if r==reference:v[key]=value
    return v
   with self.assertRaises(AssertionError):C['inputs'](read)
if __name__=='__main__':unittest.main(verbosity=2)
