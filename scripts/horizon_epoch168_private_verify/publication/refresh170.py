"""Prepare a separate epoch 170 workspace from the accepted closure and current sealed uploader."""

import argparse
import json
import os
import re
import stat
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare170 as original
import relink146 as release

STATE, STATE_V2 = original.STATE, original.STATE_V2
need, pin, checked = original.need, original.pin, original.checked
V1_WORKSPACE_SHA = "b5c9c1774480635bbd1c0c82398d8e4f74a7a6a80d1f15dc6f4f88f6ea3281d5"
V1_READER_PLAN_SHA = "60c4cfeb80e74f76ebbd9d87420560a92c1c4d9e3ee39a8ec78ebe6e43d8d1d6"
V2_WORKSPACE_SHA = "e6ee8fa476cbc28058322c23118f5f6ec71214b7e1c1cfe7d8d14f2e1c24438b"
V2_READER_PLAN_SHA = "c7019b6d5d6d5cae36b4afdd148509c520f386cc37e28c03efd3bd35efddb9d9"
V2_REGISTRATION_SHA = "be6f6216d93149ef6b28660fcf464a12eb15d4377ef981e5fa3b2b61cb56889c"
STATUS_EXECUTABLE_SHA = "56232d70cc8648dbcf117aba154197c445de50ca68364caf572e3e869c724066"
STATUS_QA_SHA = "8499b7a2421591772e64ce43f18ba308644d0b57557aabc047d327577df35bf9"
CLOSURE_SHA = "cdfc9030629c9b56f1c09eb5717a8b71d5d37bfb64046d63ffb37bcee152f7eb"
PAIR_SHA = "84e3a13ca87f6524a784ac3421341182eb742a77a13e7eedbff7fa8ba1ccc0f4"
WORKSPACE = "VERIFIED_INPUTS_FOR_ADMISSION.json"
READER_PLAN = "CURRENT_READER_PLAN.json"
EQUIVALENCE = (original.HOME / ".jetstreamer-private/anza-epoch170-current-publication-20261203-v1/"
               "COMPILED_INPUT_EQUIVALENCE.json")
EQUIVALENCE_SHA = "46d069f92d58aa819bd2a3137c8aea3d175316d972bde321083638e52f3576e8"
STATUS_PLAN = (original.HOME / ".jetstreamer-private/anza-170-status-fallback-build-20261203-v1/"
               "DEPLOYMENT_PLAN.json")
STATUS_PLAN_SHA = "80e365524a06c106785b5c1af9a59e4a158ebed6455c10900f1723ef000ab54a"


def inherited():
    workspace = pin(STATE / WORKSPACE, V1_WORKSPACE_SHA)
    reader = pin(STATE / READER_PLAN, V1_READER_PLAN_SHA)
    data = checked(workspace, uid=0)
    plan = checked(reader, uid=0)
    closure = pin(original.CLOSURE, CLOSURE_SHA)
    boundary = plan["epoch_expectations"]["170"]
    expected = checked(pin(boundary["path"], boundary["sha256"]), uid=0)
    need(data["reader_plan"] == reader and data["verified_scan"] == closure
         and data["epoch"] == original.EPOCH and data["archived_object_bytes"] == original.LENGTH
         and data["archive_sha256"] == original.SHA and data["publication_authorized"] is False
         and set(plan["epoch_expectations"]) == {"170"} and closure in expected["independent_evidence"]
         and not any((STATE / "admission").iterdir()), "original workspace or accepted verification changed")
    for ref in expected["independent_evidence"]:
        pin(ref["path"], ref["sha256"])
    return workspace, data, plan


