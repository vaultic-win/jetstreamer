"""Book the small epoch 169 operator build or its native fixture on the registered roster."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import LOCK, REVIEW, RT, TOOLS, need, pid1, private_dir, read, reference, revision, save

MIB = 1 << 20
GIB = 1 << 30
CAPS = dict(home=16*MIB, ram=512*MIB, cpu=500_000)
P74 = "d72fbcff69aecf51c001a962ab73f777f0e8f1b67d0b0f4140213df28f7ea8e6"
P74_PATH = RT/"epoch162-first-hourly-completion-20261127-v2/issued-price-v74/deployment-seal-receipt.json"
P169 = RT/"epoch169-from-73286733-20261129-v1"
P167 = "d1dde540c741446098f917d284a6c0a6"
LAUNCHED = "7e4d7e539b164002a42840e5059fdfa9"
INPUT_OP = P169/"input-operator-v1"
SERIAL = Path("/run/lock/horizon-epoch140-suffix-compiler.lock")
HELPER = RT/"epoch143-fifth-hourly-20261129-v1/parent-operator-v3/compiler_funding.py"
BOOKINGS = REVIEW/"one-core-preparation-v1"
SAVED = dict(path=str(P169/"split-v1/POST_GUARD.json"),sha256="06068791ca3261110ac9496ea56377fa6f76a8eb3474a44c87ef375796b86b1c")


def helper():
    need(reference(HELPER)["sha256"]=="118ead9bb1464230a9fe9d4223b8328657c23809cc6fe1b43082d03f5b57e0bf",
         "different current 169-aware fifth compiler formula")
    return runpy.run_path(str(HELPER))


def terms(whole,room):
    pub=whole["publication167_allocation"]
    audit=whole["original_172_accounting"]
    previous = whole["checkpoint_169_73286733_accounting"]
    checkpoint = whole.get("checkpoint_169_73293577_accounting")
    if checkpoint is None:
        need(whole["package"] == dict(path=str(P74_PATH), sha256=P74), "different historical checkpoint price")
        unit = "horizon-qualify-169-from-73286733-20261129-v1.service"
        invocation = LAUNCHED
    else:
        terminal = dict(path=str(P169/"split-v1/TERMINAL.json"),
                        sha256="38fc1fd73c656233b06b769bb3289ecbd2483ae60b554668599c9d1e7134c8e1")
        need(previous["phase"] == "terminal" and previous["owner"]["invocation_id"] == LAUNCHED
             and checkpoint["previous"]["previous_invocation"] == LAUNCHED and checkpoint["predecessor"] == terminal
             and checkpoint["charged"] and checkpoint["writer_enrolled"], "different predecessor or new 169 enrollment")
        unit = "horizon-qualify-169-from-73293577-20261129-v1.service"
        invocation = "ab5081beed154caab3f733312250aacd"
    expected = [dict(epoch=169, unit=unit, invocation_id=invocation)]
    if checkpoint is not None and checkpoint["phase"] == "terminal":
        path = RT/"epoch169-from-73293577-20261129-v1/split-v1/TERMINAL.json"
        closed = read(dict(path=str(path), sha256="6a6e4b4f928394ce51516b6c35ed7ec307334649de30acdba3c0b7418c993a05"))
        owner = checkpoint["owner"]
        need(owner["phase"] == "terminal" and owner["invocation_id"] == invocation
             and owner["unit"]["Id"] == unit and not owner["unit"]["ControlGroup"]
             and owner["actor"] == closed["held"] and owner["terminal"] == closed["pid1"]
             and closed["private_checkpoint_matched"] and closed["archive"]["typed_manifest"]["terminal"]["slot"] == 73_300_335
             and checkpoint["resident_bytes"] == 0 and checkpoint["additional_home"] == checkpoint["remaining_output"] + checkpoint["control"],
             "different 169 closure or retained output accounting")
        expected = []
    need(whole["package"] == room["provider"] and room["active169"] == expected
         and previous["writer_enrolled"] and whole["eighth_162_accounting"]["writer_enrolled"]
         and pub["charged"] and pub["cpu_micros_per_second"]==2_000_000 and pub["memory_max"]==8*GIB
         and pub["owner"]["phase"] in ("running","terminal") and
         (pub["owner"]["phase"]=="terminal" or pub["owner"]["native"]["InvocationID"]==P167)
         and audit["phase"]=="committed" and audit["retained_home_cap"]==288*GIB and audit["producer_ram"]==68*GIB
         and audit["guard_ram"]==GIB and audit["producer_quota_micros"]==500000 and audit["guard_quota_micros"]==250000
         and audit["reservation_ending_bytes"]==audit["resource_credit_bytes"]==0,
         "the active 169 reading or the 162, 167 or 172 commitments changed")
    margins=dict(home=room["available_for_input"]-CAPS["home"],ram=room["ram_after_other_bookings"]-CAPS["ram"],
                 cpu=room["cpu_after_other_bookings"]-CAPS["cpu"])
    return dict(fits=whole["fits"] and min(margins.values())>=0, caps=CAPS, margins=margins, room=room,
                publisher=dict(phase=pub["owner"]["phase"],cpu=pub["cpu_micros_per_second"],ram=pub["memory_max"]),
                retained_172= {k:audit[k] for k in ("phase","retained_home_cap","producer_ram","guard_ram")})


def current():
    entry=INPUT_OP/"stage.py"
    need(reference(entry)["sha256"]=="33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00",
         "different input pricing entry")
    api=runpy.run_path(str(entry))
    need(api["package"](INPUT_OP)["sha256"]=="928302f392d525b952d3faf7e7f9645933d9f5da0b44faaa855710f5828f335b",
         "different original 169 pricing operator")
    image=RT/"epoch143-fifth-hourly-20261129-v1/parent-build-v1/compiler.ext4"
    whole,room=helper()["current"](api,0 if image.exists() else 6*GIB)
    return whole,terms(whole,room)


def window(fleet):
    timer=read(fleet)["sole_next_timer"]
    output=subprocess.check_output(["/usr/bin/systemctl","show","--all","-p","Id,ActiveState,NextElapseUSecRealtime","--",timer],text=True)
    state=dict(line.split("=",1) for line in output.splitlines())
    need(state["Id"]==timer and state["ActiveState"]=="active","cadence timer is unavailable")
    due=int(subprocess.check_output(["/usr/bin/date","-u","-d",state["NextElapseUSecRealtime"],"+%s"]))
    seconds=min(240,int(due-time.time())-60)
    need(seconds>=90,"short native unit cannot finish before the existing cadence")
    return seconds


def previous(kind,rev):
    for p in sorted(BOOKINGS.glob(kind+"-*/EXIT.json"),reverse=True):
        exit_doc=read(reference(p))
        if exit_doc["code"]==0 and exit_doc["revision"]==rev:
            result=exit_doc["result"]
            read(result)
            return result
    return None


def run(kind,rev,whole,price):
    need(price["fits"],"the current whole roster cannot fund this short unit")
    private_dir(BOOKINGS)
    prior=previous(kind,rev)
    if prior:
        return dict(already_finished=prior)
    # Other compiler bookings use the same lock. The service takes it again with
    # --no-fork and holds it through exit, including if its parent is interrupted.
    with SERIAL.open("rb") as serial:
        fcntl.flock(serial,fcntl.LOCK_EX|fcntl.LOCK_NB)
    seconds=window(whole["fleet"])
    nonce=str(time.time_ns())
    unit=f"horizon-169-focused-tool-{kind}-{nonce}.service"
    stage=private_dir(BOOKINGS/(kind+"-"+nonce))
    roster=save(stage/"ROSTER.json",whole)
    prepare=HERE/("prepare.py" if kind=="build" else "register.py")
    booking=save(stage/"BOOKING.json",dict(schema="horizon-169-focused-tool-booking-v1",revision=rev,
                 unit=unit,roster=roster,price=price,seconds=seconds,entry=reference(prepare)))
    payload=["/usr/bin/python3","-IB",str(prepare),"build"]
    if kind=="fixture":
        tools=reference(TOOLS/"deployment-seal-receipt.json")
        parent = whole["package"]
        directory = Path(parent["path"]).parent
        version = int(directory.name.removeprefix("issued-price-v"))
        need(directory == P74_PATH.parent.parent / f"issued-price-v{version}" and version >= 74,
             "unexpected registration parent")
        payload=["/usr/bin/unshare","--mount","--propagation","private","/usr/bin/python3","-IB",
                 str(prepare),"fixture",str(version),parent["sha256"],tools["sha256"]]
    invocation=["/usr/bin/systemd-run","--quiet","--wait","--pipe","--service-type=exec","--unit="+unit,
                "--property=PrivateNetwork=yes","--property=PrivateMounts=yes","--property=MemoryMax=512M",
                "--property=MemorySwapMax=0","--property=CPUQuota=50%","--property=CPUQuotaPeriodSec=100ms",
                "--property=TasksMax=128","--property=RuntimeMaxSec="+str(seconds),"--property=TimeoutStopSec=10s",
                "--property=UMask=0077","--property=LimitCORE=0","--property=Restart=no",
                "--property=TemporaryFileSystem=/tmp:size=48M,noswap,mode=1777",
                "--setenv=HORIZON_FOCUSED_TOOL_BOOKING="+booking["path"],"--setenv=HORIZON_FOCUSED_TOOL_SHA="+booking["sha256"],
                "--","/usr/bin/flock","--nonblock","--no-fork",str(SERIAL),*payload]
    job=save(stage/"JOB.json",dict(booking=booking,argv=invocation))
    out=subprocess.run(invocation,capture_output=True,text=True)
    result=event=None
    if out.returncode==0:
        result=json.loads(out.stdout.strip().splitlines()[-1])
        owner=read(result)["owner"]
        need(owner["unit"]==unit,"completed a different preparation unit")
        event=pid1(owner)
    terminal=save(stage/"EXIT.json",dict(job=job,revision=rev,code=out.returncode,result=result,pid1=event,
                   stdout=out.stdout[-8192:],stderr=out.stderr[-8192:]))
    need(out.returncode==0,"short preparation failed; inspect "+terminal["path"])
    return dict(terminal=terminal,result=result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("check-saved","quote","build","fixture"))
    opts=p.parse_args()
    need(os.geteuid()==0 and __debug__,"use the owning root controller with validation")
    os.umask(0o077)
    rev=revision()
    if opts.action=="check-saved":
        whole=read(SAVED)["whole_roster"]
        room=helper()["price"](whole,disk_new=6*GIB-whole["fifth143_preparation"]["physical_compiler_bytes"],
                               available_home=whole["available_home"],available_ram=whole["available_ram"])
        result=terms(whole,room)
        need(result["margins"]==dict(home=-2057663563,ram=11677847552,cpu=750000) and not result["fits"],"different historical decision")
        print(json.dumps(dict(baseline=SAVED,result=result)),flush=True)
        return
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        whole,price=current()
        print(json.dumps(price),flush=True)
        if opts.action!="quote":
            print(json.dumps(run(opts.action,rev,whole,price)),flush=True)


if __name__=="__main__":
    main()
