"""Offline retained metadata review. Never reads snapshot or archive payloads."""
import hashlib,json,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
FIRST,SEAM,NEW,LAST=115133734,115161723,115161724,115167580
CAR_BYTES=396186095544
KEYS=('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','next_write_version','write_count')
def need(ok,why):
 if not ok:raise ValueError(why)
def read(r):
 b=Path(r['path']).read_bytes();need(len(b)<=32<<20 and hashlib.sha256(b).hexdigest()==r['sha256'],'metadata hash');return b
def get(r):return json.loads(read(r))
def rows(raw,first,last):
 need(len(raw)==432000*12 and 266*432000<=first<=last<267*432000,'index scope')
 slots=[];total=0;end=None
 for slot in range(first,last+1):
  off,n=struct.unpack_from('<QI',raw,(slot-266*432000)*12)
  if not n:need(off==0,'skip offset');continue
  need(off+n<=CAR_BYTES and (end is None or off==end),'raw contiguous extent');end=off+n;slots.append(slot);total+=n
 return slots,dict(positions=last-first+1,blocks=len(slots),skips=last-first+1-len(slots),indexed_bytes=total)
def validate(p,raw,census,terminal,profile,prior,headers,pages,fresh):
 need(p['first_slot']==FIRST and p['seam_slot']==SEAM and p['new_first_slot']==NEW and p['last_slot']==LAST,'exact scope')
 new,counts=rows(raw,NEW,LAST);allslots,full=rows(raw,FIRST,LAST);overlap,old=rows(raw,FIRST,SEAM)
 need(full==p['full']==dict(positions=33847,blocks=27600,skips=6247,indexed_bytes=26363918191),'full counts')
 need(old==p['overlap']==dict(positions=27990,blocks=22400,skips=5590,indexed_bytes=20556059010),'overlap counts')
 need(counts==p['new']==dict(positions=5857,blocks=5200,skips=657,indexed_bytes=5807859181),'new counts')
 need(allslots==overlap+new and len(pages)==len(census['pages'])==23,'page coverage')
 observed=[]
 for r,(q,s),low in zip(census['pages'],pages,range(NEW,LAST+1,256)):
  high=min(low+255,LAST);need(q['jsonrpc']==s['jsonrpc']=='2.0' and q['id']==s['id'] and 'error' not in s,'RPC binding')
  need(q['method']=='getBlocks' and q['params']==[low,high,{'commitment':'finalized'}],'finalized scope')
  need((r['first'],r['last'],r['count'])==(low,high,len(s['result'])),'page extent')
  need(s['result']==sorted(set(s['result'])) and all(low<=x<=high for x in s['result']),'page membership');observed+=s['result']
 need(observed==new==census['finalized_slots'],'RPC/index equality')
 for slot,(q,s) in headers.items():
  need(q['method']=='getBlock' and q['params']==[slot,dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)] and q['id']==s['id'] and 'error' not in s,'header binding')
  need(all(census['edges'][str(slot)][k]==s['result'][k] for k in ['blockhash','previousBlockhash','parentSlot','blockHeight','blockTime']),'header identity')
 e=census['edges'];need(e[str(NEW)]['parentSlot']==SEAM and e[str(NEW)]['previousBlockhash']==e[str(SEAM)]['blockhash'],'header seam')
 need(e[str(LAST)]['blockhash']==p['target_blockhash']=='DoYByMoXYK8KTxehATCHacbJZzCq5Pjv9k1rRkZzWibQ','endpoint blockhash')
 need(e[str(LAST)]['parentSlot']==new[-2] and e[str(LAST)]['blockHeight']-e[str(SEAM)]['blockHeight']==5200,'height continuity')
 seam=terminal['private_output']['terminal_checkpoint'];need(set(seam)==set(KEYS) and p['seam']==seam,'ten-field seam')
 need(seam['next_write_version']==188292340613 and seam['write_count']==1558 and seam['last_blockhash']==e[str(SEAM)]['blockhash'],'raw cursor')
 need(p['checkpoint_chain']==profile['checkpoint_chain']+[seam] and p['checkpoint_chain'][:-1]==prior['checkpoint_chain'],'all retained checkpoint fields')
 need([r['slot'] for r in p['checkpoint_chain']]==[115133733,115139016,115143762,115150480,115155416,115161723],'checkpoint ordering')
 need(p['cold']==p['checkpoint_chain'][0] and p['cold']['next_write_version']==188195934302,'cold cursor')
 need(fresh==p['cached_endpoint']['metadata'],'fresh metadata identity')
 need((fresh['generation'],fresh['size'],fresh['crc32c'],fresh['md5Hash'])==('1641767233993758','16592143561','hSPmVw==','Me700v+NnNENr199gqz7Hw=='),'pinned exact generation')
 need(p['fresh_gcs_metadata'] and p['closure_binding_required'] and not p['predecessor_full_and_strict_verified'],'draft authority')
 need(not p['replay_admitted'] and not p['publication_authorized'],'private-only')
 return counts