def inherited_v2():
    v1, data, reader = inherited()
    workspace = pin(STATE_V2 / WORKSPACE, V2_WORKSPACE_SHA)
    replacement = checked(workspace, uid=0)
    reader_pin = pin(STATE_V2 / READER_PLAN, V2_READER_PLAN_SHA)
    plan = checked(reader_pin, uid=0)
    registration_pin = pin(STATE_V2 / "REGISTRATION.json", V2_REGISTRATION_SHA)
    registration = checked(registration_pin, uid=0)
    need(replacement["predecessor_workspace"] == v1 and replacement["reader_plan"] == reader_pin
         and replacement["uploader_release"] == 23 and registration["verified_inputs"] == workspace
         and registration["verified_scan"] == data["verified_scan"]
         and all(replacement[key] == data[key] for key in
                 ("schema", "epoch", "verified_scan", "archive_sha256", "archived_object_bytes", "publication_authorized"))
         and plan == dict(reader, repository=plan["repository"],
                          scratch_directory=str(STATE_V2 / "publication-scratch"))
         and not any((STATE_V2 / "admission").iterdir()),
         "different immutable V2 publication predecessor")
    return workspace, replacement, plan, registration_pin, registration


def checked_reader(repository, head):
    proof = checked(pin(EQUIVALENCE, EQUIVALENCE_SHA), uid=0)
    source = proof["reader"]
    closure = checked(pin(source["path"], source["sha256"]), uid=0)
    compiled = sorted(set(closure["compiled_inputs"]) | set(proof["preserved_resolution"]))
    original.git(repository, "merge-base", "--is-ancestor", proof["head"], head)
    need(not original.git(repository, "diff", "--name-only", proof["head"], head, "--", *compiled),
         "compiled archive reader changed after the accepted epoch 170 verification")


def status_members():
    plan = checked(pin(STATUS_PLAN, STATUS_PLAN_SHA), uid=0)
    need(plan["destination"] == str(STATE / "fallback-ready-tools-v1"),
         "different qualified status retirement deployment")
    members = []
    for row in plan["members"]:
        source = original.reference(row["source"], uid=0)
        need(source["sha256"] == row["sha256"], "changed qualified status retirement member")
        members.append((row["name"], source, row["mode"]))
    return members


def sealed_status_members(registration):
    seal = registration["status_tool"]
    need(Path(seal["path"]) == STATE_V2 / "fallback-ready-tools-v1/deployment-seal-receipt.json",
         "different retained status deployment")
    doc = checked(seal, uid=0)
    members = {member["name"]: member for member in doc["members"]}
    modes = {"jetstreamer-r2": 0o555, "BUILD.json": 0o444, "STATUS_TOOL_QA.json": 0o444}
    need(len(members) == len(doc["members"]) == len(modes) and set(members) == set(modes),
         "different retained status scope")
    bindings = [(name, original.sealed_member(seal, name), mode) for name, mode in modes.items()]
    pins = {name: binding for name, binding, _ in bindings}
    need(all(int(members[name]["mode"], 8) == modes[name] for name in members)
         and pins["jetstreamer-r2"]["sha256"] == STATUS_EXECUTABLE_SHA
         and pins["STATUS_TOOL_QA.json"]["sha256"] == STATUS_QA_SHA
         and pins["STATUS_TOOL_QA.json"] == registration["status_qualification"],
         "different sealed epoch 170 status tool or qualification")
    return bindings


