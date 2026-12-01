"""Qualify and seal the shared capacity repair for epoch 146's original producer."""
import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
sys.path[:0] = [
    str(SCRIPTS / "horizon_epoch170_checkpoint_suffix"),
    str(SCRIPTS / "horizon_epoch143_bounded_entry_20261126_v1/writer"),
]
from derive143_bootstrap_retry import change, read_package
from following_prepare import ROOT, git, need, read, reference, save, seal
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import persist_members, recent

FAMILY = ROOT / "epoch162-first-hourly-completion-20261127-v2"
PARENT = FAMILY / "issued-price-v132"
PARENT_SHA = "48524d8d80857e284d347018a3b0268c3b5fc1760713e31281ce73e4ea04a3cf"
TARGET = FAMILY / "issued-price-v133"
PRICE_SEALED = "aa1a37962a990c264c81ae5357070e0a0537417529f665ff2a625ecdf30388b3"
PHYSICAL_TARGET = FAMILY / "issued-price-v134"
PHYSICAL_SHA = "5fa98f1c3161f1a3ef5eba76c3e7ddbdf33d8a14d85fbe701b01ffc9a0e7a0ef"
TERMINAL_TARGET = FAMILY / "issued-price-v135"
COMPILER = ROOT / "epoch143-fifth-hourly-20261129-v1/parent-operator-v6/compiler_funding.py"
COMPILER_SHA = "c8f3d27737acfeee31efbe35c1a71ce87808575a574cab677ad7461ff184134f"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")


