"""Print the bounded compiler vectors. Parent vectors require native worker acceptance."""
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bind_prefix import digest, obj, ref, require

OLD, NEW = "98257605", "98265248"
HIST = "epoch227-v1-6-25-retained-"
ROOT_FEATURE = "epoch227-v1-6-25-checkpoint-98095759"
WORKER = "jetstreamer-historical-worker-v1-6-25"
PACKAGE = "jetstreamer-node"
CARGO = "/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo"
PCARGO = "/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/cargo"
KIT = Path("/var/lib/jetstreamer/horizon227-98265248-worker-build-dec12-v1")
PARENT_KIT = Path("/var/lib/jetstreamer/horizon227-98265248-parent-build-dec12-v1")
PRIOR = HERE.parents[1] / "epoch227_98257605_parent/recipe-template.json"


def selectors(endpoint):
    names = ["candidate_range_is_closed_at_both_ends", "boundary_snapshot_test_anchor_matches_the_strict_build_profile",
             "epoch227_out_of_scope_batch_is_rejected_before_decode_or_bank_mutation",
             f"epoch227_retained_{endpoint}_keeps_bootstrap_and_all_previous_checkpoints",
             f"epoch227_retained_{endpoint}_rejects_mixed_batch_before_any_bank_mutation"]
    return ["runtime::tests::"+s for s in names]


def worker_commands():
    def options(slot):
        return ["--offline","--locked","--release","--no-default-features","--jobs","4",
                "--features",HIST+slot,"-p",WORKER,"--bin",WORKER]
    result = [[CARGO,"build",*options(NEW)]]
    for endpoint in [NEW,OLD]:
        result.extend([CARGO,"test",*options(endpoint),s,"--","--exact"] for s in selectors(endpoint))
    return result


def qualification_worker():
    return dict(
        cwd="historical-runtime/v1_6_25", commands=worker_commands(),
        resolved_features=[HIST+NEW,"epoch227-v1-6-25-qualification"],
        source_checkout="7de8a55b54d3e11058b82f9483bb405d143b455c",
        environment=dict(CARGO_TARGET_DIR="/tmp/worker-target",CARGO_HOME="/tmp/cargo-home",CARGO_NET_OFFLINE="true",
                         CARGO_INCREMENTAL="0",TMPDIR="/tmp",RUSTC=CARGO.replace("/cargo","/rustc"),
                         RUSTDOC=CARGO.replace("/cargo","/rustdoc"),RUST_MIN_STACK="67108864",LIBCLANG_PATH="/usr/lib/llvm-21/lib"),
        build_output=WORKER, accepted_after_native_pid1_and_drain=True, admit_separately=True,
        proposal=dict(cpus=4,memory_bytes=28<<30,tmpfs_within_memory=8<<30,disk_bytes=320<<20,wall_seconds=500),
    )


def worker_accepted(checksum, revision):
    p=KIT/"accepted-build.json"
    doc = obj(ref(p,checksum),p)
    require(re.fullmatch("[0-9a-f]{40}",revision) and doc["source_revision"] == revision,"unexpected worker source")
    require(doc["schema"]=="foundation-227-98265248-worker-build-v1" and doc["feature"]==HIST+NEW
            and doc["tests_passed"]==10 and doc["cgroup_drained"] is doc["private_mount_namespace_drained"] is True
            and doc["resolved_features"]==[HIST+NEW,"epoch227-v1-6-25-qualification"]
            and doc["replay_admitted"] is doc["publication_authorized"] is False
            and re.fullmatch("[0-9a-f]{32}",doc["invocation_id"]) and doc["pid1_success"],"worker qualification or drain")
    argv=worker_commands()
    require(doc["commands"]==argv and len(doc["runs"])==len(argv),"worker command census")
    for i,(args,r) in enumerate(zip(argv,doc["runs"])):
        transcript=obj(r,KIT/"output"/f"command-{i}.json")
        require(transcript["argv"]==args and transcript["returncode"]==0,"worker command failure")
        if i:
            lines=transcript["stdout"].splitlines()
            require(lines.count("running 1 test")==1 and lines.count("test "+args[-3]+" ... ok")==1 and
                    sum(line.startswith("test result: ok. 1 passed; 0 failed; 0 ignored;") for line in lines)==1,
                    "worker selector did not execute exactly once")
    artifact = doc["artifact"]
    require(artifact == ref(KIT/"output"/WORKER,doc["production_after_tests"]) and
            artifact["sha256"]==doc["production_before_tests"],"worker build identity")
    with Path(artifact["path"]).open("rb") as f:
        require(hashlib.file_digest(f,"sha256").hexdigest()==artifact["sha256"],"worker image changed")
    return artifact


def parent_template():
    recipe = json.loads(PRIOR.read_bytes())
    feature = ROOT_FEATURE+","+HIST+NEW
    common=["--release","--frozen","-j2","-p",PACKAGE,"--bin",PACKAGE,"--no-default-features","--features",feature,
            "--message-format=json-render-diagnostics"]
    env=dict(recipe["environment"])
    env.update(RUSTC_WRAPPER=str(PARENT_KIT/"controls/parent-link.py"))
    old=recipe["tests"]
    new=[s for s in old if "::retained_98257605::" not in s]
    prefix="epoch227_checkpoint::retained_98265248::tests::retained_98265248_"
    new += [prefix+s for s in ("requires_exact_bounds_names_argv_and_accepted_worker",
                               "rejects_all_ten_fields_at_every_retained_checkpoint",
                               "binds_manifest_archive_worker_and_raw_versions")]
    require(len(new)==14 and len(recipe["ignored_tests"])==2,"parent selector census")
    return dict(argv=dict(release=[PCARGO,"build",*common],harness=[PCARGO,"test","--no-run",*common]),
                environment=env,tests=new,ignored=recipe["ignored_tests"],static_rocksdb=recipe["static_rocksdb"],
                link_wrapper=recipe["link_wrapper"] | {"path":env["RUSTC_WRAPPER"]},proposal=recipe["proposal"],
                test_argv=[["TEST_HARNESS",s,"--exact","--test-threads=1"]+(
                    ["--ignored"] if s in recipe["ignored_tests"] else []) for s in new],
                runtime_capability_argv=["NODE","--epoch227-98265248-retained-capability"],
                release_input_gate="root-verified predecessor includes and accepted source revision",
                prospective=True,production_authorized=False)


def main():
    args=sys.argv[1:]
    if args==["worker"]:
        recipe=qualification_worker()
    elif args==["parent-template"]:
        recipe=parent_template()
    elif len(args)==3 and args[0]=="parent":
        worker=worker_accepted(args[1],args[2])
        recipe=parent_template()
        recipe["worker"]=worker
        recipe["worker_acceptance"]=ref(KIT/"accepted-build.json",args[1])
        recipe["environment"]["JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256"]=worker["sha256"]
    else:
        raise SystemExit("usage: recipes.py worker | parent-template | parent ACCEPTED_WORKER_RECEIPT_SHA WORKER_SOURCE_REV")
    print(json.dumps(recipe,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
