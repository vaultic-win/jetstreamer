#!/usr/bin/env python3
r"""Propose independent historical replay inputs from reviewed gcloud JSON files.

    python3 -B scripts/plan_independent_snapshots.py --epochs 216-218,233 \
      --location DE/FRA --output-dir new-review \
      --inventory mainnet-beta-ledger-europe-fr2 fr-roots.json fr-hourly.json \
      --inventory mainnet-beta-ledger-us-ny5 ny-roots.json ny-hourly.json

Supply unassigned targets only, or replace --epochs with --routes FILE for
the refill candidates in a current supervisor routes JSON export. Refresh
that export before each run. Review the new singleton reports and the
proposed manifests and manifest_for maps on stdout before enrollment. No
existing config, pins, assignments or cloud objects are changed. Exit 0 if
any proposal was produced, 2 if all targets were blocked, 1 on an I/O error.
Only --auto-location makes a network request, to Cloudflare's HTTPS trace.
"""

from __future__ import annotations

import argparse
from contextlib import closing
import http.client
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preflight_gcs_snapshots as gcs  # noqa: E402


NY5, FR2, SG1 = gcs.SNAPSHOT_BUCKETS
# Mirror historical warmup floors in generation-supervisor/src/replay/source.rs.
WARMUP_FLOORS = {
    204: 88_127_580, 206: 88_991_050, 213: 92_015_419, 214: 92_447_542,
    216: 93_311_535, 233: 100_655_540, 266: 114_910_768,
}
EUROPE = frozenset(
    "AD AL AT BA BE BG BY CH CY CZ DE DK EE ES FI FR GB GR HR HU IE IS IT LI LT "
    "LU LV MC MD ME MK MT NL NO PL PT RO RS SE SI SK SM TR UA VA".split()
)
ASIA_PACIFIC = frozenset(
    "AU BD BN BT CN HK ID IN JP KH KR LA LK MM MN MO MV MY NP NZ PH PK SG TH TW VN".split()
)


def targets(text: str, *, canonical: bool = False) -> list[int]:
    epochs = set()
    previous = 0
    for part in text.split(","):
        if not re.fullmatch(r"[1-9][0-9]{2}(?:-[1-9][0-9]{2})?", part):
            raise argparse.ArgumentTypeError("expected epochs like 216-218,233")
        first, _, last = part.partition("-")
        start, end = int(first), int(last or first)
        if not 201 <= start <= end <= 300:
            raise argparse.ArgumentTypeError("expected historical epochs in 201-300")
        # Intake::label emits ordered, nonadjacent intervals and bare singletons.
        if canonical and (start <= previous + 1 or (last and start == end)):
            raise argparse.ArgumentTypeError("noncanonical active_range")
        previous = end
        for epoch in range(start, end + 1):
            if epoch in epochs:
                raise argparse.ArgumentTypeError(f"duplicate target epoch {epoch}")
            epochs.add(epoch)
    return sorted(epochs)


def read_json(path: Path, label: str):
    # Check for FIFOs before opening. The common strict reader also checks
    # file identity across the read, size, duplicate keys and JSON syntax.
    if not stat.S_ISREG(path.lstat().st_mode) or path.resolve() != path.absolute():
        raise gcs.PreflightError(f"{label} must be a regular file at a canonical path")
    return gcs._strict_json_file(path, gcs.MAX_SOURCE_MANIFEST_BYTES, label)


