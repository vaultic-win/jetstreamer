"""Offline startup contracts, namespace translation and guard-before-exec regressions."""
from pathlib import Path
from copy import deepcopy
import ast,json,runpy,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
CTL=runpy.run_path(str(HERE/'startup-controller.py'))
SUP=runpy.run_path(str(HERE/'fixture_support.py'))
P=runpy.run_path(str(HERE/'publication.py'))
T=runpy.run_path(str(HERE.parent/'epoch227_98265248_namespace_after253/test_metadata.py'))
ROOT=HERE.parents[2]


def input_fixture():
 scope,source,*_=T['negative']()
 source['guard_qualification']=C['L']['guard'](C['bound'])
 positive,evidence,expected,positive_scope,observed=T['eof']()
 p=C['N']['startup_inputs'](source,scope,evidence,C['pin'](C['C']['EOF']/'verified-drain.json','e'*64),positive)
 return p,source,scope,positive,observed,positive_scope


class Startup(unittest.TestCase):
 def setUp(self):
  self.worker=patch.dict(C['N']['P']['policy'].__globals__,WORKER_BYTES=T['SIZE'],WORKER_LEDGER=C['C']['WORKER_LEDGER'])
  self.worker.start();self.addCleanup(self.worker.stop)

 def test_namespace_requires_genuine_shape(self):
  args=input_fixture()
  self.assertEqual(C['namespace_fields'](*args),args[0])
  for key,value in [('guard_qualification_pending',True),('guarded_startup_pending',False),('resource_envelope_pending',False),
    ('strict_overlap_verified',True),('publication_authorized',True),('run_root',str(C['VISIBLE'])),('visible_root',str(C['ROOT']))]:
   bad=deepcopy(args);bad[0][key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):C['namespace_fields'](*bad)
  for path in [('fixture_drained',False),('stdin_bytes_sent',1),('initialize_request_sent',True),('worker_started',False)]:
   bad=deepcopy(args);bad[3][path[0]]=path[1]
   with self.subTest(key=path[0]),self.assertRaises(AssertionError):C['namespace_fields'](*bad)

 def test_backing_targets_never_write_original(self):
  original=T['negative']()[0]['bindings']
  shifted=[]
  for row in original:
   target=C['backing_target'](row['destination'])
   if Path(row['destination']).is_relative_to(C['VISIBLE']/'ledger'):
    self.assertTrue(target.is_relative_to(C['ROOT']/'ledger'));shifted.append(target)
   else:self.assertEqual(str(target),row['destination'])
  self.assertEqual(len(shifted),4)
  for target in [str(C['VISIBLE']),str(C['VISIBLE']/'output/file'),str(C['ROOT']/'ledger/x'),'/etc/passwd',str(C['VISIBLE']/'ledger/../output')]:
   with self.subTest(target=target),self.assertRaises(AssertionError):C['backing_target'](target)

 def test_mount_settings_and_guard_roots(self):
  settings=SUP['startup_settings']()
  self.assertIn(f'--property=BindPaths={C["ROOT"]}:{C["VISIBLE"]}:norbind',settings)
  self.assertIn('--property=PrivateMounts=yes',settings)
  self.assertIn('--property=ProtectHome=read-only',settings)
  self.assertIn(f'--property=ReadWritePaths={C["VISIBLE"]}',settings)
  self.assertIn(f'--property=NoExecPaths={C["VISIBLE"]}',settings)
  self.assertIn(f'--property=ExecPaths={C["VISIBLE"]}/scratch',settings)
  self.assertNotIn(f'--property=ReadWritePaths={C["ROOT"]}',settings)
  tmpfs,=[s for s in settings if s.startswith('--property=TemporaryFileSystem=')]
  self.assertIn('noswap',tmpfs);self.assertIn('exec',tmpfs)
  self.assertIn(str(C['VISIBLE'])+'/scratch',tmpfs)
  self.assertEqual(SUP['ROOT'],C['ROOT']);self.assertEqual(SUP['VISIBLE'],C['VISIBLE'])
  self.assertEqual(SUP['UNIT'],C['UNIT']);self.assertEqual(CTL['UNIT'],C['UNIT'])
  self.assertEqual(SUP['inert_command']()[-2],str(C['VISIBLE']))
  body=(HERE/'fixture_support.py').read_text()
  self.assertIn('visible = proc / "root" / VISIBLE.relative_to("/")',body)
  self.assertIn('backing = pin(ROOT)',body)

 def test_guard_release_lifecycle_is_preserved(self):
  old=runpy.run_path(str(HERE.parent/'epoch227_98265248_retained/fixture_support.py'))
  for name in ['allow_exit','successful_samples','preserve','guard_drained']:
   # Compare syntax, excluding formatting/location only. No live function runs.
   def tree(path):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef)}
   self.assertEqual(tree(HERE/'fixture_support.py')[name],tree(HERE.parent/'epoch227_98265248_retained/fixture_support.py')[name])
  text=(HERE/'startup-controller.py').read_text()
  self.assertLess(text.index('issuer.issue('),text.index('support["worker_sample"]'))
  self.assertLess(text.index('support["allow_exit"]'),text.index('child.wait(timeout=25)'))
  self.assertIn('--property=TimeoutStartSec=20',text)
  self.assertNotIn('--property=RuntimeMaxSec=20',text)
  self.assertIn('C["private_alias"](proc, layout)',text)
  self.assertIn("C['A']['replay'](alias['anchor'],alias['proof'])",text)
  self.assertIn("alias_ref==ops['ref'](FIXTURE/'private-alias.json')",text)

 def test_inert_fit_exact_envelope(self):
  m=C['M']
  self.assertEqual(m['CPUS'],{38,44});self.assertEqual(m['RAM'],2<<30)
  self.assertEqual(m['DISK'],{120:144<<20});self.assertEqual(m['DURATION'],120)
  self.assertEqual(CTL['PRODUCER_RAM']+CTL['GUARD_RAM']+CTL['CONTROLLER_RAM'],m['RAM'])
  self.assertEqual(CTL['HOME']+(128<<20),m['DISK'][120])
  self.assertEqual(CTL['FIXTURE_CPUS'],m['CPUS'])
  self.assertEqual(CTL['STARTUP_DEADLINE'],90);self.assertEqual(CTL['WINDOW'],210)
  self.assertEqual(m['NATIVE']['sha256'],'dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5')
  raw,b=P['admission'](ROOT)
  self.assertEqual(len(raw),8)
  self.assertIn(b'CPUS={38,44}',raw['reconcile.py'])
  for name in raw:
   if name!='reconcile.py':self.assertEqual(raw[name],(ROOT/b['SOURCE']/name).read_bytes())

 def test_profile_never_grants_replay(self):
  p,*_=input_fixture()
  source=C['C']['SOURCE'];prior=C['bound'](source['predecessor']);old=C['bound'](C['BUDGET']['basis_evidence']['previous_profile'])
  r=C['profile_draft'](p,prior,old,C['ACCEPTED'],C['GUARD'],prereq=C['pin'](C['PREREQ_PATH'],'a'*64))
  self.assertEqual(r['run_root'],str(C['ROOT']));self.assertEqual(r['visible_root'],str(C['VISIBLE']))
  self.assertEqual(r['guard'],C['GUARD']);self.assertEqual(r['guard_acceptance'],C['ACCEPTED'])
  for key in ['publication_authorized','production_authorized','launch_admitted','strict_overlap_verified','translation_authorized','bank_witness']:self.assertIs(r[key],False)
  self.assertTrue(r['resource_envelope_pending']);self.assertTrue(r['control_enrollment_pending'])
  self.assertEqual(r['tmpfs_bytes'],160<<30);self.assertEqual(r['producer_memory_bytes'],208<<30)
  self.assertEqual(r['required_strict_overlap']['positions'],40250)
  self.assertEqual(r['required_strict_overlap']['raw_write_versions'],dict(start=112109474228,end=112232703399))

 def test_runner_limits_one_new_route(self):
  old=(HERE.parent/'epoch227_98265248_retained/epoch227_checkpoint_startup.py').read_text()
  new=(HERE/'epoch227_checkpoint_startup.py').read_text()
  x='    if unit in retained_264_checkpoints:'
  prefix="""    if unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v2.service':
        assert plan['schema'] == 'foundation-epoch227-checkpoint-98265248-retained-startup-v2'
        home_bytes = (20 << 30) + (80 << 20)
        run_root = private / 'qualification-227-v1625-retained-98265248-v1'
    elif unit in retained_264_checkpoints:"""
  self.assertEqual(new,old.replace(x,prefix))
  old=(HERE.parent/'epoch227_98265248_retained/epoch227_split_startup.py').read_text()
  new=(HERE/'epoch227_split_startup.py').read_text()
  line="            'horizon-qualify-227-v1625-checkpoint-retained-98265248-v2.service',\n"
  self.assertEqual(new.replace(line,''),old)

 def test_all_sources_parse_and_publication_is_complete(self):
  for n in C['IMMUTABLE']:
   self.assertTrue((HERE/n).is_file())
   if n.endswith('.py'):ast.parse((HERE/n).read_bytes(),n)
  self.assertIn('publication.py',C['IMMUTABLE'])
  self.assertEqual(set(C['ADMISSION_FILES']),set(P['admission'](ROOT)[0]))
  text=(HERE/'prepare_startup.py').read_text()
  self.assertIn("C['namespace_recheck'](startup_sha)",text)
  self.assertIn("files['asset-bindings.json']",text)
  controller=(HERE/'startup-controller.py').read_text()
  self.assertIn("C['ADMISSION_FILES']",controller)
  self.assertIn('prerequisite-binding.json',controller)

if __name__=='__main__':unittest.main()
