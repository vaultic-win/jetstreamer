"""Keep the V45 portfolio and deliver its original timestamp to the sealed 167 caller."""
import argparse
import ast
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
from derive_v38 import PRICES, f, read_package
from closed_successor import persist
from qualify_v39 import LOCK
import scan167_price as scan

OLD = PRICES / "issued-price-v45"
NEW = PRICES / "issued-price-v46"
PRIOR = dict(path=str(OLD / "deployment-seal-receipt.json"),
             sha256="a03f884c2ee6b0a2da5fa170b407409c04b570aa092e81956f88bb8cbb92f9ca")
ORIGINAL = "def whole_roster():\n    return complete_roster(False)"
COMPATIBLE = '''def whole_roster():
    quote = complete_roster(False)
    if quote["private_verification167"]["for_exact_admitter"]:
        # The registered V1 admission compares the original fractional timestamp
        # against a clock truncated to whole seconds. Let that clock catch up.
        recorded = quote["recorded_unix_seconds"]
        now = time.time()
        need(0 <= now - recorded <= 150, "private 167 price timestamp is outside the 150-second window")
        if int(now) < recorded:
            time.sleep(int(recorded) + 1 - now)
            now = time.time()
        need(0 <= now - recorded <= 150 and 0 <= int(now) - recorded <= 150,
             "private 167 price timestamp is outside the sealed caller window")
    return quote'''


def published():
    revision = f.git(REPO, "rev-parse", "HEAD").decode().strip()
    f.git(REPO, "merge-base", "--is-ancestor", revision, "refs/remotes/origin/account-updates")
    for name in ("derive_v46.py", "qualify_v46.py"):
        path = HERE / name
        f.need(f.git(REPO, "show", revision + ":" + str(path.relative_to(REPO))) == path.read_bytes(),
               "unpublished V46 source " + name)
    return revision


def predecessors():
    f.need(f.reference(Path(PRIOR["path"])) == PRIOR, "different V45 predecessor")
    return read_package(OLD, PRIOR["sha256"])


def latest():
    return max(int(p.name.removeprefix("issued-price-v")) for p in PRICES.glob("issued-price-v*")
               if p.name.removeprefix("issued-price-v").isdigit() and (p / "deployment-seal-receipt.json").is_file())


def derive(revision):
    original = predecessors()
    result = {n: ((b.replace(bytes(OLD), bytes(NEW)) if n.endswith(".py") else b), mode)
              for n, (b, mode) in original.items()}
    cap, mode = result["capacity.py"]
    f.need(cap.count(ORIGINAL.encode()) == 1 and result["scan167_price.py"] == original["scan167_price.py"],
           "different V45 entry or qualified claimant")
    result["capacity.py"] = cap.replace(ORIGINAL.encode(), COMPATIBLE.encode()), mode
    info = json.loads(original["SOURCE.json"][0])
    f.need(info["private_scan_167"] == scan.QUAL == f.reference(Path(scan.QUAL["path"]))
           and f.reference(Path(scan.IMAGE["path"])) == scan.IMAGE, "different 167 verifier")
    info.update(revision=revision, prior_shared_price=PRIOR, private_167_timestamp_consumer=scan.IMAGE)
    result["SOURCE.json"] = (json.dumps(info, sort_keys=True, indent=2) + "\n").encode(), original["SOURCE.json"][1]
    return result


def plan(stage, revision):
    members = stage / "members"
    members.mkdir(mode=0o700, exist_ok=True)
    rows = []
    for name, (body, mode) in derive(revision).items():
        if name.endswith(".py"):
            ast.parse(body, filename=name)
        path = members / name
        persist(path, body)
        rows.append(dict(name=name, source=str(path), sha256=f.reference(path)["sha256"], mode=mode))
    return f.save(stage / "PLAN.json", dict(schema="jetstreamer-sealed-deployment-plan-v1",
                                           destination=str(NEW), members=rows))


def install(binding):
    doc = f.read(binding)
    f.need(doc["destination"] == str(NEW), "wrong V46 destination")
    members = {row["name"]: (Path(row["source"]), row["mode"]) for row in doc["members"]}
    f.need(len(members) == len(doc["members"]), "duplicate V46 member")
    return f.seal(NEW, members, Path(binding["path"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("prepare", "issue"))
    p.add_argument("stage", type=Path)
    args = p.parse_args()
    os.umask(0o077)
    f.need(os.geteuid() == 0 and __debug__, "use the production sealer with validation")
    stage = args.stage.resolve()
    stage.mkdir(mode=0o700, exist_ok=True)
    rev = published()
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        installed = NEW.is_dir()
        f.need(latest() == (46 if installed else 45) and (not installed or args.action == "issue"),
               "V45 is no longer the next deployment's predecessor")
        prepared = plan(stage, rev)
        if args.action == "prepare":
            print(json.dumps(dict(plan=prepared, revision=rev, prior=PRIOR)))
            return
        qa = {}
        for case in ("positive", "expired", "future"):
            ref = f.reference(stage / (case + ".json"))
            evidence = f.read(ref)
            f.need(evidence["production_plan"] == prepared and evidence["revision"] == rev
                   and evidence["case"] == case and evidence["examined"] == scan.IMAGE
                   and evidence["qualification"] == scan.QUAL and evidence["passed"]
                   and not evidence["launched"], "different native fixture " + case)
            qa[case] = ref
        seal = install(prepared)
        result = f.save(stage / "ISSUED.json", dict(provider=seal, plan=prepared, prior=PRIOR,
                        revision=rev, fixtures=qa, verifier=scan.IMAGE, qualification=scan.QUAL))
        print(json.dumps(dict(issued=result, provider=seal, plan=prepared)))


if __name__ == "__main__":
    main()
