"""Stage a shared capacity provider that can read the sealed epoch 170 guard retirement."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import capture_enrollment as capture
from capture_enrollment_runtime import need
from following_prepare import git
from registration_provider import once, package, propagate_member_hashes


def derive(parent, revision, scratch):
    root = Path(parent["path"]).parent
    need(root.name == "issued-price-v182", "different guard-retirement provider parent")
    destination = root.with_name("issued-price-v183")
    before = package(parent)
    original = {name: data for name, (data, _) in before.items() if name.endswith(".py")}
    out = {name: (data.replace(bytes(root), bytes(destination)) if name.endswith(".py") else data, mode)
           for name, (data, mode) in before.items() if name != "SHA256SUMS"}

    source = HERE.parent / "horizon_epoch162_split_price/after_stop.py"
    need(git(HERE.parents[1], "show", f"{revision}:{source.relative_to(HERE.parents[1])}") == source.read_bytes(),
         "guard retirement source differs from the published revision")
    code = source.read_text()
    helper = code[code.index("RETIRED_GUARD = ("):code.index("def stopped(")]
    raw, mode = out["after_stop.py"]
    text = once(raw.decode(), "from pathlib import Path\n", "from pathlib import Path\nimport json\n")
    index = text.index("def stopped(")
    text = text[:index] + helper + text[index:]
    start = text.index("    scope = core.bound(release['interface'])", text.index("def stopped("))
    end = text.index("    row = fleet['current_private170_bounded_successor']", start)
    need("changed retained epoch 170 guard" in text[start:end], "retained guard check changed upstream")
    replacement = "    timer = retained_guard(core, release, fleet['current_private170_bounded_successor']['phase'])\n"
    out["after_stop.py"] = (text[:start] + replacement + text[end:]).encode(), mode

    propagate_member_hashes(original, out)
    retired, _ = capture.stable(capture.RUNTIME / "epoch166-write-capture-20261202-v1/RETIRED_ORPHAN_170_GUARD.json")
    setup, mode = out["SOURCE.json"]
    provenance = json.loads(setup)
    provenance.update(retired170_prior_provider=parent, retired170_guard=retired, retired170_provider_revision=revision)
    out["SOURCE.json"] = (json.dumps(provenance, sort_keys=True, indent=2) + "\n").encode(), mode

    members = []
    scratch.mkdir(mode=0o700)
    for name, (data, mode) in sorted(out.items()):
        if name.endswith(".py"):
            compile(data, str(destination / name), "exec")
        source = scratch / name
        with source.open("xb") as stream:
            stream.write(data)
        members.append(dict(name=name, source=str(source), sha256=sha256(data).hexdigest(), mode=mode))
    return dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=str(destination), members=members)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    need(os.geteuid() == 0 and args.scratch.resolve() == args.scratch and
         args.scratch.is_relative_to(Path("/home/sol/.jetstreamer-private")), "use private controller staging")
    os.umask(0o077)
    provider, _ = capture.parents()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    print(json.dumps(derive(provider, revision, args.scratch), sort_keys=True), flush=True)
