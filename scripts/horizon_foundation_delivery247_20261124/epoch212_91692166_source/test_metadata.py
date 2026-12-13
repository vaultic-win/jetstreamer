"""Offline synthetic metadata tests; never claim a real new capture."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'review_capture.py'));C=R['C'];K=runpy.run_path(str(HERE/'capture_headers.py'))
def fixture():
 docs={}
 def put(name,obj):
  path=str(C['CAPTURE']/name);docs[path]=obj;return dict(path=path,sha256=hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest())
 objects={}
 for role,row in C['OBJECTS'].items():
  obj=dict(storage_url=C['uri'](role),bucket='mainnet-beta-ledger-us-ny5',name='91583512/hourly/'+row['name'],generation=row['generation'],size=str(row['size']),crc32c_hash=row['crc32c'],md5_hash=row['md5'])
  objects[role]=dict(target=C['uri'](role),metadata=put(role+'.gcs-metadata.json',obj),identity=C['object_identity'](role,obj),authenticated=True,payload_bytes_read=0)
 slots=[s for s in range(C['PREV']+1,C['LAST']+1) if s%7 or s in (C['PREV']+1,C['LAST'])]
 def pair(q,result):return dict(request=put(q['id']+'.request.json',q),response=put(q['id']+'.response.json',dict(jsonrpc='2.0',id=q['id'],result=result)))
 pages=[pair(q,[s for s in slots if q['params'][0]<=s<=q['params'][1]]) for q in C['pages']()]
 edges={str(C['PREV']):dict(blockHeight=81890300,blockhash='5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS',parentSlot=C['PREV']-2,previousBlockhash='old'),str(slots[0]):dict(blockHeight=81890301,blockhash='synthetic-first',parentSlot=C['PREV'],previousBlockhash='5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS'),str(C['LAST']):dict(blockHeight=81890300+len(slots),blockhash='synthetic-last',parentSlot=slots[-2],previousBlockhash='synthetic-previous')}
 boundaries={s:dict(pair(C['boundary'](int(s)),v),result=copy.deepcopy(v)) for s,v in edges.items()}
 receipt=dict(schema='foundation-212-91692166-finalized-capture-v1',source=C['RPC'],objects=objects,pages=pages,boundaries=boundaries,finalized_slots=slots,summary=C['assess'](slots,edges),network_metadata_only=True,payload_read=False,source_qualified=False,admission_issued=False,publication_authorized=False)
 return receipt,docs,lambda r:copy.deepcopy(docs[r['path']])
class Metadata(unittest.TestCase):
 def test_exact_request_bounds(self):
  pages=C['pages']();self.assertEqual(len(pages),15);self.assertEqual(pages[0]['params'][:2],[91685158,91685657]);self.assertEqual(pages[-1]['params'][:2],[91692158,91692166]);self.assertEqual(sum(q['params'][1]-q['params'][0]+1 for q in pages),7009)
  self.assertEqual(C['DEADLINE_SECONDS'],900);self.assertEqual(C['MAXIMUM_TOTAL_BYTES'],32<<20)
 def test_model_accepts_but_grants_no_source_or_replay(self):
  r,d,read=fixture()
  with patch('subprocess.run',side_effect=AssertionError('no network')),patch('urllib.request.urlopen',side_effect=AssertionError('no network')):v=R['validate'](r,read)
  self.assertFalse(v['source_qualified']);self.assertTrue(v['original_index_comparison_required']);self.assertEqual(v['full_positions'],56625)
 def test_all_pinned_object_identity_changes_are_refused(self):
  for role in C['OBJECTS']:
   for key in ('generation','size','name','crc32c_hash','md5_hash','storage_url'):
    r,d,read=fixture();obj=d[r['objects'][role]['metadata']['path']];obj[key]='0'
    with self.subTest(role=role,key=key),self.assertRaises((AssertionError,ValueError)):R['validate'](r,read)
 def test_raw_and_normalized_gcs_shapes(self):
  for role,row in C['OBJECTS'].items():
   _,docs,_=fixture();normalized=docs[str(C['CAPTURE']/(role+'.gcs-metadata.json'))];normalized['size']=row['size']
   expected=C['object_identity'](role,normalized)
   raw=copy.deepcopy(normalized);raw['id']=raw['bucket']+'/'+raw['name']+'/'+row['generation'];raw.pop('storage_url')
   raw['size']=str(raw['size']);raw['crc32c']=raw.pop('crc32c_hash');raw['md5Hash']=raw.pop('md5_hash')
   self.assertEqual(C['object_identity'](role,raw),expected)
   self.assertEqual(C['object_identity'](role,raw|normalized),expected)
 def test_conflicting_or_missing_gcs_aliases_are_rejected(self):
  for role,row in C['OBJECTS'].items():
   _,docs,_=fixture();normal=docs[str(C['CAPTURE']/(role+'.gcs-metadata.json'))]
   for key in ('id','crc32c','md5Hash'):
    bad=copy.deepcopy(normal);bad[key]='changed'
    with self.subTest(role=role,key=key),self.assertRaises(AssertionError):C['object_identity'](role,bad)
   for key in ('storage_url','crc32c_hash','md5_hash'):
    bad=copy.deepcopy(normal);del bad[key]
    with self.subTest(role=role,key=key),self.assertRaises(AssertionError):C['object_identity'](role,bad)
   for value in (True,1.25,None):
    bad=copy.deepcopy(normal);bad['size']=value
    with self.assertRaises(AssertionError):C['object_identity'](role,bad)
 def test_pages_and_edges_reject_invalid_continuity(self):
  for mutation in ('missing_page','duplicate','wrong_request','wrong_id','wrong_seam','wrong_parent','wrong_height','wrong_summary','terminal_missing'):
   r,d,read=fixture()
   if mutation=='missing_page':r['pages'].pop()
   if mutation=='duplicate':d[r['pages'][0]['response']['path']]['result'].append(d[r['pages'][0]['response']['path']]['result'][0])
   if mutation=='wrong_request':d[r['pages'][0]['request']['path']]['params'][0]-=1
   if mutation=='wrong_id':d[r['pages'][0]['response']['path']]['id']='wrong'
   if mutation=='wrong_seam':r['boundaries'][str(C['PREV'])]['result']['blockhash']='wrong'
   if mutation=='wrong_parent':r['boundaries'][str(r['finalized_slots'][0])]['result']['parentSlot']-=1
   if mutation=='wrong_height':r['boundaries'][str(C['LAST'])]['result']['blockHeight']-=1
   if mutation=='wrong_summary':r['summary']['new_blocks']-=1
   if mutation=='terminal_missing':r['finalized_slots'].pop()
   with self.subTest(mutation=mutation),self.assertRaises((AssertionError,ValueError)):R['validate'](r,read)
 def test_qualification_flags_cannot_be_promoted(self):
  for field in ('payload_read','source_qualified','admission_issued','publication_authorized'):
   r,d,read=fixture();r[field]=True
   with self.subTest(field=field),self.assertRaises(AssertionError):R['validate'](r,read)
 def test_deadline_refuses_expired_capture(self):
  with patch('time.monotonic',return_value=10):
   self.assertEqual(K['remaining'](11,45),1)
   with self.assertRaises(AssertionError):K['remaining'](10,45)
 def test_actual_terminal_and_prior_source_metadata(self):
  basis=json.loads((HERE/'basis.json').read_bytes())
  def small(ref):
   p=Path(ref['path']);self.assertLess(p.stat().st_size,2<<20);b=p.read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),ref['sha256']);return json.loads(b)
  term=small(basis['prior']['terminal.json']);profile=small(basis['prior']['profile.json']);old=small(basis['old_source']);custody=small(basis['bootstrap_custody'])
  self.assertEqual(term['invocation_id'],'81595794aea3435482d5e644561d7f1f');self.assertEqual(term['private_output']['terminal_checkpoint'],basis['pending_seam']);self.assertFalse(term['private_output']['independent_full_poh_verified'])
  self.assertEqual(old['full_positions'],49616);self.assertEqual(old['full_blocks'],43300);self.assertEqual(profile['readonly_bindings'],basis['held_inputs']);self.assertEqual(custody['input']['sha256'],basis['held_inputs'][0]['sha256'])
  self.assertEqual(basis['old_prefix']['raw_end_exclusive'],92134885252);self.assertEqual(basis['new_positions'],7009)
 def test_source_is_inert_at_import_and_uses_no_restore(self):
  for name in ('contract.py','capture_headers.py','review_capture.py'):
   text=(HERE/name).read_text();ast.parse(text);self.assertNotIn('storage cp',text);self.assertNotIn('gsutil',text)
  with patch('subprocess.run',side_effect=AssertionError('no network')),patch('urllib.request.urlopen',side_effect=AssertionError('no network')):runpy.run_path(str(HERE/'capture_headers.py'))
if __name__=='__main__':unittest.main(verbosity=2)