def derive(previous, parent, rev):
    history = json.loads(previous["SOURCE.json"][0])
    need("original_146_finalization" not in history and "finalizing146.py" not in previous, "duplicate epoch 146 repair")
    files = {name: (body.replace(bytes(PARENT), bytes(TARGET)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in previous.items() if name != "SHA256SUMS"}

    def edit(name, old, new):
        body, mode = files[name]
        files[name] = change(body.decode(), old, new).encode(), mode

    module = "successor_price.py"
    edit(module, "resident, guard_timer=None):", "resident, guard_timer=None, *, finalizing=False):")
    edit(module, '    need(set(map(int,(group/"cgroup.procs").read_text().split())) == {p[0] for p in procs}',
         '    need(not finalizing or len(procs) == 1, "different protected process count "+unit)\n'
         '    need(set(map(int,(group/"cgroup.procs").read_text().split())) == {p[0] for p in procs}')
    edit(module, '''         and not sample["root_physical_observation"]["exceeds_budget"] and len(sample["workers"]) == 1
         and sample["workers"][0][0] == procs[1][0] and sample["available_bytes"] >= sample["minimum_free_bytes"],''',
         '''         and not sample["root_physical_observation"]["exceeds_budget"]
         and (sample["workers"] == [] if finalizing else len(sample["workers"]) == 1 and sample["workers"][0][0] == procs[1][0])
         and sample["available_bytes"] >= sample["minimum_free_bytes"],''')
    edit(module, '    need([r["epoch"] for r in peer_rows] == [146], "changed incumbent fleet")',
         '''    need([r["epoch"] for r in peer_rows] in ([146], []), "changed incumbent fleet")
    peer146 = None
    if not peer_rows:
        finalizing146 = runpy.run_path(str(Path(__file__).with_name("finalizing146.py")))["observe"]
        peer146 = finalizing146(globals(), fleet, rosters, anchors)''')
    edit(module, '    observed172, guard172, lower172 = peers172["observe"](globals(), fleet, rosters, anchors)',
         '''    if peer146:
        if peer146["sample"]:
            samples[peer146["unit"]] = peer146["sample"]
        loss += max(0, peak(bound(anchors[peer146["unit"]])) - peer146["physical"])
        residents += peer146["resident"]
    observed172, guard172, lower172 = peers172["observe"](globals(), fleet, rosters, anchors)''')
    edit(module, '    expected={r["unit"]["Id"] for r in peer_rows}',
         '''    expected={r["unit"]["Id"] for r in peer_rows}
    if peer146 and peer146["phase"] == "finalizing":
        expected.add(peer146["unit"])''')
    edit(module, '    checked172, next_guard, lower172_after =',
         '''    if peer146:
        refreshed146 = finalizing146(globals(), fleet, rosters, anchors)
        need(all(peer146[key] == refreshed146[key] for key in ("phase", "unit", "invocation", "archive")),
             "original 146 crossed phase or archive identity during quote")
        if refreshed146["sample"]:
            samples[peer146["unit"]] = refreshed146["sample"]
        incumbent_home += max(0, peer146["physical"] - refreshed146["physical"])
        lost_resident = max(0, peer146["resident"] - refreshed146["resident"])
        incumbent_ram += lost_resident
        residents -= lost_resident
    checked172, next_guard, lower172_after =''')
    edit(module, 'original_172_accounting=checked172,guard_samples=samples,',
         'original_172_accounting=checked172,original_146_accounting=peer146,guard_samples=samples,')
    edit("after_stop.py", '    owner172 = raw["joint"]["original_172_accounting"]',
         '''    owner146 = raw["joint"].get("original_146_accounting")
    if owner146:
        if owner146["phase"] == "finalizing":
            core.need(native.get(146, {}).get("Id") == owner146["unit"]
                      and native[146]["InvocationID"] == owner146["invocation"], "different epoch 146 finalizer")
        else:
            core.need(owner146["phase"] == "terminal" and 146 not in native, "epoch 146 terminal has an active claim")
    owner172 = raw["joint"]["original_172_accounting"]''')
    edit("after_stop.py", "and set(native) == {146} and first['row169']['phase']",
         "and set(native) == (set() if owner146 and owner146['phase'] == 'terminal' else {146}) and first['row169']['phase']")
    edit("capacity.py", "'prepare172.py','resume167_price.py'}", "'prepare172.py','resume167_price.py','finalizing146.py'}")
    history.update(revision=rev, prior_shared_price=parent, original_146_finalization=dict(retained_resources=True))
    files["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    files["finalizing146.py"] = (HERE / "finalizing146.py").read_bytes(), 0o444
    return files


def derive_physical(previous, parent, rev):
    history = json.loads(previous["SOURCE.json"][0])
    need(history["original_146_finalization"]["retained_resources"] and "compiler_funding_146.py" not in previous,
         "different parent or duplicate physical extension")
    files = {name: (body.replace(bytes(TARGET), bytes(PHYSICAL_TARGET)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in previous.items() if name != "SHA256SUMS"}
    core, helper = "physical170_price.py", "physical169_checkpoint.py"
    rows, mode = files[core]
    old_core = sha256(rows).hexdigest()
    revised = change(rows.decode(), """        need(unit == FULL146 and entry['actor']['producer_invocation_id'] == iid and entry['phase'] == 'worker',
             'different active 146')""", """        owner = q['base_169']['native']['raw']['joint'].get('original_146_accounting')
        finalizer = (owner and owner['phase'] == 'finalizing' and owner['unit'] == unit
                     and owner['invocation'] == iid and owner['sample']
                     and entry['phase'] == 'bootstrap' and entry['worker'] is None)
        need(unit == FULL146 and entry['actor']['producer_invocation_id'] == iid
             and (entry['phase'] == 'worker' or finalizer), 'different active 146')
        if finalizer:
            guard = read(owner['sample'])
            need(guard['producer_invocation_id'] == iid
                 and guard['producer']['pid'] == entry['actor']['producer_pid']
                 and guard['plan_sha256'] == entry['guard_protection']['sha256']
                 and guard['workers'] == [] and guard['trip_reason'] is None,
                 'epoch 146 physical estimate is detached from the certified finalizer')""").encode()
    new_core = sha256(revised).hexdigest()
    old_helper = sha256(files[helper][0]).hexdigest()
    files[core] = revised, mode
    for name, (body, flags) in files.copy().items():
        if name.endswith(".py") and old_core.encode() in body:
            files[name] = body.replace(old_core.encode(), new_core.encode()), flags
    new_helper = sha256(files[helper][0]).hexdigest()
    need(reference(COMPILER)["sha256"] == COMPILER_SHA and old_helper.encode() in COMPILER.read_bytes(),
         "different installed compiler physical model")
    compiler = COMPILER.read_bytes().replace(old_helper.encode(), new_helper.encode())
    files["compiler_funding_146.py"] = compiler, 0o444
    capacity, mode = files["capacity.py"]
    files["capacity.py"] = change(capacity.decode(), "'finalizing146.py'}",
                                   "'finalizing146.py','compiler_funding_146.py'}").encode(), mode
    history.update(revision=rev, prior_shared_price=parent,
                   original_146_physical_model=dict(core_sha256=new_core, helper_sha256=new_helper,
                                                   compiler_sha256=sha256(compiler).hexdigest()))
    files["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return files


def derive_terminal(previous, parent, rev):
    history = json.loads(previous["SOURCE.json"][0])
    need(history["original_146_physical_model"] and "original_146_terminal_model" not in history,
         "different terminal accounting parent")
    files = {name: (body.replace(bytes(PHYSICAL_TARGET), bytes(TERMINAL_TARGET)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in previous.items() if name != "SHA256SUMS"}
    after_stop, mode = files["after_stop.py"]
    files["after_stop.py"] = change(after_stop.decode(),
        '            core.need(owner146["phase"] == "terminal" and 146 not in native, "epoch 146 terminal has an active claim")',
        """            stale = native.pop(146, None)
            core.need(owner146["phase"] == "terminal"
                      and (not stale or (stale["Id"], stale["InvocationID"]) == (owner146["unit"], owner146["invocation"])),
                      "epoch 146 terminal crossed a different accepted owner")""").encode(), mode
    terminal = (HERE / "finalizing146.py").read_bytes()
    files["finalizing146.py"] = terminal, 0o444
    history.update(revision=rev, prior_shared_price=parent, original_146_terminal_model=sha256(terminal).hexdigest())
    files["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return files


def revision():
    repo = SCRIPTS.parent
    commit = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", commit, "origin/account-updates")
    for path in (Path(__file__), HERE / "finalizing146.py"):
        need(git(repo, "show", commit + ":" + str(path.relative_to(repo))) == path.read_bytes(), "unpublished finalizer source")
    return commit


def advance(mode, work, model):
    need(os.geteuid() == 0 and work.resolve(strict=True) == work and work.is_relative_to(ROOT)
         and work.is_dir() and work.stat().st_uid == 0 and not work.stat().st_mode & 0o077, "invalid evidence directory")
    rev = revision()
    source, target, source_sha, derive_package = {
        "original": (PARENT, TARGET, PARENT_SHA, derive),
        "physical": (TARGET, PHYSICAL_TARGET, PRICE_SEALED, derive_physical),
        "terminal": (PHYSICAL_TARGET, TERMINAL_TARGET, PHYSICAL_SHA, derive_terminal),
    }[model]
    physical = model != "original"
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = recent(FAMILY, r"issued-price-v([1-9][0-9]*)", True)[1]
        parent = reference(source / "deployment-seal-receipt.json")
        need(current == source and parent["sha256"] == source_sha and not target.exists(),
             "another shared price is already in place")
        files = derive_package(read_package(source, source_sha), parent, rev)
        members = persist_members(work / "members", files, source)
        if mode == "fixture":
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "fixture needs a private mount namespace")
            options = runpy.run_path(str(source / "successor_price.py"))["cmd"]("findmnt", "-n", "-o", "FSTYPE,OPTIONS", "-T", "/tmp")
            fs = os.statvfs("/tmp")
            need(options.split()[0] == "tmpfs" and "noswap" in options.split()[1].split(",")
                 and fs.f_bsize * fs.f_blocks <= 96 << 20, "fixture needs bounded noswap tmpfs")
            overlay(Path("/tmp"), FAMILY)
            candidate = seal(target, members, work / "PLAN.json")
            roster = runpy.run_path(str(target / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
            raw = roster["base_169"]["native"]["raw"]["joint"]
            owner = raw["original_146_accounting"]
            actors = roster["base_169"]["native"]["observed_actors"]
            matches = [a for a in actors if a["epoch"] == 146]
            phase = "terminal" if model == "terminal" else "finalizing"
            need(roster["package"] == candidate and owner["phase"] == phase
                 and roster["resource_credit_bytes"] == 0 and len(matches) == (owner["phase"] == "finalizing")
                 and (not matches or (matches[0]["unit"], matches[0]["invocation_id"]) == (owner["unit"], owner["invocation"])),
                 "incorrect epoch 146 accounting or sealed roster")
            disk = None
            if physical:
                api = {"ref": reference, "read": read}
                disk = runpy.run_path(str(target / "compiler_funding_146.py"))["compiler_disk"](api, target, roster)
                active_146 = [lane for lane in disk["lanes"] if lane["epoch"] == 146]
                need(len(active_146) == len(matches)
                     and all(lane["overlap_growth"] == lane["remaining_cap"] > 0 for lane in active_146),
                     "physical model did not charge the exact finalizer's remaining growth")
            return save(work / "QUALIFIED.json", dict(revision=rev, parent=parent, members=read(candidate)["members"],
                plan=reference(work / "PLAN.json"), fleet=roster["fleet"], writer=roster["writer"], original_146=owner,
                ram_margin=roster["ram_margin"], home_margin=roster["home_margin"], physical_disk=disk, isolated=True))
        proof = read(reference(work / "QUALIFIED.json"))
        need(proof["isolated"] and (not physical or proof["physical_disk"]) and proof["revision"] == rev and proof["parent"] == parent
             and read(proof["plan"])["destination"] == str(target)
             and {r["name"]: (r["sha256"], int(r["mode"], 8)) for r in proof["members"]}
             == {name:(reference(path)["sha256"], mode) for name,(path,mode) in members.items()},
             "issued sources differ from the isolated full-roster qualification")
        return seal(target, members, work / "PLAN.json")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("mode", choices=("fixture", "issue"))
    args.add_argument("work", type=Path)
    kind = args.add_mutually_exclusive_group()
    kind.add_argument("--physical", action="store_const", dest="model", const="physical")
    kind.add_argument("--terminal", action="store_const", dest="model", const="terminal")
    args.set_defaults(model="original")
    config = args.parse_args()
    os.umask(0o077)
    print(json.dumps(advance(config.mode, config.work, config.model), sort_keys=True), flush=True)
