"""Read-only exact successful-v2 closure review; writes a draft only when requested."""
import argparse,hashlib,json,os,re,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
CONTRACT=json.loads((HERE/'contract.json').read_bytes())
PLAN=Path(CONTRACT['plan']['path']);PLAN_SHA=CONTRACT['plan']['sha256']
OUTPUT=PLAN.parent/'closure-binding-draft.json'
PRODUCER=CONTRACT['expected_producer'];VERIFIER=CONTRACT['expected_verifier']
PATHS={k:Path(v['path']) for k,v in CONTRACT['receipts'].items()}
KEYS=('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','next_write_version','write_count')
def encoded(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def equal(a,b):return json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
def read(path,immutable=True):
 p=Path(path);m=p.lstat();assert p.resolve()==p and stat.S_ISREG(m.st_mode) and m.st_nlink==1 and m.st_size<=32<<20,p
 if immutable:assert m.st_uid==0 and not m.st_mode&0o222,p
 b=p.read_bytes();n=p.lstat();assert (m.st_dev,m.st_ino,m.st_size,m.st_mtime_ns,m.st_ctime_ns)==(n.st_dev,n.st_ino,n.st_size,n.st_mtime_ns,n.st_ctime_ns)
 return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest()),json.loads(b)
def bound(r,immutable=True):
 actual,doc=read(r['path'],immutable);assert actual==r;return doc
def native_chain(plan,t):
 actual=[]
 for event in t['private_output']['native_events']:
  if 'historical checkpoint ' not in event['MESSAGE']:continue
  assert event['_SYSTEMD_INVOCATION_ID']==PRODUCER and event['_SYSTEMD_UNIT']==t['unit'] and event['_BOOT_ID']==t['boot_id'] and event['_EXE']==plan['node']['path'] and event['_UID']=='1000'
  c={}
  for item in event['MESSAGE'].split('historical checkpoint ',1)[1].split():
   k,v=item.split('=',1);k={'transactions':'transaction_count','complete':'slot_complete','writes':'write_count'}.get(k,k)
   assert k in KEYS and k not in c
   c[k]=v if k in ('bank_hash','accounts_hash','last_blockhash') else {'true':True,'false':False}[v] if k=='slot_complete' else int(v)
  assert set(c)==set(KEYS);actual.append(c)
 assert equal(actual,CONTRACT['checkpoint_chain']) and equal(actual,plan['checkpoint_chain'])
 assert equal(actual,[plan[k] for k in ('cold','earlier_intermediate','intermediate','seam')])
 return actual

