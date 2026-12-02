"""Register current-reader uploaders in the existing Foundation cadence."""

from pathlib import Path

from ordinary249.delivery248 import V, bound, props, ref
import publication_handoff
import seven_status


STATE = V / "horizon261-current-reader-delivery-v1"
PREPARATION = V / "horizon261-current-reader-preparation-v1"
RELEASE = V / "horizon261-delivery-fleet-v1"
UNIT = "horizon-upload-261-current-reader-v1.service"
STATE226 = Path("/home/sol/.jetstreamer-private/horizon226-publication-v1")
RELEASE226 = Path("/home/sol/.jetstreamer-private/horizon226-delivery-fleet-v4")
UNIT226 = "horizon-upload-226-current-reader-v1.service"
STAGED_STATE226 = Path("/home/sol/.jetstreamer-private/horizon226-publication-staged-v1")
STAGED_RELEASE226 = Path("/home/sol/.jetstreamer-private/horizon226-staged-delivery-fleet-v1")
STAGED_UNIT226 = "horizon-upload-226-staged-current-reader-v1.service"
STATE258 = V / "horizon258-current-reader-delivery-v1"
UNIT258 = "horizon-upload-258-current-reader-v1.service"
RETRY258 = V / "horizon258-current-reader-delivery-v2"
RETRY_UNIT258 = "horizon-upload-258-current-reader-v2.service"
RETRY_PLAN258 = {
    "path": str(V / "horizon258-reader-manifest-equivalence-30748f809-v1/reader-plan.json"),
    "sha256": "22dd69e9c136e95ef76ac45b2a2806c33adad4e1238b7e4eb6895a2d31e1cbdd",
}
RECOVERY258 = V / "horizon258-current-reader-delivery-v3"
RECOVERY_UNIT258 = "horizon-upload-258-current-reader-v3.service"
RECOVERY_RELEASE258 = V / "horizon258-recovery-cadence-v1"
RECOVERY_HANDOFF_SHA258 = "f015e33db2ad06cf57bb17e452747c75fed10115ea8bbf523f82d2342869ca2d"
RECOVERY_PLAN_SHA258 = "6ddc53595219a8ccc3d9b965eae60085e5ecff173d27ed9ee7002d4ea7536486"
PLAN258 = {
    "path": str(V / "horizon258-263-cohort-terminal-v1/epoch-258/reader-plan.json"),
    "sha256": "1c95b5070cf1c603681db1572870c51bdc572ab6f5d9f7bfc622aca26d1d9a8c",
}
STATE260 = V / "horizon260-current-reader-delivery-v1"
RELEASE260 = Path("/home/sol/.jetstreamer-private/horizon260-delivery-fleet-v1")
UNIT260 = "horizon-upload-260-current-reader-v1.service"
PLAN260 = {
    "path": str(V / "horizon260-current-reader-preparation-v1/epoch-260-plan.json"),
    "sha256": "63332b9f4dede410d96cb2ba9f7b20a06771a34f4d42ef5b807c993a878e73e8",
}
STATE262 = V / "horizon262-current-reader-delivery-v1"
RELEASE262 = Path("/home/sol/.jetstreamer-private/horizon262-delivery-fleet-v3")
RETRY262 = V / "horizon262-current-reader-delivery-v2"
UNIT262 = "horizon-upload-262-current-reader-v1.service"
RETRY_UNIT262 = "horizon-upload-262-current-reader-v2.service"
PLAN262 = {
    "path": str(V / "horizon262-current-reader-preparation-v1/epoch-262-plan.json"),
    "sha256": "a8718fb62b04f6d2f13b3bbccfb99be7b48fe607c0d273cb8014fbbdc0ce4efe",
}
PLAN = {
    "path": str(PREPARATION / "epoch-261-plan.json"),
    "sha256": "e0b08c8ffdd57dba7d3e24cb4bb24990aae95d88d9ec2e577a4962899c5736f1",
}


