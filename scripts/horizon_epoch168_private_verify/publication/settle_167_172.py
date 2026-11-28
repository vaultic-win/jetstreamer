"""Qualify and issue the closed 167 subleases and measured 172 finalizer residency."""
import argparse
import copy
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
from derive_v38 import PRICES, f, read_package
from derive_v39 import change
from qualify_v39 import isolate, refuses, LOCK
from stage_adjacent_hourly170 import frozen, persist_members, recent
import scan167_price as scanner

BASE = f.ROOT / "epoch143-third-hourly-20261128-v1"
SOURCES = {"finalizing172.py": "8dfff24e82071c2c5a86a77264761f7c63258fd09c3615600289652275218f55",
           "scan167_price.py": "c5fea39a04e8a26b297cc4ee435a55315ea1c55de6d1d944a38b30b874b28e9c"}


def current():
    number, directory = recent(PRICES, r"issued-price-v([1-9][0-9]*)", True)
    return number, directory, frozen(directory / "deployment-seal-receipt.json")


def revision():
    head = f.git(REPO, "rev-parse", "HEAD").decode().strip()
    f.git(REPO, "merge-base", "--is-ancestor", head, "origin/account-updates")
    for path in [Path(__file__).resolve(), *(HERE / name for name in SOURCES)]:
        f.need(f.git(REPO, "show", head + ":" + str(path.relative_to(REPO))) == path.read_bytes(),
               "different committed accountant " + path.name)
    return head


