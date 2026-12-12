"""Prepare offline recipes or render receipt-bound collector source into a fresh directory."""
import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SOURCE = "71f2e43b1d3a1759828bef17e2ea881203dd3596"
PREVIOUS = "epoch229-hourly-window-98994104-retained"
FEATURE = "epoch229-hourly-window-98994104-bank98989414"
ROOT = "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989414-disk-v1"
OLD_ROOT = ROOT.replace("bank98989414", "retained")
OLD_WORKER = "25b7c8ed1db13703ebb46a47db0c85e5cf0a4badd5b43ae96955ad7e0e2973ed"
STATE = "/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1"
PREVIOUS_WORKER = "/var/lib/jetstreamer/horizon229-98994104-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20"
PREVIOUS_NODE = "/var/lib/jetstreamer/horizon229-98994104-retained-namespace-dec12-v1/jetstreamer-node"
CAPABILITY = "foundation-epoch229-retained-98994104-bank98989414-parent-capability-v1"
DONORS = {
    "causal": "670fe4d671316c211fac0cf1ec0fe5f8d923b783d6c1eb18a0b740c709f3c0b2",
    "prior_discriminator": "5d4f261cf74ae32709f801465832d659b047c1687138d6a26f4248ca4e5faea2",
    "discriminator": "42adef61086beda021527ddc1fed99841ce22785ff0a6efa5b44e9570e268dd7",
}


def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={REPO}", "-C", str(REPO), *args])


def checksum(path):
    with path.open("rb") as reader:
        return hashlib.file_digest(reader, "sha256").hexdigest()


def read_ref(ref):
    path = Path(ref["path"])
    assert path.resolve(strict=True) == path
    meta = path.stat()
    assert stat.S_ISREG(meta.st_mode) and meta.st_uid == 0 and not meta.st_mode & 0o222
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == ref["sha256"]
    return json.loads(data)


def recipe_inputs():
    worker, parent = [
        json.loads((HERE.parent / f"epoch229_98994104_{name}" / "recipe.json").read_bytes())
        for name in ("worker", "parent")
    ]
    assert worker["test_count"] == 16 and worker["final_candidate_build_index"] == 4
    for recipe, lock in ((worker, "historical-runtime/v1_6_20/Cargo.lock"), (parent, "Cargo.lock")):
        recipe["commit"] = SOURCE
        recipe["tree"] = git("rev-parse", SOURCE + "^{tree}").decode().strip()
        recipe["cargo_lock"]["path"] = str(REPO / lock)
        assert checksum(REPO / lock) == recipe["cargo_lock"]["sha256"]
        for argv in recipe["argv"]:
            feature = argv.index("--features") + 1
            if argv[feature].startswith(PREVIOUS):
                argv[feature] = argv[feature].replace(PREVIOUS, FEATURE)
        recipe["feature"] = recipe["feature"].replace(PREVIOUS, FEATURE)
    worker["materialized_runtime_subtree"] = git("rev-parse", SOURCE + ":historical-runtime/v1_6_20").decode().strip()
    commands = worker["argv"]
    scopes = worker["command_scopes"]

    def add_test(index, donor, feature, selector, scope):
        argv = list(donor)
        argv[argv.index("--features") + 1] = feature
        argv[argv.index("--") - 1] = selector
        commands.insert(index, argv)
        scopes.insert(index, scope)

    add_test(0, commands[0], "epoch229-bank-98989414-trace",
             "epoch229_bank_trace::cold_98989414_trace_is_bounded_to_signed_matching_parent_and_divergence",
             "runtime-library-test")
    module = "runtime::epoch230_bank::"
    add_test(5, commands[4], PREVIOUS, module + "prior_retained_feature_does_not_select_later_signed_transaction",
             "predecessor-nonselection")
    for selector in ("cold_98989414_preserves_every_other_native_lock",
                     "cold_98989414_retains_the_genuine_failed_vote_as_unmodified_control"):
        add_test(len(commands) - 1, commands[-2], FEATURE, module + selector, "candidate-test")
    worker["final_candidate_build_index"] = scopes.index("candidate-build")
    worker["test_selectors"] = [a[a.index("--") - 1] for a in commands if a[1] == "test"]
    worker["test_count"] = len(worker["test_selectors"])
    worker["production_source_restored_before_command_index"] = scopes.index("predecessor-nonselection")
    worker["dependency_test_overlay"]["scope"] = "Only the first three runtime library tests use the pinned test workspace."
    worker["artifact_contract"].update(candidate_command_index=scopes.index("candidate-build"),
                                       stdio_command_index=scopes.index("candidate-stdio"))
    assert len(commands) == 21 and worker["test_count"] == 20 and scopes.index("candidate-build") == 6
    worker["timing"]["bound_reason"] = "Candidate elapsed is unmeasured. Retain the donor hard limit and independently charge post-exit custody."
    parent["cwd"] = str(REPO)
    parent["resolved_features"].append(FEATURE + "-qualification")
    parent["post_build"]["capability_arg"] = "--epoch229-retained-98994104-bank98989414-capability"
    parent["post_build"]["capability_schema"] = CAPABILITY
    parent["late_bound_environment"] = {
        "JETSTREAMER_EPOCH229_98989414_WORKER_SHA256": "Actual qualified fifth worker after all 20 tests, same-production stdio check and physical drain."
    }
    # CPU placement comes from the later genuine full fit; a donor's IDs are not an allocation.
    parent["proposal"].pop("logical_cpu_ids")
    return worker, parent


