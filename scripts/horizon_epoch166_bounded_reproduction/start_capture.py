"""Fund a held epoch 166 capture and release its exact invocation."""

import argparse, fcntl, json, os, runpy, stat, subprocess, sys, time
from pathlib import Path
from types import SimpleNamespace
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent / "horizon_epoch170_checkpoint_suffix")]
import capture_enrollment as cap
import capture_enrollment_runtime as route
from following_prepare import save

assert os.geteuid() == 0 and __debug__
os.umask(0o077)
def cmd(*argv,**kwargs):
    return subprocess.check_output(list(map(str,argv)),text=True,**kwargs)

parser = argparse.ArgumentParser(description=__doc__)
routes = parser.add_mutually_exclusive_group()
routes.add_argument("--released-retry", action="store_true")
routes.add_argument("--next-checkpoint", action="store_true")
routes.add_argument("--following-checkpoint", action="store_true")
routes.add_argument("--verified-checkpoint", action="store_true")
routes.add_argument("--after-72022913", action="store_true")
routes.add_argument("--after-72029823", action="store_true")
routes.add_argument("--after-72036831", action="store_true")
routes.add_argument("--after-72043593", action="store_true")
routes.add_argument("--after-72050466", action="store_true")
routes.add_argument("--after-72057246", action="store_true")
routes.add_argument("--after-72064215", action="store_true")
parser.add_argument("--owner-seal-sha256")
args = parser.parse_args()
released = args.released_retry
exact_owner = any((args.after_72029823, args.after_72036831, args.after_72043593,
                   args.after_72050466, args.after_72057246, args.after_72064215))
successor = args.next_checkpoint or args.following_checkpoint or args.verified_checkpoint or args.after_72022913 or exact_owner
assert args.owner_seal_sha256 is None or exact_owner
if successor:
    from next166_enrollment import (AFTER_72029823, AFTER_72036831, AFTER_72043593, AFTER_72050466, AFTER_72057246, AFTER_72064215,
                                    AFTER_VERIFIED, FIRST, FOLLOWING, VERIFIED, operator)
    scope = (AFTER_72064215 if args.after_72064215 else
             AFTER_72057246 if args.after_72057246 else
             AFTER_72050466 if args.after_72050466 else
             AFTER_72043593 if args.after_72043593 else
             AFTER_72036831 if args.after_72036831 else
             AFTER_72029823 if args.after_72029823 else
             AFTER_VERIFIED if args.after_72022913 else VERIFIED if args.verified_checkpoint else
             FOLLOWING if args.following_checkpoint else FIRST)
    native = operator(scope, args.owner_seal_sha256)
    enrolled_pair = cap.parents
elif released:
    from private_state_receiver import receiver
    native, _ = receiver()
    enrolled_pair = cap.parents
else:
    native = cap.stable(route.STATE/"owner-tools-v2/horizon-epoch166-reproduction-admission", executable=True)[0]
    enrolled_pair = cap.active_capture_pair
