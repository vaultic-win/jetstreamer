"""Enroll the next epoch 166 checkpoint beside its retained capture closure."""

import argparse
import ast
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import capture_enrollment as capture
import capture_enrollment_runtime as prior
from next166_capacity import NEXT_UNIT
from following_prepare import git

STATE = prior.RUNTIME / "epoch166-from-72004310-20261202-v1"
MEMBER = "next166_runtime.py"
FIELD = "current_private166_from_72004310"
ACCOUNT = "epoch166_successor_accounting"
OWNER_SEAL = "a9a654d8892e67fff1e7a464ea2424c2f9972a6413b115f0f03b324a9428a176"

need, once = capture.need, capture.once


def operator():
    seal, _ = prior.document(STATE / "owner-tools-v1/deployment-seal-receipt.json", OWNER_SEAL)
    return prior.selected(seal, "horizon-epoch166-reproduction-admission")


def runtime(pin):
    # Derive a separately sealed copy of the common lifecycle. The existing
    # adapter still reads the actual capture invocation and terminal receipts.
    source = capture.adapter(pin).decode()
    generation = next(node for node in ast.parse(source).body
                      if isinstance(node, ast.FunctionDef) and node.name == "generation")
    lines = source.splitlines(keepends=True)
    lines[generation.lineno - 1:generation.end_lineno] = ['''def generation():
    pin, _ = stable(OPERATOR["path"], OPERATOR["sha256"], executable=True)
    return json.loads(subprocess.check_output(
        [pin["path"], "scope"], text=True, timeout=15))
''']
    source = "".join(lines)
    for old, new in (
        (str(prior.STATE.name), STATE.name),
        (prior.FIELD, FIELD),
        (prior.ACCOUNT, ACCOUNT),
        (prior.UNIT, NEXT_UNIT),
        (prior.GUARD, NEXT_UNIT.replace("-qualify-", "-guard-")),
        (prior.RUN.name, "bounded-from-72004310-20261202-v1"),
        (str(prior.ALIAS), "/run/horizon-166-from-72004310-v1"),
        ("--qualification-end-slot=72004310", "--qualification-end-slot=72010490"),
        ("Run the private write-capture replay through slot 72,004,310.",
         "Run the private checkpoint replay through slot 72,010,490."),
        ("Check the capture terminal and compare its output before any archive work.",
         "Verify the checkpoint terminal and compare the retained overlap."),
    ):
        source = once(source, old, new)
    source = once(source, "OLD_UNITS = (", f"OLD_UNITS = (\n    {prior.UNIT!r},\n"
                  f"    {prior.GUARD!r},\n    {prior.TIMER!r},")
    for name in ("ROOT_PIN", "INPUT_PIN", "RETRY11_PIN", "WORKER_SHA"):
        line = next(line for line in source.splitlines(keepends=True)
                    if line.startswith(name + " = "))
        source = once(source, line, "")
    source = once(source, "    first = actor[\"first_guard\"]\n    check_guard",
                  "    check_guard")
    return source.encode()


