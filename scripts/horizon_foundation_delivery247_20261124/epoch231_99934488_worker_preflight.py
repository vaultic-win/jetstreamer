"""Require the admitted limits before the epoch 231 direct worker compiler starts Cargo."""
from hashlib import sha256
import json,os,socket
from pathlib import Path
import subprocess
kit=Path(__file__).resolve().parent
assert os.geteuid()==os.getegid()==1000 and os.sched_getaffinity(0)=={36,37}
assert {name for _,name in socket.if_nameindex()}=={"lo"}
iid=os.environ["INVOCATION_ID"]
group=Path("/sys/fs/cgroup/system.slice/qa-foundation-231-99934488-retained-worker-build-v1.service")
assert Path("/proc/self/cgroup").read_text().splitlines()==["0::/system.slice/qa-foundation-231-99934488-retained-worker-build-v1.service"]
assert (group/"memory.max").read_text().strip()==str(24<<30)
assert (group/"memory.swap.max").read_text().strip()=="0"
assert (group/"cpuset.cpus.effective").read_text().strip()=="36-37"
for directory in (Path("/home/ubuntu/.jetstreamer-private/epoch231-99934488-worker-source-v1"),Path("/home/ubuntu/.cargo"),Path("/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu")):
    mode=subprocess.check_output(["/usr/bin/findmnt","-T",str(directory),"-no","OPTIONS"],text=True).strip().split(",")
    assert "ro" in mode,directory
scratch=subprocess.check_output(["/usr/bin/findmnt","-T","/tmp","-no","FSTYPE,OPTIONS"],text=True).strip().split()
assert scratch[0]=="tmpfs" and {"noswap","rw","nodev","nosuid"}<=set(scratch[1].split(","))
fs=os.statvfs("/tmp")
assert fs.f_blocks*fs.f_frsize==8<<30
credential=Path(os.environ["CREDENTIALS_DIRECTORY"])/"admission.json"
admitted=json.loads(credential.read_bytes())
assert admitted["schema"]=="foundation-epoch231-99934488-retained-worker-build-admission-v1"
assert admitted["cpus"]==[36,37] and admitted["ram_bytes"]==24<<30 and admitted["home_bytes"]==64<<20
assert admitted["actor"]["sha256"]==sha256((kit/"build.sh").read_bytes()).hexdigest()
assert admitted["preflight"]["sha256"]==sha256(Path(__file__).read_bytes()).hexdigest()
assert admitted["recipe"]["sha256"]==sha256((kit/"recipe.json").read_bytes()).hexdigest()
assert not admitted["publication_authorized"]
