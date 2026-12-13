"""Offline companion to the E266 validator. Only small pinned metadata is read."""
from pathlib import Path
import hashlib
import json
import stat

ROOT=Path('/home/ubuntu/.jetstreamer-private')
SOURCE=ROOT/'foundation266-independent115174703-joint-dec13-v1/scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained_source'
CAPTURE=dict(path=str(ROOT/'266-next-115174703-metadata-v1031-dec13/prospect.json'),
    sha256='dc5b5e00faa145ec435f4fa858cbdfa04452bb8c8622c61aa4c0f7d891280c91')
INDEX='9a78c74ecedbaf592c7650a32148b478a1ef937eb9c19fc7b4e70435d6759b75'
BOOT,SEAM,LAST=115133733,115167580,115174703
SLOTS=(BOOT,115139016,115143762,115150480,115155416,115161723,SEAM)
KEYS=('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','next_write_version','write_count')
CURSORS=(188195934302,188211659243,188224526877,188252779262,188269652132,188292340613,188318781042)
WRITES=(0,2793,1603,1606,1573,1558,1611)
PRODUCER='b2a851cce4094015bf98df5d67debdb2'
VERIFIER='508043d430504282a9470835c457aa88'
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def read(r):
    need(set(r)=={'path','sha256'},'reference fields')
    path=Path(r['path'])
    need(path.suffix in ('.json','.txt') and path.is_absolute() and path.resolve()==path,'metadata only')
    a=path.lstat()
    need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=2<<20,'small metadata')
    with path.open('rb') as f:raw=f.read((2<<20)+1)
    b=path.lstat()
    fields=('st_dev','st_ino','st_size','st_ctime_ns','st_mtime_ns','st_mode','st_uid','st_gid')
    need(all(getattr(a,k)==getattr(b,k) for k in fields) and len(raw)==a.st_size,'identity drift')
    need(sha(raw)==r['sha256'],'metadata sha256 '+str(path))
    return raw
def get(r):
    return json.loads(read(r))
def response(row,request,reply):
    need(request==row['request']==get(row['request_ref']),'RPC request')
    need(request['jsonrpc']==reply['jsonrpc']=='2.0' and request['id']==reply['id'] and 'error' not in reply,'RPC ID')
    return reply['result']
def inspect_census(o,f):
    need(f['schema']=='foundation-266-115174703-finalized-census-v1' and f['commitment']=='finalized','commitment')
    need((f['epoch'],f['first'],f['last'],f['positions'],f['produced'],f['skipped'])==(266,SEAM+1,LAST,7123,6400,723),'extent')
    need(f['payload_bytes_read']==0 and f['replay_admitted'] is f['publication_authorized'] is False,'RPC authority')
    need(len(f['ranges'])==28,'page count')
    all_slots=[]
    for row,start in zip(f['ranges'],range(SEAM+1,LAST+1,256),strict=True):
        end=min(start+255,LAST)
        need((row['first'],row['last'])==(start,end),'page interval')
        q=dict(id=f'foundation266-next-blocks-{start}-{end}',jsonrpc='2.0',method='getBlocks',params=[start,end,dict(commitment='finalized')])
        slots=response(row,q,get(row['response']))
        need(len(slots)==row['count'] and slots==sorted(set(slots)) and all(type(s) is int and start<=s<=end for s in slots),'page order')
        all_slots.extend(slots)
    need(len(all_slots)==6400 and all_slots[0]==SEAM+1 and all_slots[-3:]==[LAST-2,LAST-1,LAST],'finalized endpoints')
    e=o['edges']
    names=dict(seam=SEAM,first=SEAM+1,parent=LAST-1,last=LAST)
    need(names.keys()==f['edges'].keys()==e.keys(),'edge labels')
    for key,slot in names.items():
        row=f['edges'][key]
        args=dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)
        q=dict(id=f'foundation266-next-block-{key}-{slot}',jsonrpc='2.0',method='getBlock',params=[slot,args])
        header=response(row,q,get(row['response']))
        need(row['slot']==slot and e[key]==dict(header,slot=slot),'exact header')
    for one,two in [('seam','first'),('parent','last')]:
        need(e[one]['blockhash']==e[two]['previousBlockhash'] and e[one]['slot']==e[two]['parentSlot'],'ancestry')
        need(e[one]['blockHeight']+1==e[two]['blockHeight'] and e[one]['blockTime']<=e[two]['blockTime'],'height/time')
    need(e['last']['blockHeight']-e['seam']['blockHeight']==6400 and e['seam']['blockhash']==o['prior_checkpoint']['last_blockhash'],'tip')
    return all_slots

def inspect_gcs(o,g,listing,names):
    need(g['schema']=='foundation-266-115174703-gcs-metadata-v1' and g['payload_bytes_read']==0 and g['publication_authorized'] is False,'GCS authority')
    slots={str(slot) for slot in (BOOT,SEAM,LAST)}
    need(set(g['objects'])==slots,'GCS scope')
    prefix='114910768/hourly/'
    ordered=sorted(int(row['metadata']['name'].split('-')[1]) for row in listing if row['metadata']['name'].startswith(prefix+'snapshot-'))
    need([s for s in ordered if BOOT<=s<=LAST]==[*SLOTS,LAST],'adjacent checkpoint names')
    targets={}
    for slot,r in g['objects'].items():
        item=get(r)
        need(item['authenticated'] is item['metadata_only'] is True and item['observed']==item['expected'],'GCS authentication')
        row,=[row for row in listing if row['url']==item['url']]
        m=row['metadata'];url='gs://'+m['bucket']+'/'+m['name']+'#'+m['generation']
        need(item['url']==url and m['bucket']=='mainnet-beta-ledger-us-ny5','bucket')
        need(item['observed']==dict(bucket=m['bucket'],name=m['name'],generation=m['generation'],size=int(m['size']),md5=m['md5Hash'],crc32c=m['crc32c'],etag=m['etag']),'listing equality')
        need(m['name']==prefix+names[(*SLOTS,LAST).index(int(slot))],'checkpoint name')
        targets[slot]=row
    return targets[str(LAST)]
