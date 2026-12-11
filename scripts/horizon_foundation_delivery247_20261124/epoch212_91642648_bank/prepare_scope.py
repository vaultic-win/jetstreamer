"""Transport-only adapter to the qualified Rust epoch212 scope/Bank consumer."""
import hashlib,json,subprocess
from pathlib import Path
KIT=Path('/var/lib/jetstreamer/horizon212-91642648-frozen-bank-dec11-v1')
def invoke(command,data):
 binding=json.loads((KIT/'rust-consumer.json').read_bytes())
 p=Path(binding['path'])
 with p.open('rb') as f: actual=hashlib.file_digest(f,'sha256').hexdigest()
 if actual!=binding['sha256']:raise ValueError('qualified Rust consumer changed')
 return json.loads(subprocess.check_output([str(p),command],input=json.dumps(data).encode(),timeout=120))
def deployment_scope(completion):
 return invoke('scope',{'binding':json.loads((KIT/'input-binding.json').read_bytes()),'accepted_observation':completion})
def compare(result,scope,invocation):
 return invoke('compare',{'result':result,'scope':scope,'invocation':invocation})