def source_ledger(paths):
    rows = []
    listing = git("ls-tree", "-r", "-z", SOURCE, "--", *paths)
    for line in listing.split(b"\0"):
        if not line:
            continue
        header, spelling = line.decode().split("\t", 1)
        mode, kind, oid = header.split()
        file = REPO / spelling
        assert kind == "blob" and mode in {"100644", "100755", "120000"}
        body = os.readlink(file).encode() if mode == "120000" else file.read_bytes()
        assert hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest() == oid
        rows.append(dict(file=spelling, bytes=len(body), mode=mode, git=oid,
                         sha256=hashlib.sha256(body).hexdigest()))
    return rows


def ledgers():
    worker = source_ledger([".cargo/config.toml", "historical-runtime/v1_6_20",
                            "historical-runtime/fixtures", "historical-runtime/protocol-schema"])
    assert len(worker) == 287
    original = json.loads((HERE.parent / "epoch229_98994104_parent/parent-sources.json").read_bytes())
    # Preserve all donor whole-crate families and all individual script/lock/config members.
    paths = {r["file"].split("/")[0] if r["file"].startswith("jetstreamer-") else r["file"]
             for r in original["parent_sources"]}
    parent = source_ledger(sorted(paths))
    assert {r["file"] for r in original["parent_sources"]} <= {r["file"] for r in parent}
    return worker, dict(schema=original["schema"], source_revision=SOURCE, parent_sources=parent)


def bindings(worker_ref, parent_ref, node):
    worker = read_ref(worker_ref)
    parent = read_ref(parent_ref)
    receipt = read_ref(worker["receipt"])
    wr, pr = recipe_inputs()
    assert re.fullmatch("[0-9a-f]{32}", worker["invocation_id"])
    assert worker["pid1_success_cursor"] and worker["producer_cgroup_drained"] is True
    assert worker["compiler_private_work_tmpfs_drained"] and worker["retained_output_tmpfs_drained"]
    assert worker["final_stdio_fixture_checked_retained_executable"] is True
    assert worker["invocation_id"] == receipt["invocation_id"] and receipt["source"] == SOURCE
    assert receipt["features"] == [FEATURE] and receipt["native_tests_passed"] == wr["test_count"]
    assert receipt["native_test_selectors"] == wr["test_selectors"]
    assert receipt["retained_production_binary_unchanged"] and receipt["production_source_restored"]
    rows = receipt["command_results"]
    assert len(rows) == len(wr["argv"]) and all(
        r["index"] == i and r["argv"] == a and r["exit_code"] == 0
        for i, (r, a) in enumerate(zip(rows, wr["argv"], strict=True)))
    transcript = worker["test_transcript"]
    assert checksum(Path(transcript["path"])) == transcript["sha256"] == receipt["native_tests_sha256"]
    digest = worker["worker"]["sha256"]
    assert digest != OLD_WORKER and receipt["candidate_build_sha256"] == receipt["worker_sha256"] == digest
    assert worker["worker"] == parent["worker"] and checksum(Path(worker["worker"]["path"])) == digest
    assert re.fullmatch("[0-9a-f]{32}", parent["invocation"]) and parent["pid1_success_cursor"]
    assert parent["cgroup_drained"] and parent["mount_drained"] and parent["clean_ext4_check"]
    cap = parent["capability"]
    assert cap["schema"] == CAPABILITY and cap["run_root"] == ROOT
    assert cap["worker_sha256"] == digest and cap["worker_executable"] == worker["worker"]["path"]
    assert len(parent["features"]) == len(set(parent["features"])) == 7
    assert sorted(parent["features"]) == sorted(pr["resolved_features"]) and cap["terminal_slot"] == 98994104
    for path in (node, Path(worker["worker"]["path"]), Path(parent["parent"]["path"])):
        assert path.resolve(strict=True) == path and path.is_relative_to("/var/lib/jetstreamer")
        st = path.stat()
        assert stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o222
    assert node.name == "jetstreamer-node" and node != Path(PREVIOUS_NODE)
    assert checksum(node) == parent["parent"]["sha256"] == checksum(Path(parent["parent"]["path"]))
    return str(node), worker["worker"]["path"], digest