def scope(epoch):
    if epoch == 226:
        if (STAGED_STATE226 / "pipeline-claim.json").is_file():
            return (STAGED_STATE226, STAGED_STATE226, STAGED_UNIT226,
                    ref(STAGED_STATE226 / "reader-plan.json"))
        plan = STATE226 / "reader-plan.json"
        return STATE226, STATE226, UNIT226, ref(plan) if plan.is_file() else None
    if epoch == 261:
        return STATE, PREPARATION, UNIT, PLAN
    if epoch == 258:
        if (RECOVERY258 / "pipeline-claim.json").is_file():
            return (RECOVERY258, RECOVERY258, RECOVERY_UNIT258,
                    {"path": str(RECOVERY258 / "reader-plan.json"), "sha256": RECOVERY_PLAN_SHA258})
        if (RETRY258 / "pipeline-claim.json").is_file():
            return RETRY258, RETRY258, RETRY_UNIT258, RETRY_PLAN258
        return STATE258, STATE258, UNIT258, PLAN258
    if epoch == 260:
        return STATE260, STATE260, UNIT260, PLAN260
    if epoch == 262:
        if (RETRY262 / "pipeline-claim.json").is_file():
            return RETRY262, RETRY262, RETRY_UNIT262, PLAN262
        return STATE262, STATE262, UNIT262, PLAN262
    assert epoch == 252
    return (V / "horizon252-current-reader-delivery-v1",
            V / "horizon252-current-reader-preparation-v2",
            "horizon-upload-252-current-reader-v1.service",
            {"path": str(V / "horizon252-current-reader-plan-v2/epoch-252-plan.json"),
             "sha256": "b272a3372d3e6b0fd5239b50ec3eb9c4ed4b8617db8952238488b62ed456aa77"})


def registered(epoch=261):
    state, _, unit, reader = scope(epoch)
    path = state / "pipeline-claim.json"
    if not path.is_file():
        return None
    reference = ref(path)
    claim = bound(reference)
    assert (claim["epoch"], claim["phase"], claim["unit"]) == (epoch, "upload-readback", unit)
    booking_ref, launch_ref = claim["evidence"]
    assert booking_ref == ref(state / "booking.json") and launch_ref == ref(state / "launch.json")
    booking, launch = bound(booking_ref), bound(launch_ref)
    if epoch == 226:
        assert reader is not None
        handoff_ref = booking["handoff"]
        assert handoff_ref == ref(state / "handoff.json")
        handoff = bound(handoff_ref)
        if unit == STAGED_UNIT226:
            assert handoff["schema"] == "foundation-epoch226-staged-publication-input-v1"
            assert handoff["predecessor"]["claim"] == ref(STATE226 / "pipeline-claim.json")
            entry, = booking["authenticated_staged_archive"]["entries"]
            identity = handoff["predecessor"]["remote_archive_identity"]
            assert all(entry[key] == identity[key] for key in (
                "epoch", "state", "archive_etag", "archive_length", "archive_metadata_sha256",
                "sidecar_sha256"))
        else:
            assert handoff["schema"] == "foundation-epoch226-verified-publication-input-v1"
        assert handoff["epoch"] == epoch and handoff["reader_plan"] == reader
        assert handoff["archive_copy_bytes"] == booking["archive_copy_bytes"] == 0
        assert launch["argv"] == handoff["ordinary_upload_argv"]
    if epoch in (260, 262):
        handoff = bound(booking["handoff"])
        assert handoff["schema"] == f"foundation-epoch{epoch}-local-delivery-handoff-v1"
        assert handoff["epoch"] == epoch and handoff["read_plan"] == reader
        assert handoff["terminal"] == bound(booking["closed_producer"])
        assert launch["argv"] == booking["argv"] and booking["staging_copy_required"] is False
        if unit == RETRY_UNIT262:
            repair = bound(booking["prior_failure"])
            failure = bound(repair["intent"])
            assert repair["schema"] == "foundation-epoch262-reader-evidence-repair-v1"
            assert failure["failed_claim"] == ref(STATE262 / "pipeline-claim.json")
            fields = list(failure["failed_terminal"])
            assert props(UNIT262, fields) == failure["failed_terminal"]
    if epoch == 258:
        handoff = bound(booking["handoff"])
        assert handoff["schema"] == "foundation-epoch258-committed-guard-drain-v1"
        assert handoff["epoch"] == epoch and handoff["capacity_released"] is True
        assert handoff["publication_authorized"] is False
        assert handoff["terminal"] == bound(booking["closed_producer"])
        assert launch["argv"] == booking["argv"] and booking["staging_copy_required"] is False
        if unit == RETRY_UNIT258:
            predecessor = bound(booking["prior_publisher_closure"])
            assert predecessor["schema"] == "foundation-epoch258-reader-retry-prior-closure-v1"
            assert predecessor["corrected_reader_plan"] == reader
            assert predecessor["failed_claim"] == ref(STATE258 / "pipeline-claim.json")
            assert predecessor["failed_launch"] == ref(STATE258 / "launch.json")
            fields = list(predecessor["failed_terminal"])
            assert props(UNIT258, fields) == predecessor["failed_terminal"]
        if unit == RECOVERY_UNIT258:
            recovery_ref = ref(RECOVERY258 / "handoff.json")
            assert recovery_ref["sha256"] == RECOVERY_HANDOFF_SHA258
            assert booking["recovery_handoff"] == recovery_ref
            recovery = bound(recovery_ref)
            assert recovery["schema"] == "foundation-epoch258-current-reader-recovery-handoff-v1"
            assert recovery["closed_replay"] == booking["handoff"] and recovery["reader_plan"] == reader
            assert recovery["prior_claim"] == ref(RETRY258 / "pipeline-claim.json")
            assert recovery["prior_launch"] == ref(RETRY258 / "launch.json")
            assert props(RETRY_UNIT258, list(recovery["prior_terminal"])) == recovery["prior_terminal"]
            assert recovery["authenticated_inventory"] == booking["authenticated_inventory"]
            entry, = bound(recovery["authenticated_inventory"])["entries"]
            assert entry["epoch"] == 258 and entry["state"] == "archive-only" and entry["sidecar_sha256"] is None
            assert launch["argv"][-4:] == ["--staged-archive-etag", entry["archive_etag"],
                                           "--staged-archive-bytes", str(entry["archive_length"])]
    assert booking["reader_plan"] == reader and launch["booking"] == booking_ref
    assert launch["owner"]["InvocationID"] == claim["invocation_id"]
    assert launch["owner"]["Id"] == unit and launch["owner"]["ExecStart"] == claim["expected_exec_start"]
    assert launch["process_start_ticks"] > 0
    return reference, claim, launch


