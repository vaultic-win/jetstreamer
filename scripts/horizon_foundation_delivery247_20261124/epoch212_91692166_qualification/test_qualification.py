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
 s.update(schema='foundation-212-91692166-source-qualification-inputs-v1',cohort='v4',mode='compile',ram_bytes=1<<30,report=C['V1031'])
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
 def test_complete_recipe_vectors_are_scoped_and_have_eight_tests(self):
  s=actual();request=dict(path='/synthetic-test-only/request.json',sha256='a'*64)
  fn=P['source_recipe'];env=fn.__globals__['H'];original=env['bound'];env['bound']=lambda r:dict(schema='foundation-212-91692166-static-request-v1') if r==request else original(r)
  try:r=fn(HERE.parents[2],'compile',request=request)
  finally:env['bound']=original
  self.assertEqual(r['commands'][1]['required_passed'],8)
  self.assertEqual(r['commands'][-1]['argv'][1:4],['prepare',request['path'],request['sha256']])
  for item in r['commands']:
   self.assertNotIn('epoch264_114156709_retained_v3_source.rs',' '.join(item['argv']))
 def test_tests_require_each_actual_selector(self):
  build=runpy.run_path(str(HERE/'build.py'));f=build['validate_tests'];names=['tests::a','tests::b']
  out='test tests::a ... ok\ntest tests::b ... ok\ntest result: ok. 2 passed; 0 failed; 0 ignored;'
  f(out,names)
  for bad in [out.replace('tests::b','tests::foreign'),out+'\ntest tests::a ... ok',out.replace('2 passed','1 passed')]:
   with self.assertRaises(AssertionError):f(bad,names)
 def test_static_and_closed_packet_preserve_exact_position_and_raw_bounds(self):
  validate=runpy.run_path(str(HERE/'build.py'))['validate_packet']
  v=dict(schema='foundation-212-91692166-static-source-v1',epoch=212,bootstrap_slot=91635541,full_positions=56625,
   full_blocks=49300,full_skips=7325,new_positions=7009,new_blocks=6000,new_skips=1009,
   publication_authorized=False,replay_admitted=False,successor_full_poh_verified=False,successor_strict_overlap_verified=False,
   source_bounds=[91635542,91692166],new_bounds=[91685158,91692166],held_input_identities_rechecked=True,
   original_index_full_presence_verified=True,original_suffix_sections_verified=True,predecessor_independent_closed=False)
  validate(v,'compile')
  c=dict(v,schema='foundation-212-91692166-retained-source-candidate-v1',first_slot=91635542,last_slot=91692166,
   future_strict_positions=49616,future_strict_blocks=43300,future_strict_skips=6316,
   future_strict_raw_range=dict(start=92024232604,end_exclusive=92134885252),predecessor_full_poh_verified=True,
   predecessor_strict_overlap_verified=True,predecessor_pid1_and_physical_closure_verified=True,
   strict_all_record_fields_required=True,raw_write_translation=False)
  validate(c,'close')
  for mode,packet in [('compile',v),('close',c)]:
   for key in ['epoch','bootstrap_slot','full_positions','new_positions','full_blocks','new_blocks','new_skips']:
    bad=copy.deepcopy(packet);bad[key]+=1
    with self.assertRaises(AssertionError):validate(bad,mode)
  for key in ['future_strict_positions','future_strict_blocks','future_strict_skips']:
   bad=copy.deepcopy(c);bad[key]-=1
   with self.assertRaises(AssertionError):validate(bad,'close')
  bad=copy.deepcopy(c);bad['future_strict_raw_range']['start']+=1
  with self.assertRaises(AssertionError):validate(bad,'close')
 def test_source_and_recipe_identities_match(self):
  tree=HERE.parents[2];self.assertEqual(H['sha'](tree/C['SOURCE']),C['SOURCE_SHA'])
  self.assertEqual(H['sha'](HERE/'recipe.json'),P['RECIPE_SHA'])

if __name__=='__main__':unittest.main(verbosity=2)
