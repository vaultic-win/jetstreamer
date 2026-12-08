#!/usr/bin/env python3
"""Dispatch sealed Foundation PoH verifiers from successful terminal receipts."""

from dataclasses import dataclass
import fcntl
from hashlib import file_digest
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys

source_ops = runpy.run_path(str(Path(__file__).with_name("foundation_successor_source.py")))
HELPER, HELPER_SHA256, seal = (source_ops[key] for key in ("HELPER", "HELPER_SHA256", "seal"))


BASE = Path("/var/lib/jetstreamer")
UBUNTU = Path("/home/ubuntu")


@dataclass(frozen=True)
class Route:
    state: Path
    actor: Path
    actor_sha256: str
    lock_name: str
    action: str
    producer_invocation: str
    verifier: str
    epoch: int
    positions: int
    blocks: int
    completion_schema: str


ROUTES = {
    99625903: Route(
        BASE / "horizon230-99625903-retained-runtime-v1",
        BASE / "horizon230-99625903-retained-verification-tools-v3/admit-230-v5.py",
        "d254cefa5b3917aed8ccc11ed07ee31526c29b1fddd2b2e37ae939cb497b22e6",
        "verify-transition-v4.lock", "--await", "cd662d954e2d4bd89a16633cad4a66fe",
        "qa-foundation-230-99625903-retained-private-verification-v1.service",
        230, 22_820, 21_200, "foundation-epoch230-99625903-retained-private-verification-completion-v1",
    ),
    230: Route(
        BASE / "horizon230-99618434-retained-runtime-v1",
        BASE / "horizon230-99618434-retained-verification-tools-v1/admit-230-v3.py",
        "4d3845f41581dc64547edd36de4bac5ba9e43c2948e0f90fb65911f58dcf2a15",
        "verify-transition-v3.lock", "--await", "5b8c9ce49fad464bb8c5e4860aa6cec9",
        "qa-foundation-230-99618434-retained-private-verification-v1.service",
        230, 15_351, 14_200, "foundation-epoch230-99618434-retained-private-verification-completion-v1",
    ),
    264: Route(
        BASE / "horizon264-114065309-split-v1",
        BASE / "horizon264-114065309-verification-tools-v1/verify-264-v4.py",
        "c4acbe290ab6b3194b4ae63f4e942f3a4099e30b24ef3da08cb7edbc6fe78ffa",
        "controller.lock", "await", "d24d2046a88e4c6093cfe65f042c68b8",
        "qa-foundation-264-114065309-adjacent-private-verification-v1.service",
        264, 6_999, 6_400, "foundation-epoch264-114065309-adjacent-private-verification-completion-v1",
    ),
}


def ssh_environment():
    candidates = sorted((UBUNTU / ".ssh/agent").glob("*"))
    if inherited := os.environ.get("SSH_AUTH_SOCK"):
        candidates.insert(0, Path(inherited))
    for candidate in candidates:
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISSOCK(info.st_mode) or info.st_uid != UBUNTU.stat().st_uid:
            continue
        env = os.environ | {"SSH_AUTH_SOCK": str(candidate), "GIT_TERMINAL_PROMPT": "0",
                            "GIT_SSH_COMMAND": "ssh -o BatchMode=yes"}
        probe = subprocess.run(
            ["/usr/sbin/runuser", "-u", "ubuntu", "--", "/usr/bin/ssh-add", "-l"],
            env=env, capture_output=True, timeout=5,
        )
        if probe.returncode == 0:
            return env
    raise RuntimeError("No loaded Foundation SSH agent was available to refresh account-updates")


def advance(route, ops, start):
    ref, bound, props, closed = (ops[key] for key in ("ref", "bound", "props", "closed"))
    terminal_path = route.state / "terminal.json"
    run = route.state / "verification-run-v1"
    drain = run / "verified-drain.json"
    if drain.is_file():
        return "verified drain already sealed"
    if not terminal_path.is_file():
        return "waiting for terminal receipt"

    terminal_ref = ref(terminal_path)
    terminal = bound(terminal_ref)
    assert terminal["invocation_id"] == route.producer_invocation
    if terminal["state"] != "checkpoint-verified" or terminal["failure"] is not None:
        raise RuntimeError(f"Replay did not verify its checkpoint: {terminal['failure']}")
    assert terminal["guard_drained"] is terminal["producer_drained"] is True
    assert terminal["publication_authorized"] is False
    assert terminal["producer"]["Result"] == "success" and terminal["producer"]["ExecMainStatus"] == "0"

    # Coordinate with the original actor, including operators started before systemd was armed.
    with (route.actor.parent / route.lock_name).open("ab") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return "verification controller already owns this checkpoint"
        if drain.is_file():
            return "verified drain already sealed"
        if run.exists():
            active = props(route.verifier, "ActiveState")["ActiveState"]
            if active in ("active", "activating", "deactivating"):
                return "the admitted verifier is still running"
            launch_ref = ref(run / "launch.json")
            completion_ref = ref(run / "completion.json")
            launch, completion = bound(launch_ref), bound(completion_ref)
            admission_ref = ref(run / "admission.json")
            admission = bound(admission_ref)
            assert launch["admission"] == admission_ref and admission["terminal"] == terminal_ref
            assert admission["publication_authorized"] is completion["publication_authorized"] is False
            owner = launch["owner"]
            invocation = owner["InvocationID"]
            assert owner["Id"] == route.verifier
            assert completion["terminal"] == terminal_ref
            assert completion["schema"] == route.completion_schema
            assert completion["producer_invocation"] == route.producer_invocation
            assert completion["verifier_invocation"] == invocation
            assert completion["verified"] is completion["full_poh_verified"] is True
            assert (completion["epoch"], completion["positions"], completion["blocks"]) == (
                route.epoch, route.positions, route.blocks,
            )
            assert completion["archive"] == terminal["private_output"]["archive"]
            manifest = terminal["private_output"]["manifest"]
            assert all(completion["manifest"][key] == manifest[key] for key in ("path", "sha256"))
            _, cursor = closed(route.verifier, invocation)
            seal(drain, {"launch": launch_ref, "completion": completion_ref, "pid1_success_cursor": cursor,
                         "publication_authorized": False})
            return "recovered the verified drain from the existing invocation"

    # The actor rechecks the receipt and takes the same lock before admitting anything.
    start(route)
    return "verification controller completed"


def start(route):
    os.environ.update(ssh_environment())
    os.execv(sys.executable, [sys.executable, "-IB", str(route.actor), route.action])


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    route = ROUTES[int(sys.argv[1])]
    assert HELPER.resolve() == HELPER and HELPER.stat().st_uid == 0
    with HELPER.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == HELPER_SHA256
    ops = runpy.run_path(str(HELPER))
    assert ops["ref"](route.actor)["sha256"] == route.actor_sha256
    print(advance(route, ops, start), flush=True)


if __name__ == "__main__":
    main()
