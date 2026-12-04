"""Verify the drained epoch 166 checkpoint using the qualified independent PoH reader."""

import argparse
from dataclasses import dataclass
import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
import capture_enrollment as capture
from following_prepare import git, need, read, reference, save
from mixed_assembly170_enrollment import cpu_headroom
from next166_terminal_event import FOLLOWING, checked_route, verified_route

STATE = FOLLOWING[0]
BOOT, LAST = 72_010_490, 72_016_542
UNIT = "horizon-control-166-following-prefix-scan-20261203-v1.service"
SERIAL = Path("/run/lock/horizon-epoch140-suffix-compiler.lock")
OPERATION = Path("/run/horizon-epoch171-to136-g1.operation.lock")
READER = dict(path=str(STATE.parent / "anza-current-reader-poh-20261202-v1/acceptance.json"),
              sha256="6c907a85ed86ac43f8818e0bf35c78c95eef5f85feef03f18ae673d41e241f32")
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
RAM = 2 << 30
EVIDENCE = 16 << 20


@dataclass(frozen=True)
class Prefix:
    producer: tuple
    boot: int
    last: int
    unit: str
    independent: bool = False
    option: str | None = None
    source_sha256: str | None = None

    @property
    def state(self):
        return self.producer[0]

    @property
    def lock(self):
        return self.state / "independent-prefix.lock" if self.independent else SERIAL


FOLLOWING_PREFIX = Prefix(FOLLOWING, BOOT, LAST, UNIT)


def current_prefix(independent=False):
    unit = ("horizon-control-166-next-prefix-independent-20261203-v1.service" if independent
            else "horizon-control-166-next-prefix-scan-20261203-v1.service")
    return Prefix(verified_route(), 72_016_542, 72_022_913, unit, independent, "--verified-checkpoint")


def after_verified_prefix(independent):
    from next166_enrollment import AFTER_VERIFIED

    need(independent, "the checkpoint after slot 72022913 requires the independent verifier")
    return Prefix(verified_route(AFTER_VERIFIED), AFTER_VERIFIED.boot, AFTER_VERIFIED.end,
                  "horizon-control-166-72029823-prefix-independent-20261203-v1.service",
                  independent, "--after-verified-checkpoint",
                  "99124798d6746e10ad9d8188e7ec693485064eeb22b2b7842d12cf03b860c8ba")


def after_72029823_prefix(independent):
    from next166_enrollment import AFTER_72029823

    need(independent, "the checkpoint after slot 72029823 requires the independent verifier")
    return Prefix(verified_route(AFTER_72029823), AFTER_72029823.boot, AFTER_72029823.end,
                  "horizon-control-166-72036831-prefix-independent-20261203-v1.service",
                  independent, "--after-72029823",
                  "23cd864cff84ca33c556e595f4a61c19afb85fdfad40e77d44317a0f1534d699")


def after_72036831_prefix(independent):
    from next166_enrollment import AFTER_72036831

    need(independent, "the checkpoint after slot 72036831 requires the independent verifier")
    return Prefix(verified_route(AFTER_72036831), AFTER_72036831.boot, AFTER_72036831.end,
                  "horizon-control-166-72043593-prefix-independent-20261203-v1.service",
                  independent, "--after-72036831",
                  "4466896821333ce6c6e120aac021791baf87b4147e6635aae9690fe1d84b2c94")


def after_72043593_prefix(independent):
    from next166_enrollment import AFTER_72043593

    need(independent, "the checkpoint after slot 72043593 requires the independent verifier")
    return Prefix(verified_route(AFTER_72043593), AFTER_72043593.boot, AFTER_72043593.end,
                  "horizon-control-166-72050466-prefix-independent-20261203-v1.service",
                  independent, "--after-72043593",
                  "1a957a87db5414ec4403118413efd81a4db075816b4324be4257abfefcb81bfe")

def after_72050466_prefix(independent):
    from next166_enrollment import AFTER_72050466
    from next_checkpoint166_72050466_inputs import checked_source

    need(independent, "the checkpoint after slot 72050466 requires the independent verifier")
    source, _, _ = checked_source()
    return Prefix(verified_route(AFTER_72050466), AFTER_72050466.boot, AFTER_72050466.end,
                  "horizon-control-166-72057246-prefix-independent-20261203-v1.service",
                  independent, "--after-72050466", source["sha256"])


