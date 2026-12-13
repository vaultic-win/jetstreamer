"""Exercise V2 selection routing entirely with in-memory authority boundaries."""
from pathlib import Path
import copy,json,runpy,unittest
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'selection.py'));R=M['R']
class Tests(unittest.TestCase):
 def test_current_release_keeps_original_negative(self):
  scope=json.loads((HERE/'prospective-inputs.json').read_bytes());source=scope['source']
  new_release=dict(path='/var/lib/jetstreamer/horizon212-91692166-joint-controls-dec13-v2-native/native-roster-release.json',sha256='a'*64)
  retry=dict(source=dict(path=str(R['CODE']/'source.json'),sha256='b'*64),seal='new-seal',failure='closed',negative=R['NEGATIVE'])
  report=dict(path='/accepted/completion.json',sha256='c'*64)
  reviewed=dict(report_deadline_unix=10000,controls='new-controls',proof=dict(roster='new-roster'))
  c=dict(M['C']);c['native']=lambda:source['native_release'];c['identity']=lambda p:dict(size=source['worker_bytes']);c['scope_fields']=lambda *a:scope
  qs=dict(sealed=lambda p:'old-seal',origin=lambda:'tip',file=lambda p:True)
  parent=dict(parent=scope['node']);worker=dict(artifact=scope['worker'],source_manifest=source['worker_ledger'])
  calls=[]
  def read(ref):
   if ref==R['NEG_SOURCE']:return source
   if ref==R['PROSPECTIVE']:return scope
   if ref==retry['source']:return dict(checkout='/published-v2')
   raise AssertionError(ref)
  def reference(p):
   if str(p)==str(R['NEG']/'fixture.py'):return source['runner']
   if str(p)==str(R['NEG']/'prospective-inputs.json'):return R['PROSPECTIVE']
   if Path(p).name=='node':return scope['node']
   if Path(p).name=='worker':return scope['worker']
   for row in scope['bindings']:
    if str(p)==row['path']:return dict(path=row['path'],sha256=row['sha256'])
   raise AssertionError(p)
  def review(root,*args):calls.append(root);return reviewed
  prior=dict(M['S'],parent_inputs=lambda *a:(parent,worker,None,source['compiler_seals']),lineage=dict(preserved=lambda *a:True),alias=dict(check_original=lambda:None),deadline=lambda x:None)
  f=M['selection'];g=f.__globals__;saved=dict(g)
  try:
   g.update(C=c,S=prior,R=dict(R,publication=lambda *a:(retry,prior),read=read),CAP=dict(review=review,native=lambda read:new_release),root_gate=lambda:qs,bound=read,ref=reference,published=lambda *a:source['namespace_source_files'])
   selected,got=f('b'*64,report,90)
   self.assertEqual(got,scope);self.assertEqual(selected['release'],new_release);self.assertEqual(selected['source'],R['NEG_SOURCE']);self.assertEqual(selected['eof_retry'],retry)
   self.assertEqual(calls,[Path('/published-v2')]);self.assertNotEqual(selected['release'],source['native_release'])
  finally:g.clear();g.update(saved)
 def test_two_control_branches_are_separate(self):
  old=HERE.with_name('epoch227_98265248_eof_v5_after212')
  v1=runpy.run_path(str(old/'common.py'));v2=R
  self.assertNotEqual(v1['CODE'],v2['CODE']);self.assertEqual(v1['KIT'],v2['KIT'])
  self.assertEqual(v1['NEGATIVE'],v2['NEGATIVE'])
  self.assertNotIn('active212.py',v1['FILES']);self.assertIn('active212.py',v2['FILES'])
  capacity=runpy.run_path(str(HERE/'capacity.py'))
  self.assertEqual(capacity['J']['KEYS'],('qualified','dispatch','handoff','registration'))
  self.assertEqual(capacity['CPUS'],{38,39,40,41});self.assertEqual(capacity['DISK'],{90:144<<20})
if __name__=='__main__':unittest.main()
