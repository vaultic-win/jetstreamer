"""Launch only the sealed short epoch 169 repair after shared enrollment."""
import argparse
import ast
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bridge169_launch as bridge
import repair169_cadence as observer
from bridge169_enrollment import capture, deployed
from capture_enrollment_runtime import read, stable
from following_prepare import git, need, reference, save
from repair169_preflight import REGISTRY

REPO = HERE.parents[1]
STATE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v1")
TOOLS = STATE / "guard-tools-v3"
TOOL = TOOLS / "epoch169-bridge-admission"
SEAL_SHA = "12423a2875eaf1e24c39edf4162bac49569b2c715d4305a2e42c804e211e9906"
UNIT = observer.UNIT
GUARD = UNIT.replace("-qualify-", "-guard-", 1)
TIMER = GUARD.removesuffix(".service") + ".timer"
CLOSE = "horizon-bridge-terminal-169-repair-73231504-20261203-v1.service"
ADAPTER = "repair169_cadence.py"
KEY = "epoch169_short_repair_observer"
ALIAS = Path("/run/horizon-169-repair-73231504-v1")
RUN = Path("/home/sol/.jetstreamer-private/epoch169-repair-73231504-replay-20261203-v1")
GOAL = RUN / "v158"
PRIVATE_ROOT = RUN / ".jetstreamer-private"
SCRATCH = RUN.with_suffix(".scratch.ext4")
MOUNT = Path("/run/horizon169_repair73231504_mount/scratch")
IMAGE_BYTES = 44 << 30
FEATURE = "epoch169-short-repair"


def select_retry():
    global STATE, TOOLS, TOOL, SEAL_SHA, UNIT, GUARD, TIMER, CLOSE, ADAPTER, KEY
    global ALIAS, RUN, GOAL, PRIVATE_ROOT, SCRATCH, MOUNT, FEATURE
    STATE = STATE.with_name("epoch169-repair-73231504-20261203-v2")
    TOOLS = STATE / "guard-tools-v3"
    TOOL = TOOLS / "epoch169-bridge-admission"
    SEAL_SHA = "d5085596fb8b50b63e029737c1662cde85a6bae58c2115dccbf339c19461d42f"
    UNIT = "horizon-qualify-169-repair-73231504-20261203-v2.service"
    GUARD = UNIT.replace("-qualify-", "-guard-", 1)
    TIMER = GUARD.removesuffix(".service") + ".timer"
    CLOSE = "horizon-bridge-terminal-169-repair-73231504-20261203-v2.service"
    ADAPTER = "repair169_retry_cadence.py"
    KEY = "epoch169_short_repair_retry_observer"
    ALIAS = Path("/run/horizon-169-repair-73231504-v2")
    RUN = RUN.with_name("epoch169-repair-73231504-replay-20261203-v2")
    GOAL = RUN / "v158"
    PRIVATE_ROOT = RUN / ".jetstreamer-private"
    SCRATCH = RUN.with_suffix(".scratch.ext4")
    MOUNT = Path("/run/horizon169_repair73231504_v2_mount/scratch")
    FEATURE = "epoch169-short-repair-retry"


def exact_tools():
    seal, _ = stable(TOOLS / "deployment-seal-receipt.json", SEAL_SHA)
    admission, _ = stable(deployed.sealed_member(seal, TOOL.name), executable=True)
    guard, _ = stable(deployed.sealed_member(seal, "guard"), executable=True)
    build = read(stable(deployed.sealed_member(seal, "BUILD.json"))[0])
    need(admission["path"] == str(TOOL) and guard["path"] == str(TOOLS / "guard")
         and build["feature"] == FEATURE
         and build["artifacts"] == {TOOL.name: admission["sha256"], "guard": guard["sha256"]},
         "short repair build does not bind both sealed binaries")
    git(REPO, "merge-base", "--is-ancestor", build["source"], "origin/account-updates")
    for path, digest in build["local_sources"].items():
        need(sha256(git(REPO, "show", f"{build['source']}:{path}")).hexdigest() == digest,
             "sealed short repair build differs from its published source " + path)
    return seal, admission, guard


