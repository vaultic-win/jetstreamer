"""Book, hold and release the sealed epoch 169 bridge from the current fleet."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bridge169_enrollment as enrollment
from following_prepare import git, need, save
from capture_enrollment_runtime import read, stable

STATE, TOOL, UNIT = enrollment.STATE, enrollment.TOOL, enrollment.UNIT
GUARD = UNIT.replace("horizon-qualify-", "horizon-guard-", 1)
TIMER = GUARD.removesuffix(".service") + ".timer"
CLOSE = "horizon-bridge-terminal-73184041-20261202-v1.service"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
PROJECTION = Path("/run/horizon-169-bridge-proof-custody-20261202-v1")
MOUNT = Path("/run/horizon169_bridge73184041_mount/scratch")
PROOFS = ("PREFIX_PROOF.json", "BOOTSTRAP_PROOF.json")
SCRATCH = Path("/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1.scratch.ext4")
GOAL = SCRATCH.with_name(SCRATCH.name.removesuffix(".scratch.ext4")) / "v158"
PRIVATE_ROOT = GOAL.parent / ".jetstreamer-private"
IMAGE_BYTES = 44 << 30


def cmd(*argv, value=None, timeout=30):
    return subprocess.check_output(list(map(str, argv)), text=True, input=value, timeout=timeout)


def systemd(unit, *fields):
    raw = cmd("/usr/bin/systemctl", "show", "-p", ",".join(fields), "--", unit)
    return dict(line.split("=", 1) for line in raw.splitlines())


def install(path, raw, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent) as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
        try:
            os.link(stream.name, path)
        except FileExistsError:
            need(stable(path, sha256(raw).hexdigest())[0]["path"] == str(path)
                 and stat.S_IMODE(path.stat().st_mode) == mode, "different installed file")
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return stable(path, sha256(raw).hexdigest())[0]


def projection(scope):
    view = PROJECTION / "view"
    leaf = view / STATE.name
    for directory, mode in ((PROJECTION, 0o700), (view, 0o755), (leaf, 0o755)):
        if not directory.exists():
            directory.mkdir(mode=mode)
            directory.chmod(mode)
        info = directory.lstat()
        need(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and stat.S_IMODE(info.st_mode) == mode,
             "unexpected bridge proof projection directory")
    for name, key in zip(PROOFS, ("prefix", "bootstrap"), strict=True):
        pin, raw = stable(STATE / name, scope[key]["sha256"])
        need(pin == scope[key], "foreign canonical bridge proof")
        install(leaf / name, raw, 0o444)
    need(set(view.iterdir()) == {leaf} and {p.name for p in leaf.iterdir()} == set(PROOFS),
         "unexpected member in the bridge proof projection")
    return view


def provisioning(*, image=SCRATCH, goal=GOAL, image_bytes=IMAGE_BYTES):
    fd = os.open(image, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
    try:
        os.posix_fallocate(fd, 0, image_bytes)
        os.fsync(fd)
    finally:
        os.close(fd)
    cmd("/usr/sbin/mkfs.ext4", "-q", "-F", "-m", "0", "-N", "600000", "-E",
        "nodiscard,lazy_itable_init=0,lazy_journal_init=0,root_owner=1001:1003", image, timeout=90)
    return scratch_identity(image=image, goal=goal, image_bytes=image_bytes)


def scratch_identity(*, image=SCRATCH, goal=GOAL, image_bytes=IMAGE_BYTES):
    info = image.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1
         and stat.S_IMODE(info.st_mode) == 0o600 and info.st_dev == goal.stat().st_dev
         and info.st_size == image_bytes and info.st_blocks * 512 >= image_bytes,
         "bridge scratch allocation is sparse or not exclusively owned")
    return dict(path=str(image), inode=info.st_ino, device=info.st_dev, bytes=info.st_size)


def mount_fragment(*, mount=MOUNT, image=SCRATCH):
    mount.parent.mkdir(mode=0o700, exist_ok=True)
    info = mount.parent.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and stat.S_IMODE(info.st_mode) == 0o700,
         "unexpected bridge mount parent")
    mount.mkdir(mode=0o700, exist_ok=True)
    info = mount.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not os.path.ismount(mount),
         "unexpected occupied bridge mountpoint")
    unit = cmd("/usr/bin/systemd-escape", "--path", "--suffix=mount", mount).strip()
    body = (f"[Unit]\nStopWhenUnneeded=yes\n\n[Mount]\nWhat={image}\nWhere={mount}\n"
            "Type=ext4\nOptions=loop,rw,nosuid,nodev,exec\n").encode()
    return unit, install(Path("/run/systemd/system") / unit, body, 0o644)


def project_argv(argv, view, mount_unit):
    anchors = [f"--property=BindReadOnlyPaths={STATE / name}:{STATE / name}" for name in PROOFS]
    anchors.append(f"--property=MountImages={SCRATCH}:{GOAL / 'scratch'}:rw,nosuid,nodev,exec")
    need(all(argv.count(anchor) == 1 for anchor in anchors) and argv.count("--") == 1,
         "different native proof or scratch argv")
    result = [value for value in argv if value not in anchors]
    at = result.index("--")
    result[at:at] = [f"--property=BindReadOnlyPaths={view}:{STATE.parent}:norbind",
                     f"--property=BindPaths={MOUNT}:{GOAL / 'scratch'}:norbind",
                     f"--property=ReadWritePaths={PRIVATE_ROOT}",
                     f"--property=BindsTo={mount_unit}", f"--property=After={mount_unit}"]
    # The alias becomes executable after PID 1 installs its bind mount. Enter
    # the namespace before resolving it so the host's /run stays noexec.
    start = result.index("--") + 1
    result[start:start] = ["/usr/bin/env", "--"]
    return result


def prepare_private_root(*, private_root=PRIVATE_ROOT, goal=GOAL):
    try:
        private_root.mkdir(mode=0o700)
    except FileExistsError:
        pass
    else:
        os.chown(private_root, 1001, 1003, follow_symlinks=False)
    info = private_root.lstat()
    need(private_root.resolve(strict=True) == private_root and stat.S_ISDIR(info.st_mode)
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (1001, 1003, 0o700)
         and info.st_dev == goal.stat().st_dev and not any(private_root.iterdir()),
         "bridge private root is not an empty replay-user directory on the charged tree")


def preserve_attempt(directory, originals, messages, details):
    directory.mkdir(mode=0o700)
    copies = []
    for pin in originals:
        path = Path(pin["path"])
        name = str(path.relative_to(STATE)).replace("/", "-")
        copies.append(install(directory / name, stable(path, pin["sha256"])[1], 0o400))
    install(directory / "producer.log", messages.encode(), 0o400)
    receipt = save(directory / "RETAINED.json", dict(details, original=originals, archived=copies))
    for pin in reversed(originals):
        Path(pin["path"]).unlink()
    for folder in (STATE, STATE / "barrier"):
        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    return receipt


def archive_startup_failure(digest):
    paths = [STATE / name for name in ("BOOKING.json", "LAUNCH_INTENT.json", "LAUNCH_FAILURE.json")]
    if not any(os.path.lexists(path) for path in paths):
        retained = [stable(path)[0] for path in STATE.glob("unreleased-mount-*/RETAINED.json")]
        matching = [pin for pin in retained if read(pin)["original"][2]["sha256"] == digest]
        need(len(matching) == 1 and read(matching[0])["image"] == scratch_identity()
             and not cmd("/usr/sbin/losetup", "-j", SCRATCH).strip(), "different retained bridge attempt")
        return matching[0]
    booking, intent, failure = [stable(path)[0] for path in paths]
    previous = read(failure)
    prior_launch = read(intent)
    manager = systemd(UNIT, "InvocationID", "ActiveState", "MainPID", "ControlGroup", "Result")
    iid = manager["InvocationID"]
    need(failure["sha256"] == digest and previous["intent"] == intent and prior_launch["booking"] == booking
         and prior_launch["image"] == scratch_identity() and previous["producer"] == manager
         and manager["ActiveState"] in ("failed", "inactive") and manager["MainPID"] == "0" and not manager["ControlGroup"]
         and all(systemd(unit, "ActiveState")["ActiveState"] == "inactive" for unit in (GUARD, TIMER))
         and not previous["release_marker_exists"], "the failed bridge booking is not the exact drained attempt")
    need(not any(os.path.lexists(STATE / path) for path in (
        "GRANT.json", "barrier/allow", "barrier/GRANT.json", "GUARD_PLAN.json", "POSTGUARD_QUOTE.json"))
        and not cmd("/usr/sbin/losetup", "-j", SCRATCH).strip(), "bridge has a release or live scratch")
    owner = json.loads(cmd(TOOL, "observe"))
    need(owner["phase"] == "booked" and owner["booking"] == booking, "the bridge is no longer unreleased")
    if iid:
        messages = cmd("/usr/bin/journalctl", "--no-pager", "-o", "cat", f"_SYSTEMD_UNIT={UNIT}",
                       f"_SYSTEMD_INVOCATION_ID={iid}")
    else:
        need(manager["ActiveState"] == "inactive" and "systemd-run" in previous["error"],
             "the bridge pre-exec failure did not come from dispatch")
        messages = "No producer invocation was created. See the retained launch failure.\n"
    directory = STATE / ("unreleased-mount-" + (iid or intent["sha256"][:32]))
    receipt = preserve_attempt(directory, [booking, intent, failure], messages,
                               dict(invocation=iid, image=prior_launch["image"], released=False))
    if manager["ActiveState"] == "failed":
        cmd("/usr/bin/systemctl", "reset-failed", UNIT)
    return receipt


def archive_released_failure(digest):
    active = STATE / "GRANT.json"
    if not os.path.lexists(active):
        archived = [stable(path)[0] for path in STATE.glob("released-startup-*/RETAINED.json")]
        matches = [pin for pin in archived if read(pin)["grant"]["sha256"] == digest]
        need(len(matches) == 1 and read(matches[0])["image"] == scratch_identity()
             and not cmd("/usr/sbin/losetup", "-j", SCRATCH).strip(), "different retained bridge grant")
        return matches[0]
    grant = stable(active, digest)[0]
    released = read(grant)
    iid, pid = released["iid"], released["pid"]
    owner = systemd(UNIT, "ActiveState", "InvocationID", "MainPID", "ControlGroup", "Result", "ExecMainStatus")
    need(owner == dict(ActiveState="failed", InvocationID=iid, MainPID="0", ControlGroup="",
                       Result="exit-code", ExecMainStatus="1")
         and all(systemd(unit, "ActiveState")["ActiveState"] == "inactive" for unit in (GUARD, TIMER))
         and not cmd("/usr/sbin/losetup", "-j", SCRATCH).strip()
         and not (STATE / "TERMINAL.json").exists(), "different released bridge startup failure or live owner")
    native = json.loads(cmd(TOOL, "observe"))
    need(native["phase"] == "awaiting-terminal" and native["booking"] == released["booking"],
         "the released bridge has not drained")
    intent = stable(STATE / "LAUNCH_INTENT.json")[0]
    image = scratch_identity()
    need(read(intent)["image"] == image and read(intent)["booking"] == released["booking"],
         "the released attempt has a different scratch image or booking")
    barrier, grant_bytes = stable(STATE / "barrier/GRANT.json", digest)
    token, token_bytes = stable(STATE / "barrier/allow")
    need(token_bytes == iid.encode() and json.loads(grant_bytes) == released,
         "the released attempt does not bind its exact barrier")
    logs = cmd("/usr/bin/journalctl", "--no-pager", "-o", "cat", f"_SYSTEMD_UNIT={UNIT}",
               f"_SYSTEMD_INVOCATION_ID={iid}", f"_PID={pid}")
    need(f"failed to create private run directory {PRIVATE_ROOT}: Read-only file system" in logs
         and "progress slot " not in logs and not any(GOAL.glob("epoch-169-through-73238440.jet*")),
         "the released producer did more than the exact private-directory startup failure")
    exits = cmd("/usr/bin/journalctl", "--no-pager", "-o", "json", "_PID=1", "_UID=0", f"UNIT={UNIT}",
                f"INVOCATION_ID={iid}", "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15", "EXIT_STATUS=1")
    events = [json.loads(line) for line in exits.splitlines()]
    need(len(events) == 1 and events[0].get("__CURSOR"), "missing exact PID 1 startup exit")
    first = stable(STATE / "FIRST_WORKERLESS_GUARD.json")[0]
    need(read(first)["invocation"] == iid, "different first bridge guard")
    pins = [released["booking"], intent, released["guard_plan"], released["postguard"], first, grant, barrier, token]
    receipt = preserve_attempt(STATE / ("released-startup-" + iid), pins, logs,
                               dict(invocation=iid, image=image, released=True, grant=grant,
                                    producer=owner, pid1=events[0], last_guard=stable(released["first_guard"]["path"],
                                    released["first_guard"]["sha256"])[0]))
    cmd("/usr/bin/systemctl", "reset-failed", UNIT)
    return receipt


def capture_guard(start_timeout, iid, pid, *, state=STATE, guard_unit=GUARD):
    deadline = time.monotonic() + start_timeout
    while time.monotonic() < deadline:
        paths = sorted((state / "guard-receipts").glob("sample-*.json"), key=lambda path: path.stat().st_mtime_ns)
        for path in reversed(paths):
            pin, raw = stable(path)
            row = json.loads(raw)
            if (row["producer_invocation_id"] != iid or row["producer"]["pid"] != pid
                    or row["trip_reason"] is not None or row["workers"]
                    or not 0 <= time.time() - row["recorded_unix_seconds"] <= 80):
                continue
            command = ["/usr/bin/journalctl", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                       f"UNIT={guard_unit}", f"INVOCATION_ID={row['guard_invocation_id']}",
                       "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"]
            if len(cmd(*command, timeout=12).splitlines()) == 1:
                return pin, row
        time.sleep(0.4)
    raise ValueError("missing successful workerless bridge guard")


def guard_start(plan, binary, *, unit=UNIT, guard_unit=GUARD, state=STATE):
    args = [binary["path"], plan["path"], "--plan-sha256", plan["sha256"], "--self-sha256", binary["sha256"]]
    checked = json.loads(cmd(*args, "--validate-plan-only"))
    need(checked["validated"] and checked["unit"] == unit, "different native bridge guard")
    cmd("/usr/bin/systemd-run", "--quiet", "--unit=" + guard_unit.removesuffix(".service"),
        "--on-active=1s", "--on-unit-inactive=30s", "--timer-property=AccuracySec=1s",
        "--timer-property=BindsTo=" + unit, "--timer-property=After=" + unit,
        "--timer-property=RemainAfterElapse=no", "--property=CPUQuota=100%", "--property=MemoryMax=1G",
        "--property=MemorySwapMax=0", "--property=TasksMax=64", "--property=TimeoutStartSec=60s",
        "--property=NoNewPrivileges=yes", "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
        "--property=ReadWritePaths=" + str(state / "guard-receipts"), "--", *args)


def wait_held(*, unit=UNIT):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        row = systemd(unit, "ActiveState", "Result", "InvocationID", "MainPID")
        need(row["ActiveState"] != "failed", f"bridge held gate exited: {row['Result']}")
        if row["ActiveState"] == "active":
            iid, pid = row["InvocationID"], int(row["MainPID"])
            messages = cmd("/usr/bin/journalctl", "--no-pager", "-o", "cat", f"_SYSTEMD_UNIT={unit}",
                           f"_SYSTEMD_INVOCATION_ID={iid}", timeout=12)
            if f"exact first guard and postguard grant: {iid}" in messages:
                return iid, pid
        time.sleep(0.4)
    raise ValueError("bridge did not reach the workerless gate")


def published(revision):
    repo = HERE.parents[1]
    need(git(repo, "rev-parse", "HEAD").decode().strip() == revision, "different bridge controller checkout")
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    files = (Path(__file__).resolve(), HERE / "bridge169_enrollment.py", HERE / CLOSE)
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes() for path in files),
         "bridge launch files do not match their published source")


def guard_tools(seal_digest, revision):
    seal = stable(STATE / "guard-tools-v3/deployment-seal-receipt.json", seal_digest)[0]
    member = enrollment.deployed.sealed_member
    build = read(stable(member(seal, "BUILD.json"))[0])
    admission = stable(member(seal, TOOL.name), executable=True)[0]
    guard = stable(member(seal, "guard"), executable=True)[0]
    expected = {Path(pin["path"]).name: pin["sha256"] for pin in (admission, guard)}
    repo = HERE.parents[1]
    git(repo, "merge-base", "--is-ancestor", build["source"], revision)
    git(repo, "diff", "--quiet", build["source"], revision, "--",
        str(HERE.relative_to(repo) / "admission.rs"), str(HERE.relative_to(repo) / "scope.rs"),
        "scripts/horizon_cold166_20261120_v1/guard")
    need(build["artifacts"] == expected,
         "guard tooling does not match the published repair and qualified build")
    return admission["path"], guard


def run(scope, revision, retry_failure, retry_released, tools):
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        fleet = enrollment.deployed.latest_fleet()
        current = read(fleet)
        timer = current["sole_next_timer"]
        deadline = systemd(timer, "NextElapseUSecRealtime")["NextElapseUSecRealtime"]
        need(int(cmd("/usr/bin/date", "-d", deadline, "+%s")) - time.time() > 435,
             "not enough time for the two quotes before the existing observation")
        retained = None
        if retry_failure:
            retained = archive_startup_failure(retry_failure)
        if retry_released:
            retained = archive_released_failure(retry_released)
        need(not any(os.path.lexists(path) for path in (STATE / "BOOKING.json", STATE / "GRANT.json",
                 STATE / "barrier/allow")) and SCRATCH.exists() == bool(retained), "bridge already booked or staged")
        view = projection(read(scope))
        prepare_private_root()
        mount_unit, mount = mount_fragment()
        terminal = install(Path("/run/systemd/system") / CLOSE, (HERE / CLOSE).read_bytes(), 0o644)
        cmd("/usr/bin/systemctl", "daemon-reload", timeout=45)
        need(systemd(CLOSE, "LoadState", "FragmentPath") == dict(LoadState="loaded", FragmentPath=terminal["path"])
             and systemd(mount_unit, "LoadState", "FragmentPath", "ActiveState")
             == dict(LoadState="loaded", FragmentPath=mount["path"], ActiveState="inactive")
             and systemd(timer, "NextElapseUSecRealtime")["NextElapseUSecRealtime"] == deadline,
             "terminal enrollment changed the accepted observation clock")
        quote = enrollment.quote(TOOL, scope["sha256"], True, False)
        need(quote["fits"] and quote["fleet"] == fleet, "fresh enrolled bridge quote did not fit this fleet")
        booking = save(STATE / "BOOKING.json", quote)
        image = scratch_identity() if retained else provisioning()
        launch = json.loads(cmd(TOOL, "launch-plan", booking["sha256"]))
        need(launch["fleet"] == fleet, "native bridge launch changed fleet")
        argv = project_argv(launch["argv"], view, mount_unit)
        intent = save(STATE / "LAUNCH_INTENT.json", dict(booking=booking, image=image, argv=argv,
                      terminal_unit=terminal, mount_unit=mount, previous_attempt=retained,
                      source_revision=revision, canonical_publication_authorized=False))
        print(json.dumps(dict(launch_intent=intent)), flush=True)
        start_and_release(argv, current["authenticated_inventory"], booking, scope, fleet, intent, tools)


def start_and_release(argv, inventory, booking, scope, fleet, intent, tools, *,
                      state=STATE, unit=UNIT, quote_held=None):
    admission, binary = tools
    guard_unit = unit.replace("horizon-qualify-", "horizon-guard-", 1)
    timer_unit = guard_unit.removesuffix(".service") + ".timer"
    iid = None
    try:
        cmd(*argv)
        iid, pid = wait_held(unit=unit)
        print(json.dumps(dict(held_invocation=iid, pid=pid)), flush=True)
        plan = save(state / "GUARD_PLAN.json", json.loads(cmd(
            admission, "guard-plan", booking["sha256"], iid, value=json.dumps(inventory))))
        guard_start(plan, binary, unit=unit, guard_unit=guard_unit, state=state)
        first, _ = capture_guard(38, iid, pid, state=state, guard_unit=guard_unit)
        save(state / "FIRST_WORKERLESS_GUARD.json", dict(invocation=iid, sample=first))
        post = (quote_held() if quote_held is not None
                else enrollment.quote(TOOL, scope["sha256"], True, True))
        need(post["fits"] and post["fleet"] == fleet and post["held_invocation"] == iid,
             "the postguard fit did not bind this held bridge")
        postguard = save(state / "POSTGUARD_QUOTE.json", post)
        fresh, sample = capture_guard(35, iid, pid, state=state, guard_unit=guard_unit)
        payload = dict(booking=booking, postguard=postguard, guard=binary, guard_plan=plan,
                       first_guard=fresh, invocation=iid, pid=pid, guard_floor=sample["minimum_free_bytes"])
        grant = json.loads(cmd(admission, "grant", scope["sha256"], value=json.dumps(payload)))
        raw = (json.dumps(grant, sort_keys=True) + "\n").encode()
        proof = install(state / "GRANT.json", raw, 0o400)
        install(state / "barrier/GRANT.json", raw, 0o444)
        install(state / "barrier/allow", iid.encode(), 0o444)
        print(json.dumps(dict(grant=proof, invocation=iid, pid=pid)), flush=True)
    except (OSError, ValueError, subprocess.SubprocessError) as failure:
        before = systemd(unit, "ActiveState", "InvocationID", "MainPID", "Result")
        released = os.path.lexists(state / "barrier/allow")
        if not released and iid and before["InvocationID"] == iid and before["ActiveState"] == "active":
            cmd("/usr/bin/systemctl", "stop", unit, timeout=70)
        after = systemd(unit, "ActiveState", "InvocationID", "MainPID", "Result", "ControlGroup")
        guard = systemd(guard_unit, "ActiveState", "MainPID", "Result", "ControlGroup")
        timer = systemd(timer_unit, "ActiveState", "InvocationID")
        save(state / "LAUNCH_FAILURE.json", dict(intent=intent, error=str(failure),
             before=before, producer=after, guard=guard, timer=timer, release_marker_exists=released))
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check-projection", action="store_true")
    modes.add_argument("--retry-failure", help="SHA-256 of the exact drained and unreleased startup failure")
    modes.add_argument("--retry-released", help="SHA-256 of the drained release that failed at private state startup")
    parser.add_argument("--guard-tools-seal", help="SHA-256 of the qualified bridge guard deployment")
    args = parser.parse_args()
    need(os.geteuid() == 0, "use the owner of the protected bridge state")
    os.umask(0o077)
    published(args.revision)
    scope = stable(STATE / "SCOPE.json")[0]
    if args.check_projection:
        print(projection(read(scope)))
    else:
        need(args.guard_tools_seal is not None, "the exact bridge guard deployment is required")
        run(scope, args.revision, args.retry_failure, args.retry_released,
            guard_tools(args.guard_tools_seal, args.revision))
