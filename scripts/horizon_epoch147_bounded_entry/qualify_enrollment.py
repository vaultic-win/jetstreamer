"""Seal and exercise the proposed epoch 147 provider in a private mount namespace."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
import registration_provider as provider
from following_prepare import need, read, reference, seal
from production_quote import current, PRICES, WRITERS, PROFILE, PROFILE_SHA, GUARD_QA, GUARD_QA_SHA
import registration_writer as projection


def overlay(lower, scratch):
    upper, work = (scratch / (lower.name + suffix) for suffix in ("-upper", "-work"))
    upper.mkdir()
    work.mkdir()
    opts = f"lowerdir={lower},upperdir={upper},workdir={work}"
    subprocess.run(["mount", "-t", "overlay", "overlay", "-o", opts, lower], check=True)


def signature(files):
    rows = sorted([name, sha256(body).hexdigest(), mode] for name, (body, mode) in files.items())
    return sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def materialize(target, files, stage, inherited=None):
    from closed_successor import persist
    stage.mkdir(mode=0o700, exist_ok=True)
    need(stage.resolve(strict=True) == stage and stage.stat().st_uid == 0 and stage.stat().st_mode & 0o077 == 0,
         "untrusted stage for sealed enrollment")
    paths = {}
    for name, (body, mode) in sorted(files.items()):
        path = stage / name
        if inherited and (inherited / name).is_file() and (inherited / name).read_bytes() == body:
            path = inherited / name
        else:
            persist(path, body)
        paths[name] = path, mode
    return seal(target, paths, stage / "plan.json")


def guarded_case(account, whole):
    # Simulate only the input row a future guarded owner supplies.
    invocation = "1" * 32
    unit = account["UNIT"]
    actor = dict(epoch=147, unit=unit, invocation_id=invocation)
    owner = dict(unit=unit, invocation_id=invocation, phase="released", guard_plan={"fixture": True})
    saved = dict(Id=unit, InvocationID=invocation)
    native = {147: saved}
    account["declared"](native, [dict(epoch=147, unit=saved)], owner)
    need(not native, "legacy census retained a duplicate 147")
    original = whole["base_169"]
    actors = original["native"]["observed_actors"] + [actor]
    joined = dict(whole, base_169=dict(original, native=dict(original["native"], observed_actors=actors)))
    occupied = account["allocation"](joined, owner)
    writes = {}
    lane = dict(epoch=147, unit=unit, cap=account["WORKSPACE_CAP"], remaining_cap=account["WORKSPACE_CAP"] - 4096)
    account["physical"](writes, [lane])
    need(occupied["production147_accounting"]["owner"] == owner
         and writes == {"epoch147_first_hourly": account["CONTROL_CAP"]},
         "active 147 duplicated physical scratch or lost its guard")
    for check in (lambda: account["declared"]({147: dict(saved, InvocationID="2" * 32)},
                                               [dict(epoch=147, unit=saved)], owner),
                  lambda: account["allocation"](joined, None), lambda: account["physical"]({}, [lane, lane])):
        try:
            check()
        except ValueError:
            continue
        raise ValueError("conflicting guarded fixture passed")


def case(parent, writer, revision):
    need(current() == (parent, writer) and os.geteuid() == 0 and __debug__
         and not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "fresh parents and private namespace required")
    frozen = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=256M,noswap,nodev,nosuid,mode=0700", "tmpfs", frozen], check=True)
    overlay(PRICES, frozen)
    overlay(WRITERS, frozen)
    target, files = provider.derive(provider.package(parent), parent, revision)
    candidate = materialize(target, files, frozen / "provider-src", Path(parent["path"]).parent)
    # Exercise the sealed provider against the existing authenticated manager. This
    # namespace's writer remains the existing writer, preventing a spurious launch.
    active = read(writer)
    ready = read(active["ready"])
    wtarget, wfiles = projection.derive(provider.package(ready["package"]), writer, active, ready, revision)
    wseal = materialize(wtarget, wfiles, frozen / "writer-src", Path(ready["package"]["path"]).parent)
    number = projection.version(wseal)
    root = PRICES.parent
    head = reference(max(root.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                         key=lambda path: path.stat().st_mtime_ns))
    result = subprocess.run(["/usr/bin/python3", "-IB", str(wtarget / "status_cycle.py"),
                            f"--check-v{number}-handoff", head["path"], head["sha256"]],
                            text=True, capture_output=True, timeout=180)
    need(result.returncode == 0, "sealed writer handoff refused: " + result.stderr[-1600:])
    proposed = json.loads(result.stdout)
    need(proposed["production147_profile"] == dict(path=str(PROFILE), sha256=PROFILE_SHA)
         and proposed["old_owner"] == writer and proposed["fleet"] == head
         and proposed["package"] == wseal and not proposed.get("producer_mutations"),
         "sealed candidate writer changed enrollment, clock or publisher")
    price = runpy.run_path(str(target / "capacity.py"))
    before = price["complete_roster"].__wrapped__(False, active143_for_retry=True)
    account = runpy.run_path(str(target / "production_account.py"))
    row = account["allocation"](before, None)
    required = row
    guarded_case(account, before)
    need(row["production147_allocation"] == required["production147_allocation"]
         and row["package"] == candidate and row["writer"] == writer and row["resource_credit_bytes"] == 0,
         "missing debit or wrong candidate census")
    # A single frozen input isolates the debit from concurrent independent slot work.
    need(required["required_ram"] - before["required_ram"] == account["RAM"] and
         required["required_home"] - before["required_home"] == account["DISK"] and
         before["third143_exit_recorder"]["remaining_donor_cpu_micros"]
         - required["third143_exit_recorder"]["remaining_donor_cpu_micros"] == account["CPU"],
         "allocation not reconciled exactly once")
    try:
        account["allocation"](required, None)
    except ValueError:
        pass
    else:
        raise ValueError("repeated allocation passed")
    disk = runpy.run_path(str(target / "compiler_funding_146.py"))["compiler_disk"](
        dict(read=read, ref=reference, need=need), target, row)
    need(disk["writes"]["epoch147_first_hourly"] == account["DISK"], "physical allocator omitted idle commitment")
    try:
        price["production147_quote"]()
    except ValueError as exc:
        need("enrolled together" in str(exc), "unexpected premature launch failure: " + str(exc))
    else:
        raise ValueError("partial enrollment enabled production quote")
    # A private receipt exercises the matching-writer branch without replacing
    # the live manager. The real handoff preflight above produced the READY bytes.
    from following_prepare import save
    check_ready = save(frozen / "MATCHING_WRITER_READY.json", proposed)
    simulated = WRITERS / f"FAILED166_CADENCE_V{number}_ACTIVE.json"
    issued = save(simulated, dict(active, ready=check_ready))
    quote = runpy.run_path(str(target / "production_quote.py"))["quote"](
        roster=dict(before, writer=issued), enrolled=True)
    need(quote["production_reserved"] and quote["provider"] == candidate and quote["writer"] == issued
         and quote["fleet"] == head and quote["guard_qa"] == dict(path=str(GUARD_QA), sha256=GUARD_QA_SHA),
         "matching fixture writer did not bind the already reserved budget")
    profile_ref = dict(path=str(PROFILE), sha256=PROFILE_SHA)
    guard_ref = dict(path=str(GUARD_QA), sha256=GUARD_QA_SHA)
    return dict(revision=revision, parent=parent, writer=writer, provider=candidate, writer_package=wseal,
        provider_members=signature(files), writer_members=signature(wfiles),
        fleet=row["fleet"], guarded_profile=profile_ref, guard_qa=guard_ref,
        allocation=required["production147_allocation"], physical_writes=disk["writes"],
        opening_actors=before["base_169"]["native"]["observed_actors"],
        private_matching_writer_quote=quote["margin"], private_matching_writer_fits=quote["fits"],
        duplicate_refused=True, incomplete_enrollment_refused=True, writer_check=True, producer_started=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent_sha256")
    parser.add_argument("writer_sha256")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    parent, writer = current()
    need((parent["sha256"], writer["sha256"]) == (args.parent_sha256, args.writer_sha256), "different current parents")
    revision = subprocess.check_output(["git", "-C", str(HERE), "rev-parse", "HEAD"], text=True).strip()
    passed = case(parent, writer, revision)
    if args.out:
        from following_prepare import save
        print(json.dumps(save(args.out, passed), sort_keys=True))
    else:
        print(json.dumps(passed, sort_keys=True))