def operator_pin(adapter):
    body = ast.parse(adapter.read_text(), filename=str(adapter))
    matches = [node.value for node in body.body if isinstance(node, ast.Assign)
               and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
               and node.targets[0].id == "OPERATOR"]
    need(len(matches) == 1, "short repair adapter lacks one sealed operator binding")
    return ast.literal_eval(matches[0])


def enrolled(provider, owner, admission):
    provider_adapter = deployed.sealed_member(provider, ADAPTER)
    active = read(owner)
    ready = read(active["ready"])
    writer_adapter = deployed.sealed_member(ready["package"], ADAPTER)
    provider_pin = reference(provider_adapter)
    writer_pin = reference(writer_adapter)
    need(ready[KEY] == writer_pin and provider_pin["sha256"] == writer_pin["sha256"]
         and operator_pin(provider_adapter) == operator_pin(writer_adapter) == admission
         and active["new"]["program"] == str(Path(ready["package"]["path"]).parent / "status_cycle.py")
         and active["producer_mutations"] is False,
         "current provider and writer disagree about the short repair operator")


def quote(scope_sha, held=False):
    """Read a fresh native fit from the active paired provider and writer."""
    _, admission, _ = exact_tools()
    provider, owner = deployed.current()
    enrolled(provider, owner, admission)
    return native_price(scope_sha, provider, owner, deployed.latest_fleet(), held)


def native_price(scope_sha, provider, owner, head, held=False):
    native = deployed.native_quote(provider)
    whole, disk = native["whole"], native["disk"]
    need(whole["package"] == provider and whole["writer"] == owner and whole["fleet"] == head,
         "different native capacity, cadence or fleet")
    cpu = deployed.cpu_headroom(
        whole, candidate_unit="already-capped" if held else UNIT,
        candidate_micros=0 if held else 3_000_000,
    )
    stage = "post-guard" if held else "projection"
    periodic = capture.periodic_guards(disk, GUARD, stage)
    stable_caps = capture.stable_cpu_owners(cpu["native_caps"], periodic)
    for name, guard in periodic.items():
        cpu["guarded_and_prepared_micros"] += guard["quota"] - cpu["native_caps"].get(name, (0, 0))[1]
    cpu["periodic_guard_bindings"] = periodic
    result = json.loads(bridge.cmd(
        TOOL, "quote-held" if held else "quote", scope_sha,
        value=json.dumps(dict(roster=whole, physical=disk, cpu=cpu,
                              scope=dict(path=str(STATE / "SCOPE.json"), sha256=scope_sha))),
        timeout=40,
    ))
    need(result["unit"] == UNIT and result["range"] == observer.RANGE
         and result["provider"] == provider and result["writer"] == owner and result["fleet"] == head
         and result["publication_authorized"] is False and result["resource_credit_bytes"] == 0
         and deployed.current() == (provider, owner) and deployed.latest_fleet() == head
         and capture.periodic_guards(disk, GUARD, stage) == periodic
         and capture.stable_cpu_owners(deployed.native_limits(), periodic) == stable_caps,
         "native enrollment, fleet, or quotas changed during the short repair fit")
    return result


def project_argv(argv, mount_unit):
    exact_mount = f"--property=MountImages={SCRATCH}:{GOAL / 'scratch'}:rw,nosuid,nodev,exec"
    index = argv.index("--")
    need(argv.count("--") == argv.count(exact_mount) == 1
         and argv[:index].count(f"--unit={UNIT}") == 1
         and argv[:index].count(f"--property=OnSuccess={CLOSE}") == 1
         and argv[:index].count(f"--property=ReadWritePaths={PRIVATE_ROOT}") == 1
         and argv[index + 1:index + 3] == [str(ALIAS / "admission"), "hold"],
         "native launch argv changed or widens the short repair")
    prefix = [arg for arg in argv[:index] if arg != exact_mount]
    prefix.extend((
        f"--property=BindPaths={MOUNT}:{GOAL / 'scratch'}:norbind",
        f"--property=BindsTo={mount_unit}",
        f"--property=After={mount_unit}",
    ))
    # PID 1 configures the alias mount before env resolves the executable.
    return [*prefix, "--", "/usr/bin/env", "--", *argv[index + 1:]]


