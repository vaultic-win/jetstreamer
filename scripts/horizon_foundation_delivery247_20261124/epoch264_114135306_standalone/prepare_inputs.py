"""Prepare seven held inputs, then bind only a genuine successor Bank drain.

Pure metadata construction does not restore, launch, census, scan payloads or deploy.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess

BASE=Path('/var/lib/jetstreamer')
BANK=BASE/'horizon264-114135306-frozen-bank-dec10-v1'
PREP=BASE/'horizon264-114135306-replay-preparation-dec10-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114135306-standalone-v1')
OLD_ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114128536-standalone-v1')
SOURCE=BASE/'horizon264-114135306-next-source-dec10-v1/source-proposal.json'
SOURCE_SHA='6e928cfb3a292ccfa6b1dccf825fc6636cb61553bf5295df13255a0e47f1c6f3'
CUSTODY=BASE/'horizon264-114128536-direct-bootstrap-intake-dec10-v1/custody.json'
CUSTODY_SHA='03f83850bf0015d9fdbae62d1903c7a0fbffcb8b032507e54073eb460422ff90'
PRIOR=BASE/'horizon264-114128536-replay-preparation-dec10-v1/prospective-inputs.json'
PRIOR_SHA='36af029326ce7b16b503efb93eee9c1258d6c0a504be996946b711c285b03b69'
REFS={
 'predecessor_terminal':{'path':str(BASE/'horizon264-114128536-standalone-disk-v1/terminal.json'),'sha256':'1e2bc944ec726612288ea7ead70671488275484f6030290765f274f0ea0e4391'},
 'predecessor_full_poh_drain':{'path':str(BASE/'horizon264-114128536-standalone-private-verification-v1/verified-drain.json'),'sha256':'96feeec8fa08609a66c2594ee3f16f963b04dc0d60c6107917f9f8db9eea9b9b'},
 'predecessor_full_poh_completion':{'path':str(BASE/'horizon264-114128536-standalone-private-verification-v1/completion.json'),'sha256':'94f6a4b5249fdb316e532e5db6a61864b83f49978a41424370adbe23e698dc78'},
 'previous_profile':{'path':str(BASE/'horizon264-114128536-standalone-disk-v1/profile.json'),'sha256':'4a6f83dd39037a42af0e0103ebc6f5466a8b610d7941d2d87aaf4b57e16ad79f'}}
FIELDS=('device','inode','size','mtime_ns','ctime_ns')
def ref(path):
 p=Path(path)
 with p.open('rb') as f:return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
def load(r):
 p=Path(r['path']);before=p.lstat()
 assert p.resolve()==p and stat.S_ISREG(before.st_mode) and before.st_uid==0 and before.st_nlink==1 and not before.st_mode&0o022
 raw=p.read_bytes();after=p.lstat()
 assert hashlib.sha256(raw).hexdigest()==r['sha256'] and (before.st_dev,before.st_ino,before.st_size,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_ctime_ns)
 return json.loads(raw)
def identity(path):
 p=Path(path);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
 return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)
def encoded(d):return (json.dumps(d,indent=2,sort_keys=True)+'\n').encode()
def static_inputs():
 old=load({'path':str(PRIOR),'sha256':PRIOR_SHA});s=load({'path':str(SOURCE),'sha256':SOURCE_SHA});c=load({'path':str(CUSTODY),'sha256':CUSTODY_SHA})
 assert (s['epoch'],s['bootstrap_slot'],s['first_slot'],s['last_slot'],s['positions'],s['finalized_blocks'],s['skipped_slots'],s['indexed_bytes'])==(264,114128536,114128537,114135306,6770,6300,470,7206820982)
 assert s['raw_index_census_verified'] and s['fresh_gcs_metadata_authenticated'] and s['finalized_rpc_census_checked']
 assert c['source']['sha256']==SOURCE_SHA and load(c['source'])==s and c['producer_drained'] and c['readback_drained'] and c['single_copy'] and c['mounts_created'] is False
 assert (c['slot'],c['generation'],c['bytes'],c['sha256'])==(114128536,1641252998165930,15549422023,'a56c59035e28bcc06b0b834ff1cf0d00268de6a03a6d64da91f3a4dfa01f100a')
 assert identity(c['path'])=={k:(c['bytes'] if k=='size' else c[k]) for k in FIELDS}
 st=Path(c['path']).lstat();assert (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(0,1000,0o440)
 meta=s['input_metadata']['bootstrap'];assert (meta['generation'],meta['size'],meta['crc32c_hash'],meta['md5_hash'])==('1641252998165930',c['bytes'],c['crc32c_base64'],c['md5_base64'])
 p=copy.deepcopy(old)
 translate=lambda value:value.replace(str(OLD_ROOT),str(ROOT))
 p.update(schema='foundation-264-114135306-prospective-inputs-v1',first=114128537,last=114135306,bootstrap_slot=114128536,positions=6770,blocks=6300,skips=470,indexed_bytes=7206820982,
  source={'path':str(SOURCE),'sha256':SOURCE_SHA},bootstrap_custody={'path':str(CUSTODY),'sha256':CUSTODY_SHA},**REFS)
 p.pop('bootstrap_bank_witness');p.pop('guarded_probe_launch')
 rows=[]
 for prior in old['read_only_source_bindings']:
  row=dict(prior,destination=translate(prior['destination']))
  if row['kind']=='bootstrap':
   row={k:c[k] for k in ('path','sha256','device','inode','mtime_ns','ctime_ns','mode','uid','gid')}
   row.update(kind='bootstrap',size=c['bytes'],destination=str(ROOT/'input'/Path(c['path']).name))
  assert identity(row['path'])=={k:row[k] for k in FIELDS}
  rows.append(row)
 assert len(rows)==7
 p['read_only_source_bindings']=rows
 ranges=load(old['slot_ranges']);ranges['entries']=[dict(r,path=translate(r['path'])) for r in ranges['entries']]
 p['slot_ranges']={'path':str(PREP/'slot-ranges-override.json'),'sha256':hashlib.sha256(encoded(ranges)).hexdigest()}
 p['checkpoint_names']=ref(SOURCE.parent/'epoch-hashes.txt')
 assert Path(p['checkpoint_names']['path']).read_text().splitlines()==[Path(s['input_metadata'][k]['name']).name for k in ('bootstrap','terminal')]
 p['environment']={k:translate(v) for k,v in old['environment'].items()}
 p['environment']['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST']=p['slot_ranges']['path']
 p['environment']['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256']=p['slot_ranges']['sha256']
 snapshot=next(r['destination'] for r in rows if r['kind']=='bootstrap')
 p['argv']=[p['node']['path'],'264',str(ROOT/'ledger'),'--verify','--snapshot-archive='+snapshot,'--epoch-hashes='+p['checkpoint_names']['path'],'--qualification-end-slot=114135306','--horizon-output='+str(ROOT/'output/epoch-264-slots-114128537-114135306.jet'),'--replay-scratch='+str(ROOT/'scratch')]
 for k in ('node','worker'):assert ref(p[k]['path'])==p[k]
 for r in REFS.values():load(r)
 p['pending']=['actual zero-entry Bank comparison and physical drain','new seven-input kernel denied-worker namespace and drain','new runtime/consumer qualification','root fresh replay fit and admission']
 p['production_admitted']=p['publication_authorized']=False
 return p,ranges

def finalize(bank_sha):
 p,ranges=static_inputs()
 bank_ref={'path':str(BANK/'verified-drain.json'),'sha256':bank_sha};b=load(bank_ref)
 assert b['producer_drained'] and b['guard_drained'] and b['publication_authorized'] is False
 assert b['scope']['path']==str(BANK/'scope.json') and b['launch']['path']==str(BANK/'launch.json')
 scope=load(b['scope']);launch=load(b['launch']);owner=launch['owner']
 preparer=BANK/'prepare_scope.py';st=preparer.lstat()
 assert preparer.resolve()==preparer and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
 assert ref(preparer)==scope['scope_preparer']==scope['check_bank_output'], 'Bank preparer source binding'
 helper=runpy.run_path(str(preparer));expected=helper['scope']()
 for k in ('root','unit','reference','bindings','worker_source','worker_sha256','protected_inputs'):assert scope[k]==expected[k],k
 assert owner['Id']==expected['unit'] and re.fullmatch('[0-9a-f]{32}',owner['InvocationID'])
 old=load(expected['protected_inputs']['prior_bank'])
 comparison=helper['compare'](b['result'],scope,old['result'],owner['InvocationID'])
 assert b['cursor_comparison']==comparison
 for k,protect in [('source','source'),('bootstrap_custody','intake'),('predecessor_terminal','terminal'),('predecessor_full_poh_drain','drain'),('predecessor_full_poh_completion','completion'),('previous_profile','producer_profile')]:assert p[k]==expected['protected_inputs'][protect],k
 event=json.loads(subprocess.check_output(['journalctl','-b','--cursor',b['pid1_success_cursor'],'-n','1','-o','json','--no-pager'],text=True))
 assert event['_PID']=='1' and event['INVOCATION_ID']==owner['InvocationID'] and event['UNIT']==owner['Id'] and event['__CURSOR']==b['pid1_success_cursor'] and event['MESSAGE'].endswith('Deactivated successfully.')
 for unit in (owner['Id'],owner['Id'].removesuffix('.service')+'-guard.service'):
  props=subprocess.check_output(['systemctl','show',unit,'--property=MainPID,ControlPID,Job,ControlGroup'],text=True)
  assert dict(line.split('=',1) for line in props.splitlines())==dict(MainPID='0',ControlPID='0',Job='',ControlGroup='')
  assert not Path('/sys/fs/cgroup/system.slice',unit).exists()
 p.update(bootstrap_bank_witness=bank_ref,guarded_probe_launch=b['launch'])
 p['pending']=p['pending'][1:]
 return p,ranges

if __name__=='__main__':
 import sys
 assert __debug__ and os.geteuid()==0 and len(sys.argv)==2
 plan,ranges=finalize(sys.argv[1]);print(json.dumps({'prospective_inputs':plan,'slot_ranges':ranges},indent=2,sort_keys=True))
