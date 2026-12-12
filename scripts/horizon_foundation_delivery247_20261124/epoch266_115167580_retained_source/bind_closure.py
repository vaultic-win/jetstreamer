"""Metadata-only binding of accepted E266 closure; no host query or output payload read."""
from pathlib import Path
import hashlib,json,os,re,stat,sys
PLAN=Path(__file__).with_name('source-prospect.json')
PLAN_SHA='61518366a4fc316351e67d48d2eeb844eaf5adceadabfc986f7944a769a337f1'
PRODUCER='959a191fbefc4e09a9f068b90aeeb84a'
KEYS=('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','next_write_version','write_count')
def require(ok,why):
    if not ok:raise ValueError(why)
def read(r,copy=None):
    p=Path(copy or r['path']);s=p.lstat()
    require(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=32<<20,'metadata file identity')
    if copy is None:require(s.st_uid==0 and not s.st_mode&0o222,'immutable original receipt')
    raw=p.read_bytes();q=p.lstat()
    require((s.st_ino,s.st_dev,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_ino,q.st_dev,q.st_size,q.st_mtime_ns,q.st_ctime_ns),'metadata changed while reading')
    require(hashlib.sha256(raw).hexdigest()==r['sha256'],'metadata digest '+r['path'])
    return json.loads(raw)
