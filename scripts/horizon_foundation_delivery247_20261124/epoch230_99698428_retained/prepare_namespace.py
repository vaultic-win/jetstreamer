"""Seal the exact measured source, plan and workerless runner after source qualification."""
import argparse
import hashlib
import json
import os
import runpy
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
V = Path("/var/lib/jetstreamer")
KIT = V / "horizon230-99698428-retained-workerless-dec12-v1"
OLD = V / "horizon230-99689371-retained-workerless-dec12-v1"
BUILD = V / "horizon230-99698428-retained-source-build-dec12-v1"
FIT = V / "horizon230-99698428-retained-source-build-dec12-v1/fit.py"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99698428-retained-v1-fixture-v1")
OLDROOT = ROOT.with_name("qualification-230-99689371-retained-v1-fixture-v1")
SEALER = V / "horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"


def ref(path):
    path = Path(path)
    assert path.resolve() == path and path.is_file()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def read(item):
    assert ref(item["path"]) == item
    return json.loads(Path(item["path"]).read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def source(build, candidate, packet, binding):
    checkout = HERE.parents[2]
    key = "tools/horizon257-source-profile/src/bin/epoch230_99698428_retained_source.rs"
    revision = build["build_checkout_revision"]
    git = ["git","-c","safe.directory="+str(checkout),"-C",str(checkout)]
    subprocess.run([*git,"merge-base","--is-ancestor",revision,"origin/account-updates"], check=True)
    assert build["source_hashes"] == {key: ref(checkout/key)["sha256"]}
    assert hashlib.sha256(subprocess.check_output([*git,"show",revision+":"+key])).hexdigest() == build["source_hashes"][key]
    source_fields(build,candidate,packet,binding)


def source_fields(build,candidate,packet,binding):
    assert all(build[k] is True for k in ("cgroup_drained", "actual_source_validation_succeeded", "tests_passed"))
    assert build["normal_test_count"] == 6 and build["pid1_success"].startswith("s=")
    assert candidate["schema"] == "foundation-230-99698428-retained-source-candidate-v1"
    assert (candidate["full"], candidate["overlap"], candidate["new"]) == tuple(packet[k] for k in ("full","overlap","new"))
    assert [candidate[k]["positions"] for k in ("full","overlap","new")] == [32784,23727,9057]
    assert candidate["held_inputs"] == packet["input_bindings"] and len(candidate["held_inputs"]) == 4
    assert candidate["closed_predecessor"] == binding["receipts"]
    assert candidate["seam"] == binding["actual_predecessor_checkpoint"]
    assert candidate["cold"] == packet["cold"] and candidate["intermediate"] == packet["intermediate"]
    assert [candidate[k]["slot"] for k in ("cold","intermediate","seam")] == [99665644,99681184,99689371]
    assert not any(candidate[k] for k in ("fresh_gcs_metadata","replay_admitted","publication_authorized","raw_write_translation"))


def stage_plan(accept_sha, release_path, release_sha, stage):
    accept = {"path": str(BUILD / "accepted-build.json"), "sha256": accept_sha}
    build = read(accept)
    ir = build["proposal"]
    assert ir["path"] == str(BUILD / "output/source-candidate.json")
    c = read(ir)
    packet = read(c["source_inputs"])
    binder = runpy.run_path(str(HERE / "bind_closure.py"))
    assert c["source_inputs"]["sha256"] == binder["PLAN_SHA"]
    b = read(c["closure_binding"])
    source(build, c, packet, b)
    prior = read(packet["prior_prospect"])
    refs = c["closed_predecessor"]
    docs = {k: read(v) for k,v in refs.items()}
    assert binder["validate"](refs, docs, packet, prior) == c["seam"]
    p = read(packet["profile"])
    for key, suffix in (("archive",""), ("manifest",".segment.json")):
        assert c["verified_"+key] == docs["full_poh"][key]
        binder["output"](c["verified_"+key], p["archive"]+suffix)
    native_ref = dict(path=str(release_path),sha256=release_sha)
    assert native_ref == dict(path=str(V/"horizon227-98257605-replay-build-dec12-v1-native/native-roster-release.json"),sha256="912595fc171332446bed01e703bb46c00e11d802c8c410d15639f7a1e603209f")
    native = read(native_ref)
    nb = read(native["build"])
    assert native["roster"] == nb["artifact"] and nb["pid1_success"].startswith("s=")
    oldref = ref(OLD / "namespace-plan.json")
    assert oldref["sha256"] == "c43822e407f4f782c796553e9af099e267c2ece7041f74400afaba16a98dd50c"
    old = read(oldref)
    plan = dict(old)
    assert 'controller227' not in plan
    cp = dict(path=str(KIT / "source-candidate.json"),sha256=ir["sha256"])
    names = dict(path=str(KIT / "epoch-hashes.txt"),sha256=ref(HERE / "epoch-hashes.txt")["sha256"])
    assert names["sha256"] == c["checkpoint_names"]["sha256"] == ref(c["checkpoint_names"]["path"])["sha256"]
    assert old["node"] == c["node"] and old["worker"] == c["worker"] and old["guard"] == p["guard"]
    def move(value):
        return value.replace(str(OLDROOT),str(ROOT)).replace("--qualification-end-slot=99689371","--qualification-end-slot=99698428").replace("slots-99665645-99689371.jet","slots-99665645-99698428.jet")
    rows = [dict(row,destination=move(row["destination"])) for row in old["bindings"]]
    assert all({k:v for k,v in row.items() if k!="destination"} == c["held_inputs"][row["kind"]] for row in rows)
    def event(launch, cursor):
        owner = read(launch)["owner"]
        return dict(unit=owner["ControlGroup"].split("/")[-1],invocation=owner["InvocationID"],cursor=cursor)
    plan.update(worker_cpu=32,guard_cpu=38,schema="foundation-230-99698428-retained-workerless-plan-v1",source_prospect=cp,source_candidate=ir,source_compiler_acceptance=accept,
        static_evidence=[ir,accept,c["closure_binding"],c["source_inputs"],*refs.values(),oldref,native["build"],packet["bank"],packet["custody"]],
        closed_producer=dict(unit=docs["terminal"]["unit"],invocation=docs["terminal"]["invocation_id"]),
        pid1_drains=[old["pid1_drains"][0],event(refs["launch"],docs["drain"]["pid1_success_cursor"]),event(build["launch"],build["pid1_success"]),event(nb["launch"],nb["pid1_success"])],
        fit_helper=ref(FIT), native_release=native_ref, checkpoint_names=names, bindings=rows,
        argv=list(map(move,old["argv"])),environment={k:move(v) for k,v in old["environment"].items()},
        metadata_aliases=[dict(original=names,destination=str(ROOT/"metadata/epoch-hashes.txt"))])
    assert plan["fit_helper"]["sha256"] == "49da8b575983d2a734a2fb4ef2965f38594e9d2535dc17186d7c2a72eaf7a7c7"
    assert (plan["worker_cpu"],plan["guard_cpu"]) == (32,38)
    stage.mkdir(mode=0o700, exist_ok=True)
    def write(path,data):
        if path.exists():
            assert path.read_bytes() == data and path.stat().st_uid == 0 and path.stat().st_mode & 0o222 == 0
        else:
            with path.open("xb") as f:
                os.fchmod(f.fileno(),0o400)
                f.write(data); f.flush(); os.fsync(f.fileno())
        return ref(path)
    plan_ref = write(stage/"namespace-plan.json",encode(plan))
    runner = (HERE/"fixture.py").read_text()
    assert runner.count("__SEALED_NAMESPACE_PLAN_SHA__") == 1
    write(stage/"fixture.py",runner.replace("__SEALED_NAMESPACE_PLAN_SHA__",plan_ref["sha256"]).encode())
    write(stage/"source-candidate.json",Path(ir["path"]).read_bytes())
    write(stage/"epoch-hashes.txt",(HERE/"epoch-hashes.txt").read_bytes())
    members = [dict(name=n,source=str(stage/n),sha256=ref(stage/n)["sha256"],mode=0o555 if n=="fixture.py" else 0o444) for n in ("fixture.py","source-candidate.json","namespace-plan.json","epoch-hashes.txt")]
    deployment=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(KIT),members=members)
    pref=write(stage/"deployment-plan.json",encode(deployment))
    return pref,deployment


if __name__ == "__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("accept_sha"); a.add_argument("native_release",type=Path);a.add_argument("release_sha");a.add_argument("stage",type=Path);a.add_argument("--seal",action="store_true")
    args=a.parse_args()
    assert os.geteuid()==0 and __debug__ and args.stage.resolve()==args.stage
    pref,deployment=stage_plan(args.accept_sha,args.native_release,args.release_sha,args.stage)
    if args.seal:
        digest="2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
        assert ref(SEALER)["sha256"]==digest
        if not KIT.exists():
            subprocess.run([str(SEALER),pref["path"],"--plan-sha256",pref["sha256"],"--self-sha256",digest],check=True)
        seal=json.loads((KIT/"deployment-seal-receipt.json").read_bytes())
        assert seal["plan_sha256"]==pref["sha256"] and seal["sealer_sha256"]==digest
        for row in deployment["members"]:
            path=KIT/row["name"]
            assert ref(path)["sha256"]==row["sha256"] and path.stat().st_mode&0o7777==row["mode"]
    print(json.dumps(pref))
