"""Qualify the parked V92 against both signed 162 fleet shapes and preserve both packages on exchange."""
import argparse
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_turnover as deploy
import following169_writer as writer
from following169_registration import Contract, KEY, ROUTE
import repair_v82_169_projection as parked
from fixture_writer_cutover import exercise
from following_prepare import git, need, read, reference, save, seal

ROOT = parked.stage.ROOT
OLD = parked.ROOT / "tools-cold168-retry5-failed166-v91-entry146"
NEW = parked.ROOT / "tools-cold168-retry5-failed166-v92-entry146"
ORIGINAL = "d7423b6a046043c1a91be7d66441905cbfae72304c433358f7d481aa195038a8"
OWNER = dict(path=str(parked.ROOT/"FAILED166_CADENCE_V91_ACTIVE.json"),
             sha256="213c1970dca11f2e4a49d0ac7605edd74fdd23b9308560433f7fb2e44a71e944")
PRICE = dict(path=str(parked.stage.PRICES/"issued-price-v59/deployment-seal-receipt.json"),
             sha256="4c57fd8ac780d6e2a8887b950d5eb073396fc12bcd64c91712c0006e476540ca")
FIRST_REV = "876576c85441a4f6d5cf5bf72ab492c2fd674f7c"
FIRST = dict(path=str(ROUTE.base/"CHECKPOINT169_REGISTRATION_QA_1795902362442674096.json"),
             sha256="c0b6cf370c7bd7fb4945cac7c4c77cea9253cf06a1240ed7832d41eb555d7d9d")
