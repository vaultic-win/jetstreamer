"""The deployed gate cannot import unauthenticated runtime companions."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import copy,hashlib,runpy,unittest
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.with_name('epoch227_98265248_production_v7_after266')/'source_proof.py'))
class Tests(unittest.TestCase):
 def model(self):
  raw={n:('model '+n).encode() for n in ('source_gate.py','qualification.py','prior_gate.py','peers.py')}
  refs={n:dict(path=str(S['TOOLS']/('joint_source_gate.py' if n=='source_gate.py' else n)),sha256=hashlib.sha256(v).hexdigest()) for n,v in raw.items()}
  source={n:'scripts/test-gate/'+n for n in raw}
  plan=dict(joint_source_gate=refs['source_gate.py'],joint_source_gate_source=dict(path=source['source_gate.py'],sha256=refs['source_gate.py']['sha256']),operator_revision='a'*40,
   joint_source_gate_dependencies={n:dict(binding=refs[n],source=source[n]) for n in raw if n!='source_gate.py'})
  git=lambda *args:raw[next(n for n in source if args[-1].split(':',1)[1]==source[n])]
  ref=lambda p:next(r for r in refs.values() if r['path']==p)
  return plan,git,ref
 def invoke(self,plan,git,ref):
  called=[]
  with patch.dict(S['module'].__globals__,git=git,runpy=SimpleNamespace(run_path=lambda p:called.append(p) or {'accepted':True})):
   value=S['module'](plan,None,ref,'b'*40)
  self.assertEqual(called,[str(S['TOOLS']/'joint_source_gate.py')]);return value
 def test_all_published_runtime_dependencies_precede_import(self):
  p,g,r=self.model();self.assertEqual(self.invoke(p,g,r),{'accepted':True})
 def test_companion_omission_runtime_mutation_and_foreign_source_fail(self):
  for mutate in [lambda p:p['joint_source_gate_dependencies'].pop('peers.py'),lambda p:p['joint_source_gate_dependencies']['qualification.py']['binding'].update(sha256='0'*64),lambda p:p['joint_source_gate_dependencies']['prior_gate.py'].update(source='../prior_gate.py')]:
   p,g,r=self.model();p=copy.deepcopy(p);mutate(p)
   with self.assertRaises((AssertionError,KeyError,StopIteration)):self.invoke(p,g,r)
 def test_different_current_source_cannot_import(self):
  p,g,r=self.model()
  with self.assertRaises(AssertionError):self.invoke(p,lambda *args:b'foreign' if args[-1].startswith('b'*40+':') else g(*args),r)
if __name__=='__main__':unittest.main()