def configuration(registration, epoch=261):
    reference, claim, launch = registration
    _, _, unit, _ = scope(epoch)
    current = props(unit, ["ActiveState", "SubState", "InvocationID", "MainPID", "ControlGroup", "Job"])
    if current["ActiveState"] in ("inactive", "failed"):
        assert current["InvocationID"] in ("", claim["invocation_id"])
        assert current["MainPID"] == "0" and not current["ControlGroup"] and not current["Job"]
        return None
    assert (current["ActiveState"], current["SubState"]) == ("active", "running")
    assert current["InvocationID"] == claim["invocation_id"]
    assert current["MainPID"] == launch["owner"]["MainPID"] and int(current["MainPID"]) > 1
    result = dict(invocation_id=current["InvocationID"], pid=int(current["MainPID"]),
                  claim_sha256=reference["sha256"])
    if unit in (RETRY_UNIT258, RECOVERY_UNIT258, RETRY_UNIT262, STAGED_UNIT226):
        result["retry_unit"] = unit
    return result


def owns(row, epoch=261):
    return (row["epoch"] == epoch and row["phase"] == "upload-readback"
            and row["unit"]["Id"] == scope(epoch)[2])


def source_archive(booking, epoch):
    if epoch == 226:
        source = bound(booking["handoff"])["artifact"]["archive"]
        assert source["path"].endswith("/output/epoch-226-worker-transition-v3.jet")
        return source
    source = bound(booking["closed_producer"])["archive"]
    assert source["path"].endswith(f"/output/epoch-{epoch}.jet")
    return source


def refresh(previous, sample, cycle, registration, epoch=261):
    reference, claim, _ = registration
    booking = bound(claim["evidence"][0])
    source = source_archive(booking, epoch)
    length = source["identity"]["length"]
    assert length > 0
    seven_status.refresh(epoch, previous, sample, dict(cycle, roster={epoch: reference}), archive_length=length)


def image(kind, name, epoch=261):
    _, _, unit, reader = scope(epoch)
    if unit == RECOVERY_UNIT258:
        release = bound(ref(RECOVERY_RELEASE258 / "acceptance.json"))
        assert release["schema"] == "foundation-epoch258-recovery-cadence-v1"
        assert release["reader_plan"] == reader and release["unit"] == unit
        assert release["recovery_handoff"]["sha256"] == RECOVERY_HANDOFF_SHA258
        assert release["publication_authorized"] is False
        assert release[kind]["path"] == str(RECOVERY_RELEASE258 / name)
        return publication_handoff.checked_image(release[kind])
    if unit == STAGED_UNIT226:
        release = staged_release226()
        assert release["reader_plan"] == reader
        return publication_handoff.checked_image(release[kind])
    directory = {226: RELEASE226, 252: V / "horizon252-delivery-fleet-v3", 260: RELEASE260,
                 261: RELEASE, 262: RELEASE262}[epoch]
    release = bound(ref(directory / "acceptance.json"))
    assert release["schema"] == f"foundation-epoch{epoch}-delivery-fleet-release-v1"
    if epoch != 226:
        assert release["reader_plan"] == reader
    assert release[kind]["path"] == str(directory / name)
    return publication_handoff.checked_image(release[kind])


