"""Build the exact cold v1.6.20 worker in the admitted no-network Rust 1.51 namespace."""
import hashlib,json,os,re,shutil,socket,subprocess,time
from pathlib import Path
CONTROL=Path(__file__).resolve().parent
KIT=CONTROL.parent
STATE=Path('/run/foundation229-cold-worker-handoff-98994104-bank98989675-dec12-v1')
SCRATCH=Path('/work')
SRC=SCRATCH/'source'
OUT=STATE/'payload'
TC=Path('/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin')
REPO=Path('/home/ubuntu/.jetstreamer-private/foundation229-sixth-qualification-v1000-dec12')
REV='2c41352a89e42f26d0ee0a344e36763aa760de70'
UNIT='qa-foundation-229-98994104-bank98989675-worker-build-dec12-v1.service'
def digest(f):
 with Path(f).open('rb') as inp:return hashlib.file_digest(inp,'sha256').hexdigest()
def fs(p):return subprocess.check_output(['findmnt','-T',p,'-n','-o','FSTYPE,OPTIONS'],text=True).strip().split()
def write(p,data,mode=0o400):
 with p.open('xb') as f:
  os.fchmod(f.fileno(),mode);f.write(data);f.flush();os.fsync(f.fileno())
def output(p,obj):write(p,(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode())
iid=os.environ['INVOCATION_ID']
assert os.geteuid()==1000 and os.sched_getaffinity(0)=={0,1,2,3} and {name for _,name in socket.if_nameindex()}=={'lo'}
assert re.fullmatch('[0-9a-f]{32}',iid) and Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
cg=Path('/sys/fs/cgroup/system.slice')/UNIT
assert int((cg/'memory.max').read_text())==24<<30 and int((cg/'memory.swap.max').read_text())==0
for p,size in [(SCRATCH,8<<30),(OUT,64<<20)]:
 assert fs(p)[0]=='tmpfs' and 'noswap' in fs(p)[1].split(',') and os.statvfs(p).f_blocks*os.statvfs(p).f_frsize==size
 assert p.stat().st_uid==1000 and not list(p.iterdir())
for p in [REPO,'/home/ubuntu/workspace/jetstreamer/.git',TC,'/home/ubuntu/.cargo/git','/home/ubuntu/.cargo/registry',CONTROL]:
 assert 'ro' in fs(p)[1].split(','),p
recipe=json.loads((CONTROL/'recipe.json').read_bytes());assert recipe['commit']==REV
for tool in recipe['toolchain'].values(): assert digest(tool['path'])==tool['sha256']
assert os.environ['FOUNDATION_BUILD_ADMISSION_SHA256']==digest(STATE/'admission.json')
admission=json.loads((STATE/'admission.json').read_bytes())
assert digest(__file__)==admission['actor']['sha256']
assert admission['unit']==UNIT and admission['cpus']==[0,1,2,3] and admission['source_revision']==REV
assert admission['maximum_seconds']==1440 and admission['memory_max_bytes']==24<<30 and admission['no_swap'] is True
assert admission['handback_ram_additional_bytes']==64<<20 and admission['private_tmpfs_bytes_included']==8<<30
assert admission['publication_authorized'] is admission['replay_admitted'] is False
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==admission['boot_id']
for name in ('source.py','recipe.json','worker-sources.json','test_contract.py','artifact_custody.py','runtime-test-workspace.toml','runtime-test.Cargo.lock'):
 assert digest(CONTROL/name)==admission['controls'][name]['sha256']
for d in (SRC,SCRATCH/'target',SCRATCH/'tmp',SCRATCH/'cargo-home',SCRATCH/'candidate'):d.mkdir(mode=0o700)
for n in ('registry','git'):(SCRATCH/'cargo-home'/n).symlink_to(Path('/home/ubuntu/.cargo')/n,target_is_directory=True)
env=dict(recipe['environment'],HOME=str(SCRATCH),TMPDIR=str(SCRATCH/'tmp'),CARGO_TARGET_DIR=str(SCRATCH/'target'),CARGO_HOME=str(SCRATCH/'cargo-home'),CARGO_TERM_COLOR='never')
assert subprocess.check_output([TC/'rustc','--version'],env=env,text=True).strip()=='rustc 1.51.0 (2fd73fabe 2021-03-23)'
subprocess.run(['git','-c','safe.directory='+str(REPO),'-C',REPO,'merge-base','--is-ancestor',REV,'origin/account-updates'],check=True,env=env)
import runpy
source_count=runpy.run_path(str(CONTROL/'source.py'))['materialize'](REPO,REV,CONTROL/'worker-sources.json',SRC,env)
assert source_count==291
cwd=SRC/'historical-runtime/v1_6_20/worker'
contract=runpy.run_path(str(CONTROL/'test_contract.py'))
contract['validate_recipe'](recipe)
workspace=SRC/'historical-runtime/v1_6_20'
original={n:(workspace/n).read_bytes() for n in ('Cargo.toml','Cargo.lock')}
overlay=contract['overlay_bytes'](CONTROL,recipe,original)
import tomllib
# Cargo remains offline. Check the two locked manifests against genuine cached archives.
def registry_inputs():
 archives={};git_sources=set()
 cache=Path('/home/ubuntu/.cargo/registry/cache')
 for lock in [original['Cargo.lock'],overlay['Cargo.lock']]:
  for pkg in tomllib.loads(lock.decode())['package']:
   location=pkg.get('source')
   if location is None:continue
   if location.startswith('git+'):
    git_sources.add(location);continue
   assert location=='registry+https://github.com/rust-lang/crates.io-index'
   key=pkg['name']+'-'+pkg['version']+'.crate'
   assert archives.setdefault(key,pkg['checksum'])==pkg['checksum']
 assert sorted(git_sources)==recipe['readonly_locked_git_sources']
 found=set()
 for key,value in archives.items():
  choices=list(cache.glob('*/'+key))
  # The lock also lists target-specific, unused packages. Every archive used by a
  # real rustc depfile must be present, even if the local registry is sparse.
  if choices:
   assert all(p.is_file() and not p.is_symlink() and digest(p)==value for p in choices),key
   found.add(key)
 return found,dict(registry_archives=len(archives),manifest_sha256=hashlib.sha256(json.dumps(archives,sort_keys=True).encode()).hexdigest(),
             git_sources=sorted(git_sources),offline=True)
available,cache=registry_inputs()
assert cache==recipe['locked_cache']
custody=runpy.run_path(str(CONTROL/'artifact_custody.py'))
transcript=[]; command_results=[]; candidate_build_sha=None; production=None; stdio_artifact=None
cargo_worker=SCRATCH/'target/release/jetstreamer-historical-worker-v1-6-20'
worker=SCRATCH/'candidate/jetstreamer-historical-worker-v1-6-20'
assert str(worker)==recipe['artifact_contract']['retained_path'] and str(cargo_worker)==recipe['artifact_contract']['cargo_companion_path']
for i,argv in enumerate(recipe['argv']):
 if i==0:
  for n,data in overlay.items():contract['replace_materialized'](workspace/n,data)
 command_env=dict(env)
 assert custody['ENV_KEY'] not in command_env
 if i==recipe['artifact_contract']['stdio_command_index']:
  assert production is not None
  command_env[custody['ENV_KEY']]=str(worker)
  stdio_before=custody['observe_stdio'](production,command_env,worker)
 started=time.monotonic()
 print(json.dumps(dict(event='phase-start',utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),command_index=i,phase=recipe['command_scopes'][i],argv=argv)),flush=True)
 log=SCRATCH/f'command-{i}.log'
 try:
  with log.open('wb') as f:
   run=subprocess.Popen(argv,cwd=cwd,env=command_env,stdout=f,stderr=subprocess.STDOUT)
   while True:
    try:
     run.wait(timeout=60);break
    except subprocess.TimeoutExpired:
     print(json.dumps(dict(event='waiting',utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),command_index=i,phase=recipe['command_scopes'][i],elapsed_seconds=round(time.monotonic()-started,1),heartbeat_only=True)),flush=True)
  print(json.dumps(dict(event='phase-exit',utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),command_index=i,phase=recipe['command_scopes'][i],elapsed_seconds=round(time.monotonic()-started,1),exit_code=run.returncode)),flush=True)
 finally:
  if i+1==recipe['production_source_restored_before_command_index']:
   for n,data in original.items():contract['replace_materialized'](workspace/n,data)
   for row in json.loads((CONTROL/'worker-sources.json').read_bytes()):
    assert digest(SRC/row['file'])==row['sha256'],row['file']
 if run.returncode:
  data=log.read_bytes()[-18000:];print(data.decode(errors='replace'),flush=True);raise SystemExit(run.returncode)
 if i==recipe['artifact_contract']['stdio_command_index']:
  stdio_after=custody['observe_stdio'](production,command_env,worker)
  stdio_artifact=dict(command_index=i,environment_key=custody['ENV_KEY'],environment_value=command_env[custody['ENV_KEY']],before=stdio_before,after=stdio_after,exit_code=run.returncode)
 if argv[1]=='test':
  name=argv[argv.index('--')-1]; text=log.read_text()
  lines=text.splitlines(); assert lines.count(f'test {name} ... ok')==1 and 'test result: ok. 1 passed; 0 failed' in text,name
  testoutput=text.split('running 1 test',1)[1];assert len(testoutput)<65536
  transcript.append('running 1 test'+testoutput)
 else:
  assert i==recipe['final_candidate_build_index'] and cargo_worker.is_file()
  production=custody['retain_production'](cargo_worker,worker)
  candidate_build_sha=production['retained']['sha256']
 command_results.append(dict(index=i,scope=recipe['command_scopes'][i],argv=argv,exit_code=run.returncode,log_sha256=digest(log),stdio_environment={custody['ENV_KEY']:command_env[custody['ENV_KEY']]} if custody['ENV_KEY'] in command_env else {}))
