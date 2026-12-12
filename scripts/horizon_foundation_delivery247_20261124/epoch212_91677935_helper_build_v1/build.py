"""Compile the two exact donor rustc vectors, then eighteen normal and three real tests."""
from pathlib import Path
import hashlib,json,os,runpy,subprocess
KIT=Path('/var/lib/jetstreamer/horizon212-91677935-runtime-build-dec12-v1')
UNIT='qa-foundation-212-91677935-runtime-build-dec12-v1.service'
def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def save(p,obj):
 with p.open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(obj,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 return ref(p)
def main():
 assert Path(__file__).resolve()==KIT/'build.py'
 assert os.geteuid()==0 and os.sched_getaffinity(0)=={20,21}
 cgroup=Path('/sys/fs/cgroup/system.slice')/UNIT
 assert (cgroup/'memory.max').read_text().strip()==str(1<<30) and (cgroup/'memory.swap.max').read_text().strip()=='0'
 gate=runpy.run_path(str(KIT/'source_gate.py'))['source_gate'];m,ids=gate(KIT)
 validate_depinfo=runpy.run_path(str(KIT/'depinfo.py'))['validate_depinfo']
 ad=json.loads((KIT/'admission.json').read_bytes());assert ad['unit']==UNIT and ad['actor']==ref(__file__) and ad['source']==ref(KIT/'sources.json')
 assert ad['fit']['cpus']==[20,21] and ad['fit']['ram_bytes']==1<<30 and ad['fit']['persistent_bytes']==128<<20
 test_environment={"EPOCH212_PARENT_DRAIN_SHA256":m["parent_verified_drain"]["sha256"]}
 assert test_environment==m["test_environment"]
 depinfo=[]
 for index,argv in enumerate(m['commands']):
  subprocess.run(argv,check=True)
  emitted=Path(argv[-1]).with_suffix('.d');body=emitted.read_text()
  normalized=validate_depinfo(body,argv[-1],m['command_source_inputs'][index],m['tree'])
  depinfo.append(save(KIT/'output'/('dep-info-'+str(index)+'.json'),dict(path=str(emitted),sha256=ref(emitted)['sha256'],text=body,command=argv,**normalized)))
 def test(argv,label,expected,selectors):
  p=subprocess.run(argv,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=os.environ|test_environment)
  r=save(KIT/'output'/label,dict(argv=argv,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr,test_environment=test_environment))
  assert p.returncode==0,(label,p.stdout,p.stderr)
  assert expected in p.stdout,(label,p.stdout)
  for name in selectors:assert p.stdout.splitlines().count('test '+name+' ... ok')==1,(label,name)
  return r,p.stdout
 normal,nt=test(m['tests'][0],'normal-tests.json','18 passed; 0 failed; 3 ignored;',m['normal_selectors'])
 actual={};outputs={}
 for n,(argv,name) in enumerate(zip(m['tests'][1:],m['ignored_selectors'])):
  r,t=test(argv,'actual-test-'+str(n)+'.json','1 passed; 0 failed; 0 ignored;',[name]);actual[name]=r;outputs[name]=t
 assert len(actual)==3
 exe=Path(m['artifact_path']);exe.chmod(0o555)
 assert gate(KIT)==(m,ids)
 result=dict(schema='foundation-212-91677935-runtime-consumer-build-v1',source=m['source'],test_environment=test_environment,source_revision=m['revision'],source_inputs=m['source_inputs'],source_identities=ids,artifact=ref(exe),commands=m['commands'],rustc=m['rustc'],dependencies=m['dependencies'],tests_passed=True,native_route=m['native_route'],normal_tests_passed=18,normal_selectors=m['normal_selectors'],ignored_tests_passed=3,ignored_selectors=m['ignored_selectors'],test_output=nt,actual_test_outputs=outputs,normal_test_receipt=normal,actual_test_receipts=actual,admission=ref(KIT/'admission.json'),invocation_id=os.environ['INVOCATION_ID'],source_manifest=ref(KIT/'sources.json'),dep_info=depinfo,publication_authorized=False,parent_or_worker_rebuilt=False,namespace_executed=False)
 print(json.dumps(save(KIT/'output/build.json',result)),flush=True)
if __name__=='__main__':main()
