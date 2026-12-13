"""Offline metadata and source checks; synthetic acceptances are never persisted."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/'source_gate.py'))
R=runpy.run_path(str(HERE/'render.py'))
O=runpy.run_path(str(HERE.parent/'epoch264_114156709_production/source_gate.py'))
O['git']=R['git']
# exact() retains its module globals; direct it only at this isolated checkout.
O['exact'].__globals__['git']=R['git']
class Gate(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.prior={role:json.loads((Path('/var/lib/jetstreamer')/('horizon264-114156709-controls-dec13-v1-'+role)/'accepted-build.json').read_bytes()) for role in ('native','collector','fleet')}
 def synthetic(self,role):
  old=self.prior[role];body=copy.deepcopy(old);body['source_revision']=G['PRIVATE']
  body['per_depfile_source_hashes']=G['expected_maps']('roster' if role=='native' else role,old,O)
  body['source_hashes']=O['combine'](body['per_depfile_source_hashes'])
  if role=='native':
   for selector in G['SELECTORS']:
    body['additional_exact_tests'][selector]='running 1 test\ntest '+selector+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored\n'
  return body
 def test_frozen_eighteen_path_overlay_matches_the_exact_source_renderer(self):
  _,wanted=R['source'](G['BASE'],G['PRIVATE'],G['RESTORED'],G['RESTORED'])
  self.assertEqual(G['overlay'](O,G['RESTORED']),wanted)
 def test_native_and_fleet_require_exact_three_input_changes(self):
  for role in ('native','fleet'):
   name='roster' if role=='native' else role;old=self.prior[role];new=self.synthetic(role)
   G['fields'](name,new,old,O)
   self.assertEqual({p for p in old['source_hashes'] if old['source_hashes'][p]!=new['source_hashes'][p]},set(G['CHANGED']))
   for path in G['CHANGED']:
    bad=copy.deepcopy(new);bad['source_hashes'][path]=old['source_hashes'][path]
    with self.assertRaises(AssertionError):G['fields'](name,bad,old,O)
    bad=copy.deepcopy(new)
    for rows in bad['per_depfile_source_hashes'].values():
     if path in rows:rows[path]=old['source_hashes'][path]
    bad['source_hashes']=O['combine'](bad['per_depfile_source_hashes'])
    with self.assertRaises(AssertionError):G['fields'](name,bad,old,O)
 def test_missing_failed_and_fabricated_test_shape_rejected(self):
  for role in ('native','fleet'):
   name='roster' if role=='native' else role;body=self.synthetic(role);key=next(iter(body['additional_exact_tests']))
   for change in ('missing','failed','duplicate'):
    bad=copy.deepcopy(body)
    if change=='missing':del bad['additional_exact_tests'][key]
    elif change=='failed':bad['additional_exact_tests'][key]='FAILED'
    else:bad['additional_exact_tests'][key]+='\nrunning 1 test\n'
    with self.assertRaises(AssertionError):G['fields'](name,bad,self.prior[role],O)
 def test_exact_superseded_pair_remains_history(self):
  rows={k:G['bound'](r) for k,r in G['SUPERSEDED'].items()}
  for role in ('native','fleet'):
   body=rows[role];drain=rows[role+'_drain']
   self.assertEqual(body['source_revision'],'d01c3b54032e4b3391e9e57e9e9d99bb15ad79ad')
   self.assertEqual(body['invocation_id'],drain['invocation_id'])
   self.assertEqual(body['pid1_success'],drain['pid1_success'])
   self.assertTrue(drain['physically_drained'])
   self.assertEqual(drain['build'],body['native_build']);self.assertEqual(drain['launch'],body['launch'])
  self.assertEqual(rows['release']['build'],G['SUPERSEDED']['native'])
  self.assertEqual(rows['registry']['native_acceptance'],G['SUPERSEDED']['native'])
 def test_collector_requires_exact_original_acceptance(self):
  fn=G['verify'];glob=fn.__globals__;saved={k:glob[k] for k in ('prior','bound')}
  old=self.prior['collector'];ref={'path':'offline-original-collector','sha256':'offline'}
  try:
   glob['prior']=lambda r:({'verify':lambda *args:None},{'accepted_controls':{'collector':ref},'restored':'offline'})
   glob['bound']=lambda r:copy.deepcopy(old)
   fn('collector',copy.deepcopy(old),'offline','offline',{})
   for key,value in [('artifact',{}),('invocation_id','0'*32),('source_revision',G['PRIVATE'])]:
    bad=copy.deepcopy(old);bad[key]=value
    with self.assertRaises(AssertionError):fn('collector',bad,'offline','offline',{})
  finally:glob.update(saved)
 def test_replay_and_incident_functions_preserved(self):
  funcs=lambda p:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef)}
  old=HERE.parent/'epoch264_114156709_production/incident_recovery'
  a,b=funcs(old/'launch.py'),funcs(HERE/'launch.py');self.assertEqual(set(a),set(b))
  for name in a:
   if name not in ('source_gate','standing'):self.assertEqual(a[name],b[name],name)
  a,b=funcs(old/'policy.py'),funcs(HERE/'policy.py')
  for name in a:
   if name!='bind':self.assertEqual(a[name],b[name],name)
  launch=(HERE/'launch.py').read_text()
  for name in ('source_gate.py','policy.py'):self.assertIn(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),launch)
 def test_verification_deployment_pins_compiled_actor_and_gate(self):
  p=runpy.run_path(str(HERE/'prepare_verification.py'))
  self.assertEqual(p['ACTOR_SHA'],G['CHANGED'][G['ACTOR']])
  self.assertEqual(p['ACTOR_SOURCE_ALIAS'],G['ACTOR_ALIAS'])
  self.assertEqual(p['GATE_SHA'],hashlib.sha256((HERE/'source_gate.py').read_bytes()).hexdigest())
  old=runpy.run_path(str(HERE.parent/'epoch264_114156709_production/prepare_verification.py'))
  self.assertEqual(p['render']('1'*64),old['render']('1'*64))
  text=(HERE/'prepare_verification.py').read_text()
  self.assertIn('actor_source=ACTOR_SOURCE_ALIAS',text)
  self.assertIn('("source_gate.py",0o400)',text)
 def test_every_operator_is_source_only_on_import_and_has_no_restart(self):
  for p in HERE.glob('*.py'):
   ast.parse(p.read_text(),str(p))
   if not p.name.startswith('test_'):
    self.assertNotIn('reset-failed',p.read_text());self.assertNotIn('systemctl restart',p.read_text())
if __name__=='__main__':unittest.main(verbosity=2)
