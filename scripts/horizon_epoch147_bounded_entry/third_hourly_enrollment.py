"""Derive epoch 147's third guarded reservation and writer from the live parents."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import third_hourly_admission as admission
from qualify_enrollment import materialize, overlay, signature

previous = admission.previous
inputs, third = admission.inputs, admission.candidate
provider, writer = previous.provider, previous.writer
need, read, reference = previous.need, previous.read, previous.reference
GUARD = inputs.TIMER.removesuffix(".timer").replace("second-hourly", "third-hourly")
GUARD_QA = inputs.pin(admission.CONTROL / "PRODUCTION_GUARD_QA_V1.json",
                       "57303f2bbc308433318244cda813568c17910182359622cd68dfd0b185100ad4")
OLD_OBSERVER = "production147_successor_observer"
OBSERVER = "production147_third_hourly_observer"


def revision(*, require_published=True):
    source = previous.revision(require_published=require_published)
    repo = Path(source["repository"])
    members = (Path(__file__).resolve(), *(Path(module.__file__).resolve() for module in
               (admission, inputs, third)))
    for path in members:
        need(path.read_bytes() == previous.git(repo, "show", f"{source['commit']}:{path.relative_to(repo)}"),
             "uncommitted third-hourly enrollment input " + str(path))
    return dict(source, entry=str(Path(__file__).resolve()), members=source["members"] + list(map(reference, members)))


def scope():
    static = admission.bindings()
    need(read(GUARD_QA) == static and static["predecessor"] == third.PREFIX
         and read(third.PREFIX)["reader_drained"] is True,
         "different reviewed third-hourly static guard")
    plan = read(static["profile"])
    control = read(static["guard_plan"])["receipt_directory"]
    need(plan["first"] == inputs.BOOT + 1 and plan["last"] == inputs.LAST
         and plan["producer_cpu_micros"] == plan["guard_cpu_micros"] == 500_000
         and control == str(admission.CONTROL / "guard-receipts"), "changed third-hourly resource shape")
    return dict(profile=static["profile"], guard_qa=GUARD_QA,
                predecessor=third.PREFIX, namespace=admission.NAMESPACE)


def assignment(body, name, value):
    match, = re.finditer(r"^" + re.escape(name) + r" = [^\n]+$", body, re.M)
    return provider.once(body, match[0], name + " = " + repr(value))


def source_document(files, ledger):
    files["SOURCE.json"] = ((json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444)


def check_modules(target, files):
    for name, (body, _) in files.items():
        if name.endswith(".py"):
            compile(body, str(target / name), "exec")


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
         and ledger["production147_predecessor"] == previous.PREFIX
         and read(old_guard)["namespace"] == previous.NAMESPACE
         and read(old_guard)["profile"] == inputs.PROFILE,
         "current price does not fund the drained second-hourly enrollment")

    def get(name):
        return files[name][0].decode()

    def put(name, body):
        files[name] = (body.encode(), files[name][1])

    profile = get("production_profile.py")
    for before, after in ((str(inputs.PRIOR_CONTROL), str(admission.CONTROL)),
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
    launch = provider.once(launch, repr(previous.PREFIX), repr(bound["predecessor"]))
    marker = '         and not activation["producer_mutations"],'
    launch = provider.once(launch, marker,
        f'         and ready.get("production147_namespace") == {bound["namespace"]!r}\n'
        f'         and source.get("production147_guard_qa") == ready.get("production147_guard_qa") == GUARD_QA_REF\n'
        + marker)
    put("production_launch.py", launch)

    account = get("production_account.py")
    booking = ledger.pop("production147_cpu_booking", None)
    if booking is not None:
        need(Path(booking["path"]).parent == inputs.PRIOR_CONTROL
             and f"CPU_BOOKING = {booking!r}" in account, "foreign supplemental CPU lease")
        account = previous.replace_region(account, "CPU_BOOKING =", "def allocation(", '''def producer_cpu(owner, observed=None):
    if owner is not None:
        quota = (Path("/sys/fs/cgroup/system.slice") / UNIT / "cpu.max").read_text().strip()
        need(quota == "50000 100000" and (observed is None or observed["CPUQuotaPerSecUSec"] == "500ms"),
             "unbooked third-hourly epoch 147 CPU quota")
    return PRODUCER_CPU


''')
        account = provider.once(account, "    if charge['producer_cpu'] > PRODUCER_CPU:\n"
                                          "        charge['additional_host_cpu'] = CPU_BOOKING\n", "")
        ledger["production147_closed_second_hourly_cpu_booking"] = booking
    else:
        need("CPU_BOOKING" not in account, "unrecorded second-hourly supplemental CPU lease")
    put("production_account.py", account)

    if "signed_tail169_guard_repair" in ledger:
        version = ledger["signed_tail169_enrollment_price_version"]
        need(type(version) is int and 174 <= version <= number
             and f'    version = "{version}"\n' in get("signed_tail169_peer.py"),
             "changed inherited epoch 169 enrollment version")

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
    need(ready["production147_profile"] == inputs.PROFILE and ready["production147_predecessor"] == previous.PREFIX
         and ready["production147_namespace"] == previous.NAMESPACE
         and ready["production147_observer"] == reference(old / (OLD_OBSERVER + ".py"))
         and active["new"]["program"] == str(old / "status_cycle.py") and not active["producer_mutations"],
         "current writer does not observe the independently drained second-hourly enrollment")
    files = provider.package(package)
    out = {name: member for name, member in files.items() if name != "SHA256SUMS"}
    need(OBSERVER + ".py" not in files, "third-hourly observer is already present")

    def get(name):
        return files[name + ".py"][0].decode()

    def put(name, body):
        name += ".py"
        out[name] = body.encode(), files.get(name, (None, 0o444))[1]

    observer = get(OLD_OBSERVER)
    for before, after in ((str(inputs.PRIOR_CONTROL), str(admission.CONTROL)),
                          (str(inputs.PRIOR_RUN), str(inputs.RUN)), (inputs.UNIT, inputs.NEXT_UNIT),
                          (inputs.TIMER.removesuffix(".timer"), GUARD),
                          (inputs.PROFILE["sha256"], bound["profile"]["sha256"]),
                          ("import production147_observer as predecessor", f"import {OLD_OBSERVER} as predecessor")):
        observer = writer.replace_one(observer, before, after)
    put(OBSERVER, observer)

    from stage_next_hourly170_cadence import lift
    cycle = lift(get("status_cycle"), number, number + 1)
    marker = f"    import {OLD_OBSERVER} as production147_observer\n"
    cycle = writer.replace_one(cycle, marker, marker + f"if FAILED166_VERSION >= {number + 1}:\n"
                                                      f"    import {OBSERVER} as production147_observer\n")
    put("status_cycle", cycle)

    # The sealed second-hourly transition already contains the guarded actor and
    # PID 1 drain contract. Use it with the exact third-hourly scope and current writer.
    transition = get("transition_v185")
    transition = writer.replace_one(transition, "first 147 guard drain", "second 147 guard drain")
    transition = writer.replace_one(transition, "import transition_v184 as prior", f"import transition_v{number} as prior")
    transition = writer.replace_one(transition, f"import {OLD_OBSERVER} as route", f"import {OBSERVER} as route")
    transition = writer.replace_one(transition, "V184_SHA", f"V{number}_SHA")
    transition = writer.replace_one(transition, "V184_SEAL", f"V{number}_SEAL")
    for key, value in dict(OWNER=owner, PACKAGE=package, READY=active["ready"]["sha256"],
                           PROFILE=bound["profile"], NAMESPACE=bound["namespace"],
                           PREFIX=bound["predecessor"], TERMINAL=admission.TERMINAL,
                           OLD_UNIT=inputs.UNIT, OLD_INVOCATION=inputs.PREDECESSOR).items():
        transition = assignment(transition, key, value)
    transition = writer.replace_one(transition, f"bound(current/'{OLD_OBSERVER}.py')",
                                    f"bound(current/'{OBSERVER}.py')")
    transition = writer.replace_one(transition, "        production147_observer=",
                                    f"        production147_guard_qa={bound['guard_qa']!r}, production147_observer=")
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
    parent, owner = previous.price.current()
    price, prices = derive_price(parent, bound, source)
    writer_path, writers = derive_writer(owner, bound, source)
    need(previous.price.current() == (parent, owner), "parent provider or writer changed during derivation")
    return parent, owner, price, prices, writer_path, writers


def check():
    bound = scope()
    source = revision(require_published=False)
    parent, owner, price, prices, writer_path, writers = derive(bound, source)
    return dict(scope=bound, source=source, parent=parent, owner=owner,
                price_path=str(price), price_members=signature(prices),
                writer_path=str(writer_path), writer_members=signature(writers),
                producer_started=False, publication_authorized=False)


def json_command(*argv):
    return json.loads(subprocess.check_output(argv, text=True, timeout=230))


def rehearse():
    for namespace in ("mnt", "net"):
        need(not os.path.samefile(f"/proc/self/ns/{namespace}", f"/proc/1/ns/{namespace}"),
             "use private mount and network namespaces for the third-hourly rehearsal")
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
         and proposal["terminal_private_invocations"][inputs.UNIT] == inputs.PREDECESSOR
         and inputs.NEXT_UNIT not in proposal["protected_private_assignments"],
         "different private third-hourly writer proposal")
    pseal = materialize(pdir, prices, scratch / "price-source", Path(parent["path"]).parent)
    proposal_ref = previous.save(scratch / "READY_FOR_DRY_QUOTE.json", proposal)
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
         "different native third-hourly admission quote or double-counted reservation")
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
