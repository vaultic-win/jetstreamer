"""Derive the staged epoch 167 successor from the exact current paired cadence."""
import json
from pathlib import Path
import re

import enroll_current167 as enrollment
from enroll167 import member, once
from standalone167 import HERE, latest_fleet, need, read, shared
from derive143_bootstrap_retry import read_package
from stage_next_hourly170_cadence import lift

KEY = "publication167_current_reader"


def derive(current, revision, registration):
    pv, pdir, pseal, wv, owner, active, inherited = current
    old = Path(inherited["package"]["path"]).parent
    pnew = pdir.with_name(f"issued-price-v{pv+1}")
    wnew = old.with_name(f"tools-cold168-retry5-failed166-v{wv+1}-entry146")
    archived_price = read_package(pdir, pseal["sha256"])
    archived_writer = read_package(old, inherited["package"]["sha256"])
    history = json.loads(archived_price["SOURCE.json"][0])
    need(history["publication167"]["operator"] == inherited["publication167"]["operator"] == enrollment.OPERATOR_SEAL
         and KEY not in history and "publication167_original" not in inherited,
         "different price and cadence epoch 167 owners")
    history.update(revision=revision, prior_shared_price=pseal)
    price = {name: (body.replace(bytes(pdir), bytes(pnew)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in archived_price.items() if name != "SHA256SUMS"}
    member(price, "SOURCE.json", json.dumps(history, sort_keys=True, indent=2) + "\n")

    writer = {name: value for name, value in archived_writer.items() if name != "SHA256SUMS"}
    member(writer, "status_cycle.py", lift(writer["status_cycle.py"][0].decode(), wv, wv+1))
    path = f"cutover{wv+1}.py"
    cutover = re.sub(rf"(cutover|[vV])({wv-1}|{wv})(?!\d)", lambda match: match[1] + str(int(match[2])+1),
                     writer[f"cutover{wv}.py"][0].decode())
    earlier = read(read(inherited["old_owner"])["ready"])["package"]
    cutover = once(cutover, earlier["sha256"], inherited["package"]["sha256"])
    cutover = once(cutover, inherited["old_owner"]["sha256"], owner["sha256"])
    member(writer, path, cutover)

    transition = (HERE / "transition_current167.py").read_text()
    transition = once(transition, "import transition_previous as prior", f"import transition_v{wv} as prior")
    for name, value in (("OWNER", owner), ("PACKAGE", inherited["package"]), ("READY_SHA", active["ready"]["sha256"])):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    transition += f"\nV{wv}_SHA = OWNER['sha256']\nV{wv}_SEAL = PACKAGE['sha256']\n"
    member(writer, f"transition_v{wv+1}.py", transition)
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        body = writer[name][0].decode()
        anchor = repr(old.name) + ")"
        need(body.count(anchor) == count, "different existing writer allowlist " + name)
        member(writer, name, body.replace(anchor, repr(old.name) + ", " + repr(wnew.name) + ")"))
    member(writer, "SOURCE.json", json.dumps(dict(source_commit=revision, preceding_writer=owner,
           preceding_package=inherited["package"], preserved_price=pseal, **{KEY: registration}),
           sort_keys=True, indent=2) + "\n")
    return (pnew, old, wnew), enrollment.price(price, registration), enrollment.writer(writer, registration)
