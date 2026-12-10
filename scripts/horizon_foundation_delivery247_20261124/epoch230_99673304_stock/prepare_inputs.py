"""Render prospective metadata from the genuine closed Bank; never create receipts or run a fixture."""
from copy import deepcopy
import hashlib,json,re,runpy,stat,subprocess,sys
from pathlib import Path
V=Path('/var/lib/jetstreamer')
BANK=V/'horizon230-99673304-stock-frozen-bank-dec10-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-230-99673304-stock-v1')
OLD_ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-230-99665644-stock-v1')
SOURCE=V/'horizon230-99673304-next-source-dec10-v1/source-proposal.json'
SOURCE_SHA='c08365132bc36a9fde0b05734a112d0a287ae96ed840542b0825b05d1c11d138'
CUSTODY=V/'horizon230-99665644-direct-bootstrap-intake-dec10-v1/custody.json'
CUSTODY_SHA='56c0031be814c0cebb00e3a7f3f6476506ef5cfd1bd9632795b9f7d58bec07e3'
IID='7dcff0186b924f49b36e86dac4835860'
LAUNCH_SHA='700af06b660f2f2121a91d0b79b34f00a8e7088f2f0facc6bae4e6f7762ef09c'
CONSENSUS=('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete')
def ref(p,expected=None):
 p=Path(p);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022
 b=p.read_bytes();assert len(b)<=32<<20
 d=hashlib.sha256(b).hexdigest();assert expected is None or d==expected
 return dict(path=str(p),sha256=d)
def bound(r):
 assert ref(r['path'])==r;return json.loads(Path(r['path']).read_bytes())
def ident(p):
 s=Path(p).lstat();assert Path(p).resolve()==Path(p) and stat.S_ISREG(s.st_mode) and s.st_nlink==1
 return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,ctime_ns=s.st_ctime_ns,mtime_ns=s.st_mtime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))
def compare(result,warm):
 assert result['invocation_id']==IID and result['reference']==warm
 assert result['replay_entries_processed']==0 and result['publication_authorized'] is False
 cold=result['checkpoint'];assert cold['slot']==warm['slot']==99665644
 for k in CONSENSUS:assert type(cold[k]) is type(warm[k]) and cold[k]==warm[k],k
 assert type(cold['write_count']) is int and cold['write_count']==0
 for bank in (cold,warm):assert type(bank['next_write_version']) is int and bank['next_write_version']>0
 assert result['comparison']==dict(consensus_match=True,differing_consensus_fields=[],write_version_cursor_match=cold['next_write_version']==warm['next_write_version'])