def members(directory, destination, parent, head):
    original = read_package(directory, parent["sha256"])
    files = {k: (v.replace(bytes(directory), bytes(destination)) if k.endswith(".py") else v, mode)
             for k, (v, mode) in original.items()}
    info = json.loads(original["SOURCE.json"][0])
    f.need(info["private_scan_167"] == scanner.QUAL and info["returned_unassigned_167_ram"] == scanner.RETURN
           and info["third143_contract_sha256"] and info["adjacent_hourly170_interface"]
           and "post_assembly_167_ram_return" not in info, "unexpected prior price lineage")
    for name, digest in SOURCES.items():
        f.need(sha256(original[name][0]).hexdigest() == digest and original[name][1] == 0o444,
               "prior accountant changed " + name)
        files[name] = (HERE / name).read_bytes(), 0o444

    def replace(name, anchor, body):
        data, mode = files[name]
        files[name] = change(data.decode(), anchor, body).encode(), mode

    # The outer availability reads encompass all of the inherited native quotes.
    anchor = "    before = core.availability()"
    replace("after_stop.py", anchor, """    finalizer = runpy.run_path(str(directory/'finalizing172.py'))
    first172 = finalizer['anonymous_sample'](core)
""" + anchor)
    anchor = "    verification = cap['verification168'](fleet['retry9_auxiliary_commitments'])"
    replace("after_stop.py", anchor, """    finalizer['account_anonymous'](native,first172,finalizer['anonymous_sample'](core))
""" + anchor)
    anchor = '    handback["ratify_base"](base,core)\n    scan167 = runpy.run_path(str(STOPPED.parent/"scan167_price.py"))'
    replace("capacity.py", anchor, '''    scan167 = runpy.run_path(str(STOPPED.parent/"scan167_price.py"))
    scan167["price_post_assembly"](base,core)
    handback["ratify_base"](base,core)''')
    anchor = "    final = scan167['allocate'](returned,scan167['claimant'](returned['package']))"
    replace("capacity.py", anchor, anchor + "\n    final = scan167['settle_post_assembly'](final,core)")
    info.update(revision=head, prior_shared_price=parent, post_assembly_167_ram_return=scanner.SECOND_RETURN,
                anonymous_172_finalizer="Pss_Anon and zero-swap cgroup anon bracket host availability")
    files["SOURCE.json"] = (json.dumps(info, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return files


def geometry(q):
    lane = q["third_hourly_143_accounting"]
    ram172 = q["base_169"]["native"]["original172_parent_residency"]
    grant = q[scanner.RETURN_FIELD]
    f.need(q["available_ram"] - q["required_ram"] == q["ram_margin"]
           and ram172["nonresident_commitment"] + ram172["realized_bytes"] == 68 << 30
           and grant["returned_bytes"] == scanner.SECOND_RETURN and grant["retained_guard"] == 1 << 30
           and q["closed_167_suballocations"]["remaining_producer_ram"] == 10 << 30 and not q["resource_credit_bytes"],
           "inconsistent returned reservation or final availability")
    return dict(phase=lane["phase"], charged=lane["charged"], fits=q["fits"], home_margin=q["home_margin"],
                ram_margin=q["ram_margin"], available_ram=q["available_ram"], required_ram=q["required_ram"],
                original172_anonymous_bytes=ram172["realized_bytes"], returned167_bytes=grant["returned_bytes"])


def scenarios(directory, package, stage):
    entry = runpy.run_path(str(directory / "capacity.py"))
    core = runpy.run_path(str(directory / "continuation_price.py"))["prior"]
    scan = runpy.run_path(str(directory / "scan167_price.py"))
    finalizer = runpy.run_path(str(directory / "finalizing172.py"))
    ordinary = entry["whole_roster"]()
    prospective = entry["third143_roster"]()
    pre = prospective["third_hourly_143_accounting"]
    f.need(ordinary["third_hourly_143_accounting"]["phase"] == "prepared" and pre["phase"] == "prospective"
           and pre["charged"] and pre["additional_ram"] == 36 << 30 and not pre["owner"],
           "changed third 143 prestart contract")
    floor = pre["minimum_sibling_floor"] + min(1 << 30, max(0, prospective["home_margin"] // 4))
    held = dict(phase="held", unit="horizon-qualify-143-third-hourly-20261128-v1.service", iid="a" * 32,
                actor=dict(fixture=True), floor=floor, physical=pre["current_tree"])
    original_run = runpy.run_path

    def project_owner(path, *args, **kwargs):
        module = original_run(path, *args, **kwargs)
        if Path(path) == directory / "third143_account.py":
            reserve = module["reserve"]
            def held_reserve(whole, observed, *, prospective=False):
                f.need(observed is None and not prospective, "held fixture would replace a real owner")
                return reserve(whole, held)
            module["reserve"] = held_reserve
        return module

    # The native producer stays idle in this namespace. Inject only its held
    # contract into the allocator; all later joint runways and guards run normally.
    with patch.object(runpy, "run_path", project_owner):
        post = entry["whole_roster"]()
    post_lane = post["third_hourly_143_accounting"]
    f.need(all(q["package"] == package and q["fleet"] == ordinary["fleet"] and q["writer"] == ordinary["writer"]
               for q in (ordinary, prospective, post)) and post_lane["phase"] == "held" and post_lane["owner"] == held
           and post_lane["additional_ram"] == 36 << 30 and post_lane["minimum_sibling_floor"] >= floor,
           "held price lost its floor, parent fleet, or full 143 RAM debit")
    # Exercise the deployed launcher's exact booking and owner checks without a live systemd or receipt mutation.
    operator = runpy.run_path(str(BASE / "operator-third-v1/launch_third_hourly143.py"))
    checked = operator["checked_roster"]
    booking = dict(fleet=post["fleet"], writer=post["writer"], price_seal=package, price=dict(path=str(directory / "capacity.py")))
    def consume(row, expected, owner=None):
        def reply(*argv):
            f.need(argv[-2:] == (booking["price"]["path"], expected), "wrong sealed entry")
            return json.dumps(row)
        with patch.dict(checked.__globals__, run=reply, ref=lambda _: held["actor"],
                        durable=lambda *_: dict(path="isolated-refusal")):
            return checked(booking, held=owner)
    refusals = []
    for row, target, actor in ((prospective, "third143_roster", None),
                               (post, "whole_roster", dict(producer_invocation_id=held["iid"]))):
        if row["fits"] and min(row["home_margin"], row["ram_margin"]) > 0:
            f.need(consume(row, target, actor) == row, "launcher rejected funded " + target)
        else:
            refusals.append(refuses(lambda: consume(row, target, actor), "genuine unfunded " + target))
    refusals.append(refuses(lambda: scan["settle_post_assembly"](copy.deepcopy(ordinary),core), "duplicate 167 settlement"))
    foreign = copy.deepcopy(ordinary)
    del foreign[scanner.RETURN_FIELD]
    foreign["closed_167_suballocations"]["guard_ram_separate"] -= 1
    refusals.append(refuses(lambda: scan["settle_post_assembly"](foreign,core), "underfunded 167 guard"))
    original, _ = core.read(scan["BASELINE"], scan["BASELINE_SHA"])
    original["base_169"][scanner.RETURN_FIELD] = ordinary["base_169"][scanner.RETURN_FIELD]
    original["returned_unassigned_167_ram"]["previous_ram_margin"] = ordinary["base_169"][scanner.RETURN_FIELD]["previous_ram_margin"] + scanner.SECOND_RETURN
    for label in ("foreign named sublease", "overdrawn scan"):
        bad = copy.deepcopy(original)
        if label == "foreign named sublease":
            bad["closed_167_suballocations"]["phases"]["source_qualification"]["invocation"] = "f" * 32
        else:
            bad[scanner.FIELD]["reserved_scan_ram"] += 1
            bad["closed_167_suballocations"]["private_scan167"] = bad[scanner.FIELD]
        refusals.append(refuses(lambda: scan["settle_post_assembly"](bad,core), label))
    native = copy.deepcopy(ordinary["base_169"]["native"])
    ram = native["original172_parent_residency"]
    refusals.append(refuses(lambda: finalizer["account_anonymous"](native,ram["before"],ram["after"]), "duplicate 172 residency"))
    del native["original172_parent_residency"]
    if ram["after"]:
        wrong = dict(ram["after"], invocation="0" * 32)
        refusals.append(refuses(lambda: finalizer["account_anonymous"](native,ram["before"],wrong), "foreign 172 owner"))
    low = dict(post, fits=False, ram_margin=-1)
    refusals.append(refuses(lambda: consume(low, "whole_roster", dict(producer_invocation_id=held["iid"])), "short held RAM"))
    if post["fits"]:
        refusals.append(refuses(lambda: consume(post, "whole_roster", dict(producer_invocation_id="f"*32)), "foreign held 143"))
    records = {label: f.save(stage / (label + ".json"), row)
               for label, row in (("ordinary", ordinary), ("prospective", prospective), ("held-fixture", post))}
    return dict(outcomes=[geometry(q) for q in (ordinary, prospective, post)], evidence=records,
                refusals=refusals, fleet=ordinary["fleet"], writer=ordinary["writer"], live_143_started=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("qualify", "issue"))
    p.add_argument("parent_sha256")
    p.add_argument("--qualification", type=Path)
    args = p.parse_args()
    f.need(os.geteuid() == 0 and __debug__, "validated root accountant required")
    head = revision()
    with LOCK.open("rb") as lock:
        if args.action == "issue":
            fcntl.flock(lock, fcntl.LOCK_EX)
        number, original, prior = current()
        target = PRICES / f"issued-price-v{number+1}"
        stage = BASE / ("ram-qualification-" + args.parent_sha256[:12] + "-" + head[:12])
        if args.action == "issue":
            f.need(args.qualification and args.qualification.resolve() == args.qualification
                   and args.qualification.parent.parent == stage, "expected an exact private qualification")
            proof = f.read(frozen(args.qualification))
            f.need(proof["source"] == head and proof["parent"]["sha256"] == args.parent_sha256
                   and proof["checks"]["live_143_started"] is False, "different qualified source or parent")
            if prior != proof["parent"]:
                current_source = f.read(frozen(original / "SOURCE.json"))
                f.need(current_source["prior_shared_price"] == proof["parent"] and current_source["revision"] == head,
                       "a different price already succeeded the qualification")
                manifest = {r["name"]: [r["sha256"],r["mode"]] for r in f.read(prior)["members"]}
                f.need(manifest == proof["members"], "already issued price differs from the fixture")
                print(json.dumps(dict(issued=prior, qualification=frozen(args.qualification))))
                return
        f.need(prior["sha256"] == args.parent_sha256 and number >= 47, "shared price advanced; requalify its exact successor")
        files = members(original, target, prior, head)
        stage.mkdir(mode=0o700, exist_ok=True)
        inputs = persist_members(stage / "members", files, original)
        manifest = {k: [f.reference(path)["sha256"], f"{mode:04o}"] for k, (path, mode) in inputs.items()}
        if args.action == "qualify":
            f.need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private mount namespace")
            subprocess.run(["mount", "-t", "tmpfs", "-o", "size=32M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            # Namespace exit dismantles the mounts and the tmpfs, including on a failed fixture.
            isolate(Path(tempfile.mkdtemp(dir="/tmp")))
            sealed = f.seal(target, inputs, stage / "PLAN.json")
            attempt = Path(tempfile.mkdtemp(dir=stage, prefix="checks-"))
            checks = scenarios(target, sealed, attempt)
            verified = f.save(attempt / "QUALIFIED.json", dict(source=head, parent=prior, members=manifest, checks=checks))
            print(json.dumps(dict(qualification=verified, outcomes=checks["outcomes"])))
        else:
            f.need(proof["members"] == manifest and proof["checks"]["evidence"]
                   and all(f.read(pin)["fleet"] == proof["checks"]["fleet"] for pin in proof["checks"]["evidence"].values()),
                   "qualified members or fleet evidence changed")
            sealed = f.seal(target, inputs, stage / "PLAN.json")
            print(json.dumps(dict(issued=sealed, qualification=frozen(args.qualification))))


if __name__ == "__main__":
    main()
