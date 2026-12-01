"""Bind the original epoch 146 exit and committed archive to the cadence."""
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import stage_finalizing146 as stage
from finalizing146 import GUARD, INVOCATION, ROOT, UNIT, archive_evidence


def record():
    rev = stage.revision()
    path = Path(__file__).resolve()
    repo = stage.SCRIPTS.parent
    stage.need(stage.git(repo, "show", rev + ":" + str(path.relative_to(repo))) == path.read_bytes(),
               "unpublished terminal collector")
    with stage.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        core = runpy.run_path(str(stage.PHYSICAL_TARGET / "successor_price.py"))
        fleet, fleet_ref = core["current_fleet"]()
        row = fleet["current_full146"]
        terminal = ROOT / "FULL146_STATUS_TERMINAL.json"
        if terminal.exists():
            result = stage.reference(terminal)
            stage.need(stage.read(result)["enrollment"] == row["enrollment"], "different recorded terminal")
            return result
        for unit in (UNIT, GUARD+".timer", GUARD+".service"):
            core["inactive"](unit)
            stage.need(not Path("/sys/fs/cgroup/system.slice", unit, "cgroup.procs").exists(),
                       "epoch 146's exact owner hasn't drained")
        archive = archive_evidence(core, row, committed=True)
        event, = [json.loads(line) for line in core["cmd"](
            "/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0", "UNIT="+UNIT,
            "INVOCATION_ID="+INVOCATION, "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448", timeout=30,
        ).splitlines()]
        stage.need(event["_BOOT_ID"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
                   and event["MESSAGE"] == UNIT + ": Deactivated successfully.", "different original PID 1 exit")
        status_ref = fleet["complete_active_status_receipts"]["146"]
        status = stage.read(status_ref)
        estimate = status["delivery_forecast"]["total_millis"]
        stage.need(status["authenticated_readback"] and status["epoch"] == 146
                   and status["full146_enrollment"] == row["enrollment"] and type(estimate) is int and estimate > 0,
                   "unauthenticated or unrelated epoch 146 delivery estimate")
        return stage.save(terminal, dict(
            schema="horizon-epoch146-full-status-terminal-v1", enrollment=row["enrollment"], archive=archive,
            disposition="local-complete", pid1_terminal_event=event, resource_credit_bytes=0,
            archive_publication_authorized=False, active_repair_owner="/root", source_revision=rev,
            forecast_sampled_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            remaining_to_sidecar_millis=estimate, forecast_source=status_ref, fleet=fleet_ref,
        ))


if __name__ == "__main__":
    stage.need(os.geteuid() == 0 and __debug__, "use the terminal evidence owner")
    os.umask(0o077)
    print(json.dumps(record(), sort_keys=True), flush=True)
