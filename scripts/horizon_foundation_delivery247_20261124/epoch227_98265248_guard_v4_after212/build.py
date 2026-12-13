"""Offline guard payload. Executed only by the admitted bounded systemd service."""
import hashlib,json,os,re,subprocess,runpy
from pathlib import Path
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v4')
UNIT='qa-foundation-227-98265248-retained-guard-build-dec13-v4.service'
CPUS={38,39}
RAM=4<<30

def ref(p):
 p=Path(p)
 with p.open('rb') as f:
  a=os.fstat(f.fileno());h=hashlib.file_digest(f,'sha256').hexdigest();b=os.fstat(f.fileno())
 assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns)
 return dict(path=str(p),sha256=h)

def write(p,v):
 with p.open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(v,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 return ref(p)

C=runpy.run_path(str(Path(__file__).with_name('common.py')))
def verify_inputs(recipe):
 assert C['KIT']==KIT and C['UNIT']==UNIT and C['CPUS']==CPUS and C['RAM']==RAM
 return C['verify_inputs'](Path(recipe['checkout']),recipe['source_revision'],recipe)

def main():
 assert __debug__ and os.geteuid()==0 and os.sched_getaffinity(0)==CPUS
 iid=os.environ['INVOCATION_ID'];assert re.fullmatch('[0-9a-f]{32}',iid)
 assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
 cg=Path('/sys/fs/cgroup/system.slice')/UNIT
 assert (cg/'memory.max').read_text().strip()==str(RAM) and (cg/'memory.swap.max').read_text().strip()=='0'
 recipe=json.loads((KIT/'compiler-recipe.json').read_bytes());ad=json.loads((KIT/'admission.json').read_bytes())
 assert recipe['kit']==str(KIT) and recipe['unit']==UNIT and ad['actor']==ref(__file__) and ad['recipe']==ref(KIT/'compiler-recipe.json')
 root=verify_inputs(recipe)
 for key in ('test','production'):subprocess.run(recipe['commands'][key],cwd=root,check=True,timeout=120)
 selected=[]
 for argv in recipe['selected_test_commands']:
  out=subprocess.check_output(argv,cwd=root,text=True,timeout=30)
  assert 'test result: ok. 1 passed; 0 failed;' in out and ('test '+argv[1]+' ... ok') in out,out
  selected.append(dict(argv=argv,output=out));print(out,flush=True)
 out=subprocess.check_output(recipe['full_test_command'],cwd=root,text=True,timeout=60)
 assert re.search(r'test result: ok\. [1-9][0-9]* passed; 0 failed;',out),out
 C['suite'](out,True)
 print(out,flush=True);verify_inputs(recipe)
 guard=KIT/'output/guard';assert guard.is_file() and not guard.is_symlink() and guard.stat().st_nlink==1
 guard.chmod(0o500)
 assert sum(p.stat().st_blocks*512 for p in (KIT/'output').rglob('*') if p.is_file())<128<<20
 result=dict(schema='foundation-227-98265248-guard-compiler-result-v4',source_revision=recipe['source_revision'],source_hashes={k:v['sha256'] for k,v in recipe['sources'].items()},
  source_inputs=recipe['input_hashes'],prerequisites=recipe['prerequisites'],
  compiler=recipe['compiler'],dependencies=recipe['dependency_identities'],commands=recipe['commands'],selected_tests=selected,full_test_output=out,tests_passed=True,
  guard=ref(guard),recipe=ref(KIT/'compiler-recipe.json'),admission=ref(KIT/'admission.json'),invocation_id=iid,production_admitted=False,publication_authorized=False)
 print(json.dumps(write(KIT/'output/build.json',result)),flush=True)
if __name__=='__main__':main()
