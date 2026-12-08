"""Preserve a drained network-failed attempt before admitting the corrected producer."""

import fcntl
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import epoch231_99934488_retained_launch as launch


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    assert launch.digest(launch.HELPER) == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = launch.runpy.run_path(str(launch.HELPER))
    ref, bound, props, run, seal = (ops[key] for key in ("ref", "bound", "props", "run", "seal"))
    state, root, unit = launch.STATE, launch.ROOT, launch.UNIT
    receipt = state / "network-readmission.json"
    if receipt.exists():
        print(json.dumps(ref(receipt)))
        return

    profile, _, body, _ = launch.asset_scope(ops)
    watcher, guard = launch.WATCHER, body["guard_unit"]
    timer = guard.removesuffix(".service") + ".timer"
    fixture_manifest = ref(Path(__file__).resolve().parent / "network-fixture.json")
    fixture = bound(fixture_manifest)
    assert fixture["http_status"] == 206 and fixture["bytes"] == 16
    assert fixture["unit"] == "checkpoint-foundation-231-car-network-fixture-v2.service"
    assert fixture["url"] == "https://files.old-faithful.net/231/epoch-231.car"
    assert fixture["network"] == "host" and fixture["replay_started"] is False
    initial = state / "terminal.json"
    archive = state / ("retired-" + launch.RETIRED_INVOCATION)
    retired_terminal = archive / initial.name
    original = ref(retired_terminal if retired_terminal.exists() else initial)
    assert original["sha256"] == launch.RETIRED_TERMINAL_SHA
    terminal = bound(original)
    assert terminal["invocation_id"] == launch.RETIRED_INVOCATION and terminal["unit"] == unit
    assert terminal["guard_drained"] and terminal["guard"]["Id"] == guard
    assert terminal["private_output"] is None and terminal["producer"]["ExecMainStatus"] == "15"
    assert terminal["timer"]["Id"] == timer and terminal["timer"]["ActiveState"] == "inactive"
    replay_log = run("journalctl", "--no-pager", "-o", "cat", f"_SYSTEMD_INVOCATION_ID={launch.RETIRED_INVOCATION}")
    assert "network error fetching " + fixture["url"] in replay_log
    assert "progress slot " not in replay_log

    cadence = ops["CADENCE"]
    with (launch.CONTROL / "cycle.lock").open("rb") as cycle, (state / "verify-transition.lock").open("ab") as verify:
        for lock in (cycle, verify):
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert props(cadence, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
        for name in (unit, watcher, guard, timer):
            assert props(name, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
            assert not (Path("/sys/fs/cgroup/system.slice") / name).exists()
        assert not (state / "first-protected-progress.json").exists()
        for phase in ("verification-run-v1", "strict-overlap-run-v1"):
            assert not (state / phase).exists()
        assert not any((root / "output").glob("*")) and not any((root / "scratch").iterdir())
        archive.mkdir(mode=0o700, exist_ok=True)
        for old in (
            initial, state / "admitted", state / "cadence-registration.json", state / "exit",
            state / "guard-plan.json", state / "guard-receipts", state / "guard-release-fit.json",
            state / "terminal-drain-intent.json", state / "terminal-watcher.json", state / "verification-halted.json",
            state / "tokens" / launch.RETIRED_INVOCATION, root / "ledger/genesis.tar.bz2",
            root / "output", root / "receipts",
        ):
            target = archive / old.name
            if target.exists():
                assert not old.exists() or (old == state / "guard-receipts" and not any(old.iterdir()))
            else:
                old.rename(target)
        (state / "guard-receipts").mkdir(mode=0o700, exist_ok=True)
        assert set(root.iterdir()) == {root / "ledger", root / "scratch"}
        for directory in (archive, root, root / "ledger", state, state / "tokens"):
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        assert ref(retired_terminal)["sha256"] == launch.RETIRED_TERMINAL_SHA
        retired_launch = ref(archive / "cadence-registration.json")
        assert retired_launch["sha256"] == terminal["launch"]["sha256"]
        print(json.dumps(seal(receipt, {
            "launcher": ref(Path(launch.__file__).resolve()), "profile": profile,
            "terminal": ref(retired_terminal), "retired_launch": retired_launch, "retained_tree": str(archive),
            "original_state": str(state), "original_run_root": str(root),
            "fixture": fixture, "fixture_receipt": fixture_manifest, "publication_authorized": False,
        })))


if __name__ == "__main__":
    assert sys.argv[1:] == []
    main()
