"""Prepare the exact unused runtime CPU repair; no sealing, census or services."""
import argparse,hashlib,json,os,runpy,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
STATE=Path('/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1')
VERIFY=Path('/var/lib/jetstreamer/horizon231-99941839-retained-private-verification-v1')
OLD_PROFILE='8e5483b90cd1ae12e90c15ef53057bfd617bc094cc5a9f6aac23dd5f8cfd3cab'
OLD_PREFLIGHT='9cdbad04140936626ba086717775503934ef3dc9a3e5cc48b2233b10b700f766'
NEW_PROFILE='008bbedcd906ac680fab03f2ed9cbb96422d441f37d3195e0089c0228de95151'
NEW_PREFLIGHT='2d9c568a576bc81002f8bdef2ba9d64dcd0d7440aaa45c51343f05277eb9e47a'
CENSUS=Path('/var/lib/jetstreamer/horizon262-foundation-roster-231-retained-fleet-compile-1796995363718255537/roster.json')
CENSUS_SHA='cf098dbfe87602456a837bda521282fc560a15e480be28607b7d8622a2d1edb6'
def encoded(x):return (json.dumps(x,indent=2,sort_keys=True)+'\n').encode()
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def snapshot(p):
 s=p.lstat();assert p.resolve()==p and s.st_uid==0 and s.st_gid==0 and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and not s.st_mode&0o222
 return dict(reference=ref(p),device=s.st_dev,inode=s.st_ino,bytes=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns,mode=stat.S_IMODE(s.st_mode))
def directory(p):
 s=p.lstat();assert p.resolve()==p and stat.S_ISDIR(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022
 return dict(path=str(p),device=s.st_dev,inode=s.st_ino,members={x.name:snapshot(x) for x in sorted(p.iterdir())})
def cpu_mask(s):
 out=set()
 for word in s.split(','):
  a,_,b=word.partition('-');out.update(range(int(a),int(b or a)+1))
 return out
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--stage',required=True,type=Path);args=a.parse_args()
 assert os.geteuid()==0 and __debug__ and args.stage.is_absolute() and not args.stage.exists()
 assert ref(STATE/'profile.json')['sha256']==OLD_PROFILE and ref(STATE/'preflight.json')['sha256']==OLD_PREFLIGHT
 assert ref(CENSUS)['sha256']==CENSUS_SHA
 old=json.loads((STATE/'profile.json').read_bytes());preflight=json.loads((STATE/'preflight.json').read_bytes())
 prep=runpy.run_path(str(HERE/'prepare_deployment.py'));profile=prep['runtime_cpu_profile'](old)
 assert hashlib.sha256(encoded(profile)).hexdigest()==NEW_PROFILE
 preflight['profile']['sha256']=NEW_PROFILE;assert hashlib.sha256(encoded(preflight)).hexdigest()==NEW_PREFLIGHT
 namespace=prep['bound'](old['namespace']);layout=prep['bound'](old['adjacent_layout']);request=prep['bound'](old['source_request'])
 assert namespace['cgroup_drained'] and namespace['mount_drained'] and namespace['fixture']['cpus']==[7]
 assert namespace['fixture']['kernel_exec_denials']=={'node':13,'worker':13} and namespace['fixture']['interfaces']==['lo']
 assert namespace['fixture']['images']==layout['images']=={'node':old['node'],'worker':old['worker']}
 assert request['runtime_proposal']['fixture_cpu']==7 and request['runtime_proposal']['watcher_cpu']==9
 assert request['layout']==layout and old['readonly_bindings']==layout['indices'] and old['metadata_aliases']==layout['metadata_aliases']
 census=json.loads(CENSUS.read_bytes());physical=cpu_mask(profile['exclusive_cpus']);old_physical=cpu_mask(old['exclusive_cpus'])
 assert physical==set(range(8))|set(range(64,72))
 peer_masks={name:cpu_mask(row['systemd']['AllowedCPUs']) for name,row in census['owners'].items()}
 assert all(physical.isdisjoint(cpus|{c+64 for c in cpus if c<64}) for cpus in peer_masks.values())
 assert not old_physical.isdisjoint(peer_masks['horizon-qualify-253-singleton-v1.service'])
 olddirs=[directory(STATE),directory(VERIFY)]
 assert not any((STATE/name).exists() for name in ['admitted','admission.json','cadence-registration.json','terminal.json','terminal-watcher.json','guard-plan.json'])
 assert not any((VERIFY/name).exists() for name in ['admission.json','verifier-admission.json','completion.json','verified-drain.json','launch.json'])
 stage=args.stage;stage.mkdir(mode=0o700)
 def save(name,raw):
  raw=raw if isinstance(raw,bytes) else encoded(raw)
  with (stage/name).open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
  return ref(stage/name)
 members=[]
 for name in ['static-guard-plan.json','static-guard-preparation.json','static-guard-validation.json','profile.json','preflight.json','launch.py','seal_dispatch.py','prepare_deployment.py','prepare_verification.py','finish_controls.py']:
  raw=encoded(profile) if name=='profile.json' else encoded(preflight) if name=='preflight.json' else (HERE/name).read_bytes() if name.endswith('.py') else (STATE/name).read_bytes()
  r=save(name,raw);members.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o444))
 plan=save('deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(STATE),members=members))
 evidence=save('cpu-and-namespace-equivalence.json',dict(old_profile=dict(path=str(STATE/'profile.json'),sha256=OLD_PROFILE),new_profile=dict(path=str(STATE/'profile.json'),sha256=NEW_PROFILE),changed_profile_fields=['exclusive_cpus','watcher_cpu'],old_preflight=dict(path=str(STATE/'preflight.json'),sha256=OLD_PREFLIGHT),new_preflight=dict(path=str(STATE/'preflight.json'),sha256=NEW_PREFLIGHT),namespace=old['namespace'],layout=old['adjacent_layout'],request=old['source_request'],historical_census=ref(CENSUS),new_physical_cpus=sorted(physical),original_overlap_with_253=True,retained_namespace_fixture_cpu=7,watcher_was_not_executed_by_namespace_fixture=True,namespace_scope_unchanged=True,fresh_fit_still_required=True,compiler_executed=False,services_changed=False))
 transition=save('transition-plan.json',dict(schema='foundation231-unused-admin6-metadata-transition-v1',deployment_plan=plan,equivalence=evidence,directories=[dict(row,retained_path=row['path']+'-admin9-not-admitted-retained-dec11-v1') for row in olddirs],sealer=dict(path='/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment',sha256='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'),namespace_repeated=False,parent_worker_helper_rebuilt=False,production_admission=False))
 print(json.dumps(dict(deployment_plan=plan,transition_plan=transition,equivalence=evidence,canonical_state_mutated=False)))
if __name__=='__main__':main()
