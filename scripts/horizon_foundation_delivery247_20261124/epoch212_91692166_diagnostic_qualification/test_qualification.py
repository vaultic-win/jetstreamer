"""Offline only: genuine old-control metadata plus explicitly synthetic adoption views."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'common.py'));C=H['C']
P=runpy.run_path(str(HERE/'prepare.py'))

def ref(path):
 b=Path(path).read_bytes();return dict(path=str(path),sha256=hashlib.sha256(b).hexdigest())
def actual():
 s=H['bound'](ref(C['V']/'horizon264-114156709-retained-v3-source-close-dec13-v1/sources.json'))
 s.update(schema='foundation-212-91692166-diagnostic-qualification-inputs-v1',cohort='v4',mode='compile',ram_bytes=1<<30,report=C['V1031'])
 s['operator_hashes']={n:H['sha'](HERE/n) for n in P['FILES']}
 return s

def future():
 s=actual();s.update(cohort='e229',native_release=C['RELEASE229'])
 doc=H['bound'](C['V1031']);cfg=H['bound'](doc['configuration']);fleet=H['bound'](doc['fleet']);obs=H['bound'](doc['observer'])
 kit=lambda r:C['V']/(C['STEM229']+r)
 review=dict(build=C['E229'],restored=C['RESTORED229'],builds=C['BUILDS229'],release=C['RELEASE229'],
  drains={r:ref(kit(r)/'verified-drain.json') for r in C['ROLES']},closed={},retained={})
 closed={}
 for e,last,version in [('264','114149276','v3'),('266','115167580','v1')]:
  base=C['V']/f'horizon{e}-{last}-retained-private-verification-{version}'
  closed[e]=ref(base/'verified-drain.json');review['closed'][e]=dict(drain=closed[e],completion=ref(base/'completion.json'))
 base=C['V']/'horizon212-91685157-retained-private-verification-v1';retained={'212':ref(base/'launch.json')}
 review['retained']['212']=dict(launch=retained['212'],poh=ref(base/'poh-completion.json'))
 packet=dict(builds=C['BUILDS229'],registrations={},review=review,activation=dict(builds=C['BUILDS229'],registrations={},dispatches={},closed=closed,retained=retained))
 cfg['after229_dispatches']=packet
 for k in C['ROLES']:cfg[k+'_acceptance']=C['BUILDS229'][k]
 doc['controls']=C['BUILDS229']
 # These are intentionally in-memory future values, not production receipts.
 def synthetic(path):return dict(path=str(path),sha256='f'*64)
 base=Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1032')
 s['report']=synthetic(base/'completion.json');doc['configuration']=synthetic(base/'reporting-config.json');doc['fleet']=synthetic(base/'fleet.json')
 doc['observer']=synthetic(base.parent/'horizon-resume-observer-20261120-v1032.json')
 fleet.update(observer_receipt=doc['observer']['path'],observer_sha256=doc['observer']['sha256'])
 docs={s['report']['path']:doc,doc['configuration']['path']:cfg,doc['fleet']['path']:fleet,doc['observer']['path']:obs}
 def read(r):return copy.deepcopy(docs[r['path']]) if r['path'] in docs else H['bound'](r)
 return s,docs,read

class Qualification(unittest.TestCase):
 def test_actual_v1031_v4_width_and_supplemental_proof(self):
  p=H['gate'](actual(),False);self.assertEqual(p['selected_cohort'],'v4');self.assertEqual(p['registration']['invocation_id'],'14166ff3fae64a5ebde694fc14d613bf')
 def test_supplemental_drift_is_rejected(self):
  s=actual();report=H['bound'](s['report']);report['supplemental_fleet_reconciliation']['sha256']='0'*64
  def read(r):return report if r==s['report'] else H['bound'](r)
  with self.assertRaises(AssertionError):C['cohort'](s,read)
 def test_explicit_cohort_and_native_release_cannot_drift(self):
  for key,val in [('cohort','latest'),('cohort','e229'),('native_release',C['RELEASE229']),('ram_bytes',2<<30),('duration_seconds',240),('persistent_bytes',0)]:
   s=actual();s[key]=val
   with self.assertRaises(AssertionError):C['cohort'](s,H['bound'])
 def test_future_e229_with_genuine_builds_and_retained_verifier(self):
  s,docs,read=future();p=C['cohort'](s,read);self.assertEqual(p['builds'],C['BUILDS229']);self.assertEqual(p['native_release']['source_revision'],C['E229'])
 def test_future_missing_drain_or_retained_poh_is_rejected(self):
  for name in ['closed','retained']:
   s,docs,read=future();cfg=docs[docs[s['report']['path']]['configuration']['path']]
   key='264' if name=='closed' else '212';cfg['after229_dispatches']['review'][name][key]={}
   with self.assertRaises((AssertionError,KeyError)):C['cohort'](s,read)
 def test_future_wrong_generation_and_implicit_e227_are_rejected(self):
  for change in ['build','restored','e227']:
   s,docs,read=future();cfg=docs[docs[s['report']['path']]['configuration']['path']]
   if change=='e227':cfg['after227_controls']={}
   else:cfg['after229_dispatches']['review'][change]='0'*40
   with self.assertRaises(AssertionError):C['cohort'](s,read)
 def test_inert_render_binds_every_operator_and_sealer(self):
  s=actual();values,review=P['render'](s,Path('/source-only-uncreated-stage'),H['bound'])
  self.assertFalse(review['compiler_started']);self.assertFalse(review['replay_admitted'])
  for name,data in values.items():
   if name.endswith('.py'):ast.parse(data,filename=name)
  plan=json.loads(values['deployment-plan.json']);self.assertEqual(len(plan['members']),len(P['FILES'])+1)
  self.assertIn('v4_contract.py',s['operator_hashes'])
 def test_complete_recipe_vectors_are_scoped_and_have_ten_tests(self):
  s=actual();request=C['REQUEST']
  fn=P['source_recipe'];env=fn.__globals__['H'];original=env['bound'];env['bound']=lambda r:dict(schema='foundation-212-91692166-static-request-v1') if r==request else original(r)
  try:r=fn(HERE.parents[2],'compile',request=request)
  finally:env['bound']=original
  self.assertEqual(r['commands'][1]['required_passed'],10)
  self.assertEqual(r['commands'][-1]['argv'][1:4],['diagnose',request['path'],request['sha256']])
  for item in r['commands']:
   self.assertNotIn('epoch212_91692166_retained_source.rs',' '.join(item['argv']))
 def test_tests_require_each_actual_selector(self):
  build=runpy.run_path(str(HERE/'build.py'));f=build['validate_tests'];names=['tests::a','tests::b']
  out='test tests::a ... ok\ntest tests::b ... ok\ntest result: ok. 2 passed; 0 failed; 0 ignored;'
  f(out,names)
  for bad in [out.replace('tests::b','tests::foreign'),out+'\ntest tests::a ... ok',out.replace('2 passed','1 passed')]:
   with self.assertRaises(AssertionError):f(bad,names)
 def test_diagnostic_packet_cannot_be_promoted_to_source_or_replay(self):
  validate=runpy.run_path(str(HERE/'build.py'))['validate_packet']
  candidate=dict(query_slot=91690000,classification='unclassified',candidate_absent_from_finalized_census=True,raw_payload_read=False,
   slot_index_trace=dict(query_slot=91690000,matched=dict(cid_hex='abcd')),cid_index_trace=dict(query_cid_hex='abcd',section=dict(length=1)),same_cid_query_keys_in_full_epoch=[dict(query_slot=91690000)])
  v=dict(schema='foundation-212-91692166-compact-candidates-diagnostic-v1',epoch=212,range=[91635542,91692166],full_positions=56625,
   finalized_blocks=49400,finalized_skips=7225,new_positions=7009,new_finalized_blocks=6100,new_finalized_skips=909,
   request=C['REQUEST'],failure=C['FAILURE'],source_accepted=False,correction_authorized=False,replay_admitted=False,publication_authorized=False,payload_read=False,whole_cid_index_hashed=False,
   classification='unclassified-compact-only-candidates',complete_candidate_set=True,collision_search_range=[212*432000,213*432000-1],collision_search_positions=432000,
   existing_exclusions=[91638123,91647491,91659980],all_compact_only_slots=[91638123,91647491,91659980,91690000],new_compact_only_slots=[91690000],candidate_count=1,candidates=[candidate])
  validate(v,'compile')
  for key in ['source_accepted','correction_authorized','replay_admitted','publication_authorized','payload_read','whole_cid_index_hashed']:
   bad=copy.deepcopy(v);bad[key]=True
   with self.assertRaises(AssertionError):validate(bad,'compile')
  for key in ['finalized_blocks','finalized_skips','new_finalized_blocks','candidate_count']:
   bad=copy.deepcopy(v);bad[key]+=1
   with self.assertRaises(AssertionError):validate(bad,'compile')
  bad=copy.deepcopy(v);bad['candidates'][0]['classification']='skipped'
  with self.assertRaises(AssertionError):validate(bad,'compile')
 def test_genuine_failed_v1_is_required_and_not_relabelled_success(self):
  C['failed_generation'](H['bound'])
  for key,value in [('source_accepted',True),('physically_drained',False),('invocation_id','0'*32),('failure','other failure')]:
   def read(r):
    value_doc=H['bound'](r)
    if r==C['FAILURE']:value_doc[key]=value
    return value_doc
   with self.assertRaises(AssertionError):C['failed_generation'](read)
 def test_original_source_and_qualifier_are_preserved(self):
  tree=HERE.parents[2];old=tree/'tools/horizon257-source-profile/src/bin/epoch212_91692166_retained_source.rs'
  self.assertEqual(H['sha'](old),'ae5d9678369e886786268b3897fb2985b5526fe246b835da7c36b2341cc8449a')
  self.assertIn('ensure!(excluded==[91638123,91647491,91659980]',old.read_text())
 def test_source_and_recipe_identities_match(self):
  tree=HERE.parents[2];self.assertEqual(H['sha'](tree/C['SOURCE']),C['SOURCE_SHA'])
  self.assertEqual(H['sha'](HERE/'recipe.json'),P['RECIPE_SHA'])

if __name__=='__main__':unittest.main(verbosity=2)
