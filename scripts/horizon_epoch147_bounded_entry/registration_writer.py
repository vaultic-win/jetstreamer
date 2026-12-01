"""Derive the private epoch 147 observer extensions from a pinned writer and producer."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
PRODUCER_SHA = "c05d06c07148042f8d2426bb058a7b0f46e80ecc974d0f438291a4f94d6e2dc1"
PROFILE = dict(path="/home/sol/.jetstreamer-private/epoch147-production-20261201-v1/PRODUCTION_PROFILE_V1.json",
               sha256="ae7b799ec213128cd53f63b80936394301b52ee08bc4c2ed715871362b9cd059")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def replace_one(source, anchor, result):
    need(source.count(anchor) == 1, "missing or ambiguous writer anchor: " + anchor)
    return source.replace(anchor, result)


def version(package):
    directory = Path(package["path"]).parent
    match = re.fullmatch(r"tools-cold168-retry5-failed166-v([1-9][0-9]*)-entry146", directory.name)
    need(match and int(match[1]) >= 168 and Path(package["path"]).name == "deployment-seal-receipt.json",
         "different writer parent or generation")
    return int(match[1])


def select(rows, active, retained, unit):
    """Reconcile the exact 147 assignment; keep all inherited owners in their original order."""
    ours = [row for row in rows if row.get("producer_unit") == unit or row.get("controller_unit") == unit]
    need(len(ours) <= 1, "duplicate epoch 147 observer")
    if ours:
        need(ours[0] == retained and ours[0].get("range") == "147", "foreign prior epoch 147 observer")
    if active is None:
        return [row for row in rows if row not in ours]
    need(active == retained and active["range"] == "147" and active["producer_unit"] == active["controller_unit"] == unit,
         "foreign live epoch 147 observer")
    need(all(row["range"] != "147" or row in ours for row in rows), "overlapping epoch 147 observation")
    return list(rows) if ours else [*rows, active]


def observer_source(producer):
    """Seal the actual production observer functions, without importing a mutable source checkout."""
    need(sha256(producer).hexdigest() == PRODUCER_SHA, "different production launch source")
    names = ("command", "properties", "observer_assignment", "active_observer")
    source = producer.decode()
    functions = {node.name: ast.get_source_segment(source, node) for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef) and node.name in names}
    need(tuple(functions) == names, "missing producer identity or guard reader")
    import inspect
    body = """import re
import subprocess
from pathlib import Path
from evidence import bound as reference, checked as read, need

