"""Bind the terminal already reserved by the accepted retained231 native route."""
from pathlib import Path
import hashlib,json,os,stat,subprocess
STATE=Path('/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1')
UNIT='epoch231-99941839-retained-terminal-dec11-v1.service'
PRODUCER='horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service'
PROFILE='008bbedcd906ac680fab03f2ed9cbb96422d441f37d3195e0089c0228de95151'
ARTIFACT='84092b32aaec34c484ca3d91a6072e0846419a9775f99256167564c362d95c51'
COLLECTOR='a2c1867776cf55e5df5c9383e9627c9343fbad4f42b91df60021ae589f454209'
ARTIFACT_PATH='/var/lib/jetstreamer/horizon231-99941839-retained-controls-collector-build-dec11-v3/output/horizon266-overlap-compare'
COLLECTOR_PATH='/var/lib/jetstreamer/horizon231-99941839-retained-controls-collector-build-dec11-v3/accepted-build.json'
LEGACY={'253':'horizon-qualify-253-singleton-v1.service','256':'horizon-qualify-256-singleton-v1.service'}
FIELDS=('Id','LoadState','Job','ActiveState','SubState','MainPID','InvocationID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','NRestarts','Restart','KillMode','Delegate','Result')
def ref(p):
 p=Path(p)
 with p.open('rb') as f:return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
def bound(r):
 p=Path(r['path']);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222
 assert ref(p)==r;return json.loads(p.read_bytes())
def reserved_control(census,delivery):
 cap=census['capacity'];guards=census['periodic_guards'];owners=census['owners']
 # This bounded supplemental route is for retained231 plus the preserved
 # legacy253/256 lanes. Refuse a changed fleet shape rather than infer credit.
 assert '231' in guards and set(guards)<=set(LEGACY)|{'231'}
 expected={PRODUCER}|{LEGACY[e] for e in guards if e in LEGACY}
 assert set(owners)==expected and UNIT not in owners
 for epoch,g in guards.items():
  unit=PRODUCER if epoch=='231' else LEGACY[epoch]
  assert g['producer']==owners[unit]['systemd']
 assert not census['frozen_bank_probes'] and not census['verification_handoffs']
 assert cap['candidate_total_memory_bytes']==0 and cap['active_restore_266_additional_memory_bytes']==0
 assert delivery['guard_memory_allowance']==8<<30
 # Native source: headroom + delivery guards + one guard per live replay
 # + retained231.control_memory(). This exact source reserves the full2GiB
 # while its terminal is outside flat owners, in BOTH hard and remaining RAM.
 base=cap['host_total_memory_bytes']//10+cap['pending_suffix226_memory_bytes']
 base+=delivery['guard_memory_allowance']+(len(guards)<<30)+(2<<30)
 assert cap['combined_host_and_periodic_memory_reserve_bytes']==base,'terminal reserve missing or unknown additional control'
 caps=sum(int(row['systemd']['MemoryMax']) for row in owners.values())
 remaining=0
 for row in owners.values():
  memory=int(row['systemd']['MemoryMax']);current=row['memory_current_bytes']
  assert isinstance(current,int) and 0<=current<=memory
  remaining+=memory-current
 assert cap['required_hard_memory_bytes']==base+caps
 assert cap['required_remaining_memory_bytes']==base+remaining
 return dict(combined_reserve_bytes=base,delivery_guard_bytes=delivery['guard_memory_allowance'],live_guard_bytes=len(guards)<<30,native_control_reservation_bytes=2<<30,additional_ram_bytes=0)
def validate(census,claim,proof,actual,argv,delivery):
 registration=census['active_hourly_231_registration']
 assert registration['path']==str(STATE/'cadence-registration.json') and proof['registration']==registration
 assert claim['schema']=='jetstreamer-historical-performance-launch-receipt-v1' and claim['epoch']==231 and claim['launched'] is True and claim['unit']==PRODUCER
 assert claim['profile']=={'path':str(STATE/'profile.json'),'sha256':PROFILE}
 producer=census['owners'][PRODUCER]['systemd']
 assert producer['InvocationID']==claim['invocation_id'] and producer['MainPID']==str(claim['main_pid'])
 assert proof['schema']=='foundation-epoch231-hourly-terminal-watcher-v1' and proof['unit']==UNIT and proof['publication_authorized'] is False
 assert proof['artifact']=={'path':ARTIFACT_PATH,'sha256':ARTIFACT} and proof['acceptance']=={'path':COLLECTOR_PATH,'sha256':COLLECTOR}
 assert proof['watcher']=={k:actual[k] for k in ('ActiveState','InvocationID','MainPID')}
 assert all(actual[k]==v for k,v in {'Id':UNIT,'LoadState':'loaded','Job':'','ActiveState':'active','SubState':'running','AllowedCPUs':'6','MemoryMax':str(2<<30),'MemorySwapMax':'0','ControlGroup':'/system.slice/'+UNIT,'NRestarts':'0','Restart':'no','KillMode':'control-group','Delegate':'no','Result':'success'}.items())
 assert len(actual['InvocationID'])==32 and all(x in '0123456789abcdef' for x in actual['InvocationID']) and int(actual['InvocationID'],16)>0 and int(actual['MainPID'])>1
 assert argv==b'\0'.join([proof['artifact']['path'].encode(),b'monitor-hourly231-99941839-retained-terminal',registration['sha256'].encode(),b''])
 accounting=reserved_control(census,delivery)
 return {'unit':UNIT,'systemd':actual,**accounting,'additional_disk_bytes':0}
def observe(census):
 if not census.get('active_hourly_231_registration'):return {}
 claim=bound(census['active_hourly_231_registration']);delivery=bound(census['capacity']['delivery_booking']);proof_ref=ref(STATE/'terminal-watcher.json');proof=bound(proof_ref)
 actual=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','show',UNIT,'--property='+','.join(FIELDS)],text=True).splitlines())
 p=Path('/proc')/actual['MainPID'];ticks=(p/'stat').read_text().rsplit(')',1)[1].split()[19]
 row=validate(census,claim,proof,actual,(p/'cmdline').read_bytes(),delivery)
 image=Path(proof['artifact']['path']);assert ref(image)==proof['artifact'] and (p/'exe').samefile(image)
 acceptance=bound(proof['acceptance']);assert acceptance['artifact']==proof['artifact'] and acceptance['tests_passed'] is True and acceptance['pid1_success'].startswith('s=')
 assert (p/'cgroup').read_text().strip()=='0::/system.slice/'+UNIT
 cg=Path('/sys/fs/cgroup/system.slice')/UNIT
 assert (cg/'memory.max').read_text().strip()==str(2<<30) and (cg/'memory.swap.max').read_text().strip()=='0'
 assert int(actual['MainPID']) in {int(v) for v in (cg/'cgroup.procs').read_text().split()}
 assert int((cg/'memory.current').read_text().strip())<=2<<30
 assert os.sched_getaffinity(int(actual['MainPID']))=={6}
 assert (p/'stat').read_text().rsplit(')',1)[1].split()[19]==ticks
 assert ref(STATE/'terminal-watcher.json')==proof_ref
 assert bound(census['active_hourly_231_registration'])==claim and bound(census['capacity']['delivery_booking'])==delivery
 row.update(proof=proof_ref,registration=census['active_hourly_231_registration'],process_start_ticks=ticks)
 return {UNIT:row}
