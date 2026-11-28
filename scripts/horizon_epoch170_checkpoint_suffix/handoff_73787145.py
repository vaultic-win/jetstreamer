"""Issue the privately qualified price, writer and guarded operator from one pinned 170 handoff."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage_73787145 as deploy
from closed_successor import persist
from following_prepare import need, read, reference


def authorized_package(directory, expected, *, operator=False):
    pin = deploy.shared.frozen(directory / "deployment-seal-receipt.json")
    seal = read(pin)
    actual = {r["name"]: dict(sha256=r["sha256"], mode=r["mode"]) for r in seal["members"]}
    need(seal["destination"] == str(directory) and set(expected) == set(actual)
         and all(actual[k] == v for k, v in expected.items() if not operator or k != "binding.json"),
         "issued package differs from private qualification")
    for name, row in actual.items():
        member = directory / name
        need(deploy.shared.frozen(member)["sha256"] == row["sha256"]
             and member.stat().st_mode & 0o777 == int(row["mode"], 8), "changed issued member " + name)
    return pin


def handoff(phase, path, digest, registration=deploy):
    deploy = registration
    qa_ref = deploy.shared.frozen(path)
    need(qa_ref["sha256"] == digest, "qualification receipt changed")
    qa = read(qa_ref)
    prefix = deploy.observer.PREFIX
    need(qa["scope"] == deploy.observer.INTERFACE and qa["revision"] == deploy.shared.source_revision(deploy.sources)
         and qa["receiver"] == deploy.shared.frozen(deploy.route.ROOT / "observer-modules-v1/deployment-seal-receipt.json")
         and qa["negative_ram"] < 0 and qa["negative_disk"] < 0 and qa["premature_enrollment"]
         and qa["held_projection"]["registered"] and qa["held_projection"]["postguard_refused"]
         and qa["cutover"]["old_process"] and qa["handoff"]["registered"] == qa["scope"]
         and qa["handoff"]["terminals"][deploy.route.preceding.UNIT] == deploy.route.IID
         and not qa["producer_mutations"] and not qa["worker_started"] and not qa["writer_activated"],
         "foreign, stale or incomplete native handoff")
    price_parent = Path(qa["previous_price"]["path"]).parent
    winner = price_parent.with_name(f"issued-price-v{int(price_parent.name[14:]) + 1}")
    prior = read(qa["previous_writer"])
    wr_dir = Path(prior["new"]["program"]).parent
    before = int(wr_dir.name.split("-failed166-v")[1].split("-")[0])
    after = before + 1
    writer = wr_dir.with_name(f"tools-cold168-retry5-failed166-v{after}-entry146")
    op = deploy.route.ROOT / "operator-v1"
    targets = dict(price=winner, writer=writer, operator=op)
    if phase in targets and not targets[phase].exists():
        _, live_price, price, number, _, owner, _, _ = deploy.shared.current(qa["scope"]["sha256"], deploy.route)
        need(live_price == (price_parent if phase == "price" else winner)
             and (owner == qa["previous_writer"] or phase == "operator" and number >= after),
             "price or sole writer advanced; requalify against the new registration parent")
        subprocess.run([sys.executable, "-IB", str(Path(deploy.__file__)), phase,
                        "--price-sha256", price["sha256"], "--writer-owner-sha256", owner["sha256"],
                        "--qualification", str(path), digest], check=True)
    if phase in targets:
        pin = authorized_package(targets[phase], qa["members"][phase], operator=phase == "operator")
        if phase == "operator":
            binding = read(deploy.shared.frozen(op / "binding.json"))
            need(binding["preceding_writer"] == qa["previous_writer"] and binding["interface"] == qa["scope"]
                 and binding["receiver"] == qa["receiver"] and binding["source_revision"] == qa["revision"]
                 and binding["provider"] == authorized_package(winner, qa["members"]["price"]), "wrong guarded operator")
        return pin
    package = authorized_package(writer, qa["members"]["writer"])
    active_path = wr_dir.parent / f"FAILED166_CADENCE_V{after}_ACTIVE.json"
    if phase == "activate" and not active_path.exists():
        head = reference(max(deploy.shared.ROOT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                             key=lambda item: item.stat().st_mtime_ns))
        program = writer / "status_cycle.py"
        raw = subprocess.check_output([sys.executable, "-IB", str(program), f"--check-v{after}-handoff",
                                       head["path"], head["sha256"]])
        proposal = json.loads(raw)
        need(proposal["fleet"] == head and proposal["old_owner"] == qa["previous_writer"]
             and proposal["package"] == package and proposal[prefix + "_interface"] == qa["scope"]
             and proposal["terminal_private_invocations"][deploy.route.preceding.UNIT] == deploy.route.IID,
             "clock or incumbent assignment changed")
        from hashlib import sha256
        packet = deploy.route.ROOT / (f"V{after}_HANDOFF_" + sha256(raw).hexdigest() + ".json")
        persist(packet, raw)
        subprocess.run([sys.executable, "-IB", str(writer / f"cutover{after}.py"), "--cutover", str(packet)], check=True)
    active_ref = reference(active_path)
    active = read(active_ref)
    ready = read(active["ready"])
    need(active["old"] == prior["new"] and active["new"]["program"] == str(writer / "status_cycle.py")
         and ready[prefix + "_interface"] == qa["scope"] and ready["old_owner"] == qa["previous_writer"]
         and ready["package"] == package, "foreign writer cutover")
    if phase == "activate":
        return active_ref
    handoff("operator", path, digest, registration)
    command = (op / "continuation_progress.py", "observe") if phase == "progress" else (op / "continuation_dispatch.py", phase)
    subprocess.run([sys.executable, "-IB", str(command[0]), command[1]], check=True)
    return dict(phase=phase, interface=qa["scope"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("price", "writer", "operator", "activate", "check", "advance", "progress"))
    parser.add_argument("receipt", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--bootstrap-slot",type=int,choices=(73_787_145,73_794_079),default=73_787_145)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the checked handoff as root")
    os.umask(0o077)
    if args.bootstrap_slot == 73_794_079:
        import stage_73794079 as deploy
    print(json.dumps(handoff(args.phase, args.receipt, args.sha256, deploy)), flush=True)
