"""Bounded source metadata tests. No payload, credential, compiler or live-owner calls."""
import ast,copy,hashlib,json,runpy,struct,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/'bind_closure.py'));K=runpy.run_path(str(HERE/'prepare_kit.py'));C=runpy.run_path(str(HERE/'control_pair.py'))
P=B['bound'](B['CONTRACT']['plan'],False)
def load(r):return B['bound'](r,False)
def docs():return {k:load(r) for k,r in B['CONTRACT']['receipts'].items()}
def check(d):return B['validate'](B['CONTRACT']['receipts'],d,P,load(P['prior_prospect']))
class Source(unittest.TestCase):
 def test_real_closure_and_cold_bank(self):
  self.assertEqual(B['review'](),load(dict(path=str(B['OUTPUT']),sha256=K['ref'](B['OUTPUT'])['sha256'])))
 def test_all_ten_seam_fields_and_native_events_are_required(self):
  original=docs()
  for key in B['KEYS']:
   d=copy.deepcopy(original);d['terminal']['private_output']['terminal_checkpoint'][key]=None
   with self.assertRaises(AssertionError,msg=key):check(d)
  for n in range(4):
   for key in ('MESSAGE','_SYSTEMD_INVOCATION_ID','_SYSTEMD_UNIT','_BOOT_ID','_EXE','_UID'):
    d=copy.deepcopy(original);d['terminal']['private_output']['native_events'][n][key]='foreign'
    with self.assertRaises(AssertionError,msg=str((n,key))):check(d)
 def test_failed_v1_and_mixed_verifier_are_rejected(self):
  for document,key,value in [('terminal','schema','foundation-epoch230-99689371-retained-disk-terminal-v1'),('terminal','invocation_id','1d77cf51874f4131bfee8d78491abc84'),('full_poh','verifier_invocation','a'*32),('drain','guarded_producer_closed',False),('terminal','guard_drained',False),('full_poh','full_poh_verified',False),('completion','strict_overlap_verified',False)]:
   d=docs();d[document][key]=value
   with self.assertRaises(AssertionError):check(d)
 def test_strict_continuity_and_cursor_translation_rejected(self):
  for key in ('predecessor','predecessor_completion','predecessor_verified_drain','predecessor_full_poh','predecessor_archive','normalized_sha256','successor','raw_write_start','raw_write_end_exclusive'):
   d=docs();d['strict_overlap'][key]=None
   with self.assertRaises(AssertionError,msg=key):check(d)
  for key in P['next_strict_scope']:
   p=copy.deepcopy(P);p['next_strict_scope'][key]=None
   with self.assertRaises(AssertionError,msg=key):B['validate'](B['CONTRACT']['receipts'],docs(),p,load(P['prior_prospect']))
 def test_exact_raw_source_vs_cached_finalized_history(self):
  q=P['index'];raw=Path(q['path']).read_bytes();self.assertEqual(len(raw),432000*12);self.assertEqual(hashlib.sha256(raw).hexdigest(),q['sha256'])
  old=load(P['prior_packet']);slots=load(old['prefix_source'])['finalized_slots']+load(old['suffix_source'])['finalized_slots']
  for ref in [old['census'],P['census']]:
   census=load(ref)
   for row in census['pages']:
    a,b=load(row['request']),load(row['response']);self.assertEqual(a['id'],b['id']);self.assertEqual(a['method'],'getBlocks');self.assertEqual(a['params'],[row['first'],row['last'],{'commitment':'finalized'}]);self.assertNotIn('error',b);self.assertEqual(b['result'],sorted(set(b['result'])));slots.extend(b['result'])
  self.assertEqual(slots,sorted(set(slots)))
  for label,first,last in [('full',99665645,99698428),('overlap',99665645,99689371),('new',99689372,99698428)]:
   found=[];total=0;end=None
   for slot in range(first,last+1):
    offset,length=struct.unpack_from('<QI',raw,(slot-230*432000)*12)
    if length:
     self.assertLessEqual(offset+length,346845649691)
     if end is not None:self.assertEqual(offset,end)
     end=offset+length;total+=length;found.append(slot)
    else:self.assertEqual(offset,0)
   self.assertEqual(found,[s for s in slots if first<=s<=last]);self.assertEqual(P[label],dict(positions=last-first+1,blocks=len(found),skips=last-first+1-len(found),indexed_bytes=total))
 def test_compact_index_exact_bounded_metadata(self):
  r=P['input_bindings']['slot-to-cid'];p=Path(r['path']);a=p.lstat();self.assertEqual(a.st_size,15715981);self.assertEqual((a.st_uid,a.st_gid,a.st_mode&0o7777),(1000,1000,0o600));raw=p.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),r['sha256']);b=p.lstat();self.assertEqual((a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns),(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns))
  for k,v in dict(device=b.st_dev,inode=b.st_ino,size=b.st_size,mtime_ns=b.st_mtime_ns,ctime_ns=b.st_ctime_ns).items():self.assertEqual(r[k],v)
 def test_retained_payload_bindings_are_stat_only(self):
  for name in ('bootstrap','cid-to-offset-and-size','genesis'):
   r=P['input_bindings'][name];p=Path(r['path']);m=p.lstat();self.assertEqual(p.resolve(),p);self.assertEqual(m.st_nlink,1)
   for k,v in dict(device=m.st_dev,inode=m.st_ino,size=m.st_size,uid=m.st_uid,gid=m.st_gid,mode=m.st_mode&0o7777,mtime_ns=m.st_mtime_ns,ctime_ns=m.st_ctime_ns).items():self.assertEqual(r[k],v)
 def test_prior_lineage_and_endpoint_names(self):
  old=load(P['prior_prospect']);self.assertEqual(old['source_inputs'],P['prior_packet']);self.assertEqual(old['full'],P['overlap']);self.assertEqual((old['intermediate'],old['seam']),(P['earlier_intermediate'],P['intermediate']))
  names=Path(P['checkpoint_names']['path']).read_bytes();self.assertEqual(hashlib.sha256(names).hexdigest(),P['checkpoint_names']['sha256']);self.assertEqual(names.decode().splitlines()[:-1],Path(old['checkpoint_names']['path']).read_text().splitlines());self.assertEqual(len(names.decode().splitlines()),5)
  self.assertEqual(names.decode().splitlines()[-1],Path(P['target']['metadata']['name']).name)
  rows=load(P['listing']);self.assertIn(P['target'],rows);self.assertFalse(P['fresh_gcs_metadata']);self.assertEqual(P['new_snapshot_payload_bytes'],0)
 def test_finalized_edge_ancestry_and_target_identity(self):
  edges=load(P['census'])['edges']
  for slot in (99689371,99689372,99698428):
   row=edges[str(slot)];q,r=load(row['request']),load(row['response']);self.assertEqual(q['id'],r['id']);self.assertEqual(q['params'],[slot,{'commitment':'finalized','transactionDetails':'none','rewards':False,'maxSupportedTransactionVersion':0}]);self.assertEqual(q['method'],'getBlock')
   for k in ('blockhash','previousBlockhash','parentSlot','blockHeight','blockTime'):self.assertEqual(row[k],r['result'][k])
  self.assertEqual(edges['99689372']['parentSlot'],99689371);self.assertEqual(edges['99689372']['previousBlockhash'],P['seam']['last_blockhash']);self.assertEqual(edges['99698428']['blockhash'],'a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX')
  m=P['target']['metadata'];self.assertEqual((m['generation'],m['size'],m['crc32c'],m['md5Hash']),('1633495975401790','10527600514','ETvzAg==','6xRs04yk7ijQzXhBiMnbkQ=='))