assert len(transcript)==recipe['test_count']==25
assert 'worker_remains_alive_across_framed_requests' in recipe['argv'][-1]
assert production is not None and stdio_artifact is not None and candidate_build_sha is not None
assert custody['check_retained'](production,worker)['sha256']==candidate_build_sha
cargo_companion=custody['file_record'](cargo_worker)
for row in json.loads((CONTROL/'worker-sources.json').read_bytes()):assert digest(SRC/row['file'])==row['sha256'],row['file']
assert worker.is_file() and 0<worker.stat().st_size<32<<20
out=OUT/worker.name
with worker.open('rb') as src,out.open('xb') as dst:
 os.fchmod(dst.fileno(),0o500);shutil.copyfileobj(src,dst);dst.flush();os.fsync(dst.fileno())
assert custody['check_retained'](production,worker)['sha256']==digest(out)==candidate_build_sha
tr=OUT/'native-tests.txt';write(tr,'\n'.join(transcript).encode())
assert (available,cache)==registry_inputs()
used=set()
for d in (SCRATCH/'target/release').rglob('*.d'):
 if d.is_file() and d.stat().st_size<32<<20:
  for name in re.findall(rb'/registry/src/[^/\s]+/([^/\s]+)/',d.read_bytes()):
   used.add(name.decode()+'.crate')
