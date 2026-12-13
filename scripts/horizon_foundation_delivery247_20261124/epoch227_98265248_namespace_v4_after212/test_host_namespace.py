"""Pure host-capture and failed-generation regressions; no namespace or service calls."""
from pathlib import Path
import ast,copy,runpy,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'host_namespace.py'))
C=runpy.run_path(str(HERE/'contract.py'))
B='11111111-2222-3333-4444-555555555555';NS={'device':4,'inode':12};NOW=900000000000
R=dict(schema=H['SCHEMA'],boot_id=B,controller_pid=72,controller_start_ticks=193,
 controller_mount_namespace=NS,pid1_mount_namespace=NS,recorded_unix_ns=NOW-1)
class Tests(unittest.TestCase):
 def test_capture_identity_and_freshness(self):
  self.assertEqual(H['fields'](R,B,NS,NOW),R)
  for k,v in [('schema','old'),('boot_id','0'*36),('controller_pid',1),('controller_pid',True),('controller_start_ticks',0),
   ('recorded_unix_ns',NOW+1),('recorded_unix_ns',NOW-90000000000),('controller_mount_namespace',{'device':4,'inode':13}),
   ('pid1_mount_namespace',{'device':4,'inode':13})]:
   with self.subTest(k=k,v=v),self.assertRaises(AssertionError):H['fields'](R|{k:v},B,NS,NOW)
  with self.assertRaises(AssertionError):H['fields'](R|{'additional':'x'},B,NS,NOW)
 def test_bootstrap_rejects_foreign_scope_backing_and_capture(self):
  scope={'path':'/scope','sha256':'a'*64};back={'path':'/backing','sha256':'b'*64};anchor={'host_namespace':NS}
  s=dict(schema='foundation-227-98265248-private-bootstrap-scope-v4',scope=scope,backing=back,boot_id=B,host_mount_namespace=NS,host_controller=R)
  fn=lambda s:H['bootstrap_fields'](s,scope,back,anchor,B,NOW)
  self.assertEqual(fn(s),s)
  for k,v in [('scope',back),('backing',scope),('boot_id','x'),('schema','v3'),('host_mount_namespace',{'device':4,'inode':13})]:
   with self.subTest(k=k),self.assertRaises(AssertionError):fn(s|{k:v})
  with self.assertRaises(AssertionError):fn(s|{'host_controller':R|{'recorded_unix_ns':NOW+1}})
 def test_controller_rechecks_same_process_boot_and_namespace(self):
  f=H['recheck'];g=f.__globals__
  with patch.dict(g,capture=lambda:R|{'recorded_unix_ns':NOW}),patch.object(g['time'],'time_ns',return_value=NOW):
   self.assertEqual(f(R),R)
  for k,v in [('controller_pid',73),('controller_start_ticks',194),('boot_id','x'),('pid1_mount_namespace',{'device':4,'inode':13})]:
   with self.subTest(k=k),patch.dict(g,capture=lambda:R|{k:v}),self.assertRaises(AssertionError):f(R)
 def test_v3_failure_retained_without_credit(self):
  f=runpy.run_path(str(HERE/'failure_v3.py'));actual=C['bound'](f['REFERENCE'])
  self.assertFalse(f['check'](C['bound'])['checkpoint_credit'])
  for k,v in [('guard_released',True),('ready_observed',True),('physically_drained',False),('exit_status',0),('invocation_id','a'*32)]:
   with self.subTest(k=k),self.assertRaises(AssertionError):f['check'](lambda _:actual|{k:v})
 def test_restricted_path_never_reads_pid1_or_adds_caps(self):
  tree=ast.parse((HERE/'mount_namespace.py').read_text())
  for name in ('private_root','bootstrap'):
   fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
   self.assertNotIn('/proc/1',ast.unparse(fn))
  original=HERE.with_name('epoch227_98265248_namespace_v3_after212')
  a=runpy.run_path(str(original/'mount_namespace.py'));b=runpy.run_path(str(HERE/'mount_namespace.py'))
  self.assertEqual(a['CAPABILITY_NAMES'],b['CAPABILITY_NAMES']);self.assertEqual(a['BOOTSTRAP_CAPS'],b['BOOTSTRAP_CAPS'])
  s=(HERE/'fixture.py').read_text()
  self.assertLess(s.index("host['bootstrap_fields'](settings"),s.index("helper['private_root']("))
  self.assertIn("anchor_ref['sha256'],bootstrap_ref['sha256']",s)
  self.assertEqual(s.count("host['recheck'](captured)"),2)
 def test_actor_authenticates_scope_before_private_operation(self):
  from types import SimpleNamespace
  F=runpy.run_path(str(HERE/'fixture.py'));fn=F['bootstrap'];g=fn.__globals__;kit=F['KIT']
  scope={'path':str(kit/'scope.json'),'sha256':'a'*64};back={'path':str(kit/'backing.json'),'sha256':'b'*64}
  bootstrap={'path':str(kit/'bootstrap-scope.json'),'sha256':'c'*64};anchor={'host_namespace':NS}
  settings=dict(schema='foundation-227-98265248-private-bootstrap-scope-v4',scope=scope,backing=back,boot_id=B,host_mount_namespace=NS,host_controller=R)
  docs={scope['path']:('a'*64,{}),back['path']:('b'*64,anchor),bootstrap['path']:('c'*64,settings)}
  calls=[]
  def checked(path,digest):
   wanted,doc=docs[str(path)];assert digest==wanted;return doc
  def ref(path):return {'path':str(path),'sha256':docs[str(path)][0]}
  def private(host,boot):calls.append('private');return {'host_mount_namespace':host}
  class Stop(Exception):pass
  def execute(*args):calls.append('exec');raise Stop
  class P:
   def __init__(self,path):self.path=Path(path)
   def resolve(self):return kit/'fixture.py'
   def read_text(self):assert str(self.path)=='/proc/sys/kernel/random/boot_id';return B
  with (patch.dict(g,__file__=str(kit/'fixture.py'),Path=P,checked=checked,ref=ref,
   alias={'M':{'private_root':private}},runpy=SimpleNamespace(run_path=lambda _:H),save=lambda *a:calls.append('save')),
   patch.object(g['time'],'time_ns',return_value=NOW),patch.object(g['os'],'execv',side_effect=execute),
   patch.dict(g['os'].environ,INVOCATION_ID='d'*32)):
   with self.assertRaises(Stop):fn('a'*64,'b'*64,'c'*64)
   self.assertEqual(calls,['private','save','exec']);calls.clear()
   with self.assertRaises(AssertionError):fn('a'*64,'b'*64,'f'*64)
   self.assertEqual(calls,[])
   docs[bootstrap['path']]=('c'*64,settings|{'host_mount_namespace':{'device':4,'inode':13}})
   with self.assertRaises(AssertionError):fn('a'*64,'b'*64,'c'*64)
   self.assertEqual(calls,[])
 def test_all_shared_admission_helpers_unchanged(self):
  original=HERE.with_name('epoch227_98265248_namespace_v3_after212')
  names=('joint.py','source_gate.py','transition.py','transition_runner.py','dispatch.py','pricing.py','fit.py','account_controller.py','incident.py','source_proof.py','epoch227.py','qualified_release.py','staged253.py')
  for name in names:self.assertEqual((HERE/name).read_bytes(),(original/name).read_bytes(),name)
if __name__=='__main__':unittest.main()
