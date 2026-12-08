"""Qualify the exact inputs for epoch 230's next private strict comparison."""

import json
import os
from pathlib import Path
import runpy
import sys

from hashlib import file_digest

BASE = Path("/var/lib/jetstreamer")
PREVIOUS = BASE / "horizon230-99625903-retained-runtime-v1"
ACCEPTED = BASE / "horizon230-99625903-retained-overlap-prospect-v1/comparison-v2"
RUNTIME = BASE / "horizon230-99633916-disk-production-v1"
VERIFICATION = BASE / "horizon230-99633916-private-verification-v1"
STATE = BASE / "horizon230-99633916-retained-overlap-v1"
COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch.py"
COMMON_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
PLAN = {
    "path": str(BASE / "horizon230-99633916-post-exit-verification-preparation-v1/verify-segment-plan.json"),
    "sha256": "cc3d0f2f5be8b8e3fe922d955721bca31487eaeb2cf8a02b162cc99d8d1eeadd",
}
SOURCE_LAUNCH = {
    "path": str(RUNTIME / "cadence-registration.json"),
    "sha256": "642051033ea49a5208795f861068699183b95487a465d4b6c5a37528d854e7ca",
}
PRIOR_COMPARISON = {
    "path": str(ACCEPTED / "verified-drain.json"),
    "sha256": "1e1cff2190c0b2bfe0975948f2269c01fa12af2b83197f01516e64b4e674858f",
}
PRIOR_TERMINAL = {
    "path": str(PREVIOUS / "terminal.json"),
    "sha256": "dbc76230f7998c8e1a6affada072b8239c02d0d71a5800e4d7931490f0f5e424",
}
PRIOR_POH = {
    "path": str(PREVIOUS / "verification-run-v1/verified-drain.json"),
    "sha256": "c6ad2813355a7fac28411399fc227ed431d0aa43a9c8cc63b6eb0b05535bd363",
}
INVOCATION = "3774ef6c9dec4343a37029ac01e29af4"
PRODUCER = "horizon-qualify-230-retained-99633916-disk-v1.service"
VERIFIER = "qa-foundation-230-99633916-private-verification-v1.service"
COMPARATOR = "qa-foundation-230-99633916-private-overlap-v1.service"
COMMAND = "compare-hourly230-99633916-retained-overlap"
FIRST, SEAM, LAST = 99_603_084, 99_625_903, 99_633_916
FIELDS = {
    "slot": "slot", "bank_hash": "bank_hash", "accounts_hash": "accounts_hash",
    "last_blockhash": "last_blockhash", "capitalization": "capitalization",
    "transactions": "transaction_count", "tick_height": "tick_height", "complete": "slot_complete",
    "writes": "write_count", "next_write_version": "next_write_version",
}


def checkpoint_message(summary):
    values = {key: summary[field] for key, field in FIELDS.items()}
    values["complete"] = str(values["complete"]).lower()
    return "historical checkpoint " + " ".join(f"{key}={value}" for key, value in values.items())


def validate_event(row, launch, seam, boot):
    prefix, body = row["MESSAGE"].split("] ", 1)
    assert prefix.endswith(" INFO  jetstreamer_node::historical_replay")
    assert body == checkpoint_message(seam)
    assert row["_SYSTEMD_INVOCATION_ID"] == launch["invocation_id"] == INVOCATION
    assert row["_SYSTEMD_UNIT"] == launch["unit"] == PRODUCER
    assert row["_SYSTEMD_CGROUP"] == f"/system.slice/{PRODUCER}"
    assert row["_UID"] == "1000" and row["_PID"] == str(launch["main_pid"])
    assert row["_EXE"] == launch["node_path"] and row["_BOOT_ID"] == boot
    assert row["__CURSOR"]
    return {key: row[key] for key in (
        "MESSAGE", "_SYSTEMD_INVOCATION_ID", "_SYSTEMD_UNIT", "_SYSTEMD_CGROUP",
        "_UID", "_PID", "_EXE", "_BOOT_ID", "__CURSOR", "__REALTIME_TIMESTAMP",
    )}


def helpers():
    with COMMON.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def member(helper, row, field, path):
    link = row[field]
    assert link["path"] == str(path)
    return helper["bound"](link)


def prepared_seed(helper):
    bound, ident = helper["bound"], helper["ident"]
    plan = bound(PLAN)
    started = bound(SOURCE_LAUNCH)
    assert started["invocation_id"] == INVOCATION and started["unit"] == PRODUCER
    assert plan["producer"] == SOURCE_LAUNCH and plan["predecessor_verified"] == PRIOR_POH
    assert plan["schema"] == "foundation-epoch230-99633916-post-exit-poh-plan-v1"
    assert (plan["first_slot"], plan["last_slot"], plan["positions"], plan["blocks"]) == (
        FIRST, LAST, LAST - FIRST + 1, 28_800,
    )
    accepted = bound(PRIOR_COMPARISON)
    result = member(helper, accepted, "completion", ACCEPTED / "completion.json")
    previous = bound(PRIOR_TERMINAL)
    verified = bound(PRIOR_POH)
    old_poh = member(helper, verified, "completion", PREVIOUS / "verification-run-v1/completion.json")
    assert accepted["pid1_success_cursor"] and result["successor"] == PRIOR_TERMINAL
    assert result["successor_verification"] == verified["completion"] and old_poh["terminal"] == PRIOR_TERMINAL
    assert old_poh["full_poh_verified"] is old_poh["verified"] is True
    assert (old_poh["positions"], old_poh["blocks"]) == (SEAM - FIRST + 1, 21_200)
    raw = previous["private_output"]
    assert raw["archive"] == plan["predecessor"] == old_poh["archive"]
    for asset in (raw["archive"], raw["manifest"]):
        path = Path(asset["path"])
        assert path.resolve() == path and ident(path.lstat()) == asset["identity"]
    assert all(row["publication_authorized"] is False for row in (plan, accepted, result, verified, old_poh))
    seam = raw["terminal_checkpoint"]
    assert seam["slot"] == SEAM and seam["slot_complete"] is True
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    fingerprints = {}
    for label, checkpoint in (("bootstrap", raw["bootstrap_checkpoint"]), ("seam", seam)):
        rows = helper["run"](
            "journalctl", "-b", "--no-pager", "-o", "json",
            f"_SYSTEMD_INVOCATION_ID={INVOCATION}", f"--grep=historical checkpoint slot={checkpoint['slot']} ",
        )
        [row] = [json.loads(line) for line in rows.splitlines()]
        fingerprints[label] = validate_event(row, started, checkpoint, boot)
    return plan, started, seam, fingerprints


