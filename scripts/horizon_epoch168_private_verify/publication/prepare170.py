"""Prepare only the epoch 170 publication evidence, projection and native tools."""

import argparse
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "horizon_epoch170_checkpoint_suffix")]
from relink146 import TOOLCHAIN, checked, command, deployment_plan, need, new_directory
from relink146 import qualified_log, read_plan, reference, save
from following_prepare import ROOT, SEALER, SEALER_SHA

EPOCH = 170
LENGTH = 118_963_571_025
SHA = "122fc18c2b31949bbeb3e814de1e57fe5e23aa71745b24ebac652ad5e74afd9c"
HOME = Path("/home/sol")
WORKSPACE_PREFIX = "epoch170-exact-publication-20261203-v"
STATE = ROOT / (WORKSPACE_PREFIX + "1")
STATE_V2 = ROOT / (WORKSPACE_PREFIX + "2")
ARCHIVE = HOME / ".jetstreamer-private/epoch170-private-mixed-assembly-20261202-v1/output/epoch-170.private-v5.jet"
ATTEMPT = HOME / ".jetstreamer-private/epoch170-private-current-verification-20261202-v1/attempt-1796261781946322855"
CLOSURE = ATTEMPT / "VERIFICATION_CLOSED.json"
VERIFY = ROOT / "epoch170-private-mixed-assembly-20261202-v1/verification-tools-v2/verification170"
VERIFY_SHA = "d2ad87d8d0db416f067d5ad9073ae6fadd290ab1a66f1bd10339d50a9903a440"
RPC = {
    "RPC_REQUEST.json": "d660786e3afb04c5b716108b28e27157429a1fa1ccca7d4c5b52455557620dfa",
    "RPC_RESPONSE.json": "35a9c3cec612c2829229558fd106c0000172019a23b55430750820bdc5ec0e39",
    "RIGHT_BOUNDARY_RPC.json": "8899afcad79697a412897ccb3ee4d81fdd1b0fa2546e3f3f8aa8d4eec50c07c8",
}
ORIGIN = "git@github-matt-vaultic:vaultic-win/jetstreamer.git"


def workspace_state(version):
    need(type(version) is int and 1 <= version <= 2**31 - 1,
         "use a positive epoch 170 workspace version")
    return ROOT / (WORKSPACE_PREFIX + str(version))


def workspace_version(state):
    version = state.name.removeprefix(WORKSPACE_PREFIX)
    need(re.fullmatch("[1-9][0-9]{0,9}", version) and state == workspace_state(int(version)),
         "different epoch 170 publication workspace")
    return int(version)


def workspace_options(parser):
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--workspace-v2", action="store_const", dest="workspace_version", const=2)
    choice.add_argument("--workspace-version", type=int)
    parser.set_defaults(workspace_version=1)


def pin(path, digest=None, *, uid=0):
    path = Path(path)
    value = reference(path, uid=uid)
    need((digest is None or digest == value["sha256"]) and not path.lstat().st_mode & 0o222,
         "different immutable evidence " + str(path))
    return value


def sealed_member(seal, name):
    doc = checked(seal, uid=0)
    directory = Path(seal["path"]).parent
    need(doc["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
         and doc["destination"] == str(directory)
         and not any(doc[field] for field in
                     ("publication_authorized", "replay_launch_authorized", "remote_mutations", "r2_mutations")),
         "foreign deployment seal")
    member, = (row for row in doc["members"] if row["name"] == name)
    path = directory / name
    info = path.lstat()
    need(info.st_size == member["bytes"] and stat.S_IMODE(info.st_mode) == int(member["mode"], 8),
         "different sealed file " + str(path))
    return pin(path, member["sha256"])


def copy_small(path, body, mode=0o400):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, mode)
    with os.fdopen(fd, "wb") as output:
        output.write(body)
        output.flush()
        os.fsync(output.fileno())
    return pin(path)


def git(repo, *arguments):
    return command("/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/git",
                   "--no-optional-locks", "-C", repo, *arguments).strip()


