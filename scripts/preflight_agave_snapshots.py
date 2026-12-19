#!/usr/bin/env python3
r"""Build a singleton Agave v4 report offline from raw gcloud storage ls --json listings.

For epoch 1000, collect the root listings for 431*/snapshot-* and
432*/snapshot-* in one approved bucket. Include 431*/hourly/snapshot-*
if available for a more recent bootstrap. Use separate files for roots and
hourlies. Repeat a listing flag to combine multiple files of the same type.

    python3 scripts/preflight_agave_snapshots.py --epoch 1000 \
        --inventory-root-json roots.json --inventory-hourly-json hourly.json \
        --output epoch-1000.json

Review the fingerprint before enrollment. The supervisor independently checks
the first parent and terminal against the reader plan and revalidates the
exact bootstrap generation before download.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preflight_gcs_snapshots as gcs  # noqa: E402


EXTENSIONS = (".tar.zst", ".tar.lz4")


def build_report(
    epoch: int,
    roots: list[Path],
    hourlies: list[Path],
    bucket: str = gcs.BUCKET_NAME,
    parent_slot: int | None = None,
    terminal_slot: int | None = None,
) -> dict:
    if not 1000 <= epoch <= 1_000_000 or bucket not in gcs.SNAPSHOT_BUCKETS:
        raise gcs.PreflightError("unsupported Agave epoch or snapshot bucket")
    first, last = gcs.epoch_slot_range(epoch)
    prior = first - gcs.EPOCH_SLOTS
    exclusions = []

    def inventory(paths: list[Path], source: str) -> tuple[gcs.SnapshotObject, ...]:
        entries = []
        for path in paths:
            rows = gcs._strict_json_file(path, gcs.MAX_SOURCE_MANIFEST_BYTES, source)
            if not isinstance(rows, list):
                raise gcs.PreflightError(f"{source} inventory must be a JSON list")
            entries.extend(rows)
        # Validate the union so conflicting generations across files cannot
        # escape the same duplicate and alias checks as a single listing.
        return gcs.parse_inventory_json(
            json.dumps(entries), source, (prior, last), exclusions, bucket_name=bucket
        )

    root = inventory(roots, "root")
    hourly = inventory(hourlies, "hourly")
    bootstrap = gcs._unique_newest(
        [obj for obj in root + hourly if prior <= obj.slot < first and obj.extension in EXTENSIONS],
        f"epoch {epoch - 1} bootstrap",
    )
    checkpoints = gcs._root_checkpoints_through(
        root, bootstrap.slot, last, EXTENSIONS, f"epoch {epoch}"
    )
    if not checkpoints or checkpoints[-1].slot < first:
        raise gcs.PreflightError(f"no compatible root checkpoint in epoch {epoch}")
    if parent_slot is not None and not bootstrap.slot <= parent_slot < first:
        raise gcs.PreflightError("bootstrap inconsistent with first block's parent slot")
    if terminal_slot is not None and not checkpoints[-1].slot <= terminal_slot <= last:
        raise gcs.PreflightError("root checkpoint inconsistent with terminal block slot")
    if any(obj.size > 5 * (1 << 40) for obj in (bootstrap, *checkpoints)):
        raise gcs.PreflightError("snapshot larger than 5 TiB")
    # Cohort::agave_hashes includes the bootstrap and uses .tar.zst as the
    # hash-scheme label even when the transfer object is compressed with lz4.
    if sum(len(obj.filename) + 1 for obj in (bootstrap, *checkpoints)) > 1 << 20:
        raise gcs.PreflightError("checkpoint list exceeds the node's 1 MiB limit")
    cohort = {
        "first_epoch": epoch,
        "last_epoch": epoch,
        "runtime": "agave-v3",
        "accepted_extensions": list(EXTENSIONS),
        "publication_gate": "all-archives-validated-and-final-root-verified",
        "bootstrap": gcs._manifest_object(bootstrap),
        "root_checkpoints": [gcs._manifest_object(obj) for obj in checkpoints],
    }
    manifest = {
        "schema": gcs.SCHEMA,
        "bucket": f"gs://{bucket}",
        "epoch_slots": gcs.EPOCH_SLOTS,
        "first_epoch": epoch,
        "last_epoch": epoch,
        "verification_cohorts": [cohort],
    }
    return {
        "manifest": manifest,
        "manifest_fingerprint": gcs.manifest_fingerprint(manifest),
        "inventory_exclusions": exclusions,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--epoch", type=int, required=True)
    parser.add_argument("--inventory-root-json", type=Path, action="append", required=True)
    parser.add_argument("--inventory-hourly-json", type=Path, action="append", default=[])
    parser.add_argument("--snapshot-bucket", choices=gcs.SNAPSHOT_BUCKETS, default=gcs.BUCKET_NAME)
    parser.add_argument("--parent-slot", type=int, help="Check against the first produced block's parent")
    parser.add_argument("--terminal-slot", type=int, help="Check against the last produced block")
    parser.add_argument("--output", type=Path, help="Create a new report file (default stdout)")
    args = parser.parse_args(argv)
    try:
        report = build_report(
            args.epoch, args.inventory_root_json, args.inventory_hourly_json,
            args.snapshot_bucket, args.parent_slot, args.terminal_slot,
        )
        data = json.dumps(report, sort_keys=True, indent=2) + "\n"
        if len(data) > 16 << 20:
            raise gcs.PreflightError("report exceeds the supervisor's 16 MiB limit")
        if args.output is None:
            sys.stdout.write(data)
        else:
            fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                with os.fdopen(fd, "w", encoding="ascii") as output:
                    output.write(data)
                    output.flush()
                    os.fsync(output.fileno())
            except OSError:
                args.output.unlink(missing_ok=True)
                raise
    except (OSError, ValueError, gcs.PreflightError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
