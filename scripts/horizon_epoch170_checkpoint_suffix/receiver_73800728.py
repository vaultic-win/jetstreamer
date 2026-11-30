"""Qualify the adjacent 170 receiver against the fifth attempt's terminal and physical guard."""
import argparse
import ast
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly170_from_73800728 as route
from closed_successor import persist
from derive_ram170_writer import once
from following_prepare import git, need, read, reference, save, seal

PREFIX = "hourly170_from_73800728"
OLD = "hourly170_from_73794079"
READY = PREFIX + "_interface"
OLD_READY = OLD + "_fifth_interface"
ORDINARY = dict(path=str(route.prior.ROOT / "observer-modules-v1/deployment-seal-receipt.json"),
                sha256="fa38f6841486104481b3ce312e6e81a18f01ae7cc028ab9206e40f916a139d8b")
PHYSICAL = dict(path=str(route.PREVIOUS / "observer-modules-physical-v1/deployment-seal-receipt.json"),
                sha256="2bae57e51ee88ab963b3b3c28f711e3d221bb0b0b80151504a6946382fa5e808")
INTERFACE = route.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"
DEST = route.ROOT / "observer-modules-v1"


def template(package, name):
    directory = Path(package["path"]).parent
    manifest = read(package)
    row, = [r for r in manifest["members"] if r["name"] == name]
    path = directory / name
    need(manifest["destination"] == str(directory) and path.resolve(strict=True) == path
         and path.lstat().st_uid == 0 and not path.lstat().st_mode & 0o222
         and reference(path)["sha256"] == row["sha256"], "changed observer template " + name)
    return path.read_text()


def names(raw):
    return (raw.replace(route.prior.ROOT.name, route.ROOT.name)
            .replace(route.prior.UNIT, route.UNIT)
            .replace(route.prior.UNIT.replace("qualify", "guard").replace(".service", ".timer"),
                     route.UNIT.replace("qualify", "guard").replace(".service", ".timer"))
            .replace("170_from_73794079", "170_from_73800728"))