def consumer_sources(node, worker, digest):
    folder = REPO / "tools/horizon266-overlap-compare/src/terminal"
    result = {}
    for name, sha in DONORS.items():
        donor = folder / f"hourly229_retained_{name}.rs"
        assert checksum(donor) == sha
        text = donor.read_text().replace(OLD_ROOT, ROOT)
        text = text.replace('WORKER_EXE.replace("98994104-retained"', 'WORKER_EXE.replace("98994104-bank98989414"')
        text = text.replace(PREVIOUS_NODE, node).replace(PREVIOUS_WORKER, worker).replace(OLD_WORKER, digest)
        text = text.replace('path = "hourly229_retained_', 'path = "hourly229_fifth_')
        if name == "causal":
            marker = "    differential[\"later_causal_discriminator\"] = later;"
            assert text.count(marker) == 1
            verified = '''    let fifth = fifth_discriminator::verify(archive, identity, producer, boot, pid, start, end, &executable)?;
    for prior in [&differential, &later, &third, &fourth] {
        for bank in prior["banks"].as_array().context("prior causal Banks")? {
            let path = Path::new(string(bank, "path")?);
            let expected: FileIdentity = serde_json::from_value(bank["identity"].clone())?;
            ensure!(open_source(path)?.1 == expected, "prior account leaves changed during fifth proof");
        }
    }
    ensure!(open_source(archive)?.1 == identity, "archive changed during fifth proof");
    differential["fifth_causal_discriminator"] = fifth;
    differential["worker_sha256"] = json!(WORKER_SHA);
    fifth_closure::check(&differential, producer.invocation, WORKER_SHA)?;
'''
            text = text.replace(marker, verified + marker)
            text += '\n#[path = "fifth_discriminator.rs"]\nmod fifth_discriminator;\n#[path = "fifth_closure.rs"]\nmod fifth_closure;\n'
        result[f"hourly229_fifth_{name}.rs"] = text
    for name in ("fifth_discriminator.rs", "fifth-source-fixture.json", "fifth_closure.rs"):
        result[name] = (HERE / name).read_text()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["recipes", "consumer"])
    parser.add_argument("stage", type=Path)
    parser.add_argument("--worker-drain", nargs=2, metavar=("PATH", "SHA256"))
    parser.add_argument("--parent-drain", nargs=2, metavar=("PATH", "SHA256"))
    parser.add_argument("--node", type=Path)
    args = parser.parse_args()
    assert __debug__
    if args.step == "recipes":
        result = {name: json.dumps(value, indent=2, sort_keys=True) + "\n" for name, value in
                  zip(("worker-recipe.json", "parent-recipe.json", "worker-sources.json", "parent-sources.json"),
                      (*recipe_inputs(), *ledgers()), strict=True)}
    else:
        assert args.worker_drain and args.parent_drain and args.node
        refs = [dict(path=p, sha256=s) for p, s in (args.worker_drain, args.parent_drain)]
        result = consumer_sources(*bindings(*refs, args.node))
    args.stage.mkdir(mode=0o700)
    for name, body in result.items():
        target = args.stage / name
        with target.open("x") as writer:
            writer.write(body)
        print(checksum(target), name)


if __name__ == "__main__":
    main()
