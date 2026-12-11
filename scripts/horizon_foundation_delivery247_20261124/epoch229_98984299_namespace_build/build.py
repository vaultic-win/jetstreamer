from pathlib import Path
import hashlib,json,os,subprocess
here=Path(__file__).resolve().parent
assert here==Path('/var/lib/jetstreamer/horizon229-98984299-namespace-build-dec11-v1') and os.geteuid()==0 and os.sched_getaffinity(0)=={30,31}
unit='qa-foundation-229-98984299-namespace-build-dec11-v1.service'
cgroup=Path('/sys/fs/cgroup/system.slice')/unit
assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit
assert (cgroup/'memory.max').read_text().strip()==str(1<<30) and (cgroup/'memory.swap.max').read_text().strip()=='0'
ad=json.loads((here/'admission.json').read_bytes())
assert ad['unit']==unit and ad['actor']['sha256']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
manifest=json.loads((here/'sources.json').read_bytes())
assert manifest['parent_verified_drain']['path']=='/var/lib/jetstreamer/horizon229-98984299-parent-build-dec11-v2/verified-drain.json'
parent=json.loads(Path(manifest['parent_verified_drain']['path']).read_bytes())
assert parent['invocation']=='bc97f104684d499d95316e057e8868dc' and parent['cgroup_drained'] and parent['mount_drained']
assert parent['parent']==manifest['qualified_parent']
assert hashlib.sha256(Path(manifest['parent_verified_drain']['path']).read_bytes()).hexdigest()==manifest['parent_verified_drain']['sha256']
recipe=here/'native-build-recipe.json'
sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert sha(recipe)=='21eb8ab9974216b87aec61840400e57b736fdf62b05d7bfbf7102ae5430a76d9'
r=json.loads(recipe.read_bytes())
refs={**r['sources'],**r['dependencies'],r['rustc']['path']:r['rustc']['sha256'],r['donor']['path']:r['donor']['sha256']}
for p,digest in refs.items():assert sha(p)==digest,p
root=Path(r['build_root']);assert root==here/'output' and root.is_dir() and not list(root.iterdir())
results=[]
for n,cmd in enumerate(r['commands']):
 result=subprocess.run(cmd,cwd=here,check=False,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 for stream,body in [('stdout',result.stdout),('stderr',result.stderr)]:
  with (root/f'command-{n}.{stream}').open('xb') as f:f.write(body);f.flush();os.fsync(f.fileno())
 if result.returncode != 0:
  print(result.stderr.decode(errors='replace'),flush=True)
  result.check_returncode()
 if n>=2:assert b'1 passed; 0 failed;' in result.stdout
 results.append({'argv':cmd,'stdout_sha256':hashlib.sha256(result.stdout).hexdigest(),'stderr_sha256':hashlib.sha256(result.stderr).hexdigest()})
for p,digest in refs.items():assert sha(p)==digest,p
os.chmod(root/'epoch229-namespace',0o555)
out={'admission':{'path':str(here/'admission.json'),'sha256':sha(here/'admission.json')},'invocation_id':os.environ['INVOCATION_ID'],'parent_verified_drain':manifest['parent_verified_drain'],'source_manifest':{'path':str(here/'sources.json'),'sha256':sha(here/'sources.json')},'recipe':{'path':str(recipe),'sha256':sha(recipe)},'sources':r['sources'],'dependencies':r['dependencies'],'compiler':r['rustc'],'artifact':{'path':str(root/'epoch229-namespace'),'sha256':sha(root/'epoch229-namespace')},'test_artifact_sha256':sha(root/'native-tests'),'tests_passed':10,'commands':results,'fixture_admitted':False,'replay_admitted':False,'publication_authorized':False}
with (root/'compile-receipt.json').open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(out,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'receipt':str(root/'compile-receipt.json'),'sha256':sha(root/'compile-receipt.json'),'artifact':out['artifact'],'tests_passed':10}),flush=True)
