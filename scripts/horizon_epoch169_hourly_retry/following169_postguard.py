"""Prepare the epoch 169 retry after the guarded refusal at slot 73,272,879."""
import json
import os
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import following169_registration as prior
from checkpoint169_registration import frozen, need, read
from checkpoint169_retry_price import change
from following_prepare import git
from second_interval import seal

OLD = prior.ROUTE
BASE = OLD.base.with_name("epoch169-from-73272879-20261128-v2")
PKG = BASE / "operator-48-v1"
UNIT = OLD.unit.replace("-v1.", "-v2.")
ALIAS = OLD.alias.removesuffix("-v1") + "-v2"
FIELD = OLD.field + "_postguard"
KEY = prior.KEY + "_postguard"
ACCOUNT = prior.ACCOUNT + "_postguard"
IID = "c573f4d2190c4a00aedd0c8ac581ad2d"
OLD_INTERFACE = dict(path=str(OLD.base / "INTERFACE_48.json"),
                     sha256="97968706fcc5b48f9baf48ea879c4bb7da5d11e76acb0976abe5f7c8c9e29a22")
CUSTODY_SHA = "3e6a829150d956e4628269a29885c4dfb62aeb4be4bc9e13ec7158c1c26b59eb"
CLOSURE = dict(path=str(OLD.base / "split-v1/UNRELEASED_GUARD_CLOSURE.json"),
               sha256="64dc6d15581c2fc11c000cca86d98bb214e056d986e19d9463da2e50a672c4c4")
