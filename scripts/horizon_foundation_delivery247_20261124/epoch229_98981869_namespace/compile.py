from pathlib import Path
import hashlib,json,os,subprocess
here=Path(__file__).resolve().parent
recipe=here/'native-build-recipe.json'
sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert sha(recipe)=='a1038be665e606b7001e2ed06d0ff36e09c6bad03ced5cd1bccaa3aa1ca28609'
r=json.loads(recipe.read_bytes())
refs={**r['sources'],**r['dependencies'],r['rustc']['path']:r['rustc']['sha256'],r['donor']['path']:r['donor']['sha256']}
for p,digest in refs.items():assert sha(p)==digest,p
root=Path(r['build_root']);root.mkdir(mode=0o700)
results=[]
for n,cmd in enumerate(r['commands']):
 result=subprocess.run(cmd,cwd=here,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 for stream,body in [('stdout',result.stdout),('stderr',result.stderr)]:
  with (root/f'command-{n}.{stream}').open('xb') as f:f.write(body);f.flush();os.fsync(f.fileno())
 if n>=2:assert b'1 passed; 0 failed;' in result.stdout
 results.append({'argv':cmd,'stdout_sha256':hashlib.sha256(result.stdout).hexdigest(),'stderr_sha256':hashlib.sha256(result.stderr).hexdigest()})
for p,digest in refs.items():assert sha(p)==digest,p
out={'recipe':{'path':str(recipe),'sha256':sha(recipe)},'sources':r['sources'],'dependencies':r['dependencies'],'compiler':r['rustc'],'artifact':{'path':str(root/'epoch229-namespace'),'sha256':sha(root/'epoch229-namespace')},'test_artifact_sha256':sha(root/'native-tests'),'tests_passed':9,'commands':results,'fixture_admitted':False,'replay_admitted':False,'publication_authorized':False}
with (root/'compile-receipt.json').open('x') as f:json.dump(out,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'receipt':str(root/'compile-receipt.json'),'sha256':sha(root/'compile-receipt.json'),'artifact':out['artifact'],'tests_passed':9}),flush=True)