def finalize(bank_sha):
 assert re.fullmatch('[0-9a-f]{64}',bank_sha)
 freeze=ref(BANK/'verified-drain.json',bank_sha);bank=bound(freeze)
 assert bank['producer_drained'] and bank['guard_drained'] and bank['publication_authorized'] is False
 assert bank['launch']==ref(BANK/'launch.json',LAUNCH_SHA)
 launch=bound(bank['launch']);owner=launch['owner'];assert owner['InvocationID']==IID and owner['Id']=='horizon-qualify-230-99673304-stock-frozen-bank-dec10-v1.service'
 assert bank['scope']==ref(BANK/'scope.json','24446e37ae465a20a1b8327b31327dd21f6bc94e4bcf3c397cce0b2fddbea185')
 scope=bound(bank['scope']);source=bound(ref(SOURCE,SOURCE_SHA));custody=bound(ref(CUSTODY,CUSTODY_SHA))
 ready=bound(ref(V/'horizon230-99673304-following-handoff-dec10-v1/bank-prerequisites.json','214456259f16305a633c3e85435db1625002ee7d586e901f493b1ebd1b8e5120'))
 assert ready['source']==ref(SOURCE,SOURCE_SHA) and ready['custody']==ref(CUSTODY,CUSTODY_SHA)
 terminal=bound(ready['predecessor_terminal']);warm=terminal['private_output']['terminal_checkpoint']
 assert terminal['invocation_id']=='9fc9b1d50ad1468b8f5a21b0016dfb42' and scope['reference']==warm and terminal['producer_drained'] and terminal['guard_drained']
 compare(bank['result'],warm)
 helper=BANK/'prepare-230.py';assert ref(helper)['sha256']=='f2f087ddfd236385d7be9e5e4037ee036f60e67fde824b5ae73f7812bcc1ccd6'
 prior=bound(scope['preceding_stock_witness']);runpy.run_path(str(helper))['compare'](bank['result'],terminal,prior,IID)
 event=json.loads(subprocess.check_output(['journalctl','-b','--cursor',bank['pid1_success_cursor'],'-n','1','-o','json','--no-pager']))
 assert event['_PID']=='1' and event['INVOCATION_ID']==IID and event['UNIT']==owner['Id'] and event['__CURSOR']==bank['pid1_success_cursor'] and event['MESSAGE'].endswith('Deactivated successfully.')
 current=dict(l.split('=',1) for l in subprocess.check_output(['systemctl','show',owner['Id'],'--property=ActiveState,MainPID,Job,ControlGroup'],text=True).splitlines())
 assert current==dict(ActiveState='inactive',MainPID='0',Job='',ControlGroup='') and not (Path('/sys/fs/cgroup/system.slice')/owner['Id']).exists()
 old=bound(ref(V/'horizon230-99665644-stock-replay-preparation-dec10-v1/prospective-inputs.json','b0255081d24695c0b852ec1eeeaa7207565a079dbc28efcb92944314874b12d2'))
 profile_ref=ref(V/'horizon230-99665644-stock-disk-v1/profile.json');profile=bound(profile_ref)
 assert profile['node']==old['node'] and profile['worker']==old['worker'] and profile['slots']==[99657574,99665644]
 for asset in [old['node'],old['worker']]:
  p=Path(asset['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==asset['sha256']
 assert scope['worker_source']==old['worker']['path'] and scope['worker_sha256']==old['worker']['sha256']
 rows=[]
 for row in old['read_only_source_bindings']:
  row=deepcopy(row)
  if row['kind']=='bootstrap':
   row=dict(kind='bootstrap',path=custody['path'],sha256=custody['sha256'],**ident(custody['path']))
   assert all(row[k]==custody[k] for k in ('device','inode','ctime_ns','mtime_ns')) and row['size']==custody['bytes']==10500982787
   assert row['uid']==0 and row['gid']==1000 and row['mode']==0o440
   row['destination']=str(ROOT/'input'/Path(row['path']).name)
  else:
   assert ident(row['path'])=={k:row[k] for k in ident(row['path'])}
   row['destination']=str(ROOT/Path(row['destination']).relative_to(OLD_ROOT))
  rows.append(row)
 assert source['positions']==7660 and source['finalized_blocks']==7200 and source['skipped_slots']==460 and source['indexed_bytes']==6244078299
 assert len(source['finalized_slots'])==7200 and source['finalized_slots']==sorted(set(source['finalized_slots']))
 assert source['finalized_slots'][0]==99665645 and source['finalized_slots'][-1]==99673304
 assert source['input_metadata']['bootstrap']['accounts_hash']==warm['accounts_hash'] and source['edges']['99665645']['previousBlockhash']==warm['last_blockhash']
 names=source['checkpoint_names'];assert ref(names['path'])==names
 bootstrap=next(r for r in rows if r['kind']=='bootstrap')
 argv=[str(a).replace(str(OLD_ROOT),str(ROOT)) for a in old['argv']]
 argv=[('--snapshot-archive='+bootstrap['destination']) if a.startswith('--snapshot-archive=') else '--epoch-hashes='+names['path'] if a.startswith('--epoch-hashes=') else '--qualification-end-slot=99673304' if a.startswith('--qualification-end-slot=') else '--horizon-output='+str(ROOT/'output/epoch-230-slots-99665645-99673304.jet') if a.startswith('--horizon-output=') else a for a in argv]
 plan=deepcopy(old);plan.update(schema='foundation-230-99673304-post-bank-prospective-inputs-v1',first=99665645,last=99673304,positions=7660,blocks=7200,skips=460,indexed_bytes=6244078299,generation=1633495976349826,source=ref(SOURCE,SOURCE_SHA),bootstrap_custody=ref(CUSTODY,CUSTODY_SHA),frozen_bank=freeze,guarded_probe_launch=bank['launch'],cold_checkpoint=bank['result']['checkpoint'],retained_checkpoint=warm,predecessor_terminal=ready['predecessor_terminal'],predecessor_full_poh_drain=ready['predecessor_poh'],predecessor_full_poh_completion=ready['predecessor_completion'],predecessor_invocation=terminal['invocation_id'],predecessor_terminal_path=ready['predecessor_terminal']['path'],predecessor_poh_path=ready['predecessor_poh']['path'],previous_profile=profile_ref,checkpoint_names=names,read_only_source_bindings=rows,argv=argv,environment={k:v.replace(str(OLD_ROOT),str(ROOT)) for k,v in old['environment'].items()},planning_basis=ref(V/'horizon230-99673304-following-handoff-dec10-v1/bank-prerequisites.json'),revision=bound(ref(BANK/'operator-source.json'))['revision'])
 plan['fixture']['native_prior_template']='/var/lib/jetstreamer/horizon230-99665644-stock-workerless-dec10-v1'
 return plan
if __name__=='__main__':
 assert __debug__ and len(sys.argv)==2
 print(json.dumps(finalize(sys.argv[1]),sort_keys=True,indent=2))
