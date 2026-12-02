"""Derive epoch 147's fourth guarded reservation and writer from the live parents."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fourth_hourly_inputs as inputs
import fourth_hourly_profile as candidate
import fourth_hourly_stage as stage
import third_hourly_enrollment as third
import third_hourly_profile as prior_profile
from qualify_enrollment import materialize, overlay, signature
from third_hourly_enrollment import assignment, check_modules, json_command, source_document

provider, writer = third.provider, third.writer
need, read, reference = third.need, third.read, third.reference
CONTROL = stage.CONTROL
GUARD = inputs.GUARD.removesuffix(".service").replace("third-hourly", "fourth-hourly")
OLD_OBSERVER = "production147_third_hourly_observer"
OBSERVER = "production147_fourth_hourly_observer"


def revision(*, require_published=True):
    source = third.revision(require_published=require_published)
    repo = Path(source["repository"])
    members = (Path(__file__).resolve(), *(Path(module.__file__).resolve()
                                           for module in (inputs, candidate, stage)))
    for path in members:
        need(path.read_bytes() == third.previous.git(repo, "show", f"{source['commit']}:{path.relative_to(repo)}"),
             "uncommitted fourth-hourly enrollment input " + str(path))
    return dict(source, entry=str(Path(__file__).resolve()), members=source["members"] + list(map(reference, members)))


def scope():
    profile = inputs.exact_file(CONTROL / "PRODUCTION_PROFILE_V1.json")
    guard_qa = inputs.exact_file(CONTROL / "PRODUCTION_GUARD_QA_V1.json")
    namespace = inputs.exact_file(inputs.BASE / "FOURTH_HOURLY_NAMESPACE.json")
    accepted = candidate.profile()
    predecessor = accepted["predecessor_prefix"]
    prefix, static, probe = map(read, (predecessor, guard_qa, namespace))
    terminal = prefix["terminal"]
    data = read(terminal)["terminal"]
    event, drained = data["pid1"], data["drained"]
    current = inputs.drain()
    plan = read(profile)
    guard = read(static["guard_plan"])
    validation = static["guard_validation"]
    report = probe["report"]
    need(plan == accepted["profile"] and probe["accepted_inputs"] == accepted
         and static["profile"] == profile and static["namespace"] == namespace
         and static["predecessor"] == predecessor and not static["worker_started"]
         and event["UNIT"] == inputs.UNIT and event["INVOCATION_ID"] == inputs.PREDECESSOR
         and event["_PID"] == "1" and event["_UID"] == "0" and event["_BOOT_ID"] == inputs.BOOT_ID
         and event["MESSAGE_ID"] == inputs.DONE and drained.keys() == current.keys()
         and all(saved["Id"] == unit and saved["ActiveState"] == "inactive" and not saved["Job"]
                 for unit, saved in drained.items()),
         "different independently verified fourth-hourly predecessor or staged profile")
    fixture = probe["fixture_profile"]
    fixture_plan = read(fixture)
    need(fixture_plan == dict(plan, unit=fixture_plan["unit"])
         and fixture_plan["unit"].startswith("horizon-147-fourth-namespace-")
         and report["profile_sha256"] == probe["fixture_sha256"] == fixture["sha256"]
         and not report["producer_executed"] and report["runtime_scope"] == [inputs.BOOT + 1, inputs.LAST]
         and report["projected_inputs"] == len(plan["mounts"]) == 7
         and report["limits"] == {"memory.max": str(plan["producer_memory_bytes"]), "memory.swap.max": "0",
                                  "cpu.max": "50000 100000", "pids.max": "256"}
         and plan["producer_cpu_micros"] == plan["guard_cpu_micros"] == 500_000
         and validation["validated"] and validation["plan_sha256"] == static["guard_plan"]["sha256"]
         and plan["unit"] == guard["unit"] == validation["unit"] == inputs.NEXT_UNIT
         and guard["worker_root"] == plan["root"] == str(inputs.RUN)
         and guard["receipt_directory"] == str(CONTROL / "guard-receipts")
         and guard["maximum_root_physical_bytes"] == plan["scratch_with_output_bytes"]
         and not validation["producer_signaled"] and not validation["replay_launch_authorized"],
         "different fourth-hourly guard or native namespace")
    stage.shared.vacant(inputs.NEXT_UNIT)
    return dict(profile=profile, guard_qa=guard_qa, predecessor=predecessor, namespace=namespace, terminal=terminal)


def derive_price(parent, bound, source):
    old = Path(parent["path"]).parent
    number = int(old.name.removeprefix("issued-price-v"))
    target = old.with_name(f"issued-price-v{number + 1}")
    original = provider.package(parent)
    files = {name: (body.replace(bytes(old), bytes(target)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in original.items() if name != "SHA256SUMS"}
    ledger = json.loads(files["SOURCE.json"][0])
    old_guard = ledger["production147_guard_qa"]
    need(ledger["production147_profile"] == inputs.PROFILE
         and ledger["production147_predecessor"] == prior_profile.PREFIX
         and ledger["production147_namespace"] == third.admission.NAMESPACE
         and old_guard == third.GUARD_QA and read(old_guard)["profile"] == inputs.PROFILE,
         "current price does not fund the drained third-hourly enrollment")

    def get(name):
        return files[name][0].decode()

    def put(name, body):
        files[name] = (body.encode(), files[name][1])

    profile = get("production_profile.py")
    for before, after in ((str(inputs.PRIOR_CONTROL), str(CONTROL)),
                          (str(inputs.PRIOR_RUN), str(inputs.RUN)), (inputs.UNIT, inputs.NEXT_UNIT),
                          (inputs.PROFILE["sha256"], bound["profile"]["sha256"]),
                          (f'and plan["first"] == {inputs.FIRST} and plan["last"] == {inputs.BOOT}',
                           f'and plan["first"] == {inputs.BOOT + 1} and plan["last"] == {inputs.LAST}')):
        profile = provider.once(profile, before, after)
    put("production_profile.py", profile)

    quote = get("production_quote.py")
    for before, after in ((inputs.UNIT, inputs.NEXT_UNIT),
                          (inputs.PROFILE["sha256"], bound["profile"]["sha256"]),
                          (old_guard["sha256"], bound["guard_qa"]["sha256"])):
        quote = provider.once(quote, before, after)
    put("production_quote.py", quote)

    launch = provider.once(get("production_launch.py"), inputs.TIMER.removesuffix(".timer"), GUARD)
    launch = provider.once(launch, repr(prior_profile.PREFIX), repr(bound["predecessor"]))
    launch = provider.once(launch, repr(third.admission.NAMESPACE), repr(bound["namespace"]))
    launch = provider.once(launch, 'and ready.get("production147_namespace") ==',
                           'and source.get("production147_namespace") == ready.get("production147_namespace") ==')
    put("production_launch.py", launch)

    account = get("production_account.py")
    booking = ledger.pop("production147_cpu_booking")
    supplement = read(booking)
    held = read(inputs.ACTOR)
    actor = held["actor"]
    owner = dict(unit=inputs.UNIT, invocation_id=inputs.PREDECESSOR, pid=inputs.PID, phase="released",
                 held=inputs.ACTOR, guard_plan=held["guard_plan"])
    need(Path(booking["path"]).parent == inputs.PRIOR_CONTROL
         and f"CPU_BOOKING = {booking!r}" in account and supplement["owner"] == owner
         and actor["invocation"] == inputs.PREDECESSOR and actor["pid"] == inputs.PID
         and supplement["boot"].replace("-", "") == inputs.BOOT_ID
         and supplement["capacity"]["supplemental_micros"] == 1_500_000,
         "different third-hourly supplemental CPU lease")
    inputs.drain()
    account = third.previous.replace_region(account, "CPU_BOOKING =", "def allocation(", '''def producer_cpu(owner, observed=None):
    if owner is not None:
        quota = (Path("/sys/fs/cgroup/system.slice") / UNIT / "cpu.max").read_text().strip()
        need(quota == "50000 100000" and (observed is None or observed["CPUQuotaPerSecUSec"] == "500ms"),
             "unbooked fourth-hourly epoch 147 CPU quota")
    return PRODUCER_CPU


''')
    account = provider.once(account, "    if charge['producer_cpu'] > PRODUCER_CPU:\n"
                                      "        charge['additional_host_cpu'] = CPU_BOOKING\n", "")
    ledger["production147_closed_third_hourly_cpu_booking"] = booking
    put("production_account.py", account)

    provider.propagate_member_hashes({name: body for name, (body, _) in original.items()
                                    if name.endswith(".py")}, files)
    ledger.update(prior_shared_price=parent, revision=source["commit"], production147_profile=bound["profile"],
                  production147_guard_qa=bound["guard_qa"], production147_predecessor=bound["predecessor"],
                  production147_namespace=bound["namespace"], production147_successor_source=source)
    source_document(files, ledger)
    check_modules(target, files)
    return target, files


def derive_writer(owner, bound, source):
    active = read(owner)
    ready = read(active["ready"])
    package = ready["package"]
    number = writer.version(package)
    old = Path(package["path"]).parent
    target = old.with_name(f"tools-cold168-retry5-failed166-v{number + 1}-entry146")
    need(ready["production147_profile"] == inputs.PROFILE and ready["production147_predecessor"] == prior_profile.PREFIX
         and ready["production147_namespace"] == third.admission.NAMESPACE
         and ready["production147_guard_qa"] == third.GUARD_QA
         and ready["production147_observer"] == reference(old / (OLD_OBSERVER + ".py"))
         and active["new"]["program"] == str(old / "status_cycle.py") and not active["producer_mutations"],
         "current writer does not observe the independently drained third-hourly enrollment")
    files = provider.package(package)
    out = {name: member for name, member in files.items() if name != "SHA256SUMS"}
    need(OBSERVER + ".py" not in files, "fourth-hourly observer is already present")

    def get(name):
        return files[name + ".py"][0].decode()

    def put(name, body):
        name += ".py"
        out[name] = body.encode(), files.get(name, (None, 0o444))[1]

    observer = get(OLD_OBSERVER)
    for before, after in ((str(inputs.PRIOR_CONTROL), str(CONTROL)),
                          (str(inputs.PRIOR_RUN), str(inputs.RUN)), (inputs.UNIT, inputs.NEXT_UNIT),
                          (inputs.TIMER.removesuffix(".timer"), GUARD),
                          (inputs.PROFILE["sha256"], bound["profile"]["sha256"]),
                          ("import production147_successor_observer as predecessor", f"import {OLD_OBSERVER} as predecessor")):
        observer = writer.replace_one(observer, before, after)
    put(OBSERVER, observer)

    from stage_next_hourly170_cadence import lift
    cycle = lift(get("status_cycle"), number, number + 1)
    marker, = re.finditer(r"^if FAILED166_VERSION >= (\d+):\n"
                           rf"    import {OLD_OBSERVER} as production147_observer$", cycle, re.M)
    need(198 <= int(marker[1]) <= number, "different third-hourly writer enrollment")
    cycle = writer.replace_one(cycle, marker[0], marker[0] + f"\nif FAILED166_VERSION >= {number + 1}:\n"
                                                            f"    import {OBSERVER} as production147_observer")
    put("status_cycle", cycle)

    transition = get("transition_v198")
    for before, after in (
        ("second 147 guard drain", "third 147 guard drain"),
        ("import transition_v197 as prior", f"import transition_v{number} as prior"),
        (f"import {OLD_OBSERVER} as route", f"import {OBSERVER} as route"),
        ("V197_SHA", f"V{number}_SHA"),
        ("V197_SEAL", f"V{number}_SEAL"),
        (f"bound(current/'{OLD_OBSERVER}.py')", f"bound(current/'{OBSERVER}.py')"),
        (repr(third.GUARD_QA), repr(bound["guard_qa"])),
    ):
        transition = writer.replace_one(transition, before, after)
    for key, value in dict(OWNER=owner, PACKAGE=package, READY=active["ready"]["sha256"],
                           PROFILE=bound["profile"], NAMESPACE=bound["namespace"],
                           PREFIX=bound["predecessor"], TERMINAL=bound["terminal"],
                           OLD_UNIT=inputs.UNIT, OLD_INVOCATION=inputs.PREDECESSOR).items():
        transition = assignment(transition, key, value)
    put(f"transition_v{number + 1}", transition)

    cutover = re.sub(rf"(cutover|[vV])({number - 1}|{number})(?!\d)",
                    lambda match: match[1] + str(int(match[2]) + 1), get(f"cutover{number}"))
    cutover = writer.replace_one(cutover, read(read(ready["old_owner"])["ready"])["package"]["sha256"], package["sha256"])
    cutover = writer.replace_one(cutover, ready["old_owner"]["sha256"], owner["sha256"])
    put(f"cutover{number + 1}", cutover)

    for name, count in (("full170_status", 1), ("cold170_status", 5), ("joint168_status", 3)):
        content = get(name)
        point = repr(old.name) + ")"
        need(content.count(point) == count, "different writer ancestry in " + name)
        put(name, content.replace(point, repr(old.name) + ", " + repr(target.name) + ")"))
    ledger = json.loads(files["SOURCE.json"][0])
    ledger.update(source_commit=source["commit"], previous_writer=owner, previous_package=package,
                  production147_profile=bound["profile"], production147_predecessor=bound["predecessor"],
                  production147_namespace=bound["namespace"], production147_guard_qa=bound["guard_qa"],
                  production147_successor_source=source)
    source_document(out, ledger)
    check_modules(target, out)
    return target, out


def derive(bound, source):
    parent, owner = third.previous.price.current()
    price, prices = derive_price(parent, bound, source)
    writer_path, writers = derive_writer(owner, bound, source)
    need(third.previous.price.current() == (parent, owner), "parent provider or writer changed during derivation")
    return parent, owner, price, prices, writer_path, writers


def check():
    bound = scope()
    source = revision(require_published=False)
    parent, owner, price, prices, writer_path, writers = derive(bound, source)
    return dict(scope=bound, source=source, parent=parent, owner=owner,
                price_path=str(price), price_members=signature(prices),
                writer_path=str(writer_path), writer_members=signature(writers),
                producer_started=False, publication_authorized=False)


def rehearse():
    for namespace in ("mnt", "net"):
        need(not os.path.samefile(f"/proc/self/ns/{namespace}", f"/proc/1/ns/{namespace}"),
             "use private mount and network namespaces for the fourth-hourly rehearsal")
    bound = scope()
    source = revision(require_published=False)
    parent, owner, pdir, prices, wdir, writers = derive(bound, source)
    package = read(read(owner)["ready"])["package"]
    head = reference(max(inputs.RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                         key=lambda path: path.stat().st_mtime_ns))
    scratch = Path("/tmp")
    subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=192M,noswap,nodev,nosuid,mode=0700",
                    "tmpfs", scratch], check=True)
    for family in (pdir.parent, wdir.parent):
        overlay(family, scratch)
    wseal = materialize(wdir, writers, scratch / "writer-source", Path(package["path"]).parent)
    number = writer.version(wseal)
    proposal = json_command(sys.executable, "-IB", str(wdir / "status_cycle.py"),
                            f"--check-v{number}-handoff", head["path"], head["sha256"])
    need(proposal["package"] == wseal and proposal["old_owner"] == owner and proposal["fleet"] == head
         and proposal["production147_profile"] == bound["profile"]
         and proposal["production147_guard_qa"] == bound["guard_qa"]
         and proposal["production147_predecessor"] == bound["predecessor"]
         and proposal["production147_namespace"] == bound["namespace"]
         and proposal["terminal_private_invocations"][inputs.UNIT] == inputs.PREDECESSOR
         and inputs.NEXT_UNIT not in proposal["protected_private_assignments"],
         "different private fourth-hourly writer proposal")
    pseal = materialize(pdir, prices, scratch / "price-source", Path(parent["path"]).parent)
    proposal_ref = third.previous.save(scratch / "READY_FOR_DRY_QUOTE.json", proposal)
    # A subprocess gives the sealed packages their own module resolution and
    # keeps the real active writer in place during the native census.
    pricing = """
