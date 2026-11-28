"""Exercise the new roster, existing clock and guarded operator in a private mount namespace."""
import argparse
import copy
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def child(*args):
    return json.loads(subprocess.check_output([sys.executable, "-IB", *map(str, args)], text=True, timeout=240))


def refuse(call):
    try:
        call()
    except (ValueError, KeyError, FileNotFoundError) as err:
        return str(err)
    raise ValueError("invalid registration passed")


def cutover_check(directory, fleet):
    version = int(directory.name.split("-failed166-v")[1].split("-")[0])
    cut = runpy.run_path(str(directory / f"cutover{version}.py"))
    old = cut["doc"](cut["OLD_ACTIVE"], cut["OLD_OWNER"])["new"]
    head = cut["ref"](fleet)
    props = cut["endpoints"](cut["doc"](fleet, head["sha256"]))
    active = cut["old_process"](old)
    need(active and cut["member"](directory, "status_cycle.py") == cut["ref"](directory / "deployment-seal-receipt.json")
         and cut["member"](cut["OLD"], "status_cycle.py")["sha256"] == cut["ORIGINAL_SEAL"],
         "native cutover did not recognize the incumbent")
    return dict(old_process=active, old_writer=old["invocation_id"], fleet=head, guards=props["guards"],
                producers={k: v["InvocationID"] for k, v in props["producers"].items()})