EARLY = dict(path=str(ROOT/"root211808-live166167170-20261128-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
             sha256="e487ab02f3ac310a9df9f4c327fdb109d8a445f9246547fd05eea0ed918fd97f")
RECORDED = dict(path=str(ROOT/"root214808-live166167170-20261128-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                sha256="7694e1c91da365474522a4a59baa3623e9619bd2836cb466ceaf2adfb7b4a2fe")
INTERFACE = "97968706fcc5b48f9baf48ea879c4bb7da5d11e76acb0976abe5f7c8c9e29a22"
TERMINAL = "3e6a829150d956e4628269a29885c4dfb62aeb4be4bc9e13ec7158c1c26b59eb"
LIVE_162 = "d9549a048bdc4673947294053acf3826"
LIVE_170 = "3dbac08e65834e7d8eb9c14fb43c6801"
CHANGED = sorted(["SOURCE.json", KEY+"_route.py", "transition_v64.py", "transition_v65.py", "transition_v67.py"])


def origin():
    rev = deploy.revision(following=True)
    path = Path(__file__).resolve()
    repo = HERE.parents[1]
    need(parked.origin() == rev and git(repo,"show",rev+":"+str(path.relative_to(repo))) == path.read_bytes(),
         "unpublished writer repair or fixture")
    return rev


def registration():
    contract = Contract(INTERFACE, TERMINAL)
    original = deploy.check_proof(FIRST, contract, FIRST_REV)
    version, path = parked.stage.recent(parked.stage.PRICES, r"issued-price-v([1-9][0-9]*)", True)
    need(version == 59 and reference(path/"deployment-seal-receipt.json") == PRICE
         and original["writer_parent"] == OWNER and original["fleet"] == EARLY, "different price or first qualification")
    deploy.confirm_price(PRICE, original, contract)
    return contract, original


def source_members(rev, original):
    parked_pin = dict(path=str(NEW/"deployment-seal-receipt.json"), sha256=ORIGINAL)
    files = parked.read_package(NEW, ORIGINAL)
    need(deploy.sealed_values(parked_pin) == original["writer_members"], "unqualified original V92")
    name = KEY+"_route.py"
    changes = writer.assignment_readers(files, files[name][0].decode())
    for name, source in changes.items():
        files[name] = source.encode(), files[name][1]
    body, mode = files["SOURCE.json"]
    history = json.loads(body)
    need(history["source_commit"] == FIRST_REV and history["preceding_writer"] == OWNER
         and history["preceding_package"] == original["writer_package"], "foreign parked package")
    history["fifth162_assignment_repair"] = dict(source_commit=rev, original=parked_pin, first_qualification=FIRST,
                                                changed=sorted(changes), price=PRICE, fleets=[EARLY,RECORDED])
    files["SOURCE.json"] = deploy.json_bytes(history), mode
    return files


def allowance():
    # Reuse the idle 169 compute reservation while staging the replacement writer.
    parent = Path(PRICE["path"]).parent
    roster = runpy.run_path(str(parent/"capacity.py"))["complete_roster"](False, active143_for_retry=True)
    group = Path("/sys/fs/cgroup")/Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/")
    memory = int((group/"memory.max").read_text())
    quota, period = map(int,(group/"cpu.max").read_text().split())
    loan = roster["base_169"]["native"]["adjacent_169_effective_cap"]
    free = roster["available_ram"] - (roster["required_ram"]-loan["producer_max"]+memory+(64<<20))
    need(roster["package"] == PRICE and roster["writer"] == OWNER and loan["selected"] and loan["producer_max"] == 48<<30
         and 0 < memory <= 512<<20 and (group/"memory.swap.max").read_text().strip() == "0" and 0 < quota <= 2*period
         and not any(row["epoch"] == 169 for row in roster["base_169"]["observed_actors"])
         and not os.path.lexists(ROUTE.base/"split-v1"), "169 loan occupied or fixture lacks its bounded sublease")
    need(free >= 0 and roster["home_margin"] >= 128<<20, "insufficient staging space for the candidate and metadata")
    return dict(fleet=roster["fleet"],price=PRICE,writer=OWNER,cgroup=str(group),memory=memory,cpu=[quota,period],
                idle_169_cap=loan["producer_max"],ram_margin=free,home_margin=roster["home_margin"])


def recorded_assignments(transition, head, fleet):
    # Select the archived file as the as-of head for this process only. The actual
    # transition chain still calls bound()/checked() on its original bytes and reads
    # the real native producer, guard, grant and terminal evidence.
    glob = Path.glob
    selections = []
    def as_of(path, pattern, *args, **kwargs):
        if path == ROOT and pattern == "root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json":
            selections.append(head)
            return iter((Path(head["path"]),))
        return glob(path, pattern, *args, **kwargs)
    with patch.object(Path, "glob", as_of):
        active, closed = transition.native_assignments(fleet)
    need(selections and reference(Path(head["path"])) == head, "historical head was not exercised")
    return active, closed


def samples(original):
    api = runpy.run_path(str(NEW/"status_cycle.py"))
    transition = api["transition_v92"]
    route = transition.route
    fifth = transition.prior.route
    accepted = {}
    for head in (EARLY, RECORDED):
        fleet = read(head)
        row = fleet.get(fifth.fifth.FIELD)
        diagnostics = fleet["actual_active_private_diagnostics"]
        if head == EARLY:
            need(row is None and [r["epoch"] for r in diagnostics] == [170], "unexpected 21:18 census")
            projected = fleet
        else:
            need(row and row["producer_invocation_id"] == LIVE_162 and row["phase"] == "worker"
                 and [r["epoch"] for r in diagnostics] == [170,162] and diagnostics[1] == row,
                 "unexpected 21:48 162 registration")
            projected = {k:v for k,v in fleet.items() if k != fifth.fifth.FIELD}
            projected["actual_active_private_diagnostics"] = [diagnostics[0]]
        need(diagnostics[0]["unit"]["InvocationID"] == LIVE_170 and fifth.earlier_fleet(fleet) == projected
             and fifth.earlier_fleet(projected) == projected and route.matches_older_assignments(head, projected)
             and route.matches_older_assignments(head, fleet), "incorrect or non-repeatable signed projection")
        active, closed = recorded_assignments(transition, head, fleet)
        need(active == original["handoff"]["protected_private_assignments"] and
             closed == original["handoff"]["terminal_private_invocations"] and read(head) == fleet,
             "historical protected owners or terminals changed")
        accepted[head["sha256"]] = dict(head=head, protected=active, closed=closed, recorded_162=bool(row),
                                        preserved_170=diagnostics[0]["actor_ref"])
    return dict(samples=accepted, rejected=foreign_cases(route,fifth,read(RECORDED)))


def foreign_cases(route, fifth, fleet):
    field = fifth.fifth.FIELD
    rejected = {}
    for case in ("duplicate", "unregistered", "foreign-receiver", "foreign-actor", "wrong-invocation"):
        bad = deepcopy(fleet)
        row = bad[field]
        diagnostics = bad["actual_active_private_diagnostics"]
        # JSON has two independent representations of the same identity.
        diagnostics[1] = row
        if case == "duplicate":
            diagnostics.append(deepcopy(row))
        elif case == "unregistered":
            del bad[field]
        elif case == "foreign-receiver":
            row["unit"]["Id"] = "unknown-162.service"
        elif case == "foreign-actor":
            row["actor"]["producer_pid"] += 1
        else:
            row["producer_invocation_id"] = "0"*32
        try:
            fifth.earlier_fleet(bad)
        except ValueError as error:
            rejected[case] = str(error)
    projected = fifth.earlier_fleet(fleet)
    for case in ("extra-row","missing-170","changed-170","extra-field","partial-field","different-clock"):
        bad = deepcopy(projected)
        diagnostics = bad["actual_active_private_diagnostics"]
        if case == "extra-row":
            diagnostics.append({"epoch": 168})
        elif case == "missing-170":
            diagnostics.clear()
        elif case == "changed-170":
            diagnostics[0]["unit"]["InvocationID"] = "0"*32
        elif case == "extra-field":
            bad["unexpected_assignment"] = True
        elif case == "partial-field":
            bad[field] = fleet[field]
        else:
            bad["sole_next_timer"] = read(EARLY)["sole_next_timer"]
        if not route.matches_older_assignments(RECORDED,bad):
            rejected[case] = "different from the signed head and its full projection"
    need(len(rejected) == 11, "foreign or partial assignment escaped reconciliation")
    return rejected


def qualify(root, rev, contract, original, holder):
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"), "qualification needs private mounts")
    reserve = allowance()
    members = parked.stage.persist_members(root/"sources",source_members(rev,original),OLD)
    original_inode = parked.dir_identity(NEW)
    candidate, retained = parked.mounts(root, NEW)
    receipt = seal(NEW, members, root/"REPAIR_PLAN.json")
    before = deploy.sealed_values(reference(retained/NEW.name/"deployment-seal-receipt.json"))
    after = deploy.sealed_values(receipt)
    need(candidate.samefile(NEW) and before == original["writer_members"] and before.keys() == after.keys()
         and sorted(k for k in before if before[k] != after[k]) == CHANGED, "different parked or replacement members")
    checked = samples(original)
    head = deploy.latest_fleet()
    proposed = deploy.proposal(NEW,92,OWNER,head,receipt,contract)
    handoff = save(root/("HANDOFF_"+str(time.time_ns())+".json"),proposed)
    end_to_end = exercise(root,handoff,holder,OLD,NEW,parked.stage.LOCK,head)
    return save(root/"QUALIFIED.json", dict(revision=rev,incumbent=OWNER,incumbent_writer=holder,price=PRICE,
        original_qualification=FIRST,parked=ORIGINAL,parked_inode=original_inode,candidate_inode=parked.dir_identity(candidate),
        staged_path=str(candidate),candidate=receipt,plan=reference(root/"REPAIR_PLAN.json"),handoff=handoff,
        tests=checked,allowance=reserve,end_to_end=end_to_end,changed=CHANGED,activated=False,launched=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("qualify","install","ready"))
    parser.add_argument("--qualified-sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "root operations context required")
    os.umask(0o077)
    rev = origin()
    root = ROUTE.base/("v92-fifth162-projection-"+rev)
    with parked.stage.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        contract, original = registration()
        holder = parked.incumbent(OLD,NEW,OWNER,PRICE)
        if args.mode == "qualify":
            root.mkdir(mode=0o700,exist_ok=True)
            parked.dir_identity(root)
            result = qualify(root,rev,contract,original,holder)
        else:
            qref = dict(path=str(root/"QUALIFIED.json"),sha256=args.qualified_sha256)
            proof = read(qref)
            need(proof["original_qualification"] == FIRST and proof["changed"] == CHANGED
                 and set(proof["tests"]["samples"]) == {EARLY["sha256"],RECORDED["sha256"]}
                 and len(proof["tests"]["rejected"]) == 11 and not proof["end_to_end"]["production_lock_transferred"],
                 "incomplete V92 repair qualification")
            if args.mode == "install":
                result = parked.install(rev,args.qualified_sha256,root=root,old=OLD,new=NEW,owner_ref=OWNER,price=PRICE,source=ORIGINAL)
            else:
                installed = read(reference(root/"INSTALLED.json"))
                need(installed["qualification"] == qref and reference(NEW/"deployment-seal-receipt.json") ==
                     installed["candidate"] == proof["candidate"], "different installed V92 repair")
                proposal = deploy.proposal(NEW,92,OWNER,deploy.latest_fleet(),proof["candidate"],contract)
                result = save(root/f"HANDOFF_{time.time_ns()}.json", proposal)
    print(json.dumps(result,sort_keys=True),flush=True)


if __name__ == "__main__":
    main()
