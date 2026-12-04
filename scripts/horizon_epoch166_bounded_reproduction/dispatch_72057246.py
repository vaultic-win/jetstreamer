"""Dispatch an epoch 166 checkpoint with its full rehearsal window."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", nargs="?", type=Path)
checkpoints = parser.add_mutually_exclusive_group()
checkpoints.add_argument("--after-72057246", action="store_true")
checkpoints.add_argument("--after-72064215", action="store_true")
parser.add_argument("--wait-for", action="append", default=[], metavar="HORIZON_SERVICE")
args = parser.parse_args()
default_checkout = (Path(__file__).resolve().parents[2] if args.after_72057246 or args.after_72064215 else
                    Path("/home/sol/.jetstreamer-private/anza-epoch200-singleton-source.hHE1OdJf/source"))
repo = (args.checkout or default_checkout).resolve(strict=True)
source = repo / "scripts/horizon_epoch166_bounded_reproduction"
sys.path[:0] = [str(source), str(repo / "scripts/horizon_epoch170_checkpoint_suffix")]
import capture_enrollment as capture
from following_prepare import git, need, read, reference
import next166_enrollment as enrollment

need(all(re.fullmatch(r"horizon-[A-Za-z0-9_.@-]+\.service", unit) for unit in args.wait_for),
     "priority dependency must name an exact Horizon service")
if args.after_72064215:
    scope = enrollment.AFTER_72064215
    priors = tuple(args.wait_for)
    build = "horizon-control-stage-signed-successor-20261204-v1.service"
elif args.after_72057246:
    scope = enrollment.AFTER_72057246
    priors = tuple(args.wait_for)
    build = "horizon-control-166-72064215-restore-and-stage-20261204-v1.service"
else:
    scope = enrollment.AFTER_72050466
    priors = ("horizon-control-thirtyseventh-live-turnover-20261203-v2.service",
              "horizon-control-147-seventh-after-verified-prefix-20261203-v3.service",
              "horizon-control-archive146-v26-after-replay-20261203-v4.service",
              "horizon-control-archive170-v4-after-corrected-146-20261203-v4.service",
              *args.wait_for)
    build = "horizon-control-native-stage-next-checkpoint-72057246-236g-20261203-v1.service"
seal = scope.state / scope.owner_tools / "deployment-seal-receipt.json"
python = [sys.executable, "-IB"]
lock = "/run/horizon-epoch171-to136-g1.operation.lock"
deadline = time.monotonic() + (21600 if args.after_72064215 else 5400)
# The native roster, proposal and private cutover each have their own timeout.
QUALIFICATION_SECONDS = 1080


def state(unit):
    return subprocess.check_output(["/usr/bin/systemctl", "show", unit, "-p", "ActiveState",
                                    "--value"], timeout=20, text=True).strip()


def wait_for(predicate, message):
    while time.monotonic() < deadline:
        try:
            if predicate():
                return
        except subprocess.TimeoutExpired as error:
            if error.cmd[:2] != ["/usr/bin/systemctl", "show"]:
                raise
        time.sleep(4)
    raise TimeoutError(message)


def time_before_observation():
    fleet = capture.latest_fleet()
    timer = read(fleet)["sole_next_timer"]
    next_time = subprocess.check_output(["/usr/bin/systemctl", "show", timer, "--value", "-p",
                                        "NextElapseUSecRealtime"], timeout=20, text=True).strip()
    if next_time in ("", "n/a", "0"):
        return 0
    nxt = subprocess.check_output(["/usr/bin/date", "-d", next_time, "+%s"], text=True, timeout=10)
    return int(nxt) - time.time()


def execute(argv, timeout):
    result = subprocess.check_output(argv, timeout=timeout, text=True)
    print(result, end="", flush=True)
    return json.loads(result.strip().splitlines()[-1])


def owner_ready():
    need(seal.is_file() or state(build) in ("active", "activating"),
         "epoch 166 owner build exited without an exact seal")
    return seal.is_file()


wait_for(owner_ready, "epoch 166 owner build did not produce a seal")
wait_for(lambda: not any(state(unit) in ("active", "activating") for unit in priors), "priority replay handoff still running")
revision = git(repo, "rev-parse", "HEAD").decode().strip()
relative = source.relative_to(repo) / "dispatch_72057246.py"
need(Path(__file__).read_bytes() == git(repo, "show", f"{revision}:{relative}"),
     "changed published epoch 166 controller")
candidates = list(Path("/tmp").glob("ssh-*/agent.*")) + list(Path("/run/user/1001").glob("**/agent*"))
for socket in candidates:
    try:
        info = socket.lstat()
    except FileNotFoundError:
        continue
    if info.st_uid != 1001 or not stat.S_ISSOCK(info.st_mode):
        continue
    command = ["/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/env", f"SSH_AUTH_SOCK={socket}"]
    keys = subprocess.run([*command, "/usr/bin/ssh-add", "-l"], capture_output=True, timeout=10)
    if keys.returncode or not keys.stdout.strip():
        continue
    refreshed = subprocess.run([*command, "/usr/bin/git", "-c", "gc.auto=0", "-C", str(repo),
                                "fetch", "--no-tags", "origin", "account-updates"], capture_output=True, timeout=60)
    if refreshed.returncode == 0:
        break
else:
    raise RuntimeError("could not refresh account-updates using the loaded campaign SSH agent")
git(repo, "diff", "--exit-code", revision, "--", str(source.relative_to(repo)))
git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
digest = reference(seal)["sha256"]
enrollment.operator(scope, digest)
flags = [f"--after-{scope.boot}", "--owner-seal-sha256", digest]
handoff = [*python, str(source / "next166_handoff.py"), *flags]
inert_lock = scope.state / "enrollment-fixture-236g-v1.lock"
with os.fdopen(os.open(inert_lock, os.O_RDONLY | os.O_NOFOLLOW | os.O_CREAT | os.O_CLOEXEC, 0o600), "rb") as file:
    info = os.fstat(file.fileno())
    need(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1,
         "different private epoch 166 rehearsal lock")


def transient_manager_read(stderr):
    return any(line.startswith("subprocess.TimeoutExpired: Command '['/usr/bin/systemctl', 'show', ")
               and "timed out after" in line for line in stderr.splitlines())


for attempt in range(3):
    wait_for(lambda: time_before_observation() > QUALIFICATION_SECONDS + 90, "no complete handoff window on the accepted fleet")
    parents = capture.parents()
    try:
        fixture = subprocess.run(["/usr/bin/unshare", "--mount", "--net", "--propagation", "private",
                                  "/bin/sh", "-ec", 'mount --bind "$1" "$2"; shift 2; exec "$@"', "fixture",
                                  str(inert_lock), lock, *handoff, "qualify"],
                                 timeout=QUALIFICATION_SECONDS, text=True, capture_output=True)
    except subprocess.TimeoutExpired as error:
        for output, stream in ((error.stdout, sys.stdout), (error.stderr, sys.stderr)):
            if output:
                print(output.decode(errors="replace") if isinstance(output, bytes) else output,
                      end="", file=stream, flush=True)
        raise
    print(fixture.stdout, end="", flush=True)
    print(fixture.stderr, end="", file=sys.stderr, flush=True)
    if fixture.returncode and transient_manager_read(fixture.stderr) and attempt < 2:
        time.sleep(4)
        continue
    fixture.check_returncode()
    qa = json.loads(fixture.stdout.strip().splitlines()[-1])
    need(qa["fits"], "epoch 166 real envelope refuses the successor launch")
    if parents == capture.parents():
        break
else:
    raise RuntimeError("epoch 166 writer parents changed during private qualification")
wait_for(lambda: time_before_observation() > 650, "no qualified cutover and release window")
need(parents == capture.parents(), "epoch 166 writer changed after private qualification")
proof = qa["qualification"]
issued = execute([*handoff, "issue", proof["path"], proof["sha256"]], timeout=480)
cutover = issued["cutover"]
need(cutover == reference(cutover["path"]), "issued epoch 166 cutover source changed")
until = time.monotonic() + 270
while True:
    ready = issued["ready"]
    need(read(ready)["fleet"] == capture.latest_fleet(), "epoch 166 issued fleet changed before cutover")
    outcome = subprocess.run([*python, cutover["path"], "--cutover", ready["path"]],
                             text=True, capture_output=True, timeout=420)
    print(outcome.stdout, end="", flush=True)
    if outcome.returncode == 0:
        break
    if "BlockingIOError" not in outcome.stderr or time.monotonic() >= until:
        print(outcome.stderr, file=sys.stderr, end="", flush=True)
        outcome.check_returncode()
    time.sleep(3)
for attempt in range(2):
    wait_for(lambda: time_before_observation() > 345, "no live epoch 166 guarded release window")
    launch_fleet = capture.latest_fleet()
    outcome = subprocess.run([*python, str(source / "start_capture.py"), *flags],
                             capture_output=True, text=True, timeout=650)
    print(outcome.stdout, end="", flush=True)
    print(outcome.stderr, end="", file=sys.stderr, flush=True)
    if outcome.returncode == 0:
        result = json.loads(outcome.stdout.strip().splitlines()[-1])
        need("grant" in result and len(result["iid"]) == 32, "epoch 166 launch exited without a grant")
        break
    prestart = scope.state / "PRESTART_QUOTE.json"
    if (attempt == 0 and not prestart.exists() and outcome.stderr.rstrip().endswith(
            "ValueError: epoch 166 release reached the observation cutoff before prestart")):
        wait_for(lambda: capture.latest_fleet() != launch_fleet, "no accepted fleet after the release cutoff")
    else:
        outcome.check_returncode()