class Qualification(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.files=K['render']('e'*40);cls.actor={'__name__':'offline_review'};exec(compile(cls.files['build.py'],'candidate-build','exec'),cls.actor);cls.recipe=json.loads(cls.files['recipe.json'])
 def test_original_compiler_vectors_preserved(self):
  old=K['load'](K['DONOR']/'recipe.json');r=self.recipe;self.assertEqual(r['rustc'],old['rustc']);self.assertEqual(r['dependencies'],old['dependencies']);self.assertEqual(len(r['commands']),4);self.assertEqual(self.actor['validate_recipe'](r),r['commands']);self.assertEqual(r['commands'][1]['required_selectors'],old['commands'][1]['required_selectors'])
  for phase in (0,2):
   def normalized(row,source,kit):return [x.replace(source,'SOURCE').replace(str(kit),'KIT') for x in row['argv']]
   self.assertEqual(normalized(r['commands'][phase],r['source']['path'],K['KIT']),normalized(old['commands'][phase],old['source']['path'],K['DONOR']))
 def test_mutated_compiler_vectors_rejected(self):
  for n in range(4):
   r=copy.deepcopy(self.recipe);r['commands'][n]['argv'][-1]='foreign'
   with self.assertRaises(AssertionError):self.actor['validate_recipe'](r)
 def test_native_tests_must_all_execute(self):
  lines='\n'.join('test '+s+' ... ok' for s in self.actor['SELECTORS'])+'\ntest result: ok. 6 passed; 0 failed; 0 ignored;'
  self.actor['validate_tests'](lines)
  with self.assertRaises(AssertionError):self.actor['validate_tests'](lines.replace('6 passed','5 passed'))
  with self.assertRaises(AssertionError):self.actor['validate_tests'](lines.replace(self.actor['SELECTORS'][0],'foreign'))
 def test_candidate_exact_fields_and_metadata_coverage(self):
  binding=load(self.recipe['closure_binding']);prior=load(P['prior_prospect']);census=load(P['census']);full=load(binding['receipts']['full_poh'])
  expected=self.actor['candidate_fields'](self.recipe['prospect'],P,self.recipe['closure_binding'],binding,prior,census,full)
  self.assertEqual(expected['required_checkpoint_chain'],P['checkpoint_chain']);self.assertEqual(expected['required_strict_scope'],P['next_strict_scope']);self.assertGreater(len(expected['source_refs']),150)
  for key in ('last_slot','seam','raw_write_translation','successor_full_poh_verified','required_strict_scope','required_checkpoint_chain'):
   changed=copy.deepcopy(expected);changed[key]=None
   with self.assertRaises(AssertionError):self.actor['validate_expected'](changed,expected)
 def test_rendered_admission_preserves_full_fit_and_cadence(self):
  text=self.files['admit.py'].decode()
  for value in ('CPUS={38,39}','MemoryMax=1G','MemorySwapMax=0','PrivateNetwork=yes','DURATION=120','controls.authenticate','project(basis)',"fitter['live']",'deadline_unix_seconds','LOCK_EX|fcntl.LOCK_NB'):self.assertIn(value,text)
  self.assertIs(json.loads(self.files['published-source.json'])['source_bytes_published'],False)
  for n,b in self.files.items():
   if n.endswith('.py'):ast.parse(b)
class Controls(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  pins=C['CONTRACT']['current']['references'];cls.refs,cls.docs=C['load_pair']('current',pins['native_release.json'],pins['fleet-accepted-build.json'])
 def test_actual_accepted_pair_and_all_selectors(self):
  result=C['validate_pair']('current',self.refs,self.docs);self.assertTrue(result['metadata_validated']);self.assertFalse(result['artifact_rehashed']);self.assertEqual(len(self.docs['native']['additional_exact_tests']),136);self.assertEqual(len(self.docs['fleet']['additional_exact_tests']),53)
 def test_mixed_pair_and_fabricated_drain_rejected(self):
  for name,key in [('release','source_revision'),('native','artifact'),('fleet','native_registry_test_prerequisite'),('registry','native_acceptance'),('native_drain','physically_drained'),('fleet_drain','pid1_success')]:
   d=copy.deepcopy(self.docs);d[name][key]=None
   with self.assertRaises((ValueError,KeyError,TypeError,AttributeError)):C['validate_pair']('current',self.refs,d)
 def test_missing_or_unexecuted_selector_rejected(self):
  for kind in ('native','fleet'):
   d=copy.deepcopy(self.docs);key=next(iter(d[kind]['additional_exact_tests']));d[kind]['additional_exact_tests'][key]='test result: ok. 0 passed; 0 failed; 1 ignored;'
   with self.assertRaises(ValueError):C['validate_pair']('current',self.refs,d)
if __name__=='__main__':unittest.main()
