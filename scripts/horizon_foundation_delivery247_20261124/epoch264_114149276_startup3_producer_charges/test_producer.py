from pathlib import Path
import ast,copy,hashlib,runpy,unittest
HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE/'launch.py'));S=runpy.run_path(str(HERE/'seal_producer.py'))
OLD=HERE.with_name('epoch264_114149276_startup3')
def nodes(path):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(path.read_text()).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def pair():
 same={'profile':L['PROFILE'],'preflight':L['PREFLIGHT'],'startup':L['STARTUP'],'collector':{'path':'collector','sha256':'c'*64}}
 old={'schema':'foundation-epoch264-114149276-retained-dispatch-release-v1','boot_id':'boot','admission_issued':False,'publication_authorized':False,'native_builds':{'roster':'old-native','collector':'collector','fleet':'old-fleet'},'retained264_114149276_startup3':copy.deepcopy(same)}
 new={'boot_id':'boot','retained_verifier_release':{'path':'old-release','sha256':'e'*64},'native_builds':{'roster':'new-native','collector':'collector','fleet':'new-fleet'},'retained264_114149276_startup3':copy.deepcopy(same)}
 scope={'roster_release':new['retained_verifier_release'],'verification_roster':'old-native','guarded_replay_profile':L['PROFILE'],'publication_authorized':False}
 return new,old,scope
class ProducerTests(unittest.TestCase):
 def test_split_keeps_original_verifier(self):self.assertTrue(L['validate_split_release'](*pair()))
 def test_false_native_substitution_rejected(self):
  for k in ('roster','fleet'):
   n,o,s=pair();n['native_builds'][k]=o['native_builds'][k]
   with self.assertRaises(AssertionError):L['validate_split_release'](n,o,s)
  n,o,s=pair();s['verification_roster']=n['native_builds']['roster']
  with self.assertRaises(AssertionError):L['validate_split_release'](n,o,s)
 def test_runtime_and_collector_drift_rejected(self):
  for k in ('profile','preflight','startup','collector'):
   n,o,s=pair();n['retained264_114149276_startup3'][k]={'foreign':True}
   with self.assertRaises(AssertionError):L['validate_split_release'](n,o,s)
  n,o,s=pair();n['native_builds']['collector']='new-collector'
  with self.assertRaises(AssertionError):L['validate_split_release'](n,o,s)
 def test_release_and_scope_drift_rejected(self):
  for field in ('boot_id','admission_issued','publication_authorized','schema'):
   n,o,s=pair();o[field]='foreign'
   with self.assertRaises(AssertionError):L['validate_split_release'](n,o,s)
  for field in ('roster_release','guarded_replay_profile','publication_authorized'):
   n,o,s=pair();s[field]='foreign'
   with self.assertRaises(AssertionError):L['validate_split_release'](n,o,s)
 def test_execution_path_unchanged(self):
  old=nodes(OLD/'launch.py');new=nodes(HERE/'launch.py')
  self.assertEqual(set(new)-set(old),{'validate_split_release'})
  for name in set(old)-{'source_gate','standing','protected_floor'}:self.assertEqual(old[name],new[name],name)
 def test_routing_test_is_required(self):
  selector='native262::foundation_roster::roster_tests::startup264_production_cli_dispatch_preserves_retry_and_rejects_unknown'
  self.assertIn(selector,S['REQUIRED_TESTS']['roster'])
  b={'tests':'\n'.join('test '+x+' ... ok' for x in S['REQUIRED_TESTS']['roster'])}
  S['require_tests']('roster',b)
  b['tests']=b['tests'].replace('test '+selector+' ... ok','')
  with self.assertRaises(AssertionError):S['require_tests']('roster',b)
 def test_source_gate_pin_and_aliases(self):
  raw=(HERE/'source_gate.py').read_bytes();digest=hashlib.sha256(raw).hexdigest()
  self.assertIn(digest,(HERE/'launch.py').read_text());self.assertIn(digest,(HERE/'seal_producer.py').read_text())
  text=raw.decode();self.assertIn("mapping[N+'.rs']=N+'_joint230_dispatch_v1.rs'",text);self.assertIn("if label in ('roster','fleet'):",text)
if __name__=='__main__':unittest.main()