UNIT = 'horizon-qualify-147-first-hourly-20261201-v1.service'
DATA = Path('/home/sol/.jetstreamer-private/epoch147-production-20261201-v1')
GUARD = 'horizon-guard-147-first-hourly-20261201-v1'
HELD = DATA / 'HELD_OWNER.json'
PERMIT = DATA / 'control-v1/PERMIT.json'
OWNER_FIELDS = ('Id', 'InvocationID', 'MainPID', 'ActiveState', 'SubState', 'ControlGroup')
"""
    body += f"PROFILE_SHA = {PROFILE['sha256']!r}\n"
    body += "\n\n".join(functions.values()) + "\n\n" + inspect.getsource(select)
    return body + '''

def project(config):
    active = active_observer()
    rows = config["diagnostic_replays"]
    owned = any(row.get("producer_unit") == UNIT or row.get("controller_unit") == UNIT for row in rows)
    if active is None and not owned:
        return config
    retained = read(reference(HELD))["observer_config"]
    if active is not None:
        need(not any(row["range"] == "147" for row in config["replays"]), "overlapping canonical 147 observer")
    return dict(config, diagnostic_replays=select(rows, active, retained, UNIT))


def live():
    assignment = active_observer()
    if assignment is None:
        return None
    owner_ref = reference(HELD)
    owner = read(owner_ref)
    actor = owner["actor"]
    need(assignment == observer_assignment(actor) == owner["observer_config"], "147 changed after guard observation")
    return dict(epoch=147, unit=dict(Id=UNIT, InvocationID=actor["invocation"], MainPID=str(actor["pid"]),
                ActiveState="active"), actor=dict(actor, producer_pid=actor["pid"]), held_owner=owner_ref,
                guard=dict(plan=owner["guard_plan"], accepted_sample=owner["guard_sample"]),
                guard_plan=owner["guard_plan"], observer_config=assignment,
                producer_invocation_id=actor["invocation"], resource_credit_bytes=0,
                archive_publication_authorized=False)


def install(context, fleet):
    row = context.production147
    if row is not None:
        native = [item for item in context.sample["diagnostic_replays"] if item["range"] == "147"
                  and item.get("expected_producer_invocation_id") == row["producer_invocation_id"]]
        need(len(native) <= 1, "ambiguous 147 native sample")
        actors = fleet["actual_active_private_diagnostics"]
        need(not any(actor["epoch"] == 147 for actor in actors), "duplicate 147 fleet owner")
        observed = native[0]["observation"] if native and native[0]["status"] == "observed" else None
        worker = observed and observed["worker_after"]
        worker_proven = bool(worker and worker["matching_workers"] == 1 and worker["executable_beneath_bound_scratch"])
        useful = (observed or {}).get("useful_work") or {}
        progressing = (worker_proven and useful.get("journal_invocation_id") == row["producer_invocation_id"]
                       and (useful.get("transaction_delta") or 0) > 0 and (useful.get("slot_delta") or 0) > 0)
        actors.append(dict(row, observer=context.sample_ref if native else None, phase="worker" if worker_proven else "bootstrap",
                           native_diagnostic=native[0] if native else None, worker=worker if worker_proven else None,
                           canonical_replay_claimed=False, transaction_replay_claimed=bool(progressing)))
'''


def patch_cycle(lifted, generation):
    need("import production147_observer" not in lifted and generation >= 169, "already enrolled or invalid writer")
    guard = f"if FAILED166_VERSION >= {generation}:"
    source = replace_one(lifted, "import cold166_status\n", "import cold166_status\n" + guard +
                         "\n    import production147_observer\n")
    # Project from the original completed sample each time, including a recovery using the same clock.
    start = "    original=finalizing172.effective(original)\n    owners_by_epoch="
    source = replace_one(source, start, "    original=finalizing172.effective(original)\n    "+guard+
                         "\n        original = production147_observer.project(original)\n    owners_by_epoch=")
    anchor = "    if getattr(cold_workers, 'cold168', None):\n        cold_workers.cold168.census("
    source = replace_one(source, anchor, "    "+guard+"\n        c.production147 = production147_observer.live()\n"
                         "        if c.production147 is not None:\n"
                         "            need(not any(row['unit']['Id'] == production147_observer.UNIT "
                         "for row in native_owners.values()), 'duplicate 147 native owner')\n"
                         "            native_owners = dict(native_owners, production147=c.production147)\n" + anchor)
    count = "    diagnostic_count=private136.active(c.private136) if PRIVATE136 else 0"
    source = replace_one(source, count, count+"\n    "+guard+"\n        diagnostic_count += int(c.production147 is not None)")
    installed = "    install_epoch143_entry(c, fleet)\n"
    source = replace_one(source, installed, installed+"    "+guard+"\n        production147_observer.install(c, fleet)\n")
    marker = f"modules.append(transition_v{generation})"
    line, = [s for s in source.splitlines() if s.strip() == marker]
    source = replace_one(source, line + "\n", line + "\n" + line.replace(f"transition_v{generation}", "production147_observer") + "\n")
    compile(source, "status_cycle.py", "exec")
    return source


def project_members(files, package, seal, lifted_cycle, producer=None):
    """Return a two-member overlay for the caller's single next numbered writer package.

    files are the original sealed {name: (bytes, mode)}. lifted_cycle is the
    caller's result of stage_next_hourly170_cadence.lift on that parent.
    """
    number = version(package)
    need(sha256(seal).hexdigest() == package["sha256"], "changed parent seal")
    parent = json.loads(seal)
    need(parent["destination"] == str(Path(package["path"]).parent), "foreign parent writer directory")
    members = parent["members"]
    need(len(members) == len(files) == len({r["name"] for r in members})
         and "production147_observer.py" not in files, "incomplete or repeated parent package")
    for row in members:
        body, mode = files[row["name"]]
        need(len(body) == row["bytes"] and sha256(body).hexdigest() == row["sha256"]
             and mode == int(row["mode"], 8), "different parent member " + row["name"])
    need(f"transition_v{number+1}.validate(globals(), ready, receipt)" in lifted_cycle,
         "missing next transition in writer")
    source = observer_source(producer if producer is not None else (HERE / "production_launch.py").read_bytes())
    compile(source, "production147_observer.py", "exec")
    return {"status_cycle.py": (patch_cycle(lifted_cycle, number+1).encode(), files["status_cycle.py"][1]),
            "production147_observer.py": (source.encode(), 0o444)}


def pinned(ref):
    path = Path(ref["path"])
    need(path.resolve(strict=True) == path, "indirect writer reference")
    data = path.read_bytes()
    need(sha256(data).hexdigest() == ref["sha256"], "changed writer receipt " + str(path))
    return data


def new_transition(number, owner, active, package):
    return f"""from datetime import datetime, timezone
