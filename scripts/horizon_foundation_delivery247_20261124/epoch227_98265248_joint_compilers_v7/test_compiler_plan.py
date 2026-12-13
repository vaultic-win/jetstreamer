"""Offline real donor receipts and source mutations; no compiler or host probe."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,subprocess,unittest
HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/'compiler_plan.py'))
REPO=HERE.parents[2]

def raw(ref):
 p=Path(ref['path']);assert p.is_absolute() and p.suffix in ('.json','.py') and p.stat().st_size<16<<20
 data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==ref['sha256'];return data

def read(ref):return json.loads(raw(ref))

def git(*args):return subprocess.check_output(['git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(REPO),'-C',str(REPO),*args])

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.donor=K['donor'](read,raw,git,git('rev-parse','HEAD').decode().strip())
  vals,cls.overlay=K['O']['render']()
  vals[K['FIXTURE']]=(K['PRODUCTION']/'alias-fixture.json').read_text()
  cls.mapping={}
  for role in K['ROLES']:
   spec=json.loads(cls.donor['files'][role]['sources.json'])
   for p,h in spec['source_paths' if role=='collector' else 'sources'].items():
    assert cls.mapping.setdefault(p,h)==h
  cls.mapping.update({p:K['sha'](s.encode()) for p,s in vals.items()})
  cls.maps,_=K['source_model'](cls.donor,cls.mapping)

 def test_full_donor_dependency_and_public_source_union(self):
  public=K['public_inputs'](self.donor,self.maps,self.overlay)
  self.assertEqual(len(public['compiled']),931)
  self.assertEqual(len(public['published']),1034)
  self.assertTrue(self.donor['source_policy']['published'].items()<=public['published'].items())
  for role,maps in self.maps.items():
   self.assertEqual(len(K['merge'](maps)),K['COUNTS'][role][0])
   self.assertEqual(maps.keys(),self.donor['builds'][role][K['DEPFILES'][role]].keys())
  self.assertIn(K['FIXTURE'],self.maps['native']['roster-tests.d'])
  self.assertNotIn(K['FIXTURE'],self.maps['native'][K['LIB']])
  self.assertEqual(self.maps['native'][K['LIB']],self.maps['fleet'][K['LIB']])

 def test_compiler_vectors_preserve_all_donor_tests_and_dependencies(self):
  env={k:'a'*64 for k in K['ENV_KEYS']}
  for role in K['ROLES']:
   rows=K['selectors'](role,self.overlay,self.donor['builds'][role])
   out=K['compiler'](role,self.donor['files'][role],'b'*40,self.mapping,rows,self.maps[role],env)
   ast.parse(out['build']);spec=json.loads(out['manifest'])
   old=json.loads(self.donor['files'][role]['sources.json'])
   self.assertEqual(spec['dependency_hashes'],old['dependency_hashes'])
   self.assertEqual([[v.replace(str(K['TREE']),str(K['OLD']['TREE'])) for v in cmd] for cmd in spec['commands']],old['commands'])
   self.assertTrue(env.items()<=spec['additional_env'].items())
   self.assertTrue(old.get('additional_env',{}).items()<=spec['additional_env'].items())
   for name in self.donor['builds'][role]['additional_exact_tests']:
    self.assertIn(name,out['build'].decode())
   for row in rows:self.assertIn(row['name'],out['build'].decode())
   self.assertEqual(len(rows)+len(self.donor['builds'][role]['additional_exact_tests']),K['COUNTS'][role][1])

 def test_foreign_source_or_deleted_donor_input_refused(self):
  bad=dict(self.mapping);path=next(p for p in self.donor['builds']['native']['source_hashes'] if p not in K['CHANGED'])
  bad[path]='0'*64
  with self.assertRaises(AssertionError):K['source_model'](self.donor,bad)
  missing=dict(self.mapping);del missing[path]
  with self.assertRaises(KeyError):K['source_model'](self.donor,missing)

 def test_environment_requires_genuine_complete_v7_input_contract(self):
  # This is rejection only: no source artifact or runtime receipt is emitted.
  with self.assertRaises((AssertionError,KeyError)):K['environment']({},read)
  role='native';rows=K['selectors'](role,self.overlay,self.donor['builds'][role])
  for env in ({},{k:'0'*64 for k in K['ENV_KEYS']}):
   with self.assertRaises(AssertionError):K['compiler'](role,self.donor['files'][role],'b'*40,self.mapping,rows,self.maps[role],env)

if __name__=='__main__':unittest.main()
