"""Exercise the parked V83 cutover with an active adjacent 170 and preserve both writer packages."""
import argparse
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fifth162_writer as writer
import repair_v82_169_projection as parked
from fixture_writer_cutover import exercise
from following_prepare import git, need, read, reference, save, seal

OLD = parked.V82
NEW = OLD.with_name("tools-cold168-retry5-failed166-v83-entry146")
ORIGINAL = "6b13bcb7434ed8b3585acfa4e1cec51f12ef55cdf9963f103bc1d970bcc80586"
OWNER = dict(path=str(NEW.parent/"FAILED166_CADENCE_V82_ACTIVE.json"),
             sha256="3730751c221aa5103786dc341352ecbe9600a9f3dc630a1bef6c7ad1105b4545")
REGISTERED = dict(path=str(parked.stage.PRICES/"issued-price-v48/deployment-seal-receipt.json"),
                  sha256="f0f66395c4f8e3a27546df8fc53e28dc932234faadba155d3265e25e937159ea")
PRICE = dict(path=str(parked.stage.PRICES/"issued-price-v49/deployment-seal-receipt.json"),
             sha256="5760f4c2086f752561d3380daef7fe0dd6c5bede8e859c12dc5737976a149de1")
FLEET = dict(path=str(parked.stage.ROOT/"root171808-live166167170-20261128-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
             sha256="16874a5291f3aa69da2afcdb26384714edced78b6be54aa1ed3202b90cc6f26b")
FIRST_REV = "60afe7388ec6239940c9d8b0bfa7f3391562e22c"
FIRST_QUALIFIED = dict(path=str(writer.scope.run.BASE/f"FIFTH162_REGISTRATION_QUALIFIED_{FIRST_REV}.json"),
                       sha256="e2d661ca4935f4685ba0d8c544c7fc0a542d83b4965bdf64d4ba09994c8cc399")
LIVE = "horizon-qualify-170-from-73780397-ram-20261128-v1.service"
LIVE_IID = "3b885e6027b5423f9f4edc946f705304"
CLOSED = "horizon-qualify-169-from-73259077-20261128-v1.service"
CLOSED_IID = "06c73ab4de3142cc861bc9a8415c791c"


def sources():
    rev = parked.origin()
    repo = HERE.parents[1]
    for path in (Path(__file__).resolve(), HERE/"fifth162_writer.py", HERE/"fifth162_transition.py"):
        need(git(repo,"show",rev+":"+str(path.relative_to(repo))) == path.read_bytes(), "unpublished "+path.name)
    return rev


def source_members(rev):
    import fifth162_turnover as issuer
    original_proof = issuer.qualified(FIRST_QUALIFIED,parked.P47,OWNER,FIRST_REV)
    need(issuer.signature(reference(NEW/"deployment-seal-receipt.json")) == original_proof["writer_members"],
         "parked writer differs from its accepted candidate")
    files = parked.read_package(NEW, ORIGINAL)
    name = "transition_v58.py"
    old, mode = files[name]
    files[name] = writer.preceding_170_transition(old.decode()).encode(), mode
    body, mode = files["SOURCE.json"]
    record = json.loads(body)
    need(record["preceding_writer"] == OWNER and record["source_commit"] == FIRST_REV
         and record["interface"] == writer.scope.INTERFACE, "foreign fifth writer")
    owner = read(OWNER)
    transition = writer.transition(OWNER,record["preceding_package"],owner["ready"]["sha256"],82)
    files["transition_v83.py"] = transition.encode(), files["transition_v83.py"][1]
    record["handoff_repair"] = dict(source_commit=rev, previous_seal=ORIGINAL,
                                    changed_members=[name,"transition_v83.py"])
    files["SOURCE.json"] = (json.dumps(record,indent=2)+"\n").encode(), mode
    return files


def current_price():
    import fifth162_turnover as issuer
    parent = Path(REGISTERED["path"]).parent
    version, current = parked.stage.recent(parked.stage.PRICES, r"issued-price-v([1-9][0-9]*)", True)
    need(version == 49 and parked.stage.frozen(current/"deployment-seal-receipt.json") == PRICE,
         "current shared price advanced beyond the registered V49 handoff")
    before = parked.read_package(parent,REGISTERED["sha256"])
    after = parked.read_package(current,PRICE["sha256"])
    original_proof = issuer.qualified(FIRST_QUALIFIED,parked.P47,OWNER,FIRST_REV)
    need(issuer.signature(REGISTERED) == original_proof["price_members"], "V48 differs from the accepted 162 registration")
    old, new = (json.loads(s["SOURCE.json"][0]) for s in (before,after))
    info, _ = writer.scope.contract()
    fields = dict(fifth162_interface=writer.scope.INTERFACE, fifth162_operator=info["provider"],
                  fifth162_kernel=info["kernel_qualification"], fifth162_previous=writer.scope.PREVIOUS)
    need(new["prior_shared_price"] == REGISTERED and all(old[k] == new[k] == v for k,v in fields.items())
         and all(before[n] == after[n] for n in ("fifth162_peer.py","fifth162_price.py","fifth162_runways.py"))
         and old["successor169_interface"] == new["successor169_interface"] and
         old["adjacent_hourly170_interface"] == new["adjacent_hourly170_interface"] and
         old["third143_contract_sha256"] == new["third143_contract_sha256"],
         "current provider no longer carries the exact registered routes")
    return dict(original_qualification=FIRST_QUALIFIED,registered=REGISTERED,current=PRICE,retained=fields)


def check_projection(fleet):
    package = runpy.run_path(str(NEW/"status_cycle.py"))
    import transition_v58
    receiver = package["transition_v82"].route
    project = transition_v58.before_adjacent_170
    config = read(fleet["sole_next_observer"])
    row = fleet[receiver.FIELD]
    need(row["phase"] == "worker" and row["actor"]["producer_invocation_id"] == LIVE_IID and
         row["guard"]["plan"] == read(row["release"])["guard_plan"], "different guarded 170")
    projected = project(fleet, config)
    expected = [item for item in config["diagnostic_replays"] if item != row["observer_config"]]
    need(projected == dict(config, diagnostic_replays=expected) and
         len(expected)+1 == len(config["diagnostic_replays"]), "projection changed other observers")
    older = read(parked.EXPECTED)
    old_config = read(older["sole_next_observer"])
    need(project(older,old_config) == old_config, "absent successor removed an assignment")
    rejected = {}
    for case in ("duplicate", "unknown", "wrong-invocation", "unregistered", "duplicate-diagnostic"):
        bad, cfg = deepcopy(fleet), deepcopy(config)
        selected, = [r for r in cfg["diagnostic_replays"] if r["producer_unit"] == LIVE]
        actual, = [r for r in bad["actual_active_private_diagnostics"] if r["unit"]["Id"] == LIVE]
        if case == "duplicate":
            cfg["diagnostic_replays"].append(deepcopy(selected))
        elif case == "unknown":
            cfg["diagnostic_replays"].append(dict(selected, producer_unit="unknown-170.service"))
        elif case == "wrong-invocation":
            selected.update(expected_producer_invocation_id="0"*32, expected_controller_invocation_id="0"*32)
            actual["observer_config"] = bad[receiver.FIELD]["observer_config"] = deepcopy(selected)
        elif case == "unregistered":
            bad[receiver.FIELD] = None
        else:
            bad["actual_active_private_diagnostics"].append(deepcopy(actual))
        try:
            project(bad, cfg)
        except ValueError as error:
            rejected[case] = str(error)
    need(len(rejected) == 5, "foreign observer accepted by the ancestor projection")
    return dict(rejected=rejected, preserved_other_assignments=expected, config=fleet["sole_next_observer"],
                actor=row["actor_ref"], grant=row["release"], guard=row["guard"], prior_fleet=parked.EXPECTED)


def live_proposal(head, receipt):
    command = [sys.executable, "-IB", str(NEW/"status_cycle.py"), "--check-v83-handoff", head["path"], head["sha256"]]
    proposal = json.loads(subprocess.check_output(command, text=True, timeout=120))
    need(proposal["package"] == receipt and proposal["old_owner"] == OWNER and proposal["fleet"] == head and
         proposal["fifth162_interface"] == writer.scope.INTERFACE and
         proposal["fifth162_predecessor"] == writer.scope.PREVIOUS, "wrong V83 handoff")
    return proposal


def qualify(root, rev):
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"), "use a private mount namespace")
    who = parked.incumbent(OLD,NEW,OWNER,PRICE)
    fleet = read(FLEET)
    members = parked.stage.persist_members(root/"sources",source_members(rev),OLD)
    original_inode = parked.dir_identity(NEW)
    candidate, retained = parked.mounts(root,NEW)
    receipt = seal(NEW,members,root/"REPAIR_PLAN.json")
    need(candidate.samefile(NEW) and read(receipt)["destination"] == str(NEW), "different canonical candidate")
    before = read(reference(retained/NEW.name/"deployment-seal-receipt.json"))
    after = read(receipt)
    def signatures(package):
        return {m["name"]:(m["sha256"],m["mode"]) for m in package["members"]}
    old, new = signatures(before), signatures(after)
    changed = sorted(k for k in old if old[k] != new[k])
    need(old.keys() == new.keys() and changed == ["SOURCE.json","transition_v58.py","transition_v83.py"],
         "unexpected writer member")
    checked = check_projection(fleet)
    proposed = live_proposal(FLEET,receipt)
    active = proposed["protected_private_assignments"]
    closed = proposed["terminal_private_invocations"]
    need(active[LIVE]["iid"] == LIVE_IID and active[LIVE]["intent"] == checked["actor"] and
         CLOSED not in active and closed[CLOSED] == CLOSED_IID and LIVE not in closed,
         "lost current 170 producer or 169 terminal")
    handoff = save(root/"QUALIFIED_HANDOFF.json",proposed)
    end_to_end = exercise(root,handoff,who,OLD,NEW,parked.stage.LOCK,FLEET)
    return save(root/"QUALIFIED.json",dict(revision=rev,incumbent=OWNER,incumbent_writer=who,price=PRICE,
        parked=ORIGINAL,parked_inode=original_inode,candidate_inode=parked.dir_identity(candidate),
        staged_path=str(candidate),candidate=receipt,plan=reference(root/"REPAIR_PLAN.json"),handoff=handoff,
        checked=checked,price_lineage=current_price(),end_to_end=end_to_end,changed=changed,activated=False,launched=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("qualify","install","ready"))
    parser.add_argument("--qualified-sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "root operations context required")
    os.umask(0o077)
    rev = sources()
    root = writer.scope.run.BASE / ("v83-170-projection-"+rev)
    root.mkdir(mode=0o700,exist_ok=True)
    parked.dir_identity(root)
    with parked.stage.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current_price()
        if args.mode == "qualify":
            result = qualify(root,rev)
        elif args.mode == "install":
            result = parked.install(rev,args.qualified_sha256,root=root,old=OLD,new=NEW,owner_ref=OWNER,price=PRICE,source=ORIGINAL)
        else:
            proof = read(dict(path=str(root/"QUALIFIED.json"),sha256=args.qualified_sha256))
            installed = read(reference(root/"INSTALLED.json"))
            parked.incumbent(OLD,NEW,OWNER,PRICE)
            need(installed["qualification"] == reference(root/"QUALIFIED.json") and
                 reference(NEW/"deployment-seal-receipt.json") == installed["candidate"] == proof["candidate"],
                 "unqualified live package")
            latest = max(parked.stage.ROOT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns)
            result = save(root/f"HANDOFF_{time.time_ns()}.json",live_proposal(reference(latest),proof["candidate"]))
    print(json.dumps(result, sort_keys=True),flush=True)


if __name__ == "__main__":
    main()
