"""Metadata-only recovery regressions; never open an image or execute a retained binary."""
import ast,copy,datetime,json,runpy,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;C=runpy.run_path(str(HERE/'common.py'))
class Recovery(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.origin=C['load_origin']()
 def validate_origin(self,o):return C['origin_fields'](o['failure'],o['diagnosis'],o['admission'],o['launch'],o['source'],o['recipe'])
 def test_actual_original_failure_and_private_probe_binding(self):
  self.validate_origin(self.origin)
  self.assertEqual(self.origin['source']['invocation'],C['OLD_IID'])
  self.assertEqual(self.origin['image']['allocated_bytes'],4731269120)
  self.assertEqual(self.origin['source']['features'],[])
 def test_old_failure_cannot_be_promoted_or_mixed(self):
  mutations=[('failure','invocation','1'*32),('failure','unit','foreign.service'),('failure','parent_qualified',True),('failure','compiled_release_and_test_passes_completed',False),('failure','replay_admitted',True),('source','features',['foreign']),('source','revision','0'*40),('source','target_custody',{}),('source','worker',{}),('diagnosis','exit_code',0),('diagnosis','image_unchanged',False),('diagnosis','exact_original_route_markers_passed',False)]
  for group,key,value in mutations:
   o=copy.deepcopy(self.origin);o[group][key]=value
   with self.subTest(group=group,key=key),self.assertRaises((AssertionError,KeyError)):self.validate_origin(o)
  o=copy.deepcopy(self.origin);o['failure']['systemd']['Result']='success'
  with self.assertRaises(AssertionError):self.validate_origin(o)
 def test_parent_and_harness_pins_are_actual_immutable_manifest_members(self):
  for kind,path,sha in [('release','target/release/jetstreamer-node',C['PARENT_SHA']),('test',C['HARNESS'],C['HARNESS_SHA'])]:
   rows=C['bound'](self.origin['refs'][kind+'_manifest']);matches=[f for r in rows for f in r['files'] if f['image_path']==path]
   self.assertEqual(matches,[{'image_path':path,'sha256':sha}])
  self.assertNotEqual(C['PARENT_SHA'],C['HARNESS_SHA'])
 def test_corrected_private_root_preserves_all_original_probe_args_and_markers(self):
  s=C['probe_specs'](self.origin['recipe']);self.assertEqual(len(s),4)
  a=s['actual_bounded_candidate'];self.assertEqual(a['argv'][1],'/tmp/epoch212-probe-private/run')
  self.assertNotIn('JETSTREAMER_ALLOW_CANDIDATE_RUNTIME',json.dumps(s))
  actual=self.origin['diagnosis'];self.assertEqual(actual['exit_code'],a['exit_code'])
  self.assertTrue(all(m in actual['stdout']+actual['stderr'] for m in a['markers']))
 def transcript(self):return dict(invocation='1'*32,argv=['--help'],executable_sha256=C['PARENT_SHA'],exit_code=0,stdout='marker',stderr='',timed_out=False)
 def test_transcript_gates_reject_foreign_iid_image_args_status_timeout_and_missing_marker(self):
  good=self.transcript();C['validate_transcript'](good,['--help'],'1'*32,C['PARENT_SHA'],0,['marker'])
  for k,v in [('invocation',C['OLD_IID']),('argv',['--version']),('executable_sha256','0'*64),('exit_code',1),('stdout',''),('timed_out',True)]:
   with self.subTest(k=k),self.assertRaises(AssertionError):C['validate_transcript'](good|{k:v},['--help'],'1'*32,C['PARENT_SHA'],0,['marker'])
 def capture_fixture(self,result=None,timeout=False):
  Q=runpy.run_path(str(HERE/'qualify.py'));fn=Q['captured'];g=fn.__globals__;old_run=subprocess.run
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);exe=p/'fixture';exe.write_bytes(b'synthetic executable bytes; never executed');g['C']=C|{'OUT':p}
   def fake(*args,**kwargs):
    if timeout:raise subprocess.TimeoutExpired(args[0],15,output=b'partial stdout',stderr=b'partial stderr')
    return result
   subprocess.run=fake
   try:row,r=fn(exe,['--help'],'saved','1'*32,{'PATH':'/usr/bin:/bin'},p)
   finally:subprocess.run=old_run
   self.assertEqual(json.loads(Path(r['path']).read_bytes()),row)
   return row
 def test_failing_probe_transcript_is_written_before_validation(self):
  r=subprocess.CompletedProcess([],7,stdout='unexpected stdout',stderr='exact failure')
  row=self.capture_fixture(r);self.assertEqual(row['stderr'],'exact failure');self.assertEqual(row['exit_code'],7)
  with self.assertRaises(AssertionError):C['validate_transcript'](row,['--help'],'1'*32,row['executable_sha256'],0,['marker'])
 def test_timeout_preserves_partial_stdout_stderr_before_rejection(self):
  row=self.capture_fixture(timeout=True);self.assertTrue(row['timed_out']);self.assertEqual(row['stdout'],'partial stdout');self.assertEqual(row['stderr'],'partial stderr')
 def qualification(self):
  return dict(schema='foundation-212-parent-artifact-requalification-result-v1',qualification_invocation='1'*32,original_compilation_invocation=C['OLD_IID'],original_compiler_result='exit-code',cargo_rerun=False,original_failure=C['FAILURE'],private_probe_diagnosis=C['DIAGNOSIS'],source=self.origin['refs']['source'],source_revision=self.origin['recipe']['commit'],admission={'path':'/synthetic','sha256':'a'*64},private_parent_mode=0o700,snapshot_intentionally_absent=True,worker_inaccessible=True,image_unchanged=True,original_metadata_unchanged=True,replay_admitted=False,publication_authorized=False,tests=dict.fromkeys(self.origin['recipe']['tests']),probes=dict.fromkeys(C['probe_specs'](self.origin['recipe'])))
 def test_new_qualification_is_separate_and_requires_every_test_probe(self):
  V=runpy.run_path(str(HERE/'verify-drain.py'));fn=V['validate_qualification'];q=self.qualification();fn(q,self.origin,q['admission'],'1'*32)
  for k,v in [('qualification_invocation',C['OLD_IID']),('original_compiler_result','success'),('cargo_rerun',True),('private_parent_mode',0o777),('worker_inaccessible',False),('tests',{}),('probes',{}),('replay_admitted',True)]:
   with self.subTest(k=k),self.assertRaises(AssertionError):fn(q|{k:v},self.origin,q['admission'],'1'*32)
 def test_new_invocation_and_old_stream_invocation_are_explicitly_distinct(self):
  s=(HERE/'verify-drain.py').read_text();self.assertIn("R['artifact_readback'](retained,reader,C['OLD_IID'])",s)
  self.assertIn("M['success'](C['UNIT'],iid",s);self.assertIn('original_compiler_success_claimed=False',s)
  self.assertIn('foundation-212-91642648-parent-artifact-requalified-drain-v1',s)
 def test_no_cargo_execution_or_old_unit_reset_and_readonly_image_contract(self):
  launch=(HERE/'launch.py').read_text();self.assertIn(':/work:ro,nosuid,nodev',launch);self.assertIn("{tc/'cargo'} {tc/'rustc'}",launch)
  for p in HERE.glob('*.py'):
   ast.parse(p.read_text(),str(p))
   if p.name!='test_requalification.py':self.assertNotIn("'reset-failed'",p.read_text())
  q=(HERE/'qualify.py').read_text();self.assertNotIn("['cargo'",q);self.assertNotIn('cargo build',q)
  self.assertIn("mask=masked_worker",q)
 def test_strict_combined120_plus180_window(self):
  deadline=datetime.datetime.fromisoformat('2026-12-11T01:38:31+00:00').timestamp()
  b=dict(maximum_seconds=120,verification_seconds=180,next_routine_not_before_utc='2026-12-11T01:38:31Z')
  C['check_window'](b,deadline-301)
  for now in (deadline-300,deadline-120,deadline):
   with self.assertRaises(AssertionError):C['check_window'](b,now)
 def test_original_receipt_snapshot_preserves_inodes_and_hashes(self):
  rows=C['original_snapshots'](self.origin);self.assertIn(C['FAILURE']['path'],rows)
  self.assertEqual(rows[C['FAILURE']['path']]['sha256'],C['FAILURE']['sha256']);self.assertGreater(len(rows),20)
 def test_masked_worker_requires_empty_mode000_and_kernel_eacces(self):
  import errno
  path='/exact/worker';row=dict(path=path,regular=True,bytes=0,permission_bits=0,read_bytes=0,exec_errno=errno.EACCES,identity_unchanged=True)
  self.assertTrue(C['masked_worker_contract'](row,path))
  for key,value in [('path','/foreign'),('regular',False),('bytes',1),('permission_bits',0o500),('read_bytes',1),('exec_errno',errno.ENOEXEC),('identity_unchanged',False)]:
   with self.subTest(key=key),self.assertRaises(AssertionError):C['masked_worker_contract'](row|{key:value},path)
if __name__=='__main__':unittest.main()