def route_targets(path: Path) -> list[int]:
    """Only the explicit refill set can propose new work in a historical campaign."""
    routes = read_json(path, "routes")
    if (not isinstance(routes, dict) or routes.get("binding_valid") is not True
            or routes.get("execution_release_current") is not True):
        raise gcs.PreflightError("routes require a valid binding and current execution release")
    if "release_valid_until" in routes:
        until = routes["release_valid_until"]
        if type(until) is not int or until <= time.time():
            raise gcs.PreflightError("invalid or expired routes release")
    label = routes.get("active_range")
    if not isinstance(label, str):
        raise gcs.PreflightError("routes require active_range")
    try:
        active = set(targets(label, canonical=True))
    except argparse.ArgumentTypeError as exc:
        raise gcs.PreflightError("invalid routes active_range") from exc

    def epochs(key: str) -> list[int]:
        data = routes.get(key)
        if (not isinstance(data, list)
                or any(type(n) is not int or not 201 <= n <= 300 for n in data)
                or sorted(set(data)) != data):
            raise gcs.PreflightError(f"routes {key} must be sorted unique epochs in 201-300")
        return data

    assigned = epochs("assigned")
    if not assigned:
        raise gcs.PreflightError("routes require the current nonempty assigned array")
    protected = set(assigned).union(epochs("import_holds"), epochs("continuing"))
    candidates = epochs("refill_candidates")
    if not active.issuperset(candidates):
        raise gcs.PreflightError("routes refill_candidates outside active_range")
    return [n for n in candidates if n not in protected]


def location(text: str) -> str:
    code = text.upper()
    if not re.fullmatch(r"[A-Z]{2}(?:/[A-Z]{3})?|NY5|FR2|SG1", code):
        raise argparse.ArgumentTypeError("expected a country, country/colo, NY5, FR2 or SG1")
    return code


def detect_location() -> str | None:
    # A direct HTTPS connection uses no proxy credentials, redirects or cookies.
    # Never log trace text or exceptions. The trace also contains the client IP.
    try:
        with closing(http.client.HTTPSConnection("www.cloudflare.com", timeout=3)) as conn:
            conn.request("GET", "/cdn-cgi/trace")
            response = conn.getresponse()
            if response.status != 200:
                return None
            body = response.read(4097)
        if len(body) > 4096:
            return None
        fields = {}
        for line in body.decode("ascii").splitlines():
            name, _, value = line.partition("=")
            if name in ("loc", "colo"):
                if name in fields:
                    return None
                fields[name] = value
        pair = f"{fields.get('loc')}/{fields.get('colo')}"
        if re.fullmatch(r"[A-Z]{2}/[A-Z]{3}", pair):
            return pair
    except (OSError, http.client.HTTPException, ValueError):
        pass
    return None


def bucket_order(where: str | None, extra: list[str]) -> list[str]:
    # Coarse egress hint only. Inventory and pin checks are independent of it.
    code = (where or "").partition("/")[0]
    nearest = NY5
    if code == "FR2" or code in EUROPE:
        nearest = FR2
    elif code == "SG1" or code in ASIA_PACIFIC:
        nearest = SG1
    return list(dict.fromkeys([nearest, NY5, *extra]))


def read_listing(path: Path, source: str) -> str:
    rows = read_json(path, f"{source} inventory")
    if not isinstance(rows, list):
        raise gcs.PreflightError(f"{source} inventory must contain a JSON list")
    return json.dumps(rows, allow_nan=False, separators=(",", ":"))


def singleton(epoch: int, bucket: str, listings: tuple[str, str]) -> dict:
    # Scope parsing to this epoch. A conflicting generation in an unrelated
    # epoch must not poison all the other candidates in this region.
    slots = gcs.requested_slot_range(epoch, epoch)
    exclusions = []
    roots, hourlies = (
        gcs.parse_inventory_json(text, source, slots, exclusions, bucket_name=bucket)
        for source, text in zip(("root", "hourly"), listings)
    )
    plans = gcs.build_epoch_plans(roots, hourlies, epoch, epoch)
    (plan,) = plans
    if plan.bootstrap.slot < WARMUP_FLOORS.get(epoch, 0):
        raise gcs.PreflightError("bootstrap predates registered runtime warmup")
    if any(obj.size > 5 << 40 for obj in (plan.bootstrap, *plan.checkpoints)):
        raise gcs.PreflightError("snapshot exceeds 5 TiB")
    manifest = gcs.build_manifest(plans, bucket_name=bucket)
    return {
        "manifest": manifest,
        "manifest_fingerprint": gcs.manifest_fingerprint(manifest),
        "inventory_exclusions": exclusions,
    }


