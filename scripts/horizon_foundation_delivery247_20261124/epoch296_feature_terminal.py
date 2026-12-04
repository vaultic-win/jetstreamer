"""Record the exact epoch 296 feature-account replay result and drain its guard."""

from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
from ordinary249.delivery248 import bound, funds, props, ref


CADENCE_LOCK = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock")


@dataclass(frozen=True)
class Scope:
    state: Path
    unit: str
    guard: str
    kind: str
    end_slot: int
    accounts_hash: str
    failure_slot: int | None

    @property
    def timer(self):
        return self.guard.removesuffix(".service") + ".timer"


FEATURE = Scope(
    Path("/var/lib/jetstreamer/horizon296-feature-account-v4"),
    "horizon-qualify-296-feature-account-v4.service",
    "horizon-296-feature-account-protective-v4.service",
    "epoch296-private-feature-account-qualification",
    127_961_108, "CqDfbHBybf1epq7CP5D8nJ5625guBkndaUJLmoMXJhkt", 127_955_673,
)
CODEC_WINDOW = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128109410-v1"),
    "horizon-qualify-296-codec-window-128109410-v1.service",
    "horizon-296-codec-window-128109410-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_109_410, "H2xdbNRoewUCzgHoaFFeR8QauBAJBz3XHYT9b3Uhq2zu", 128_108_698,
)
ADJACENT = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128115710-v1"),
    "horizon-qualify-296-codec-window-128115710-v1.service",
    "horizon-296-codec-window-128115710-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_115_710, "A137L7zVS67sEdEWiFQEwp3ULGxBczeVB8zGtgqBCudu", None,
)
NEXT_ADJACENT = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128122396-v1"),
    "horizon-qualify-296-codec-window-128122396-v1.service",
    "horizon-296-codec-window-128122396-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_122_396, "BkWude5vAcBSAphqCizg3Ucyc5xL1TNRBLuQEi8TvzHQ", None,
)
ADJACENT_128129775 = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128129775-v1"),
    "horizon-qualify-296-codec-window-128129775-v1.service",
    "horizon-296-codec-window-128129775-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_129_775, "Ff8qG3qArq7kFKR5J21bgNr96BdJ9svvcMyFRSvWNRsd", None,
)
ADJACENT_128136138 = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128136138-v1"),
    "horizon-qualify-296-codec-window-128136138-v1.service",
    "horizon-296-codec-window-128136138-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_136_138, "BHGzgGgVgGuwsnUE4MncALHvPkz7qQis9uHb8QQVibAs", None,
)

ADJACENT_128143444 = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128143444-v1"),
    "horizon-qualify-296-codec-window-128143444-v1.service",
    "horizon-296-codec-window-128143444-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_143_444, "AXLsu2ZeS19BTcYnpo6GHmXzJZ56bJtkUgjS46TGgTF5", None,
)

ADJACENT_128157157 = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128157157-v1"),
    "horizon-qualify-296-codec-window-128157157-v1.service",
    "horizon-296-codec-window-128157157-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_157_157, "GqYXkPe1DMx5UZC8YzvqNjC1vEHAW8eUBvfdHqHrHwQp", None,
)

ADJACENT_128164853 = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128164853-v1"),
    "horizon-qualify-296-codec-window-128164853-v1.service",
    "horizon-296-codec-window-128164853-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_164_853, "GqNX2SghpyUFTejiyvHM3AdvbV4hvMFnrNuR9Uir1Yuj", None,
)
ADJACENT_128179866 = Scope(
    Path("/var/lib/jetstreamer/horizon296-codec-window-128179866-v1"),
    "horizon-qualify-296-codec-window-128179866-v1.service",
    "horizon-296-codec-window-128179866-protective-v1.service",
    "epoch296-private-codec-window-qualification",
    128_179_866, "E6Uj3hX2LZHonqAp33VBjoWdLpNnsBcuXmc8LVnTtJSE", None,
)
WORKER_SHA = "f548675bc4d9a35f21c54c6acfeb67f9ea3c5d8cce76cf1b6abb9d6d92357523"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
SERVICE_FIELDS = ["Id", "InvocationID", "ActiveState", "MainPID", "ControlPID", "Job",
                  "ControlGroup", "Result"]