def staged_release226():
    release = bound(ref(STAGED_RELEASE226 / "acceptance.json"))
    assert release["schema"] == "foundation-epoch226-staged-delivery-fleet-release-v1"
    assert release["epoch"] == 226 and release["unit"] == STAGED_UNIT226
    assert release["publication_authorized"] is False
    return release


def register_fleet(plan, registration, active, add, epoch=261):
    reference, claim, _ = registration
    _, _, unit, _ = scope(epoch)
    prior = [row for row in plan["pipeline_claims"] if row["unit"] == unit]
    if prior:
        assert prior == [claim] and plan["tracked_units"].count(unit) == 1
    else:
        assert unit not in plan["tracked_units"]
        plan["tracked_units"].append(unit)
        plan["pipeline_claims"].append(claim)
    gate = plan["gates"][str(epoch)]
    add(gate, reference, *claim["evidence"])
    if active:
        gate.update(state="post-replay-pipeline",
                    next_action=f"Complete epoch {epoch} archive verification and authenticated R2 delivery.")


def collect(registration, statuses, record, epoch=261):
    reference, claim, _ = registration
    state, preparation, _, reader = scope(epoch)
    directory = state / "publication"
    marker = directory / "completion.json"
    if marker.is_file():
        completion = bound(ref(marker))
        assert completion["claim"] == reference
        assert bound(completion["deletion"])["authenticated_status_absent_after"]
        return ref(marker)
    archive = preparation / f"receipts/epoch-{epoch}.r2.json"
    if not archive.is_file() or publication_handoff.drained(claim) is None:
        return None
    archive_ref = ref(archive)
    receipt = bound(archive_ref)
    booking = bound(claim["evidence"][0])
    source = source_archive(booking, epoch)
    assert (receipt["epoch"], receipt["archive_key"], receipt["checksum_key"]) == (
        epoch, f"epoch-{epoch}.jet", f"epoch-{epoch}.jet.sha256")
    assert receipt["archive_length"] == source["identity"]["length"]
    assert receipt["archive_sha256"] == source["sha256"] and receipt["remote_sha256_readback"]
    playback = bound(receipt["current_reader_playback"])
    assert playback["reader_plan"] == reader and playback["epoch"] == epoch
    assert playback["local_playback"] and playback["remote_playback"]
    prior_owner = None
    if epoch == 252:
        producer = bound(booking["closed_producer"])
        assert producer["epoch"] == epoch and producer["state"] == "local-cohort-committed"
        prior_owner = dict(unit=producer["unit"], invocation_id=producer["invocation_id"])
    if epoch in (258, 260, 262):
        producer = bound(booking["closed_producer"])
        status_owner = bound(bound(statuses[epoch])["intent"])["owner"]
        if status_owner.get("claim") is None:
            assert producer["epoch"] == epoch and producer["state"] == "local-cohort-committed"
            assert (status_owner["Id"], status_owner["InvocationID"]) == (
                producer["unit"], producer["invocation_id"])
            prior_owner = status_owner
    spec = dict(bucket=receipt["bucket"], archive_directory=str(Path(source["path"]).parent),
                receipt_directory=str(archive.parent))
    terminal = publication_handoff.terminal_evidence(claim)
    directory.mkdir(mode=0o700, exist_ok=True)
    intent_path = directory / "handoff-intent.json"
    if not intent_path.is_file():
        record(intent_path, dict(claim=reference, archive=archive_ref, terminal=terminal, status=statuses[epoch]))
    intent = bound(ref(intent_path))
    assert (intent["claim"], intent["archive"], intent["terminal"]) == (reference, archive_ref, terminal)
    args = (epoch, reference, spec, {"archive": archive_ref}, intent["status"], directory, record)
    deletion = publication_handoff.status_cleanup(
        *args, prior_owner=prior_owner) if prior_owner else publication_handoff.status_cleanup(*args)
    return record(marker, dict(claim=reference, archive=archive_ref,
        playback=receipt["current_reader_playback"], deletion=deletion,
        ready=True, local_retirement_authorized=False, capacity_released=False))