def operator_check(directory):
    cli = runpy.run_path(str(directory / "bounded_successor.py"))
    issuer = cli["q"]
    scope, pin = cli["static"]()
    need(cli["compare"]() == scope["retained_comparison"] and issuer.BRIDGE == issuer.route.preceding.UNIT,
         "native launcher does not bind the drained producer")
    checked = issuer.price("start", preliminary=True)
    roster = checked["whole_roster"]
    preceding = issuer.route.PREVIOUS_ISSUER.removesuffix("_issuer.py")
    ready = roster[preceding + "_accounting"]["actor"]
    need(ready["phase"] == "terminal" and ready["invocation"] == issuer.route.IID
         and checked["scope"] == pin and checked["provider"] == issuer.ACTUAL_PROVIDER
         and checked["guard_cap"] == (8 << 30) - (64 << 20) and checked["producer_memory_max"] == 56 << 30
         and checked["guard_memory_max"] == 1 << 30 and checked["additional_input_bytes"] == 0
         and not checked["resource_credit_bytes"] and not checked["writer_ready"], "different ordinary guarded admission")
    dependencies = ["next_hourly170_price", "runways_73787145", "hourly170_from_73780397", "hourly170_from_73787145"]
    if issuer.route.SLOTS[0] == 73_794_079:
        dependencies.extend(["hourly170_from_73794079","runways_73794079"])
    for name in dependencies:
        need(Path(sys.modules[name].__file__).parent == directory, "qualification imported an undeployed " + name)
    reason = refuse(issuer.writer)
    draw = checked["drawdown_allowance"]
    def candidate(whole, phase):
        return issuer.candidate(whole, scope["predecessor"], scope["staged_layout"], pin, issuer.DRAW,
                                phase=phase, route=issuer.route)
    # Increasing the supplied resources here tests logical acceptance. It creates no host booking.
    funds = dict(roster, available_home=checked["required_home"] + draw + (8 << 30),
                 available_ram=roster["required_ram"] + (2 << 30), home_margin=draw + (8 << 30),
                 ram_margin=2 << 30, fits=True)
    projected = candidate(funds, "start")
    need(projected["fits"] and cli["funded_guard"](projected, projected["guard_floor"], projected["guard_cap"]),
         "funded prestart projection failed")
    need(not candidate(dict(funds, available_home=projected["required_home"] - 1), "start")["fits"],
         "insufficient prestart HOME passed")
    from following_prepare import save
    virtual = issuer.ROOT
    need(virtual.parent != virtual and subprocess.check_output(["findmnt", "-n", "-o", "FSTYPE", "-T", str(virtual)],
                                                              text=True).strip() == "overlay",
         "fixture paths are not on the disposable overlay")
    start_pin = save(virtual / "QUALIFICATION_START.json", projected)
    intent = save(virtual / "SUCCESSOR_START_INTENT.json", dict(interface=pin, price=start_pin,
        closed_comparison=scope["retained_comparison"], producer_unit=issuer.UNIT, archive_publication_authorized=False))
    actor = save(Path(scope["actor_path"]), dict(fixture_only=True, interface=pin, unit=issuer.UNIT))
    held = copy.deepcopy(funds)
    field = issuer.route.__name__
    held["base_169"]["native"][field] = dict(phase="held", interface=pin, actor=actor, release=None)
    adapter = runpy.run_path(str(issuer.PROVIDER / (field + "_roster.py")))
    result = adapter["register"](issuer.prior, held)
    booked = result[field + "_accounting"]
    need(booked["producer_booking_reused"] and booked["intent"] == intent and
         booked["additional_ram"] == booked["additional_home"] == booked["resident_credit"] == 0,
         "held 170 registration duplicated the booking")
    post = candidate(result, "held")
    short_disk = candidate(dict(result, available_home=post["required_home"] + draw - 1), "held")
    short_ram = candidate(dict(result, available_ram=result["required_ram"] - 1, ram_margin=-1), "held")
    need(post["fits"] and post["actor"] == actor
         and not short_disk["fits"] and short_disk["home_margin"] < 0
         and not short_ram["fits"] and short_ram["ram_margin"] < 0
         and not cli["funded_guard"](short_disk, post["guard_floor"], post["guard_cap"]),
         "postguard accepted unfunded resources")
    wrong = copy.deepcopy(result)
    wrong[field + "_accounting"]["actor"]["interface"] = scope["previous_interface"]
    refuse(lambda: candidate(wrong, "held"))
    if result["fifth_162_retry_accounting"]["charged"]:
        changed = dict(result, fifth_162_accounting=dict(result["fifth_162_accounting"], remaining_output=-1))
        refuse(lambda: candidate(changed, "held"))
    refuse(lambda: candidate(result, "start"))
    need(not any(os.path.lexists(scope[key]) for key in ("barrier", "release_path", "plan_path", "enrollment_path")),
         "private test created a guard or authority")
    keys = ("required_home", "home_margin", "ram_margin", "fits", "guard_floor", "guard_cap", "protected_peer_output",
            "protected_143_remaining", "provider", "writer", "fleet")
    if "verification172" in checked:
        keys += ("verification172",)
    return dict(candidate={k: checked[k] for k in keys}, negative_disk=short_disk["home_margin"],
                negative_ram=short_ram["ram_margin"], premature_enrollment=reason,
                held_projection=dict(registered=True, postguard_refused=True, funded_postguard=True))


