"""Read only the two pinned GCS metadata records using the enrolled intake identity."""
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PRIVATE = Path("/home/ubuntu/.jetstreamer-private")
ROOT = PRIVATE / "epoch227-98265248-source-dec12-v1"
INVENTORY = PRIVATE / "foundation-227-266-successor-source.mb2z2zhf/227-inventory.json"
INVENTORY_SHA = "f8188fa9536c20a99f444c0b8c48382c34efc5e85ff5b8e54581cafbf07084a1"
ACCESS = PRIVATE / "epoch296-pinned-root-1649156942658350-v1/restore.json"
ACCESS_SHA = "7d46219f1b94a835c4c55a62246f5ac872b30ef0a1541154a4a7c7e001d36aed"
SCOPE = {98257605: "1632781196622567", 98265248: "1632781182437991"}
FIELDS = ("bucket", "name", "generation", "size", "crc32c", "md5Hash", "etag")


def read_bound(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"metadata digest differs: {path}")
    return json.loads(raw)


def select(rows):
    by_slot = {}
    for row in rows:
        meta = row["metadata"]
        assert meta["bucket"] == "mainnet-beta-ledger-us-ny5"
        name = meta["name"]
        prefix = "98063464/hourly/snapshot-"
        assert name.startswith(prefix) and name.endswith(".tar.zst")
        slot = int(name.removeprefix(prefix).split("-", 1)[0])
        assert row["url"] == f"gs://{meta['bucket']}/{name}#{meta['generation']}"
        assert slot not in by_slot
        by_slot[slot] = {k: meta[k] for k in FIELDS}
    assert min(s for s in by_slot if s > 98257605) == 98265248
    assert all(by_slot[s]["generation"] == generation for s, generation in SCOPE.items())
    return {s: by_slot[s] for s in SCOPE}


def get(meta, access):
    uri = f"gs://{meta['bucket']}/{meta['name']}#{meta['generation']}"
    env = dict(os.environ, CLOUDSDK_CORE_DISABLE_PROMPTS="1")
    cmd = [access["gcloud_bin"], "--quiet", "--account=" + access["gcloud_account"],
           "--billing-project=" + access["billing_project"], "storage", "objects", "describe",
           uri, "--raw", "--format=json(" + ",".join(FIELDS) + ")"]
    result = subprocess.run(cmd, env=env, capture_output=True, timeout=45)
    record = {"uri": uri, "sample_utc": datetime.now(timezone.utc).isoformat(),
              "exit_code": result.returncode, "cached_metadata": meta}
    if result.returncode:
        error = result.stderr.decode(errors="replace").lower()
        if "reauthentication" in error and "cannot prompt" in error:
            failure = "noninteractive_reauthentication_required"
        elif "permission" in error or "403" in error:
            failure = "permission_denied"
        else:
            failure = "gcloud_describe_failed"
        return dict(record, authenticated=False, failure=failure,
                    error_sha256=hashlib.sha256(result.stderr).hexdigest())
    observed = json.loads(result.stdout)
    observed = {field: str(observed[field]) for field in FIELDS}
    if observed != meta:
        raise ValueError("fresh generation metadata differs from the pinned inventory")
    return dict(record, authenticated=True, fresh_metadata=observed)


def main():
    assert __debug__
    access = read_bound(ACCESS, ACCESS_SHA)
    assert access["billing_project"] == "principal-lane-200702"
    assert Path(access["gcloud_bin"]).is_absolute()
    assert hashlib.sha256(Path(access["gcloud_bin"]).resolve().read_bytes()).hexdigest() == access["gcloud_bin_sha256"]
    selected = select(read_bound(INVENTORY, INVENTORY_SHA))
    record = {"inventory_sha256": INVENTORY_SHA, "access_receipt_sha256": ACCESS_SHA,
              "payload_bytes": 0, "observations": {str(s): get(meta, access) for s, meta in selected.items()}}
    output = ROOT / "gcs-metadata.json"
    if sys.argv[1:] == ["--refresh"]:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        output = ROOT / f"gcs-metadata-{stamp}.json"
    elif sys.argv[1:]:
        raise SystemExit("usage: gcs_metadata.py [--refresh]")
    with output.open("x") as f:
        json.dump(record, f, indent=2, sort_keys=True)
        f.write("\n")
    output.chmod(0o400)
    print(output, hashlib.sha256(output.read_bytes()).hexdigest())
    print({s: o.get("failure", "authenticated") for s, o in record["observations"].items()})


if __name__ == "__main__":
    main()