def read_inputs(args):
    need(CLOSURE.is_file(), "missing the reviewed epoch 170 native terminal closure")
    closure = pin(CLOSURE)
    doc = checked(closure, uid=0)
    scan = doc["scan"]
    need(scan["path"] == str(ATTEMPT / "SCAN.json") and pin(scan["path"], scan["sha256"]) == scan,
         "different verification attempt")
    pin(VERIFY, VERIFY_SHA)
    reviewed = json.loads(command(VERIFY, "review", scan["path"], scan["sha256"], timeout=90))
    need(dict(reviewed, reader_branch=doc["reader_branch"]) == doc
         and not doc["publication_authorized"] and not doc["canonical_writes"],
         "retained closure differs from exact native review")
    info = ARCHIVE.lstat()
    need((info.st_dev, info.st_ino, info.st_size, info.st_mode, info.st_uid, info.st_gid, info.st_nlink)
         == (64512, 136195725, LENGTH, 0o100400, 0, 0, 1)
         and ARCHIVE.resolve(strict=True) == ARCHIVE
         and info.st_dev == ROOT.stat().st_dev, "different retained epoch 170 inode")

    qualification = pin(args.qualification, args.qualification_sha)
    q = checked(qualification, uid=0)
    need(q["schema"] == "horizon-current-reader-main-acceptance-v1"
         and q["full_and_plugin_capabilities_accepted"] and q["source_artifact_correspondence_accepted"]
         and q["minimum_thread_stack_bytes"] == 64 << 20,
         "different current reader qualification")
    for evidence in (q["pipeline"], q["full_verifier"], *q["source_build_evidence"]):
        pin(evidence["path"], evidence["sha256"])
    head = git(args.repository, "rev-parse", "refs/remotes/origin/account-updates")
    need(args.repository.resolve(strict=True) == args.repository
         and git(args.repository, "remote", "get-url", "origin") == ORIGIN
         and args.repository / ".git" == Path(git(args.repository, "rev-parse", "--path-format=absolute", "--git-common-dir")),
         "reader checkout must keep its writable Git directory inside the publisher's admitted repository")
    git(args.repository, "merge-base", "--is-ancestor", q["reader_commit"], head)

    uploader_seal = pin(args.uploader_seal, args.uploader_seal_sha)
    uploader = sealed_member(uploader_seal, "jetstreamer-r2")
    need(stat.S_IMODE(Path(uploader["path"]).lstat().st_mode) == 0o555,
         "uploader release is not executable")
    uploader_proof = pin(args.uploader_proof, args.uploader_proof_sha)
    release = checked(uploader_proof, uid=0)
    need(release["source"] == args.uploader_source
         and release["results"]["jetstreamer-r2"]["sha256"] == uploader["sha256"]
         and release["publication_authorized"] is False and release["production_started"] is False,
         "uploader proof does not bind the exact sealed executable and source")
    git(args.repository, "merge-base", "--is-ancestor", args.uploader_source, head)
    return closure, qualification, q, uploader_seal, uploader, uploader_proof


