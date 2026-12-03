"""Derive epoch 147's guarded reservation and writer from the live parents."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from types import ModuleType
from typing import Callable

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "horizon_epoch170_checkpoint_suffix"))
import fourth_hourly_inputs as inputs
import fifth_hourly_inputs as fifth_inputs
import sixth_hourly_inputs as sixth_inputs
import seventh_hourly_inputs as seventh_inputs
import fourth_hourly_profile as candidate
import fourth_hourly_stage as stage
import third_hourly_enrollment as third
import third_hourly_profile as prior_profile
from qualify_enrollment import materialize, overlay, signature
from third_hourly_enrollment import assignment, check_modules, json_command, source_document
import stage_next_hourly170_cadence as shared_cadence

provider, writer = third.provider, third.writer
need, read, reference = third.need, third.read, third.reference
CONTROL = stage.CONTROL
GUARD = inputs.GUARD.removesuffix(".service").replace("third-hourly", "fourth-hourly")
OLD_OBSERVER = "production147_third_hourly_observer"
OBSERVER = "production147_fourth_hourly_observer"


@dataclass(frozen=True)
class Window:
    inputs: ModuleType
    profile: Callable
    previous_prefix: dict
    previous_namespace: dict
    previous_guard: dict
    ancestor_observer: str
    old_observer: str
    observer: str
    transition: int | None
    previous_ordinal: str

    @property
    def control(self):
        return self.inputs.RUN.with_name(self.inputs.RUN.name + "-control-v1")

    @property
    def guard(self):
        return self.inputs.NEXT_UNIT.replace("-qualify-", "-guard-", 1).removesuffix(".service")

    @property
    def ordinal(self):
        return self.inputs.NAME.removesuffix("-hourly")


FOURTH = Window(inputs, candidate.profile, prior_profile.PREFIX, third.admission.NAMESPACE, third.GUARD_QA,
                "production147_successor_observer", OLD_OBSERVER, OBSERVER, 198, "third")
FIFTH = Window(
    fifth_inputs, stage.fifth_profile,
    fifth_inputs.pin(inputs.BASE / "PREFIX_ACCEPTED.json",
                    "d48f3468306cf6d63e75e4ea9225301f14c9e0f4f751c29ef08636c6de77e063"),
    fifth_inputs.pin(inputs.BASE / "FOURTH_HOURLY_NAMESPACE.json",
                    "30489c0822d10771fae91d2d61e2b15b510abbfa199826cb3dab8b6d6fbcbb7b"),
    fifth_inputs.pin(CONTROL / "PRODUCTION_GUARD_QA_V1.json",
                    "1c366ea3544711284428188006db11295a3bbca5d7f125e8b098103a1308638e"),
    OLD_OBSERVER, OBSERVER, "production147_fifth_hourly_observer", 207, "fourth",
)
SIXTH = Window(
    sixth_inputs, stage.sixth_profile,
    sixth_inputs.pin(fifth_inputs.BASE / "PREFIX_ACCEPTED.json",
                     "473d7df56eda1d33140159c01997916c61f42c892a8148c5aabbe2c34aebe5e5"),
    sixth_inputs.pin(fifth_inputs.BASE / "FIFTH_HOURLY_NAMESPACE.json",
                     "eefd3dbd19bcb181bca2d3d3238257b9aa253d7a121ad60633ea215c967a5d20"),
    sixth_inputs.pin(sixth_inputs.PRIOR_CONTROL / "PRODUCTION_GUARD_QA_V1.json",
                     "f3d40b20271ffcb05c72b25dc78e8d9481f18d7e5fcb53482c303d0037d1674e"),
    OBSERVER, "production147_fifth_hourly_observer", "production147_sixth_hourly_observer", 212, "fifth",
)


SEVENTH = Window(
    seventh_inputs, stage.seventh_profile,
    seventh_inputs.pin(sixth_inputs.BASE / "PREFIX_ACCEPTED.json",
                       "1c8fe5d27844f8da9c9781ad267f2a349fd79befd3101c66eabbb02fb72a5018"),
    seventh_inputs.pin(sixth_inputs.BASE / "SIXTH_HOURLY_NAMESPACE.json",
                       "2196fb746af1465c57c41e9f015fa391f9b7edc5984d96b62ad84da182884fed"),
    seventh_inputs.pin(seventh_inputs.PRIOR_CONTROL / "PRODUCTION_GUARD_QA_V1.json",
                       "34a5aae71c7ab2e425251960042fb0b507f7670813302009a7699b935dc49148"),
    "production147_fifth_hourly_observer", "production147_sixth_hourly_observer",
    "production147_seventh_hourly_observer", 221, "sixth",
)


def eighth_window():
    import eighth_hourly_inputs as eighth

    return Window(
        eighth, stage.eighth_profile,
        eighth.root_pin(seventh_inputs.BASE / "PREFIX_ACCEPTED.json"),
        eighth.root_pin(seventh_inputs.BASE / "SEVENTH_HOURLY_NAMESPACE.json"),
        eighth.root_pin(eighth.PRIOR_CONTROL / "PRODUCTION_GUARD_QA_V1.json"),
        "production147_sixth_hourly_observer", "production147_seventh_hourly_observer",
        "production147_eighth_hourly_observer", None, "seventh",
    )


def revision(*, require_published=True, window=FOURTH):
    source = third.revision(require_published=require_published)
    repo = Path(source["repository"])
    members = (Path(__file__).resolve(), *(Path(module.__file__).resolve()
                                           for module in (window.inputs, candidate, stage, shared_cadence)))
    if window.previous_ordinal == "seventh":
        members += (Path(seventh_inputs.__file__),)
    for path in members:
        need(path.read_bytes() == third.previous.git(repo, "show", f"{source['commit']}:{path.relative_to(repo)}"),
             "uncommitted epoch 147 enrollment input " + str(path))
    return dict(source, entry=str(Path(__file__).resolve()), members=source["members"] + list(map(reference, members)))


def scope(window=FOURTH):
    inputs = window.inputs
    profile = inputs.exact_file(window.control / "PRODUCTION_PROFILE_V1.json")
    guard_qa = inputs.exact_file(window.control / "PRODUCTION_GUARD_QA_V1.json")
    namespace = inputs.exact_file(inputs.BASE / (inputs.NAME.upper().replace("-", "_") + "_NAMESPACE.json"))
    accepted = window.profile()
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
         "different independently verified epoch 147 predecessor or staged profile")
    fixture = probe["fixture_profile"]
    fixture_plan = read(fixture)
    need(fixture_plan == dict(plan, unit=fixture_plan["unit"])
         and fixture_plan["unit"].startswith(f"horizon-147-{window.ordinal}-namespace-")
         and report["profile_sha256"] == probe["fixture_sha256"] == fixture["sha256"]
         and not report["producer_executed"] and report["runtime_scope"] == [inputs.BOOT + 1, inputs.LAST]
         and report["projected_inputs"] == len(plan["mounts"]) == 7
         and report["limits"] == {"memory.max": str(plan["producer_memory_bytes"]), "memory.swap.max": "0",
                                  "cpu.max": "50000 100000", "pids.max": "256"}
         and plan["producer_cpu_micros"] == plan["guard_cpu_micros"] == 500_000
         and validation["validated"] and validation["plan_sha256"] == static["guard_plan"]["sha256"]
         and plan["unit"] == guard["unit"] == validation["unit"] == inputs.NEXT_UNIT
         and guard["worker_root"] == plan["root"] == str(inputs.RUN)
         and guard["receipt_directory"] == str(window.control / "guard-receipts")
         and guard["maximum_root_physical_bytes"] == plan["scratch_with_output_bytes"]
         and not validation["producer_signaled"] and not validation["replay_launch_authorized"],
         "different epoch 147 guard or native namespace")
    stage.shared.vacant(inputs.NEXT_UNIT)
    return dict(profile=profile, guard_qa=guard_qa, predecessor=predecessor, namespace=namespace, terminal=terminal)


def derive_price(parent, bound, source, window=FOURTH):
    inputs = window.inputs
    old = Path(parent["path"]).parent
    number = int(old.name.removeprefix("issued-price-v"))
    target = old.with_name(f"issued-price-v{number + 1}")
    original = provider.package(parent)
    files = {name: (body.replace(bytes(old), bytes(target)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in original.items() if name != "SHA256SUMS"}
    ledger = json.loads(files["SOURCE.json"][0])
    old_guard = ledger["production147_guard_qa"]
    need(ledger["production147_profile"] == inputs.PROFILE
         and ledger["production147_predecessor"] == window.previous_prefix
         and ledger["production147_namespace"] == window.previous_namespace
         and old_guard == window.previous_guard and read(old_guard)["profile"] == inputs.PROFILE,
         "current price does not fund the drained epoch 147 predecessor")

    def get(name):
        return files[name][0].decode()

    def put(name, body):
        files[name] = (body.encode(), files[name][1])

    profile = get("production_profile.py")
    for before, after in ((str(inputs.PRIOR_CONTROL), str(window.control)),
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

    launch = provider.once(get("production_launch.py"), inputs.TIMER.removesuffix(".timer"), window.guard)
    launch = provider.once(launch, repr(window.previous_prefix), repr(bound["predecessor"]))
    launch = provider.once(launch, repr(window.previous_namespace), repr(bound["namespace"]))
    if window is FOURTH:
        launch = provider.once(launch, 'and ready.get("production147_namespace") ==',
                               'and source.get("production147_namespace") == ready.get("production147_namespace") ==')
    else:
        need('and source.get("production147_namespace") == ready.get("production147_namespace") ==' in launch,
             "the predecessor launch does not cross-check the namespace binding")
    put("production_launch.py", launch)

    account = get("production_account.py")
    booking = ledger.pop("production147_cpu_booking", None)
    baseline_cpu = '''def producer_cpu(owner, observed=None):
    if owner is not None:
        quota = (Path("/sys/fs/cgroup/system.slice") / UNIT / "cpu.max").read_text().strip()
        need(quota == "50000 100000" and (observed is None or observed["CPUQuotaPerSecUSec"] == "500ms"),
             "unbooked epoch 147 CPU quota")
    return PRODUCER_CPU


'''
    if booking is None:
        need(window.previous_ordinal == "seventh"
             and account.count(baseline_cpu) == 1 and "CPU_BOOKING" not in account
             and "additional_host_cpu" not in account,
             "the predecessor price is missing its supplemental CPU lease or native half-core policy")
        inputs.drain()
    else:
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
             "different epoch 147 supplemental CPU lease")
        inputs.drain()
        account = third.previous.replace_region(account, "CPU_BOOKING =", "def allocation(", baseline_cpu)
        account = provider.once(account, "    if charge['producer_cpu'] > PRODUCER_CPU:\n"
                                          "        charge['additional_host_cpu'] = CPU_BOOKING\n", "")
        ledger[f"production147_closed_{window.previous_ordinal}_hourly_cpu_booking"] = booking
        put("production_account.py", account)

    provider.propagate_member_hashes({name: body for name, (body, _) in original.items()
                                    if name.endswith(".py")}, files)
    ledger.update(prior_shared_price=parent, revision=source["commit"], production147_profile=bound["profile"],
                  production147_guard_qa=bound["guard_qa"], production147_predecessor=bound["predecessor"],
                  production147_namespace=bound["namespace"], production147_successor_source=source)
    source_document(files, ledger)
    check_modules(target, files)
    return target, files


def derive_writer(owner, bound, source, window=FOURTH):
    inputs = window.inputs
    old_observer, next_observer = window.old_observer, window.observer
    active = read(owner)
    ready = read(active["ready"])
    package = ready["package"]
    number = writer.version(package)
    old = Path(package["path"]).parent
    target = old.with_name(f"tools-cold168-retry5-failed166-v{number + 1}-entry146")
    need(ready["production147_profile"] == inputs.PROFILE and ready["production147_predecessor"] == window.previous_prefix
         and ready["production147_namespace"] == window.previous_namespace
         and ready["production147_guard_qa"] == window.previous_guard
         and ready["production147_observer"] == reference(old / (old_observer + ".py"))
         and active["new"]["program"] == str(old / "status_cycle.py") and not active["producer_mutations"],
         "current writer does not observe the independently drained epoch 147 predecessor")
    files = provider.package(package)
    out = {name: member for name, member in files.items() if name != "SHA256SUMS"}
    need(next_observer + ".py" not in files, "epoch 147 successor observer is already present")

    def get(name):
        return files[name + ".py"][0].decode()

    def put(name, body):
        name += ".py"
        out[name] = body.encode(), files.get(name, (None, 0o444))[1]

    observer = get(old_observer)
    for before, after in ((str(inputs.PRIOR_CONTROL), str(window.control)),
                          (str(inputs.PRIOR_RUN), str(inputs.RUN)), (inputs.UNIT, inputs.NEXT_UNIT),
                          (inputs.TIMER.removesuffix(".timer"), window.guard),
                          (inputs.PROFILE["sha256"], bound["profile"]["sha256"]),
                          (f"import {window.ancestor_observer} as predecessor", f"import {old_observer} as predecessor")):
        observer = writer.replace_one(observer, before, after)
    put(next_observer, observer)

    from stage_next_hourly170_cadence import lift
    cycle = lift(get("status_cycle"), number, number + 1)
    marker, = re.finditer(r"^if FAILED166_VERSION >= (\d+):\n"
                           rf"    import {old_observer} as production147_observer$", cycle, re.M)
    transition_version = int(marker[1]) if window.transition is None else window.transition
    need(transition_version <= int(marker[1]) <= number, "different epoch 147 predecessor writer enrollment")
    cycle = writer.replace_one(cycle, marker[0], marker[0] + f"\nif FAILED166_VERSION >= {number + 1}:\n"
                                                            f"    import {next_observer} as production147_observer")
    put("status_cycle", cycle)

    transition = get(f"transition_v{transition_version}")
    earlier_version = transition_version - 1
    earlier_ordinal = {"third": "second", "fourth": "third", "fifth": "fourth", "sixth": "fifth",
                       "seventh": "sixth"}[window.previous_ordinal]
    for before, after in (
        (f"{earlier_ordinal} 147 guard drain", f"{window.previous_ordinal} 147 guard drain"),
        (f"import transition_v{earlier_version} as prior", f"import transition_v{number} as prior"),
        (f"import {old_observer} as route", f"import {next_observer} as route"),
        (f"V{earlier_version}_SHA", f"V{number}_SHA"),
        (f"V{earlier_version}_SEAL", f"V{number}_SEAL"),
        (f"bound(current/'{old_observer}.py')", f"bound(current/'{next_observer}.py')"),
        (repr(window.previous_guard), repr(bound["guard_qa"])),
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
    cutover = shared_cadence.require_live_incumbent(cutover, ready)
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


def derive(bound, source, window=FOURTH):
    parent, owner = third.previous.price.current()
    price, prices = derive_price(parent, bound, source, window)
    writer_path, writers = derive_writer(owner, bound, source, window)
    need(third.previous.price.current() == (parent, owner), "parent provider or writer changed during derivation")
    return parent, owner, price, prices, writer_path, writers


def check(window=FOURTH):
    bound = scope(window)
    source = revision(require_published=False, window=window)
    parent, owner, price, prices, writer_path, writers = derive(bound, source, window)
    return dict(scope=bound, source=source, parent=parent, owner=owner,
                price_path=str(price), price_members=signature(prices),
                writer_path=str(writer_path), writer_members=signature(writers),
                producer_started=False, publication_authorized=False)


def rehearse(window=FOURTH):
    inputs = window.inputs
    for namespace in ("mnt", "net"):
        need(not os.path.samefile(f"/proc/self/ns/{namespace}", f"/proc/1/ns/{namespace}"),
             "use private mount and network namespaces for the epoch 147 rehearsal")
    bound = scope(window)
    source = revision(require_published=False, window=window)
    parent, owner, pdir, prices, wdir, writers = derive(bound, source, window)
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
         "different private epoch 147 writer proposal")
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
         "different native epoch 147 admission quote or double-counted reservation")
    return dict(result, scope=bound, source=source, parent=parent, owner=owner, fleet=head,
                provider=pseal, provider_members=signature(prices), writer_package=wseal,
                writer_members=signature(writers), proposal=proposal, private_mounts=True,
                producer_started=False, publication_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "rehearse"))
    hourly = parser.add_mutually_exclusive_group()
    hourly.add_argument("--fifth-hourly", action="store_const", const=FIFTH, dest="window")
    hourly.add_argument("--sixth-hourly", action="store_const", const=SIXTH, dest="window")
    hourly.add_argument("--seventh-hourly", action="store_const", const=SEVENTH, dest="window")
    hourly.add_argument("--eighth-hourly", action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 147 evidence owner")
    window = eighth_window() if args.eighth_hourly else args.window or FOURTH
    result = rehearse(window) if args.action == "rehearse" else check(window)
    print(json.dumps(result, sort_keys=True), flush=True)
