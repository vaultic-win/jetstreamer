"""Source composition and depfile models only; never compile or run a host probe."""
from pathlib import Path
import copy,runpy,subprocess,unittest
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
T=runpy.run_path(str(HERE.with_name('epoch227_98265248_joint_compilers_v7')/'test_compiler_plan.py'))
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  T['Tests'].setUpClass();cls.donor=T['Tests'].donor
  cls.values,cls.overlay=R['render']();cls.mapping=dict(T['Tests'].mapping)
  cls.mapping.update({p:R['sha'](s.encode()) for p,s in cls.values.items()})
 def test_combined_depfiles_and_complete_test_counts(self):
  maps,overlay=R['maps'](self.donor,self.mapping)
  for role in maps:self.assertEqual(len(R['K']['merge'](maps[role])),R['COUNTS'][role][0])
  self.assertEqual([len(overlay['selectors'][r]) for r in R['K']['ROLES']],[35,9,1])
 def test_delivery_actor_bytes_and_every_earlier_alias_are_retained(self):
  self.assertEqual(self.values[R['R']['SOURCE']],(R['R']['HERE']/'publication256_recovery_v1.rs').read_text())
  for p in R['R']['ACTORS'].values():self.assertEqual(self.values[p],(R['ROOT']/p).read_text())
  for p in R['OVERLAP']:
   prior=R['R']['render']()[1]['paths'][p];self.assertEqual(self.overlay['retained_aliases'][prior['compiled_copy']],prior['compiled_sha256'])
  self.assertFalse(self.overlay['live_peer_successor_dispatch_qualified'])
  self.assertFalse(self.overlay['delivery256_launch_with_e227_qualified'])
 def test_foreign_ordinary_donor_input_cannot_be_hidden_in_composition(self):
  bad=dict(self.mapping);p=next(p for p in self.donor['builds']['native']['source_hashes'] if p not in self.overlay['changed']);bad[p]='0'*64
  with self.assertRaises(AssertionError):R['maps'](self.donor,bad)
 def test_peer_generation_expands_only_native_and_fleet_and_retains_original_collectors(self):
  helper=runpy.run_path(str(HERE.with_name('epoch227_98265248_after256_peers_v1')/'test_prepare.py'))
  generated={e:helper['P']['render'](e,helper['prior'](e)) for e in (212,266)}
  values,overlay=R['with_peers'](generated);mapping=dict(self.mapping)
  mapping.update({p:R['sha'](s.encode()) for p,s in values.items()})
  maps,_=R['peer_maps'](self.donor,mapping,generated)
  self.assertEqual([len(R['K']['merge'](maps[r])) for r in R['K']['ROLES']],[380,174,749])
  self.assertEqual(len(overlay['selectors']['native']),37)
  for e,row in generated.items():self.assertNotIn(row['source'],R['K']['merge'](maps['collector']))
  formatter=Path('/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt')
  parsed=subprocess.run([str(formatter),'--edition','2024','--config','skip_children=true','--emit','stdout'],input=values[R['HANDOFF']].encode(),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
  self.assertEqual(parsed.returncode,0,parsed.stderr.decode())
 def test_production_selector_view_keeps_every_combined_qualification_test(self):
  value=R['production_overlay'](self.overlay)
  gate=runpy.run_path(str(R['K']['PRODUCTION']/'source_proof.py'))
  expected=R['K']['O']['render']()[1]['selectors']
  plan=dict(source_overlay=value,required_tests={r:[[v['name'],v['ignored']] for v in rows] for r,rows in self.overlay['selectors'].items()})
  self.assertTrue(gate['required_selectors'](plan,expected))
  self.assertEqual(value['paths'],self.overlay['paths'])
  self.assertEqual(value['combined_selectors'],self.overlay['selectors'])
 def test_all_generated_rust_parses_without_compilation(self):
  formatter=Path('/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt')
  for path,text in self.values.items():
   if path.endswith('.rs'):
    p=subprocess.run([str(formatter),'--edition','2024','--config','skip_children=true','--emit','stdout'],input=text.encode(),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    self.assertEqual(p.returncode,0,(path,p.stderr.decode()))
if __name__=='__main__':unittest.main()
