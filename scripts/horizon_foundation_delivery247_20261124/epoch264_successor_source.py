#!/usr/bin/env python3
"""Bind the epoch 264 successor to its exact private verification."""

import hashlib
from pathlib import Path
import runpy

BASE = Path("/var/lib/jetstreamer")
MODULE = BASE / "horizon-foundation-release-selection-v1/foundation_successor_source.py"
assert hashlib.sha256(MODULE.read_bytes()).hexdigest() == "a2d9a5a3ddee578c1afa5ad6bfa263ee85440408c61a914acd4afee2877f7338"
code = runpy.run_path(str(MODULE))

if __name__ == "__main__":
    code["main"](code["Checkpoint"](
        epoch=264,
        previous=BASE / "horizon264-114065309-split-v1",
        state=BASE / "horizon264-114072666-successor-source-v1",
        source_sha256="f678020ad41ca1f67a6b0f3eac4505a35545932e895eb58aff6548686b41eab7",
        producer_invocation="d24d2046a88e4c6093cfe65f042c68b8",
        verifier="qa-foundation-264-114065309-adjacent-private-verification-v1.service",
        archive_end=114_065_309,
        successor_end=114_072_666,
        prior_positions=6_999,
        prior_blocks=6_400,
        terminal_schema="foundation-epoch264-114065309-split-terminal-v1",
        completion_schema="foundation-epoch264-114065309-adjacent-private-poh-completion-v1",
        source_keys=('first_slot', 'last_slot', 'objects'),
        retain_manifest_identity=True,
    ))
