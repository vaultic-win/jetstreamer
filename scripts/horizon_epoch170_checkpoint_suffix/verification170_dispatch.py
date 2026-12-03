"""Derive, qualify and book the existing sealed epoch 170 verifier."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch147_bounded_entry")]
from closed_successor import persist
from following_prepare import need, read, save
from mixed_assembly170_enrollment import (
    HOME, PRICES, PRIVATE, current, cpu_headroom, latest_fleet, native_limits, native_quote,
)
from qualify_enrollment import materialize, overlay, signature
from registration_provider import package, propagate_member_hashes
import verification170_roster as roster

RT = PRICES.parent
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
SEAL = RT / "epoch170-private-mixed-assembly-20261202-v1/verification-tools-v2/deployment-seal-receipt.json"
ARCHIVE = PRIVATE / "epoch170-private-mixed-assembly-20261202-v1/output/epoch-170.private-v5.jet"
REPOSITORY = "/home/sol/workspace/jetstreamer"
SOURCE_TREE = HERE.parent.parent
SOURCE = "scripts/horizon_epoch170_checkpoint_suffix/" + Path(__file__).name
BOOKING_SECONDS = 180
EVIDENCE_FILE_LIMIT = 4 << 20


def output(argv, *, timeout=35):
    return subprocess.check_output(argv, timeout=timeout)


def result(argv, *, timeout=35):
    return json.loads(output(argv, timeout=timeout))


def git(directory, *args):
    return output(["/usr/bin/git", "-c", f"safe.directory={directory}", "-C", str(directory), *args])


def source_revision(production):
    if production:
        commit = git(REPOSITORY, "rev-parse", "refs/remotes/origin/account-updates").decode().strip()
        need(git(REPOSITORY, "show", f"{commit}:{SOURCE}") == Path(__file__).read_bytes(),
             "publish this exact verifier dispatcher before enrolling or launching it")
    else:
        commit = git(SOURCE_TREE, "rev-parse", "HEAD").decode().strip()
    return dict(commit=commit, operator_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


def member(seal, name, *, document=True):
    _, receipt = roster.reference(Path(seal["path"]), seal)
    root = Path(seal["path"]).parent
    need(receipt["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
         and receipt["destination"] == str(root) and Path(name).name == name,
         "different sealed program package")
    item, = (x for x in receipt["members"] if x["name"] == name)
    path = root / name
    pin = dict(path=str(path), sha256=item["sha256"])
    _, data = roster.reference(path, pin, document=document)
    info = path.lstat()
    need(info.st_size == item["bytes"] and stat.S_IMODE(info.st_mode) == int(item["mode"], 8),
         "different sealed program membership")
    return pin, data


def deployment():
    seal, _ = roster.reference(SEAL)
    exe, _ = member(seal, "verification170", document=False)
    module, _ = member(seal, "verification170_roster.py", document=False)
    _, source = member(seal, "SOURCE.json")
    need(sha256(Path(roster.__file__).read_bytes()).hexdigest() == module["sha256"]
         and source["physical_projection_admission"] == roster.ADMISSION
         and source["binary"]["sha256"] == exe["sha256"],
         "registration, executable or admission differs from the qualified scanner package")
    return seal, exe


def derive(parent, writer, source):
    seal, executable = deployment()
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", root.name)[1])
    destination = root.with_name(f"issued-price-v{version + 1}")
    original = package(parent)
    old = {name: data for name, (data, _) in original.items() if name.endswith(".py")}
    files = {name: (data.replace(bytes(root), bytes(destination)) if name.endswith(".py") else data, mode)
             for name, (data, mode) in original.items() if name != "SHA256SUMS"}
    roster.integrate(files)
    # Fold the exact evidence reservation into the physical guard calculation as well.
    name = "compiler_funding_146.py"
    raw, mode = files[name]
    entry = b"    writes = helper['named_writes'](whole)\n"
    need(raw.count(entry) == 1, "different physical funding integration point")
    files[name] = raw.replace(entry, entry + b'''    verification = whole.get("private_verification170")
    if verification:
        need("private_verification170" not in writes and verification["evidence_bytes"] == 16 << 20,
             "different epoch 170 physical evidence booking")
        writes["private_verification170"] = verification["evidence_bytes"]
'''), mode
    propagate_member_hashes(old, files)
    ledger = json.loads(files["SOURCE.json"][0])
    ledger.update(prior_shared_price=parent, private_verification170_writer=writer,
                  private_verification170_source=source, private_verification170_seal=seal,
                  private_verification170_executable=executable)
    files["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (data, _) in files.items():
        if name.endswith(".py"):
            compile(data, str(destination / name), "exec")
    return destination, files


def active_writer(pin):
    path = Path(pin["path"])
    before = path.lstat()
    data = read(pin)
    after = path.lstat()
    need(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode) == 0o600
         and before.st_uid == before.st_gid == 0 and before.st_nlink == 1
         and (before.st_dev, before.st_ino, before.st_ctime_ns)
         == (after.st_dev, after.st_ino, after.st_ctime_ns), "different native writer receipt")
    return data


def writer_identity(pin):
    active = active_writer(pin)
    ready_pin = active["ready"]
    _, ready = roster.reference(Path(ready_pin["path"]), ready_pin)
    native = active["new"]
    pid = Path("/proc") / str(native["pid"])
    # Retain the sole existing cadence. No writer package or manager state changes.
    state = manager(native["unit"])
    need(active["producer_mutations"] is False and state["InvocationID"] == native["invocation_id"]
         and int(state["MainPID"]) == native["pid"]
         and (pid / "cgroup").read_text().strip() == "0::" + state["ControlGroup"]
         and reference_command(pid, native["program"])
         and Path(ready["package"]["path"]).parent == Path(native["program"]).parent,
         "different native cadence owner")
    lock = native["lock"]
    held = (pid / "fd" / str(lock["fd"])).stat()
    named = Path(lock["path"]).stat()
    need((held.st_dev, held.st_ino) == (named.st_dev, named.st_ino)
         == (lock["device"], lock["inode"]), "the cadence owner lost its original consumer lock")
    return native


def matching_147(provider, writer):
    _, ledger = member(provider, "SOURCE.json")
    active = active_writer(writer)
    _, ready = roster.reference(Path(active["ready"]["path"]), active["ready"])
    need(ledger["production147_profile"] == ready["production147_profile"],
         "wait for the epoch 147 price and cadence handoff to agree")


def reference_command(pid, program):
    return os.fsencode(program) in (pid / "cmdline").read_bytes().split(b"\0")


def manager(unit=roster.UNIT):
    argv = ["/usr/bin/systemctl", "show", "--all", "-p",
            "Id,LoadState,ActiveState,MainPID,ControlPID,ControlGroup,InvocationID,Job", unit]
    reply = subprocess.run(argv, capture_output=True, text=True, timeout=12, check=False)
    need(reply.returncode in (0, 4), f"could not read the native unit {unit}: {reply.stderr.strip()}")
    state = dict(line.split("=", 1) for line in reply.stdout.splitlines() if "=" in line)
    need(state.get("Id") == unit, "different native unit identity")
    return state


def controlled():
    m = roster.ROOT.lstat()
    need(roster.ROOT.resolve(strict=True) == roster.ROOT and stat.S_ISDIR(m.st_mode)
         and m.st_uid == m.st_gid == 0 and stat.S_IMODE(m.st_mode) == 0o700
         and m.st_dev == HOME.stat().st_dev,
         "different campaign verification directory")


def new_booking(exe):
    roster.ROOT.mkdir(mode=0o700, exist_ok=True)
    controlled()
    state = manager()
    need(roster.vacant(state), "the epoch 170 verification unit is still live or in transition")
    previous = roster.booking()
    if previous:
        old, attempt = previous
        scan = attempt / "SCAN.json"
        if scan.is_file():
            pin, _ = roster.reference(scan)
            return None, result([exe["path"], "review", pin["path"], pin["sha256"]])
        need(time.time() > old["valid_until"], "a current epoch 170 booking is already held")
        old_file = roster.ROOT / "BOOKING.json"
        persist(attempt / "EXPIRED_BOOKING.json", old_file.read_bytes())
        old_file.unlink()
    attempt = roster.ROOT / f"attempt-{time.time_ns()}"
    attempt.mkdir(mode=0o700)
    view = attempt / "view"
    view.mkdir(mode=0o700)
    persist(view / "epoch-170.jet", b"")
    scope = save(attempt / "SCOPE.json", result([exe["path"], "scope"]))
    issued = int(time.time())
    booking = dict(schema="horizon-170-private-current-verification-booking-v1",
                   unit=roster.UNIT, attempt=attempt.name, scope=scope, deployment=exe,
                   issued_at=issued, valid_until=issued+BOOKING_SECONDS, publication_authorized=False)
    save(roster.ROOT / "BOOKING.json", booking)
    return attempt, booking


def launch_argv(attempt, admission, exe):
    target = attempt / "view/epoch-170.jet"
    for path in (attempt, target, ARCHIVE):
        need(not set(str(path)).intersection(": %\t\r\n"), "unsafe path in the systemd projection")
    props = (
        "User=root", "Group=root", "CPUQuota=100%", "CPUQuotaPeriodSec=100ms",
        "MemoryMax=2G", "MemorySwapMax=0", "TasksMax=96",
        "Nice=15", "CPUWeight=10", "IOWeight=10", "RuntimeMaxSec=48h",
        "Restart=no", "KillMode=control-group", "UMask=0077", "LimitCORE=0", "LimitFSIZE=4M",
        "PrivateNetwork=yes", "PrivateMounts=yes", "PrivateTmp=yes", "ProtectSystem=strict",
        "ProtectHome=read-only", "NoNewPrivileges=yes", "StandardOutput=journal", "StandardError=journal",
        f"ReadWritePaths={attempt}", f"BindReadOnlyPaths={ARCHIVE}:{target}",
    )
    return ["/usr/bin/systemd-run", "--quiet", "--collect", "--service-type=exec", f"--unit={roster.UNIT}",
            f"--slice={roster.SLICE.name}", "--setenv=RUST_MIN_STACK=67108864",
            "--setenv=TOKIO_WORKER_THREADS=1", *(f"--property={p}" for p in props),
            "--", exe["path"], "run", admission["path"], admission["sha256"]]


def physical_fit(whole, disk, cpu, available_home):
    legacy = dict(fits=whole["fits"], home_margin=whole["home_margin"], ram_margin=whole["ram_margin"])
    need(legacy["fits"] is (legacy["home_margin"] >= 0 and legacy["ram_margin"] >= 0),
         "native roster has an additional admission constraint")
    cpu_fields = ("logical_cpus", "worst_busy_micros", "guarded_and_prepared_micros", "candidate_micros")
    cpu = {name: cpu[name] for name in cpu_fields}
    need(cpu["candidate_micros"] == roster.CPU, "wrong verification CPU reservation")
    margin = dict(home=min(whole["available_home"], available_home) - disk["required"],
                  ram=legacy["ram_margin"],
                  cpu=cpu["logical_cpus"]*1_000_000 - cpu["worst_busy_micros"]
                  - cpu["guarded_and_prepared_micros"] - cpu["candidate_micros"])
    return dict(schema=roster.PROJECTION, fits=min(margin.values()) >= 0, margin=margin,
                legacy=legacy, observed_home=available_home, disk=disk, cpu=cpu)


def quote_booking(provider, writer, attempt, booking):
    predecessor = latest_fleet()
    native = native_quote(provider)
    whole, disk = native["whole"], native["disk"]
    expected = roster.reservation(booking, attempt, "booked")
    need(whole["package"] == provider and whole["writer"] == writer and whole["fleet"] == predecessor
         and whole[roster.FIELD] == expected and not whole["resource_credit_bytes"]
         and disk["writes"][roster.FIELD] == roster.EVIDENCE,
         "native roster omitted the exact verification reservation")
    cpu = cpu_headroom(whole, candidate_unit=roster.UNIT, candidate_micros=roster.CPU)
    available = os.statvfs(HOME)
    fit = physical_fit(whole, disk, cpu, available.f_bavail * available.f_frsize)
    compiler, _ = member(provider, "compiler_funding_146.py", document=False)
    need(current() == (provider, writer) and latest_fleet() == predecessor
         and native_limits() == cpu["native_caps"] and roster.vacant(manager())
         and booking["issued_at"] <= time.time() <= booking["valid_until"],
         "provider, writer, fleet, owners or booking changed before epoch 170 admission")
    return whole, dict(fit, fleet=predecessor, provider=provider, writer=writer,
                       physical_compiler=compiler, claim=expected)


def admit(attempt, booking, whole, quote):
    need(quote["fits"], "epoch 170 verification does not fit: " + repr(quote["margin"]))
    data = (json.dumps(whole, separators=(",", ":")) + "\n").encode()
    need(len(data) <= EVIDENCE_FILE_LIMIT, "whole roster exceeds the scanner evidence limit")
    path = attempt / "ROSTER.json"
    persist(path, data)
    pin, _ = roster.reference(path)
    return save(attempt / "ADMISSION.json", dict(
        schema=roster.ADMISSION,
        unit=roster.UNIT, output=str(attempt), scope=booking["scope"], deployment=booking["deployment"],
        issued_at=booking["issued_at"], valid_until=booking["valid_until"], whole_roster=pin,
        canonical_writes=False, publication_authorized=False, quote=quote,
    ))


def quote_under_lock():
    provider, writer = current()
    matching_147(provider, writer)
    seal, exe = deployment()
    _, source = member(provider, "SOURCE.json")
    operator = source_revision(True)
    need(source["private_verification170_seal"] == seal
         and source["private_verification170_executable"] == exe
         and source["private_verification170_source"]["operator_sha256"] == operator["operator_sha256"],
         "enroll this verifier in the current native price")
    return provider, writer, exe


def lock_file():
    f = LOCK.open("rb")
    m = os.fstat(f.fileno())
    need(LOCK.resolve(strict=True) == LOCK and stat.S_ISREG(m.st_mode)
         and m.st_uid == 0 and m.st_nlink == 1 and not m.st_mode & 0o022,
         "different shared operation lock")
    fcntl.flock(f, fcntl.LOCK_EX)
    named = LOCK.lstat()
    need((m.st_dev, m.st_ino) == (named.st_dev, named.st_ino), "shared operation lock was replaced")
    return f


def private_rehearsal(parent, writer):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt")
         and not os.path.samefile("/proc/self/ns/net", "/proc/1/ns/net"),
         "the booking fixture requires private mount and network namespaces")
    tmp = Path("/tmp")
    subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=256M,noswap,nodev,nosuid,mode=0700",
                    "tmpfs", tmp], check=True)
    need(current() == (parent, writer), "the rehearsal parents changed")
    matching_147(parent, writer)
    before = writer_identity(writer)
    # Project only the verifier's empty booking root. Overlaying PRIVATE changes
    # the device IDs of retained replay roots and invalidates their native custody.
    roster.ROOT.mkdir(mode=0o700, exist_ok=True)
    controlled()
    need(not any(roster.ROOT.iterdir()), "a live verification booking already exists")
    with tempfile.TemporaryDirectory(prefix="verification170-fixture-", dir=HERE) as folder:
        overlay(PRICES, tmp)
        subprocess.run(["/usr/bin/mount", "--bind", folder, roster.ROOT], check=True)
        try:
            return rehearse_booking(parent, writer, before, tmp)
        finally:
            subprocess.run(["/usr/bin/umount", "-R", roster.ROOT], check=True)


def rehearse_booking(parent, writer, before, tmp):
    source = source_revision(False)
    target, files = derive(parent, writer, source)
    sealed = materialize(target, files, tmp / "provider", Path(parent["path"]).parent)
    _, exe = deployment()
    attempt, booking = new_booking(exe)
    view = attempt / "view/epoch-170.jet"
    subprocess.run(["/usr/bin/mount", "--bind", ARCHIVE, view], check=True)
    subprocess.run(["/usr/bin/mount", "-o", "remount,bind,ro", view], check=True)
    mount = (Path("/proc/self/mountinfo").read_text()).splitlines()
    need(os.path.samefile(ARCHIVE, view) and any(row.split()[4] == str(view)
         and "ro" in row.split()[5].split(",") for row in mount), "fixture projection is not the exact read-only inode")
    whole, quote = quote_booking(sealed, writer, attempt, booking)
    need(writer_identity(writer) == before, "rehearsal changed its original writer owner")
    plan = None
    if quote["fits"]:
        pin = admit(attempt, booking, whole, quote)
        plan = launch_argv(attempt, pin, exe)
        # Invoke the exact refused path outside the production cgroup, before
        # the scanner can take the serial lock, read any archive frame, or write.
        refusal = subprocess.run(plan[-4:], capture_output=True, text=True, timeout=10, check=False)
        need(refusal.returncode != 0 and "different private verification cgroup" in refusal.stderr
             and not (attempt / "STARTED.json").exists(), "the isolated booking unexpectedly entered the scanner")
    return dict(schema="horizon-170-private-verifier-rehearsal-v1", parent=parent, writer=writer,
                provider=sealed, provider_members=signature(files), source=source, quote=quote,
                archive_device=ARCHIVE.stat().st_dev, archive_inode=ARCHIVE.stat().st_ino,
                exact_read_only_projection=True, launch_argv=plan, scanner_started=False,
                publication_authorized=False)


def enroll(proof):
    operator = source_revision(True)
    _, data = roster.reference(Path(proof["path"]), proof)
    with lock_file():
        parent, writer = current()
        need(data["schema"] == "horizon-170-private-verifier-rehearsal-v1"
             and data["parent"] == parent and data["writer"] == writer
             and data["quote"]["claim"]["unit"] == roster.UNIT and data["exact_read_only_projection"]
             and data["scanner_started"] is False
             and data["source"]["operator_sha256"] == operator["operator_sha256"]
             and roster.vacant(manager()), "different or stale isolated verifier qualification")
        matching_147(parent, writer)
        native = writer_identity(writer)
        # Preserve the source revision from the byte-verified fixture. The exact
        # launcher bytes have now been independently checked on the remote branch.
        target, files = derive(parent, writer, data["source"])
        need(signature(files) == data["provider_members"] and not target.exists(),
             "the derived provider differs from the isolated result")
        destination = PRIVATE / f"anza-170-verifier-provider-{time.time_ns()}"
        sealed = materialize(target, files, destination, Path(parent["path"]).parent)
        need(current() == (sealed, writer) and writer_identity(writer) == native,
             "the native writer changed during price enrollment")
        return dict(provider=sealed, writer=writer, qualification=proof, scanner_started=False)


def launch():
    with lock_file():
        provider, writer, exe = quote_under_lock()
        writer_before = writer_identity(writer)
        attempt, booking = new_booking(exe)
        if attempt is None:
            return booking
        whole, quote = quote_booking(provider, writer, attempt, booking)
        pin = admit(attempt, booking, whole, quote)
        argv = launch_argv(attempt, pin, exe)
        need(writer_identity(writer) == writer_before and time.time() <= booking["valid_until"]
             and current() == (provider, writer) and quote["fleet"] == latest_fleet()
             and roster.vacant(manager()), "verification authorization changed before native dispatch")
        sent = subprocess.run(argv, capture_output=True, text=True, timeout=25, check=False)
        state = manager()
        pid = int(state["MainPID"])
        proc = Path("/proc") / str(pid)
        if pid > 0 and re.fullmatch(r"[0-9a-f]{32}", state["InvocationID"]):
            command = (proc / "cmdline").read_bytes().split(b"\0")
            native = [os.fsencode(arg) for arg in argv[-4:]] + [b""]
            need(command == native and (proc / "exe").samefile(exe["path"]),
                 "different PID 1 verifier command")
            pin = save(attempt / "DISPATCH.json", dict(
                admission=pin, unit=roster.UNIT, invocation=state["InvocationID"], pid=pid,
                writer=writer, provider=provider, submitted=sent.returncode, publication_authorized=False,
            ))
            need(sent.returncode == 0, "systemd reported an error after accepting the exact verifier")
            return dict(disposition="private-verifier-submitted", dispatch=pin, invocation=state["InvocationID"])
        need(sent.returncode == 0, "private verifier submission failed: " + sent.stderr.strip())
        raise ValueError("the exact verifier has no live invocation. Inspect its native startup and retained attempt")


def review():
    _, exe = deployment()
    current_booking = roster.booking()
    need(current_booking is not None, "no registered epoch 170 attempt")
    _, path = current_booking
    pin, _ = roster.reference(path / "SCAN.json")
    return result([exe["path"], "review", pin["path"], pin["sha256"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("derive")
    qa = actions.add_parser("rehearse")
    qa.add_argument("--out", type=Path)
    ship = actions.add_parser("enroll")
    ship.add_argument("path", type=Path)
    ship.add_argument("sha256")
    actions.add_parser("launch")
    actions.add_parser("review")
    args = parser.parse_args()
    need(os.geteuid() == 0, "run as the native receipt owner")
    os.umask(0o077)
    if args.action == "derive":
        parent, writer = current()
        target, files = derive(parent, writer, source_revision(False))
        report = dict(parent=parent, writer=writer, destination=str(target),
                      provider_members=signature(files), installed=False)
    elif args.action == "rehearse":
        parent, writer = current()
        report = private_rehearsal(parent, writer)
        if args.out:
            need(args.out.is_absolute() and not args.out.is_relative_to(PRICES),
                 "choose an absolute receipt path outside the provider staging overlay")
            report = save(args.out, report)
    elif args.action == "enroll":
        report = enroll(dict(path=str(args.path), sha256=args.sha256))
    elif args.action == "launch":
        report = launch()
    else:
        report = review()
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
