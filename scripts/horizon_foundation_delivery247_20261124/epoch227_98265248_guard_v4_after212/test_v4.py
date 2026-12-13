"""Offline V4 guard lineage, source and admission binding regressions."""
from pathlib import Path
import ast,copy,json,re,runpy,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
C=runpy.run_path(str(HERE/'common.py'));E=C['E'];B=C['BASE']
RAW={n:(ROOT/n).read_bytes() for n in B['source_hashes']}
F=E['render'](RAW,B['source_hashes'],B['rendered_sha256'])
class Tests(unittest.TestCase):
 def test_exact_source_and_old_routes(self):
  self.assertEqual({n:C['sha'](v) for n,v in F.items()},C['METHOD']['rendered_sha256'])
  old=E['V3']['render'](RAW,B['source_hashes'],B['rendered_sha256'])
  for n in F:
   names=lambda v:set(re.findall(rb'^\s*fn (\w+)\(',v,re.M))
   self.assertLessEqual(names(old[n]),names(F[n]))
  entry=F[E['ENTRY']].decode()
  for unit in (E['D']['PRODUCER'],E['V2']['PRODUCER'],E['V3']['PRODUCER'],E['PRODUCER']):self.assertIn(unit,entry)
  self.assertEqual({n for n in F if F[n]!=old[n]},{E['ENTRY'],E['SPLIT']})
 def test_exact_tests(self):
  self.assertEqual(len(C['TESTS']),19);self.assertEqual(len(set(C['TESTS'])),19)
  self.assertEqual(len(C['METHOD']['original_suite']),88)
  for name in C['TESTS']:self.assertEqual(F[E['SPLIT']].decode().count('fn '+name.split('::')[-1]+'()'),1)
  expected=C['METHOD']['original_suite']|{n:'ok' for n in C['NEW']}
  text='\n'.join('test '+n+' ... '+v for n,v in expected.items())+'\ntest result: ok. 99 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out;'
  C['suite'](text,True)
  for name in C['TESTS']:
   with self.subTest(name=name),self.assertRaises(AssertionError):C['suite'](text.replace(name,name+'_foreign'),True)
 def test_changed_original_rejected(self):
  for n,v in RAW.items():
   with self.subTest(path=n),self.assertRaises(AssertionError):E['render'](RAW|{n:v+b' '},B['source_hashes'],B['rendered_sha256'])
 def test_lineage(self):
  C['prior'](check_binaries=False)
  old=C['bound'](C['PREREQS']);C['envelope'](C['BUDGET'],old)
  for key in ('unit','run_root','visible_root','production_receipts','scratch_bytes','home_cap_bytes'):
   with self.subTest(key=key),self.assertRaises(AssertionError):C['envelope'](C['BUDGET']|{key:None},old)
 def test_prepared_members_and_commands(self):
  self.assertEqual(len(C['SEALED']),31)
  for name in C['PREPARED']:
   self.assertTrue((HERE/name).is_file())
   if name.endswith('.py'):ast.parse((HERE/name).read_bytes())
  self.assertEqual(set(C['commands']()),{'production','test'})
  self.assertEqual(C['commands']()['production'][-1],str(E['KIT']/'output/guard'))
  self.assertEqual(C['commands']()['test'][-1],'/tmp/guard-tests')
 def test_binding_rejects_wrong_release(self):
  cap=runpy.run_path(str(HERE/'capacity.py'));j=cap['J']
  refs=j['arguments'](*j['ACTUAL'])
  release={'path':'/verified/native-roster-release.json','sha256':'a'*64}
  value=dict(schema='foundation-227-v4-joint-controls-binding-v1',activation=refs,release=release)
  pin={'path':str(HERE/'controls-binding.json'),'sha256':'b'*64}
  cap['binding'].__globals__['ref']=lambda p:pin
  def read(r):return value if r==pin else {'scope_bindings':{'roster_release':release}}
  self.assertEqual(cap['binding'](read),value)
  for key in ('schema','activation','release'):
   bad=value|{key:None}
   with self.subTest(key=key),self.assertRaises((AssertionError,TypeError,KeyError)):
    cap['binding'](lambda r:bad if r==pin else read(r))
 def test_previous_attempt_requires_failed_and_drained_actor(self):
  for ref,key,value in [(C['FAILED_V3'],k,v) for k,v in [('ready_observed',True),('guard_released',True),('physically_drained',False),('invocation_id','b'*32),('drain',[]),('publication_authorized',True)]]+[(C['ACCEPTED_V3'],'source_hashes',{}),(C['ACCEPTED_V3'],'verified_drain',{}),(C['ACCEPTED_V3'],'tests_passed',False)]:
   def read(r):return C['bound'](r)|{key:value} if r==ref else C['bound'](r)
   with self.subTest(key=key),self.assertRaises(AssertionError):C['closed_attempt'](read)
 def test_private_roots_and_propagation(self):
  src=F[E['SPLIT']].decode()
  for value in ['retained-98265248-v1','retained-98265248-v2','retained-98265248-v3','retained-98265248-v4','master:','propagate_from:',
                'private.unique_mount_id != host.unique_mount_id','scope.home_output.backing()']:
   self.assertIn(value,src)
  self.assertNotEqual(E['ROOT'],E['VISIBLE']);self.assertNotEqual(E['ROOT'],E['V2']['ROOT'])
if __name__=='__main__':unittest.main()
