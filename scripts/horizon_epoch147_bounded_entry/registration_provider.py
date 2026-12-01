"""Derive epoch 147's capacity provider from an authenticated incumbent package."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from following_prepare import need, read, reference
from production_quote import PROFILE, PROFILE_SHA, GUARD_QA, GUARD_QA_SHA

ADDED = ("aggregate_entry.py", "guarded_fixture.py", "production_profile.py", "production_account.py",
         "production_launch.py", "production_quote.py")
GUARD_FLOOR = '''    owner147 = runpy.run_path(str(Path(__file__).with_name("production_account.py")))["guarded_owner"]()
    if owner147:
        guards[owner147["unit"]] = core.bound(owner147["guard_plan"])'''
GUARD_FLOOR_BOUND = '''    entry147 = runpy.run_path(str(Path(__file__).with_name("production_account.py")))
    owner147 = entry147["guarded_owner"]()
    if owner147:
        guards[owner147["unit"]] = entry147["guarded_plan"](owner147)'''


def package(receipt):
    manifest = read(receipt)
    root = Path(receipt["path"]).parent
    need(str(root) == manifest["destination"], "different sealed parent directory")
    files = {}
    for item in manifest["members"]:
        name = item["name"]
        need(name not in files and Path(name).name == name, "mixed provider members")
        path = root / name
        body = path.read_bytes()
        mode = int(item["mode"], 8)
        need(len(body) == item["bytes"] and hashlib.sha256(body).hexdigest() == item["sha256"]
             and path.stat().st_mode & 0o777 == mode, "changed parent member " + name)
        files[name] = body, mode
    return files


def once(body, old, new):
    need(body.count(old) == 1, "different provider structure at " + old[:55])
    return body.replace(old, new, 1)


def include_guarded_census(body):
    marker = '    need(units == expected, "replay owner changed: "+repr(units ^ expected))'
    return once(body, marker, '''    entry147 = runpy.run_path(str(Path(__file__).with_name("production_account.py")))
    owner147 = entry147["guarded_owner"]()
    if owner147:
        observed = state(owner147["unit"])
        need(observed["Id"] not in expected and observed["ActiveState"] == "active"
             and observed["InvocationID"] == owner147["invocation_id"]
             and int(observed["MainPID"]) == owner147["pid"] and not observed["Job"]
             and observed["MemoryMax"] == str(entry147["WORKER_MEMORY"])
             and observed["CPUQuotaPerSecUSec"] == "500ms" and observed["MemorySwapMax"] == "0"
             and owner147 == entry147["guarded_owner"](), "different guarded epoch 147 owner")
        expected.add(observed["Id"])
''' + marker)


def propagate_member_hashes(original, out):
    # Consumers pin the physical arithmetic and its importers by digest.
    # Propagate changes through the sealed package and reject dependency cycles.
    base = {name: out[name] for name in original}
    for _ in range(len(base) + 1):
        changed = {}
        for name in original:
            if original[name] != out[name][0]:
                old = hashlib.sha256(original[name]).hexdigest().encode()
                new = hashlib.sha256(out[name][0]).hexdigest().encode()
                changed[old] = new
        mapped = {}
        for name, (body, mode) in base.items():
            for old, new in changed.items():
                body = body.replace(old, new)
            mapped[name] = body, mode
        if all(mapped[name] == out[name] for name in mapped):
            return
        out.update(mapped)
    raise ValueError("cyclic sealed member dependency")


def derive(files, parent, revision):
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", root.name)[1])
    destination = root.with_name(f"issued-price-v{version + 1}")
    need(version >= 150 and not set(ADDED).intersection(files), "unsupported or already registered parent")
    original = {name: data for name, (data, _) in files.items() if name.endswith(".py")}
    out = {name: (data.replace(bytes(root), bytes(destination)) if name.endswith(".py") else data, mode)
           for name, (data, mode) in files.items() if name != "SHA256SUMS"}
    for name in ADDED:
        out[name] = (HERE / name).read_bytes(), 0o444

    def replace(name, old, new):
        raw, mode = out[name]
        out[name] = once(raw.decode(), old, new).encode(), mode

    marker = "    if directory == STOPPED.parent:\n        names = MODULES | "
    members = "{" + ", ".join(repr(name) for name in sorted(ADDED)) + "}"
    replace("capacity.py", marker, marker + members + " | ")
    marker = "def complete_roster(prep143, *"
    replace("capacity.py", marker, '@runpy.run_path(str(Path(__file__).with_name("production_account.py")))["reserved"]\n' + marker)
    marker = "def cleanup157_roster(phase):"
    replace("capacity.py", marker, '''def production147_quote():
    # The reservation is already folded into complete_roster. The dedicated quote
    # starts from the underlying roster and charges it exactly once.
    price = runpy.run_path(str(Path(__file__).with_name("production_quote.py")))
    return price["quote"](enrolled=True, unreserved=complete_roster.__wrapped__)


''' + marker)
    marker = '    owner146 = raw["joint"].get("original_146_accounting")'
    replace("after_stop.py", marker, '''    entry147 = runpy.run_path(str(Path(__file__).with_name("production_account.py")))
    owner147 = entry147["guarded_owner"]()
    entry147["declared"](native, rows, owner147)
''' + marker)
    marker = "    actual = {line.split()[0] for line in core.cmd("
    replace("after_stop.py", marker, '''    if owner147:
        native[147] = dict(Id=owner147["unit"], InvocationID=owner147["invocation_id"])
''' + marker)
    marker = '    guards = {unit: core.bound(ref) for unit, ref in raw["joint"]["guard_samples"].items()}'
    replace("price143_floor_retry.py", marker, marker + "\n" + GUARD_FLOOR_BOUND)
    marker = "    native_minimum = inventory['minimum']"
    replace("physical170_price.py", marker, '''    import runpy
    runpy.run_path(str(Path(__file__).with_name("production_account.py")))["physical"](auxiliaries, lanes)
''' + marker)
    raw, mode = out["successor_price.py"]
    out["successor_price.py"] = include_guarded_census(raw.decode()).encode(), mode
    propagate_member_hashes(original, out)
    source = json.loads(out["SOURCE.json"][0])
    source.update(prior_shared_price=parent, production147_revision=revision,
                  production147_profile=dict(path=str(PROFILE), sha256=PROFILE_SHA),
                  production147_guard_qa=dict(path=str(GUARD_QA), sha256=GUARD_QA_SHA))
    out["SOURCE.json"] = (json.dumps(source, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    return destination, out


def repair_census(files, parent, revision):
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", root.name)[1])
    destination = root.with_name(f"issued-price-v{version + 1}")
    ledger = json.loads(files["SOURCE.json"][0])
    need(ledger.get("production147_profile") == dict(path=str(PROFILE), sha256=PROFILE_SHA)
         and "production147_census_revision" not in ledger, "different enrolled 147 or already repaired census")
    original = {name: data for name, (data, _) in files.items() if name.endswith(".py")}
    out = {name: (body.replace(bytes(root), bytes(destination)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    body, mode = out["successor_price.py"]
    need("different guarded epoch 147 owner" not in body.decode(), "census already has the owner check")
    out["successor_price.py"] = include_guarded_census(body.decode()).encode(), mode
    propagate_member_hashes(original, out)
    ledger.update(prior_shared_price=parent, revision=revision, production147_census_revision=revision)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    return destination, out


def repair_guard_floor(files, parent, revision):
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", root.name)[1])
    destination = root.with_name(f"issued-price-v{version + 1}")
    ledger = json.loads(files["SOURCE.json"][0])
    need(ledger.get("production147_profile") == dict(path=str(PROFILE), sha256=PROFILE_SHA)
         and "production147_census_revision" in ledger and "production147_guard_floor_revision" not in ledger,
         "different enrolled epoch 147 guard floor parent")
    original = {name: data for name, (data, _) in files.items() if name.endswith(".py")}
    out = {name: (data.replace(bytes(root), bytes(destination)) if name.endswith(".py") else data, mode)
           for name, (data, mode) in files.items() if name != "SHA256SUMS"}
    body, mode = out["price143_floor_retry.py"]
    out["price143_floor_retry.py"] = once(body.decode(), GUARD_FLOOR, GUARD_FLOOR_BOUND).encode(), mode
    account, mode = out["production_account.py"]
    updated = (HERE / "production_account.py").read_bytes()
    need(b"def guarded_plan(" not in account and b"def guarded_plan(" in updated,
         "different epoch 147 accounting transition")
    out["production_account.py"] = updated, mode
    propagate_member_hashes(original, out)
    ledger.update(prior_shared_price=parent, revision=revision, production147_guard_floor_revision=revision)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    return destination, out


def repair_guard_geometry(files, parent, revision):
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", root.name)[1])
    destination = root.with_name(f"issued-price-v{version + 1}")
    ledger = json.loads(files["SOURCE.json"][0])
    need("production147_guard_floor_revision" in ledger and "production147_guard_geometry_revision" not in ledger,
         "different enrolled epoch 147 guard geometry parent")
    original = {name: data for name, (data, _) in files.items() if name.endswith(".py")}
    out = {name: (data.replace(bytes(root), bytes(destination)) if name.endswith(".py") else data, mode)
           for name, (data, mode) in files.items() if name != "SHA256SUMS"}
    body, mode = out["physical170_price.py"]
    anchor = "    candidates = []\n    for name,row in q.items():"
    lookup = '''    if ep == 147:
        import runpy
        entry = runpy.run_path(str(Path(__file__).with_name("production_account.py")))
        owner = entry["guarded_owner"]()
        need(owner and (owner["unit"], owner["invocation_id"]) == (unit, iid), "different epoch 147 geometry owner")
        entry["guarded_plan"](owner)
        accounting = q.get("production147_accounting")
        need(accounting is None or accounting["owner"] == owner, "epoch 147 changed after capacity pricing")
        return owner["guard_plan"]
'''
    out["physical170_price.py"] = once(body.decode(), anchor, lookup + anchor).encode(), mode
    propagate_member_hashes(original, out)
    ledger.update(prior_shared_price=parent, revision=revision, production147_guard_geometry_revision=revision)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    return destination, out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    pin = dict(path=str(args.parent), sha256=args.sha256)
    destination, result = derive(package(pin), pin, args.revision)
    print(json.dumps(dict(destination=str(destination), members=len(result), parent=pin), sort_keys=True))
