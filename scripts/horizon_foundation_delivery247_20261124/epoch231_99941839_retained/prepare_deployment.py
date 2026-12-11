"""Prepare immutable retained231 replay metadata; never seal, sample, or start services."""
import argparse,copy,hashlib,json,os,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
STATE=V/'horizon231-99941839-retained-runtime-dec11-v1'
NAMESPACE=V/'horizon231-99941839-retained-namespace-dec11-v1'
UNIT='horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service'
ROOT=Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99941839-retained-dec11-v1')
GUARD=dict(path=str(V/'horizon251-published-guard-20261118-v1/horizon251-standalone-guard'),sha256='938889f9dcca0b4bf271cf8c2cbad985edc3d841f944d132f1e96c8fad81386d')
NAMESPACE_SHA='e70f08d3c850087c519e2ca4a75cd93bc766d507740cc8fa9bb3de8fcd14ab93'
def encoded(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def bound(r):
 p=Path(r['path']);s=p.lstat();assert p.resolve()==p and p.is_file() and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1
 assert ref(p)==r;return json.loads(p.read_bytes())
def validate_candidate(p,c):
 assert p['schema']=='foundation-epoch231-adjacent-runtime-profile-v1'
 assert (p['epoch'],p['first_slot'],p['last_slot'],p['positions'],p['blocks'],p['skips'])==(231,99919375,99941839,22465,20700,1765)
 assert p['strict_overlap_required_positions']==15114 and p['checkpoint_slots']==[99919374,99926737,99934488,99941839]
 assert p['unit']==UNIT and p['run_root']==str(ROOT) and p['state_dir']==str(STATE)
 assert p['namespace']==dict(path=str(NAMESPACE/'completion.json'),sha256=NAMESPACE_SHA)
 assert p['namespace']==c['namespace'] and c['namespace_verified'] is True
 assert p['node']['sha256']==c['checked']['parent']['sha256'] and p['worker']['sha256']==c['checked']['worker']['sha256']
 assert p['candidate_only'] and p['namespace_verified'] and p['consumer_qualification_pending']
 assert p['guard_qualified'] is p['replay_admitted'] is p['publication_authorized'] is False
 assert p['properties']==dict(AllowedCPUs='0-5',MemoryMax=str(192<<30),MemorySwapMax='0',RuntimeMaxSec='32400')
 assert p['producer_cpus']=='0-5' and p['guard_cpu']==7 and p['watcher_cpu']==9
 assert p['scratch_tmpfs_bytes']==96<<30 and p['guarded_whole_tree_cap_bytes']==16<<30
 assert p['receipt_disk_bytes']==128<<20 and p['control_memory_bytes']==2<<30 and p['guard_ram_bytes']==1<<30
 assert p['guard']==GUARD

def validate_cpu_reassignment(before,after):
 assert set(before)==set(after)
 assert (before['producer_cpus'],before['guard_cpu'],before['watcher_cpu'],before['exclusive_cpus'])==('0-5',7,9,'0-5,7,9,64-69,71,73')
 assert (after['producer_cpus'],after['guard_cpu'],after['watcher_cpu'],after['exclusive_cpus'])==('0-5',7,6,'0-7,64-71')
 assert {key for key in before if after[key]!=before[key]}=={'watcher_cpu','exclusive_cpus'}

def runtime_cpu_profile(p):
 # The genuine namespace candidate records the historical proposed watcher on9.
 # Only the later out-of-namespace watcher/admin placement changes; the fixture
 # on7, producer0-5, every executable/input/mount and all envelopes stay exact.
 assert (p['producer_cpus'],p['guard_cpu'],p['watcher_cpu'],p['exclusive_cpus'])==('0-5',7,9,'0-5,7,9,64-69,71,73')
 result=copy.deepcopy(p);result.update(watcher_cpu=6,exclusive_cpus='0-7,64-71')
 validate_cpu_reassignment(p,result)
 return result

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('candidate_ready');a.add_argument('candidate_ready_sha');a.add_argument('--stage',type=Path,required=True);a.add_argument('--metadata-only',action='store_true');args=a.parse_args()
 assert os.geteuid()==0 and __debug__
 ready=bound(dict(path=args.candidate_ready,sha256=args.candidate_ready_sha));p=bound(ready['candidate_profile']);validate_candidate(p,ready)
 ns=bound(p['namespace']);layout=bound(p['adjacent_layout']);request=bound(ready['request']);assert ns['layout']==p['adjacent_layout'] and ns['request']==ready['request']
 assert ns['cgroup_drained'] and ns['mount_drained'] and ns['fixture']['replay_started'] is False
 assert ns['fixture']['images']==layout['images'] and layout['images']==dict(node=p['node'],worker=p['worker'])
 assert ref(GUARD['path'])==GUARD
 stage=args.stage;assert stage.is_absolute() and not stage.exists();stage.mkdir(mode=0o700)
 members=[]
 def save(name,value,mode=0o444):
  raw=value if isinstance(value,bytes) else encoded(value);target=stage/name
  with target.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
  r=dict(path=str(STATE/name),sha256=hashlib.sha256(raw).hexdigest());members.append(dict(name=name,source=str(target),sha256=r['sha256'],mode=mode));return r
 ad=bound(ns['admission']);census=bound(ad['fit']);floor=census['capacity']['guard_floor_bytes'];assert type(floor)is int and floor>0
 plan=dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',filesystem='/',invocation_id='a'*32,unit=UNIT,worker_root=str(ROOT),maximum_root_physical_bytes=16<<30,maximum_worker_vmas=3500000,minimum_free_bytes=floor,receipt_directory=str(STATE/'guard-receipts'))
 planref=save('static-guard-plan.json',plan)
 result=subprocess.run([GUARD['path'],str(stage/'static-guard-plan.json'),'--plan-sha256',planref['sha256'],'--self-sha256',GUARD['sha256'],'--validate-plan-only'],check=True,capture_output=True,text=True,timeout=20)
 validation=json.loads(result.stdout);assert validation['validated'] and validation['unit']==UNIT and validation['plan_sha256']==planref['sha256'] and validation['self_sha256']==GUARD['sha256']
 assert validation['resource_samples_taken']==0 and all(validation[x] is False for x in ['protective_guard_proven','producer_signaled','replay_launch_authorized','remote_mutations','r2_mutations'])
 vr=save('static-guard-validation.json',validation)
 prep=dict(schema='foundation-epoch231-99941839-retained-static-guard-preparation-v1',namespace=p['namespace'],layout=p['adjacent_layout'],guard=GUARD,guard_plan=planref,guard_validation=vr,capacity_floor_source=ad['fit'],home_output_cap_bytes=16<<30,scratch_no_swap_bytes=96<<30,profile_bound_to_invocation=False,replay_admitted=False,publication_authorized=False)
 pr=save('static-guard-preparation.json',prep)
 profile=runtime_cpu_profile(p);profile.update(runtime_guard=pr,static_guard_plan=planref,source_request=ready['request'],runtime_candidate=ready['candidate_profile'],candidate_ready=dict(path=args.candidate_ready,sha256=args.candidate_ready_sha),helper=request['helper'],helper_acceptance=request['helper_acceptance'],expected_terminal_blockhash=bound(p['source'])['blocks']['terminal']['blockhash'],expected_terminal_accounts_hash='6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi')
 profile_ref=save('profile.json',profile)
 preflight=dict(schema='foundation-epoch231-99941839-retained-static-preflight-v1',profile=profile_ref,namespace=p['namespace'],layout=p['adjacent_layout'],request=ready['request'],candidate_ready=dict(path=args.candidate_ready,sha256=args.candidate_ready_sha),guard_qualification=pr,epoch=231,first_slot=99919375,last_slot=99941839,positions=22465,blocks=20700,skips=1765,strict_overlap_required_positions=15114,worker_execution=False,production_admission=False,publication_authorized=False)
 preflight_ref=save('preflight.json',preflight)
 for name in ([] if args.metadata_only else ['launch.py','seal_dispatch.py','prepare_deployment.py','prepare_verification.py','finish_controls.py']):
  save(name,(HERE/name).read_bytes())
 deployment=stage/'deployment-plan.json'
 with deployment.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(encoded(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(STATE),members=members)));f.flush();os.fsync(f.fileno())
 result=dict(profile=profile_ref,preflight=preflight_ref,guard_qualification=pr,deployment_plan=ref(deployment),source_qualification_pending=True,sealed=False,replay_admitted=False,publication_authorized=False)
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