def qualify(price_sha, owner_sha, output, bootstrap=73_787_145):
    sys.path.insert(0, str(HERE))
    if bootstrap == 73_794_079:
        import stage_73794079 as deploy
    else:
        import stage_73787145 as deploy
    from qualify_adjacent_hourly170 import overlay, signature
    from following_prepare import read, save
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "private mounts required")
    stage = Path("/tmp")
    fs = os.statvfs(stage)
    options = subprocess.check_output(["findmnt", "-n", "-o", "FSTYPE,OPTIONS", "-T", stage], text=True).split()
    need(options[0] == "tmpfs" and "noswap" in options[1].split(",") and fs.f_frsize * fs.f_blocks <= 96 << 20,
         "qualification requires the bounded noswap workspace")
    scope, pdir, prior, version, wdir, owner, active, previous_package = deploy.shared.current(
        deploy.observer.INTERFACE["sha256"], deploy.route)
    need(prior["sha256"] == price_sha and owner["sha256"] == owner_sha, "coordinated parents changed")
    before = read(active["ready"])
    for family in (deploy.shared.PRICES, deploy.shared.WRITERS, deploy.route.ROOT):
        overlay(stage, family)
    recv = deploy.shared.frozen(deploy.route.ROOT / "observer-modules-v1/deployment-seal-receipt.json")
    price = deploy.stage("price", price_sha, owner_sha)
    writer = deploy.stage("writer", price["sha256"], owner_sha)
    op = deploy.stage("operator", price["sha256"], owner_sha)
    root = Path(price["path"]).parent
    current_dir = Path(writer["path"]).parent
    whole = runpy.run_path(str(root / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    field = deploy.observer.PREFIX
    account = whole[field + "_accounting"]
    previous = whole[deploy.observer.OLD_PREFIX + "_accounting"]
    need(whole["package"] == price and whole["writer"] == owner and not whole["resource_credit_bytes"]
         and account["scope"] == scope and account["actor"] is account["intent"] is None
         and account["additional_home"] == account["additional_ram"] == account["resident_credit"] == 0
         and previous["actor"]["invocation"] == deploy.route.IID and previous["actor"]["phase"] == "terminal"
         and previous["actor"]["interface"] == deploy.route.SCOPE and not previous["resident_credit"]
         and whole["private_verification167"] and "publication168_allocation" in whole,
         "changed incumbent or duplicate 170 booking in full price")
    core = runpy.run_path(str(root / "continuation_price.py"))["prior"]
    learner = runpy.run_path(str(root / deploy.observer.ROSTER))["receiver"](core)
    proof = learner.interface()
    fleet = whole["fleet"]
    recorder = whole["third143_exit_recorder"]
    payments = runpy.run_path(str(root / "third143_account.py"))
    observed = payments["recorder_status"](whole["base_169"]["native"]["raw"]["third_hourly_143_owner"])
    expected_recorder = "terminal" if bootstrap == 73_794_079 else "standby"
    need(observed["scope"] == recorder["scope"] == deploy.observer.RECORDER_SCOPE
         and observed["operator"] == recorder["operator"] == deploy.observer.RECORDER
         and observed["phase"] == recorder["phase"] == expected_recorder and not observed["active"] and not recorder["active"]
         and (recorder["memory"], recorder["home"], recorder["cpu"]) == (48 << 20, 1 << 20, 50_000),
         "replacement 143 recorder did not preserve the one standby booking")
    trial = dict(required_ram=0, available_ram=2 << 30, required_home=0, available_home=2 << 30, home_margin=2 << 30,
                 donor_compute=whole["donor_compute"], fits=True)
    payments["charge_recorder"](trial, observed)
    funding = trial["third143_exit_recorder"]
    if bootstrap == 73_794_079:
        witness = whole["fifth162_exit_recorder"]
        need(witness["invocation"] == "6d470ad4f6ed423792da4b4008f10c8c" and witness["booking"] == deploy.observer.BOOKING
             and (witness["home"],witness["ram"],witness["cpu"]) == (2<<20,64<<20,50_000)
             and funding["remaining_donor_cpu_micros"] == witness["previous_donor_cpu_micros"]
             and witness["remaining_donor_cpu_micros"] == funding["remaining_donor_cpu_micros"]-witness["cpu"],
             "different single 162 witness reservation or 143 donor remainder")
        funding = dict(funding,remaining_donor_cpu_micros=witness["remaining_donor_cpu_micros"])
    need(trial["required_ram"] == observed["memory"] and trial["required_home"] == observed["home"]
         and funding == recorder, "different measured recorder charge")
    refuse(lambda: payments["charge_recorder"](trial, observed))
    need(learner.UNIT == deploy.route.UNIT and learner.INTERFACE == scope and learner.gap.ALIAS == deploy.route.ALIAS
         and learner.gap.GUARD_ROOT == proof["run"] and learner.contract.checkpoint(proof) == proof["retained_comparison"]
         and learner.contract.stopped_owner(read(fleet))["native_terminal"]["INVOCATION_ID"] == deploy.route.IID,
         "wrong native namespace or predecessor terminal")
    handoff = child(current_dir / "status_cycle.py", f"--check-v{version+1}-handoff", fleet["path"], fleet["sha256"])
    need(handoff["old_owner"] == owner and handoff["package"] == writer and handoff["fleet"] == fleet
         and handoff[field + "_interface"] == scope and handoff[deploy.observer.OLD_PREFIX + "_interface"] == deploy.route.SCOPE
         and handoff["terminal_private_invocations"][deploy.route.preceding.UNIT] == deploy.route.IID
         and deploy.route.UNIT not in handoff["protected_private_assignments"], "unbound native writer handoff")
    for key in ("fifth162_retry_interface", "checkpoint169_73265924_retry_interface", "third143_guard_retry",
                "closed169_retry", "publication168", *getattr(deploy.observer,"PEERS",())):
        need(handoff[key] == before[key], "incumbent binding changed: " + key)
    for key, ref in before.items():
        if key != "package" and isinstance(ref, dict) and "path" in ref and Path(ref["path"]).parent == wdir:
            need(handoff[key] == deploy.shared.frozen(current_dir / Path(ref["path"]).name),
                 "writer lost its sealed local member " + key)
    cut = child(__file__, "cutover", current_dir, fleet["path"])
    if bootstrap == 73_794_079:
        from fixture_writer_cutover import exercise
        packet = save(stage/"HANDOFF_94.json",handoff)
        cut["native"] = exercise(stage,packet,active["new"],wdir,current_dir,deploy.shared.LOCK,fleet)
        audit = cut["native"]["endpoints"]["verification168"]["audits"]["fifth162_capture"]
        need((audit and audit["invocation"] == witness["invocation"] and audit["booking"] == witness["booking"])
             if witness["native_active"] else audit is None, "cutover crossed the fifth 162 watcher")
        cut["fifth162_exit_recorder"] = witness
        cut["projection"] = child(HERE/"fixture_73794079.py", current_dir, fleet["path"], fleet["sha256"])
    op_case = child(__file__, "operator", Path(op["path"]).parent)
    peers = {k: dict(phase=row["phase"], charged=row.get("charged"), remaining_output=row.get("remaining_output"))
             for k, row in whole.items() if k.endswith("_accounting") and isinstance(row, dict) and "phase" in row
             and ("162" in k.split("_") or "169" in k.split("_") or k == "third_hourly_143_accounting")}
    return save(output, dict(schema=f"horizon-170-{bootstrap}-native-registration-qualification-v1", scope=scope,
        previous_price=prior, previous_writer=owner, previous_writer_package=previous_package, receiver=recv,
        revision=deploy.shared.source_revision(deploy.sources), members=dict(price=signature(price), writer=signature(writer),
        operator=signature(op)), fleet=fleet, native_runways=whole["fifth162_simultaneous_runways"], incumbent_accounts=peers,
        cutover=cut, recorder=recorder, handoff=dict(registered=scope, assignments=handoff["protected_private_assignments"],
        terminals=handoff["terminal_private_invocations"]), **op_case, worker_started=False, writer_activated=False,
        producer_mutations=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    full = subs.add_parser("qualify")
    full.add_argument("price_sha")
    full.add_argument("owner_sha")
    full.add_argument("output", type=Path)
    full.add_argument("--bootstrap-slot", type=int, choices=(73_787_145,73_794_079), default=73_787_145)
    native = subs.add_parser("cutover")
    native.add_argument("directory", type=Path)
    native.add_argument("fleet", type=Path)
    op = subs.add_parser("operator")
    op.add_argument("directory", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == "qualify" and args.bootstrap_slot == 73_794_079:
        import fcntl
        sys.path.insert(0,str(HERE))
        from stage_adjacent_hourly170 import LOCK
        with LOCK.open("rb") as operation:
            fcntl.flock(operation,fcntl.LOCK_EX)
            result = qualify(args.price_sha, args.owner_sha, args.output, args.bootstrap_slot)
    elif args.action == "qualify":
        result = qualify(args.price_sha, args.owner_sha, args.output, args.bootstrap_slot)
    elif args.action == "cutover":
        result = cutover_check(args.directory, args.fleet)
    else:
        result = operator_check(args.directory)
    print(json.dumps(result), flush=True)
