"""Render exact guard compilation metadata. This does not admit or execute a compiler."""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
METHOD=json.loads((HERE/'method-donor.json').read_bytes())
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-guard-build-dec11-v2')
UNIT='qa-foundation-227-98249569-retained-guard-build-dec11-v2.service'
SOURCES=['horizon_standalone_guard_bin.rs','horizon_standalone_guard_handoff.rs','horizon_standalone_guard_native227.rs','horizon_standalone_guard_root.rs','horizon_standalone_guard_split227.rs']
def ref(p):
 p=Path(p)
 with p.open('rb') as f:
  before=os.fstat(f.fileno());digest=hashlib.file_digest(f,'sha256').hexdigest();after=os.fstat(f.fileno())
 assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
 return dict(path=str(p),sha256=digest)
def bound(r):
 p=Path(r['path']);s=p.lstat();assert p.resolve()==p and p.is_file() and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1
 assert ref(p)==r
 return json.loads(p.read_bytes())
def commands(checkout):
 checkout=Path(checkout);assert checkout.is_absolute() and '..' not in checkout.parts
 old=METHOD['original_tree'];new=str(checkout);result={}
 for key in ('test','production'):
  template=METHOD['templates'][key];assert template[-2]=='-o' and template.count(old+'/jetstreamer-utils/src/horizon_standalone_guard_bin.rs')==1
  output='/tmp/guard-tests' if key=='test' else str(KIT/'output/guard')
  command=[v.replace(old,new) for v in template[:-1]]+[output]
  assert sum(v!=w for v,w in zip(command,template))==2
  assert [v for v in command if v.startswith('feature=')]==['feature="epoch227-split-layout-check"','feature="epoch227-split-periodic-guard"']
  assert ('--test' in command)==(key=='test') and command[0]==METHOD['compiler']['path']
  result[key]=command
 return result

def envelope(value,source):
 assert value['schema']=='foundation-227-98249569-guard-candidate-envelope-v1'
 assert value['unit']=='horizon-qualify-227-v1625-checkpoint-retained-98249569-v1.service'
 assert value['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98249569-v1'
 assert value['scratch_bytes']==128<<30 and value['scratch_trip_bytes']==(128<<30)-(64<<20)
 assert value['archive_cap_bytes']==16<<30 and value['home_cap_bytes']==(16<<30)+(80<<20)
 assert value['bootstrap_bytes']==10215888051 and value['bootstrap_copy_in_scratch'] is value['bootstrap_charge_included_in_scratch'] is True
 assert value['production_envelope_qualified'] is value['current_resource_fit_performed'] is value['production_admitted'] is value['publication_authorized'] is False
 assert value['producer_memory_bytes']==176<<30 and value['producer_cpus']==list(range(28,36)) and value['guard_cpus']==[36]
 assert value['controller_cpus']==[37] and value['controller_memory_bytes']==512<<20
 assert value['guard_memory_bytes']==1<<30
 assert value['scratch_inodes']==1048576 and value['maximum_worker_vmas']==3500000
 assert value['production_receipts']=='/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-production-v1/guard-receipts'
 assert value['startup_receipts']=='/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-startup-fixture-v1/guard-receipts'
 assert 'const EPOCH227_98249569_SCRATCH_BYTES: u64 = 128 << 30;' in source
 assert 'const EPOCH227_98249569_HOME_BYTES: u64 = (16 << 30) + (80 << 20);' in source
 return True

def donor():
 a=bound(METHOD['acceptance']);l=bound(METHOD['launch']);d=bound(METHOD['admission'])
 assert a['guard']==METHOD['guard'] and a['launch']==METHOD['launch']==ref(METHOD['launch']['path'])
 assert l['admission']==METHOD['admission'] and l['owner']['InvocationID']==a['inv']==METHOD['invocation']
 assert a['pid1_success_cursor']==METHOD['pid1_success_cursor'] and a['publication_authorized'] is False
 assert d['commands']==METHOD['actual_donor_commands'] and ref(METHOD['builder']['path'])==METHOD['builder']
 assert ref(METHOD['compiler']['path'])==METHOD['compiler']
 for r in METHOD['dependency_identities']:assert ref(r['path'])==r
 return a

def main():
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--checkout',type=Path,required=True);cli.add_argument('--revision',required=True);cli.add_argument('--candidate-envelope-sha256',required=True);cli.add_argument('--stage',type=Path,required=True);args=cli.parse_args()
 assert __debug__ and os.geteuid()==0
 root=args.checkout;assert root.is_absolute() and root.resolve()==root and re.fullmatch('[0-9a-f]{40}',args.revision)
 def git(*argv):return subprocess.check_output(['git','-c','safe.directory='+str(root),'-C',str(root),*argv]).decode().strip()
 assert git('rev-parse','HEAD')==args.revision and not git('status','--porcelain','--untracked-files=all')
 git('merge-base','--is-ancestor',args.revision,'origin/account-updates')
 donor();env=HERE/'candidate-envelope.json';assert ref(env)['sha256']==args.candidate_envelope_sha256
 value=json.loads(env.read_bytes());envelope(value,(root/'jetstreamer-utils/src/horizon_standalone_guard_split227.rs').read_text())
 sources={}
 for name in SOURCES:
  rel='jetstreamer-utils/src/'+name;path=root/rel
  data=subprocess.check_output(['git','-c','safe.directory='+str(root),'-C',str(root),'show',args.revision+':'+rel])
  assert hashlib.sha256(data).hexdigest()==ref(path)['sha256'];sources[rel]=ref(path)
 stage=args.stage;assert stage.is_absolute() and stage.resolve()==stage and not stage.exists() and not stage.is_relative_to(root)
 stage.mkdir(mode=0o700)
 recipe=dict(schema='foundation-227-98249569-guard-compiler-recipe-v1',source_revision=args.revision,checkout=str(root),kit=str(KIT),unit=UNIT,commands=commands(root),sources=sources,method=ref(HERE/'method-donor.json'),donor_acceptance=METHOD['acceptance'],compiler=METHOD['compiler'],dependency_identities=METHOD['dependency_identities'],candidate_envelope=ref(env),
  selected_test_commands=[['/tmp/guard-tests',name,'--exact','--test-threads=1'] for name in METHOD['selected_tests']],full_test_command=['/tmp/guard-tests','--test-threads=1'],
  proposed_compiler=dict(cpus=[28,29],physical_siblings=[92,93],hard_memory_bytes=4<<30,swap_bytes=0,tmpfs_within_memory_bytes=512<<20,incremental_disk_bytes=128<<20,maximum_seconds=180),
  root_admission_required=True,current_resource_fit_performed=False,source_publication_local_tracking_checked=True,live_remote_check_pending=True,compiler_started=False,tests_passed=False,production_envelope_qualified=False,production_admitted=False,publication_authorized=False)
 output=stage/'compiler-recipe.json'
 with output.open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(recipe,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 print(json.dumps(ref(output)))
if __name__=='__main__':main()
