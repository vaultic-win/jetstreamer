"""Read the actual predecessor closure after native full and strict verification."""
import json
from pathlib import Path
import re
import stat
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prepare_source import V, STATE, PROFILE, REG, IID, FIRST, PREV, OLD_LAST, bound

VERIFY=V/"horizon212-91671049-retained-private-verification-v1"
OUTPUT=Path("/home/ubuntu/.jetstreamer-private/qualification-212-91671049-retained-v1/output/epoch-212-slots-91635542-91671049.jet")


def check(ok,detail):
    if not ok: raise ValueError(detail)


def read(ref,path,*,body=False):
    check(ref["path"]==str(path) and re.fullmatch("[0-9a-f]{64}",ref["sha256"]) and path.resolve(strict=True)==path,"unexpected metadata reference")
    st=path.lstat()
    check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<4<<20,"metadata boundary")
    if not body: check(st.st_uid==0 and not st.st_mode&0o222,"unsealed operational proof")
    return bound(path,ref["sha256"])


def assess(full,strict,drain,completed):
    check(full["schema"]=="foundation-epoch212-91671049-independent-private-poh-v1" and full["full_poh_verified"] is True
          and (full["positions"],full["blocks"],full["skipped_slots"])==(35508,31000,4508),"full PoH required")
    check(strict["schema"]=="foundation-epoch212-91671049-strict-retained-overlap-v1" and strict["strict_overlap_accepted"] is True
          and strict["successor_invocation"]==IID and (strict["first_slot"],strict["last_slot"],strict["positions"],strict["blocks"],strict["skipped_slots"])==
          (FIRST,91664048,28507,24900,3607) and (strict["raw_write_start"],strict["raw_write_end_exclusive"])==(92024232604,92087357381),"strict original prefix")
    check(completed["schema"]=="foundation-epoch212-91671049-independent-private-full-and-overlap-v1" and
          completed["full_poh_verified"] is completed["strict_overlap_verified"] is True and completed["overlap_positions"]==28507,"combined proof")
    check(drain["guarded_producer_closed"] is True and drain["pid1_success_cursor"] and
          completed["verifier_invocation"]==drain["verifier_invocation"]==full["verifier_invocation"] and
          re.fullmatch("[0-9a-f]{32}",drain["verifier_invocation"]) and full["producer_invocation"]==completed["producer_invocation"]==IID,"invocation/drain")
    check(completed["launch"]==drain["launch"]==full["launch"] and completed["terminal"]==full["terminal"]==strict["successor"]
          and completed["full_poh"]==strict["successor_full_poh"] and completed["archive"]==full["archive"]==strict["successor_archive"]
          and completed["manifest"]==full["manifest"],"cross-joined verification receipts")
    check(all(x["publication_authorized"] is False for x in (full,strict,drain,completed)),"private verification scope")


def collect(digest):
    d=read(dict(path=str(VERIFY/"verified-drain.json"),sha256=digest),VERIFY/"verified-drain.json")
    c=read(d["completion"],VERIFY/"completion.json")
    p=read(c["full_poh"],VERIFY/"poh-completion.json")
    s=read(c["strict_overlap"],VERIFY/"strict-overlap.json")
    assess(p,s,d,c)
    launch=read(d["launch"],VERIFY/"launch.json")
    check(launch["owner"]["InvocationID"]==d["verifier_invocation"],"verifier launch")
    term=read(c["terminal"],STATE/"terminal.json")
    check(term["state"]=="checkpoint-verified" and term["producer_drained"] is term["guard_drained"] is True and
          term["invocation_id"]==IID and term["launch"]==dict(path=str(STATE/"cadence-registration.json"),sha256=REG)
          and term["recorded_positions"]==35508 and term["failure"] is None and term["publication_authorized"] is False,"producer closure")
    pexit=read(term["pid1_exit"],STATE/"exit/pid1-exit.json")
    check(pexit["producer_invocation"]==IID and pexit["launch"]==term["launch"],"PID 1 identity")
    pro=bound(STATE/"profile.json",PROFILE)
    info=term["private_output"]
    check(info["native_manifest_complete_verified"] is True and c["archive"]==info["archive"] and c["manifest"]==info["manifest"],"archive verification")
    for path,key in ((OUTPUT,"archive"),(Path(str(OUTPUT)+".segment.json"),"manifest")):
        st=path.lstat()
        check(path.resolve()==path and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and
              info[key]["path"]==str(path) and info[key]["identity"]==dict(device=st.st_dev,inode=st.st_ino,bytes=st.st_size,
              ctime_ns=st.st_ctime_ns,mtime_ns=st.st_mtime_ns),"retained output changed")
    m=read(info["manifest"],Path(str(OUTPUT)+".segment.json"),body=True)
    last=m["terminal"]
    check(last==info["terminal_checkpoint"] and set(last)==set(pro["checkpoint_obligations"]["91664048"]) and
          last["slot"]==PREV and last["slot_complete"] is True and last["last_blockhash"]==OLD_LAST and
          last["accounts_hash"]=="32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR" and
          m["bootstrap"]==info["bootstrap_checkpoint"]==pro["checkpoint_obligations"]["91635541"],"native ten-field tuple")
    check(m["epoch"]==212 and (m["output_slot_start"],m["output_slot_count"])==(FIRST,35508) and m["worker_executable_sha256"]==pro["worker"]["sha256"]
          and m["archive_sha256"]==info["archive"]["sha256"] and last["next_write_version"]>=92087357381 and
          m["emitted_raw_write_versions"]==dict(start=92024232604,end=last["next_write_version"]),"archive/raw cursor")
    return dict(native_checkpoint=last,checkpoint_obligations=pro["checkpoint_obligations"]|{str(PREV):last},manifest=c["manifest"],
                archive=c["archive"],terminal=c["terminal"],full=c["full_poh"],strict=c["strict_overlap"],drain_sha256=digest,
                prefix_raw_range=m["emitted_raw_write_versions"],future_strict_positions=35508,admitted=False)


if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: prefix.py ACTUAL_VERIFIED_DRAIN_SHA")
    print(json.dumps(collect(sys.argv[1]),indent=2,sort_keys=True))