def after_72057246_prefix(independent):
    from next166_enrollment import AFTER_72057246
    from next_checkpoint166_72057246_restore import checked_source

    need(independent, "the checkpoint after slot 72057246 requires the independent verifier")
    source, _, _ = checked_source()
    return Prefix(verified_route(AFTER_72057246), AFTER_72057246.boot, AFTER_72057246.end,
                  "horizon-control-166-72064215-prefix-independent-20261204-v1.service",
                  independent, "--after-72057246", source["sha256"])


def after_72064215_prefix(independent):
    from next166_enrollment import AFTER_72064215 as checkpoint
    from next_checkpoint166_72064215_restore import checked_source

    need(independent, "the checkpoint after slot 72064215 requires the independent verifier")
    source, _, _ = checked_source()
    return Prefix(verified_route(checkpoint), checkpoint.boot, checkpoint.end,
                  "horizon-control-166-72070826-prefix-independent-20261204-v1.service",
                  independent, "--after-72064215", source["sha256"])


def qualified_reader():
    qualifier = read(READER)
    compiled = read(qualifier["source_build_evidence"][0])
    repo = HERE.parents[1]
    rev = git(repo, "rev-parse", "origin/account-updates").decode().strip()
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", head, rev)
    sources = {Path(__file__)}
    sources.update(Path(path) for module in tuple(sys.modules.values())
                   if (path := getattr(module, "__file__", None)) and Path(path).is_relative_to(repo))
    need(all(git(repo, "show", f"{head}:{path.relative_to(repo)}") == path.read_bytes() for path in sources),
         "different published verifier operator or dependency")
    entries = (item.split(b"\t", 1) for item in git(repo, "ls-tree", "-rz", rev).split(b"\0") if item)
    expected = compiled["compiled_inputs"]
    actual = {path.decode(): info.split()[2].decode() for info, path in entries if path.decode() in expected}
    need(actual == expected and not git(repo, "diff", "--name-only", compiled["commit"], rev,
                                        "--", "Cargo.toml", "Cargo.lock", ".cargo", "rust-toolchain.toml"),
         "the qualified reader inputs differ from the current branch")
    verifier = qualifier["full_verifier"]
    need(reference(Path(verifier["path"])) == verifier, "changed qualified reader")
    return qualifier, rev


def identity(info):
    return dict(device=info.st_dev, inode=info.st_ino, bytes=info.st_size,
                mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)


def sealed_archive(path, digest):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handler:
        info = os.fstat(handler.fileno())
        before = identity(info)
        need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
             and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (1001, 1003, 0o600)
             and file_digest(handler, "sha256").hexdigest() == digest
             and before == identity(path.stat()) == identity(os.fstat(handler.fileno())), "changed retained archive")
    return dict(path=str(path), sha256=digest, **before)


def scope(prefix=FOLLOWING_PREFIX):
    adapter, grant, route, actor = checked_route(*prefix.producer)
    _, producer, invocation, _, _ = prefix.producer
    terminal = reference(prefix.state / "CHECKPOINT_TERMINAL.json")
    event = read(terminal)
    owner = route["observe"]()
    need(event["schema"] == "horizon-166-checkpoint-terminal-event-v1" and event["clean_exit"]
         and event["adapter"] == adapter and event["owner"] == owner and owner["actor"] == actor
         and owner["phase"] == "drained" and owner["grant"] == grant
         and (event["pid1"]["UNIT"], event["pid1"]["INVOCATION_ID"], event["pid1"]["MESSAGE_ID"])
             == (producer, invocation, SUCCESS)
         and not event["publication_authorized"], "different or undrained producer terminal")
    root = read(actor["root"])
    pair_pin = capture.selected(root["input_deployment"], "SIGNED_SOURCE_PAIR.json")
    if prefix.source_sha256 is not None:
        need(pair_pin["sha256"] == prefix.source_sha256
             and Path(pair_pin["path"]) == prefix.state / "sealed/SIGNED_SOURCE_PAIR.json",
             "different sealed checkpoint source pair")
    pair = read(pair_pin)
    path = Path(root["root"]) / "ledger/epoch-166.diagnostic.jet"
    segment = reference(path.with_suffix(".jet.segment.json"))
    manifest = read(segment)
    need(pair["epoch"] == manifest["epoch"] == 166 and pair["first_slot"] == manifest["output_slot_start"] == prefix.boot + 1
         and pair["last_slot"] == prefix.last and pair["positions"] == manifest["output_slot_count"] == prefix.last - prefix.boot
         and len(pair["checkpoints"]) == 2 and not pair["publication_authorized"], "different retained interval")
    for phase, slot, checkpoint, name in zip(("bootstrap", "terminal"), (prefix.boot, prefix.last), pair["checkpoints"],
                                             ("bootstrap_object", "terminal_object")):
        bank = manifest[phase]
        accounts = Path(pair[name]["name"]).name.removesuffix(".tar.zst").split("-", 2)[2]
        need(bank["slot"] == slot and bank["slot_complete"] and bank["accounts_hash"] == accounts
             and all(bank[key] == checkpoint[key] for key in ("bank_hash", "last_blockhash")),
             f"{phase} differs from the signed checkpoint")
    return dict(terminal=terminal, segment=segment, source_pair=pair_pin, path=path,
                archive_sha256=manifest["archive_sha256"], anchor=manifest["bootstrap"]["last_blockhash"],
                endpoint=manifest["terminal"]["last_blockhash"])


