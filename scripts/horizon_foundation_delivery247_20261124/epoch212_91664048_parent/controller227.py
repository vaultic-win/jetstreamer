"""Exact live227 controller identity only; preserve every native capacity byte."""
import copy,hashlib,json,os,stat,subprocess
from pathlib import Path
BINDING_SHA='2820d8759ce28c14c9e85a8127236991d83099f981b33dcde952fd11911059ff'
OWNER_FIELDS=['ActiveState','AllowedCPUs','ControlGroup','InvocationID','MainPID','MemoryMax','MemorySwapMax']
def reference(p,immutable=True):
 p=Path(p);m=p.lstat();assert p.resolve()==p and stat.S_ISREG(m.st_mode) and m.st_uid==0 and m.st_nlink==1 and (not immutable or not m.st_mode&0o222)
 with p.open('rb') as f:
  before=os.fstat(f.fileno());digest=hashlib.file_digest(f,'sha256').hexdigest();after=os.fstat(f.fileno())
 ids=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 assert ids(before)==ids(after)==ids(p.lstat())
 return {'path':str(p),'sha256':digest}
def bound(r):
 assert reference(r['path'])==r and Path(r['path']).stat().st_size<16<<20
 return json.loads(Path(r['path']).read_bytes())
def configuration():
 p=Path(__file__).resolve().parent/'controller227-binding.json';return bound({'path':str(p),'sha256':BINDING_SHA})
def ticks(p):return int((p/'stat').read_text().rsplit(')',1)[1].split()[19])
def capture(c):
 control=bound(c['controller_launch']);launch=bound(c['producer_launch']);plan=bound(c['launch_plan']);release=bound(c['native_release']);native=bound(c['native_acceptance']);delivery=bound(c['delivery_booking'])
 assert control['unit']==c['controller_unit'] and control['owner']==c['controller_owner'] and control['process_start_ticks']==c['controller_start_ticks'] and control['plan']==c['launch_plan'] and control['publication_authorized'] is False
 assert launch['controller_launch']==c['controller_launch'] and launch['launch_plan']==c['launch_plan'] and launch['unit']==c['producer_unit'] and launch['invocation_id']==c['producer_invocation']
 assert plan['launcher']==c['launcher'] and plan['native_release']==c['native_release'] and plan['accepted_controls']['native']==c['native_acceptance']
 assert release['build']==c['native_acceptance'] and release['roster']==c['roster']==native['artifact'] and native['tests_passed'] and native['pid1_success']
 assert all(native['source_hashes'].get(p)==d for p,d in c['compiled_source_hashes'].items())
 assert reference(c['launcher']['path'])==c['launcher'] and delivery['guard_memory_allowance']==c['delivery_guard_memory_bytes']
 pid=c['controller_owner']['MainPID'];p=Path('/proc')/pid;before=ticks(p)
 row=dict(x.split('=',1) for x in subprocess.check_output(['/usr/bin/systemctl','show',c['controller_unit'],'--property='+','.join(OWNER_FIELDS)],text=True).strip().splitlines())
 cmd=(p/'cmdline').read_bytes().split(b'\0');assert cmd[-1]==b'';cmd=[os.fsdecode(v) for v in cmd[:-1]]
 status=dict(x.split(':',1) for x in (p/'status').read_text().splitlines() if ':' in x)
 exe=Path(os.readlink(p/'exe'));assert exe==Path(c['interpreter']['path']) and reference(exe,False)==c['interpreter']
 env=(p/'environ').read_bytes().split(b'\0');invocations=[v.split(b'=',1)[1].decode() for v in env if v.startswith(b'INVOCATION_ID=')]
 e=dict(owner=row,process_start_ticks=before,end_start_ticks=ticks(p),argv=cmd,cgroup=(p/'cgroup').read_text(),cpus=sorted(os.sched_getaffinity(int(pid))),uids=status['Uid'].split(),invocations=invocations,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''),interpreter=c['interpreter'])
 assert reference(c['controller_launch']['path'])==c['controller_launch'] and reference(c['producer_launch']['path'])==c['producer_launch']
 return e
def policy(census,e,c):
 assert census['schema']=='foundation-active-capacity-census-v1'
 assert c['controller_memory_bytes']==512<<20 and c['controller_owner']['MemoryMax']==str(512<<20) and c['controller_owner']['AllowedCPUs']=='37'
 assert e['owner']==c['controller_owner'] and e['owner']['ActiveState']=='active'
 assert e['process_start_ticks']==e['end_start_ticks']==c['controller_start_ticks']
 assert e['argv']==c['argv'] and e['cgroup']=='0::/system.slice/'+c['controller_unit']+'\n'
 assert e['cpus']==[37] and e['uids']==['0']*4 and e['invocations']==[c['controller_owner']['InvocationID']]
 assert e['boot_id']==c['boot_id'] and e['interpreter']==c['interpreter']
 assert c['controller_unit'] not in census['owners']
 assert sorted(census['owners'])==c['owner_names'] and sorted(census['periodic_guards'])==c['guard_keys']==['227','253','256']
 assert census['active_diagnostic_227_registration']==c['producer_launch']
 producer=census['owners'][c['producer_unit']]
 assert producer['systemd']['InvocationID']==c['producer_invocation'] and producer['systemd']['MainPID']==str(c['producer_pid']) and producer['process_start_ticks']==c['producer_start_ticks']
 cap=census['capacity'];assert cap['candidate_total_memory_bytes']==0 and cap['pending_suffix226_memory_bytes']==0
 assert not census['frozen_bank_probes'] and not census['verification_handoffs']
 assert cap['delivery_booking']==c['delivery_booking']
 reserve=cap['host_total_memory_bytes']//10+c['delivery_guard_memory_bytes']+(len(census['periodic_guards'])<<30)+c['controller_memory_bytes']
 assert cap['combined_host_and_periodic_memory_reserve_bytes']==reserve
 limits=[int(v['systemd']['MemoryMax']) for v in census['owners'].values()]
 currents=[v['memory_current_bytes'] for v in census['owners'].values()]
 assert all(0<=used<=limit for used,limit in zip(currents,limits))
 assert cap['required_hard_memory_bytes']==reserve+sum(limits)
 assert cap['required_remaining_memory_bytes']==reserve+sum(limit-used for limit,used in zip(limits,currents))
 projected=copy.deepcopy(census);projected['owners'][c['controller_unit']]={'systemd':copy.deepcopy(e['owner']),'process_start_ticks':e['process_start_ticks']}
 assert projected['capacity']==census['capacity']
 assert {k:v for k,v in projected.items() if k!='owners'}=={k:v for k,v in census.items() if k!='owners'}
 assert {k:v for k,v in projected['owners'].items() if k!=c['controller_unit']}==census['owners']
 return projected,dict(unit=c['controller_unit'],controller_launch=c['controller_launch'],producer_launch=c['producer_launch'],launch_plan=c['launch_plan'],launcher=c['launcher'],native_acceptance=c['native_acceptance'],identity=e,already_reserved_bytes=c['controller_memory_bytes'],added_memory_bytes=0,added_disk_bytes=0,native_capacity_unchanged=True,exact_original_owner_set=c['owner_names'])
def projected(census):
 c=configuration();e=capture(c);p,w=policy(census,e,c);return p,w

def recheck(w):
 c=configuration();assert capture(c)==w['identity']