def qualify(helper):
    plan, _, _, events = prepared_seed(helper)
    return {
        "schema": "foundation-epoch230-99633916-private-overlap-preparation-v1",
        "epoch": 230, "producer": SOURCE_LAUNCH, "poh_plan": PLAN, "previous_comparison": PRIOR_COMPARISON,
        "previous_poh": PRIOR_POH, "previous_archive": plan["predecessor"], "candidate_archive": plan["archive"],
        "bootstrap_event": events["bootstrap"], "seam_event": events["seam"], "overlap_first": FIRST, "overlap_last": SEAM,
        "positions": SEAM - FIRST + 1, "blocks": 21_200,
        "comparison_command": COMMAND, "proposed_unit": COMPARATOR, "outcome_dir": str(STATE),
        "proposed_cpus": [26, 27], "physical_cpu_threads": [26, 27, 90, 91],
        "proposed_ram_bytes": 16 << 30, "proposed_evidence_bytes": 64 << 20,
        "proposed_runtime_seconds": 3300, "archive_copy_bytes": 0,
        "receipt_trigger": str(VERIFICATION / "verified-drain.json"),
        "requires_standing_native_owner": True,
        "read_only_local_inputs": True, "publication_authorized": False,
    }


def verified_inputs(helper):
    plan, started, seam, events = prepared_seed(helper)
    event = events["seam"]
    ref, bound = helper["reference"], helper["bound"]
    path = VERIFICATION / "verified-drain.json"
    if not path.is_file():
        return {"state": "waiting", "receipt": str(path), "publication_authorized": False}
    drain_ref = ref(path)
    drain = bound(drain_ref)
    terminal_ref = drain["producer_terminal"]
    terminal = bound(terminal_ref)
    verification = runpy.run_path(str(Path(__file__).with_name("epoch230_99633916_verify.py")))
    verification["selected_terminal"](helper, terminal_ref, terminal, plan)
    result = member(helper, drain, "completion", VERIFICATION / "completion.json")
    launch = member(helper, drain, "launch", VERIFICATION / "launch.json")
    assert terminal["invocation_id"] == result["producer_invocation"] == INVOCATION
    assert terminal["launch"] == SOURCE_LAUNCH and terminal["state"] == "checkpoint-verified"
    assert terminal["producer_drained"] is terminal["guard_drained"] is True
    assert result["preparation"] == PLAN and result["terminal"] == drain["producer_terminal"]
    assert result["launch"] == drain["launch"] and launch["owner"]["Id"] == VERIFIER
    iid = launch["owner"]["InvocationID"]
    assert iid == result["verifier_invocation"]
    assert helper["clean_success"](VERIFIER, iid, terminal["boot_id"]) == drain["pid1_success_cursor"]
    assert drain["full_poh_verified"] is result["full_poh_verified"] is result["verified"] is True
    assert (result["positions"], result["blocks"]) == (plan["positions"], plan["blocks"])
    assert all(row["publication_authorized"] is False for row in (terminal, result, launch, drain))
    private = terminal["private_output"]
    assert result["archive"] == private["archive"] and result["manifest"] == private["manifest"]
    assert result["archive"]["path"] == plan["archive"]
    [matched] = [item for item in private["native_events"] if item.get("__CURSOR") == event["__CURSOR"]]
    assert validate_event(matched, started, seam, terminal["boot_id"]) == event
    for item in (result["archive"], result["manifest"]):
        path = Path(item["path"])
        assert path.resolve() == path and helper["ident"](path.lstat()) == item["identity"]
    return {
        "schema": "foundation-epoch230-99633916-private-overlap-input-v1",
        "epoch": 230, "verified_drain": drain_ref, "terminal": drain["producer_terminal"],
        "previous_comparison": PRIOR_COMPARISON, "previous_poh": PRIOR_POH,
        "previous_archive": plan["predecessor"], "candidate_archive": result["archive"],
        "candidate_manifest": result["manifest"], "seam_event": event,
        "command_args": [COMMAND, drain_ref["sha256"]], "archive_copy_bytes": 0,
        "publication_authorized": False,
    }


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__ and sys.argv[1:] in (["qualify"], ["prepare"])
    result = qualify(helpers()) if sys.argv[1] == "qualify" else verified_inputs(helpers())
    print(json.dumps(result, sort_keys=True))