def derive_provider(parent, pin, revision):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    target = root.with_name(f"issued-price-v{version + 1}")
    source = capture.package(parent)
    original = {name: raw for name, (raw, _) in source.items() if name.endswith(".py")}
    need(capture.ADAPTER in original and MEMBER not in original, "different checkpoint capacity parent")
    files = {name: (raw.replace(bytes(root), bytes(target)) if name.endswith(".py") else raw, mode)
             for name, (raw, mode) in source.items() if name != "SHA256SUMS"}
    old = f'runpy.run_path(str(Path(__file__).with_name("{capture.ADAPTER}")))'
    new = f'runpy.run_path(str(Path(__file__).with_name("{MEMBER}")))'

    def extend(name, line, extra):
        raw, mode = files[name]
        files[name] = once(raw.decode(), line, line + "\n" + extra).encode(), mode

    raw, mode = files["capacity.py"]
    files["capacity.py"] = once(raw.decode(), repr(capture.ADAPTER) + ",", repr(capture.ADAPTER) +
                               ", " + repr(MEMBER) + ",").encode(), mode
    extend("capacity.py", f'    capture_before = {old}["observe"]()',
           f'    successor166_before = {new}["observe"]()')
    extend("capacity.py", f'    whole = {old}["account"](whole, capture_before)',
           f'    whole = {new}["account"](whole, successor166_before)')
    extend("physical170_price.py", f'    {old}["physical"](auxiliaries, lanes)',
           f'    {new}["physical"](auxiliaries, lanes)')
    extend("successor_price.py", '        expected.add(capture_owner["unit"]["Id"])', f'''    successor166 = {new}
    owner166 = successor166["observe"]()
    if successor166["live"](owner166):
        need(owner166["unit"]["Id"] not in expected, "duplicate epoch 166 successor")
        expected.add(owner166["unit"]["Id"])''')
    extend("after_stop.py", '    capture_units = {capture_owner["unit"]["Id"]} if capture["live"](capture_owner) else set()',
           f'''    successor166 = {new}
    owner166 = successor166["observe"]()
    if successor166["live"](owner166):
        core.need(not capture_units, "both epoch 166 checkpoints are running")
        capture_units = {{owner166["unit"]["Id"]}}''')
    files[MEMBER] = runtime(pin), 0o444
    capture.propagate_member_hashes(original, files)
    ledger = json.loads(files["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, epoch166_successor_operator=pin)
    files["SOURCE.json"] = (json.dumps(ledger, indent=2, sort_keys=True) + "\n").encode(), 0o444
    return target, files


def transition(version, owner, active_ready, package):
    return f'''"""Inherit the sole cadence with the exact next epoch 166 replay scope."""
from pathlib import Path

from evidence import bound, checked, need
from transition import clock
from sixteenth162_clock import inherit
import next166_runtime as next166
import transition_v{version} as prior

OWNER, READY, PACKAGE = {owner!r}, {active_ready!r}, {package!r}
V{version}_SHA, V{version}_SEAL = OWNER["sha256"], PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172


def native_assignments(fleet):
    active, closed = prior.native_assignments(fleet)
    row = next166.observe()
    if not next166.live(row) and row["phase"] != "drained":
        return active, closed
    actor = row["actor"]
    unit, iid = row["unit"]["Id"], actor["invocation_id"]
    need(unit not in active and unit not in closed, "epoch 166 successor already accounted")
    if row["phase"] == "drained":
        return active, closed | {{unit: iid}}
    return active | {{unit: dict(iid=iid, pid=str(actor["producer_pid"]))}}, closed


def ready(api, head, seal):
    owner, previous, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    vacancy = next166.observe(head)
    inventory = checked(fleet["authenticated_inventory"])
    epoch, = (item for item in inventory["entries"] if item["epoch"] == 166)
    need(head == next166.latest_fleet() and owner["ready"] == READY and previous["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and fleet["all_active_status_reports_authenticated_readback"] and epoch["state"] == "missing"
         and vacancy["phase"] == "vacant" and vacancy["actor"] is None,
         "different writer, accepted fleet or epoch 166 successor vacancy")
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    active, closed = native_assignments(fleet)
    copies = {{key: bound(current / Path(value["path"]).name) for key, value in previous.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}}
    return previous | copies | dict(package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        epoch166_successor_observer=bound(current / "{MEMBER}"), epoch166_successor_initial_vacancy=vacancy,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    current = ready(api, proposed["fleet"], seal)
    need(current == proposed or proposed["completed_sample"] is None and current["completed_sample"] is not None
         and dict(current, completed_sample=None) == proposed, "epoch 166 vacancy or writer clock changed")
'''


def derive_writer(owner, pin, revision):
    active = prior.read(owner)
    ready = prior.read(active["ready"])
    parent = ready["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    target = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    source = capture.package(parent)
    need(active["new"]["program"] == str(root / "status_cycle.py")
         and not active["producer_mutations"] and MEMBER not in source, "different checkpoint writer parent")
    files = {name: item for name, item in source.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    raw, mode = files["status_cycle.py"]
    cycle = capture.lift(raw.decode(), version, successor)

    def add(marker, extra):
        nonlocal cycle
        cycle = once(cycle, marker, marker + f"\n    if FAILED166_VERSION >= {successor}:\n" + extra)

    anchor = "    import capture_enrollment_runtime as capture166"
    cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:\n    import next166_runtime as next166")
    add("            native_owners = dict(native_owners, capture166=c.capture166)", '''        c.next166 = next166.observe(head)
        if next166.live(c.next166):
            need(166 not in c.new_rows and not capture166.live(c.capture166)
                 and not any(row["unit"]["Id"] == next166.UNIT for row in native_owners.values()),
                 "duplicate epoch 166 successor")
            native_owners = dict(native_owners, next166=c.next166)''')
    add("             'private epoch 166 capture changed during observation')",
        '''        need(next166.identity(c.next166) == next166.identity(next166.observe(c.fleet_ref)),
             "private epoch 166 successor changed during observation")''')
    add("        cap[capture166.FIELD] = c.capture166", "        cap[next166.FIELD] = c.next166")
    add("        capture166.install(fleet, c.capture166)", "        next166.install(fleet, c.next166)")
    files["status_cycle.py"] = cycle.encode(), mode
    files[MEMBER] = runtime(pin), 0o444
    files[f"transition_v{successor}.py"] = transition(version, owner, active["ready"], parent).encode(), 0o444

    raw, mode = files[f"cutover{version}.py"]
    cutoff = re.sub(rf"(cutover|[vV])({version - 1}|{version})(?!\d)",
                    lambda match: match[1] + str(int(match[2]) + 1), raw.decode())
    former = prior.read(ready["old_owner"])
    cutoff = once(cutoff, prior.read(former["ready"])["package"]["sha256"], parent["sha256"])
    cutoff = once(cutoff, ready["old_owner"]["sha256"], owner["sha256"])
    recovery_check = ('    need(not old_process(old), "the failed writer must be drained before recovery")\n'
                      '    still_old = False')
    if recovery_check in cutoff:
        recovery = ready.get("manager_timeout_recovery")
        need(recovery and prior.read(recovery)["owner"] == ready["old_owner"],
             "different recovered writer predecessor")
        cutoff = once(cutoff, recovery_check, '    still_old = old_process(old)\n'
                      '    need(still_old, "the recovered writer must be active for checkpoint handoff")')
    files[f"cutover{successor}.py"] = cutoff.encode(), mode
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        raw, mode = files[name]
        marker = repr(root.name) + ")"
        body = raw.decode()
        need(marker in body, "missing predecessor in the writer allowlist for " + name)
        files[name] = body.replace(marker, repr(root.name) + ", " + repr(target.name) + ")").encode(), mode
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=parent,
                  epoch166_successor_operator=pin)
    files["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return target, files


def admission_inputs(pair, ready, head, fleet, pin, route):
    provider, _ = pair
    writer_member = prior.selected(ready["package"], MEMBER)
    provider_member = prior.selected(provider, MEMBER)
    ledger = prior.read(prior.selected(provider, "SOURCE.json"))
    evidence = route.generation()
    vacancy = fleet.get(FIELD)
    if vacancy is None and ready["fleet"] == head:
        vacancy = ready["epoch166_successor_initial_vacancy"]
    if vacancy and vacancy["phase"] == "drained":
        _, retry = prior.document(route.STATE / "RETRY_READY.json")
        archived = prior.read(retry["retired"])
        need(retry["schema"] == "horizon-166-unreleased-capture-retry-v1"
             and retry["fleet"] == head and route.identity(retry["drained_projection"]) == route.identity(vacancy)
             and retry["unreleased_gate_only"] and not archived["release_existed"]
             and route.identity(archived["actor"]) == route.identity(vacancy) and vacancy["grant"] is None,
             "different retired successor attempt")
        vacancy = retry["vacancy"]
    unit = route.manager(route.UNIT)
    need(ledger["epoch166_successor_operator"] == pin
         and ready["epoch166_successor_observer"] == writer_member
         and writer_member["sha256"] == provider_member["sha256"] == capture.sha256(runtime(pin)).hexdigest()
         and vacancy and vacancy["phase"] == "vacant" and vacancy["actor"] is None
         and vacancy["evidence"] == evidence and head == prior.latest_fleet()
         and not unit["DropInPaths"] and Path(unit["FragmentPath"]).resolve(strict=True) == Path(evidence["unit_file"]["path"]),
         "the current provider, writer and fleet do not admit this epoch 166 successor")
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("provider", "writer"))
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "read access to the sealed checkpoint receipts is required")
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__).resolve(), HERE / capture.ADAPTER, HERE / "capture_enrollment.py"):
        need(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes(),
             "unpublished epoch 166 enrollment source")
    pair = capture.parents()
    derive = derive_provider if args.kind == "provider" else derive_writer
    target, files = derive(pair[args.kind == "writer"], operator(), revision)
    print(json.dumps(capture.stage_files(pair, args.scratch, target, files), sort_keys=True))


if __name__ == "__main__":
    main()
