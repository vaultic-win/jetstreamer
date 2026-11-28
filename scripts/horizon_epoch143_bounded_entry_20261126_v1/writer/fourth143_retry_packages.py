"""Attach the pre-permit retry to the current shared Anza price and cadence."""
import ast
import json
from pathlib import Path
import re

from fourth143_operator import once
from fourth143_retry import ATTEMPT, DRAIN, account, guard, observer
from stage_next_hourly170_cadence import lift
from following_prepare import need

OPERATOR = {
    "path": str(ATTEMPT / "operator-v2/deployment-seal-receipt.json"),
    "sha256": "911957632dff198975b9e9d5c7b3f607b48d01207b845de4776cfdec87399f20",
}


def mode_of(files, name):
    return files[name][1] if name in files else 0o444


def encode(body):
    return (json.dumps(body, sort_keys=True, indent=2) + "\n").encode()


def price_members(files, parent, destination, operator, revision):
    need(operator == OPERATOR and parent != destination, "different 143 retry deployment")
    result = {
        name: (raw.replace(bytes(parent), bytes(destination)) if name.endswith(".py") else raw, mode)
        for name, (raw, mode) in files.items() if name != "SHA256SUMS"
    }
    name = "fourth143_account.py"
    body = account(result[name][0].decode())
    body = once(body, "from hashlib import file_digest", "from hashlib import file_digest, sha256")
    body = once(body, "    same(early,later)\n", f"""    same(early,later)
    if prospective or later is not None:
        writer = read(whole["writer"])
        ready = read(writer["ready"])
        need(ready["fourth_hourly143_retry_operator"] == {operator!r}
             and ready["fourth_hourly143_unreleased_predecessor"] == DRAIN,
             "live writer has not enrolled the fourth 143 retry")
""")
    # The active owner file is writable by root under the cadence lock.
    # Its hashed bytes are already verified by the full provider's current-owner check.
    body = once(body, '        writer = read(whole["writer"])',
                '''        path = Path(whole["writer"]["path"])
        before = path.lstat()
        raw = path.read_bytes()
        after = path.lstat()
        need(before.st_uid == 0 and before.st_nlink == 1 and not before.st_mode & 0o022
             and path.resolve() == path and before.st_ino == after.st_ino
             and before.st_ctime_ns == after.st_ctime_ns and before.st_size == len(raw)
             and sha256(raw).hexdigest() == whole["writer"]["sha256"],
             "writer owner changed during retry quote")
        writer = json.loads(raw)''')
    changes = {name: body, "fourth143_guard.py": guard(result["fourth143_guard.py"][0].decode())}
    for label, text in changes.items():
        ast.parse(text, filename=label)
        result[label] = (text.encode(), mode_of(files, label))
    data = json.loads(result["SOURCE.json"][0])
    data["fourth_hourly143_retry"] = dict(source=revision,operator=operator,drain=DRAIN)
    result["SOURCE.json"] = (encode(data), mode_of(files, "SOURCE.json"))
    return result


