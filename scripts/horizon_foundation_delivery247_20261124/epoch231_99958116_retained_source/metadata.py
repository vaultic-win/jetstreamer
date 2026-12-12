"""Bounded compact-index and receipt checks. No payload read, service or admission."""
import ctypes,hashlib,json,os,struct
from pathlib import Path
FIRST,SEAM,LAST=99919375,99950049,99958116
BOOT=FIRST-1
PRODUCER='5670c9bfb7a4471da5d00afa034563bb'
FULL_IID='ce2a5958bffe4d188f0219a43bf45cac'
OVERLAP_IID='e20f7c36408148048816956df0ca4781'
FIELDS=('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','next_write_version','write_count')
XXH_PATH=Path('/usr/lib/x86_64-linux-gnu/libxxhash.so.0.8.3')
XXH_SHA='b28ef6e4355e0df5a711e1875acd85ed12b6c6d0ecdef7b35449eef98eff4646'
def need(ok,why):
    if not ok:raise ValueError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def ref(p):return dict(path=str(p),sha256=digest(Path(p).read_bytes()))
def bound(r):
    p=Path(r['path']);need(p.stat().st_size<=32<<20,'metadata cap');b=p.read_bytes();need(digest(b)==r['sha256'],'metadata hash');return b
def xxhash():
    need(digest(XXH_PATH.read_bytes())==XXH_SHA,'xxhash library pin')
    f=ctypes.CDLL(str(XXH_PATH)).XXH64;f.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint64];f.restype=ctypes.c_uint64
    return lambda b:f(b,len(b),0)
def bucket(key,n,h):
    x=h(key);u=x%n
    if x//n<u:
        u^=u>>33;u=(u*0xff51afd7ed558ccd)&((1<<64)-1);u^=u>>33;u=(u*0xc4ceb9fe1a85ec53)&((1<<64)-1);u^=u>>33
    return u%n
def compact(data,first,last,h):
    need(len(data)>=25 and data[:8]==b'compiszd' and data[24]==1,'compact header')
    length,width,n=struct.unpack_from('<IQI',data,8);header=12+length
    need(width==36 and n>0 and 25<=header and header+n*16<=len(data),'compact layout')
    need(231*432000<=first<=last<232*432000,'epoch scope');result={}
    for slot in range(first,last+1):
        key=slot.to_bytes(8,'little');off=header+bucket(key,n,h)*16;row=data[off:off+16]
        domain,count,w,pad=struct.unpack_from('<IIBB',row);start=int.from_bytes(row[10:16],'little');stride=w+width
        need(1<=w<=8 and pad==0 and count>0 and start>=header+n*16 and start+count*stride<=len(data),'compact bounds')
        target=h(domain.to_bytes(4,'little')+bytes(28)+key)&((1<<(w*8))-1);i=0
        while i<count:
            pos=start+i*stride;got=int.from_bytes(data[pos:pos+w],'little')
            if got==target:result[slot]=data[pos+w:pos+stride];break
            i=i*2+1+(got<target)
    return result
def section(fd,size,cid,h):
    # Bounded index lookups only, never read a CAR or snapshot body.
    reads=0
    def read(at,n):
        nonlocal reads
        need(0<=at and n<=4096 and at+n<=size,'bounded CID metadata read');b=os.pread(fd,n,at);reads+=n;need(len(b)==n,'complete index read');return b
    pre=read(0,25);need(pre[:8]==b'compiszd' and pre[24]==1,'CID header');length,width,n=struct.unpack_from('<IQI',pre,8)
    need(width==9 and n>0 and 25<=12+length<=4096,'CID layout')
    head=read(0,12+length);need(b'cid-to-offset-and-size' in head,'CID index kind')
    row=read(len(head)+bucket(cid,n,h)*16,16);domain,count,w,pad=struct.unpack_from('<IIBB',row);start=int.from_bytes(row[10:16],'little');stride=w+9
    need(1<=w<=8 and pad==0 and count>0 and start>=len(head)+n*16 and start+count*stride<=size,'CID bucket bounds')
    target=h(domain.to_bytes(4,'little')+bytes(28)+cid)&((1<<(8*w))-1);i=0
    while i<count:
        data=read(start+i*stride,stride);got=int.from_bytes(data[:w],'little')
        if got==target:
            offset=int.from_bytes(data[w:w+6],'little');length=int.from_bytes(data[-3:],'little');need(offset>0 and length>0,'CAR section bounds')
            return dict(cid_hex=cid.hex(),offset=offset,bytes=length,end_exclusive=offset+length,index_bytes_read=reads)
        i=i*2+1+(got<target)
    raise ValueError('finalized boundary absent from CID index')
def checkpoint(a,b):
    need(set(a)==set(b)==set(FIELDS),'exact ten checkpoint fields')
    need(all(a[k]==b[k] for k in FIELDS) and a['slot_complete'] is True,'checkpoint identity')