def check():
    seal, admission, guard = exact_tools()
    native = json.loads(bridge.cmd(TOOL, "static-plan"))
    raw_scope = bridge.cmd(TOOL, "scope").encode()
    profile = native["profile"]
    need(sha256(raw_scope).hexdigest() == native["scope_sha256"]
         and json.loads(raw_scope) == native["scope"]
         and profile["unit"] == UNIT and profile["range"] == observer.RANGE
         and Path(profile["archive"]).parent == GOAL
         and profile["scratch"]["bytes"] == IMAGE_BYTES
         and not native["replay_launch_authorized"] and not native["publication_authorized"],
         "different short repair static scope")
    if os.path.lexists(STATE / "SCOPE.json"):
        stable(STATE / "SCOPE.json", native["scope_sha256"])
    mount_unit = bridge.cmd("/usr/bin/systemd-escape", "--path", "--suffix=mount", MOUNT).strip()
    argv = project_argv(native["argv"], mount_unit)
    return native, raw_scope, {
        "seal": seal, "admission": admission, "guard": guard,
        "scope_sha256": native["scope_sha256"], "profile": profile,
        "projected_argv": argv, "mount_unit": mount_unit,
        "read_only": True, "production_started": False,
    }


def root_directory(path, mode, *, owner=(0, 0)):
    try:
        path.mkdir(mode=mode)
    except FileExistsError:
        pass
    else:
        os.chown(path, *owner, follow_symlinks=False)
        path.chmod(mode)
    meta = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISDIR(meta.st_mode)
         and (meta.st_uid, meta.st_gid, stat.S_IMODE(meta.st_mode)) == (*owner, mode),
         "unexpected work directory " + str(path))


def prepare(native, raw_scope):
    root_directory(RUN, 0o700, owner=(1001, 1003))
    root_directory(GOAL, 0o700, owner=(1001, 1003))
    bridge.prepare_private_root(private_root=PRIVATE_ROOT, goal=GOAL)
    for folder in (GOAL / "tmp", GOAL / "scratch", GOAL / "compact-indexes",
                   GOAL / "compact-indexes/168", GOAL / "compact-indexes/169"):
        root_directory(folder, 0o700, owner=(1001, 1003))
        need(not any(folder.iterdir()) or folder.name == "compact-indexes",
             "existing content below short repair root " + str(folder))
    need(not any(os.path.lexists(GOAL / name) for name in
                 ("epoch-169-through-73238440.jet", "epoch-169-through-73238440.jet.segment.json",
                  "epoch-169-through-73238440.jet.sha256", "genesis.bin")),
         "new repair root already has production data")
    root_directory(STATE / "barrier", 0o755)
    root_directory(STATE / "guard-receipts", 0o700)
    root_directory(STATE / "projection", 0o755)
    need(not any((STATE / "barrier").iterdir()) and not any((STATE / "guard-receipts").iterdir()),
         "preexisting short repair barrier or guard samples")
    for key, name in (("prefix", "RETAINED_FULL_POH.json"), ("bootstrap", "BOOTSTRAP_PROOF.json")):
        proof = native["scope"][key]
        _, raw = stable(proof["path"], proof["sha256"])
        bridge.install(STATE / "projection" / name, raw, 0o444)
    bridge.install(STATE / "epoch-hashes-169-bridge.txt", REGISTRY, 0o444)
    scope = bridge.install(STATE / "SCOPE.json", raw_scope, 0o444)
    need(scope["sha256"] == native["scope_sha256"], "staged short repair scope changed")
    return scope


def require_published():
    revision = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for name in ("repair169_launch.py", "repair169_cadence.py", "bridge169_launch.py",
                 "bridge169_enrollment.py", "repair169_preflight.py", CLOSE):
        path = HERE / name
        need(git(REPO, "show", f"{revision}:{path.relative_to(REPO)}") == path.read_bytes(),
             "unpublished short repair launcher input " + name)
    return revision