owner = native["path"]
with Path("/run/horizon-epoch171-to136-g1.operation.lock").open("rb") as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    fleet_ref=cap.latest_fleet()
    fleet=cap.read(fleet_ref)
    provider, writer = enrolled_pair()
    timer=fleet["sole_next_timer"]
    due=cmd("/usr/bin/systemctl","show",timer,"-pNextElapseUSecRealtime","--value").strip()
    seconds = int(cmd("/usr/bin/date", "-d", due, "+%s")) - time.time() if due not in ("", "n/a", "0") else 0
    cap.need(seconds > 345, "epoch 166 release reached the observation cutoff before prestart")
    if successor:
        sealed = cap.selected(provider, scope.member)
        route = SimpleNamespace(**runpy.run_path(sealed["path"]))
        evidence = route.generation()
        if exact_owner:
            scratch = (route.RUN / "scratch").lstat()
            cap.need(stat.S_ISDIR(scratch.st_mode)
                     and (scratch.st_uid, scratch.st_gid, stat.S_IMODE(scratch.st_mode)) == (1001, 1003, 0o700),
                     "epoch 166 worker scratch must be created before startup")
        unit = route.manager(route.UNIT)
        if not unit["FragmentPath"]:
            assert route.drained(route.UNIT, unit)
            cmd("/usr/bin/systemctl", "link", evidence["unit_file"]["path"], timeout=20)
    route_options = dict(released=released, successor=route if successor else None)
    p=cap.quote("prestart",native,**route_options)
    assert p["fits"] and p["fleet"]==fleet_ref and (p["provider"], p["writer"]) == (provider, writer)
    assert min(p["margin"].values())>=0
    if not successor:
        assert p[cap.ACCOUNT]["additional_ram"]==12<<30 and min(p["margin"].values())>0
    price=save(route.STATE/"PRESTART_QUOTE.json",p)
    print(json.dumps(dict(prestart=price,margin=p["margin"])),flush=True)
    intent=save(route.INTENT,dict(schema="horizon-166-write-version-reproduction-start-intent-v1",
        epoch=166,producer_unit=route.UNIT,timer_unit=route.TIMER,fleet=fleet_ref,prestart=price,
        armed_floor=p["protected_raw_floor_bytes"],recorded_unix_seconds=int(time.time())))
    cmd("/usr/bin/systemctl","start",route.UNIT,timeout=20)
    actor=json.loads(cmd(owner,"owner","held",fleet_ref["path"],fleet_ref["sha256"],timeout=15))
    iid=actor["invocation_id"]
    held=save(route.STATE/"HELD_OWNER.json",actor)
    print(json.dumps(dict(held=held,iid=iid,pid=actor["producer_pid"])),flush=True)

    evidence=p[route.ACCOUNT]["evidence"]
    guard_qa=route.read(evidence["guard_qualification"])
    guard=guard_qa["guard"]
    template = guard_qa["cases"]["exact"]["plan"] if successor else guard_qa["static_controls"]["positive"]
    plan=route.read(template)
    plan.update(invocation_id=iid,minimum_free_bytes=actor["armed_floor"])
    plan_pin=save(route.STATE/"ACTUAL_GUARD_PLAN.json",plan)
    guard_cmd=[guard["path"],plan_pin["path"],"--plan-sha256",plan_pin["sha256"],"--self-sha256",guard["sha256"]]
    validation=json.loads(cmd(*guard_cmd,"--validate-plan-only",timeout=10))
    assert validation["validated"] and validation["unit"]==route.UNIT
    guard_receipts=Path(plan["receipt_directory"])
    cmd("/usr/bin/systemd-run","--quiet","--unit="+route.GUARD.removesuffix(".service"),
        "--on-active=1s","--on-unit-active=10s","--timer-property=AccuracySec=1s",
        "--timer-property=BindsTo="+route.UNIT,"--timer-property=After="+route.UNIT,
        "--timer-property=RemainAfterElapse=no","--property=CPUQuota=100%","--property=MemoryMax=1G",
        "--property=MemorySwapMax=0","--property=TasksMax=64","--property=Restart=no",
        "--property=ProtectHome=read-only","--property=ProtectSystem=strict","--property=PrivateNetwork=yes",
        "--property=ReadWritePaths="+str(guard_receipts),"--",*guard_cmd,timeout=20)
    def bind_guard():
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            candidates = []
            for sample_path in guard_receipts.glob("sample-*.json"):
                pin = cap.stable(sample_path)[0]
                sample = route.read(pin)
                stamp = sample["recorded_unix_seconds"]
                if (sample["producer_invocation_id"] == iid and sample["trip_reason"] is None
                        and 0 <= int(time.time()) - stamp <= 120):
                    candidates.append((stamp, sample["guard_invocation_id"], pin))
            for _, guard_iid, pin in sorted(candidates, key=lambda item: item[:2], reverse=True):
                events = cmd("/usr/bin/journalctl", "--no-pager", "-o", "json", "_PID=1",
                             "UNIT="+route.GUARD, "INVOCATION_ID="+guard_iid,
                             "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448", timeout=10).splitlines()
                if len(events) == 1:
                    timer_state = route.manager(route.TIMER)
                    assert timer_state["ActiveState"] == "active" and timer_state["Triggers"] == route.GUARD
                    published = save(route.STATE / "FIRST_GUARD.json",
                                     dict(guard_invocation=guard_iid, receipt=pin, timer=timer_state))
                    print(json.dumps(dict(first_guard=published)), flush=True)
                    return
            time.sleep(.25)
        raise RuntimeError("no recent successful native raw-floor guard for the held capture")

    if args.after_72022913 or exact_owner:
        post = cap.quote("post-guard", native, bind_guard=bind_guard, **route_options)
    else:
        bind_guard()
        post = cap.quote("post-guard", native, **route_options)
    assert post["fits"] and post["candidate"]["invocation_id"]==iid and post["fleet"]==fleet_ref
    assert post[route.ACCOUNT]["retained_170_replay"] == p[route.ACCOUNT]["retained_170_replay"]
    newest=cap.latest_fleet()
    assert newest==fleet_ref and enrolled_pair() == (provider, writer)
    assert int(time.time())<=min(p["expires_unix_seconds"],post["expires_unix_seconds"])
    post_pin=save(route.STATE/"POST_GUARD_QUOTE.json",post)
    grant=save(route.ADMISSION,dict(schema="horizon-166-write-capture-native-release-v1",
        start_intent=intent,postguard=post_pin,resource_credit_bytes=0,recorded_unix_seconds=int(time.time())))
    temporary=route.BARRIER.with_name("allow."+iid)
    with temporary.open("xb") as file:
        os.fchmod(file.fileno(),0o444)
        file.write(iid.encode()); file.flush(); os.fsync(file.fileno())
    assert not os.path.lexists(route.BARRIER)
    temporary.rename(route.BARRIER)
    directory=os.open(route.BARRIER.parent,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(directory)
    finally: os.close(directory)
    print(json.dumps(dict(grant=grant,iid=iid,margin=post["margin"])),flush=True)