def closure(d,refs):
    a,t,f,c,o,r=[d[k] for k in ['composite','terminal','full_poh','completion','strict_overlap','recovery_drain']]
    need(a['schema']=='foundation-epoch231-99950049-recovery-acceptance-v1','exact composite schema')
    for k in ['terminal','full_poh','completion','strict_overlap','recovery_drain']:need(a[k]==refs[k],'composite link '+k)
    need(a['collector_drained'] is True and a['collector_pid1_success']['_PID']=='1' and a['collector_pid1_success']['INVOCATION_ID']==a['collector_owner']['InvocationID'] and a['collector_pid1_success']['UNIT']==a['collector_owner']['Id'] and a['collector_pid1_success']['MESSAGE']==a['collector_owner']['Id']+': Deactivated successfully.','collector actual exit')
    need((t['epoch'],t['bootstrap_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(231,BOOT,FIRST,SEAM,30675) and t['failure'] is None and t['state']=='checkpoint-verified','terminal scope')
    need(t['invocation_id']==f['producer_invocation']==c['producer_invocation']==o['successor_invocation']==PRODUCER,'producer IID')
    need(t['producer_drained'] is t['guard_drained'] is True and t['producer']['ExecMainStatus']=='0','producer successful drain')
    for owner in ['producer','guard']:need(all(t[owner][k]==v for k,v in [('MainPID','0'),('ControlPID','0'),('ControlGroup','')]),'empty prior owner')
    need(f['verifier_invocation']==FULL_IID,'actual full PoH identity')
    for x in [f,c]:
        need((x['positions'],x['blocks'],x['skipped_slots'])==(30675,28000,2675) and x['full_poh_verified'] is True and x['terminal']==refs['terminal'],'full coverage')
        for k in ['archive','manifest']:need(x[k]==t['private_output'][k],'full output identity')
    for x in [a,c,r]:
        need(x['original_unit_succeeded'] is False and x['full_poh_invocation']==FULL_IID and x['overlap_invocation']==OVERLAP_IID and x['normalization_authorized'] is False,'distinct recovered phases without normalized cursor')
    need(c['full_poh']==r['full_poh']==refs['full_poh'] and c['strict_overlap']==r['strict_overlap']==refs['strict_overlap'] and r['completion']==refs['completion'],'recovered phase links')
    need(c['verified'] is c['strict_overlap_verified'] is a['strict_overlap_verified'] is True,'accepted strict comparison')
    need(r['verifier_drained'] is r['recovery_cgroup_gone'] is r['guarded_producer_closed'] is r['overlap_unit_succeeded'] is True,'actual recovery drain')
    need(o['strict_overlap_accepted'] is True and (o['first_slot'],o['last_slot'],o['positions'],o['blocks'],o['skipped_slots'])==(FIRST,99941839,22465,20700,1765),'old overlap coverage')
    need(o['successor']==refs['terminal'] and o['successor_full_poh']==refs['full_poh'] and o['successor_archive']==t['private_output']['archive'],'old overlap output links')
    need((o['raw_write_start'],o['raw_write_end_exclusive'])==(118278697028,118351150055),'old raw overlap')
    for x in [a,t,f,c,o,r]:need(x['publication_authorized'] is False,'private evidence')
    rows=[v['checkpoint'] for v in t['private_output']['intermediate_checkpoints']]+[t['private_output']['terminal_checkpoint']]
    need([v['slot'] for v in rows]==[99926737,99934488,99941839,99950049],'checkpoint chain')
    need(len(c['checkpoints'])==4,'complete recovered checkpoints')
    for x,y in zip(rows,c['checkpoints'],strict=True):checkpoint(x,y)
    need(rows[-1]['next_write_version']==118376056735 and rows[-1]['write_count']==1101,'new raw seam')
    return rows
def finalized(v,lookup,read=bound):
    slots=[]
    starts=list(range(SEAM+1,LAST+1,1000));need(len(v['pages'])==len(starts),'page count')
    for row,low in zip(v['pages'],starts,strict=True):
        high=min(low+999,LAST);q,r=[json.loads(read(row[k])) for k in ['request','response']]
        need(q==dict(jsonrpc='2.0',id=f'{low}-{high}',method='getBlocks',params=[low,high,{'commitment':'finalized'}]),'finalized request')
        need(r['jsonrpc']=='2.0' and r['id']==q['id'] and 'error' not in r,'finalized reply')
        s=r['result'];need(s==sorted(set(s)) and all(type(x) is int and low<=x<=high for x in s),'finalized page membership');need(row['first']==low and row['last']==high and row['count']==len(s),'page count binding');slots+=s
    need(slots==v['finalized_slots']==sorted(lookup),'compact equals finalized')
    need((v['first'],v['last'],v['positions'],v['blocks'],v['skips'])==(SEAM+1,LAST,LAST-SEAM,len(slots),LAST-SEAM-len(slots)),'finalized scope')
    need(v['epoch']==231 and v['commitment']=='finalized','finalized authority')
    edges={}
    expected=[SEAM,slots[0],slots[-2],LAST];need(set(v['edges'])==set(map(str,expected)),'exact edges')
    for slot in expected:
        row=v['edges'][str(slot)];q,r=[json.loads(read(row[k])) for k in ['request','response']]
        need(q==dict(jsonrpc='2.0',id=str(slot),method='getBlock',params=[slot,dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)]),'finalized header request')
        need(r['jsonrpc']=='2.0' and r['id']==str(slot) and 'error' not in r and r['result']==row['block'],'finalized header response');edges[slot]=r['result']
    need(edges[slots[0]]['parentSlot']==SEAM and edges[slots[0]]['previousBlockhash']==edges[SEAM]['blockhash'],'first seam ancestry')
    need(edges[LAST]['parentSlot']==slots[-2] and edges[LAST]['previousBlockhash']==edges[slots[-2]]['blockhash'],'last parent ancestry')
    need(edges[LAST]['blockHeight']-edges[SEAM]['blockHeight']==len(slots),'height coverage')
    return slots,edges
