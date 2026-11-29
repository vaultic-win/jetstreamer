"""Bind a second 73,794,079 attempt to its unchanged Bank and the failed held gate."""
import os
from pathlib import Path
import stat

from evidence import bound, checked, need
import hourly170_from_73794079_contract as original

ROOT, UNIT = original.ROOT, original.UNIT
CONTROL = ROOT / "retry-v2"
FAILURE_IID = "6210c3443cf94245890e1dbb3ee7f61f"
FAILURE = dict(path=str(ROOT/f"ROOT_UNRELEASED_DRAIN_{FAILURE_IID}.json"),
               sha256="7ab345e7f12cd53c2d830db5170c26cb3e6f18e632b359c8e52c5b27ef833674")
INTERFACE = None
READY_KEY = "hourly170_from_73794079_retry_interface"
checkpoint = original.checkpoint
stopped_owner = original.stopped_owner


def failed_attempt():
    drain = checked(FAILURE)
    producer, guard, timer = drain["units"]
    actor = checked(drain["owner"])
    terminal, = [event for event in drain["pid1"]
                 if event["MESSAGE_ID"] == "98e322203f7a4ed290d09fe03c09fe15"]
    need(drain["schema"] == "horizon-170-prepermit-native-drain-v1"
         and drain["permit_absent"] and drain["native_cgroups_drained"]
         and drain["timer_stopped_after_exit"] and drain["resource_credit_bytes"] == 0
         and producer["Id"] == terminal["UNIT"] == actor["unit"] == UNIT
         and producer["InvocationID"] == terminal["INVOCATION_ID"] == actor["producer_invocation_id"] == FAILURE_IID
         and actor["interface"] == original.INTERFACE
         and producer["ActiveState"] == "failed" and producer["Result"] == "exit-code"
         and not producer["ControlGroup"] and producer["MainPID"] == producer["ControlPID"] == "0"
         and guard["ActiveState"] == timer["ActiveState"] == "inactive"
         and terminal["_PID"] == "1" and terminal["_UID"] == "0"
         and terminal["_BOOT_ID"] == actor["boot_id"].replace("-", "")
         and terminal["EXIT_CODE"] == "exited" and terminal["EXIT_STATUS"] == "1",
         "different epoch 170 held gate drain")
    return drain["owner"], actor, terminal


def require_failed(row):
    actor_ref, actor, terminal = failed_attempt()
    scope = original.interface()
    need(row and row["phase"] == "terminal" and row["interface"] == original.INTERFACE
         and row["actor_ref"] == actor_ref and row["actor"] == actor
         and row["native_terminal"] == terminal and row["unit"]["Id"] == UNIT
         and row["release"] is row["observer_config"] is None
         and row["closed_comparison"] == scope["retained_comparison"]
         and not any(row[key] for key in ("archive_publication_authorized", "canonical_replay_claimed",
                                         "transaction_replay_claimed", "resource_credit_bytes")),
         "retry lost the original accepted no-permit terminal")
    return row


def interface():
    scope, prior = checked(INTERFACE), original.interface()
    report = checked(scope["namespace"])
    namespace = report["report"]
    original_report = checked(prior["namespace"])
    service = Path(scope["retry_service"]["path"])
    old_service = Path(original_report["service"]["path"])
    barrier = CONTROL/"barrier"
    need(INTERFACE["path"] == str(CONTROL/"RETRY_WRITER_INTERFACE.json")
         and service == CONTROL/UNIT and bound(service) == scope["retry_service"]
         and bound(old_service) == original_report["service"]
         and scope["namespace"]["path"] == str(CONTROL/"NAMESPACE.json")
         and scope["retry_service"] == report["service"]
         and report["schema"] == "horizon-170-same-unit-retry-namespace-v1"
         and report["prior_drain"] == FAILURE and report["predecessor_namespace"] == prior["namespace"]
         and report["seal"] == prior["guard_seal"] and report["source"] == prior["source_packet"]
         and report["parser_preflight"] == prior["source_preflight"] and report["no_host_scratch_payload"]
         and namespace["private_mounts"] and namespace["scratch"]["bytes"] == 40 << 30
         and namespace["scratch"]["path"] == str(Path(prior["run"])/"scratch")
         and namespace["gate_started"] is namespace["worker_started"] is False,
         "different workerless epoch 170 retry namespace")
    bindings = original_report["report"]["readonly_bindings"]
    retry_bindings = namespace["readonly_bindings"]
    alias = "/run/horizon-170-from-73794079-v1/barrier"
    info = barrier.lstat()
    need(barrier.resolve(strict=True) == barrier and stat.S_ISDIR(info.st_mode)
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, 0, 0o755)
         and retry_bindings == dict(bindings, **{alias: [info.st_dev, info.st_ino]})
         and retry_bindings[alias] != bindings[alias], "retry barrier or inherited bind changed")
    log = Path(prior["run"])/"producer-attempt2.log"
    st = log.lstat()
    need(log.resolve(strict=True) == log and stat.S_ISREG(st.st_mode) and st.st_nlink == 1
         and namespace["append_log"][:5] == [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid]
         and namespace["append_log"][5] == 0, "retry append log changed")
    old_barrier, old_log = str(Path(prior["barrier"]).parent), prior["log"]
    expected_service = old_service.read_text().replace(
        f"BindReadOnlyPaths={old_barrier}:{alias}", f"BindReadOnlyPaths={barrier}:{alias}").replace(
        f"StandardOutput=append:{old_log}", f"StandardOutput=append:{log}")
    need(service.read_text() == expected_service, "retry changed more than the barrier and append log")
    expected = dict(prior, previous_interface_for_retry=original.INTERFACE, unreleased_failed_attempt=FAILURE,
                    actor_path=str(CONTROL/"SUCCESSOR_ACTOR.json"), plan_path=str(CONTROL/"ACTUAL_GUARD_PLAN.json"),
                    release_path=str(CONTROL/"SUCCESSOR_RELEASE.json"), enrollment_path=str(CONTROL/"WRITER_ENROLLMENT.json"),
                    barrier=str(barrier/"allow"), log=str(log), namespace=scope["namespace"],
                    profile=dict(prior["profile"], namespace=scope["namespace"]), retry_service=scope["retry_service"])
    need(scope == expected and not os.path.lexists(prior["barrier"]) and not os.path.lexists(prior["release_path"]),
         "retry changed the Bank, original no-permit receipt or resource profile")
    return scope
