"""Offline startup identity, mount and retained release-lifecycle checks."""
from pathlib import Path
import ast,runpy,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
C=runpy.run_path(str(HERE/'contract.py'));F=runpy.run_path(str(HERE/'fixture_support.py'))
OLD=HERE.with_name('epoch227_98265248_startup_v3_after212')
class Tests(unittest.TestCase):
 def test_mount_flags_and_identity(self):
  settings=F['startup_settings']()
  for value in ['--property=PrivateMounts=yes','--property=MountFlags=private','--property=NoNewPrivileges=yes','--property=User=0','--property=Group=0']:
   self.assertIn(value,settings)
  self.assertIn('--property=BindPaths='+str(C['ROOT'])+':'+str(C['VISIBLE'])+':norbind',settings)
  self.assertIn('--property=ReadWritePaths='+str(C['VISIBLE']),settings)
  self.assertEqual(C['ROOT'].name,'qualification-227-v1625-retained-98265248-v7')
  self.assertEqual(C['VISIBLE'].name,'qualification-227-v1625-retained-98265248-v1')
  self.assertIn('retained-98265248-v7.service',C['UNIT'])
  self.assertIn('guard-v7',F['GUARD'])
 def test_exact_no_copy_inputs(self):
  for path in ['ledger/genesis.tar.bz2','ledger/compact-indexes/227/file']:
   self.assertEqual(C['backing_target'](C['VISIBLE']/path),C['ROOT']/path)
  for key in ('checkpoint_names','predecessor_segment'):
   path=C['C']['TEMPLATE'][key]['path'];self.assertEqual(C['backing_target'](path),Path(path))
  for path in [C['VISIBLE'],C['VISIBLE']/'ledger/../../other',C['VISIBLE']/'output/x','/tmp/other']:
   with self.subTest(path=path),self.assertRaises(AssertionError):C['backing_target'](path)
 def test_original_release_protocol_unchanged(self):
  old=(HERE.with_name('epoch227_98265248_startup_v5b_aftereof5_post264failure')/'epoch227_split_startup.py').read_text();new=(HERE/'epoch227_split_startup.py').read_text()
  extra="            'horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service',\n"
  self.assertEqual(new.replace(extra,''),old)
  old=(HERE.with_name('epoch227_98265248_startup_v5b_aftereof5_post264failure')/'epoch227_checkpoint_startup.py').read_text();new=(HERE/'epoch227_checkpoint_startup.py').read_text()
  a=new.index("    if unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service':");b=new.index("    elif unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v5.service':",a)
  self.assertEqual(new[:a]+new[b:].replace('    elif unit ==','    if unit ==',1),old)
  def funcs(p):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(p.read_bytes()).body if isinstance(n,ast.FunctionDef)}
  before=funcs(OLD/'fixture_support.py');after=funcs(HERE/'fixture_support.py')
  for name in ('inert_command','allow_exit','successful_samples','worker_sample','guard_drained'):
   self.assertEqual(before[name],after[name],name)
 def test_budget_and_joined_sources(self):
  m=C['M'];self.assertEqual(m['CPUS'],{38,44});self.assertEqual(m['RAM'],2<<30);self.assertEqual(m['DISK'],{120:144<<20})
  self.assertEqual(F['SCRATCH'],160<<30)
  self.assertEqual(len(C['ADMISSION_FILES']),22)
  pub=runpy.run_path(str(HERE/'publication.py'));files,_=pub['admission'](ROOT)
  self.assertEqual(set(files),set(C['ADMISSION_FILES']))
  self.assertEqual(files['joint.py'],(HERE.with_name('epoch227_98265248_namespace_v4_after212')/'joint.py').read_bytes())
  for p in HERE.glob('*.py'):ast.parse(p.read_bytes(),str(p))
 def test_canonical_metadata_and_alias_before_guard_release(self):
  controller=(HERE/'startup-controller.py').read_text()
  self.assertLess(controller.index('observed_mounts(proc, layout["inputs"])'),controller.index('released = issuer.issue('))
  self.assertLess(controller.index('alias_proof = C["private_alias"]'),controller.index('released = issuer.issue('))
  self.assertIn("BindReadOnlyPaths={row['source']}:{row['target']}",controller)
  self.assertIn("NoExecPaths={row['target']}",controller)
  self.assertIn('"--property=TimeoutStartSec=20"',controller)
if __name__=='__main__':unittest.main()
