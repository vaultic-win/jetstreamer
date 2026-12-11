from pathlib import Path
import hashlib,json,os,subprocess
kit=Path('/var/lib/jetstreamer/horizon212-91649763-runtime-build-dec11-v1')
tree=Path('/home/ubuntu/.jetstreamer-private/foundation212-retained-91649763-runtime-dec11')
revision='dba4e9961857b4affd85e7a504c685beb7b1f154'
unit='qa-foundation-212-91649763-runtime-build-dec11-v1.service'
assert subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',tree,'rev-parse','HEAD'],text=True).strip()==revision
assert os.geteuid()==0 and os.sched_getaffinity(0)=={30,31}
def sh(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sh(p))
ad=json.loads((kit/'admission.json').read_text());assert ad['unit']==unit and ad['actor']==ref(Path(__file__))
cgroup=Path('/sys/fs/cgroup/system.slice')/unit
assert (cgroup/'memory.max').read_text().strip()==str(1<<30) and (cgroup/'memory.swap.max').read_text().strip()=='0'
donor=json.loads(Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-control-review/donor.json').read_bytes())
assert sh(donor['rustc']['path'])==donor['rustc']['sha256']
args=[donor['rustc']['path'],'--edition=2024','-C','opt-level=1','-C','link-arg=-Wl,--threads=1','-L','dependency=/home/ubuntu/workspace/jetstreamer/target/release/deps'];libs={}
for name in ('anyhow','serde_json','sha2'):
 a=next(v for v in donor['commands'][0]['argv'] if v.startswith(name+'='));p=a.split('=',1)[1];libs[p]=sh(p);assert libs[p]==donor['dependency_hashes'][p];args+=['--extern',a]
src=tree/'tools/horizon257-source-profile/src/bin/epoch212_91649763_runtime.rs'
manifest=json.loads((kit/'sources.json').read_text());assert manifest['source']==ref(src) and manifest['revision']==revision
exe=kit/'output/runtime-consumer';tests=Path('/tmp/runtime-consumer-tests')
for target,extra in [(tests,['--test']),(exe,[])]:subprocess.run([*args,src,*extra,'--emit=link,dep-info','-o',target],check=True)
def test(argv,label):
 p=subprocess.run(argv,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 q=kit/'output'/label
 with q.open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(dict(argv=[str(x) for x in argv],returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),f);f.flush();os.fsync(f.fileno())
 assert p.returncode==0,(label,p.stdout,p.stderr)
 return p.stdout
normal=test([tests,'--test-threads=1'],'normal-tests.json');assert '8 passed; 0 failed;' in normal,normal
actual=test([tests,'--ignored','--exact','tests::actual_source_and_old_bank_reuse_metadata_are_exact','--test-threads=1'],'actual-retained-input-test.json');assert '1 passed; 0 failed;' in actual,actual
exe.chmod(0o555)
result=dict(source=ref(src),artifact=ref(exe),source_revision=revision,rustc=donor['rustc'],dependencies=libs,tests_passed=True,test_output=normal,actual_test_output=actual,admission=ref(kit/'admission.json'),invocation_id=os.environ['INVOCATION_ID'],publication_authorized=False)
p=kit/'output/build.json'
with p.open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(result,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(normal+actual,flush=True)
