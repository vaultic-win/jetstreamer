"""Seal the quarter-core input route for epoch 169 after slot 73,430,871."""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73430871 as intake
import quarter169_after_73423877 as quarter
from following_prepare import git, need, read, reference, seal

PARENT = intake.ROOT / "input-operator-v1"
TARGET = intake.ROOT / "input-operator-v2"
PARENT_SEAL = "be3fcbfd8b0d1402c66e3113554fcc7c914168618524a97b5d057c1e00263355"
REFUSAL = "a8ea33ff5789cd546e6387adfc7fb33fbe9c282a1516ace8e9c3eca978c6ebeb"


def derive(text):
    def replace(before, after):
        nonlocal text
        need(text.count(before) == 1, "different input stage at " + before)
        text = text.replace(before, after, 1)

    policy = Path(quarter.__file__).read_text()
    functions = {item.name: ast.get_source_segment(policy, item) for item in ast.parse(policy).body
                 if isinstance(item, ast.FunctionDef) and item.name in {"observation_window", "fits_window"}}
    runtime = "\n\n".join(functions[name] for name in ("observation_window", "fits_window"))
    replace("OP = ROOT/'input-operator-v1'", "OP = ROOT/'input-operator-v2'")
    replace("BIND = Path('/run/horizon-169-input-73430871-v1')", "BIND = Path('/run/horizon-169-input-73430871-v2')")
    replace("def profile(mode,", f"RUNTIME={quarter.RUNTIME}\nEXIT_RESERVE={quarter.EXIT_RESERVE}\n\n{runtime}\n\n\ndef profile(mode,")
    replace(";cpu=500000", f";cpu={quarter.CPU}")
    replace("'CPUQuota=50%'", "'CPUQuota=25%'")
    replace("'RuntimeMaxSec=15min'", "f'RuntimeMaxSec={RUNTIME}s'")
    replace("roster,room=funding(custody);stamp=", "roster,room=funding(custody);room['observation_window']=observation_window(read(room['fleet']));stamp=")
    replace("intent=save(P/(action.upper()", "need(fits_window(p['observation_window']), 'input phase would overlap the next observation')\n        intent=save(P/(action.upper()")
    replace("within_limits=min(margin.values())>=0", "within_limits=min(margin.values())>=0 and fits_window(room['observation_window']),observation_window=room['observation_window']")
    compile(text, "stage.py", "exec")
    return text.encode()


def prepare(install):
    parent = dict(path=str(PARENT / "deployment-seal-receipt.json"), sha256=PARENT_SEAL)
    app = runpy.run_path(str(PARENT / "stage.py"))
    need(app["package"](PARENT) == parent, "different half-core package")
    pair, _, witness, credentials = app["inputs"]()
    refusal = read(dict(path=str(intake.P / "INPUT_FIT_1796163719732842160.json"), sha256=REFUSAL))
    need(refusal["operator"] == parent and refusal["checkpoint_pair"] == reference(intake.P / "CHECKPOINT_PAIR.json")
         and refusal["cpu_after_other_bookings"] == quarter.CPU
         and all(phase["margin"]["cpu"] == -quarter.CPU and not phase["within_limits"]
                 for phase in refusal["profiles"].values()), "different refused input quote")
    stage = derive((PARENT / "stage.py").read_text())
    candidate = {"__name__": "quarter_input_fixture"}
    exec(compile(stage, "stage.py", "exec"), candidate)
    fixture_room = dict(refusal, observation_window={"deadline": 4_102_444_800, "minimum_seconds": 330})
    for phase in ("fixture", "terminal", "bootstrap"):
        original = app["profile"](phase, pair, credentials, witness, fixture_room)
        profile = candidate["profile"](phase, pair, credentials, witness, fixture_room)
        need(profile["within_limits"] and profile["margin"]["cpu"] == 0
             and profile["memory_max"] == original["memory_max"] and profile["peak_home"] == original["peak_home"]
             and profile["pinned_uri"] == original["pinned_uri"], "different quarter-core input geometry")
    if not install:
        return dict(derived_sha256=sha256(stage).hexdigest(), cpu=quarter.CPU, phases=3, sealed=False)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__).resolve(), Path(quarter.__file__).resolve()):
        need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"), "unpublished quarter-core policy")
    staging = intake.ROOT / "input-source-v2"
    staging.mkdir(mode=0o700, exist_ok=True)
    need(staging.resolve(strict=True) == staging and staging.stat().st_uid == 0
         and not staging.stat().st_mode & 0o077, "different staging directory")
    script = staging / "stage.py"
    intake.prior.persist(script, stage, 0o444)
    return seal(TARGET, {"stage.py": (script, 0o444), "stream.py": (PARENT / "stream.py", 0o444)},
                intake.ROOT / "INPUT_OPERATOR_V2_PLAN.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the scoped operator owner")
    os.umask(0o077)
    print(json.dumps(prepare(args.mode == "seal"), sort_keys=True), flush=True)
