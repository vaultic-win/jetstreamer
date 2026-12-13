"""Offline mutation tests against the actual immutable peer control metadata.

No original worker plan is invoked: executable identity and source verification
remain the production control gate. Tests never read any artifact or payload.
"""
import ast,copy,hashlib,json,runpy,stat,unittest
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent;R=runpy.run_path(str(HERE/'render.py'));P=R['X']['P'];C=R['C']
def ref(path):
 p=Path(path);m=p.lstat();assert p.resolve()==p and stat.S_ISREG(m.st_mode) and m.st_uid==0 and m.st_nlink==1 and m.st_size<=2<<20 and not m.st_mode&0o222
 return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def bound(r):assert ref(r['path'])==r;return json.loads(Path(r['path']).read_bytes())
def loaded(text,values):
 out={'__name__':'offline_only','__file__':str(HERE/'offline.py'),**values};exec(compile(text,'<inert peer source>','exec'),out);return out
class PeerLifecycle(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.files,cls.overlay=R['render']();cls.T=runpy.run_path(str(HERE/'peer_transition.py'))
 def make(self,label):
  epoch='227' if label.startswith('227') else label
  file='peer227_dispatch.py' if epoch=='227' else 'peer_dispatch.py'
  actor=loaded(self.files[P+file],{'PHASE':label[4:]} if epoch=='227' else {'EPOCH':label})
  h=dict(reference=ref,bound=bound)
  if epoch=='227':
   old=bound(dict(path=str(actor['STATE']/'dispatch-scope.json'),sha256=actor['ORIGINAL_SCOPES'][actor['PHASE']]))
   # Only pure path constructors and scope-reading interfaces from the accepted source.
   original=runpy.run_path(str(HERE.with_name('epoch227_after229_dispatch_v1')/'verify_private.py'))
   v=dict(phase=original['phase'],protected_members=original['protected_members'],POH=original['POH'],ref=ref,bound=bound,
          load_scope=lambda phase,digest:(dict(path=str(phase['state']/'dispatch-scope.json'),sha256=digest),old,bound(old['verification_release'])),bind_launch=lambda digest:{})
   proof,old,release=actor['capture'](v);state=actor['STATE'];previous=state;worker=proof['worker_scope'];replaced=worker;installation=proof['installation']
  else:
   proof=actor['capture'](h,False);old=bound(dict(path=str(actor['STATE']/'dispatch-scope.json'),sha256=proof['original']['dispatch-scope.json']))
   v={'PRODUCER':old['producer']};release={};actor['check_original']=lambda *_:(old,release)
   previous=actor['PREVIOUS'];worker=dict(path=str(actor['STATE']/'dispatch-scope.json'),sha256=proof['original']['dispatch-scope.json']);replaced=dict(path=str(previous/'dispatch-scope.json'),sha256=proof['replaced']['dispatch-scope.json']);installation=dict(path=str(actor['STATE']/'installation.json'),sha256=proof['original']['installation.json'])
  replacement_install=installation if epoch=='227' else dict(path=str(previous/'verified-installation.json'),sha256=proof['replaced']['verified-installation.json'])
  a=SimpleNamespace(label=label,epoch=epoch,local=file,A=SimpleNamespace(**actor),v=v,h=h,original=proof,old=old,release=release,previous=previous,worker_scope=worker,replaced_scope=replaced,original_install=installation,replaced_install=replacement_install,admin='45' if epoch=='227' else actor['ADMIN'])
  plan={'accepted_controls':{k:dict(path='/offline-only/'+k,sha256=str(i)*64) for i,k in enumerate(('native','collector','fleet'),1)},'native_release':dict(path='/offline-only/release',sha256='4'*64),'source_revision':'5'*40,'restored':'6'*40,'roster':dict(path='/offline-only/roster',sha256='7'*64)}
  reference=dict(path=str(actor['TOOLS']/'controls-plan.json'),sha256='8'*64)
  digest=hashlib.sha256(self.files[P+file].encode()).hexdigest();newbound=lambda r:({'source_hashes':{P+file:digest}} if r==plan['accepted_controls']['native'] else bound(r))
  if epoch=='227':v['bound']=newbound;actor['controls']=lambda *args:plan
  else:h['bound']=newbound;actor['plan_review']=lambda *args:plan
  # render scope reads source bytes, not sealed runtime or binaries.
  self.T['scope'].__globals__['read']=lambda path:self.files[P+Path(path).name].encode() if P+Path(path).name in self.files else Path(path).read_bytes()
  row=self.T['scope'](a,reference,plan)
  qualify=(lambda q:actor['qualify'](v,q)) if epoch=='227' else (lambda q:actor['qualify'](v,h,q))
  return a,row,qualify,plan,actor
 def test_real229_and231_ancestry_joins_and_new_scope(self):
  for label in ('229','231'):
   a,row,qualify,plan,actor=self.make(label)
   self.assertEqual(qualify(row),(plan['roster'],a.old))
   self.assertEqual(a.original['ancestry']['registration'],a.original['registration'])
   self.assertEqual(a.original['replaced']['verify-private.py'],actor['PREVIOUS_ACTOR'])
 def test_real227_both_original_scopes_and_installation_join(self):
  for label in ('227-poh','227-strict'):
   a,row,qualify,plan,actor=self.make(label)
   self.assertEqual(qualify(row),(plan,a.old,a.release))
   self.assertEqual(a.original_install['sha256'],'25deadcadad5384b885a9d613c8232cfd730c28a6a160fb1ed9b140a348dd166')
   self.assertEqual(row['worker_scope']['sha256'],actor['ORIGINAL_SCOPES'][actor['PHASE']])
 def test_changed_scope_reader_controls_and_prior_receipts_fail(self):
  for label in ('229','231','227-poh','227-strict'):
   a,row,qualify,plan,actor=self.make(label)
   mutations=[lambda d:d.update(publication_authorized=True),lambda d:d.update(reader=dict(path='/wrong',sha256='a'*64)),lambda d:d.update(verification_roster=plan['accepted_controls']['collector']),lambda d:d.update(worker_scope=dict(path=a.worker_scope['path'],sha256='b'*64)),lambda d:d.update(handback_unit='foreign.service'),lambda d:d['predecessor'].clear(),lambda d:d.update(actor_source=P+'launch.py'),lambda d:d.update(roster_release=plan['accepted_controls']['native']),lambda d:d.update(verifier_cpus=[1,2])]
   for mutate in mutations:
    value=copy.deepcopy(row);mutate(value)
    with self.assertRaises((AssertionError,KeyError)):qualify(value)
 def test_original_service_sandbox_and_limits_are_retained(self):
  for label in ('229','231','227-poh','227-strict'):
   a,row,qualify,plan,actor=self.make(label);old=(a.previous/a.A.DISPATCH).read_bytes()
   revised=self.T['rewrite_service'](old,a.previous,a.A.NEW,a.replaced_scope['sha256'],'c'*64)
   self.assertEqual(old.split(b'ExecStart=')[0],revised.split(b'ExecStart=')[0])
   self.assertEqual(revised.count(b'ExecStart='),1)
   with self.assertRaises(AssertionError):self.T['rewrite_service'](old,a.previous,a.A.NEW,'d'*64,'c'*64)
 def test_only_dispatch_code_invokes_original_worker_image(self):
  for name in ('peer_dispatch.py','peer227_dispatch.py'):
   text=self.files[P+name];tree=ast.parse(text)
   self.assertFalse(any(isinstance(n,ast.FunctionDef) and n.name in ('verify','collect') for n in tree.body))
   self.assertIn("'verify'",text.replace('"',"'"));self.assertIn('joint_scope=',text)
  text=self.files[P+'peer229_strict.py']
  self.assertIn('c8ccaa1fbeaff137bf8e6380838c3953405530399745c5933fc1c06a63ee54f8',text)
  self.assertIn('controls-plan.json',text);self.assertIn("pieces['collector']['path']",text)
 def test_four_native_routes_and_exact_tests_are_included(self):
  text=self.files[R['X']['N']+'/verification_handoff.rs']
  self.assertIn('const AFTER264_DISPATCH: &[Scope]',text)
  self.assertIn('let selected = self.selected_after264(stage, &target)?;',text)
  tests=[x['selector'] for x in self.overlay['selectors']['native'] if 'after264_114156709_dispatch_tests' in x['selector']]
  self.assertEqual(len(tests),4)
if __name__=='__main__':unittest.main(verbosity=2)
