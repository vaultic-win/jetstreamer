"""Derive and issue the 172 compute settlement on the exact qualified shared parent."""
import argparse
import ast
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/"horizon_epoch170_checkpoint_suffix"),
                str(HERE.parents[1]/"horizon_epoch143_bounded_entry_20261126_v1/writer")]
import closed172_compute as credit
from closed_successor import persist
from derive143_bootstrap_retry import change, read_package
from following_prepare import ROOT, SEALER, SEALER_SHA, git, need, read, reference, save

FAMILY = ROOT/"epoch162-first-hourly-completion-20261127-v2"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
ANCHOR = "d72fbcff69aecf51c001a962ab73f777f0e8f1b67d0b0f4140213df28f7ea8e6"
TRACKED = ("closed172_compute.py", "prepare172.py", "stage_closed172_compute.py", "qualify_closed172_compute.py")


def revision():
    repo = HERE.parents[2]
    rev = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "refs/remotes/origin/account-updates")
    for name in TRACKED:
        path = HERE/name
        need(git(repo,"show",rev+":"+str(path.relative_to(repo))) == path.read_bytes(), "unpublished " + name)
    return rev


def current():
    versions = [(int(match[1]),p) for p in FAMILY.glob("issued-price-v*")
                if (match := re.fullmatch(r"issued-price-v([0-9]+)",p.name)) and (p/"deployment-seal-receipt.json").is_file()]
    return max(versions)[1]


def derive(previous, parent, target, revision):
    history = json.loads(previous["SOURCE.json"][0])
    old = Path(parent["path"]).parent
    cursor, lineage = parent, history
    version = re.fullmatch(r"issued-price-v([0-9]+)", old.name)
    need(version and old.parent == FAMILY and int(version[1]) >= 74, "invalid candidate parent")
    for number in range(int(version[1]),74,-1):
        need(cursor["path"] == str(FAMILY/f"issued-price-v{number}"/"deployment-seal-receipt.json"),
             "changed parent registration")
        cursor = lineage["prior_shared_price"]
        previous_dir = FAMILY/f"issued-price-v{number-1}"
        need(cursor == reference(previous_dir/"deployment-seal-receipt.json"), "moved parent or missing predecessor")
        lineage = json.loads(read_package(previous_dir,cursor["sha256"])["SOURCE.json"][0])
    need(cursor == credit.pin(FAMILY/"issued-price-v74"/"deployment-seal-receipt.json",ANCHOR)
         and parent["path"] == str(old/"deployment-seal-receipt.json") and history["publication167"] and history["closed_fourth_preparation"] and history["checkpoint169_73286733_interface"]
         and credit.FIELD not in history and not {"closed172_compute.py","prepare172.py"}.intersection(previous),
         "moved parent, incomplete 143/162/167/169/170 registration, or 172 already returned")
    need(target == old.with_name("issued-price-v"+str(int(old.name.split("-v")[1])+1)), "nonadjacent provider")
    files = {name:(body.replace(bytes(old),bytes(target)) if name.endswith(".py") else body,mode)
             for name,(body,mode) in previous.items() if name != "SHA256SUMS"}
    def edit(name, anchor, new):
        body, mode = files[name]
        files[name] = change(body.decode(),anchor,new).encode(),mode
    for name in ("closed172_compute.py","prepare172.py"):
        files[name] = (HERE/name).read_bytes(),0o444
    anchor = "    # Historical standalone read deployments predate the assembly reservation."
    edit("continuation_price.py", anchor, '''    closed172 = runpy.run_path(str(Path(__file__).with_name("closed172_compute.py")))
    closed172["settle"](prior,result)

'''+anchor)
    edit("capacity.py", "'released167_ram.py','scan167_price.py'}",
         "'released167_ram.py','scan167_price.py','closed172_compute.py','prepare172.py'}")
    debit = ('    debit = subprocess.run([str(publication), "account"], input=json.dumps(whole), text=True,\n'
             '                           check=True, capture_output=True, timeout=120)\n')
    # Keep the 167 account and its return verbatim for the already-prepared
    # 172 serial publisher registration. Its own native account may follow.
    edit("capacity.py",debit,'    closed172 = runpy.run_path(str(STOPPED.parent/"closed172_compute.py"))\n'
         '    closed172["expose"](whole)\n' + debit + '    closed172["confirm"](json.loads(debit.stdout),core)\n')
    history.update(revision=revision,prior_shared_price=parent)
    history[credit.FIELD] = dict(approved=credit.pin(credit.P/"ROOT_PLUGIN_AND_TERMINAL_ACCEPTED.json",credit.ACCEPT),
        returned_ram=credit.RETURN, retained_guard_ram=credit.G, retained_home_cap=288*credit.G,
        residual_services=credit.RESIDUAL, new_physical_credit=0)
    files["SOURCE.json"] = (json.dumps(history,indent=2,sort_keys=True)+"\n").encode(),0o444
    return files