def run():
    revision = require_published()
    with bridge.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        provider, owner = deployed.current()
        fleet = deployed.latest_fleet()
        native, raw, checked = check()
        enrolled(provider, owner, checked["admission"])
        timer = read(fleet)["sole_next_timer"]
        deadline = bridge.systemd(timer, "NextElapseUSecRealtime")["NextElapseUSecRealtime"]
        need(int(bridge.cmd("/usr/bin/date", "-d", deadline, "+%s")) - time.time() > 435,
             "current fleet observation is too close for the guarded turnover")
        need(not os.path.lexists(SCRATCH) and all(not os.path.lexists(STATE / marker) for marker in
                 ("BOOKING.json", "GRANT.json", "LAUNCH_INTENT.json", "barrier/allow")),
             "short epoch 169 replay is already staged or booked")
        for name in (UNIT, GUARD, TIMER):
            row = bridge.systemd(name, "ActiveState", "ControlGroup", "Job")
            need(row["ActiveState"] == "inactive" and not row.get("ControlGroup") and not row["Job"],
                 "short repair service has another owner")
        scope = prepare(native, raw)
        mount_unit, mount = bridge.mount_fragment(mount=MOUNT, image=SCRATCH)
        terminal = bridge.install(Path("/run/systemd/system") / CLOSE, (HERE / CLOSE).read_bytes(), 0o644)
        bridge.cmd("/usr/bin/systemctl", "daemon-reload", timeout=45)
        need(bridge.systemd(CLOSE, "LoadState", "FragmentPath") ==
             dict(LoadState="loaded", FragmentPath=terminal["path"])
             and bridge.systemd(mount_unit, "LoadState", "FragmentPath", "ActiveState") ==
             dict(LoadState="loaded", FragmentPath=mount["path"], ActiveState="inactive")
             and bridge.systemd(timer, "NextElapseUSecRealtime")["NextElapseUSecRealtime"] == deadline,
             "short repair preparation changed a unit or cadence")
        priced = quote(scope["sha256"])
        need(priced["fits"] and priced["fleet"] == fleet
             and (priced["provider"], priced["writer"]) == (provider, owner),
             "short repair does not fit the current enrolled fleet")
        booking = save(STATE / "BOOKING.json", priced)
        image = bridge.provisioning(image=SCRATCH, goal=GOAL, image_bytes=IMAGE_BYTES)
        launch = json.loads(bridge.cmd(TOOL, "launch-plan", booking["sha256"]))
        need(deployed.current() == (provider, owner) and deployed.latest_fleet() == fleet
             and launch["fleet"] == fleet and (launch["provider"], launch["writer"]) == (provider, owner)
             and launch["argv"] == native["argv"],
             "native short repair launch changed after booking")
        argv = project_argv(launch["argv"], mount_unit)
        intent = save(STATE / "LAUNCH_INTENT.json", dict(
            booking=booking, image=image, argv=argv, terminal_unit=terminal, mount_unit=mount,
            source_revision=revision, canonical_publication_authorized=False,
        ))
        bridge.start_and_release(
            argv, read(fleet)["authenticated_inventory"], booking, scope, fleet, intent,
            (str(TOOL), checked["guard"]), state=STATE, unit=UNIT,
            quote_held=lambda: quote(scope["sha256"], held=True),
        )


def main():
    need(os.geteuid() == 0, "use the operator of the protected short repair state")
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retry", action="store_true")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--quote", action="store_true")
    action.add_argument("--launch", action="store_true")
    options = parser.parse_args()
    if options.retry:
        select_retry()
    if options.launch:
        run()
    elif options.quote:
        scope, _ = stable(STATE / "SCOPE.json")
        print(json.dumps(quote(scope["sha256"]), indent=2))
    else:
        print(json.dumps(check()[2], indent=2))


if __name__ == "__main__":
    main()