assert used and used<=available,(len(used),sorted(used-available))
receipt=dict(cache=cache,checked_registry_archives=sorted(available),used_registry_archives=sorted(used),schema='foundation-epoch229-98994104-bank98989675-historical-worker-build-v1',source=REV,features=[recipe['feature']],toolchain='rustc 1.51.0 (2fd73fabe 2021-03-23)',
 invocation_id=iid,admission_sha256=os.environ['FOUNDATION_BUILD_ADMISSION_SHA256'],backend='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate',
 worker_bytes=worker.stat().st_size,worker_sha256=digest(out),native_tests_passed=recipe['test_count'],native_tests_sha256=digest(tr),native_test_selectors=recipe['test_selectors'],command_results=command_results,candidate_build_sha256=candidate_build_sha,retained_production_binary_unchanged=True,production_artifact=production,stdio_artifact=stdio_artifact,cargo_companion=cargo_companion,cargo_companion_same_as_production=(cargo_companion['sha256']==candidate_build_sha),production_source_restored=True,dependency_test_overlay=recipe['dependency_test_overlay'],verified_source_files=source_count,publication_authorized=False)
assert custody['validate_worker_receipt'](receipt,recipe)
output(OUT/'worker.json',receipt)
fd=os.open(OUT,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
print('verified output',out,digest(out),flush=True)