def members(scope):
    previous = read(route.SCOPE)
    source = route.source()
    contract = names(template(ORDINARY, OLD + "_contract.py"))
    contract = once(contract, "import hourly170_from_73787145_contract as previous",
                    "import fifth73794079_contract as previous")
    contract = once(contract, route.prior.IID, route.IID)
    original = reference(route.prior.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json")
    contract = once(contract, repr(original["sha256"]), repr(scope["sha256"]))
    contract = once(contract, "73_794_079, 73_800_728", "73_800_728, 73_807_326")
    contract = once(contract, 'row = fleet["current_private170_from_73787145"]',
                    'row = fleet["current_private170_from_73794079"]')
    check = '         and profile["namespace"] == preflight["namespace"]'
    contract = once(contract, check, check + '''
         and scope["namespace"] == preflight["namespace"]
         and layout["append_log"]["path"] == scope["log"]
         and checked(scope["namespace"])["report"]["append_log"] == layout["append_log"]["identity"]''')

    native = names(template(PHYSICAL, "fifth73794079_native.py"))
    native = once(native, route.prior.ALIAS, route.ALIAS)
    native = once(native, repr(previous["run"]), repr(source["run"]))
    native = once(native, "from fifth73794079_contract import CONTROL, FAILURE_IID, INTERFACE, READY_KEY, interface, checkpoint",
                  f"from {PREFIX}_contract import ROOT as CONTROL, PREVIOUS, INTERFACE, interface, checkpoint\nREADY_KEY = {READY!r}")
    failed_iid = read(previous["unreleased_failed_attempt"])["native_terminal"]["INVOCATION_ID"]
    native = once(native, "iid not in (FAILURE_IID,", f"iid not in (PREVIOUS, {failed_iid!r},")
    status = names(template(ORDINARY, OLD + "_status.py"))
    status = once(status, 'ready["hourly170_from_73787145_interface"]', f"ready[{OLD_READY!r}]")
    status = once(status, "6,649-position", "6,598-position")
    status = once(status, "73,794,080–73,800,728", "73,800,729–73,807,326")
    result = {"workspace": template(ORDINARY, OLD + "_workspace.py"), "contract": contract,
              "native": native, "status": status}
    files = {PREFIX + "_" + part + ".py": code.encode() for part, code in result.items()}
    for name, raw in files.items():
        ast.parse(raw, filename=name)
    return files


def validate(scope, files, route=route, old_ready=OLD_READY, prefix=PREFIX):
    source = route.source()
    result = read(scope)
    qualified = read(result["source_preflight"])
    need(scope == reference(route.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json") and result["previous_interface"] == route.SCOPE
         and result["expected_producer_unit"] == route.UNIT and result["run"] == source["run"]
         and (result["bootstrap"], result["last"]) == route.SLOTS
         and qualified["seal"] == result["guard_seal"] == result["profile"]["sealed_package"]
         and qualified["namespace"] == result["namespace"] and qualified["route_accepted"]
         and not qualified["worker_executed"] and not result["publication_authorized"],
         "different execution interface or namespace proof")
    reader = runpy.run_path(str(route.restore.CONTROL))
    price = runpy.run_path(str(reader["PRICES"] / "stage.py"))
    parents = price["current"]()
    _, (_, writer_path) = parents
    active = read(reference(writer_path))
    path = Path(active["new"]["program"])
    ready = read(active["ready"])
    need(price["package"](path.parent) == ready["package"] and ready[old_ready] == route.SCOPE,
         "current writer lacks the closed predecessor scope")
    runpy.run_path(str(path))
    for name, raw in files.items():
        module = ModuleType(Path(name).stem)
        module.__file__ = str(route.ROOT / "observer-modules-v1" / name)
        sys.modules[module.__name__] = module
        exec(compile(raw, module.__file__, "exec"), module.__dict__)
    receiver = sys.modules[prefix + "_status"]
    fleet_path = max(route.ROOT.parent.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                     key=lambda p: p.stat().st_mtime_ns)
    head = reference(fleet_path)
    fleet = read(head)
    config = read(fleet["sole_next_observer"])
    predecessor = receiver.contract.stopped_owner(fleet)
    need(predecessor["actor"]["producer_invocation_id"] == route.IID
         and receiver.interface() == result and receiver.contract.checkpoint(result) == result["retained_comparison"]
         and receiver.retained_population(fleet, config) is None
         and receiver.preceding_handoff(fleet, config) == (fleet, config)
         and price["current"]() == parents, "different stopped predecessor or cadence population")
    return dict(interface=scope, predecessor=route.SCOPE, predecessor_actor=predecessor["actor_ref"],
                predecessor_terminal=predecessor["native_terminal"], fleet=head, writer=reference(writer_path),
                append_log=read(result["namespace"])["report"]["append_log"], producer_started=False)


def run(mode):
    synthetic = dict(path=str(INTERFACE), sha256="0"*64)
    if mode == "templates":
        return dict(inherited=[ORDINARY, PHYSICAL], files=list(members(synthetic)), production_started=False)
    return seal_receiver(route, PREFIX, OLD_READY, members, Path(__file__))


def seal_receiver(route, prefix, old_ready, make_members, driver):
    scope = reference(route.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json")
    files = make_members(scope)
    with route.restore.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        qa = validate(scope, files, route, old_ready, prefix)
        repo = HERE.parents[1]
        revision = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        for source in {Path(__file__), driver, Path(route.__file__)}:
            need(source.read_bytes() == git(repo,"show",revision+":"+str(source.relative_to(repo))),
                 "unpublished receiver " + source.name)
        staged = route.ROOT / "observer-source-v1"
        staged.mkdir(mode=0o700, exist_ok=True)
        for name, raw in files.items():
            persist(staged / name, raw)
        bundle = seal(route.ROOT / "observer-modules-v1", {n:(staged/n,0o444) for n in files}, route.ROOT / "OBSERVER_PLAN.json")
        return save(route.ROOT / "OBSERVER_QA.json", dict(qa, revision=revision, package=bundle))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("templates", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private evidence owner")
    print(json.dumps(run(args.mode)))
