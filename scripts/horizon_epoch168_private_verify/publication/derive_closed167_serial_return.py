"""Derive an isolated shared price successor for the closed 167 serial reservation."""

import argparse
import ast
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from enroll146 import member, shared
from following_prepare import save

ACCOUNT = "closed167_serial_return.py"
FIELD = "returned_closed167_serial_ram"


def register(files, ledger):
    if ACCOUNT in files:
        shared.need(ledger.get(FIELD) == 10 << 30, "different closed 167 RAM return lineage")
        return
    shared.need(FIELD not in ledger and "post_assembly_167_ram_return" in ledger
                and "publication167_current_reader" in ledger and "publication172" in ledger,
                "missing original epoch 167 serial reservation")
    raw, mode = files["capacity.py"]
    body = shared.once(raw.decode(), "'verification170_roster.py'",
                       f"'verification170_roster.py', '{ACCOUNT}'")
    complete, = (node for node in ast.parse(body).body
                 if isinstance(node, ast.FunctionDef) and node.name == "complete_roster")
    end = complete.body[-1]
    shared.need(isinstance(end, ast.Return) and isinstance(end.value, ast.Name) and end.value.id == "whole",
                "different complete roster structure")
    lines = body.splitlines(keepends=True)
    lines[end.lineno - 1:end.lineno - 1] = [
        "    if not prep143:\n",
        f'        return runpy.run_path(str(STOPPED.parent / "{ACCOUNT}"))["settle"](whole, core.bound)\n',
    ]
    member(files, "capacity.py", "".join(lines), mode)
    member(files, ACCOUNT, (HERE / ACCOUNT).read_text())
    ledger[FIELD] = 10 << 30


def derive(parent, revision):
    current = Path(parent["path"]).parent
    version = int(current.name.removeprefix("issued-price-v"))
    target = current.with_name(f"issued-price-v{version + 1}")
    files = shared.package(parent)
    ledger = json.loads(files["SOURCE.json"][0])
    shared.need(ACCOUNT not in files and FIELD not in ledger and "post_assembly_167_ram_return" in ledger
                and "publication167_current_reader" in ledger and "publication172" in ledger,
                "different or already settled shared price")
    originals = {name: body for name, (body, _) in files.items() if name.endswith(".py")}
    outputs = {
        name: (body.replace(bytes(current), bytes(target)) if name.endswith(".py") else body, mode)
        for name, (body, mode) in files.items() if name != "SHA256SUMS"
    }
    register(outputs, ledger)
    shared.propagate_member_hashes(originals, outputs)
    ledger.update(revision=revision, prior_shared_price=parent)
    member(outputs, "SOURCE.json", json.dumps(ledger, sort_keys=True, indent=2) + "\n")
    return target, outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("revision")
    args = parser.parse_args()
    shared.need(os.geteuid() == 0, "read the sealed parent with native custody")
    parent, writer = shared.current()
    target, files = derive(parent, args.revision)
    shared.need(shared.current() == (parent, writer), "parent moved during derivation")
    shared.need(args.output.is_relative_to(shared.PRIVATE)
                and args.output.parent.resolve(strict=True) == args.output.parent,
                "use a new isolated source directory")
    for name, (body, _) in files.items():
        if name.endswith(".py"):
            compile(body, str(target / name), "exec")
    args.output.mkdir(mode=0o700)
    members = []
    for name, (body, mode) in sorted(files.items()):
        source = args.output / name
        fd = os.open(source, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o400)
        with os.fdopen(fd, "wb") as out:
            out.write(body)
        members.append(dict(name=name, source=str(source), sha256=shared.sha256(body).hexdigest(), mode=mode))
    plan = save(args.output / "DEPLOYMENT_PLAN.json", dict(
        schema="jetstreamer-sealed-deployment-plan-v1", destination=str(target), members=members,
    ))
    print(json.dumps(dict(parent=parent, writer=writer, candidate=target.name, deployment_plan=plan,
                          source_only=True, resource_credit_bytes=0)))


if __name__ == "__main__":
    main()
