"""Prepare the guarded 147 successor from the sealed first-interval operator."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]

import production_launch as first
import production_quote as price
import registration_provider as provider
import registration_writer as writer
import successor_inputs as inputs
import successor_profile as successor
from following_prepare import git, need, read, reference, save

CONTROL = inputs.RUN.with_name(inputs.RUN.name + "-control-v1")
GUARD = "horizon-guard-147-second-hourly-20261202-v1"
RECEIPT_WRITER = HERE.parent / "horizon_epoch170_checkpoint_suffix" / "closed_successor.py"
NAMESPACE = inputs.pin(inputs.BASE / "SUCCESSOR_NAMESPACE_1796186985972066726.json",
                       "61b5d7a94f1a8d6ddd85f58d4a6a5c6510d4dc58bd544c09689e11ff9d65b049")
PREFIX = inputs.pin(inputs.BASE / "PREFIX_ACCEPTED.json",
                    "84416498654e9789dfb799686d0f8ebdfa389ebe5cb17a1d7ff6230ce659c64d")
TERMINAL = inputs.pin(inputs.BASE / "PREFIX_TERMINAL.json",
                      "b8fbfeed67b2e1be8253fae82d60d453cc0fefa0ae4f7bb1d3d6f58a485216b0")
MEMBERS = ("successor_admission.py", "successor_profile.py", "successor_inputs.py", "aggregate_entry.py", "production_profile.py",
           "production_launch.py", "production_quote.py", "guarded_fixture.py", "registration_provider.py",
           "registration_writer.py")


def revision(*, require_published=True):
    repo = HERE.parents[1]
    commit = git(repo, "rev-parse", "HEAD").decode().strip()
    source_files = [*(HERE / name for name in MEMBERS), RECEIPT_WRITER]
    for path in source_files:
        need(path.read_bytes() == git(repo, "show", f"{commit}:{path.relative_to(repo)}"),
             "uncommitted successor invocation input " + str(path))
    if require_published:
        git(repo, "merge-base", "--is-ancestor", commit, "origin/account-updates")
    return dict(repository=str(repo), commit=commit, entry=str(Path(__file__).resolve()),
                members=[reference(path) for path in source_files])


def vacant(unit):
    fields = ("Id", "ActiveState", "MainPID", "ControlPID", "ControlGroup", "Job")
    state = first.properties(unit, fields)
    need(state["Id"] == unit and state["ActiveState"] in ("inactive", "failed")
         and state["MainPID"] == state["ControlPID"] == "0" and not state["ControlGroup"] and not state["Job"],
         "occupied 147 service " + unit)


def accepted():
    namespace = read(NAMESPACE)
    scope = namespace["accepted_inputs"]
    probe = namespace["report"]
    prefix = read(PREFIX)
    terminal = read(TERMINAL)["terminal"]
    plan = scope["profile"]
    need(scope["predecessor_prefix"] == PREFIX and prefix["terminal"] == TERMINAL
         and prefix["reader_drained"] is True and prefix["producer_invocation_id"] == inputs.PREDECESSOR
         and terminal["pid1"]["INVOCATION_ID"] == inputs.PREDECESSOR and terminal["pid1"]["_PID"] == "1"
         and terminal["pid1"]["MESSAGE_ID"] == inputs.DONE and len(terminal["drained"]) == 3
         and all(row["ActiveState"] == "inactive" and not row["Job"] for row in terminal["drained"].values())
         and plan["unit"] == inputs.NEXT_UNIT and plan["root"] == str(inputs.RUN)
         and plan["first"] == inputs.BOOT + 1 and plan["last"] == inputs.LAST
         and probe["runtime_scope"] == [plan["first"], plan["last"]]
         and probe["projected_inputs"] == len(plan["mounts"]) == 7 and not probe["producer_executed"]
         and probe["limits"] == {"memory.max": str(plan["producer_memory_bytes"]), "memory.swap.max": "0",
                                 "cpu.max": "50000 100000", "pids.max": "256"}
         and plan["producer_cpu_micros"] == plan["guard_cpu_micros"] == 500_000
         and not plan["archive_publication_authorized"], "different independently verified 147 successor")
    for identity in plan["mounts"].values():
        path = Path(identity["source"])
        need(successor.projection(path) == identity, "different successor projection " + str(path))
    vacant(inputs.UNIT)
    prior_guard = first.GUARD + ".timer"
    timer = first.properties(prior_guard, ("Id", "ActiveState", "Job"))
    need(timer == {"Id": prior_guard, "ActiveState": "inactive", "Job": ""}, "predecessor 147 guard timer is active")
    vacant(first.GUARD + ".service")
    return plan


def immutable(path, payload, *, exposed=False):
    if not path.exists():
        return first.expose(path, payload) if exposed else save(path, payload)
    info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode) and info.st_uid == info.st_gid == 0
         and not info.st_mode & 0o222 and info.st_nlink == 1, "untrusted successor evidence " + str(path))
    binding = reference(path)
    need(read(binding) == payload, "different successor evidence " + str(path))
    return binding


def private_directory(path, uid, gid, mode):
    try:
        path.mkdir(mode=mode)
    except FileExistsError:
        pass
    else:
        os.chown(path, uid, gid, follow_symlinks=False)
        path.chmod(mode)
    info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISDIR(info.st_mode)
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (uid, gid, mode)
         and info.st_dev == inputs.RUN.parent.stat().st_dev, "untrusted successor directory " + str(path))


def stage(*, workspace=inputs.RUN, control=CONTROL):
    production_profile = accepted()
    vacant(inputs.NEXT_UNIT)
    plan = production_profile
    if workspace != inputs.RUN:
        plan = json.loads(json.dumps(production_profile).replace(str(inputs.RUN), str(workspace)))
    private_directory(workspace, 1001, 1003, 0o700)
    for name in ("output", "private", "scratch", "temp"):
        path = workspace / name
        private_directory(path, 1001, 1003, 0o700)
        need(not any(path.iterdir()), "successor workspace already contains " + name)
    private_directory(control, 0, 0, 0o711)
    for leaf, mode in (("control-v1", 0o755), ("guard-receipts", 0o700)):
        directory = control / leaf
        private_directory(directory, 0, 0, mode)
        need(not any(directory.iterdir()), "successor control already contains " + leaf)
    profile = immutable(control / "PRODUCTION_PROFILE_V1.json", plan, exposed=True)
    previous = read(first.GUARD_QA_REF)
    static = read(previous["guard_plan"])
    guard = immutable(control / "GUARD_STATIC_V1.json", dict(static, unit=inputs.NEXT_UNIT,
                      worker_root=str(workspace), receipt_directory=str(control / "guard-receipts")))
    validation = json.loads(first.command(*map(str, first.guard_command(Path(guard["path"]))), "--validate-plan-only"))
    need(validation["validated"] and validation["plan_sha256"] == guard["sha256"]
         and validation["unit"] == inputs.NEXT_UNIT and not validation["producer_signaled"]
         and not validation["replay_launch_authorized"], "native successor static guard refused")
    qa = immutable(control / "PRODUCTION_GUARD_QA_V1.json", dict(profile=profile, guard_plan=guard,
        guard_validation=validation, namespace=NAMESPACE, predecessor=PREFIX, worker_started=False))
    return dict(profile=profile, guard_qa=qa, predecessor=PREFIX, namespace=NAMESPACE)


def replace_region(body, start, end, replacement):
    need(body.count(start) == body.count(end) == 1, 'different successor scope at ' + start.strip())
    offset = body.index(start)
    last = body.index(end, offset + len(start))
    return body[:offset] + replacement + body[last:]


def route_files(files, scope):
    def get(name):
        return files[name][0].decode()

    old_data = str(first.DATA)
    old_unit = first.UNIT
    run = read(scope["profile"])["root"]
    control = str(Path(scope["profile"]["path"]).parent)
    # The currently sealed provider predates the successful TasksMax and CAR recovery.
    body = (HERE / "production_profile.py").read_text()
    body = provider.once(body, f'DATA = Path("{old_data}")', f"DATA = Path({control!r})\nRUN = Path({run!r})")
    body = provider.once(body, f'UNIT = "{old_unit}"', f"UNIT = {inputs.NEXT_UNIT!r}")
    body = provider.once(body, "FIRST, LAST = 63_503_457, 63_515_794",
                         f"FIRST, LAST = {inputs.BOOT + 1:_}, {inputs.LAST:_}")
    body = body.replace('DATA / "run-v1"', 'RUN')
    body = provider.once(body, "root.parent == DATA", "root == RUN")
    body = replace_region(body, "def layout(root, unit):", "def properties(", f'''def layout(root, unit):
    check_workspace(root)
    check(unit == UNIT, "different successor unit")
    body = (DATA / "PRODUCTION_PROFILE_V1.json").read_bytes()
    check(sha256(body).hexdigest() == {scope['profile']['sha256']!r}, "changed successor profile")
    plan = json.loads(body)
    check(plan["unit"] == unit and plan["root"] == str(root)
          and plan["first"] == {inputs.BOOT + 1} and plan["last"] == {inputs.LAST}, "different successor interval")
    return plan


''')
    profile = body
    launch = (HERE / "production_launch.py").read_text().replace('DATA / "run-v1"', 'profile.RUN')
    launch = provider.once(launch, f'GUARD = "{first.GUARD}"', f"GUARD = {GUARD!r}")
    launch = provider.once(launch, "def launch(*, car_transport=False):", "def launch(*, car_transport=True):\n"
        "    need(car_transport, 'successor epoch 147 requires the qualified CAR transport')")
    launch = replace_region(launch, "    repo = HERE.parents[1]\n", '    with LOCK.open("rb") as lock:', '''    provider, _ = current()
    ledger = read(reference(Path(provider["path"]).with_name("SOURCE.json")))
    source = ledger["production147_successor_source"]
    repo, revision = Path(source["repository"]), source["commit"]
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for member in source["members"]:
        path = Path(member["path"])
        expected = git(repo, "show", f"{revision}:{path.relative_to(repo)}")
        need(reference(path) == member and path.read_bytes() == expected, "changed successor launch source")
    for name in ("production_profile.py", "production_launch.py", "production_quote.py", "guarded_fixture.py",
                 "following_prepare.py", "closed_successor.py"):
        need((HERE / name).resolve() == Path(provider["path"]).with_name(name), "foreign successor operator")
        tool_pin, = (row for row in read(provider)["members"] if row["name"] == name)
        need(reference(HERE / name)["sha256"] == tool_pin["sha256"], "changed sealed successor operator")
''')
    launch = provider.once(launch, '    need(scope == ready.get("production147_profile") == PROFILE_REF',
        f'    need(scope == ready.get("production147_profile") == PROFILE_REF\n'
        f'         and source.get("production147_predecessor") == ready.get("production147_predecessor") == {PREFIX!r}')
    launch = provider.once(launch, "        quote = enrolled_quote()", "        quote = enrolled_quote()\n"
        "        need(quote['provider'] == provider, 'successor provider changed before admission')")
    quoted = get("production_quote.py").replace('DATA / "run-v1"', 'RUN')
    quoted = provider.once(quoted, "from production_profile import DATA,", "from production_profile import DATA, RUN,")
    quoted = provider.once(quoted, f'UNIT = "{old_unit}"', f"UNIT = {inputs.NEXT_UNIT!r}")
    quoted = provider.once(quoted, f'PROFILE_SHA = "{price.PROFILE_SHA}"', f"PROFILE_SHA = {scope['profile']['sha256']!r}")
    quoted = provider.once(quoted, f'GUARD_QA_SHA = "{price.GUARD_QA_SHA}"', f"GUARD_QA_SHA = {scope['guard_qa']['sha256']!r}")
    account = get("production_account.py")
    account = replace_region(account, "CPU_BOOKING =", "def allocation(", '''def producer_cpu(owner, observed=None):
    if owner is not None:
        quota = (Path("/sys/fs/cgroup/system.slice") / UNIT / "cpu.max").read_text().strip()
        need(quota == "50000 100000" and (observed is None or observed["CPUQuotaPerSecUSec"] == "500ms"),
             "unbooked successor epoch 147 CPU quota")
    return PRODUCER_CPU


''')
    account = provider.once(account, "    if charge['producer_cpu'] > PRODUCER_CPU:\n"
                            "        charge['additional_host_cpu'] = CPU_BOOKING\n", "")
    changed = dict(production_profile=profile, production_launch=launch, production_quote=quoted, production_account=account)
    return {name + ".py": (data.encode(), files[name + ".py"][1]) for name, data in changed.items()}


def derive_price(parent, scope, source):
    old = Path(parent["path"]).parent
    number = int(old.name.removeprefix("issued-price-v"))
    target = old.with_name(f"issued-price-v{number + 1}")
    original = provider.package(parent)
    files = {name: (body.replace(bytes(old), bytes(target)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in original.items() if name != "SHA256SUMS"}
    ledger = json.loads(files["SOURCE.json"][0])
    need(ledger["production147_profile"] == first.PROFILE_REF and ledger["production147_guard_qa"] == first.GUARD_QA_REF,
         "different or already re-enrolled epoch 147 provider")
    files.update(route_files(files, scope))
    # The 169 lease and its terminal both bind the enrollment that launched
    # that invocation. A sibling's price rollover cannot reissue the lease.
    if "signed_tail169_guard_repair" in ledger:
        name = "signed_tail169_peer.py"
        raw, mode = files[name]
        inherited = ledger.get("signed_tail169_enrollment_price_version", number)
        need(type(inherited) is int and 174 <= inherited <= number,
             "invalid inherited epoch 169 enrollment version")
        if "signed_tail169_enrollment_price_version" not in ledger:
            raw = provider.once(raw.decode(),
                '    version = Path(__file__).resolve().parent.name.removeprefix("issued-price-v")',
                f'    version = "{inherited}"').encode()
            files[name] = raw, mode
        else:
            need(f'    version = "{inherited}"\n'.encode() in raw,
                 "changed inherited epoch 169 enrollment version")
        ledger["signed_tail169_enrollment_price_version"] = inherited
    if RECEIPT_WRITER.name not in files:
        files[RECEIPT_WRITER.name] = (RECEIPT_WRITER.read_bytes(), 0o444)
        raw, mode = files["capacity.py"]
        files["capacity.py"] = (provider.once(raw.decode(), "'production_quote.py'} |",
            "'production_quote.py', 'closed_successor.py'} |").encode(), mode)
    else:
        need(files[RECEIPT_WRITER.name][0] == RECEIPT_WRITER.read_bytes(), "different native receipt writer")
    provider.propagate_member_hashes({n: body for n, (body, _) in original.items() if n.endswith(".py")}, files)
    previous = ledger.pop("production147_cpu_booking", None)
    ledger.update(prior_shared_price=parent, revision=source["commit"], production147_profile=scope["profile"],
                  production147_guard_qa=scope["guard_qa"], production147_predecessor=PREFIX,
                  production147_prior_cpu_booking=previous, production147_successor_source=source)
    files["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2).encode() + b"\n", 0o444)
    for name, (body, _) in files.items():
        if name.endswith(".py"):
            compile(body, str(target / name), "exec")
    return target, files


def derive_writer(owner, scope, source):
    active = read(owner)
    ready = read(active["ready"])
    package = ready["package"]
    number = writer.version(package)
    old = Path(package["path"]).parent
    target = old.with_name(f"tools-cold168-retry5-failed166-v{number+1}-entry146")
    need(ready["production147_profile"] == first.PROFILE_REF and active["producer_mutations"] is False
         and number >= 183 and active["new"]["program"] == str(old / "status_cycle.py"),
         "different or already re-enrolled epoch 147 writer")
    files = provider.package(package)
    out = {name: item for name, item in files.items() if name != "SHA256SUMS"}

    def get(name):
        return files[name + ".py"][0].decode()

    def put(name, body):
        compile(body, str(target / (name + ".py")), "exec")
        name += ".py"
        out[name] = body.encode(), files.get(name, (None, 0o444))[1]

    body = get("production147_observer")
    old_data = str(first.DATA)
    new_data = str(Path(scope["profile"]["path"]).parent)
    new_run = read(scope["profile"])["root"]
    for old_text, new_text in ((old_data, new_data), (first.UNIT, inputs.NEXT_UNIT), (first.GUARD, GUARD),
                               (first.PROFILE_SHA, scope["profile"]["sha256"]), ('DATA / "run-v1"', f'Path({new_run!r})')):
        body = writer.replace_one(body, old_text, new_text)
    body = writer.replace_one(body, 'def project(config):\n    active = active_observer()',
        'def project(config):\n    import production147_observer as predecessor\n'
        '    config = predecessor.project(config)\n    active = active_observer()')
    put("production147_successor_observer", body)
    sys.path.insert(0, str(HERE.parent / "horizon_epoch143_bounded_entry_20261126_v1/writer"))
    from stage_next_hourly170_cadence import lift
    cycle = lift(get("status_cycle"), number, number+1)
    line = "    import production147_observer\n"
    cycle = writer.replace_one(cycle, line, line + f"if FAILED166_VERSION >= {number+1}:\n"
                                                      "    import production147_successor_observer as production147_observer\n")
    put("status_cycle", cycle)
    prefix = f'''"""Transfer the current writer clock after the exact first 147 guard drain."""
from pathlib import Path
from evidence import BASE, bound, checked, need
from transition import clock
from sixteenth162_clock import inherit
import transition_v{number} as prior
import production147_successor_observer as route

OWNER = {owner!r}
PACKAGE = {package!r}
READY = {active['ready']['sha256']!r}
PROFILE = {scope['profile']!r}
NAMESPACE = {NAMESPACE!r}
PREFIX = {PREFIX!r}
TERMINAL = {TERMINAL!r}
OLD_UNIT = {inputs.UNIT!r}
OLD_INVOCATION = {inputs.PREDECESSOR!r}
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172
V{number}_SHA = OWNER['sha256']
V{number}_SEAL = PACKAGE['sha256']
'''
    transition = prefix + '''

def native_assignments(fleet):
    active, closed = prior.native_assignments(fleet)
    row = route.live()
    if row:
        need(route.UNIT not in active and route.UNIT not in closed, 'duplicate successor epoch 147 owner')
        active[route.UNIT] = dict(unit=route.UNIT, iid=row['producer_invocation_id'],
                                  pid=row['unit']['MainPID'], intent=row['held_owner'])
    elif route.PERMIT.exists() and route.HELD.exists():
        import json
        held = checked(bound(route.HELD))
        actor = held['actor']
        invocation = actor['invocation']
        terminal = route.command('/usr/bin/journalctl', '-q', '--no-pager', '-o', 'json', '_PID=1', '_UID=0',
            'UNIT=' + route.UNIT, 'INVOCATION_ID=' + invocation, 'MESSAGE_ID=7ad2d189f7e94e70a38c781354912448')
        event, = (json.loads(line) for line in terminal.splitlines())
        guard = held['guard_timer']['Id']
        state = route.properties(route.UNIT, ('ActiveState', 'MainPID', 'ControlPID', 'ControlGroup', 'Job'))
        need(actor['unit'] == route.UNIT == event['UNIT'] and invocation == event['INVOCATION_ID']
             and state['ActiveState'] == 'inactive' and state['MainPID'] == state['ControlPID'] == '0'
             and not state['ControlGroup'] and not state['Job']
             and guard == route.GUARD + '.timer' and route.UNIT not in active and route.UNIT not in closed,
             'different successful epoch 147 successor exit')
        for unit in (guard, guard.removesuffix('.timer') + '.service'):
            status = route.properties(unit, ('ActiveState', 'Job'))
            need(status['ActiveState'] == 'inactive' and not status['Job'], 'successor epoch 147 guard still active')
        closed[route.UNIT] = invocation
    return active, closed


def ready(api, head, seal):
    latest = max(BASE.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'), key=lambda p: p.stat().st_mtime_ns)
    owner = checked(OWNER)
    inherited = checked(owner['ready'])
    old, current = Path(PACKAGE['path']).parent, api['CURRENT'].parent
    need(head == bound(latest) and owner['ready']['sha256'] == READY and inherited['package'] == PACKAGE
         and owner['new']['program'] == str(old/'status_cycle.py'), 'different epoch 147 writer parent')
    import publication167
    import publication172
    for publication in (publication167, publication172):
        need(all(inherited[key] == value for key, value in publication.ready_fields(old).items()),
             'different publication enrollment')
    fleet = checked(head)
    active, closed = native_assignments(fleet)
    item, = [row for row in fleet['epochs'] if row['epoch'] == 147]
    terminal = checked(TERMINAL)['terminal']
    need(closed.get(OLD_UNIT) == OLD_INVOCATION == terminal['pid1']['INVOCATION_ID']
         and checked(PREFIX)['terminal'] == TERMINAL and checked(NAMESPACE)['accepted_inputs']['predecessor_prefix'] == PREFIX
         and item['inventory_state'] == 'missing' and route.UNIT not in active and route.UNIT not in closed
         and not route.HELD.exists() and not route.PERMIT.exists(), 'epoch 147 predecessor or successor vacancy changed')
    config, timer = fleet['sole_next_observer'], fleet['sole_next_timer']
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    copies = {key: bound(current/Path(value['path']).name) for key, value in inherited.items()
              if key != 'package' and isinstance(value, dict) and 'path' in value and Path(value['path']).parent == old}
    return inherited | copies | dict(package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery, production147_profile=PROFILE,
        production147_predecessor=PREFIX, production147_namespace=NAMESPACE,
        production147_observer=bound(current/'production147_successor_observer.py'),
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    fresh = ready(api, proposed['fleet'], seal)
    need(fresh == proposed or proposed['completed_sample'] is None and fresh['completed_sample'] is not None
         and dict(fresh, completed_sample=None) == proposed, 'epoch 147 handoff clock or owner changed')
'''
    put(f"transition_v{number+1}", transition)
    cut = re.sub(rf"(cutover|[vV])({number-1}|{number})(?!\d)", lambda match: match[1] + str(int(match[2])+1),
                 get(f"cutover{number}"))
    cut = writer.replace_one(cut, read(read(ready["old_owner"])["ready"])["package"]["sha256"], package["sha256"])
    cut = writer.replace_one(cut, ready["old_owner"]["sha256"], owner["sha256"])
    put(f"cutover{number+1}", cut)
    for name, count in (("full170_status", 1), ("cold170_status", 5), ("joint168_status", 3)):
        body = get(name)
        point = repr(old.name) + ")"
        need(body.count(point) == count, "different writer ancestry in " + name)
        put(name, body.replace(point, repr(old.name) + ", " + repr(target.name) + ")"))
    history = json.loads(files["SOURCE.json"][0])
    history.update(source_commit=source["commit"], previous_writer=owner, previous_package=package,
                   production147_profile=scope["profile"], production147_predecessor=PREFIX,
                   production147_namespace=NAMESPACE, production147_successor_source=source)
    out["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2).encode() + b"\n", 0o444)
    return target, out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 147 evidence owner")
    os.umask(0o077)
    source = revision(require_published=args.mode == "stage")
    if args.mode == "stage":
        with first.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            report = stage()
    else:
        report = dict(profile=accepted(), namespace=NAMESPACE, predecessor=PREFIX)
    print(json.dumps(dict(source=source, **report), sort_keys=True))