def manager(unit):
    row = props(unit, SERVICE_FIELDS)
    assert row["Id"] == unit
    return row


def drained(row):
    return (row["ActiveState"] in ("inactive", "failed")
            and row["MainPID"] == row["ControlPID"] == "0"
            and not row["Job"] and not row["ControlGroup"]
            and not (Path("/sys/fs/cgroup/system.slice") / row["Id"]).exists())


def journal(*matches):
    fields = ",".join(("_PID", "_UID", "UNIT", "INVOCATION_ID", "MESSAGE_ID", "MESSAGE",
                       "_EXE", "_SYSTEMD_UNIT", "_SYSTEMD_INVOCATION_ID"))
    raw = subprocess.check_output(["journalctl", "-b", "--no-pager", "-o", "json",
                                   f"--output-fields={fields}", *matches], timeout=15)
    return [json.loads(line) for line in raw.splitlines()]


def read_result(scope):
    registration = ref(scope.state / "cadence-registration.json")
    launch = bound(registration)
    profile = bound(launch["profile"])
    token = bound(launch["launch_token"])
    invocation = launch["invocation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", invocation)
    assert (launch["epoch"], launch["unit"], launch["kind"]) == (
        296, scope.unit, scope.kind)
    assert launch["node_path"] == profile["node"]["path"]
    assert launch["worker"] == profile["worker"] and launch["worker"]["sha256"] == WORKER_SHA
    assert (profile["terminal_checkpoint"]["slot"], profile["terminal_checkpoint"]["accounts_hash"]) == (
        scope.end_slot, scope.accounts_hash)
    assert (token["unit"], token["invocation_id"], token["guard_plan"]) == (
        scope.unit, invocation, launch["guard_plan"])
    producer = manager(scope.unit)
    if producer["ActiveState"] == "active":
        assert producer["InvocationID"] == invocation and int(producer["MainPID"]) == launch["main_pid"]
        return {"epoch": 296, "state": "replay-active", "invocation_id": invocation}
    assert drained(producer) and producer["InvocationID"] in ("", invocation)
    assert producer["ActiveState"] == "inactive" and producer["Result"] == "success", producer
    [finish] = journal("_PID=1", "_UID=0", f"UNIT={scope.unit}", f"INVOCATION_ID={invocation}",
                       f"MESSAGE_ID={SUCCESS}")
    events = journal(f"_PID={launch['main_pid']}", f"_SYSTEMD_UNIT={scope.unit}",
                     f"_SYSTEMD_INVOCATION_ID={invocation}", f"_EXE={launch['node_path']}",
                     f"--grep=historical checkpoint slot={scope.end_slot} |verified legacy accounts hash at slot {scope.end_slot}|snapshot verification complete")
    if scope is FEATURE:
        crossing = bound(ref(scope.state / "previous-failure-crossing.json"))
        assert crossing["registration"] == registration
        assert crossing["previous_failure_slot"] == scope.failure_slot
        assert crossing["first_observed_emitted_slot_after_failure"] > scope.failure_slot
        crossing_event = crossing["emitted_event"]
        route_evidence = {"prior_failure_crossing": ref(scope.state / "previous-failure-crossing.json")}
        schema = "foundation-epoch296-feature-account-terminal-v1"
    elif scope is CODEC_WINDOW:
        assert launch["profile"]["sha256"] == "a7158391a21404063ab226430eaddd45a8e8cb0f6b7ee1305fe1e4d8e3ac1b64"
        crossing_event = next(
            row for row in journal(f"_PID={launch['main_pid']}", f"_SYSTEMD_UNIT={scope.unit}",
                f"_SYSTEMD_INVOCATION_ID={invocation}", f"_EXE={launch['node_path']}",
                "--grep=jetstreamer_node_geyser] block slot 12810")
            if scope.failure_slot < int(re.search(r"block slot (\d+) ", row["MESSAGE"])[1]) <= scope.end_slot
        )
        route_evidence = {"previous_failure_slot": scope.failure_slot, "crossing_event": crossing_event}
        schema = "foundation-epoch296-codec-window-terminal-v1"
    else:
        first_slot, profile_hash, predecessor_hash, predecessor_schema = {
            ADJACENT: (
                128_109_411, "7801d15ae68faf5fb15ec4b2d12e352f19e0ece972a5c5996cbfd405ecb6913b",
                "15f9e5c1d68f217d1b2f6c47757e6676c75695928b506fa2c3cd6ef32214e334",
                "foundation-epoch296-codec-window-verification-completion-v1",
            ),
            NEXT_ADJACENT: (
                128_115_711, "521d345e8db87df05d9aa312f71357daaeaa139da49031bdcb90ad14a3e8174b",
                "eb36bebd6596846b2a5193bfc6d8d136b145aedd4ce6bdf5e0593d17600cca1b",
                "foundation-epoch296-adjacent-private-verification-completion-v1",
            ),
            ADJACENT_128129775: (
                128_122_397, "080d51f111314e9dad058e6727476e57e8359a2ed3c548ba1e5c17c93172c539",
                "97a95ef948a7407822d80cf476f31fd5628c9c428e117db87b47efdc569e5529",
                "foundation-epoch296-adjacent-private-verification-completion-v1",
            ),
            ADJACENT_128136138: (
                128_129_776, "ff04dfe4d31627b04b3c1559a123fc919fe255cddd7be9d4a3d42fc1795829fb",
                "93d5a2491c474ec82253ee42c2ac43d1de3f934b625e88a287334f4414504ffd",
                "foundation-epoch296-adjacent-private-verification-completion-v1",
            ),
            ADJACENT_128143444: (
                128_136_139, "2ad0ab7bc9e85367c1a765b0d91e1237c6c5096084db009e0e70d8049d8dc9b6",
                "78668657ad7387733d1e3f1b8939c97fcd5f832be962d2f37d985bee201a0b8a",
                "foundation-epoch296-adjacent-private-verification-completion-v1",
            ),
            ADJACENT_128157157: (
                128_143_445, "fa86c90da48b6b4d9a439f28ba8fc53f93c3e24b6cfe65908d0f331bbec3577d",
                "d0917a775cb7e45600a64a907f144576a06c1a5abb1d74208aa4c9bf8defb8f1",
                "foundation-epoch296-adjacent-private-verification-completion-v1",
            ),
            ADJACENT_128164853: (
                128_157_158, "6cbf2da008309c4c2a9ebc653e560a7bb5253ae54fa31e5706c8ce166e85d6b8",
                "c643187c8508ce1d3700eafa6a478fe35f705633eaea0e81a5f741624563ba4d",
                "foundation-epoch296-adjacent-private-verification-completion-v1",
            ),
            ADJACENT_128179866: (
                128_164_854, "b443ff65a46acc8b923e5d3bf9dba791546d758669edee31e048db0825f1bc8e",
                "0dee110dfcd01be84ea3518ecaa07b4c25027f2097cf75f4507206d5f96ea2bf",
                "foundation-epoch296-adjacent-private-verification-completion-v1",
            ),
        }[scope]
        assert launch["profile"]["sha256"] == profile_hash
        predecessor = profile["predecessor_verification"]
        assert predecessor["sha256"] == predecessor_hash
        accepted = bound(predecessor)
        assert accepted["schema"] == predecessor_schema and accepted["publication_authorized"] is False
        crossing_event = next(
            row for row in journal(f"_PID={launch['main_pid']}", f"_SYSTEMD_UNIT={scope.unit}",
                f"_SYSTEMD_INVOCATION_ID={invocation}", f"_EXE={launch['node_path']}",
                "--grep=jetstreamer_node_geyser] block slot 1281")
            if first_slot <= int(re.search(r"block slot (\d+) ", row["MESSAGE"])[1]) <= scope.end_slot
        )
        route_evidence = {"first_observed_emitted_block": crossing_event, "predecessor_verification": predecessor}
        schema = f"foundation-epoch296-{scope.end_slot}-adjacent-terminal-v1"
    checkpoints = [row for row in events if f"historical checkpoint slot={scope.end_slot} " in row["MESSAGE"]]
    assert checkpoints and all(f" accounts_hash={scope.accounts_hash} " in row["MESSAGE"]
                               and " complete=true " in row["MESSAGE"] for row in checkpoints)
    [verified] = [row for row in events if f"verified legacy accounts hash at slot {scope.end_slot}" in row["MESSAGE"]]
    [finalized] = [row for row in events if "snapshot verification complete" in row["MESSAGE"]]
    assert int(crossing_event["__REALTIME_TIMESTAMP"]) < int(verified["__REALTIME_TIMESTAMP"])
    assert int(verified["__MONOTONIC_TIMESTAMP"]) <= int(finalized["__MONOTONIC_TIMESTAMP"])
    assert int(finalized["__MONOTONIC_TIMESTAMP"]) < int(finish["__MONOTONIC_TIMESTAMP"])
    assert all(int(row["__MONOTONIC_TIMESTAMP"]) < int(finish["__MONOTONIC_TIMESTAMP"]) for row in checkpoints)
    return {"schema": schema, "epoch": 296,
            "state": "checkpoint-verified", "invocation_id": invocation, "launch": registration,
            "worker": launch["worker"],
            **route_evidence,
            "checkpoint": profile["terminal_checkpoint"], "checkpoint_events": checkpoints,
            "verified": verified, "finalized": finalized, "manager_success": finish,
            "producer": producer, "guard_timer_invocation": token["guard_timer_invocation"],
            "canonical_epoch_publication_authorized": False}


