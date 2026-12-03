"""Seal the signed Bank boundary on the original guarded epoch 229 replay."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from epoch266_extension_overlap import BASE, binding, bound, properties, record


STATE = BASE / "horizon229-98965860-repair-production-v1"
LAUNCH = {
    "path": str(STATE / "cadence-registration.json"),
    "sha256": "f4eef36480f2479a277c6e33e377b9b6fef7d4b5c1c9eaf24d8ec2b02fe1bb80",
}
UNIT = "horizon-qualify-229-hourly-98970796-bank98965860-v1.service"
INVOCATION = "6b1a0c9ef6bb4358a9cf1bdce37829bf"
GUARD = "horizon-229-hourly-98970796-bank98965860-protective-v1.timer"
PARENT = 98_965_860
CHILD = PARENT + 1
PRIOR_BANK = "8yD4J9jZTZGhtXAjjvTWrL1w8UiaWxbhq7hr5wsGwu1m"
BANK = "Z9LrNHSfyrZyhWwBakQSFkFkCPYqkvgTrdrftAF8vAK"
SIGNATURE = "276N9N6icCPpX65SxLnHHstTsgKLW74dfBbz9KSm4rLe8zF49fuaSjWy5PRBprQ5QH2oq4LG8kqtRQ72ThV865SN"
WITNESS_SHA = "249a34c9c7a194dd53ce336e8c325402cb7c6996de42f12fafd078f8693882a6"
OUTPUT = f"signed-bank-through-{CHILD}.json"
BANK_MARKER = f"historical checkpoint slot={PARENT} "
HASHES_MARKER = f"epoch229_slot_hashes child={CHILD} "
VOTE_MARKER = f"epoch 229 verified exact signed transaction 286 at slot {CHILD}"
EXPECTED_HASHES = (
    f"{HASHES_MARKER}prior_slot={PARENT - 1} prior_hash=Some({PRIOR_BANK}) "
    f"parent_slot={PARENT} parent_hash=Some({BANK})"
)


def evidence(records, producer_pid):
    groups = []
    for marker in (BANK_MARKER, HASHES_MARKER, VOTE_MARKER):
        matches = [row for row in records if marker in row["MESSAGE"]]
        if not matches:
            return None
        if len(matches) != 1:
            raise ValueError(f"Epoch 229 emitted multiple boundary records for {marker}")
        groups.append(matches[0])
    checkpoint, hashes, vote = groups
    if not all(row["_SYSTEMD_UNIT"] == UNIT and row["_SYSTEMD_INVOCATION_ID"] == INVOCATION for row in groups):
        raise ValueError("Epoch 229 boundary records have a foreign invocation")
    if (checkpoint["_PID"] != str(producer_pid) or vote["_PID"] != str(producer_pid)
            or hashes["_PID"] == str(producer_pid)
            or f"{BANK_MARKER}bank_hash={BANK} " not in checkpoint["MESSAGE"]
            or " complete=true " not in checkpoint["MESSAGE"]
            or hashes["MESSAGE"] != EXPECTED_HASHES or not vote["MESSAGE"].endswith(VOTE_MARKER)):
        raise ValueError("Epoch 229 signed vote, parent Bank, or SlotHashes differs")
    return groups


def journal():
    query = "|".join((BANK_MARKER, HASHES_MARKER, VOTE_MARKER + "$"))
    raw = subprocess.run(
        ["/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", f"--grep={query}",
         f"_SYSTEMD_UNIT={UNIT}", f"_SYSTEMD_INVOCATION_ID={INVOCATION}"],
        capture_output=True, timeout=12,
    )
    if raw.returncode not in (0, 1) or raw.stderr:
        raise RuntimeError(raw.stderr.decode(errors="replace").strip())
    return [json.loads(line) for line in raw.stdout.splitlines()]


def guard_sample(launch, worker_pid, vote_time):
    guard_root = STATE / "guard-receipts"
    candidates = [path for path in guard_root.glob("sample-*.json")
                  if abs(path.stat().st_mtime - vote_time) <= 40]
    for path in sorted(candidates, key=lambda path: abs(path.stat().st_mtime - vote_time)):
        reference = binding(path)
        sample = bound(reference)
        if (sample["producer_invocation_id"] == INVOCATION
                and sample["plan_sha256"] == launch["guard_plan"]["sha256"]
                and sample["producer"]["pid"] == launch["main_pid"]
                and sample["producer"]["active"] == "active"
                and any(int(row[0]) == worker_pid for row in sample["workers"])
                and abs(sample["recorded_unix_seconds"] - vote_time) <= 30
                and all(sample[key] is None for key in (
                    "trip_reason", "root_physical_observation_error", "worker_observation_error"))):
            return reference
    return None


def collect():
    launch = bound(LAUNCH)
    assert launch["unit"] == UNIT and launch["invocation_id"] == INVOCATION
    assert launch["first_replay_slot"] == 98_939_267 and launch["terminal_slot"] == 98_970_796
    scope = bound(bound(launch["profile"])["source"])
    witness = scope["signed_vote_witness"]
    assert binding(Path(witness["path"])) == witness and witness["sha256"] == WITNESS_SHA
    signed = json.loads(Path(witness["path"]).read_bytes())["mismatch"]
    assert (signed["block_slot"], signed["entry"], signed["transaction"]) == (CHILD, 254, 286)
    assert signed["signed_bank_hash"] == BANK and signed["signature"] == SIGNATURE
    target = STATE / OUTPUT
    if target.is_file():
        sealed = binding(target)
        assert bound(sealed)["launch"] == LAUNCH
        return sealed
    owner = properties(UNIT)
    live = (owner["ActiveState"], owner["InvocationID"], owner["MainPID"]) == (
        "active", INVOCATION, str(launch["main_pid"]))
    if live:
        subprocess.run(["/usr/bin/systemctl", "is-active", "--quiet", GUARD], check=True, timeout=5)
    else:
        terminal_path = STATE / "terminal.json"
        if not terminal_path.is_file():
            return None
        terminal = bound(binding(terminal_path))
        assert terminal["launch"] == LAUNCH and terminal["invocation_id"] == INVOCATION
        assert terminal["guard_drained"] is True and terminal["publication_authorized"] is False
    records = evidence(journal(), launch["main_pid"])
    if records is None:
        return None
    vote_time = int(records[2]["__REALTIME_TIMESTAMP"]) / 1_000_000
    worker = int(records[1]["_PID"])
    if sample := guard_sample(launch, worker, vote_time):
        return record(STATE, OUTPUT, dict(
            schema="foundation-epoch229-98965861-protected-repair-boundary-v1",
            epoch=229, launch=LAUNCH, invocation_id=INVOCATION, witness=witness, records=records,
            guard=sample, parent_bank_hash=BANK, vote_slot=CHILD, signature=SIGNATURE,
            publication_authorized=False,
        ))
    if not live or time.time() - vote_time > 40:
        raise RuntimeError("No matching protective sample was recorded at the repaired boundary")
    return None


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__ and sys.argv[1:] == ["--collect"]
    os.umask(0o077)
    status = collect() or {"invocation_id": INVOCATION, "boundary_receipt": "pending"}
    print(json.dumps(status, sort_keys=True))