import json, runpy, sys
from pathlib import Path
root, proposal, predecessor, version = sys.argv[1:]
p = Path(root)
sys.path.insert(0, str(p))
from following_prepare import need, read, reference, save
capacity = runpy.run_path(str(p / "capacity.py"))
roster = capacity["complete_roster"].__wrapped__(False, active143_for_retry=True)
need(roster["writer"]["path"] == predecessor, "the incumbent writer changed during pricing")
account = runpy.run_path(str(p / "production_account.py"))
charged = account["allocation"](roster, None)
quote = runpy.run_path(str(p / "production_quote.py"))
active = quote["WRITERS"] / f"FAILED166_CADENCE_V{version}_ACTIVE.json"
simulated = save(active, dict(read(roster["writer"]), ready=reference(Path(proposal))))
fit = quote["quote"](roster=dict(roster, writer=simulated), enrolled=True)
print(json.dumps(dict(quote=fit, allocation=charged["production147_allocation"],
    ram_debit=charged["required_ram"] - roster["required_ram"])))
"""
    result = json_command(sys.executable, "-IB", "-c", pricing, str(pdir), proposal_ref["path"], owner["path"], str(number))
    quote, allocation = result["quote"], result["allocation"]
    need(quote["provider"] == pseal and quote["fleet"] == head and quote["profile"] == bound["profile"]
         and quote["guard_qa"] == bound["guard_qa"] and quote["production_reserved"]
         and allocation["profile"] == bound["profile"] and allocation["guard_qa"] == bound["guard_qa"]
         and allocation["producer_cpu"] == allocation["guard_cpu"] == 500_000
         and result["ram_debit"] == allocation["producer_ram"] + allocation["guard_ram"],
         "different native fourth-hourly admission quote or double-counted reservation")
    return dict(result, scope=bound, source=source, parent=parent, owner=owner, fleet=head,
                provider=pseal, provider_members=signature(prices), writer_package=wseal,
                writer_members=signature(writers), proposal=proposal, private_mounts=True,
                producer_started=False, publication_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "rehearse"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 147 evidence owner")
    result = rehearse() if args.action == "rehearse" else check()
    print(json.dumps(result, sort_keys=True), flush=True)
