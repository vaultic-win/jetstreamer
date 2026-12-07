#!/usr/bin/env python3
"""Bind the epoch 230 successor to its exact private verification."""

import hashlib
from pathlib import Path
import runpy

BASE = Path("/var/lib/jetstreamer")
MODULE = BASE / "horizon-foundation-release-selection-v1/foundation_successor_source.py"
assert hashlib.sha256(MODULE.read_bytes()).hexdigest() == "a2d9a5a3ddee578c1afa5ad6bfa263ee85440408c61a914acd4afee2877f7338"
code = runpy.run_path(str(MODULE))

if __name__ == "__main__":
    code["main"](code["Checkpoint"](
        epoch=230,
        previous=BASE / "horizon230-99618434-retained-runtime-v1",
        state=BASE / "horizon230-99625903-successor-source-v1",
        source_sha256="8f0f750f2c2dff03ce7624dc515976e0c3ec72e5fbf92a3d7b89d57c805c660c",
        producer_invocation="5b8c9ce49fad464bb8c5e4860aa6cec9",
        verifier="qa-foundation-230-99618434-retained-private-verification-v1.service",
        archive_end=99_618_434,
        successor_end=99_625_903,
        prior_positions=15_351,
        prior_blocks=14_200,
        terminal_schema="foundation-epoch230-hourly-terminal-v1",
        completion_schema="foundation-epoch230-99618434-retained-private-verification-completion-v1",
        source_keys=('first', 'last', 'endpoints'),
        retain_manifest_identity=False,
    ))
