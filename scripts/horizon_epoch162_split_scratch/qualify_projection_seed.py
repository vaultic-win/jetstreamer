"""Exercise the exact mounted ledgers with their real producer identity and a 0077 launcher umask."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from projection_seed import repair_layout


def run(operator, scratch, *, sealed_repair=False):
    if os.geteuid() != 0 or os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"):
        raise ValueError("qualification requires a private root mount namespace")
    source=(operator/"layout.py").read_text()
    checksum=hashlib.sha256(source.encode()).hexdigest()
    seal=json.loads((operator/"deployment-seal-receipt.json").read_bytes())
    if not any(m["name"]=="layout.py" and m["sha256"]==checksum for m in seal["members"]):
        raise ValueError("different source layout")
    syscall=lambda *args:subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
    cases=[]
    for repaired in ((True,) if sealed_repair else (False,True)):
        api={"__name__":"seed_qualification"}
        exec(compile(repair_layout(source) if repaired and not sealed_repair else source,"layout.py","exec"),api)
        scope=api["scope"]()
        runroot=api["RUN"]
        bindings=[r for r in scope["profile"]["readonly_projections"] if Path(r["readonly_view"]).is_relative_to(runroot)]
        indexes=[r for r in bindings if "compact-indexes" in Path(r["readonly_view"]).parts]
        if not indexes:
            raise ValueError("scope lacks native compact indexes")
        members=[Path(r["readonly_view"]).relative_to(runroot) for r in bindings]
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            base=Path(tmp); api["PRIVATE"]=base
            image=base/"fixture.ext4"; target=Path("/mnt")
            api["prepare_image"](base,image,members,size=112<<20)
            syscall("/usr/bin/mount","-o","loop,ro,noload,nosuid,nodev",str(image),str(target))
            mounted=[]
            try:
                for row in indexes:
                    p=target/Path(row["readonly_view"]).relative_to(runroot)
                    mounted.append(p)
                    syscall("/usr/bin/mount","--bind",row["source"],str(p))
                    syscall("/usr/bin/mount","-o","remount,bind,ro,nosuid,nodev",str(p))
                probe=subprocess.run(["/usr/bin/setpriv","--reuid=1001","--regid=1003","--clear-groups",
                    "/usr/bin/python3","-IB","-c",
                    "import os,sys; from pathlib import Path; assert os.geteuid()==1001 and os.getegid()==1003; "
                    "paths=list(map(Path,sys.argv[1:])); print([(p.name,p.open('rb').read(4).hex()) for p in paths])",
                    *map(str,mounted)],capture_output=True,text=True)
                if repaired and probe.returncode or not repaired and (not probe.returncode or "PermissionError" not in probe.stderr):
                    raise ValueError("unexpected producer access: "+probe.stderr)
                cases.append(dict(repaired=repaired,exit=probe.returncode,projections=len(mounted),
                                  directory_mode=oct((target/"ledger/compact-indexes").stat().st_mode&0o777),
                                  producer_uid=1001,producer_gid=1003,umask="0077",readback=probe.stdout.strip()))
            finally:
                for p in reversed(mounted):
                    syscall("/usr/bin/umount",str(p))
                syscall("/usr/bin/umount",str(target))
    return dict(original_layout=checksum,scope=scope["first_slot"],cases=cases,sealed_repair=sealed_repair)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operator",nargs="+",type=Path)
    args=cli.parse_args()
    if os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"):
        raise ValueError("use unshare --mount --propagation private")
    os.umask(0o077)
    subprocess.run(["/usr/bin/mount","-t","tmpfs","-o","size=64M,noswap,mode=1777","tmpfs","/tmp"],check=True)
    print(json.dumps([run(p,Path("/tmp")) for p in args.operator],sort_keys=True))
