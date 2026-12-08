#!/usr/bin/env python3
"""Qualify FR2 inputs for the interval after the retained 99,625,903 checkpoint."""

from hashlib import file_digest
from pathlib import Path
import runpy
import sys


BASE = Path("/var/lib/jetstreamer")
MODULE = BASE / "horizon-foundation-release-selection-v1/foundation_successor_source.py"
MODULE_SHA256 = "a2d9a5a3ddee578c1afa5ad6bfa263ee85440408c61a914acd4afee2877f7338"

with MODULE.open("rb") as stream:
    assert file_digest(stream, "sha256").hexdigest() == MODULE_SHA256
ops = runpy.run_path(str(MODULE))
scope = ops["Checkpoint"](
    epoch=230,
    previous=BASE / "horizon230-99625903-retained-runtime-v1",
    state=BASE / "horizon230-99633916-next-source-prospect-v1",
    source_sha256="b2ee8b23e4f0a04032840b0f77585e19f3307667d8890bb5ebcc984bc5fd082d",
    producer_invocation="cd662d954e2d4bd89a16633cad4a66fe",
    verifier="qa-foundation-230-99625903-retained-private-verification-v1.service",
    archive_end=99_625_903,
    successor_end=99_633_916,
    prior_positions=22_820,
    prior_blocks=21_200,
    terminal_schema="foundation-epoch230-hourly-terminal-v1",
    completion_schema="foundation-epoch230-99625903-retained-private-verification-completion-v1",
    source_keys=("first", "last", "endpoints"),
    retain_manifest_identity=False,
)


def check_static():
    with ops["HELPER"].open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == ops["HELPER_SHA256"]
    files = runpy.run_path(str(ops["HELPER"]))
    source_ref = files["ref"](scope.source)
    assert source_ref["sha256"] == scope.source_sha256
    source = files["bound"](source_ref)
    census = files["bound"](source["finalized_census"])
    launch = files["bound"](source["predecessor_registration"])
    assert (
        source["first"], source["last"], source["positions"], source["finalized_blocks"]
    ) == (scope.archive_end + 1, scope.successor_end, 8_013, 7_600)
    assert source["predecessor_registration"] == census["launch"]
    assert launch["invocation_id"] == scope.producer_invocation
    assert source["publication_authorized"] is census["publication_authorized"] is False
    return source_ref


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-static"]:
        print(check_static())
    else:
        assert sys.argv[1:] == []
        ops["main"](scope)