def collect(apply, scope):
    path = scope.state / "terminal.json"
    if path.is_file():
        existing = bound(ref(path))
        assert existing["launch"] == ref(scope.state / "cadence-registration.json") and existing["guard_drained"]
        return ref(path)
    result = read_result(scope)
    if not apply or result["state"] == "replay-active":
        return result
    fields = ["ActiveState", "InvocationID", "Unit", "Job"]
    timer = props(scope.timer, fields)
    assert not timer["Job"] and timer["Unit"] in ("", scope.guard)
    assert timer["InvocationID"] in ("", result["guard_timer_invocation"])
    if timer["ActiveState"] == "active":
        assert timer["Unit"] == scope.guard and timer["InvocationID"] == result["guard_timer_invocation"]
        subprocess.run(["systemctl", "stop", scope.timer], check=True, timeout=15)
    timer_after = props(scope.timer, fields)
    assert timer_after["ActiveState"] == "inactive" and not timer_after["Job"]
    assert timer_after["Unit"] in ("", scope.guard) and timer_after["InvocationID"] in ("", result["guard_timer_invocation"])
    guard_after = manager(scope.guard)
    if not drained(guard_after):
        return {"epoch": 296, "state": "guard-draining", "invocation_id": result["invocation_id"]}
    assert manager(scope.unit) == result["producer"]
    result.update(guard_drained=True, timer_after=timer_after, guard_after=guard_after,
                  next_action=("Price a full replay with the corrected worker against the accepted fleet."
                               if scope is FEATURE else "Verify the bounded archive and its overlap before preparing the remaining epoch."))
    with tempfile.TemporaryDirectory(dir=scope.state) as stage:
        staged = Path(stage) / path.name
        funds.put(staged, result)
        assert not path.exists()
        os.rename(staged, path)
    fd = os.open(scope.state, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return ref(path)


if __name__ == "__main__":
    args = sys.argv[1:]
    routes = {"--codec-window": CODEC_WINDOW, "--adjacent-128115710": ADJACENT,
              "--adjacent-128122396": NEXT_ADJACENT,
              "--adjacent-128129775": ADJACENT_128129775,
              "--adjacent-128136138": ADJACENT_128136138,
              "--adjacent-128143444": ADJACENT_128143444,
              "--adjacent-128157157": ADJACENT_128157157,
              "--adjacent-128164853": ADJACENT_128164853,
              "--adjacent-128179866": ADJACENT_128179866}
    scope = routes.get(args[0], FEATURE) if args else FEATURE
    if scope is not FEATURE:
        args = args[1:]
    assert os.geteuid() == 0 and args in (["--check"], ["--collect"])
    with CADENCE_LOCK.open("r") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(json.dumps(collect(args == ["--collect"], scope), indent=2))