from pathlib import Path
from evidence import BASE, bound, checked, need
from transition import clock
import adopt167_169
import production147_observer as route
import transition_v{number} as prior

OWNER = {owner!r}
PACKAGE = {package!r}
READY = {active["ready"]["sha256"]!r}
PROFILE = {PROFILE!r}
V{number}_SHA = OWNER['sha256']
V{number}_SEAL = PACKAGE['sha256']
assembly = prior.assembly


def publisher172():
    import publication172
    return publication172.sample(datetime.now(timezone.utc))


def native_assignments(fleet):
    active, closed = prior.native_assignments(fleet)
    native = route.live()
    if native is not None:
        unit = route.UNIT
        need(unit not in active and unit not in closed, 'duplicate 147 native owner during handoff')
        active[unit] = dict(unit=unit, iid=native['producer_invocation_id'],
                            pid=native['unit']['MainPID'], intent=native['held_owner'])
    elif route.PERMIT.exists() and route.HELD.exists():
        import json
        held = checked(bound(route.HELD))
        actor = held['actor']
        iid = actor['invocation']
        raw = route.command('/usr/bin/journalctl', '-q', '--no-pager', '-o', 'json', '-n', '1',
                            '_PID=1', 'UNIT=' + route.UNIT, 'INVOCATION_ID=' + iid,
                            'MESSAGE_ID=7ad2d189f7e94e70a38c781354912448')
        event = json.loads(raw)
        need(unit_absent() and actor['unit'] == route.UNIT and event['UNIT'] == route.UNIT
             and event['INVOCATION_ID'] == iid and event['_PID'] == '1'
             and event['MESSAGE_ID'] == '7ad2d189f7e94e70a38c781354912448',
             '147 transition lacks the original successful unit exit')
        closed[route.UNIT] = iid
    return active, closed


def unit_absent():
    state = route.properties(route.UNIT, route.OWNER_FIELDS)
    return state['Id'] == route.UNIT and state['ActiveState'] in ('inactive', 'failed') and state['MainPID'] == '0' and not state['ControlGroup']