def fit(prefix=FOLLOWING_PREFIX):
    parent = capture.parents()
    whole, disk = capture.census(parent)
    fleet = read(whole["fleet"])
    prepaid = fleet["retry9_auxiliary_commitments"]
    actors = whole["base_169"]["native"]["observed_actors"]
    need(not whole["resource_credit_bytes"] and not {166, 170} & {row["epoch"] for row in actors},
         "different prefix verification replay census")
    if prefix.independent:
        verification = whole.get("private_verification170")
        if verification is not None:
            need(verification["evidence_bytes"] == EVIDENCE and verification["resource_credit_bytes"] == 0
                 and verification["archive_growth_bytes"] == 0,
                 "different retained epoch 170 verifier reservation")
    else:
        need(prepaid["build_and_native_qualification_serial"] and prepaid["build_memory_bytes"] == RAM
             and prepaid["build_cpu_quota_micros"] == 1_000_000 and prepaid["build_outside_allowance_bytes"] == EVIDENCE,
             "different serial verification reserve")
    cpu = cpu_headroom(whole, candidate_unit=prefix.unit, candidate_live=True)
    available_home, available_ram = capture.sys_availability()
    margins = dict(home=min(available_home, whole["available_home"]) - disk["required"] - EVIDENCE,
                   ram=min(available_ram, whole["available_ram"]) - whole["required_ram"] - RAM,
                   cpu=cpu["logical_cpus"] * 1_000_000 - cpu["worst_busy_micros"] - cpu["guarded_and_prepared_micros"])
    need(min(margins.values()) >= 0 and parent == capture.parents() and whole["fleet"] == capture.latest_fleet(),
         f"fresh verifier admission refused: {margins}")
    return dict(fleet=whole["fleet"], provider=parent[0], writer=parent[1], margins=margins,
                independent=prefix.independent, lock=str(prefix.lock))


def verify_output(output, anchor, endpoint, boot=BOOT, last=LAST):
    def count(label):
        result, = re.findall(rf"^  {re.escape(label)}\s*:\s*([\d,]+)$", output, re.M)
        return int(result.replace(",", ""))

    blocks = count("blocks")
    skipped = count("skipped slots")
    total = last - boot
    need(count("epochs") == 1 and count("slots (blk+skipped)") == count("slot frames visited") == blocks + skipped == total
         and re.search(rf"^  PoH recompute: {blocks:,} OK, 0 mismatched$", output, re.M)
         and re.search(rf"^  chain anchor:\s+slot={boot} blockhash={re.escape(anchor)}$", output, re.M)
         and f"CANONICAL TERMINAL OK: expected slot={last} blockhash={endpoint}," in output,
         "incomplete independent PoH, anchor or terminal proof")
    return dict(slots=total, blocks=blocks, skipped=skipped, mismatches=0)


