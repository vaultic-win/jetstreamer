"""Bind the extracted epoch 271 candidate to the qualified ordinary reader."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
from tempfile import NamedTemporaryFile

BASE = Path("/var/lib/jetstreamer")
HANDOFF = BASE / "horizon271-current-reader-handoff-v1"
OUTPUT = BASE / "horizon271-current-reader-plan-v1"
EXTRACTION = BASE / "horizon271-extraction-production-v1/completion.json"
CANDIDATE = Path(
    "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3/output/epoch-271.jet"
)
READER = BASE / "horizon258-current-reader-35844779b-qualification-v1/reader-plan.json"
READER_SHA = "cc205c41f9a8243473a51d3f551828b4fa4b916b12d6d20a3a2652bf7a0500b6"
PREPARATION = {
    "path": str(BASE / "horizon271-current-reader-ordinary-boundary-qei7oodf/preparation.json"),
    "sha256": "e200b6af30752fbce35fa8cf57c31e416ce77402443250362e4117af9f19f258",
}


def binding(path, raw):
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}


def seal(path, expected=None):
    if path.resolve(strict=True) != path:
        raise ValueError(f"Noncanonical evidence path {path}")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        before = os.fstat(stream.fileno())
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != 0 or before.st_nlink != 1
                or before.st_mode & 0o222 or before.st_size > 1 << 20):
            raise ValueError(f"Evidence lacks immutable root custody at {path}")
        raw = stream.read((1 << 20) + 1)
        after = path.lstat()
        if (not os.path.samestat(before, after) or before.st_ctime_ns != after.st_ctime_ns
                or len(raw) != before.st_size):
            raise ValueError(f"Evidence changed at {path}")
    reference = binding(path, raw)
    if expected is not None and reference != expected:
        raise ValueError(f"Evidence digest changed at {path}")
    return reference, raw


def load(path, expected=None):
    reference, raw = seal(path, expected)
    return reference, json.loads(raw)


def qualified_template():
    template_ref, template = load(READER, {"path": str(READER), "sha256": READER_SHA})
    _, preparation = load(Path(PREPARATION["path"]), PREPARATION)
    if (template["schema"] != "horizon-current-reader-plan-v1"
            or template["reader_commit"] != preparation["reader_commit"]
            or template["full_verifier"] != preparation["full_verifier"]
            or template["pipeline"] != preparation["pipeline"]
            or template["qualification"] != preparation["current_pair_acceptance"]):
        raise ValueError("Reader plan differs from the qualified epoch 271 pair")
    _, acceptance = load(Path(template["qualification"]["path"]), template["qualification"])
    if (acceptance["full_and_plugin_capabilities_accepted"] is not True
            or acceptance["source_artifact_correspondence_accepted"] is not True):
        raise ValueError("Reader qualification did not pass")
    return template_ref, template, preparation


def equivalent_reader(template, reference):
    _, proof = load(Path(reference["path"]), reference)
    _, comparison = load(Path(proof["comparison"]["path"]), proof["comparison"])
    acceptance_ref, acceptance = load(Path(proof["qualification"]["path"]), proof["qualification"])
    if (proof["schema"] != "foundation-current-reader-plan-equivalence-v1"
            or proof["publication_authorized"] is not False
            or comparison["schema"] != "foundation-current-reader-exact-source-equivalence-v1"
            or comparison["publication_authorized"] is not False
            or comparison["original_qualification"] != template["qualification"]
            or comparison["qualified_reader_commit"] != template["reader_commit"]
            or not comparison["same_compiled_source_sha256"]
            or acceptance["schema"] != "horizon-current-reader-main-acceptance-v1"
            or acceptance["reader_commit"] != comparison["fetched_branch_commit"]
            or acceptance["source_artifact_correspondence_accepted"] is not True
            or acceptance["full_and_plugin_capabilities_accepted"] is not True
            or template["qualification"] not in acceptance["source_build_evidence"]
            or proof["comparison"] not in acceptance["source_build_evidence"]
            or any(template[key] != comparison[key] or template[key] != acceptance[key]
                   for key in ("pipeline", "full_verifier"))
            or any(comparison[key] != acceptance[key] for key in ("cargo_features", "rustc_flags"))):
        raise ValueError("Equivalent reader does not bind the original qualified artifacts")
    return {"reader_commit": acceptance["reader_commit"], "qualification": acceptance_ref}


def check_candidate(candidate):
    if candidate["path"] != str(CANDIDATE) or CANDIDATE.resolve(strict=True) != CANDIDATE:
        raise ValueError("Unexpected extracted archive path")
    current = CANDIDATE.lstat()
    if (not stat.S_ISREG(current.st_mode) or current.st_uid != 1000 or current.st_nlink != 1
            or stat.S_IMODE(current.st_mode) != 0o400
            or (current.st_dev, current.st_ino, current.st_size, current.st_ctime_ns)
            != tuple(candidate[key] for key in ("device", "inode", "bytes", "ctime_ns"))):
        raise ValueError("Candidate no longer matches the frozen extraction identity")


def install(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    try:
        with NamedTemporaryFile(dir=path.parent) as pending:
            pending.write(raw)
            pending.flush()
            os.fchmod(pending.fileno(), 0o400)
            os.fsync(pending.fileno())
            os.link(pending.name, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except FileExistsError:
        pass
    reference, _ = seal(path, binding(path, raw))
    return reference


def prepare(template_ref, template, preparation, equivalence=None):
    handoff_ref, handoff = load(HANDOFF / "handoff.json")
    if (handoff["schema"] != "foundation-epoch271-extracted-verification-handoff-v1"
            or handoff["preparation"] != PREPARATION or handoff["epoch"] != 271
            or handoff["verified_positions_in_extraction"] != 432_000
            or handoff["provenance_version"] != 2 or handoff["publication_authorized"] is not False
            or handoff["reader_commit"] != template["reader_commit"]
            or handoff["verifier"] != template["full_verifier"] or handoff["pipeline"] != template["pipeline"]):
        raise ValueError("Unexpected epoch 271 provenance handoff")
    completion_ref, completion = load(EXTRACTION, handoff["extraction_completion"])
    candidate = completion["candidate"]
    if (completion["schema"] != "foundation-epoch271-extraction-completion-v1"
            or completion["publication_authorized"] is not False
            or completion["verified_slots"] != 432_000 or not completion["pid1_success_cursor"]
            or candidate != handoff["candidate"]
            or not 0 < candidate["bytes"] <= template["maximum_archive_bytes"]):
        raise ValueError("Extraction completion differs from the handoff")
    check_candidate(candidate)
    expectation_ref, expectation = load(HANDOFF / "epoch-271.json", handoff["epoch_expectation"])
    _, base = load(Path(preparation["ordinary_epoch_expectation"]["path"]),
                   preparation["ordinary_epoch_expectation"])
    provenance = handoff["provenance_sha256"]
    if (not isinstance(provenance, str) or len(provenance) != 64
            or any(char not in "0123456789abcdef" for char in provenance)
            or expectation != base | {"provenance_sha256": provenance}):
        raise ValueError("Bound reader expectation differs from the finalized epoch boundaries")
    playback = OUTPUT / "playback"
    facts = playback.lstat()
    if (playback.resolve(strict=True) != playback or not stat.S_ISDIR(facts.st_mode)
            or facts.st_uid != 0 or stat.S_IMODE(facts.st_mode) != 0o700):
        raise ValueError("Reader scratch is outside private root custody")
    plan = template | {"scratch_directory": str(playback), "maximum_archive_bytes": candidate["bytes"],
                       "epoch_expectations": {"271": expectation_ref}}
    if equivalence is not None:
        plan.update(equivalent_reader(template, equivalence))
    plan_ref = install(OUTPUT / "reader-plan.json", plan)
    check_candidate(candidate)
    receipt = {
        "schema": "foundation-epoch271-ordinary-reader-plan-preparation-v1",
        "epoch": 271,
        "base_reader_plan": template_ref,
        "reader_plan": plan_ref,
        "provenance_handoff": handoff_ref,
        "extraction_completion": completion_ref,
        "candidate": candidate,
        "fresh_branch_and_admission_required": True,
        "full_and_plugin_verification_complete": False,
        "publication_authorized": False,
    }
    if equivalence is not None:
        receipt["reader_equivalence"] = equivalence
    return install(OUTPUT / "preparation.json", receipt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-template", action="store_true")
    parser.add_argument("--reader-equivalence", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    template = qualified_template()
    proof = (dict(zip(("path", "sha256"), args.reader_equivalence, strict=True))
             if args.reader_equivalence else None)
    if args.check_template:
        if proof is None:
            print(json.dumps(template[0]))
        else:
            print(json.dumps({"base_reader_plan": template[0], "reader_equivalence": proof,
                              **equivalent_reader(template[1], proof)}))
    else:
        print(json.dumps(prepare(*template, equivalence=proof)))


if __name__ == "__main__":
    main()
