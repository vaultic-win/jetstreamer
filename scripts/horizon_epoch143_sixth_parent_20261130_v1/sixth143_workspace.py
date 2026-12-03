"""Allocate a private native build filesystem from the issued sixth-parent compiler price."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import re
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sixth143_compiler import DEST, SOURCE
from sixth143_inputs import BASE, git, need, read, reference, save
from sixth143_room import IMAGE, OPERATOR


def terminal(unit):
    journal=subprocess.check_output(["journalctl","-q","--no-pager","-o","json","_PID=1","UNIT="+unit,
                                     "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"],text=True)
    rows=[json.loads(line) for line in journal.splitlines()]
    if not rows:
        return None
    event,=rows
    need(event["UNIT"]==unit and len(event["INVOCATION_ID"])==32, "unexpected filesystem initialization terminal")
    return event


def provision(*, base=BASE, dest=DEST, source=SOURCE, image=IMAGE, operator=OPERATOR, ordinal="sixth",
              isolated_quote=False):
    repo = HERE.parents[1]
    revision = git(repo,"rev-parse","HEAD").decode().strip()
    git(repo,"merge-base","--is-ancestor",revision,"origin/account-updates")
    need(git(repo,"show",revision+":"+str(Path(__file__).relative_to(repo))) == Path(__file__).read_bytes(),
         "unpublished compiler allocator")
    need(reference(dest/"deployment-seal-receipt.json") == operator, "different compiler enrollment")
    book = runpy.run_path(str(dest/"book.py"))
    api = runpy.run_path(str(book["PRICER"]/"stage.py"))
    book["verify_source"](api, source)
    with api["LOCK"].open("rb") as lock, book["SERIAL"].open("rb") as serial:
        fcntl.flock(lock,fcntl.LOCK_EX)
        fcntl.flock(serial,fcntl.LOCK_EX|fcntl.LOCK_NB)
        done = base/"PARENT_COMPILER_FILESYSTEM.json"
        intent_path = base/"PARENT_COMPILER_FILESYSTEM_INTENT.json"
        if done.is_file():
            rec = reference(done)
            data = read(rec)
            need(data["operator"]==operator and data["identity"]==book["image_identity"](image)
                 and data["intent"]==reference(intent_path), "different accepted build filesystem")
            return rec
        if isolated_quote:
            # The sealed provider needs its own module search path.
            reply = subprocess.check_output(
                [sys.executable, "-IB", str(dest / "book.py"), "quote", str(source)], timeout=300,
            )
            price = json.loads(reply)
        else:
            price = book["funding"](api, 7200)
        need(price["room"]["preceding_drained"] and price["fits"], "compiler does not fit")
        stage = image.parent
        stage.mkdir(mode=0o700,exist_ok=True)
        (stage/"work").mkdir(mode=0o700,exist_ok=True)
        if intent_path.exists():
            intent = reference(intent_path)
            plan = read(intent)
            need(plan["operator"]==operator and plan["bytes"]==book["DISK"] and plan["target"]==str(image)
                 and re.fullmatch(rf"horizon-143-{ordinal}-filesystem-[0-9]+",plan["unit_prefix"]),
                 "changed filesystem intent")
        else:
            need(not image.exists() and price["room"]["reserved_future_image_bytes"] == book["DISK"],
                 "unowned build image or incomplete physical reservation")
            now=time.time_ns()
            fit=save(base/f"PARENT_COMPILER_FILESYSTEM_FIT_{now}.json",price)
            plan=dict(unit_prefix=f"horizon-143-{ordinal}-filesystem-{now}",fit=fit,target=str(image),bytes=book["DISK"],
                      operator=operator,revision=revision)
            intent=save(intent_path,plan)
        tmp=stage/"pending.ext4"
        attempts = sorted(stage.glob("FS_INVOCATION_*.json"))
        event = None
        if attempts:
            last = read(reference(attempts[-1]))
            need(last["intent"] == intent and re.fullmatch(re.escape(plan["unit_prefix"])+r"-[0-9]+\.service",last["unit"]),
                 "foreign filesystem invocation")
            state = subprocess.check_output(["systemctl","show","-p","ActiveState","--value",last["unit"]],text=True).strip()
            need(state in ("inactive","failed"), "the previous filesystem allocation is still running")
            event = terminal(last["unit"])
        if not image.exists():
            if not tmp.exists():
                need(not attempts, "in-flight filesystem inode disappeared")
                fd=os.open(tmp,os.O_EXCL|os.O_NOFOLLOW|os.O_CREAT|os.O_WRONLY,0o600)
                os.close(fd)
            st=tmp.lstat()
            need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o600
                 and tmp.resolve(strict=True)==tmp and st.st_nlink==1 and st.st_size in (0,book["DISK"]),
                 "different in-flight build image")
            fid=[st.st_dev, st.st_ino]
            if attempts:
                need(last["file"] == fid, "initializer inode changed")
            if not event:
                now=time.time_ns()
                unit=f"{plan['unit_prefix']}-{now}.service"
                save(stage/f"FS_INVOCATION_{now}.json",dict(unit=unit,intent=intent,file=fid))
                script='set -eu\n/usr/bin/fallocate -l "$2" "$1"\n/usr/sbin/mkfs.ext4 -q -F -E nodiscard,lazy_itable_init=0,lazy_journal_init=0 "$1"'
                props=["MemoryMax=128M","MemorySwapMax=0","CPUQuota=50%","NoNewPrivileges=yes","PrivateNetwork=yes",
                       "PrivateDevices=yes","ProtectSystem=strict","ProtectHome=read-only","PrivateTmp=yes","Restart=no",
                       "TasksMax=12","RuntimeMaxSec=5min","ReadWritePaths="+str(tmp)]
                subprocess.run(["systemd-run","--quiet","--wait","--service-type=exec","--unit="+unit,
                                *["--property="+i for i in props],"--","/bin/sh","-ec",script,"build-fs",str(tmp),
                                str(book["DISK"])],check=True)
                event=terminal(unit)
            need(event and [tmp.stat().st_dev,tmp.stat().st_ino] == fid, "different completed initializer inode")
            with tmp.open("rb") as fh:
                os.fsync(fh.fileno())
            need(subprocess.check_output(["blkid","-s","TYPE","-o","value",str(tmp)],text=True).strip()=="ext4",
                 "private allocation lacks an ext4 superblock")
            os.rename(tmp,image)
            fd=os.open(stage,os.O_DIRECTORY)
            try: os.fsync(fd)
            finally: os.close(fd)
        identity=book["image_identity"](image)
        last=read(reference(sorted(stage.glob("FS_INVOCATION_*.json"))[-1]))
        need(event and event["UNIT"] == last["unit"] and last["intent"] == intent and
             last["file"] == [image.stat().st_dev, image.stat().st_ino] and
             subprocess.check_output(["blkid","-s","TYPE","-o","value",str(image)],text=True).strip()=="ext4",
             "different native filesystem initialization")
        return save(done,dict(intent=intent,operator=operator,identity=identity,terminal=event,source_revision=revision))


if __name__ == "__main__":
    os.umask(0o077)
    need(os.geteuid()==0, "requires access to the sealed compiler booking")
    print(json.dumps(provision()),flush=True)