def prepare(args):
    closure, qualification, q, seal, uploader, proof = read_inputs(args)
    template = checked({"path": str(args.expectation_template), "sha256": args.expectation_template_sha}, uid=1001)
    links = {Path(e["path"]).name: e for e in template["independent_evidence"]}
    need(set(links) == set(RPC), "different independent boundary evidence")
    evidence = []
    for name, known in RPC.items():
        item = links[name]
        source = Path(item["path"])
        uid = 0 if name == "RIGHT_BOUNDARY_RPC.json" else 1001
        need(item == pin(source, known, uid=uid) and source.stat().st_size <= 64 << 10,
             "wrong RPC boundary evidence")
        body = source.read_bytes()
        need(sha256(body).hexdigest() == known, "RPC evidence changed")
        evidence.append((name, body))
    need(template["schema"] == "horizon-current-reader-epoch-expectation-v1"
         and (template["epoch"], template["parent_slot"], template["terminal_slot"]) == (EPOCH, 73_439_999, 73_871_999)
         and template["parent_blockhash"] == "Hc5y2jk8Qtn2MPGvLg3ttWbq5F4ZpU2pDTSxJcJKceQw"
         and template["terminal_blockhash"] == "8TjaBurKTd1UA9pZ6rToZFAMLH211EnSy61o4ydiQ4ts"
         and template["provenance_sha256"] == "1b5c76e498e8e3463569fef690f8ead8a50071ec476bbdbfb2121257a69d269b",
         "foreign epoch 170 boundary expectations")

    need(not STATE.exists(), "publication workspace already exists")
    with tempfile.TemporaryDirectory(prefix=".epoch170-publication-prep-", dir=ROOT) as work:
        staged = Path(work) / STATE.name
        staged.mkdir(mode=0o700)
        for name in ("admission", "publication-scratch", "publication-receipts", "view", "boundary"):
            (staged / name).mkdir(mode=0o700)

        def final(binding):
            return {**binding, "path": str(STATE / Path(binding["path"]).relative_to(staged))}

        copy_small(staged / "view/epoch-170.jet", b"")
        copy_small(staged / "view/epoch-170.jet.sha256", f"{SHA}  epoch-170.jet\n".encode())
        refs = [final(copy_small(staged / "boundary" / name, body)) for name, body in evidence]
        expectation = final(save(staged / "BOUNDARY_EXPECTATION.json",
                                 dict(template, independent_evidence=[*refs, closure])))
        plan = final(save(staged / "CURRENT_READER_PLAN.json", dict(
            schema="horizon-current-reader-plan-v1", repository=str(args.repository), origin_url=ORIGIN,
            reader_commit=q["reader_commit"], pipeline=q["pipeline"], full_verifier=q["full_verifier"],
            qualification=qualification, scratch_directory=str(STATE / "publication-scratch"),
            threads=1, maximum_archive_bytes=LENGTH, minimum_free_bytes=1,
            epoch_expectations={"170": expectation})))
        workspace = final(save(staged / "VERIFIED_INPUTS_FOR_ADMISSION.json", dict(
            schema="horizon-170-zero-copy-publication-workspace-v1", epoch=EPOCH,
            verified_scan=closure, archived_object_bytes=LENGTH, archive_sha256=SHA,
            reader_plan=plan, uploader=uploader, uploader_seal=seal, uploader_qualification=proof,
            uploader_source=args.uploader_source, publication_authorized=False)))
        # Both directories live on the campaign filesystem. A failed prepare
        # leaves the canonical state absent, with no partially enrolled files.
        for directory in (staged / "view", staged / "boundary", staged):
            sync_directory(directory)
        staged.rename(STATE)
        sync_directory(ROOT)
    return workspace


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def build(out, *, fixture_only, state=STATE):
    version = workspace_version(state)
    previous = checked(TOOLCHAIN, uid=0)
    legacy = read_plan()
    if version >= 3 and not fixture_only:
        from refresh170 import verify_workspace

        workspace = verify_workspace(state)
    certified = {entry["path"]: entry["sha256"] for entry in legacy["cached_members"] + legacy["tool_inputs"]}
    dependencies = [previous[0], *(entry.split("=", 1)[1] for entry in previous if entry.endswith(".rlib"))]
    pins = [reference(path) for path in dependencies]
    need(all(row["sha256"] == certified.get(row["path"]) for row in pins), "different native compiler cache")
    prefix = previous[:-4]
    need(prefix[2:4] == ["--cfg", "publication_epoch146"], "different native compiler command")
    prefix[3] = "publication_epoch170"
    env = os.environ.copy()
    if version == 2:
        prefix.extend(("--cfg", "publication_epoch170_workspace_v2"))
    elif version >= 3:
        prefix.extend(("--cfg", "publication_epoch170_versioned_workspace"))
        env["HORIZON_PUBLICATION170_STATE"] = state.name
    sources = [HERE.parent / "custody.rs", *(HERE / name for name in ("main.rs", "lifecycle.rs", "price.rs", "profile170.rs"))]
    source_pins = [reference(path, source=True) for path in sources]
    rev = git(REPO, "rev-parse", "HEAD")
    if not fixture_only:
        if version >= 3:
            git(REPO, "merge-base", "--is-ancestor", rev, "origin/account-updates")
        for path in sources:
            need(git(REPO, "hash-object", str(path)) == git(REPO, "rev-parse", f"{rev}:{path.relative_to(REPO)}"),
                 "uncommitted native source " + str(path))
    new_directory(out)
    test = [*prefix, str(HERE / "main.rs"), "--test", "-o", str(out / "publication-tests")]
    subprocess.run(test, env=env, check=True, timeout=90)
    logs = command(out / "publication-tests", "--test-threads=1", timeout=90)
    need(qualified_log(logs), "epoch 170 native fixtures failed")
    if fixture_only:
        return {"tests": logs, "publication_authorized": False}
    current = pin(state / "VERIFIED_INPUTS_FOR_ADMISSION.json")
    if version >= 3:
        need(current == workspace, "new epoch 170 workspace changed during build")
    workspace = current
    data = checked(workspace, uid=0)
    close = data["verified_scan"]
    need(close == pin(CLOSURE), "verification closure changed")
    env.update(HORIZON_PUBLICATION170_WORKSPACE_SHA256=workspace["sha256"],
               HORIZON_PUBLICATION170_VERIFICATION_SHA256=close["sha256"])
    release = [*prefix, str(HERE / "main.rs"), f"--emit=dep-info={out / 'publication.d'},link",
               "-o", str(out / "publication")]
    subprocess.run(release, env=env, check=True, timeout=90)
    need(source_pins == [reference(path, source=True) for path in sources]
         and pins == [reference(path) for path in dependencies]
         and git(REPO, "rev-parse", "HEAD") == rev, "native tool build inputs moved")
    if version >= 3:
        need(verify_workspace(state) == workspace, "new epoch 170 workspace no longer accepts this build")
    owner = reference(out / "publication")
    workspace_binding = (dict(workspace_state=state.name, workspace_version=version)
                         if version >= 3 else {})
    report = save(out / "BUILD.json", dict(
        source=rev, sources=source_pins, inputs=pins, release=release, tests=logs,
        bits=owner, workspace=workspace, verified_scan=close,
        depfile=reference(out / "publication.d"), publication_authorized=False, **workspace_binding))
    proposed = deployment_plan(out / "ADMISSION_DEPLOYMENT_PLAN.json", state / "admission-tools-v1",
                               [("publication", owner, 0o555), ("BUILD.json", report, 0o444)])
    need(pin(SEALER, SEALER_SHA)["sha256"] == SEALER_SHA, "different native deployment sealer")
    return dict(build=report, operator_plan=proposed, operator_seal_argv=[
        str(SEALER), proposed["path"], "--plan-sha256", proposed["sha256"], "--self-sha256", SEALER_SHA])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for verb in ("test", "build"):
        stage = actions.add_parser(verb)
        stage.add_argument("out", type=Path)
        workspace_options(stage)
    prepare_cmd = actions.add_parser("prepare")
    prepare_cmd.add_argument("--repository", required=True, type=Path)
    prepare_cmd.add_argument("--uploader-source", required=True)
    for option in ("expectation-template", "qualification", "uploader-seal", "uploader-proof"):
        prepare_cmd.add_argument("--" + option, required=True, type=Path)
        prepare_cmd.add_argument("--" + option + "-sha", required=True)
    args = parser.parse_args()
    need(os.geteuid() == 0, "native fixtures and evidence require root custody")
    os.umask(0o077)
    result = prepare(args) if args.action == "prepare" else build(
        args.out, fixture_only=args.action == "test", state=workspace_state(args.workspace_version),
    )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
