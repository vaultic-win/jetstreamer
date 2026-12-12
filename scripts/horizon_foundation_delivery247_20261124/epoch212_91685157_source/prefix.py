"""Read the actual predecessor closure after native full and strict verification."""
import json
from pathlib import Path
import re
import stat
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prepare_source import V, STATE, PROFILE, REG, IID, FIRST, PREV, OLD_LAST, bound

VERIFY=V/"horizon212-91677935-retained-private-verification-v1"
OUTPUT=Path("/home/ubuntu/.jetstreamer-private/qualification-212-91677935-retained-v1/output/epoch-212-slots-91635542-91677935.jet")


def check(ok,detail):
    if not ok: raise ValueError(detail)


def read(ref,path,*,body=False):
    check(ref["path"]==str(path) and re.fullmatch("[0-9a-f]{64}",ref["sha256"]) and path.resolve(strict=True)==path,"unexpected metadata reference")
    st=path.lstat()
    check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<4<<20,"metadata boundary")
    if not body: check(st.st_uid==0 and not st.st_mode&0o222,"unsealed operational proof")
    return bound(path,ref["sha256"])


def assess(full,strict,drain,completed):
    check(full["schema"]=="foundation-epoch212-91677935-independent-private-poh-v1" and full["full_poh_verified"] is True
          and (full["positions"],full["blocks"],full["skipped_slots"])==(42394,37000,5394),"full PoH required")
    check(strict["schema"]=="foundation-epoch212-91677935-strict-retained-overlap-v1" and strict["strict_overlap_accepted"] is True
          and strict["successor_invocation"]==IID and (strict["first_slot"],strict["last_slot"],strict["positions"],strict["blocks"],strict["skipped_slots"])==
          (FIRST,91671049,35508,31000,4508) and (strict["raw_write_start"],strict["raw_write_end_exclusive"])==(92024232604,92103290853),"strict original prefix")
    check(completed["schema"]=="foundation-epoch212-91677935-independent-private-full-and-overlap-v1" and
          completed["full_poh_verified"] is completed["strict_overlap_verified"] is True and completed["overlap_positions"]==35508,"combined proof")
    check(drain["guarded_producer_closed"] is True and drain["pid1_success_cursor"] and
          completed["verifier_invocation"]==drain["verifier_invocation"]==full["verifier_invocation"] and
          re.fullmatch("[0-9a-f]{32}",drain["verifier_invocation"]) and full["producer_invocation"]==completed["producer_invocation"]==IID,"invocation/drain")
    check(completed["launch"]==drain["launch"]==full["launch"] and completed["terminal"]==full["terminal"]==strict["successor"]
          and completed["full_poh"]==strict["successor_full_poh"] and completed["archive"]==full["archive"]==strict["successor_archive"]
          and completed["manifest"]==full["manifest"],"cross-joined verification receipts")
    check(all(x["publication_authorized"] is False for x in (full,strict,drain,completed)),"private verification scope")


DRAIN="a935bceb7eb8ee6ff115e2bfe4ac21d5f0517323dc1c28672099f66b37db10f9"
FULL="37b92009dd0388f034937de07a6322599c47119133b5452e97fd9388ded187fe"
STRICT="779f8212811ef69388520439fc95166497db079e0c59e68b4269f8282bea9492"
COMBINED="1fef24ae229985529c662d98673e6cc227179e9081dbec30ac03b9e460501961"
TERMINAL="0642cfaa7efc89d6b263b4c113f5b9aa1d898339cd35b1d7a9275edfc264a007"


def collect(digest):
    check(digest==DRAIN,"unexpected predecessor drain")
    d=read(dict(path=str(VERIFY/"verified-drain.json"),sha256=digest),VERIFY/"verified-drain.json")
    c=read(d["completion"],VERIFY/"completion.json")
    p=read(c["full_poh"],VERIFY/"poh-completion.json")
    s=read(c["strict_overlap"],VERIFY/"strict-overlap.json")
    assess(p,s,d,c)
    check(d["completion"]["sha256"]==COMBINED and c["full_poh"]["sha256"]==FULL and
          c["strict_overlap"]["sha256"]==STRICT and c["terminal"]["sha256"]==TERMINAL,"wrong closure chain")
    launch=read(d["launch"],VERIFY/"launch.json")
    check(launch["owner"]["InvocationID"]==d["verifier_invocation"]=="58064d3f30da4758ab6b499da56705c2","verifier launch")
    term=read(c["terminal"],STATE/"terminal.json")
    check(term["state"]=="checkpoint-verified" and term["producer_drained"] is term["guard_drained"] is True and
          term["invocation_id"]==IID and term["launch"]==dict(path=str(STATE/"cadence-registration.json"),sha256=REG)
          and term["recorded_positions"]==42394 and term["failure"] is None and term["publication_authorized"] is False,"producer closure")
    pexit=read(term["pid1_exit"],STATE/"exit/pid1-exit.json")
    check(pexit["producer_invocation"]==IID and pexit["launch"]==term["launch"],"PID 1 identity")
    pro=bound(STATE/"profile.json",PROFILE)
    check(s["predecessor_verified_drain"]==pro["predecessor_poh_drain"] and
          s["predecessor"]==pro["predecessor_terminal"],"prior coverage changed")
    info=term["private_output"]
    check(info["native_manifest_complete_verified"] is True and c["archive"]==info["archive"] and c["manifest"]==info["manifest"],"archive verification")
    for path,key in ((OUTPUT,"archive"),(Path(str(OUTPUT)+".segment.json"),"manifest")):
        st=path.lstat()
        check(path.resolve()==path and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and
              info[key]["path"]==str(path) and info[key]["identity"]==dict(device=st.st_dev,inode=st.st_ino,bytes=st.st_size,
              ctime_ns=st.st_ctime_ns,mtime_ns=st.st_mtime_ns),"retained output changed")
    m=read(info["manifest"],Path(str(OUTPUT)+".segment.json"),body=True)
    last=m["terminal"]
    check(last==info["terminal_checkpoint"] and set(last)==set(pro["checkpoint_obligations"]["91671049"]) and
          last["slot"]==PREV and last["slot_complete"] is True and last["last_blockhash"]==OLD_LAST and
          last["accounts_hash"]=="3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe" and
          m["bootstrap"]==info["bootstrap_checkpoint"]==pro["checkpoint_obligations"]["91635541"],"native ten-field tuple")
    check(m["epoch"]==212 and (m["output_slot_start"],m["output_slot_count"])==(FIRST,42394) and m["worker_executable_sha256"]==pro["worker"]["sha256"]
          and m["archive_sha256"]==info["archive"]["sha256"] and last["next_write_version"]==92118811955 and
          m["emitted_raw_write_versions"]==dict(start=92024232604,end=last["next_write_version"]),"archive/raw cursor")
    return dict(completion=d["completion"],pid1_exit=term["pid1_exit"],launch=d["launch"],
                verified_drain=dict(path=str(VERIFY/"verified-drain.json"),sha256=digest),native_checkpoint=last,checkpoint_obligations=pro["checkpoint_obligations"]|{str(PREV):last},manifest=c["manifest"],
                archive=c["archive"],terminal=c["terminal"],full=c["full_poh"],strict=c["strict_overlap"],drain_sha256=digest,
                prefix_raw_range=m["emitted_raw_write_versions"],future_strict_positions=42394,admitted=False)


if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: prefix.py ACTUAL_VERIFIED_DRAIN_SHA")
    print(json.dumps(collect(sys.argv[1]),indent=2,sort_keys=True))
