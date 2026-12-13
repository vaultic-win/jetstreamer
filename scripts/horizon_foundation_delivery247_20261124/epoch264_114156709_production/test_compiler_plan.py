"""Read-only recipe rehearsal against the actual accepted E227 compiler metadata."""
from pathlib import Path
import ast,runpy,unittest
HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/'compiler_plan.py'));R=K['R'];X=K['X']
class Compiler(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.files,cls.review=R['render']()
 def test_each_exact_donor_recipe_retains_commands_dependencies_and_tests(self):
  for role in K['ROLES']:
   donor,old=K['donor_metadata'](role);spec=old['sources.json'];field='source_paths' if role=='collector' else 'sources'
   mapping=spec[field].copy()
   for p,b in self.files.items():mapping[p]=X['sha'](b)
   for p,v in self.review['paths'].items():mapping[p]=v['compiled_sha256']
   source,new=K['build'](role,old['build.py'],spec,'1'*40,mapping,donor,self.files,self.review)
   ast.parse(source);self.assertEqual(new['dependency_hashes'],spec['dependency_hashes'])
   self.assertEqual(new['commands'],[[s.replace(K['OLD_TREE'],K['TREE']) for s in cmd] for cmd in spec['commands']])
   self.assertEqual(new.get('additional_env'),spec.get('additional_env'))
   for name in donor['additional_exact_tests']:self.assertIn(name,source.decode())
   for row in K['tests'](role,self.review):self.assertIn(row['name'],source.decode())
   admitted=K['admission'](role,old['admit.py'],self.files[X['P']+'account_controller.py'])
   ast.parse(admitted)
   self.assertIn(b"configuration['after227_controls']",admitted)
   self.assertIn(K['RELEASE']['sha256'].encode(),admitted)
   self.assertNotIn(b"assert not basis['checkpoint_227_controllers']",admitted)
   self.assertIn(b"check_fitted(basis,fit,now,CPUS,RAM,DISK)",admitted)
   self.assertIn(b"time_window(observer,now,DURATION)",admitted)
 def test_foreign_revision_and_changed_descriptor_rejected(self):
  donor,old=K['donor_metadata']('native');spec=old['sources.json'];spec=dict(spec,source_revision='0'*40)
  with self.assertRaises(AssertionError):K['build']('native',old['build.py'],spec,'1'*40,spec['sources'],donor,self.files,self.review)
if __name__=='__main__':unittest.main(verbosity=2)
