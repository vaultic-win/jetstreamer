"""Pure metadata review; no original index, payload, host or network reads."""
from pathlib import Path
import hashlib,json,re,runpy,stat,sys
C=runpy.run_path(str(Path(__file__).resolve().with_name('contract.py')))

def read(reference):
 p=Path(reference['path']);s=p.lstat()
 assert p.parent==C['CAPTURE'] and p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==0o400 and s.st_size<=C['MAXIMUM_FILE_BYTES']
 b=p.read_bytes();assert p.lstat()==s and hashlib.sha256(b).hexdigest()==reference['sha256']
 return json.loads(b)
def validate(receipt,reader):
 assert receipt['schema']=='foundation-212-91692166-finalized-capture-v1' and receipt['source']==C['RPC']
 assert receipt['network_metadata_only'] is True and receipt['payload_read'] is receipt['source_qualified'] is receipt['admission_issued'] is receipt['publication_authorized'] is False
 assert set(receipt['objects'])==set(C['OBJECTS'])
 for role,row in receipt['objects'].items():
  assert row['target']==C['uri'](role) and row['authenticated'] is True and row['payload_bytes_read']==0
  assert row['metadata']['path']==str(C['CAPTURE']/(role+'.gcs-metadata.json'))
  assert C['object_identity'](role,reader(row['metadata']))==row['identity']
 def response(pair,query):
  for key in ('request','response'):assert pair[key]['path']==str(C['CAPTURE']/(query['id']+'.'+key+'.json'))
  assert reader(pair['request'])==query
  v=reader(pair['response']);assert v['jsonrpc']=='2.0' and v['id']==query['id'] and 'error' not in v and v['result'] is not None
  return v
 slots=[]
 for pair,query in zip(receipt['pages'],C['pages'](),strict=True):slots.extend(C['finalized_page'](query,response(pair,query)))
 assert slots==receipt['finalized_slots'] and len(slots)>=2
 assert set(receipt['boundaries'])=={str(s) for s in (C['PREV'],slots[0],C['LAST'])}
 edges={}
 for slot in (C['PREV'],slots[0],C['LAST']):
  pair=receipt['boundaries'][str(slot)];v=response(pair,C['boundary'](slot));assert v['result']==pair['result'];edges[str(slot)]=v['result']
 summary=C['assess'](slots,edges);assert summary==receipt['summary']
 return dict(summary,source_qualified=False,original_index_comparison_required=True,predecessor_independent_closure_required=True,publication_authorized=False)
if __name__=='__main__':
 assert len(sys.argv)==2 and re.fullmatch('[a-f0-9]{64}',sys.argv[1])
 print(json.dumps(validate(read(dict(path=str(C['CAPTURE']/'retrieval.json'),sha256=sys.argv[1])),read),indent=2,sort_keys=True))
