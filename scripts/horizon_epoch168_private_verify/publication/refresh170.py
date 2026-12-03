"""Prepare a separate epoch 170 workspace from the accepted closure and current sealed uploader."""

import argparse
import json
import os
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


def qualified_release(repository, digest, plan, version):
    need(version >= 22 and version in release.RELEASE_DIGESTS, "different registered uploader generation")
    release.select_release(version)
    captured = release.read_plan()
    head = release.branch_check(captured)
    need(original.git(repository, "rev-parse", "refs/remotes/origin/account-updates") == head,
         "refresh the publisher reader checkout to the same fetched branch")
    checked_reader(repository, head)
    seal = pin(release.STATE / f"uploader-v{version}/deployment-seal-receipt.json", digest)
    proof = original.sealed_member(seal, "LINK_RESULT.json")
    sealed_plan = original.sealed_member(seal, "RESUME_PLAN.json")
    exit = checked(original.sealed_member(seal, "UPLOADER_RETRY_EXIT.json"), uid=0)
    need(sealed_plan["sha256"] == release.PLAN["sha256"] and exit["unit"] == release.UNIT
         and exit["plan"] == release.PLAN and exit["result"]["sha256"] == proof["sha256"]
         and exit["exit"] == 0 and exit["producer_drained"] and exit["publication_authorized"] is False,
         "different successful uploader deployment")
    qualification = plan["qualification"]
    inputs = SimpleNamespace(repository=repository, qualification=qualification["path"],
                             qualification_sha=qualification["sha256"], uploader_source=release.SOURCE,
                             uploader_seal=seal["path"], uploader_seal_sha=seal["sha256"],
                             uploader_proof=proof["path"], uploader_proof_sha=proof["sha256"])
    close, qualified, reader, sealed, uploader, result = original.read_inputs(inputs)
    need(close["sha256"] == CLOSURE_SHA and qualified == plan["qualification"]
         and all(reader[key] == plan[key] for key in ("reader_commit", "pipeline", "full_verifier"))
         and sealed == seal and result == proof and release.branch_check(captured) == head,
         "the accepted verification, reader, or current uploader moved")
    return dict(uploader=uploader, uploader_seal=seal, uploader_qualification=proof,
                uploader_source=release.SOURCE, uploader_release=version)


def materialize(state, predecessor, workspace, reader, replacement, repository, pair, status):
    need(not state.exists(), "versioned publication workspace already exists")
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
    actions.add_parser("check")
    prepare = actions.add_parser("prepare")
    prepare.add_argument("--repository", type=Path, required=True)
    prepare.add_argument("--uploader-version", type=int, choices=[v for v in release.RELEASE_DIGESTS if v >= 22],
                         default=22)
    prepare.add_argument("--uploader-seal-sha256", required=True)
    args = cli.parse_args()
    need(os.geteuid() == 0, "read exact root publication evidence")
    os.umask(0o077)
    predecessor, workspace, reader = inherited()
    pair = Path(pin(STATE / "view/epoch-170.jet.sha256", PAIR_SHA)["path"]).read_bytes()
    status = status_members()
    if args.action == "check":
        result = dict(predecessor=predecessor, verification=workspace["verified_scan"],
                      workspace_destination=str(STATE_V2), status_members=status, publication_authorized=False)
    else:
        replacement = qualified_release(args.repository, args.uploader_seal_sha256, reader, args.uploader_version)
        need(inherited() == (predecessor, workspace, reader), "original epoch 170 evidence changed")
        result = materialize(STATE_V2, predecessor, workspace, reader, replacement, args.repository, pair, status)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