def chain(o,profile):
    rows=[*profile['checkpoint_chain'],o['prior_checkpoint']]
    for item,slot,cursor,count in zip(rows,SLOTS,CURSORS,WRITES,strict=True):
        need(set(item)==set(KEYS) and item['slot_complete'] is True,'checkpoint fields')
        need((item['slot'],item['next_write_version'],item['write_count'])==(slot,cursor,count),'checkpoint cursor')
    return rows
def normalized():
    o=get(CAPTURE)
    need(o['schema']=='foundation-266-115174703-prospect-v1' and o['epoch']==266,'capture')
    need((o['bootstrap'],o['first'],o['seam'],o['terminal'])==(BOOT,BOOT+1,SEAM,LAST),'interval')
    need(o['admission_authorized'] is o['publication_authorized'] is o['new_bootstrap_requested'] is False,'denied authority')
    f=get(o['finalized'])
    inspect_census(o,f)
    r=o['previous'];pr=get(r['profile']);prior=get(pr['prepared_source'])
    need(r['registration']==get(r['terminal'])['launch'] and get(r['registration'])['invocation_id']==PRODUCER,'launch')
    need(pr['source_acceptance']['sha256']=='be6e7053fd53a50ce42f2723799cec519128d9eb71581dade188fec9432913dd','previous acceptance')
    accepted=get(pr['source_acceptance'])
    need(accepted['proposal']==pr['prepared_source'] and accepted['actual_source_validation_succeeded'] and accepted['tests_passed'] and accepted['cgroup_drained'],'accepted predecessor')
    need(prior['raw_index']['sha256']==INDEX and prior['indexed_bytes']==26363918191,'prior index')
    points=chain(o,pr)
    need(prior['checkpoint_chain']==points[:-1] and pr['checkpoint_names']==o['checkpoint_names'],'retained chain')
    names=['snapshot-'+str(v['slot'])+'-'+v['accounts_hash']+'.tar.zst' for v in points]
    need(read(o['checkpoint_names'])==(''.join(n+'\n' for n in names)).encode(),'seven retained names')
    names.append(o['additional_name'])
    namebytes=''.join(n+'\n' for n in names).encode()
    name_ref=dict(path=str(SOURCE/'epoch-hashes.txt'),sha256=sha(namebytes))
    g=get(o['gcs']);listing=get(g['listing']);target=inspect_gcs(o,g,listing,names)
    m=target['metadata']
    held=pr['readonly_bindings']
    need(len(held)==6 and len(prior['held_identities'])==6,'six held inputs')
    for item,old in zip(held,prior['held_identities'],strict=True):
        need({**old,'destination':item['destination']}==item,'held identity')
    orig=points[:-1]
    p=dict(schema='foundation-266-115174703-retained-prospect-v1',epoch=266,bootstrap_slot=BOOT,first_slot=BOOT+1,
        seam_slot=SEAM,new_first_slot=SEAM+1,last_slot=LAST,expected_producer=PRODUCER,prospect=CAPTURE,
        full=dict(positions=40970,blocks=34000,skips=6970),overlap=dict(positions=33847,blocks=27600,skips=6247,indexed_bytes=26363918191),
        new=dict(positions=7123,blocks=6400,skips=723),index=prior['raw_index'],census=o['finalized'],listing=g['listing'],gcs=o['gcs'],
        cached_endpoint=target,target=target['url'],target_generation=int(m['generation']),target_size=int(m['size']),
        fresh_target_metadata=g['objects'][str(LAST)],target_accounts_hash=names[-1].split('-')[2].split('.')[0],
        target_blockhash=o['edges']['last']['blockhash'],prior_checkpoint_names=o['checkpoint_names'],checkpoint_names=name_ref,
        checkpoint_chain=points,cold=orig[0],intermediate=orig[-1],older_intermediate=orig[-2],oldest_intermediate=orig[-3],
        earlier_intermediate=orig[-4],coldest_intermediate=orig[1],seam=points[-1],captured_receipts=r,
        registration=r['registration'],profile=r['profile'],terminal=r['terminal'],prior_prospect=pr['prepared_source'],
        prior_acceptance=pr['source_acceptance'],node=pr['node'],worker=pr['worker'],parent_build=pr['compiled_source'],
        parent_source=pr['merged_source'],custody=pr['bootstrap_custody'],bank=pr['bootstrap_bank_witness'],
        input_bindings=held,held_input_custody=held,worker_execution_route=pr['worker_execution_route'],
        closure_binding_required=True,indexed_bytes_pending_native_scan=True,full_poh_verified=False,strict_overlap_verified=False,
        new_snapshot_payload_bytes=0,archive_payload_bytes_read=0,replay_admitted=False,publication_authorized=False)
    return p,namebytes
