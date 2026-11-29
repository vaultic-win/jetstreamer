"""Bind the sixth epoch 162 grant to the epoch 169 borrower in the actual priced roster."""
import inspect
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]
import sixth162_operator as op
from checkpoint169_registration import frozen, need, read
from following_prepare import git

BASELINE = dict(path=str(op.INTERFACE_FILE), sha256="61bf822b3cd2363e6dc5c842cb9f0e3c764dce7e12d6b95b97f4b9836744568b")
PACKAGE = op.BASE / "operator-54-v3"
INTERFACE_FILE = op.BASE / "INTERFACE_54_v3.json"


def current_release(layout, post):
    latest = max(layout.RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    whole = post["whole_roster"]
    layout.need(layout.pinned(latest)[1] == post["fleet"] == whole["fleet"], "epoch 162 quote belongs to a superseded fleet")
    peer = post["peers"]["169"]
    invocation = peer["invocation_id"]
    phase = peer["phase"]
    observed = [r for r in whole["base_169"]["native"]["observed_actors"] if r["epoch"] == 169]
    expected = [] if phase == "terminal" else [dict(epoch=169, unit=peer["unit"], invocation_id=invocation)]
    layout.need(observed == expected, "the epoch 169 native census changed before the 162 grant")
    owners = []
    for name, account in whole.items():
        if "_169_" not in name or not name.endswith("_accounting") or not account.get("owner"):
            continue
        owner = account["owner"]
        if owner["invocation_id"] != invocation:
            continue
        layout.need(account["charged"] and account["writer_enrolled"] and account["phase"] == phase
                    and owner["phase"] == phase and owner["epoch"] == 169 and owner["unit"]["Id"] == peer["unit"]
                    and owner["actor"] == peer["held"] and owner["lease"] == peer["lease"]
                    and owner["guard_plan"] == peer["guard_plan"], "different charged epoch 169 owner")
        owners.append(owner)
    layout.need(owners and all(o == owners[0] for o in owners), "missing or ambiguous epoch 169 borrower")
    current = layout.manager(peer["unit"])
    if phase == "terminal":
        layout.need(owners[0]["terminal"] and current["ActiveState"] in ("inactive", "failed")
                    and current["MainPID"] == "0" and not current["ControlGroup"] and not current["Job"],
                    "epoch 169 terminal has an active borrower")
    else:
        layout.need(phase in ("held", "bootstrap", "worker") and current["InvocationID"] == invocation
                    and current["MainPID"] == owners[0]["unit"]["MainPID"] and current["ActiveState"] == "active"
                    and not current["Job"], "epoch 169 crossed its charged invocation")


def prepare():
    need(os.geteuid() == 0 and __debug__, "use the private operator control")
    os.umask(0o077)
    repo = HERE.parents[1]
    relative = str(Path(__file__).resolve().relative_to(repo))
    revision = git(repo, "log", "-1", "--format=%H", "HEAD", "--", relative).decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(git(repo, "show", revision + ":" + relative) == Path(__file__).read_bytes(), "unpublished sixth release check")
    info = read(BASELINE)
    need(info["scope"] == op.SCOPE and info["provider"] == frozen(op.PKG / "deployment-seal-receipt.json")
         and info["reader"] == frozen(op.PKG / "status162.py"), "different sixth operator")
    source = read(info["provider"])
    layout = runpy.run_path(str(op.PKG / "layout.py"))
    stage = op.BASE / "sixth-operator-source-v3"
    stage.mkdir(mode=0o700, exist_ok=True)
    entries = {}
    for member in source["members"]:
        name = member["name"]
        if not name.endswith(".py"):
            continue
        path = op.PKG / name
        need(frozen(path)["sha256"] == member["sha256"], "unsealed sixth source " + name)
        body = path.read_text()
        if name in ("layout.py", "status162.py"):
            body = op.exact(body, op.PKG.name, PACKAGE.name)
        elif name == "fifth162_gate_census.py":
            marker = "\ndef current_release(layout, post):"
            need(body.count(marker) == 1 and 'whole["checkpoint_169_73265924_third_accounting"]["owner"]' in body,
                 "unexpected predecessor borrower check")
            body = body[:body.index(marker)] + "\n\n" + inspect.getsource(current_release)
        compile(body, name, "exec")
        layout["save"](stage / name, body.encode(), 0o444)
        entries[name] = (stage / name, 0o444)
    origin = stage / "ORIGIN.json"
    layout["save"](origin, dict(revision=revision, previous=BASELINE, prior_operator=info["provider"],
                                previous_collection=info["previous_collection"], scope=op.SCOPE))
    entries[origin.name] = (origin, 0o444)
    seal = op.seal(entries, PACKAGE, layout["save"], plan_root=op.BASE)
    observer = runpy.run_path(str(PACKAGE / "status162.py"))
    native = observer["api"]()
    need(native.PKG == PACKAGE and native.GATE == layout["GATE"] and native.GUARD == layout["GUARD"]
         and native.scope() == layout["scope"]() and native.sources() == layout["sources"]()
         and native.profile(36) == layout["profile"](36)
         and frozen(PACKAGE / "held162_outcome.py")["sha256"] == frozen(op.PKG / "held162_outcome.py")["sha256"],
         "sixth release amendment changed the qualified gate, guard or projections")
    return layout["save"](INTERFACE_FILE, dict(info, provider=seal, reader=frozen(PACKAGE / "status162.py"),
                           prior_operator_interface=BASELINE, operator_revision=revision), 0o400)


if __name__ == "__main__":
    print(json.dumps(prepare(), sort_keys=True), flush=True)
