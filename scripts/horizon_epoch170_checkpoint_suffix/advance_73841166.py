"""Issue the isolated epoch 170 qualification and advance the guarded replay."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from following_prepare import git, need, read, reference, save
import receiver_73841166 as observer
import stage_adjacent_hourly170 as stage

PYTHON = ["/usr/bin/python3", "-IB"]
TURNOVER = HERE.parents[1].with_name("turnover-source-v5")
ACTION = TURNOVER / "scripts/horizon_epoch170_checkpoint_suffix/stage_73807326.py"


def command(*argv):
    result = subprocess.run(argv, stdout=subprocess.PIPE, text=True)
    print(result.stdout, end="", flush=True)
    result.check_returncode()
    return json.loads(result.stdout.strip().splitlines()[-1])


def find_qualification(scope, provider, owner, observer):
    price = read(reference(Path(provider["path"]).with_name("SOURCE.json")))
    for path in sorted(observer.route.PREPARATION.glob("REGISTRATION_*.json"), reverse=True):
        pin = reference(path)
        proof = read(pin)
        if (proof["scope"] == scope and proof["previous_writer"] == owner
                and (proof["previous_price"] == provider or (
                    price.get(observer.READY) == scope and proof["previous_price"] == price["prior_shared_price"]))):
            return pin
    return None


def latest_fleet(root):
    return reference(max(root.parent.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                         key=lambda path: path.stat().st_mtime_ns))


def activate(cutover, proposal, version, scope, observer):
    command = [*PYTHON, str(cutover), "--cutover", proposal["path"]]
    for attempt in range(3):
        result = subprocess.run(command, stderr=subprocess.PIPE, text=True)
        busy = (result.returncode != 0 and "fcntl.LOCK_EX | fcntl.LOCK_NB" in result.stderr
                and "BlockingIOError: [Errno 11] Resource temporarily unavailable" in result.stderr)
        if not busy or attempt == 2:
            break
        with observer.route.restore.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
    print(result.stderr, end="", file=sys.stderr, flush=True)
    if result.returncode == 0:
        return
    active = cutover.parent.parent / f"FAILED166_CADENCE_V{version}_ACTIVE.json"
    missing = f"FileNotFoundError: [Errno 2] No such file or directory: '{active}'"
    if missing not in result.stderr.splitlines():
        result.check_returncode()
    deadline = time.monotonic() + 45
    while not active.is_file() and time.monotonic() < deadline:
        time.sleep(0.25)
    _, _, _, observed_version, _, owner, running, _ = stage.current(scope["sha256"], observer.route)
    need(observed_version == version and owner == reference(active)
         and running["ready"]["sha256"] == proposal["sha256"]
         and read(running["ready"])[observer.READY] == scope, "writer activation did not settle on the proposed scope")


def advance(observer=observer, action=ACTION, driver=Path(__file__)):
    route = observer.route
    root = route.ROOT
    repo = HERE.parents[1]
    rev = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for path in {Path(__file__), driver}:
        path = path.resolve()
        need(git(repo, "show", rev + ":" + str(path.relative_to(repo))) == path.read_bytes(),
             "unpublished epoch 170 continuation source: " + path.name)
    scope = reference(observer.INTERFACE)
    _, _, price, version, _, owner, active, _ = stage.current(scope["sha256"], route)
    package_dir = root / "operator-v1"
    ready = read(active["ready"])
    if ready.get(observer.READY) != scope:
        proof = find_qualification(scope, price, owner, observer)
        if proof is None:
            return dict(scope=scope, waiting_for="isolated registration")
        binding = read(proof)
        args = (proof["path"], proof["sha256"])
        def issue(mode, source):
            return command(*PYTHON, str(action), "--bootstrap-slot", str(route.SLOTS[0]), mode,
                           source["sha256"], owner["sha256"], *args)
        if price == binding["previous_price"]:
            price = issue("price", price)
        writer = issue("writer", price)
        issue("operator", price)
        directory = Path(writer["path"]).parent
        head = latest_fleet(root)
        proposal = command(*PYTHON, str(directory / "status_cycle.py"), f"--check-v{version+1}-handoff",
                           head["path"], head["sha256"])
        need(proposal["old_owner"] == owner and proposal["package"] == writer and proposal[observer.READY] == scope,
             "different live writer handoff")
        proposal_ref = save(root / f"V{version+1}_PROPOSED_{head['sha256'][:16]}.json", proposal)
        cutover = directory / f"cutover{version+1}.py"
        member, = (row for row in read(writer)["members"] if row["name"] == cutover.name)
        need(reference(cutover)["sha256"] == member["sha256"], "changed staged cutover")
        activate(cutover, proposal_ref, version + 1, scope, observer)
    operator = reference(package_dir / "deployment-seal-receipt.json")
    members = {row["name"]: row["sha256"] for row in read(operator)["members"]}
    dispatch = package_dir / "continuation_dispatch.py"
    progress = package_dir / "continuation_progress.py"
    for path in (dispatch, progress):
        need(reference(path)["sha256"] == members[path.name], "changed guarded continuation operator")
    command(*PYTHON, str(dispatch), "advance")
    return command(*PYTHON, str(progress), "observe")


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "run as the checkpoint evidence owner")
    os.umask(0o077)
    print(json.dumps(advance(), sort_keys=True), flush=True)
