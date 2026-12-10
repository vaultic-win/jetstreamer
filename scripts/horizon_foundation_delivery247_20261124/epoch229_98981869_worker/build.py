"""Build the exact cold v1.6.20 worker in the admitted no-network Rust 1.51 namespace."""
import hashlib,json,os,re,shutil,socket,subprocess
from pathlib import Path
CONTROL=Path(__file__).resolve().parent
KIT=CONTROL.parent
STATE=Path('/run/foundation229-cold-worker-handoff-98981869-dec10-v1')
SCRATCH=Path('/work')
SRC=SCRATCH/'source'
OUT=STATE/'payload'
TC=Path('/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin')
REPO=Path('/home/ubuntu/.jetstreamer-private/foundation229-bank-98981869-dec10')
REV='f4d114d157fcfc38cf71c288e168914413ce6916'
UNIT='qa-foundation-229-98981869-worker-build-dec10-v1.service'
def digest(f):
 with Path(f).open('rb') as inp:return hashlib.file_digest(inp,'sha256').hexdigest()
def fs(p):return subprocess.check_output(['findmnt','-T',p,'-n','-o','FSTYPE,OPTIONS'],text=True).strip().split()
def write(p,data,mode=0o400):
 with p.open('xb') as f:
  os.fchmod(f.fileno(),mode);f.write(data);f.flush();os.fsync(f.fileno())
def output(p,obj):write(p,(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode())
iid=os.environ['INVOCATION_ID']
assert os.geteuid()==1000 and os.sched_getaffinity(0)=={30,31} and {name for _,name in socket.if_nameindex()}=={'lo'}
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
for name in ('source.py','recipe.json','worker-sources.json'):
 assert digest(CONTROL/name)==admission['controls'][name]['sha256']
for d in (SRC,SCRATCH/'target',SCRATCH/'tmp',SCRATCH/'cargo-home'):d.mkdir(mode=0o700)
for n in ('registry','git'):(SCRATCH/'cargo-home'/n).symlink_to(Path('/home/ubuntu/.cargo')/n,target_is_directory=True)
env=dict(recipe['environment'],HOME=str(SCRATCH),TMPDIR=str(SCRATCH/'tmp'),CARGO_TARGET_DIR=str(SCRATCH/'target'),CARGO_HOME=str(SCRATCH/'cargo-home'),CARGO_TERM_COLOR='never')
assert subprocess.check_output([TC/'rustc','--version'],env=env,text=True).strip()=='rustc 1.51.0 (2fd73fabe 2021-03-23)'
subprocess.run(['git','-C',REPO,'merge-base','--is-ancestor',REV,'origin/account-updates'],check=True,env=env)
import runpy
source_count=runpy.run_path(str(CONTROL/'source.py'))['materialize'](REPO,REV,CONTROL/'worker-sources.json',SRC,env)
cwd=SRC/'historical-runtime/v1_6_20/worker'
transcript=[]
for i,argv in enumerate(recipe['argv']):
 print('native build' if i==0 else 'native test', ' '.join(argv),flush=True)
 log=SCRATCH/f'command-{i}.log'
 with log.open('wb') as f:run=subprocess.run(argv,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
 if run.returncode:
  data=log.read_bytes()[-18000:];print(data.decode(errors='replace'),flush=True);raise SystemExit(run.returncode)
 if i:
  name=argv[argv.index('--')-1]; text=log.read_text()
  lines=text.splitlines(); assert lines.count(f'test {name} ... ok')==1 and 'test result: ok. 1 passed; 0 failed' in text,name
  testoutput=text.split('running 1 test',1)[1];assert len(testoutput)<65536
  transcript.append('running 1 test'+testoutput)
assert len(transcript)==6
assert 'worker_remains_alive_across_framed_requests' in recipe['argv'][-1]
worker=SCRATCH/'target/release/jetstreamer-historical-worker-v1-6-20'
assert worker.is_file() and 0<worker.stat().st_size<32<<20
out=OUT/worker.name
with worker.open('rb') as src,out.open('xb') as dst:
 os.fchmod(dst.fileno(),0o500);shutil.copyfileobj(src,dst);dst.flush();os.fsync(dst.fileno())
assert digest(out)==digest(worker)
tr=OUT/'native-tests.txt';write(tr,'\n'.join(transcript).encode())
output(OUT/'worker.json',dict(schema='foundation-epoch229-98981869-historical-worker-build-v1',source=REV,features=[recipe['feature']],toolchain='rustc 1.51.0 (2fd73fabe 2021-03-23)',
 invocation_id=iid,admission_sha256=os.environ['FOUNDATION_BUILD_ADMISSION_SHA256'],backend='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate',
 worker_bytes=worker.stat().st_size,worker_sha256=digest(out),native_tests_passed=6,native_tests_sha256=digest(tr),verified_source_files=source_count,publication_authorized=False))
fd=os.open(OUT,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
print('verified output',out,digest(out),flush=True)