def sealed_release(repository, digest, version):
    need(type(version) is int and version >= 22 and version in release.RELEASE_DIGESTS,
         "different registered uploader generation")
    release.select_release(version)
    captured = release.read_plan()
    head = release.branch_check(captured)
    need(original.git(repository, "rev-parse", "refs/remotes/origin/account-updates") == head,
         "refresh the publisher reader checkout to the same fetched branch")
    checked_reader(repository, head)
    seal = pin(release.STATE / f"uploader-v{version}/deployment-seal-receipt.json", digest)
    proof = original.sealed_member(seal, "LINK_RESULT.json")
    sealed_plan = original.sealed_member(seal, "RESUME_PLAN.json")
    terminal = checked(original.sealed_member(seal, "UPLOADER_RETRY_EXIT.json"), uid=0)
    result = checked(proof, uid=0)
    uploader = original.sealed_member(seal, "jetstreamer-r2")
    need(terminal["schema"] == "horizon-146-uploader-relink-terminal-v1"
         and sealed_plan["sha256"] == release.PLAN["sha256"] and terminal["unit"] == release.UNIT
         and terminal["plan"] == result["plan"] == release.PLAN and terminal["result"]["sha256"] == proof["sha256"]
         and terminal["exit"] == 0 and terminal["producer_drained"] is True
         and terminal["publication_authorized"] is False
         and result["schema"] == "horizon-146-uploader-relink-result-v1" and result["source"] == release.SOURCE
         and result["publication_authorized"] is False and result["production_started"] is False
         and result["results"]["jetstreamer-r2"]["sha256"] == uploader["sha256"]
         and set(result["focused_tests"]) == set(release.TEST_FILTERS)
         and all(release.qualified_log(log) for log in result["focused_tests"].values()),
         "different successful uploader deployment")
    for name, message in (("pid1_start", release.STARTED), ("pid1", release.SUCCESS)):
        event = terminal[name]
        need(event["UNIT"] == terminal["unit"] and event["INVOCATION_ID"] == terminal["invocation"]
             and event["_BOOT_ID"] == terminal["boot"] and event["_PID"] == "1" and event["_UID"] == "0"
             and event["MESSAGE_ID"] == message and event["__CURSOR"],
             "different uploader linker invocation")
    for seen in (result["origin_before"], result["origin_after"], terminal["observed_origin"]):
        need(re.fullmatch("[0-9a-f]{40}", seen), "different uploader build source observation")
        original.git(repository, "merge-base", "--is-ancestor", release.SOURCE, seen)
        original.git(repository, "diff", "--quiet", release.SOURCE, seen, "--", *captured["source_scope"])
    return dict(uploader=uploader, uploader_seal=seal, uploader_qualification=proof,
                uploader_source=release.SOURCE, uploader_release=version), head


def qualified_release(repository, digest, plan, version):
    binding, head = sealed_release(repository, digest, version)
    seal, proof = binding["uploader_seal"], binding["uploader_qualification"]
    qualification = plan["qualification"]
    inputs = SimpleNamespace(repository=repository, qualification=qualification["path"],
                             qualification_sha=qualification["sha256"], uploader_source=binding["uploader_source"],
                             uploader_seal=seal["path"], uploader_seal_sha=seal["sha256"],
                             uploader_proof=proof["path"], uploader_proof_sha=proof["sha256"])
    close, qualified, reader, sealed, uploader, result = original.read_inputs(inputs)
    need(close["sha256"] == CLOSURE_SHA and qualified == plan["qualification"]
         and all(reader[key] == plan[key] for key in ("reader_commit", "pipeline", "full_verifier"))
         and sealed == seal and uploader == binding["uploader"] and result == proof
         and release.branch_check(release.read_plan()) == head,
         "the accepted verification, reader, or current uploader moved")
    return binding


def verify_workspace(state):
    version = original.workspace_version(state)
    need(version >= 3, "validate a refreshed epoch 170 workspace")
    stat_info = state.lstat()
    need(state.resolve(strict=True) == state and stat_info.st_uid == 0
         and stat_info.st_mode == (stat.S_IFDIR | 0o700),
         "different refreshed epoch 170 workspace custody")
    predecessor, previous, reader, prior_registration, _ = inherited_v2()
    workspace = pin(state / WORKSPACE)
    data = checked(workspace, uid=0)
    reader_pin = pin(state / READER_PLAN)
    plan = checked(reader_pin, uid=0)
    repository = Path(plan["repository"])
    need(data["workspace_version"] == version and data["uploader_release"] > previous["uploader_release"]
         and plan == dict(reader, repository=str(repository), scratch_directory=str(state / "publication-scratch"))
         and repository.resolve(strict=True) == repository
         and original.git(repository, "remote", "get-url", "origin") == original.ORIGIN
         and repository / ".git" == Path(original.git(repository, "rev-parse", "--path-format=absolute",
                                                       "--git-common-dir")),
         "different fresh workspace or reader repository")
    binding, _ = sealed_release(repository, data["uploader_seal"]["sha256"], data["uploader_release"])
    need(data == dict(previous, **binding, reader_plan=reader_pin, predecessor_workspace=predecessor,
                      predecessor_registration=prior_registration, workspace_version=version),
         "refreshed workspace differs from its exact predecessor and qualified release")
    return workspace


