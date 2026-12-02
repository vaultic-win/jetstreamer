"""Bind the second invocation to the original unarmed exit and qualified retry namespace."""
import os
from pathlib import Path
import stat

from evidence import bound, checked, need
import hourly170_from_73868047_contract as original

ROOT, UNIT = original.ROOT, original.UNIT
CONTROL = ROOT / "retry-v1"
FAILURE_IID = "a0fffb4f13004d47bb7afdd5bab8e0c3"
FAILURE = dict(path=str(ROOT / f"ROOT_UNARMED_DRAIN_{FAILURE_IID}.json"),
               sha256="a711b43c477d816874bf13f2ad46615bd579a8f534d8a5cf8e427644c656f919")
INTERFACE = dict(path=str(CONTROL / "RETRY_WRITER_INTERFACE.json"),
                 sha256="3de2848a41a72a5f130795cbd77561bec3561bee3847a7cd4103d7c244913de7")
READY_KEY = "hourly170_from_73868047_retry_interface"
checkpoint, stopped_owner = original.checkpoint, original.stopped_owner


def require_failed(row):
    drain = checked(FAILURE)
    producer, guard, timer = drain["units"]
    actor = checked(drain["owner"])
    terminal = drain["native_terminal"]
    prior = original.interface()
    need(drain["schema"] == "horizon-170-unarmed-native-drain-v1"
         and drain["scope"] == actor["interface"] == original.INTERFACE
         and drain["owner"]["path"] == prior["actor_path"] and drain["log"]["path"] == prior["log"]
         and drain["native_cgroups_drained"] and drain["guard_never_armed"] and drain["permit_absent"]
         and drain["resource_credit_bytes"] == 0
         and terminal["UNIT"] == producer["Id"] == actor["unit"] == UNIT
         and terminal["INVOCATION_ID"] == producer["InvocationID"] == actor["producer_invocation_id"] == FAILURE_IID
         and (terminal["_PID"], terminal["_UID"], terminal["EXIT_CODE"], terminal["EXIT_STATUS"]) == ("1","0","exited","1")
         and terminal["MESSAGE_ID"] == "98e322203f7a4ed290d09fe03c09fe15"
         and terminal["_BOOT_ID"] == actor["boot_id"].replace("-", "")
         and producer["ActiveState"] == "failed" and producer["Result"] == "exit-code"
         and producer["ExecMainPID"] == str(actor["producer_pid"]) and producer["ExecMainStatus"] == "1"
         and not producer["ControlGroup"] and producer["MainPID"] == producer["ControlPID"] == "0"
         and guard["Id"] == prior["expected_guard_unit"] and timer["Id"] == prior["expected_guard_timer"]
         and guard["ActiveState"] == timer["ActiveState"] == "inactive"
         and not guard["ControlGroup"] and not guard["InvocationID"] and not timer["InvocationID"],
         "different original unarmed epoch 170 drain")
    need(row and row["epoch"] == 170 and row["phase"] == "terminal" and row["unit"]["Id"] == UNIT
         and row["interface"] == original.INTERFACE and row["actor_ref"] == drain["owner"]
         and row["actor"] == actor and row["native_terminal"] == terminal
         and row["release"] is row["observer_config"] is None and row["closed_comparison"] == prior["retained_comparison"]
         and not any(row[key] for key in ("archive_publication_authorized", "canonical_replay_claimed",
                                         "transaction_replay_claimed", "resource_credit_bytes")),
         "accepted fleet lost the exact unarmed epoch 170 terminal")
    return row


def interface():
    prior = original.interface()
    retry = checked(INTERFACE)
    report = checked(retry["namespace"])
    old = checked(prior["namespace"])
    namespace = report["report"]
    service = CONTROL / "service-v1" / UNIT
    seal = checked(report["service_seal"])
    barrier = CONTROL / "barrier"
    log = Path(prior["run"]) / "producer-attempt2.log"
    measured = log.lstat()
    barrier_stat = barrier.lstat()
    alias = "/run/horizon-170-from-73868047-v1/barrier"
    bindings = old["report"]["readonly_bindings"]
    need(retry["namespace"]["path"] == str(CONTROL / "NAMESPACE.json")
         and retry["retry_service"] == report["service"] == bound(service)
         and seal["destination"] == str(service.parent)
         and [(m["name"],m["sha256"]) for m in seal["members"]] == [(UNIT, report["service"]["sha256"])]
         and report["schema"] == "horizon-170-same-unit-retry-namespace-v1" and report["prior_drain"] == FAILURE
         and report["predecessor_namespace"] == prior["namespace"] and report["parser_preflight"] == prior["source_preflight"]
         and report["source"] == prior["source_packet"] and report["seal"] == prior["guard_seal"]
         and report["no_host_scratch_payload"] and namespace["private_mounts"]
         and not namespace["gate_started"] and not namespace["worker_started"]
         and namespace["scratch"]["bytes"] == 40 << 30 and namespace["scratch"]["path"] == str(log.parent/"scratch")
         and namespace["limits"] == {"memory.max":str(56<<30), "memory.high":str(52<<30),
                                     "memory.swap.max":"0", "cpu.max":"600000 100000"}
         and barrier.resolve(strict=True) == barrier and stat.S_ISDIR(barrier_stat.st_mode)
         and (barrier_stat.st_uid,barrier_stat.st_gid,stat.S_IMODE(barrier_stat.st_mode)) == (0,0,0o755)
         and [barrier_stat.st_dev,barrier_stat.st_ino] != bindings[alias]
         and namespace["readonly_bindings"] == (bindings | {alias:[barrier_stat.st_dev,barrier_stat.st_ino]})
         and log.resolve(strict=True) == log and stat.S_ISREG(measured.st_mode) and measured.st_nlink == 1
         and namespace["append_log"][:6] == [measured.st_dev,measured.st_ino,measured.st_mode,measured.st_uid,measured.st_gid,0],
         "different retry service, append log, bind projection or resource limits")
    evidence = {key: str(CONTROL / Path(prior[key]).relative_to(ROOT))
                for key in ("actor_path", "release_path", "plan_path", "enrollment_path", "barrier")}
    expected = dict(prior)
    expected.update(evidence, namespace=retry["namespace"], profile=dict(prior["profile"], namespace=retry["namespace"]),
                    log=str(log), retry_service=report["service"], previous_interface_for_retry=original.INTERFACE,
                    unreleased_failed_attempt=FAILURE)
    need(retry == expected and all(not os.path.lexists(prior[key]) for key in
                                   ("release_path", "plan_path", "enrollment_path", "barrier")),
         "retry changed the sealed checkpoint or original no-permit evidence")
    return retry