GUARD_PROOF = dict(path=str(BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json"),
                   sha256="cdc5aaffdb076b9d88859eed366cd11d7108ba3190516af1f6d309c13a3cf3b9")
NATIVE = "efbbb00ca37b248dd46cf12228af27425268f2a5"


def move(text):
    return text.replace(OLD.base.name.removeprefix("epoch"), BASE.name.removeprefix("epoch")).replace(OLD.alias, ALIAS)


def previous_attempt():
    contract = prior.Contract(OLD_INTERFACE["sha256"], CUSTODY_SHA)
    info = contract.info
    need(contract.interface == OLD_INTERFACE and info["field"] == OLD.field,
         "different interval or successful checkpoint custody")
    status = SimpleNamespace(**runpy.run_path(info["reader"]["path"]))
    layout = status.api()
    ended = read(CLOSURE)
    need(ended["unit"] == layout.UNIT == OLD.unit and ended["invocation"] == IID and ended["no_grant"]
         and ended["enrollment"] == frozen(OLD.base / (prior.KEY.upper() + "_ENROLLMENT.json"))
         and not ended["canonical_writes"] and not ended["resource_credit_bytes"], "foreign unreleased invocation")
    helper = OLD.pkg / "held169_outcome.py"
    source = {m["name"]: m for m in read(info["provider"])["members"]}
    need(frozen(helper)["sha256"] == source[helper.name]["sha256"], "changed closed-gate reader")
    check = runpy.run_path(str(helper))["close"]
    need(check(layout, status, ended["held"], ended["lease"], ended["enrollment"], ended["pid1"]) == CLOSURE,
         "previous gate, guard, indexes or retained image changed")
    price = read(ended["observed_postguard"])
    lane = price["whole_roster"][prior.ACCOUNT + "_accounting"]
    evidence = price["whole_roster"]["fourth_hourly_143_accounting"]["geometry"]["evidence"]
    need(price["held_invocation"] == IID and not price["fits"] and price["home_margin"] > 0
         and price["ram_margin"] > 0 and lane["owner"]["actor"] == ended["held"] and lane["phase"] == "held"
         and price["guard_floor"] - lane["observed_floor"] == evidence == 64 << 20,
         "prior outcome is not the recorded held-floor refusal")
    return contract, layout, ended


def member(name, text, info, scope, native):
    text = move(text)
    if name == "layout.py":
        return change(change(text, info["scope"]["sha256"], scope["sha256"]), info["guard"]["sha256"], native["guard"]["sha256"])
    if name in ("launch.py", "status169.py"):
        text = text.replace(prior.KEY + "_", KEY + "_").replace(prior.ACCOUNT + "_", ACCOUNT + "_")
        text = text.replace(prior.KEY.upper() + "_ENROLLMENT", KEY.upper() + "_ENROLLMENT")
        text = text.replace("checkpoint-73272879-fleet-price-v1", "checkpoint-73272879-postguard-fleet-price-v1")
    if name == "status169.py":
        text = change(text, 'FIELD = "' + OLD.field + '"', 'FIELD = "' + FIELD + '"')
        point = '    end = l.bound(model["previous"])'
        text = change(text, point, f'''    closed = l.bound(model["unreleased_attempt"])
    failed_gate = fleet.get({OLD.field!r})
    l.need(failed_gate and failed_gate["phase"] == "terminal" and closed["no_grant"]
           and closed["invocation"] == failed_gate["producer_invocation_id"] == {IID!r}
           and closed["unit"] == failed_gate["unit"]["Id"] and closed["held"] == failed_gate["held_owner"]
           and closed["pid1"] == failed_gate["terminal"]
           and failed_gate["unreleased_guard_closure"] == model["unreleased_attempt"], "unclosed preceding 169 attempt")
''' + point)
    return text


def prepare(revision):
    need(os.geteuid() == 0 and __debug__, "validated root context required")
    repo = HERE.parents[1]
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__).resolve(), Path(prior.__file__), HERE / "checkpoint169_after_73272879.py"):
        need(git(repo, "show", revision + ":" + str(path.relative_to(repo))) == path.read_bytes(), "unpublished " + path.name)
    contract, layout, ended = previous_attempt()
    info = contract.info
    old = read(info["scope"])
    validated = read(GUARD_PROOF)
    need(validated["seal"] == frozen(BASE / "static-v1/deployment-seal-receipt.json")
         and read(frozen(BASE / "static-v1/SOURCE.json"))["source_commit"] == NATIVE
         and [r["exit"] for r in validated["cases"]] == [0, 1, 1, 1, 1, 1]
         and validated["hold"] == frozen(BASE / "static-v1/hold") and validated["guard"] == frozen(BASE / "static-v1/guard"),
         "different retry guard or gate")
    # Keep the original checkpoint list and source inodes. Only the gate, barrier and destination views move.
    profile = json.loads(move(json.dumps(old["profile"])))
    for row, previous in zip(profile["readonly_projections"], layout.sources(), strict=True):
        if previous["source"] == info["gate"]["path"]:
            row.update(source=validated["hold"]["path"], identity=layout.identity(validated["hold"]["path"]))
        elif previous["source"] != str(OLD.base / "barrier"):
            row["source"] = previous["source"]
    scope = dict(old, schema="horizon-private-169-checkpoint-73272879-postguard-v1", source_commit=revision, unit=UNIT,
                 profile=profile, unreleased_attempt=CLOSURE, unreleased_interface=OLD_INTERFACE,
                 first_hourly_gate=validated["hold"], first_hourly_guard=validated["guard"], native_source=NATIVE,
                 guard_deployment=validated["seal"], native_guard_validation=GUARD_PROOF)
    sr = layout.save(BASE / "SCOPE_48.json", scope, 0o400)
    stage = BASE / "operator-source-v1"
    stage.mkdir(mode=0o700, exist_ok=True)
    need(stage.resolve(strict=True) == stage and stage.stat().st_uid == 0 and not stage.stat().st_mode & 0o077,
         "untrusted operator stage")
    entries = {}
    for record in read(info["provider"])["members"]:
        name = record["name"]
        if not name.endswith(".py"):
            continue
        source = OLD.pkg / name
        need(source.parent == OLD.pkg and frozen(source)["sha256"] == record["sha256"], "changed prior operator " + name)
        text = member(name, source.read_text(), info, sr, validated)
        compile(text, name, "exec")
        layout.save(stage / name, text.encode())
        entries[name] = (stage / name, 0o444)
    need(set(entries) == {"layout.py","status169.py","launch.py","terminal_bank.py","close.py","held169_outcome.py"},
         "incomplete retry operator")
    layout.save(stage / "ORIGIN.json", dict(scope=sr, revision=revision, prior=OLD_INTERFACE,
                                            native=GUARD_PROOF, unreleased_attempt=CLOSURE))
    entries["ORIGIN.json"] = stage / "ORIGIN.json", 0o444
    deployed = seal(entries, PKG, layout.save, plan_root=BASE)
    new = SimpleNamespace(**runpy.run_path(str(PKG / "layout.py")))
    reader = runpy.run_path(str(PKG / "status169.py"))
    terminal = runpy.run_path(str(PKG / "terminal_bank.py"))
    plan = read(frozen(BASE / "static-proof-v1/exact.json"))
    need(new.scope() == scope and new.UNIT == UNIT == reader["api"]().UNIT == terminal["UNIT"] and reader["FIELD"] == FIELD
         and new.TIMER == UNIT.replace("qualify-", "guard-").replace(".service", ".timer")
         and new.PKG == PKG and new.DATA == BASE / "split-v1" and new.GUARDS == BASE / "guard-receipts"
         and new.ALLOW == BASE / "barrier/allow" and str(new.IMAGE) != ended["image_path"]
         and new.DONOR == layout.DONOR and new.DONOR_SHA == layout.DONOR_SHA and new.profile(44) == layout.profile(44)
         and new.guard_plan(plan["invocation_id"], plan["minimum_free_bytes"]) == plan
         and new.sources() == profile["readonly_projections"] and "--unit=" + UNIT in new.producer_argv(44, scope, new.sources()),
         "new gate, guard, mounted sources or accounting differ")
    return layout.save(BASE / "INTERFACE_48.json", dict(info, field=FIELD, unit=UNIT, scope=sr, provider=deployed,
                       reader=frozen(PKG / "status169.py"), held_outcome=frozen(PKG / "held169_outcome.py"),
                       gate=validated["hold"], guard=validated["guard"], guard_validation=GUARD_PROOF,
                       unreleased_attempt=CLOSURE, unreleased_interface=OLD_INTERFACE), 0o400)


if __name__ == "__main__":
    print(json.dumps(prepare(sys.argv[1])), flush=True)