def transition(before, owner, package, ready, operator):
    after = before + 1
    return f'''"""Carry the existing native owners into the fourth 143 retry observer."""
from pathlib import Path
from evidence import BASE, bound, checked, need
from transition import clock
import transition_v{before} as prior
import fourth_hourly143 as route

V{before}_OWNER = {owner!r}
V{before}_PACKAGE = {package!r}
V{before}_SHA = V{before}_OWNER["sha256"]
V{before}_SEAL = V{before}_PACKAGE["sha256"]
PREDECESSOR_READY = {ready!r}
OPERATOR = {operator!r}
DRAIN = {DRAIN!r}
assembly = prior.assembly


def native_assignments(fleet):
    return prior.native_assignments(fleet)


def ready(api, head, seal):
    current = api["CURRENT"].parent
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    owner = checked(V{before}_OWNER)
    previous = checked(owner["ready"])
    old = Path(V{before}_PACKAGE["path"]).parent
    need(head == bound(latest) and owner["ready"] == PREDECESSOR_READY
         and owner["new"]["program"] == str(old / "status_cycle.py")
         and previous["package"] == V{before}_PACKAGE, "different retry writer parent")
    fleet = checked(head)
    retained = checked(DRAIN)
    live, closed = native_assignments(fleet)
    need(checked(OPERATOR)["destination"] == str(Path(OPERATOR["path"]).parent)
         and retained["cgroup_drained"] and retained["permit_absent"] and retained["output_absent"]
         and not retained["resource_credit_bytes"] and route.PROFILE.unit not in live
         and closed.get(route.PROFILE.unit, retained["invocation"]) == retained["invocation"]
         and not (route.PROFILE.base / "HELD_OWNER.json").exists(), "fourth 143 prior attempt is not fully drained")
    cfg, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](cfg), timer, cfg)
    refs = {{key: bound(current / Path(value["path"]).name) for key, value in previous.items()
            if key != "package" and isinstance(value, dict) and "path" in value and Path(value["path"]).parent == old}}
    return previous | refs | dict(package=seal, old_owner=V{before}_OWNER, fleet=head, config=cfg, timer=timer,
        completed_sample=sample, protected_private_assignments=live, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), fourth_hourly143_retry_operator=OPERATOR,
        fourth_hourly143_unreleased_predecessor=DRAIN)


def validate(api, proposed, seal):
    expected = ready(api, proposed["fleet"], seal)
    need(expected == proposed or proposed["completed_sample"] is None and expected["completed_sample"] is not None
         and dict(expected, completed_sample=None) == proposed, "V{after} guard or cadence changed")
'''


def writer_members(files, owner, active, prior_ready, before, audit, operator):
    need(operator == OPERATOR and active["ready"]["path"].endswith(f"V{before}_READY.json"),
         "different authorized retry writer parent")
    after = before + 1
    package = prior_ready["package"]
    old = Path(package["path"]).parent
    dest = old.with_name(f"tools-cold168-retry5-failed166-v{after}-entry146")
    previous = prior_ready["old_owner"]
    cut = files[f"cutover{before}.py"][0].decode()
    cut = re.sub(r"(cutover|[vV])(" + str(before - 1) + "|" + str(before) + ")",
                 lambda m: m[1] + str(int(m[2]) + 1), cut)
    for label, path in (("OLD", old), ("NEW", dest)):
        cut, count = re.subn("^" + label + r" = BASE / [^\n]+", label + " = BASE / " + repr(path.name), cut, flags=re.M)
        need(count == 1, "unknown " + label + " writer location")
    line = next(line for line in cut.splitlines() if line.startswith("ORIGINAL_SEAL = "))
    cut = once(cut, line, "ORIGINAL_SEAL = " + repr(package["sha256"]))
    cut = once(cut, previous["sha256"], owner["sha256"])
    line = next(line for line in cut.splitlines() if line.startswith("AUDIT_PROVIDER = "))
    cut = once(cut, line, "AUDIT_PROVIDER = " + repr(audit))
    changes = {
        "status_cycle.py": lift(files["status_cycle.py"][0].decode(), before, after),
        f"transition_v{after}.py": transition(before, owner, package, active["ready"], operator),
        f"cutover{after}.py": cut,
        "fourth_hourly143.py": observer(files["fourth_hourly143.py"][0].decode()),
        "fourth143_guard.py": guard(files["fourth143_guard.py"][0].decode()),
    }
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        text = files[name][0].decode()
        anchor = repr(old.name) + ")"
        need(anchor in text, "missing accepted parent in " + name)
        changes[name] = text.replace(anchor, repr(old.name) + ", " + repr(dest.name) + ")")
    result = {name: contents for name, contents in files.items() if name != "SHA256SUMS"}
    for name, text in changes.items():
        ast.parse(text, filename=name)
        result[name] = (text.encode(), mode_of(files, name))
    return dest, result