def scan(attempt, prefix=FOLLOWING_PREFIX):
    group = Path("/proc/self/cgroup").read_text().strip()
    cgroup = Path("/sys/fs/cgroup/system.slice") / prefix.unit
    need(group == "0::/system.slice/" + prefix.unit and re.fullmatch(r"[0-9a-f]{32}", os.environ.get("INVOCATION_ID", ""))
         and (cgroup / "cpu.max").read_text().split() == ["100000", "100000"]
         and (cgroup / "memory.max").read_text().strip() == str(RAM)
         and (cgroup / "memory.swap.max").read_text().strip() == "0"
         and attempt.parent == prefix.state and attempt.resolve() == attempt, "different native verification unit or attempt")
    with prefix.lock.open("rb") as serial, OPERATION.open("rb") as operation:
        fcntl.flock(serial, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(operation, fcntl.LOCK_EX)
        booking = fit(prefix)
        proof = scope(prefix)
        reader, revision = qualified_reader()
        archive = sealed_archive(proof.pop("path"), proof.pop("archive_sha256"))
        verifier = reader["full_verifier"]["path"]
        env = dict(os.environ, RUST_MIN_STACK=str(reader["minimum_thread_stack_bytes"]))
        header = subprocess.check_output([verifier, archive["path"], "0"], text=True, env=env, timeout=30)
        provenance, = re.findall(r"^archive provenance V2: structurally valid; sha256=([0-9a-f]{64}) ", header, re.M)
        invoke = [verifier, archive["path"], "--full", "--threads", "1", "--anchor", str(prefix.boot), proof["anchor"],
                  "--expected-terminal", str(prefix.last), proof["endpoint"], "--expected-provenance-sha256", provenance]
        admission = save(attempt / "ADMISSION.json", dict(proof, archive=archive, reader=READER, revision=revision,
            invocation=os.environ["INVOCATION_ID"], booking=booking, argv=invoke, publication_authorized=False))
        fcntl.flock(operation, fcntl.LOCK_UN)
        with (attempt / "VERIFY.stdout").open("x") as stdout, (attempt / "VERIFY.stderr").open("x") as stderr:
            subprocess.run(invoke, env=env, stdout=stdout, stderr=stderr, check=True, timeout=600)
            for stream in (stdout, stderr):
                stream.flush()
                os.fsync(stream.fileno())
        output = reference(attempt / "VERIFY.stdout")
        result = verify_output(Path(output["path"]).read_text(), proof["anchor"], proof["endpoint"], prefix.boot, prefix.last)
        latest = identity(Path(archive["path"]).lstat())
        need(all(archive[key] == value for key, value in latest.items()), "archive changed during verification")
        save(attempt / "VERIFIED.json", dict(result, admission=admission, stdout=output,
                                            stderr=reference(attempt / "VERIFY.stderr")))


def accept(attempt, prefix=FOLLOWING_PREFIX):
    info = attempt.lstat()
    need(attempt.parent == prefix.state and attempt.resolve(strict=True) == attempt
         and stat.S_ISDIR(info.st_mode) and (info.st_uid, stat.S_IMODE(info.st_mode)) == (0, 0o700),
         "different native verification attempt")
    result = read(reference(attempt / "VERIFIED.json"))
    need(result["admission"] == reference(attempt / "ADMISSION.json")
         and result["stdout"] == reference(attempt / "VERIFY.stdout")
         and result["stderr"] == reference(attempt / "VERIFY.stderr"), "verification receipts left their attempt")
    admission = read(result["admission"])
    counts = verify_output((attempt / "VERIFY.stdout").read_text(), admission["anchor"], admission["endpoint"],
                           prefix.boot, prefix.last)
    current = identity(Path(admission["archive"]["path"]).lstat())
    need(all(result[key] == value for key, value in counts.items())
         and all(admission["archive"][key] == value for key, value in current.items()),
         "retained archive or verification counts changed before acceptance")
    invocation = admission["invocation"]
    matches = subprocess.check_output(["/usr/bin/journalctl", "--no-pager", "-q", "-o", "json", "_PID=1", "_UID=0",
        f"UNIT={prefix.unit}", f"INVOCATION_ID={invocation}", f"MESSAGE_ID={SUCCESS}"], text=True, timeout=25)
    event, = map(json.loads, matches.splitlines())
    need((event["UNIT"], event["INVOCATION_ID"], event["MESSAGE_ID"]) == (prefix.unit, invocation, SUCCESS)
         and not (Path("/sys/fs/cgroup/system.slice") / prefix.unit).exists(), "unconfirmed verifier exit and drain")
    return save(prefix.state / "FULL_POH_ACCEPTED.json", dict(result, schema="anza-166-independent-prefix-acceptance-v1",
        archive=admission["archive"], epoch=166, first_slot=prefix.boot + 1, last_slot=prefix.last, invocation=invocation,
        producer_terminal=admission["terminal"], pid1=event, complete_epoch=False, publication_authorized=False))


def launch(prefix=FOLLOWING_PREFIX):
    qualified_reader()
    scope(prefix)
    attempt = Path(tempfile.mkdtemp(prefix="verify-following-prefix-", dir=prefix.state))
    route = [prefix.option] if prefix.option else []
    if prefix.independent:
        fd = os.open(prefix.lock, os.O_RDONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            identity = os.fstat(fd)
            need(stat.S_ISREG(identity.st_mode) and identity.st_uid == 0 and identity.st_nlink == 1
                 and stat.S_IMODE(identity.st_mode) == 0o600, "foreign independent verifier lock")
        finally:
            os.close(fd)
        route.append("--independent")
    subprocess.run(["/usr/bin/systemd-run", "--service-type=exec", "--wait", "--unit=" + prefix.unit,
        "--property=CPUQuota=100%", "--property=MemoryMax=2G", "--property=MemorySwapMax=0", "--property=TasksMax=96",
        "--property=RuntimeMaxSec=15min", "--property=LimitFSIZE=6M", "--property=PrivateNetwork=yes",
        "--property=ProtectHome=read-only",
        "--property=ProtectSystem=strict", "--property=ReadWritePaths=" + str(attempt),
        "--", "/usr/bin/python3", "-IB", __file__, *route, "scan", str(attempt)], check=True, timeout=930)
    return accept(attempt, prefix)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    routes = parser.add_mutually_exclusive_group()
    routes.add_argument("--verified-checkpoint", action="store_true")
    routes.add_argument("--after-verified-checkpoint", action="store_true")
    routes.add_argument("--after-72029823", action="store_true")
    routes.add_argument("--after-72036831", action="store_true")
    routes.add_argument("--after-72043593", action="store_true")
    routes.add_argument("--after-72050466", action="store_true")
    routes.add_argument("--after-72057246", action="store_true")
    routes.add_argument("--after-72064215", action="store_true")
    parser.add_argument("--independent", action="store_true")
    parser.add_argument("mode", choices=("check", "launch", "scan", "accept"))
    parser.add_argument("attempt", type=Path, nargs="?")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the native verification owner")
    need(not args.independent or any((args.verified_checkpoint, args.after_verified_checkpoint,
                                      args.after_72029823, args.after_72036831, args.after_72043593,
                                      args.after_72050466, args.after_72057246, args.after_72064215)),
         "independent verifier requires the bound checkpoint")
    os.umask(0o077)
    prefix = FOLLOWING_PREFIX
    if args.mode != "check":
        if args.after_72064215:
            prefix = after_72064215_prefix(args.independent)
        elif args.after_72057246:
            prefix = after_72057246_prefix(args.independent)
        elif args.after_72050466:
            prefix = after_72050466_prefix(args.independent)
        elif args.after_72043593:
            prefix = after_72043593_prefix(args.independent)
        elif args.after_72036831:
            prefix = after_72036831_prefix(args.independent)
        elif args.after_72029823:
            prefix = after_72029823_prefix(args.independent)
        elif args.after_verified_checkpoint:
            prefix = after_verified_prefix(args.independent)
        elif args.verified_checkpoint:
            prefix = current_prefix(args.independent)
    if args.mode == "scan":
        scan(args.attempt, prefix)
    elif args.mode == "accept":
        print(json.dumps(accept(args.attempt, prefix), sort_keys=True), flush=True)
    elif args.mode == "launch":
        print(json.dumps(launch(prefix), sort_keys=True), flush=True)
    else:
        qualifier, revision = qualified_reader()
        print(json.dumps(dict(reader=qualifier["full_verifier"], revision=revision)), flush=True)