def plan(
    epochs: list[int], inventories: dict[str, tuple[Path, Path]], order: list[str], output: Path
) -> dict:
    if not epochs or len(epochs) != len(set(epochs)) or any(
        type(epoch) is not int or not 201 <= epoch <= 300 for epoch in epochs
    ):
        raise gcs.PreflightError("expected unique historical epochs in 201-300")
    if (set(order) | inventories.keys()) - set(gcs.SNAPSHOT_BUCKETS):
        raise gcs.PreflightError("unrecognized snapshot bucket")
    output = output.absolute()
    if output.resolve() != output:
        raise gcs.PreflightError("output path must be canonical and free of symlinks")
    output.mkdir(mode=0o700)  # Every run uses a fresh directory, never a live template.
    manifests, manifest_for, rejected, selected = {}, {}, {}, {}
    cache = {}
    unreadable = {}
    blocked = []
    for epoch in epochs:
        errors = {}
        for bucket in order:
            if bucket not in inventories:
                errors[bucket] = "no reviewed inventory pair supplied"
                continue
            if bucket in unreadable:
                errors[bucket] = unreadable[bucket]
                continue
            try:
                if bucket not in cache:
                    root, hourly = inventories[bucket]
                    cache[bucket] = (read_listing(root, "root"), read_listing(hourly, "hourly"))
                report = singleton(epoch, bucket, cache[bucket])
                data = json.dumps(report, sort_keys=True, allow_nan=False) + "\n"
                if len(data) > 16 << 20:
                    raise gcs.PreflightError("report exceeds supervisor's 16 MiB limit")
            except (gcs.PreflightError, OSError, ValueError, RecursionError) as exc:
                errors[bucket] = str(exc)[:500]
                if bucket not in cache:
                    unreadable[bucket] = errors[bucket]
                continue
            path = output / f"epoch-{epoch}.json"
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                with os.fdopen(fd, "w", encoding="ascii") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            except OSError:
                path.unlink(missing_ok=True)
                raise
            manifests[str(path)] = report["manifest_fingerprint"]
            manifest_for[str(epoch)] = str(path)
            selected[str(epoch)] = bucket
            break
        else:
            blocked.append(epoch)
        if errors:
            rejected[str(epoch)] = errors
    return {
        "bucket_order": order, "selected": selected, "rejected": rejected, "blocked": blocked,
        "manifests": manifests, "manifest_for": manifest_for, "admission": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--epochs", type=targets, help="explicit targets, e.g. 216-218,233")
    source.add_argument("--routes", type=Path, help="current supervisor routes JSON export")
    parser.add_argument("--inventory", nargs=3, action="append", required=True,
                        metavar=("BUCKET", "ROOT_JSON", "HOURLY_JSON"))
    parser.add_argument("--output-dir", type=Path, required=True, help="fresh directory to create")
    geo = parser.add_mutually_exclusive_group()
    geo.add_argument("--location", type=location, help="country, country/colo or NY5, FR2, SG1")
    geo.add_argument("--auto-location", action="store_true", help="query Cloudflare (default offline)")
    parser.add_argument("--fallback-bucket", choices=gcs.SNAPSHOT_BUCKETS, action="append",
                        default=[], help="additional reviewed bucket after closest and NY5")
    args = parser.parse_args(argv)
    inventories = {}
    for bucket, root, hourly in args.inventory:
        if bucket not in gcs.SNAPSHOT_BUCKETS or bucket in inventories:
            parser.error("expected one inventory pair per named official bucket")
        inventories[bucket] = (Path(root), Path(hourly))
    for bucket in args.fallback_bucket:
        if bucket not in inventories:
            parser.error("each additional fallback requires an inventory pair")
    try:
        epochs = route_targets(args.routes) if args.routes is not None else args.epochs
        if not epochs:
            print("no eligible refill candidates", file=sys.stderr)
            return 2
        where = detect_location() if args.auto_location else args.location
        result = plan(epochs, inventories, bucket_order(where, args.fallback_bucket), args.output_dir)
    except (gcs.PreflightError, OSError, ValueError, RecursionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["manifest_for"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
