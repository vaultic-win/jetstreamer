"""Offline source/metadata tests; no network, service, compiler or payload access."""
from pathlib import Path
import ast,copy,hashlib,json,re,runpy,unittest
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
S=runpy.run_path(str(HERE/'submit.py'))
SOURCE=(HERE/'publication253_staged_v3.rs').read_text()
OLD=(HERE.parent/'epoch253_delivery/submit.py').read_text()
OLD_RUST=R['git']('show',R['DONOR']+':tools/singleton211-launch/src/native262/foundation_roster/publication253.rs').decode()
def function(text,name):
 a=re.search(r'^(?:pub\(super\) )?fn '+name+r'\(',text,re.M);assert a,name
 b=re.search(r'\n(?:fn |pub\(super\) fn |const |#\[cfg)',text[a.start()+1:])
 return text[a.start():a.start()+1+b.start()] if b else text[a.start():]
class Source(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.values,cls.overlay=R['render']()
 def test_exact_donor_and_one_new_leaf_with_only_one_changed_canonical(self):
  self.assertEqual(len(self.values),19)
  changed=[n for n in self.values if n!=R['SOURCE'] and self.values[n]!=R['git']('show',R['DONOR']+':'+n).decode()]
  self.assertEqual(changed,[R['MODULE']])
  donor=json.loads((HERE/'donor-overlay.json').read_text())
  self.assertEqual(len(donor['aliases']),18)
  for name,alias,digest,canonical in donor['aliases']:
   self.assertEqual(hashlib.sha256(R['git']('show',R['DONOR']+':'+name)).hexdigest(),digest)
   self.assertEqual(hashlib.sha256(R['git']('show',R['BASE']+':'+alias)).hexdigest(),digest)
   self.assertEqual(hashlib.sha256(R['git']('show',R['BASE']+':'+name)).hexdigest(),canonical)
  self.assertTrue(self.overlay['original_collector_unchanged']);self.assertFalse(self.overlay['compiled'])
 def test_all_roster_lifecycle_hooks_use_the_separate_owner(self):
  text=self.values[R['MODULE']]
  for item in ('mod publication253_staged_v3;','publication253_staged_v3::active(n)',
    '(publication253_staged_v3::UNIT, active_publication_253_staged.as_ref())',
    'publication253_staged_v3::reconcile_fleet(n,','publication253_staged_v3::EXCLUSIVE',
    'publication253_staged_v3::EVIDENCE','publication253_staged_v3::action(&root)',
    'publication253_staged_v3::run(&root, args.collect())'):
   self.assertEqual(text.count(item),1,item)
  self.assertLess(text.index('publication253_staged_v3::reconcile_fleet'),text.index('publication253::reconcile_fleet'))
  self.assertIn('active_publication_253.is_none() && active_publication_256.is_none()',text)
 def test_transport_is_identical_and_no_create_or_abort_route_survives(self):
  for name in ('root_peer','handshake','timed_accept','process_image','receive','sender','service_identity','login'):
   self.assertEqual(function(SOURCE,name),function(OLD_RUST,name),name)
  for forbidden in ('fn probe_', 'fn write_permission(', 'fn permission_binding(', 'CreateMultipartUpload',
    'delivery271::AUTH','--setenv=HORIZON','EnvironmentFile=','/environ','std::env::vars(',
    'std::env::set_var','fn prior_intent('):self.assertNotIn(forbidden,SOURCE)
  action=function(SOURCE,'action');self.assertNotIn('CLEAN',action)
  for name in S['KEYS']:self.assertEqual(SOURCE.count(name),1)
 def test_only_the_exact_staged_sync_vector_can_be_constructed(self):
  argv=function(SOURCE,'argv')
  for text in ('"sync"','"253-253"','"--staged-archive-etag"','STAGED_ETAG','"--staged-archive-bytes"','"186952238666"'):
   self.assertIn(text,argv)
  for bad in ('--overwrite-existing','--delete-local','--repair-orphaned-archive','--recover-staged'):
   self.assertNotIn(bad,argv)
  self.assertIn('STAGED_ETAG: &str = "e439746f29cb2295c409c8cf32761e2d-2786"',SOURCE)
  self.assertIn('STAGED_BYTES: u64 = 186_952_238_666',SOURCE)
 def test_existing_scratch_is_preserved_and_readback_is_not_credited_early(self):
  self.assertNotIn('empty(SCRATCH)',SOURCE)
  self.assertIn('{OUTPUT}/{SIDECAR} {PRIOR_SCRATCH}',SOURCE)
  for field in ('"remote_sha256_readback"','"full_exit_code"','"full_invocation"','"local_playback"',
     'check_playback(playback, public)?','prior["local_playback"]["report"]["report"]==playback["report"]["report"]'):
   self.assertIn(field,SOURCE)
  self.assertIn('p.get("retained_staged_readback_verified").is_none()',SOURCE)
  self.assertIn('"previous_delivery_completed":false',SOURCE)
 def test_selectors_cover_genuine_production_functions_and_actual_metadata(self):
  rows=json.loads((HERE/'selectors.json').read_text());names=re.findall(r'#\[test\]\s*(?:#\[ignore[^\n]*\]\s*)?fn (\w+)\(',SOURCE)
  self.assertEqual(len(rows),18)
  self.assertEqual([r['selector'].split('::')[-1] for r in rows],names)
  self.assertEqual([r['selector'].split('::')[-1] for r in rows if r['ignored']],['retained_history_matches_actual_sealed_metadata'])
  for name in ('history_fields','staged','verify_remote','check_playback','check_argv'):
   self.assertGreaterEqual(SOURCE.count(name+'('),2)
 def test_private_operator_has_no_abort_or_secret_bearing_arguments(self):
  fake=dict(zip(S['KEYS'],['https://'+'1'*32+'.r2.cloudflarestorage.com','synthetic-key','synthetic-secret']))
  fake['SSH_AUTH_SOCK']='/run/user/1000/agent';seen=[]
  def inert(*a,**kw):seen.append((a,kw));return SimpleNamespace(returncode=8)
  self.assertEqual(S['send'](['launch','a'*64,'b'*64,'c'*64],fake,inert),8)
  (cmd,),opts=seen[0];self.assertEqual(set(opts['env']),{'PATH','SSH_AUTH_SOCK'})
  for key in S['KEYS']:self.assertNotIn(fake[key],str(cmd)+str(opts['env']))
  self.assertEqual(set(S['OPERATIONS']),{'launch'})
  for op in ('abort-own','create','launch-extra'):
   with self.assertRaises(KeyError):S['command'](op,'a'*64,'b'*64,'c'*64)
  a,b=ast.parse(OLD),ast.parse((HERE/'submit.py').read_text())
  funcs=lambda tree:{n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
  for name in ('encode','send'):self.assertEqual(funcs(a)[name],funcs(b)[name])
 def test_synthetic_channel_is_bound_before_credentials_and_reopened(self):
  dispatch=function(SOURCE,'dispatch');booking=function(SOURCE,'booked')
  self.assertLess(dispatch.index('let synthetic=fixture(n)?'),dispatch.index('let target=inventory(n,frame)?'))
  self.assertIn('"synthetic_channel":synthetic',dispatch)
  self.assertIn('census.path.with_file_name("synthetic.json")',booking)
  self.assertIn('synthetic_fields(&synthetic.sealed()?)?',booking)
 def test_actual_donor_depfiles_gain_only_the_real_new_leaf(self):
  for role,total,tests in [('native',353,238),('fleet',723,75)]:
   base=Path('/var/lib/jetstreamer')/('horizon264-114156709-membership-controls-dec13-v3-'+role)
   doc=json.loads((base/'accepted-build.json').read_bytes())
   self.assertEqual(doc['source_revision'],R['DONOR']);self.assertEqual(len(doc['source_hashes']),total)
   self.assertEqual(len(doc['additional_exact_tests']),tests)
   self.assertEqual(doc['source_hashes'][R['MODULE']],hashlib.sha256(R['git']('show',R['DONOR']+':'+R['MODULE'])).hexdigest())
   union={}
   for name,old in doc['per_depfile_source_hashes'].items():
    new=dict(old)
    if R['MODULE'] in new:
     new[R['MODULE']]=hashlib.sha256(self.values[R['MODULE']].encode()).hexdigest()
     new[R['SOURCE']]=hashlib.sha256(self.values[R['SOURCE']].encode()).hexdigest()
    union.update(new)
   self.assertEqual(len(union),total+1)
   self.assertEqual({k for k in doc['source_hashes'] if union[k]!=doc['source_hashes'][k]},{R['MODULE']})
 def test_incident_original_and_sealed_copy_use_the_same_live_and_test_reader(self):
  doc=function(SOURCE,'history_document')
  self.assertIn('if name!="incident" { return reference.sealed(); }',doc)
  self.assertIn('incident_paths(reference,&deployed)?',doc)
  self.assertIn('reference.bytes(true)?',doc)
  self.assertIn('deployed.sealed()?',doc)
  self.assertIn('original==deployed.bytes(true)?',doc)
  self.assertIn('history_document(name,&binding(reference)?)?',function(SOURCE,'retained_history'))
  self.assertIn('history_document(name,&binding(r).unwrap()).unwrap()',SOURCE)
  self.assertIn('/var/lib/jetstreamer/horizon253-staged-incident-dec13-v1/incident.json',SOURCE)
  self.assertIn('"sealed_incident":Bound::new(DEPLOYED_INCIDENT,INCIDENT_SHA)',SOURCE)
  original='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/incident-063016-v1034-dec13-v1/incident.json'
  self.assertIn(original,SOURCE)
  self.assertNotIn('binding(r).unwrap().sealed().unwrap()',SOURCE)
 def test_v2_source_remains_inert_and_unchanged(self):
  for name in ('tools/singleton211-launch/src/native262/foundation_roster_publication253_staged_v2.rs',
   'tools/singleton211-launch/src/native262/foundation_roster/publication253_staged_v2.rs'):
   self.assertEqual(R['git']('show',R['BASE']+':'+name),(R['REPO']/name).read_bytes())
  self.assertNotIn('mod publication253_staged_v2;',self.values[R['MODULE']])
  self.assertIn('mod publication253_staged_v3;',self.values[R['MODULE']])
if __name__=='__main__':unittest.main(verbosity=2)