def materialize(state, predecessor, workspace, reader, replacement, repository, pair, status):
    need(not state.exists() and not state.is_symlink(), "versioned publication workspace already exists")
    with tempfile.TemporaryDirectory(prefix=".epoch170-publication-refresh-", dir=state.parent) as work:
        staged = Path(work) / state.name
        staged.mkdir(mode=0o700)
        for name in ("admission", "publication-scratch", "publication-receipts", "view"):
            (staged / name).mkdir(mode=0o700)

        def final(ref):
            return dict(ref, path=str(state / Path(ref["path"]).relative_to(staged)))

        original.copy_small(staged / "view/epoch-170.jet", b"")
        original.copy_small(staged / "view/epoch-170.jet.sha256", pair)
        plan = final(original.save(staged / READER_PLAN, dict(
            reader, repository=str(repository), scratch_directory=str(state / "publication-scratch"),
        )))
        workspace_ref = final(original.save(staged / WORKSPACE, dict(
            workspace, **replacement, reader_plan=plan, predecessor_workspace=predecessor,
        )))
        status_plan = final(original.deployment_plan(staged / "STATUS_DEPLOYMENT_PLAN.json",
                                                     state / "fallback-ready-tools-v1", status))
        for directory in (staged / "view", staged):
            original.sync_directory(directory)
        staged.rename(state)
        original.sync_directory(state.parent)
    return dict(workspace=workspace_ref, reader_plan=plan, status_plan=status_plan, publication_authorized=False)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    check = actions.add_parser("check")
    prepare = actions.add_parser("prepare")
    for mode in (check, prepare):
        mode.add_argument("--workspace-version", type=int, default=2)
    prepare.add_argument("--repository", type=Path, required=True)
    prepare.add_argument("--uploader-version", type=int, choices=[v for v in release.RELEASE_DIGESTS if v >= 22],
                         default=22)
    prepare.add_argument("--uploader-seal-sha256", required=True)
    args = cli.parse_args()
    need(os.geteuid() == 0, "read exact root publication evidence")
    os.umask(0o077)
    version = args.workspace_version
    need(version >= 2, "use a refreshed epoch 170 workspace")
    state = original.workspace_state(version)
    if version == 2:
        predecessor, workspace, reader = inherited()
        status = status_members()
        lineage = {}
    else:
        predecessor, workspace, reader, registration, config = inherited_v2()
        status = sealed_status_members(config)
        lineage = dict(predecessor_registration=registration, workspace_version=version)
    pair = Path(pin(Path(predecessor["path"]).parent / "view/epoch-170.jet.sha256",
                    PAIR_SHA)["path"]).read_bytes()
    if args.action == "check":
        result = dict(predecessor=predecessor, verification=workspace["verified_scan"],
                      workspace_destination=str(state), status_members=status, publication_authorized=False)
        result.update(lineage)
    else:
        if version >= 3:
            need(args.uploader_version > workspace["uploader_release"],
                 "select a qualified uploader newer than the retained V2 release")
            source = original.git(original.REPO, "rev-parse", "HEAD")
            original.git(original.REPO, "merge-base", "--is-ancestor", source, "origin/account-updates")
        need(not state.exists() and not state.is_symlink(), "versioned publication workspace already exists")
        replacement = qualified_release(args.repository, args.uploader_seal_sha256, reader, args.uploader_version)
        if version == 2:
            need(inherited() == (predecessor, workspace, reader), "original epoch 170 evidence changed")
        else:
            need(inherited_v2() == (predecessor, workspace, reader, registration, config),
                 "retained V2 publication evidence changed")
        result = materialize(state, predecessor, workspace, reader, dict(replacement, **lineage),
                             args.repository, pair, status)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
