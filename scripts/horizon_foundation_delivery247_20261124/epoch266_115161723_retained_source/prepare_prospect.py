"""Create source-only prospect from captured metadata and accepted predecessor receipts."""
import datetime,hashlib,json,os,struct
from pathlib import Path
import bind_closure as binding
D=Path('/home/ubuntu/.jetstreamer-private/266-successor-v998-evidence-dec12')
S=Path(__file__).resolve().parent
FIRST,SEAM,LAST=115133734,115155416,115161723
NEW=SEAM+1
CAR_BYTES=396186095544

def ref(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def get(p):return json.loads(p.read_bytes())
def save(p,x):
    raw=(json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
    if p.exists():assert p.read_bytes()==raw
    else:
        with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    return ref(p)
def rows(raw,first,last):
    assert len(raw)==432000*12 and 266*432000<=first<=last<267*432000
    result=[];total=0;previous=None
    for slot in range(first,last+1):
        offset,length=struct.unpack_from('<QI',raw,(slot-266*432000)*12)
        if not length:assert offset==0;continue
        assert offset+length<=CAR_BYTES and (previous is None or offset==previous)
        previous=offset+length;result.append(slot);total+=length
    return result,dict(positions=last-first+1,blocks=len(result),skips=last-first+1-len(result),indexed_bytes=total)
def metadata(c,raw):
    assert c['source']=='https://api.mainnet-beta.solana.com' and c['first_slot']==NEW and c['last_slot']==LAST and c['payload_bytes_read']==0
    expected,total=rows(raw,NEW,LAST);actual=[]
    assert len(c['pages'])==25
    for row,low in zip(c['pages'],range(NEW,LAST+1,256)):
        high=min(low+255,LAST);q=get(Path(row['request']['path']));r=get(Path(row['response']['path']))
        assert ref(Path(row['request']['path']))==row['request'] and ref(Path(row['response']['path']))==row['response']
        assert q==dict(jsonrpc='2.0',id=f'{low}-{high}',method='getBlocks',params=[low,high,{'commitment':'finalized'}])
        assert r['jsonrpc']=='2.0' and r['id']==q['id'] and 'error' not in r
        assert (row['first'],row['last'],row['count'])==(low,high,len(r['result']))
        assert r['result']==sorted(set(r['result'])) and all(low<=s<=high for s in r['result']);actual+=r['result']
    assert actual==expected==c['finalized_slots']
    e=c['edges']
    for slot in [SEAM,NEW,LAST]:
        row=e[str(slot)];q=get(Path(row['request']['path']));r=get(Path(row['response']['path']))
        assert ref(Path(row['request']['path']))==row['request'] and ref(Path(row['response']['path']))==row['response']
        assert q['method']=='getBlock' and q['params']==[slot,dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)] and q['id']==r['id'] and 'error' not in r
        assert all(row[k]==r['result'][k] for k in ['blockhash','previousBlockhash','parentSlot','blockHeight','blockTime'])
    assert e[str(NEW)]['parentSlot']==SEAM and e[str(NEW)]['previousBlockhash']==e[str(SEAM)]['blockhash']
    assert e[str(LAST)]['parentSlot']==expected[-2] and e[str(LAST)]['blockHeight']-e[str(SEAM)]['blockHeight']==len(expected)
    assert e[str(SEAM)]['blockTime']<=e[str(NEW)]['blockTime']<e[str(LAST)]['blockTime']
    return total

def main():
    refs,docs,contract=binding.load(D);closed=binding.validate(refs,docs,contract)
    assert get(D/'closure-binding-draft.json')==closed
    raw=(D/'raw_index.raw').read_bytes();assert hashlib.sha256(raw).hexdigest()==contract['raw_index']['sha256']
    capture=get(D/'finalized/finalized.json');new=metadata(capture,raw)
    old=get(D/'prior_plan.json');prior=docs['prior_source'];profile=docs['profile'];t=docs['terminal']
    listing=get(D/'listing.json');following=sorted((int(x['metadata']['name'].split('snapshot-')[1].split('-')[0]),x) for x in listing if 'snapshot-' in x['metadata']['name'] and int(x['metadata']['name'].split('snapshot-')[1].split('-')[0])>SEAM)
    assert following[0][0]==LAST and sum(s==LAST for s,_ in following)==1
    target=following[0][1];m=target['metadata']
    assert (m['generation'],m['size'],m['crc32c'],m['md5Hash'])==('1641767231631915','16568549577','wOpgpg==','JLswPVm+2Nh890lZEFnaug==')
    names=(D/'checkpoint_names.txt').read_text();assert names.count('\n')==5
    newnames=names+Path(m['name']).name+'\n';names_path=S/'epoch-hashes.txt'
    if names_path.exists():assert names_path.read_text()==newnames
    else:names_path.write_text(newnames)
    all_slots,full=rows(raw,FIRST,LAST);old_slots,overlap=rows(raw,FIRST,SEAM)
    assert full==dict(positions=27990,blocks=22400,skips=5590,indexed_bytes=20556059010)
    assert overlap==dict(positions=21683,blocks=17200,skips=4483,indexed_bytes=15702463289)
    assert new==dict(positions=6307,blocks=5200,skips=1107,indexed_bytes=4853595721)
    assert capture['edges'][str(SEAM)]['blockhash']==closed['actual_predecessor_checkpoint']['last_blockhash']
    census=dict(capture,schema='foundation-266-115161723-index-finalized-comparison-v1',blocks=new['blocks'],skips=new['skips'],indexed_bytes=new['indexed_bytes'],raw_index=contract['raw_index'],predecessor_source=contract['prior_source'],terminal_snapshot_metadata_refreshed=False,replay_admitted=False)
    census_ref=save(D/'index-finalized-comparison.json',census)
    p={k:old[k] for k in ['cold','custody','bank','node','worker','parent_build','parent_source']}
    custody={r['path']:r for r in prior['held_identities']}
    p.update(schema='foundation-266-115161723-retained-prospect-v1',epoch=266,bootstrap_slot=FIRST-1,first_slot=FIRST,new_first_slot=NEW,seam_slot=SEAM,last_slot=LAST,full=full,overlap=overlap,new=new,index=contract['raw_index'],listing=contract['listing'],cached_endpoint=target,census=census_ref,prior_prospect=contract['prior_source'],profile=contract['profile'],registration=contract['registration'],expected_producer=binding.PRODUCER,checkpoint_names=ref(names_path),prior_checkpoint_names=contract['checkpoint_names'],input_bindings=profile['readonly_bindings'],held_input_custody=[dict(custody[r['path']],destination=r['destination']) for r in profile['readonly_bindings']],target=target['url'],target_generation=int(m['generation']),target_size=int(m['size']),target_accounts_hash='7KZi6rKZB1kQfts5pW1dSCA7jnaXWE21h6fDaeQdfcqm',target_blockhash=capture['edges'][str(LAST)]['blockhash'],intermediate=profile['strict_overlap_reference'],older_intermediate=profile['intermediate_checkpoint'],oldest_intermediate=profile['older_intermediate_checkpoint'],seam=closed['actual_predecessor_checkpoint'],closure_binding=ref(D/'closure-binding-draft.json'),reconciliation=contract['closure'],namespace_predecessor=contract['namespace_drain'],worker_execution_route=profile['worker_execution_route'],checkpoint_chain=[old['cold'],profile['older_intermediate_checkpoint'],profile['intermediate_checkpoint'],profile['strict_overlap_reference'],closed['actual_predecessor_checkpoint']],seam_identity_pending=False,predecessor_full_and_strict_verified=True,fresh_gcs_metadata=False,gcs_metadata_attempt=ref(D/'finalized/gcs-retrieval.json'),snapshot_payload_bytes_read=0,archive_payload_bytes_read=0,new_snapshot_payload_bytes=0,full_poh_verified=False,strict_overlap_verified=False,replay_admitted=False,publication_authorized=False)
    print(json.dumps(save(D/'source-prospect.json',p)))
if __name__=='__main__':main()