def plan(stage, parent, rev):
    old = Path(parent["path"]).parent
    target = old.with_name("issued-price-v"+str(int(old.name.split("-v")[1])+1))
    previous = read_package(old,parent["sha256"])
    result = derive(previous,parent,target,rev)
    names = []
    members = stage/"members"
    members.mkdir(mode=0o700,exist_ok=True)
    for name,(content,mode) in sorted(result.items()):
        need(Path(name).name == name, "indirect member")
        if name.endswith(".py"):
            ast.parse(content,name)
        path = members/name
        persist(path, content)
        names.append(dict(name=name,source=str(path),sha256=sha256(content).hexdigest(),mode=mode))
    return save(stage/"PLAN.json",dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(target),members=names))


def install(plan_ref):
    need(reference(SEALER)["sha256"] == SEALER_SHA, "different native sealer")
    proof = read(plan_ref)
    target = Path(proof["destination"])
    subprocess.run([str(SEALER),plan_ref["path"],"--plan-sha256",plan_ref["sha256"],"--self-sha256",SEALER_SHA],
                   check=True,capture_output=True,text=True)
    result = reference(target/"deployment-seal-receipt.json")
    need(read(result)["plan_sha256"] == plan_ref["sha256"], "different final issuance")
    return result


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("phase",choices=("stage","fixture","issue"))
    arg.add_argument("work",type=Path)
    arg.add_argument("parent",type=Path)
    arg.add_argument("parent_sha256")
    opts = arg.parse_args()
    stage = opts.work
    need(os.geteuid()==0 and stage.resolve(strict=True) == stage and stage.is_relative_to("/home/sol/.jetstreamer-private")
         and stage.is_dir() and stage.lstat().st_uid==0 and stage.lstat().st_mode & 0o077 == 0
         and re.fullmatch(r"[0-9a-f]{64}",opts.parent_sha256), "unsafe private staging directory or seal")
    parent = credit.pin(opts.parent,opts.parent_sha256)
    rev = revision()
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        old = current()
        need(parent == reference(old/"deployment-seal-receipt.json"), "an intervening provider now owns this roster")
        plan_ref = plan(stage,parent,rev)
        report = dict(plan=plan_ref,parent=parent,revision=rev,destination=read(plan_ref)["destination"])
        if opts.phase == "fixture":
            import qualify_closed172_compute as check
            report["checks"] = check.native(stage,parent,plan_ref)
            report = save(stage/"QUALIFIED.json",report)
        if opts.phase == "issue":
            accepted = read(reference(stage/"QUALIFIED.json"))
            need(all(accepted[k] == v for k,v in report.items()) and accepted["checks"]["native_full_roster"]
                 and accepted["checks"]["returned_ram"] == credit.RETURN, "qualification belongs to another parent or plan")
            report["price"] = install(plan_ref)
            report["qualification"] = reference(stage/"QUALIFIED.json")
            report = save(stage/"ISSUED.json",report)
        print(json.dumps(report,sort_keys=True))


if __name__ == "__main__":
    main()
