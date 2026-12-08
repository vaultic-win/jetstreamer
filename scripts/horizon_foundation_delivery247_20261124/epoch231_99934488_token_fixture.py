"""Verify the live prestart hook with missing, stale and matching inert tokens."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

token_root=Path("/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1/tokens/qualification")
hook=Path("/var/lib/jetstreamer/horizon230-final-tail-tokens-v1/pre-start.sh")
sha="14c316bf3fc8ff28800c9b7bb673f42f95995a2a2b1ac0b9654c36c0a83832e0"
assert hashlib.sha256(hook.read_bytes()).hexdigest()==sha
assert os.geteuid()==0 and os.sched_getaffinity(0)=={7}
iid=os.environ["INVOCATION_ID"]
assert len(iid)==32 and iid!="a"*32
root=token_root/iid
root.mkdir(mode=0o755)
root.chmod(0o755)
payload=b'{"qualification_only":true}\n'

def create(name):
    directory=root/name
    directory.mkdir(mode=0o755)
    directory.chmod(0o755)
    token=directory/"guard-admission.json"
    with token.open("xb") as stream:
        stream.write(payload)
        os.fchmod(stream.fileno(),0o444)
        stream.flush()
        os.fsync(stream.fileno())

def hook_exit():
    return subprocess.run(["/usr/sbin/runuser","-u","ubuntu","--","/usr/bin/bash",hook,"0",root],
        env={"PATH":"/usr/sbin:/usr/bin:/bin","INVOCATION_ID":iid},capture_output=True,text=True,timeout=10).returncode

missing=hook_exit()
create("a"*32)
stale=hook_exit()
create(iid)
matching=hook_exit()
assert (missing,stale,matching)==(1,1,0)
print(json.dumps({"invocation_id":iid,"missing":missing,"stale":stale,"matching":matching,
                  "token_sha256":hashlib.sha256(payload).hexdigest()}))
