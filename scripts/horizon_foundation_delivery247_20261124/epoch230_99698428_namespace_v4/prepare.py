"""Root-only future operation. Render and Rust-seal only the new worker EOF kit."""
import argparse
import json
import os
import re
import runpy
import subprocess
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
P = SimpleNamespace(**runpy.run_path(str(HERE/"policy.py")))
D = P.D
SEALER = P.V/"horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"
SEAL_SHA = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
SCRIPTS = "scripts/horizon_foundation_delivery247_20261124"
OPERATORS = ("fixture.py", "policy.py", "guard_proof.py", "probe.py", "prepare.py")
RUNTIME = set(OPERATORS) - {"prepare.py"} | P.PAIR_MODULES.keys() | P.SOURCE_MODULES.keys()


def encode(v):
    return (json.dumps(v, indent=2, sort_keys=True) + "\n").encode()


def members():
    return {**{name: HERE/name for name in OPERATORS},
            **{name: P.dependency(name) for name in P.PAIR_MODULES.keys() | P.SOURCE_MODULES.keys()}}


def mapping():
    return {SCRIPTS + "/" + p.parent.name + "/" + name: D.ref(p)["sha256"] for name,p in members().items()}


def render_files(phase, history, controls, revision, sources):
    assert phase == P.EOF
    plan = P.render(phase, history, controls, revision, sources)
    data = {name: p.read_bytes() for name,p in members().items() if name in RUNTIME}
    assert set(data) == RUNTIME
    assert all(sources[SCRIPTS + "/" + p.parent.name + "/" + name] == D.sha(p.read_bytes())
               for name,p in members().items())
    raw = encode(plan)
    data["namespace-plan.json"] = raw
    runner = data["fixture.py"]
    for token, value in ((b"__NAMESPACE_PHASE__",phase), (b"__SEALED_NAMESPACE_PLAN_SHA__",D.sha(raw))):
        assert runner.count(token) == 1
        runner = runner.replace(token, value.encode())
    data["fixture.py"] = runner
    data["source-candidate.json"] = D.file(P.CANDIDATE).read_bytes()
    data["epoch-hashes.txt"] = D.file(history[1]["checkpoint_names"]).read_bytes()
    assert D.sha(data["source-candidate.json"]) == P.CANDIDATE["sha256"]
    assert D.sha(data["epoch-hashes.txt"]) == plan["checkpoint_names"]["sha256"]
    return data


def write(p, raw):
    if p.exists():
        assert D.file(P.pin(p,D.sha(raw))).read_bytes() == raw
    else:
        with p.open("xb") as f:
            os.fchmod(f.fileno(), 0o400)
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        directory = os.open(p.parent, os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    return D.ref(p)


def deploy(directory, phase, data):
    assert phase == P.EOF
    target = P.kit(phase)
    directory.mkdir(mode=0o700, exist_ok=True)
    check_directory(directory)
    rows = []
    for name,raw in sorted(data.items()):
        record = write(directory/name, raw)
        rows.append(dict(name=name, source=record["path"], sha256=record["sha256"],
                         mode=0o555 if name=="fixture.py" else 0o444))
    deployment = dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=str(target), members=rows)
    manifest = write(directory/"deployment-plan.json", encode(deployment))
    assert D.ref(SEALER)["sha256"] == SEAL_SHA
    if not target.exists():
        subprocess.run([str(SEALER), manifest["path"], "--plan-sha256", manifest["sha256"],
                        "--self-sha256", SEAL_SHA], check=True)
    assert set(p.name for p in target.iterdir()) == set(data) | {"deployment-seal-receipt.json", "SHA256SUMS"}
    seal = D.ref(target/"deployment-seal-receipt.json")
    record = D.bound(seal)
    assert record["plan_sha256"] == manifest["sha256"] and record["sealer_sha256"] == SEAL_SHA
    for row in rows:
        path = target/row["name"]
        assert D.file(P.pin(path,row["sha256"])) == path and path.stat().st_mode & 0o7777 == row["mode"]
    return dict(plan=manifest, seal=seal, namespace_plan=D.ref(target/"namespace-plan.json"),
                fixture=D.ref(target/"fixture.py"))


def check_directory(p):
    assert p.resolve(strict=True) == p and p.is_dir() and p.stat().st_uid == 0 and not p.stat().st_mode & 0o077


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--seal", required=True, action="store_true")
    args = parser.parse_args()
    assert __debug__ and os.geteuid()==0 and re.fullmatch("[0-9a-f]{40}",args.revision)
    assert HERE.name=="epoch230_99698428_namespace_v4" and HERE.parent.name==Path(SCRIPTS).name
    assert args.stage.is_absolute() and args.stage.resolve()==args.stage and args.stage.is_relative_to(P.HOME)
    assert args.stage.name=="namespace-99698428-v1009-dec12-v4"
    tip = D.git("rev-parse","origin/account-updates").decode().strip()
    D.git("merge-base","--is-ancestor",P.INTEGRATION,args.revision)
    D.git("merge-base","--is-ancestor",args.revision,tip)
    sources = mapping()
    for rev in (args.revision,tip):
        D.blobs(rev,sources | P.SOURCE_RUST)
    P.v3_sources(args.revision)
    P.v3_sources(tip)
    history = P.history()
    audit = P.controls(tip)
    kits = {phase:render_files(phase,history,audit,args.revision,sources) for phase in (P.EOF,)}
    assert not P.PRODUCTION.exists()
    for phase in kits:
        assert not P.root(phase).exists() and not (P.kit(phase)/"scope.json").exists()
    args.stage.mkdir(mode=0o700,exist_ok=True)
    check_directory(args.stage)
    records = {phase:deploy(args.stage/phase,phase,data) for phase,data in kits.items()}
    print(json.dumps(write(args.stage/"sealed.json",encode(dict(revision=args.revision,
        published_tip=tip, kits=records, controls=P.REFS, source=P.CANDIDATE,
        admission_issued=False, production_admitted=False, publication_authorized=False)))))


if __name__=="__main__":
    main()