def ready(api, head, seal):
    latest = max(BASE.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'), key=lambda p:p.stat().st_mtime_ns)
    owner = checked(OWNER)
    incoming = checked(owner['ready'])
    old = Path(PACKAGE['path']).parent
    current = api['CURRENT'].parent
    need(head == bound(latest) and owner['new']['program'] == str(old/'status_cycle.py')
         and owner['ready']['sha256'] == READY and incoming['package'] == PACKAGE
         and 'production147_profile' not in incoming and checked(PROFILE)['epoch'] == 147
         and not route.PERMIT.exists() and not route.HELD.exists() and unit_absent(),
         'epoch 147 first enrollment parent or vacancy changed')
    fleet = checked(head)
    protected, closed = native_assignments(fleet)
    cfg, timer = fleet['sole_next_observer'], fleet['sole_next_timer']
    sample = clock(api, fleet, api['sealed'](cfg), timer, cfg)
    copies = {{k:bound(current/Path(v['path']).name) for k,v in incoming.items()
              if k != 'package' and isinstance(v,dict) and 'path' in v and Path(v['path']).parent == old}}
    receipts = dict(protected_167_publisher=adopt167_169.current(fleet))
    if 'publication172' in incoming:
        receipts['protected_172_publisher'] = publisher172()
    return incoming | copies | receipts | dict(package=seal, old_owner=OWNER, fleet=head, config=cfg, timer=timer,
        completed_sample=sample, production147_profile=PROFILE, production147_observer=bound(current/'production147_observer.py'),
        protected_private_assignments=protected, terminal_private_invocations=closed, epoch167_assembly_owner=assembly.owner_binding())


def validate(api, proposed, seal):
    fresh = ready(api, proposed['fleet'], seal)
    need(fresh == proposed or proposed['completed_sample'] is None and fresh['completed_sample'] is not None
         and dict(fresh, completed_sample=None) == proposed, '147 handoff clock or ownership changed')
"""


def derive(files, owner, active, ready, revision, *, lift=None):
    """Build the complete writer file map in memory, without issuing a reservation."""
    need(json.loads(pinned(owner)) == active and json.loads(pinned(active["ready"])) == ready
         and active["producer_mutations"] is False and "production147_profile" not in ready
         and re.fullmatch("[0-9a-f]{40}", revision), "different or repeated 147 writer enrollment")
    package = ready["package"]
    number = version(package)
    next_number = number + 1
    old = Path(package["path"]).parent
    target = old.with_name(f"tools-cold168-retry5-failed166-v{next_number}-entry146")
    need(Path(owner["path"]) == old.parent/f"FAILED166_CADENCE_V{number}_ACTIVE.json"
         and active["new"]["program"] == str(old/"status_cycle.py"), "owner and parent version differ")
    if lift is None:
        import sys
        shared = str(HERE.parent / "horizon_epoch170_checkpoint_suffix")
        if shared not in sys.path:
            sys.path.insert(0, shared)
        sys.path.insert(0, str(HERE.parent / "horizon_epoch143_bounded_entry_20261126_v1/writer"))
        from stage_next_hourly170_cadence import lift
    def source(name):
        return files[name][0].decode()

    cycle = lift(source("status_cycle.py"), number, next_number)
    changes = project_members(files, package, pinned(package), cycle)
    def add(name, body):
        compile(body, name, "exec")
        changes[name] = (body.encode(), files.get(name, (None, 0o444))[1])
    add(f"transition_v{next_number}.py", new_transition(number, owner, active, package))
    old_owner = ready["old_owner"]
    old_ready = json.loads(pinned(json.loads(pinned(old_owner))["ready"]))
    pattern = rf"(cutover|[vV])({number-1}|{number})(?!\d)"
    cut = re.sub(pattern, lambda m: m[1] + str(int(m[2])+1), source(f"cutover{number}.py"))
    for key, value in (("OLD", old), ("NEW", target)):
        cut, count = re.subn("^"+key+" = BASE / [^\n]+", key+" = BASE / "+repr(value.name), cut, flags=re.M)
        need(count == 1, "ambiguous cutover name")
    cut = replace_one(cut, old_ready["package"]["sha256"], package["sha256"])
    cut = replace_one(cut, old_owner["sha256"], owner["sha256"])
    if "publication172" in ready:
        prefix = f"publication167=transition_v{next_number}.adopt167_169.current(fleet)"
        added = f"publication172=transition_v{next_number}.publisher172()"
        if added not in cut:
            cut = replace_one(cut, prefix, added + ", " + prefix)
    add(f"cutover{next_number}.py", cut)
    for member, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        text = source(member)
        anchor = repr(old.name) + ")"
        need(text.count(anchor) == count, "different writer lineage in " + member)
        add(member,text.replace(anchor, repr(old.name)+", "+repr(target.name)+")"))
    out = {name: data for name, data in files.items() if name != "SHA256SUMS"}
    history = json.loads(source("SOURCE.json"))
    history.update(source_commit=revision, previous_writer=owner, previous_package=package,
                   production147_profile=PROFILE, production147_launch_sha256=PRODUCER_SHA, changed=sorted(changes))
    out.update(changes)
    out["SOURCE.json"] = (json.dumps(history, indent=2, sort_keys=True).encode()+b"\n", 0o444)
    return target, out
