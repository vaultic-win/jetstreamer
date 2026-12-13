"""Offline namespace/propgation tests. All mount and process operations are mocked."""
from pathlib import Path
import ast,copy,json,os,runpy,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
C=runpy.run_path(str(HERE/'contract.py'));L=runpy.run_path(str(HERE/'lineage.py'))
F=runpy.run_path(str(HERE/'fixture.py'));A=F['alias'];M=A['M']
P=runpy.run_path(str(HERE/'publication.py'));FAIL=runpy.run_path(str(HERE/'failure.py'))
OLD=runpy.run_path(str(HERE.with_name('epoch227_98265248_namespace_after253')/'test_retry.py'))
BOOT='11111111-2222-3333-4444-555555555555'
class Tests(unittest.TestCase):
 def test_exact_scope_and_metadata_mounts(self):
  scope=C['bound'](L['SCOPE']);options=F['private_properties'](scope)
  self.assertIn('MountFlags=private',options);self.assertIn('PrivateMounts=yes',options)
  self.assertIn('BindPaths='+str(C['HOST'])+':'+str(C['ROOT'])+':norbind',options)
  for key in ('checkpoint_names','predecessor_segment'):
   path=scope[key]['path']
   self.assertIn(path,next(v for v in options if v.startswith('ReadOnlyPaths=')).split())
   self.assertIn(path,next(v for v in options if v.startswith('NoExecPaths=')).split())
   self.assertIn(path+':'+path,F['readonly_bind_assignment'](scope).split())
  self.assertEqual(len(F['readonly_bind_assignment'](scope).split()),8)
 def test_v4_distinct_generation(self):
  for k in ('KIT','EOF','HOST','RUN','UNIT','PROBE'):self.assertIn('-v4',str(C[k]))
  self.assertIn('-v1',str(C['ROOT']));self.assertNotEqual(C['HOST'],C['ROOT'])
  self.assertEqual(C['exact_argv']('node')[2],str(C['ROOT']/'ledger'))
  self.assertEqual(C['SEMANTICS']['range']['positions'],47893)
  self.assertEqual(C['SEMANTICS']['required_strict_overlap']['positions'],40250)
 def test_alias_rejects_all_propagation(self):
  args=json.loads(json.dumps(OLD['views']()).replace('retained-98265248-v2','retained-98265248-v4'))
  good=A['compare'](*args);self.assertTrue(A['replay'](args[0],good))
  for flag in ('shared:8','master:9','propagate_from:10'):
   bad=copy.deepcopy(args);bad[3][1]['optional']=[flag]
   with self.subTest(flag=flag),self.assertRaises(AssertionError):A['compare'](*bad)
 def test_bootstrap_refuses_host_before_mutation(self):
  host={'device':4,'inode':100};private={'device':4,'inode':101};calls=[]
  status='Uid: 0 0 0 0\nGid: 0 0 0 0\nNoNewPrivs: 1\n'+''.join(k+': '+format(M['BOOTSTRAP_CAPS'],'x')+'\n' for k in ('CapPrm','CapEff','CapBnd'))+'CapInh: 0\nCapAmb: 0\n'
  class FakePath:
   def __init__(self,p):self.p=p
   def read_text(self):return {'/proc/self/status':status,'/proc/sys/kernel/random/boot_id':BOOT,'/proc/self/mountinfo':'1 0 259:1 / / rw - ext4 /dev/root rw'}[self.p]
  f=M['private_root'];g=f.__globals__
  def identities(p='/proc/self/ns/mnt'):
   assert p=='/proc/self/ns/mnt','restricted actor attempted PID1 access'
   return private
  with patch.dict(g,Path=FakePath,namespace_identity=identities,mount_call=lambda target,flags:calls.append((target,flags))):
   proof=f(host,BOOT);self.assertEqual(calls,[('/',M['MS_REC']|M['MS_PRIVATE'])])
   self.assertTrue(M['validate_private_root'](proof,private))
  calls.clear()
  with patch.dict(g,Path=FakePath,namespace_identity=lambda p='/proc/self/ns/mnt':host,mount_call=lambda *a:calls.append(a)):
   with self.assertRaises(AssertionError):f(host,BOOT)
  self.assertEqual(calls,[])
  for key,value in [('private_mount_namespace',host),('root_propagation_private',False),('root_flags',0),('mounts',[])]:
   with self.subTest(key=key),self.assertRaises(AssertionError):M['validate_private_root'](proof|{key:value},private)
 def test_failure_is_not_qualification(self):
  actual=C['bound'](FAIL['REFERENCE']);result=FAIL['check'](C['bound'])
  self.assertFalse(result['checkpoint_credit']);self.assertFalse(result['retirement_authorized'])
  for key,value in [('ready_observed',True),('guard_released',True),('worker_denial_qualified',True),('physically_drained',False),('exit_status',0),('invocation_id','a'*32)]:
   with self.subTest(key=key),self.assertRaises(AssertionError):FAIL['check'](lambda _:actual|{key:value})
 def test_sealed_source_members_and_cli(self):
  files=P['render']({k:(ROOT/k).read_bytes() for k in P['sources']()})
  self.assertEqual(len(files),34)
  self.assertIn('joint.py',files);self.assertIn('failure.py',files)
  self.assertNotIn('node',files);self.assertNotIn('worker',files)
  for p in HERE.glob('*.py'):ast.parse(p.read_bytes())
  code=(HERE/'fixture.py').read_text();self.assertIn('bootstrap(sys.argv[2],sys.argv[3],sys.argv[4])',code)
  self.assertIn('"User=0"',code);self.assertIn("helper['assert_dropped_credentials']",code)
if __name__=='__main__':unittest.main()