def validate(refs,docs,plan,prior):
 assert refs==CONTRACT['receipts']==plan['accepted_predecessor']
 t,f,s,c,d,l=[docs[k] for k in ('terminal','full_poh','strict_overlap','completion','drain','launch')]
 assert t['schema']=='foundation-epoch230-99689371-retained-disk-terminal-v2' and t['unit']=='horizon-qualify-230-99689371-retained-disk-v2.service'
 assert t['state']=='checkpoint-verified' and t['failure'] is None and t['guard_drained'] is t['producer_drained'] is True
 assert t['producer']['InvocationID']==PRODUCER and t['producer']['Result']=='success' and t['producer']['ExecMainStatus']=='0'
 assert all(t[k]['MainPID']=='0' and t[k]['ControlGroup']=='' for k in ('producer','guard'))
 assert t['invocation_id']==f['producer_invocation']==s['successor_invocation']==c['producer_invocation']==PRODUCER
 assert (t['bootstrap_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(99665644,99665645,99689371,23727)
 assert f['schema']=='foundation-epoch230-99689371-independent-private-poh-v1' and f['full_poh_verified'] is True and (f['positions'],f['blocks'],f['skipped_slots'])==(23727,22500,1227)
 assert t['private_output']['native_manifest_complete_verified'] is True and equal(t['private_output']['bootstrap_checkpoint'],plan['cold'])
 seam=t['private_output']['terminal_checkpoint'];assert equal(seam,CONTRACT['checkpoint_chain'][-1]) and equal(seam,plan['seam']);native_chain(plan,t)
 assert c['schema']=='foundation-epoch230-99689371-independent-private-full-and-overlap-v1' and c['full_poh']==refs['full_poh'] and c['strict_overlap']==refs['strict_overlap'] and c['strict_overlap_verified'] is True and c['overlap_positions']==15540
 assert all(equal(c[k],v) for k,v in f.items() if k!='schema')
 assert c['terminal']==l['terminal']==s['successor']==f['terminal']==refs['terminal']
 assert s['successor_full_poh']==refs['full_poh'] and s['successor_archive']==f['archive']==t['private_output']['archive'] and f['manifest']==t['private_output']['manifest']
 old=prior['closed_predecessor']
 assert s['schema']=='foundation-epoch230-99689371-strict-retained-overlap-v1' and s['strict_overlap_accepted'] is True and (s['first_slot'],s['last_slot'],s['positions'],s['blocks'],s['skipped_slots'])==(99665645,99681184,15540,14700,840)
 assert s['predecessor']==old['terminal'] and s['predecessor_completion']==old['completion'] and s['predecessor_verified_drain']==old['drain'] and s['predecessor_full_poh']==old['full_poh'] and s['predecessor_archive']==prior['verified_archive']
 assert (s['raw_write_start'],s['raw_write_end_exclusive'])==(117325814527,117377034019) and s['normalized_sha256']=='68b9d72a238ef85a8690cddcda4852f5d141c9d83e510784cf31cbb44e455f28'
 assert d['completion']==refs['completion'] and d['launch']==refs['launch']==f['launch'] and d['verifier_invocation']==l['owner']['InvocationID']==f['verifier_invocation']==VERIFIER
 assert d['pid1_success_cursor'].startswith('s=') and d['guarded_producer_closed'] is True and all(v['publication_authorized'] is False for v in (t,f,s,c,d))
 expected=dict(first_slot=99665645,last_slot=99689371,positions=23727,blocks=22500,skips=1227,raw_write_start=117325814527,raw_write_end_exclusive=117404387187,all_record_fields_required=True,raw_write_translation=False)
 assert equal(plan['next_strict_scope'],expected)
 return seam

def review():
 plan=bound(CONTRACT['plan'],False);prior=bound(plan['prior_prospect']);docs={k:bound(r) for k,r in CONTRACT['receipts'].items()}
 seam=validate(CONTRACT['receipts'],docs,plan,prior)
 profile=bound(plan['profile']);reg=bound(plan['registration']);bank=bound(plan['bank']);custody=bound(plan['custody'])
 assert reg['invocation_id']==PRODUCER and reg['profile']==plan['profile'] and reg['bootstrap_custody']==plan['custody'] and reg['target_slot']==99689371
 assert profile['prepared_source']==plan['prior_prospect'] and profile['bootstrap_custody']==plan['custody'] and profile['bootstrap_bank_witness']==plan['bank']
 assert equal(bank['result']['checkpoint'],plan['cold']) and bank['result']['replay_entries_processed']==0 and bank['result']['comparison']['consensus_match'] is True and bank['guard_drained'] is bank['producer_drained'] is True
 assert equal(profile['expected_cold_bootstrap'],plan['cold']) and plan['cold']['write_count']==0 and plan['cold']['next_write_version']==117325814527
 assert equal(profile['required_warm_seam'],plan['intermediate']) and equal(prior['seam'],plan['intermediate']) and equal(prior['intermediate'],plan['earlier_intermediate'])
 for binding in profile['readonly_bindings']:
  assert all(equal(binding[k],v) for k,v in plan['input_bindings'][binding['kind']].items())
 assert custody['single_copy'] is custody['readback_drained'] is custody['producer_drained'] is True and custody['path']==plan['input_bindings']['bootstrap']['path'] and custody['sha256']==plan['input_bindings']['bootstrap']['sha256']
 return dict(schema='foundation-230-99698428-predecessor-closure-binding-v2',plan=CONTRACT['plan'],receipts=CONTRACT['receipts'],actual_predecessor_checkpoint=seam,required_checkpoint_chain=plan['checkpoint_chain'],required_strict_scope=plan['next_strict_scope'],producer_invocation=PRODUCER,verifier_invocation=VERIFIER,successor_replay_admitted=False,publication_authorized=False)

def main():
 cli=argparse.ArgumentParser();cli.add_argument('--draft-output',type=Path);args=cli.parse_args();assert __debug__
 body=review()
 if args.draft_output:
  assert args.draft_output==OUTPUT and not OUTPUT.exists()
  with OUTPUT.open('xb') as f:os.fchmod(f.fileno(),0o600);f.write(encoded(body))
  print(json.dumps(read(OUTPUT,False)[0]))
 else:print(json.dumps(dict(closure_review_passed=True,producer=PRODUCER,verifier=VERIFIER,operational_execution=False)))
if __name__=='__main__':main()