def validate(refs,d,contract):
    VERIFIER=contract['verifier'];COLLECTOR=contract['collector']
    require(all(isinstance(x,str) and re.fullmatch('[a-f0-9]{32}',x) and x!='0'*32 for x in [VERIFIER,COLLECTOR]),'actual invocation bindings')
    require(len({PRODUCER,VERIFIER,COLLECTOR})==3,'distinct phases')
    for k in ('terminal','full_poh','strict_overlap','completion','drain','launch','closure','prior_source','profile','registration'):
        require(refs[k]==contract[k],'exact receipt reference '+k)
    t,f,s,c,v,l,z,prior,p,reg=[d[k] for k in ('terminal','full_poh','strict_overlap','completion','drain','launch','closure','prior_source','profile','registration')]
    require(t['schema']=='foundation-epoch266-115161723-retained-disk-terminal-v1' and t['epoch']==266 and t['unit']=='horizon-qualify-266-115161723-retained-disk-v1.service','terminal scope')
    require(t['state']=='checkpoint-verified' and t['failure'] is None and t['guard_drained'] and t['producer_drained'],'closed checkpoint')
    require(t['producer']['Result']=='success' and t['producer']['ExecMainStatus']=='0' and t['producer']['MainPID']==t['guard']['MainPID']=='0' and t['producer']['ControlGroup']==t['guard']['ControlGroup']=='','producer and guard drained')
    require(t['invocation_id']==t['producer']['InvocationID']==f['producer_invocation']==s['successor_invocation']==c['producer_invocation']==reg['invocation_id']==PRODUCER,'producer invocation')
    require((t['bootstrap_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(115133733,115133734,115161723,27990),'terminal extent')
    require(t['launch']==refs['registration'] and reg['profile']==refs['profile'] and reg['target_slot']==115161723 and p['prepared_source']==refs['prior_source'],'runtime source binding')
    out=t['private_output'];seam=out['terminal_checkpoint']
    require(set(seam)==set(KEYS) and seam==contract['expected_checkpoint'],'all ten actual seam fields')
    require(out['bootstrap_checkpoint']==contract['cold_checkpoint']==p['restored_bank_reference'] and out['native_manifest_complete_verified'],'cold checkpoint and manifest')
    require(seam['slot_complete'] is True and seam['next_write_version']==188292340613 and seam['write_count']==1558,'unmodified warm cursor')
    require(f['schema']=='foundation-epoch266-115161723-independent-private-poh-v1' and f['full_poh_verified'] and (f['positions'],f['blocks'],f['skipped_slots'])==(27990,22400,5590),'complete PoH')
    require(f['verifier_invocation']==v['verifier_invocation']==l['owner']['InvocationID']==VERIFIER,'verifier invocation')
    require(f['terminal']==l['terminal']==c['terminal']==s['successor']==refs['terminal'] and f['launch']==v['launch']==refs['launch'],'terminal/launch relationships')
    require(f['archive']==s['successor_archive']==out['archive'] and f['manifest']==out['manifest'],'output custody evidence')
    require(c['schema']=='foundation-epoch266-115161723-independent-private-full-and-overlap-v1' and c['full_poh']==refs['full_poh'] and c['strict_overlap']==refs['strict_overlap'] and c['strict_overlap_verified'] and c['overlap_positions']==21683,'combined verification')
    require(all(c[k]==value for k,value in f.items() if k!='schema'),'full receipt repeated fields')
    old=prior['closed_predecessor']
    require(s['schema']=='foundation-epoch266-115161723-strict-retained-overlap-v1' and s['epoch']==266 and s['strict_overlap_accepted'] and (s['first_slot'],s['last_slot'],s['positions'],s['blocks'],s['skipped_slots'])==(115133734,115155416,21683,17200,4483),'strict overlap extent')
    require(s['predecessor']==old['terminal'] and s['predecessor_full_poh']==old['completion'] and s['predecessor_verified_drain']==old['drain'] and s['predecessor_archive']==old['archive'] and s['successor_full_poh']==refs['full_poh'],'strict predecessor chain')
    require((s['raw_write_start'],s['raw_write_end_exclusive'])==(188195934302,188269652132) and re.fullmatch('[0-9a-f]{64}',s['normalized_sha256']) is not None,'strict raw cursor and digest')
    require(v['completion']==refs['completion'] and v['guarded_producer_closed'] and v['pid1_success_cursor'].startswith('s='),'verified drain')
    require(z['schema']=='foundation-strict-collector-reconciliation-v1' and z['epoch']==266 and (z['verified_positions'],z['overlap'])==(27990,21683),'independent collector scope')
    require(z['terminal']==refs['terminal'] and z['full_poh']==refs['full_poh'] and z['strict']==refs['strict_overlap'] and z['verification']==refs['drain'],'collector evidence')
    require(z['worker_invocation']==VERIFIER and z['collector_invocation']==COLLECTOR and json.loads(z['collector_record']['MESSAGE'])==refs['drain'],'collector invocation/result')
    for key,iid in [('worker_success',VERIFIER),('collector_end',COLLECTOR)]:
        event=z[key];require(event['_PID']=='1' and event['INVOCATION_ID']==iid and event['_BOOT_ID']==z['boot'] and event['MESSAGE_ID']=='7ad2d189f7e94e70a38c781354912448','PID1 success evidence')
    require(z['worker_success']['__CURSOR']==v['pid1_success_cursor'],'exact verifier success cursor')
    for key in ['worker_state','collector_state']:
        row=z[key];require(row['MainPID']==row['ControlPID']=='0' and row['ControlGroup']=='' and row['Result']=='success' and row['ExecMainStatus']=='0' and row['ActiveState']=='inactive','collector/verifier drain')
    require(all(x['publication_authorized'] is False for x in [t,f,s,c,v,z]),'private-only authority')
    return dict(schema='foundation-266-115167580-predecessor-closure-binding-v1',source_inputs=contract['source_inputs'],receipts={k:refs[k] for k in ('terminal','full_poh','strict_overlap','completion','drain','launch','closure')},actual_predecessor_checkpoint=seam,cold_checkpoint=out['bootstrap_checkpoint'],producer_invocation=PRODUCER,verifier_invocation=VERIFIER,all_ten_checkpoint_fields_required=True,strict_overlap_required_positions=27990,raw_write_start=188195934302,raw_write_end_exclusive=188292340613,output_custody_rechecked=False,successor_replay_admitted=False,publication_authorized=False)
def load(receipt_map):
    require(hashlib.sha256(PLAN.read_bytes()).hexdigest()==PLAN_SHA,'pinned source prospect')
    p=json.loads(PLAN.read_bytes());given=read(receipt_map)
    required=('terminal','full_poh','strict_overlap','completion','drain','launch','closure','prior_source','profile','registration')
    require(set(given)==set(required)|{'verifier','collector'},'exact receipt map keys')
    refs={k:given[k] for k in required}
    for k,pk in [('terminal','terminal'),('prior_source','prior_prospect'),('profile','profile'),('registration','registration')]:
        require(refs[k]==p[pk],'pinned predecessor '+k)
    base='/var/lib/jetstreamer/horizon266-115161723-retained-private-verification-v1/'
    for k,n in [('full_poh','poh-completion.json'),('strict_overlap','strict-overlap.json'),('completion','completion.json'),('drain','verified-drain.json'),('launch','launch.json')]:
        require(refs[k]['path']==base+n,'canonical predecessor receipt '+k)
    docs={k:read(r) for k,r in refs.items()}
    contract=dict(refs,expected_checkpoint=p['seam'],cold_checkpoint=p['cold'],verifier=given['verifier'],collector=given['collector'],source_inputs={'path':str(PLAN),'sha256':PLAN_SHA})
    return refs,docs,contract
if __name__=='__main__':
    require(__debug__ and len(sys.argv)==4,'usage: bind_closure.py EXACT_RECEIPT_MAP SHA256 NEW_OUTPUT')
    refs,docs,c=load({'path':sys.argv[1],'sha256':sys.argv[2]});result=validate(refs,docs,c);out=Path(sys.argv[3]);raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode()
    with out.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    fd=os.open(out.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    print(json.dumps(dict(path=str(out),sha256=hashlib.sha256(raw).hexdigest())))
