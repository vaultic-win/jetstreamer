"""Offline metadata/source tests only; never calls native fits or opens index bytes."""
from pathlib import Path
import copy,hashlib,json,runpy,unittest,ast
P=Path(__file__).resolve().parent
Q=runpy.run_path(str(P/'qualification.py'))
REF={'path':'/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1059/completion.json','sha256':'9b7471aa6060925aa7f9a5e828416aaaa6971d56f65e626f8dc5bde401bd4e7c'}
class Source(unittest.TestCase):
 def test_both_actual_observation_joins(self):
  for e in [264,266]:self.assertEqual(len(Q['observed'](e,REF)['pinned']),4)
 def test_only_two_pricing_substitutions(self):
  source=(P.with_name('epoch230_99695961_matrix_v1059')/'pricing.py').read_text()
  self.assertEqual(hashlib.sha256(source.encode()).hexdigest(),'c16e4869dbb9b80fe3d685ad82bca2e04717b7804df80b773683d3a818b10e62')
  for e in [264,266]:
   expect=source.replace("C=runpy.run_path(str(HERE/'contract.py'))",f"C=runpy.run_path(str(HERE/'contract.py'))['contract']({e})").replace("if x['epoch']==230","if x['epoch']==C['EPOCH']")
   self.assertEqual(expect,(P/f'pricing{e}.py').read_text())
 def test_all_metadata_hashes_and_pages(self):
  p=Q['pins']()
  for e in ['264','266']:
   v=p['epochs'][e];n=v['seam']+1;count=0
   for x in v['pages']:
    a=Q['document'](x['request']);b=Q['document'](x['response'])
    self.assertEqual(a['params'],[n,x['last'],{'commitment':'finalized'}]);self.assertEqual(a['id'],b['id'])
    self.assertEqual(b['result'],sorted(set(b['result'])));self.assertTrue(all(n<=z<=x['last'] for z in b['result']))
    count+=len(b['result']);n=x['last']+1
   self.assertEqual(n,v['last']+1);self.assertEqual(count,v['new_blocks'])
   for x in v['edges']:
    a=Q['document'](x['request']);b=Q['document'](x['response']);self.assertEqual(a['id'],b['id']);self.assertEqual(len(b['result']),5)
 def test_recipe_and_cpu_separation(self):
  for e,cpus in [(264,[30,31]),(266,[60,61])]:
   M=Q['modules'](e);r=Q['recipe'](e,REF,str(M['C']['ROOT']/'output'),'1'*40)
   self.assertEqual(r['proposed_resources']['cpus'],cpus);self.assertEqual(r['proposed_resources']['excluded_siblings'],[i+64 for i in cpus])
   self.assertEqual(r['proposed_resources']['ram_bytes'],1<<30);self.assertEqual(r['proposed_resources']['seconds'],120)
   self.assertEqual(len(r['commands']),4);self.assertEqual(r['commands'][1]['required_passed'],8)
   self.assertFalse(r['source_qualified']);self.assertFalse(r['authenticated_gcs']);self.assertFalse(r['fit_issued'])
   self.assertTrue(all('cid-to-offset' not in x['path'] and not x['path'].endswith(('.jet','.tar.zst')) for x in r['read_only_inputs']))
 def test_wrong_generation_owner_or_inventory_rejected(self):
  for e in [264,266]:
   M=Q['modules'](e)
   for kind in ['controls','owner','inventory']:
    def read(ref):
     v=copy.deepcopy(Q['document'](ref))
     if kind=='controls' and ref==REF:v['controls']['native']['sha256']='1'*64
     if ref['path'].endswith('/fleet.json'):
      if kind=='owner':v['active'].pop()
      if kind=='inventory':next(x for x in v['inventory']['entries'] if x['epoch']==e)['state']='ready'
     return v
    with self.assertRaises((AssertionError,ValueError)):M['report'](REF,read)
 def test_headroom_boundary(self):
  c=Q['modules'](264)['C'];c['window'](10000,9789)
  for n in [9790,10001,8199]:
   with self.assertRaises(AssertionError):c['window'](10000,n)
 def test_examples_cannot_issue_acceptance(self):
  for e in [264,266]:
   v=json.loads((P/f'recipe-{e}-v1059-example.json').read_text())
   self.assertTrue(v['example_only']);self.assertIsNone(v['source_revision'])
   with self.assertRaises(AssertionError):Q['validate'](v,{},{},{},{})
 def test_sources_parse_and_preserve_no_correction_policy(self):
  for p in P.glob('*.py'):ast.parse(p.read_text())
  r=Q['NATIVE'].read_text()
  for x in ['source_qualified','normalization_authorized','replay_admitted','publication_authorized']:
   self.assertIn('"'+x+'":false',r.replace(' ',''))
  self.assertNotIn('TcpStream',r);self.assertNotIn('std::process',r);self.assertNotIn('remove_file',r)
if __name__=='__main__':unittest.main()
