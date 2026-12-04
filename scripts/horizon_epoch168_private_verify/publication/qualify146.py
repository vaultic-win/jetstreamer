"""Exercise sealed epoch 146 enrollment in private mount and network namespaces."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import enroll146 as route
from fixture167 import fixture_limit, private_overlay
from fixture_writer_cutover import THIS as CUTOVER_FIXTURE, UNIT, exercise
from following_prepare import git, save
from qualify_current167 import immutable, member_values, proposal, stage
from stage_adjacent_hourly170 import LOCK

REPO = HERE.parents[2]
SHARED = route.shared
need, read = route.need, route.read
REGISTRATION = SHARED.PRIVATE / "anza-146-v7-registration/REGISTRATION.json"
REGISTRATION_SHA = "f1a81bde52082b372eb4675452ac331735e4fffedd0cd3078b805a0634086ccf"
V8_REGISTRATION = SHARED.PRIVATE / "anza-146-v8-registration/REGISTRATION.json"
V9_REGISTRATION = SHARED.PRIVATE / "anza-146-v9-registration/REGISTRATION.json"
V10_REGISTRATION = SHARED.PRIVATE / "anza-146-v10-registration/REGISTRATION.json"
V11_REGISTRATION = SHARED.PRIVATE / "anza-146-v11-registration/REGISTRATION.json"
V12_REGISTRATION = SHARED.PRIVATE / "anza-146-v12-registration/REGISTRATION.json"
V13_REGISTRATION = SHARED.PRIVATE / "anza-146-v13-registration/REGISTRATION.json"
V14_REGISTRATION = SHARED.PRIVATE / "anza-146-v14-registration/REGISTRATION.json"
V15_REGISTRATION = SHARED.PRIVATE / "anza-146-v15-registration/REGISTRATION.json"
V16_REGISTRATION = SHARED.PRIVATE / "anza-146-v16-registration/REGISTRATION.json"
V17_REGISTRATION = SHARED.PRIVATE / "anza-146-v17-registration/REGISTRATION.json"
V18_REGISTRATION = SHARED.PRIVATE / "anza-146-v18-registration/REGISTRATION.json"
V19_REGISTRATION = SHARED.PRIVATE / "anza-146-v19-registration/REGISTRATION.json"
V20_REGISTRATION = SHARED.PRIVATE / "anza-146-v20-registration/REGISTRATION.json"
V21_REGISTRATION = SHARED.PRIVATE / "anza-146-v21-registration/REGISTRATION.json"
V22_REGISTRATION = SHARED.PRIVATE / "anza-146-v22-registration/REGISTRATION.json"
V23_REGISTRATION = SHARED.PRIVATE / "anza-146-v23-registration/REGISTRATION.json"
V24_REGISTRATION = SHARED.PRIVATE / "anza-146-v24-registration/REGISTRATION.json"
V25_REGISTRATION = SHARED.PRIVATE / "anza-146-v25-registration/REGISTRATION.json"
V26_REGISTRATION = SHARED.PRIVATE / "anza-146-v26-registration/REGISTRATION.json"
V27_REGISTRATION = SHARED.PRIVATE / "anza-146-v27-registration/REGISTRATION.json"
V28_REGISTRATION = SHARED.PRIVATE / "anza-146-v28-registration/REGISTRATION.json"
V29_REGISTRATION = SHARED.PRIVATE / "anza-146-v29-registration/REGISTRATION.json"
V30_REGISTRATION = SHARED.PRIVATE / "anza-146-v30-registration/REGISTRATION.json"
V31_REGISTRATION = SHARED.PRIVATE / "anza-146-v31-registration/REGISTRATION.json"
V32_REGISTRATION = SHARED.PRIVATE / "anza-146-v32-registration/REGISTRATION.json"
V33_REGISTRATION = SHARED.PRIVATE / "anza-146-v33-registration/REGISTRATION.json"
V34_REGISTRATION = SHARED.PRIVATE / "anza-146-v34-registration/REGISTRATION.json"
V35_REGISTRATION = SHARED.PRIVATE / "anza-146-v35-registration/REGISTRATION.json"
V36_REGISTRATION = SHARED.PRIVATE / "anza-146-v36-registration/REGISTRATION.json"
V37_REGISTRATION = SHARED.PRIVATE / "anza-146-v37-registration/REGISTRATION.json"
V38_REGISTRATION = SHARED.PRIVATE / "anza-146-v38-registration/REGISTRATION.json"
SCHEMA = "horizon-epoch146-live-enrollment-qualification-v1"
OLD_WRITER_REFUSAL = "Error: active writer did not enroll this epoch 146 publisher"
META = 16 << 20
MEMORY = 8 << 30
CPU = 2_000_000
CUTOVER_TIMEOUT = 270


def revision(*, published=False):
    source = git(REPO, "rev-parse", "HEAD").decode().strip()
    if published:
        git(REPO, "merge-base", "--is-ancestor", source, "origin/account-updates")
    tracked = [HERE / name for name in (
        "qualify146.py", "issue146.py", "enroll146.py", "cadence.py", "cadence167.py",
        "capacity146.py", "transition146.py", "qualify_current167.py", "fixture167.py",
    )]
    for path in (*tracked, CUTOVER_FIXTURE):
        need(git(REPO, "show", f"{source}:{path.relative_to(REPO)}") == path.read_bytes(),
             f"changed epoch 146 source: {path}")
    return source


def registration(expected=None):
    expected = expected or dict(path=str(REGISTRATION), sha256=REGISTRATION_SHA)
    path = Path(expected["path"])
    paths = {REGISTRATION: 7, V8_REGISTRATION: 8, V9_REGISTRATION: 9, V10_REGISTRATION: 10, V11_REGISTRATION: 11, V12_REGISTRATION: 12, V13_REGISTRATION: 13,
             V14_REGISTRATION: 14, V15_REGISTRATION: 15, V16_REGISTRATION: 16, V17_REGISTRATION: 17,
             V18_REGISTRATION: 18, V19_REGISTRATION: 19, V20_REGISTRATION: 20, V21_REGISTRATION: 21, V22_REGISTRATION: 22, V23_REGISTRATION: 23,
             V24_REGISTRATION: 24, V25_REGISTRATION: 25, V26_REGISTRATION: 26,
             V27_REGISTRATION: 27, V28_REGISTRATION: 28, V29_REGISTRATION: 29, V30_REGISTRATION: 30, V31_REGISTRATION: 31, V32_REGISTRATION: 32, V33_REGISTRATION: 33, V34_REGISTRATION: 34, V35_REGISTRATION: 35, V36_REGISTRATION: 36, V37_REGISTRATION: 37, V38_REGISTRATION: 38}
    need(path in paths and (path != REGISTRATION or expected["sha256"] == REGISTRATION_SHA),
         "unknown epoch 146 registration")
    pin = immutable(path)
    need(pin == expected, "different epoch 146 registration")
    config = read(pin)
    for name in ("operator", "operator_binary", "verified_inputs", "verified_scan",
                 "status_tool", "status_qualification"):
        need(immutable(Path(config[name]["path"])) == config[name], f"changed registration member {name}")
    for seal, name, member in (("operator", "publication", "operator_binary"),
                               ("status_tool", "STATUS_TOOL_QA.json", "status_qualification")):
        need(immutable(SHARED.sealed_member(config[seal], name)) == config[member],
             f"different sealed registration member {name}")
    version = paths[path]
    state = SHARED.RT / "epoch146-exact-publication-20261202-v1"
    for seal, folder in (("operator", "admission-tools"), ("status_tool", "uploader")):
        need(config[seal]["path"] == str(state / f"{folder}-v{version}/deployment-seal-receipt.json"),
             f"different epoch 146 v{version} registration member {seal}")
    return pin, config


def native(config, *args, timeout=25):
    return subprocess.run([config["operator_binary"]["path"], *args], capture_output=True,
                          text=True, timeout=timeout)


def native_document(config, *args, timeout=25):
    observed = native(config, *args, timeout=timeout)
    need(observed.returncode == 0, observed.stderr.strip())
    return json.loads(observed.stdout)


def publisher(config, *, layout=False, epoch=146, length=route.ARCHIVE_SIZE, sha256=route.ARCHIVE_SHA,
              uploader=None):
    if layout:
        checked = native_document(config, "check-layout", timeout=90)
        uploader = uploader or SHARED.sealed_member(config["status_tool"], "jetstreamer-r2")
        need(checked["archive"]["bytes"] == length
             and checked["archive"]["sha256"] == sha256
             and checked["uploader_argv"][0] == str(uploader)
             and checked["memory_max"] == MEMORY and checked["additional_home"] == META
             and checked["publication_authorized"] is False, "different native archive layout")
    owner = native_document(config, "inspect-owner")
    need(owner["operator"] == config["operator"] and owner["epoch"] == epoch
         and owner["owner"]["phase"] == "reserved", f"the epoch {epoch} publisher is no longer reserved")
    return owner


def manager(*args):
    return subprocess.check_output(["/usr/bin/systemctl", *args], text=True, timeout=10)


def live_writer(actor):
    live = dict(line.split("=", 1) for line in manager(
        "show", UNIT, "-p", "ActiveState,MainPID,InvocationID,Job").splitlines())
    need(live == dict(ActiveState="active", MainPID=str(actor["pid"]),
                      InvocationID=actor["invocation_id"], Job=""),
         f"incumbent cadence writer differs from the active receipt: {live}")


def timer_for(document, head):
    recovery = document.get("sixteenth162_recovery_clock")
    if recovery and recovery["fleet"] == head and recovery["original"] == document["config"]:
        for key in ("registration", "config"):
            pin = recovery[key]
            need(immutable(Path(pin["path"])) == pin, f"changed recovery clock {key}")
        need(read(recovery["registration"])["config"] == recovery["config"],
             "different recovery clock configuration")
        return recovery["timer"]
    return document["timer"]


def before_cutoff(timer, minimum):
    state = dict(line.split("=", 1) for line in manager(
        "show", timer, "-p", "ActiveState,NextElapseUSecRealtime").splitlines())
    need(state.get("ActiveState") == "active" and state.get("NextElapseUSecRealtime"),
         f"no live observation clock for {timer}")
    due = int(subprocess.check_output(
        ["/usr/bin/date", "-u", "-d", state["NextElapseUSecRealtime"], "+%s"], text=True, timeout=5))
    need(due - time.time() > minimum, "cadence cutoff: retry on the next accepted fleet sample")
    return due


def prepare(source, reg, config, *, epoch=146, enrollment_route=route):
    parent, owner = SHARED.current()
    head = SHARED.latest_fleet()
    fleet = read(head)
    epoch_row, = (row for row in fleet["epochs"] if row["epoch"] == epoch)
    need(epoch_row["inventory_state"] == "missing" and epoch_row["no_live_producer_claimed"],
         f"fleet no longer binds epoch {epoch} as missing with no live producer")
    active = read(owner)
    inherited = read(active["ready"])
    version = int(re.fullmatch(r"FAILED166_CADENCE_V([0-9]+)_ACTIVE.json", Path(owner["path"]).name)[1]) + 1
    price, prices = enrollment_route.derive_provider(parent, config, source)
    writer, writers = enrollment_route.derive_writer(owner, config, source, price_parent=parent)
    for destination, files in ((price, prices), (writer, writers)):
        for name, (body, _) in files.items():
            if name.endswith(".py"):
                compile(body, str(destination / name), "exec")
    binding = dict(revision=source, registration=reg, provider_parent=parent, writer_parent=owner,
                   fleet=head, provider_destination=str(price), writer_destination=str(writer),
                   provider_members=member_values(prices), writer_members=member_values(writers))
    return binding, price, prices, writer, writers, version, active, inherited


def checked_proposal(writer, version, staged, binding, config, inherited, *, epoch=146):
    head = binding["fleet"]
    checked = proposal(writer, version, head)
    route_key = f"publication{epoch}"
    protected = {"publication167", "publication168", "publication172", "production147_profile"}
    protected.update(key for key in ("publication146", "publication170") if key in inherited and key != route_key)
    need(checked["package"] == staged and checked["old_owner"] == binding["writer_parent"]
         and checked["fleet"] == SHARED.latest_fleet() == head and checked[route_key] == config
         and all(checked[k] == inherited[k] for k in protected)
         and checked["epoch170_assembly_observer"]["sha256"] ==
         inherited["epoch170_assembly_observer"]["sha256"], "handoff changed an existing enrollment")
    return checked


def check_live(binding, active):
    need(SHARED.current() == (binding["provider_parent"], binding["writer_parent"])
         and SHARED.latest_fleet() == binding["fleet"], "live price, writer or fleet changed")
    live_writer(active["new"])


def quote(config, provider, *, timeout=150):
    return native(config, "quote", provider["path"], provider["sha256"], timeout=timeout)


def qualify(work, v8_registration_sha=None, v9_registration_sha=None,
            v10_registration_sha=None, v11_registration_sha=None, v12_registration_sha=None, v13_registration_sha=None,
            v14_registration_sha=None, v15_registration_sha=None, v16_registration_sha=None,
            v17_registration_sha=None, v18_registration_sha=None, v19_registration_sha=None, v20_registration_sha=None,
            v21_registration_sha=None, v22_registration_sha=None, v23_registration_sha=None, v24_registration_sha=None,
            v25_registration_sha=None, v26_registration_sha=None, v27_registration_sha=None, v28_registration_sha=None,
            v29_registration_sha=None, v30_registration_sha=None, v31_registration_sha=None,
            v32_registration_sha=None, v33_registration_sha=None, v34_registration_sha=None, v35_registration_sha=None, v36_registration_sha=None,
            v37_registration_sha=None, v38_registration_sha=None):
    fixture_limit()
    os.umask(0o077)
    choices = [(number, path, digest) for number, path, digest in (
        (8, V8_REGISTRATION, v8_registration_sha), (9, V9_REGISTRATION, v9_registration_sha),
        (10, V10_REGISTRATION, v10_registration_sha),
        (11, V11_REGISTRATION, v11_registration_sha),
        (12, V12_REGISTRATION, v12_registration_sha),
        (13, V13_REGISTRATION, v13_registration_sha),
        (14, V14_REGISTRATION, v14_registration_sha),
        (15, V15_REGISTRATION, v15_registration_sha),
        (16, V16_REGISTRATION, v16_registration_sha),
        (17, V17_REGISTRATION, v17_registration_sha),
        (18, V18_REGISTRATION, v18_registration_sha),
        (19, V19_REGISTRATION, v19_registration_sha),
        (20, V20_REGISTRATION, v20_registration_sha),
        (21, V21_REGISTRATION, v21_registration_sha),
        (22, V22_REGISTRATION, v22_registration_sha),
        (23, V23_REGISTRATION, v23_registration_sha),
        (24, V24_REGISTRATION, v24_registration_sha),
        (25, V25_REGISTRATION, v25_registration_sha),
        (26, V26_REGISTRATION, v26_registration_sha),
        (27, V27_REGISTRATION, v27_registration_sha),
        (28, V28_REGISTRATION, v28_registration_sha),
        (29, V29_REGISTRATION, v29_registration_sha),
        (30, V30_REGISTRATION, v30_registration_sha),
        (31, V31_REGISTRATION, v31_registration_sha),
        (32, V32_REGISTRATION, v32_registration_sha),
        (33, V33_REGISTRATION, v33_registration_sha),
        (34, V34_REGISTRATION, v34_registration_sha),
        (35, V35_REGISTRATION, v35_registration_sha),
        (36, V36_REGISTRATION, v36_registration_sha),
        (37, V37_REGISTRATION, v37_registration_sha),
        (38, V38_REGISTRATION, v38_registration_sha),
    ) if digest is not None]
    need(len(choices) <= 1, "select one epoch 146 registration")
    version, path, digest = choices[0] if choices else (7, REGISTRATION, REGISTRATION_SHA)
    need(work.parent == SHARED.PRIVATE and work.name.startswith(f"anza-146-v{version}-fixture-")
         and work.resolve() == work, "use a new epoch 146 fixture directory on the campaign filesystem")
    work.mkdir(mode=0o700)
    reg, config = registration(dict(path=str(path), sha256=digest))
    return qualify_registered(work, reg, config, revision(), epoch=146, enrollment_route=route,
                              check_publisher=publisher)


def qualify_registered(work, reg, config, source, *, epoch, enrollment_route, check_publisher):
    binding, price, prices, writer, writers, version, active, inherited = prepare(
        source, reg, config, epoch=epoch, enrollment_route=enrollment_route)
    schema = f"horizon-epoch{epoch}-live-enrollment-qualification-v1"
    incumbent_refusal = f"Error: active writer did not enroll this epoch {epoch} publisher"
    derivation = save(work / "CANDIDATE_SOURCES.json", binding)
    check_live(binding, active)
    need(not price.exists() and not writer.exists(), "candidate package path is occupied")
    head = binding["fleet"]
    fleet = read(head)
    timer = timer_for(dict(timer=fleet["sole_next_timer"], config=fleet["sole_next_observer"],
                           sixteenth162_recovery_clock=inherited.get("sixteenth162_recovery_clock")), head)
    before_cutoff(timer, 660)
    owner = check_publisher(config, layout=True)
    save(work / "PUBLISHER_OWNER.json", owner)
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=192M,noswap,mode=0700",
                    "tmpfs", "/tmp"], check=True)
    scratch = Path("/tmp")
    for family in (price.parent, writer.parent):
        private_overlay(scratch, family)
    prior_price = Path(binding["provider_parent"]["path"]).parent
    prior_writer = Path(inherited["package"]["path"]).parent
    staged_price = stage(scratch / "provider", price, prior_price, prices)
    staged_writer = stage(scratch / "writer", writer, prior_writer, writers)
    need(SHARED.current() == (staged_price, binding["writer_parent"]),
         "private provider staged over a different incumbent")
    refused = quote(config, staged_price)
    refusal = save(work / "INCUMBENT_WRITER_REFUSAL.json",
                   dict(exit=refused.returncode, error=refused.stderr.strip(), provider=staged_price,
                        writer=binding["writer_parent"], fleet=head))
    need(refused.returncode != 0 and not refused.stdout and refused.stderr.strip() == incumbent_refusal,
         f"incumbent quote did not reach the enrollment gate: {refused.stderr.strip()}")
    handoff = checked_proposal(writer, version, staged_writer, binding, config, inherited, epoch=epoch)
    handoff_pin = save(work / "ISOLATED_HANDOFF.json", handoff)
    before_cutoff(timer_for(handoff, head), CUTOVER_TIMEOUT + 130)

    def after_cutover(transfer):
        save(work / "ISOLATED_CUTOVER.json", transfer)
        result = quote(config, staged_price)
        if result.returncode:
            save(work / "CANDIDATE_QUOTE_REFUSAL.json", dict(exit=result.returncode, error=result.stderr.strip()))
            raise ValueError(result.stderr.strip())
        document = json.loads(result.stdout)
        native_pin = save(work / "NATIVE_QUOTE.json", document)
        whole = document["whole_roster"]
        allocation = whole[f"publication{epoch}_allocation"]
        geometry = whole[f"publication{epoch}_geometry"]
        private_writer = immutable(writer.parent / f"FAILED166_CADENCE_V{version}_ACTIVE.json")
        need(document["schema"] == f"horizon-{epoch}-native-publication-quote-v1"
             and document["provider"] == staged_price and whole["writer"] == private_writer
             and read(private_writer)["new"] == transfer["fixture_writer"] and whole["fleet"] == head
             and allocation["operator"] == config["operator"] and allocation["owner"] == owner["owner"]
             and allocation["charged"] and allocation["additional_home"] == META
             and allocation["additional_ram"] == MEMORY and allocation["additional_cpu"] == CPU
             and allocation["archive_scratch_bytes"] == allocation["resource_credit_bytes"] ==
             document["resource_credit_bytes"] == 0 and geometry["physical"]["full_guard_caps_reserved"],
             "native quote changed the writer, verified inputs or exact reservation")
        return native_pin

    cutover = exercise(scratch, handoff_pin, active["new"], prior_writer, writer, LOCK, head,
                       cutover_timeout=CUTOVER_TIMEOUT, after_cutover=after_cutover)
    need(cutover["exact_cli_exit"] == 0 and cutover["fixture_lock_transferred"]
         and not cutover["production_lock_transferred"], "private sole-writer cutover failed")
    for family in (writer.parent, price.parent):
        subprocess.run(["/usr/bin/umount", "--recursive", str(family)], check=True)
    check_live(binding, active)
    need(not price.exists() and not writer.exists() and check_publisher(config) == owner,
         "fixture changed the live publisher or shared package paths")
    document = read(cutover["after_cutover"])
    result = save(work / "QUALIFICATION.json", dict(
        schema=schema, binding=binding, derivation=derivation, provider=staged_price,
        writer=staged_writer, handoff=handoff_pin, incumbent_refusal=refusal, cutover=cutover,
        publisher=owner, fits=document["fits"], publisher_started=False, r2_mutations=False,
    ))
    print(json.dumps(dict(qualification=result, quote=cutover["after_cutover"],
                          fits=document["fits"], home_margin=document["home_margin"],
                          ram_margin=document["ram_margin"]), sort_keys=True), flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    releases = cli.add_mutually_exclusive_group()
    releases.add_argument("--v8-registration-sha256")
    releases.add_argument("--v9-registration-sha256")
    releases.add_argument("--v10-registration-sha256")
    releases.add_argument("--v11-registration-sha256")
    releases.add_argument("--v12-registration-sha256")
    releases.add_argument("--v13-registration-sha256")
    releases.add_argument("--v14-registration-sha256")
    releases.add_argument("--v15-registration-sha256")
    releases.add_argument("--v16-registration-sha256")
    releases.add_argument("--v17-registration-sha256")
    releases.add_argument("--v18-registration-sha256")
    releases.add_argument("--v19-registration-sha256")
    releases.add_argument("--v20-registration-sha256")
    releases.add_argument("--v21-registration-sha256")
    releases.add_argument("--v22-registration-sha256")
    releases.add_argument("--v23-registration-sha256")
    releases.add_argument("--v24-registration-sha256")
    releases.add_argument("--v25-registration-sha256")
    releases.add_argument("--v26-registration-sha256")
    releases.add_argument("--v27-registration-sha256")
    releases.add_argument("--v28-registration-sha256")
    releases.add_argument("--v29-registration-sha256")
    releases.add_argument("--v30-registration-sha256")
    releases.add_argument("--v31-registration-sha256")
    releases.add_argument("--v32-registration-sha256")
    releases.add_argument("--v33-registration-sha256")
    releases.add_argument("--v34-registration-sha256")
    releases.add_argument("--v35-registration-sha256")
    releases.add_argument("--v36-registration-sha256")
    releases.add_argument("--v37-registration-sha256")
    releases.add_argument("--v38-registration-sha256")
    args = cli.parse_args()
    qualify(args.work, args.v8_registration_sha256, args.v9_registration_sha256,
            args.v10_registration_sha256, args.v11_registration_sha256, args.v12_registration_sha256,
            args.v13_registration_sha256, args.v14_registration_sha256,
            args.v15_registration_sha256, args.v16_registration_sha256, args.v17_registration_sha256, args.v18_registration_sha256,
            args.v19_registration_sha256, args.v20_registration_sha256, args.v21_registration_sha256, args.v22_registration_sha256,
            args.v23_registration_sha256, args.v24_registration_sha256, args.v25_registration_sha256,
            args.v26_registration_sha256, args.v27_registration_sha256,
            args.v28_registration_sha256, args.v29_registration_sha256, args.v30_registration_sha256,
            args.v31_registration_sha256, args.v32_registration_sha256,
            args.v33_registration_sha256, args.v34_registration_sha256,
            args.v35_registration_sha256, args.v36_registration_sha256,
            args.v37_registration_sha256, args.v38_registration_sha256)


if __name__ == "__main__":
    main()
