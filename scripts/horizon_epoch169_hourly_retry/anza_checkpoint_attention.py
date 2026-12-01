"""Show the next prerequisite for the accepted Anza checkpoint handoff."""
from datetime import datetime
from pathlib import Path
import stat

RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
PRIVATE = Path("/home/sol/.jetstreamer-private")

INPUT_169 = PRIVATE / "epoch169-after-73375639-20261130-v1"
REPLAY_169 = RUNTIME / "epoch169-from-73375639-20261130-v1"
NINTH_143 = RUNTIME / "epoch143-tenth-input-20261201-v1/NINTH_PREFIX_ACCEPTANCE.json"
STAGES_169 = (
    (INPUT_169 / "FIXTURE_READ_COMPLETE.json", "Qualify the successor snapshot inputs."),
    (INPUT_169 / "TERMINAL_READ_COMPLETE.json", "Verify the successor’s terminal checkpoint."),
    (INPUT_169 / "BOOTSTRAP_READ_COMPLETE.json", "Restore and verify the successor’s starting snapshot."),
    (REPLAY_169 / "native-build-v1/COMPLETED.json", "Qualify the successor’s replay gate and guard."),
    (REPLAY_169 / "PRIVATE_PACKAGE_COMPLETE.json", "Seal the successor replay package."),
    (REPLAY_169 / "HELD_INDEX_ACCESS.json", "Verify access to the successor’s replay indexes."),
    (REPLAY_169 / "split-v1/GRANT.json", "Qualify the capacity and guarded launch."),
    (REPLAY_169 / "CHECKPOINT169_73375639_FIRST_PROTECTED_TRANSACTIONS.json",
     "Measure the successor’s first protected replay progress."),
)


def accepted_receipt(path, sampled_at):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return (stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o222
            and info.st_mtime <= sampled_at)


def pending(diagnostic, sample):
    sampled_at = datetime.fromisoformat(sample).timestamp()
    unit = diagnostic.get("unit", {}).get("Id")
    if unit == "horizon-qualify-169-from-73368852-20261130-v1.service":
        for receipt, description in STAGES_169:
            if not accepted_receipt(receipt, sampled_at):
                return description
        return "Successor started. Awaiting its first fleet sample."
    if unit == "horizon-qualify-143-ninth-hourly-20261130-v1.service":
        if accepted_receipt(NINTH_143, sampled_at):
            return "Closed interval verified. Prepare and qualify the next snapshot."
        return "Independently verify the closed checkpoint archive."
    if unit == "horizon-qualify-170-from-73834369-ram-20261130-v1.service":
        comparison = diagnostic.get("closed_comparison") or {}
        if Path(comparison.get("path", "")).parent.name != "epoch170-from-73834369-ram-20261130-v1":
            return "Verify the original replay’s exit and closed checkpoint."
        return "Prepare and qualify the next snapshot."
    return "Verify the closed checkpoint and qualify its successor."
