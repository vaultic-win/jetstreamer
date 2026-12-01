"""Qualify and seal the quarter-core input reader for epoch 169 after slot 73,423,877."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73423877 as intake
from following_prepare import git, need, read, reference, save, seal

PARENT = intake.ROOT / "input-operator-v1"
PACKAGE = intake.ROOT / "input-operator-v2"
SEALED = "f0125aa8c2e8c7c0d5735bbdebce629072ee2ed96b6bd0deec05483fc08ac828"
FIXTURE = "f1e56818227ec88da87f3bd108647b8ba0796ff349db743b1cd9d5273771ac44"
REFUSED = "e5659eabf8252674eadd817a3e363f61368d2586e3f077c52323224921f035ef"
CPU = 250_000
# The longest of the six adjacent successful half-core samples was 96.4 s.
# At a quarter core the five-minute ceiling also covers transfer variation.
RUNTIME = 300
EXIT_RESERVE = 30


def observation_window(fleet):
    timer = fleet["sole_next_timer"]
    need(fleet["owner"] == "/root" and timer.startswith("horizon-observer-")
         and timer.endswith(".timer") and "/" not in timer, "different observation owner or timer")
    show = subprocess.check_output(
        ["/usr/bin/systemctl", "show", timer, "-p", "ActiveState,NextElapseUSecRealtime"],
        timeout=10, text=True, env=dict(os.environ, LC_ALL="C", TZ="UTC"))
    props = dict(line.split("=", 1) for line in show.splitlines())
    need(props["ActiveState"] == "active" and props["NextElapseUSecRealtime"] not in ("", "n/a"),
         "the accepted observation timer has no armed deadline")
    deadline = int(subprocess.check_output(
        ["/usr/bin/date", "-u", "-d", props["NextElapseUSecRealtime"], "+%s"], timeout=5))
    return dict(timer=timer, deadline=deadline, minimum_seconds=RUNTIME + EXIT_RESERVE)


def fits_window(window):
    return window["deadline"] - time.time() > window["minimum_seconds"]


def checked_profile(mode, profile, room):
    if mode == "fixture":
        return profile
    need(profile["cpu_micros"] == 500000 and profile["properties"].count("CPUQuota=50%") == 1
         and profile["properties"].count("RuntimeMaxSec=15min") == 1, "different parent CPU or wall limit")
    props = [f"CPUQuota={CPU // 10000}%" if item == "CPUQuota=50%" else
             f"RuntimeMaxSec={RUNTIME}s" if item == "RuntimeMaxSec=15min" else item
             for item in profile["properties"]]
    margins = dict(profile["margin"], cpu=room["cpu_after_other_bookings"] - CPU)
    window = room["observation_window"]
    return dict(profile, cpu_micros=CPU, properties=props, margin=margins, observation_window=window,
                within_limits=min(margins.values()) >= 0 and fits_window(window))


def check_receipt(mode, intent, ticket, pair, parent, package, get_ref, get):
    if mode == "fixture":
        pin = get_ref(intake.P / "FIXTURE_READ_COMPLETE.json")
        need(pin["sha256"] == FIXTURE and get(pin)["intent"] == intent and ticket["operator"] == parent,
             "different original fixture or operator")
        return
    profile = ticket["profile"]
    price = get(ticket["price"])
    need(ticket["operator"] == price["operator"] == package and ticket["source"] == pair[mode]
         and profile == price["profiles"][mode] and profile["mode"] == mode and profile["within_limits"]
         and profile["cpu_micros"] == CPU and f"CPUQuota={CPU // 10000}%" in profile["properties"]
         and f"RuntimeMaxSec={RUNTIME}s" in profile["properties"]
         and profile["pinned_uri"] == pair[mode]["storage_url"] and ticket["exclusive_lock_through_exit"],
         "different quarter-core phase, booking, source or seal")


def checked_timing(pair):
    rows = []
    for boot in (73382400, 73389294, 73396174, 73403037, 73410088, 73417069):
        folder = intake.P.with_name(f"epoch169-after-{boot}-20261201-v1")
        for mode in ("terminal", "bootstrap"):
            receipt = reference(folder / (mode.upper() + "_READ_COMPLETE.json"))
            item = read(receipt)
            ticket = read(item["intent"])
            event = item["pid1"]
            stamp = int(item["unit"].removesuffix(".service").rsplit("-", 1)[1])
            need(item["exit"] == 0 and ticket["unit"] == event["UNIT"] == item["unit"]
                 and event["_PID"] == "1" and event["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
                 and ticket["profile"]["cpu_micros"] == 500000 and ticket["source"] == item["source"]
                 and item["intent"]["path"] == str(folder / f"{mode.upper()}_INTENT_{stamp}.json"),
                 "different historical transfer, CPU quota or native exit")
            elapsed = (int(event["__REALTIME_TIMESTAMP"]) * 1000 - stamp) / 1e9
            scaled = math.ceil(elapsed * 500000 / CPU * pair[mode]["size"] / item["source"]["size"])
            need(0 < scaled < RUNTIME, "nearby transfer exceeds the quarter-core service ceiling")
            rows.append(dict(mode=mode, receipt=receipt, elapsed_seconds=elapsed, scaled_seconds=scaled))
    return rows


def derive(parent_stage, policy_path):
    text = parent_stage.read_text()
    def replace(before, after):
        nonlocal text
        need(text.count(before) == 1, "different parent stage at " + before)
        text = text.replace(before, after)
    replace("OP = ROOT/'input-operator-v1'", "OP = ROOT/'input-operator-v2'")
    replace("BIND = Path('/run/horizon-169-input-73423877-v1')", "BIND = Path('/run/horizon-169-input-73423877-v2')")
    # Copy only the runtime functions so the sealed stage has no dependency on a checkout.
    policy = policy_path.read_text()
    start = policy.index("def observation_window(")
    stop = policy.index("\ndef checked_timing(")
    runtime = policy[start:stop].replace('intake.P / "FIXTURE_READ_COMPLETE.json"', 'P / "FIXTURE_READ_COMPLETE.json"')
    replace("def profile(mode,", f"CPU={CPU}\nRUNTIME={RUNTIME}\nEXIT_RESERVE={EXIT_RESERVE}\nFIXTURE={FIXTURE!r}\n"
            f"PARENT={str(PARENT)!r}\nPARENT_SHA={SEALED!r}\n\n{runtime}\ndef parent_profile(mode,")
    replace("def successful(unit):", "def profile(mode,pair,creds,witness,room):\n"
            "    return checked_profile(mode,parent_profile(mode,pair,creds,witness,room),room)\n\n\ndef successful(unit):")
    replace("ticket=read(intent);p=ticket['profile'];event=", "ticket=read(intent); parent=dict(path=str(Path(PARENT)/'deployment-seal-receipt.json'),sha256=PARENT_SHA)\n"
            "    check_receipt(mode,intent,ticket,pair,parent,package(OP),ref,read)\n    p=ticket['profile'];event=")
    replace("roster,room=funding(custody);stamp=", "roster,room=funding(custody);room['observation_window']=observation_window(read(room['fleet']));stamp=")
    replace("p=profiles[action];need(", "need(action != 'fixture', 'only the original verified fixture is used')\n        p=profiles[action];need(")
    replace("intent=save(P/(action.upper()", "need(fits_window(p['observation_window']), 'input phase would overlap the next observation')\n        intent=save(P/(action.upper()")
    compile(text, "stage.py", "exec")
    return text.encode()


def run(mode):
    repo = HERE.parents[1]
    path = Path(__file__).resolve()
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"), "unpublished policy")
    parent = dict(path=str(PARENT / "deployment-seal-receipt.json"), sha256=SEALED)
    api = runpy.run_path(str(PARENT / "stage.py"))
    need(api["package"](PARENT) == parent, "different parent input package")
    pair, custody, witness, creds = api["inputs"]()
    pins = dict(fixture=reference(intake.P / "FIXTURE_READ_COMPLETE.json"),
                refused=reference(intake.P / "INPUT_FIT_1796148526756262968.json"))
    need(pins["fixture"]["sha256"] == FIXTURE and pins["refused"]["sha256"] == REFUSED, "different qualification")
    fixture = read(pins["fixture"])
    need(api["confirm"]("fixture", fixture["intent"], pair, witness) == pins["fixture"], "different retained fixture")
    rows = checked_timing(pair)
    refused = read(pins["refused"])
    need(refused["operator"] == parent and refused["cpu_after_other_bookings"] == CPU, "different refused roster")
    latest = max(intake.ROOT.parent.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p:p.stat().st_mtime_ns)
    window = observation_window(read(reference(latest)))
    room = dict(refused, observation_window=window)
    profiles = {m:checked_profile(m,api["profile"](m,pair,creds,witness,room),room) for m in ("terminal", "bootstrap")}
    need(all(p["margin"]["cpu"] == 0 and min(p["margin"].values()) >= 0 for p in profiles.values()), "quarter-core charges do not fit")
    body = derive(PARENT / "stage.py", path)
    summary = dict(parent=parent, source_revision=revision, pinned_inputs=reference(intake.P / "CHECKPOINT_PAIR.json"),
                   custody=reference(intake.P / "PREDECESSOR_CUSTODY.json"), **pins, timing=rows,
                   phase_limit_seconds=RUNTIME, exit_reserve_seconds=EXIT_RESERVE, quarter_stage_sha256=sha256(body).hexdigest())
    if mode == "seal":
        staging = intake.ROOT / "input-source-v2"
        staging.mkdir(mode=0o700, exist_ok=True)
        intake.prior.persist(staging / "stage.py", body, 0o444)
        files = {"stage.py": (staging / "stage.py", 0o444), "stream.py": (PARENT / "stream.py", 0o444)}
        summary["operator"] = seal(PACKAGE, files, intake.ROOT / "INPUT_OPERATOR_V2_PLAN.json")
        handoff = intake.ROOT / "QUARTER_CORE_INPUT_HANDOFF.json"
        if handoff.exists():
            existing = reference(handoff)
            issued = read(existing)
            git(repo, "merge-base", "--is-ancestor", issued["source_revision"], revision)
            need(issued == dict(summary, source_revision=issued["source_revision"]),
                 "different previously issued quarter-core handoff")
            return existing
        return save(handoff, summary)
    return dict(summary, observation_window=window, seconds_remaining=window["deadline"]-time.time(),
                profiles={k:dict(margin=p["margin"],within_limits=p["within_limits"]) for k,p in profiles.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private input operator")
    os.umask(0o077)
    print(json.dumps(run(args.mode), sort_keys=True))
