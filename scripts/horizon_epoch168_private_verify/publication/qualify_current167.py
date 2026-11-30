"""Qualify the staged epoch 167 price and writer without live startup."""
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys

from standalone_current167 import derive, enrollment, latest_fleet, need, read, shared
from standalone167 import REPO, member_values
from fixture167 import fixture_limit, private_overlay
from fixture_writer_cutover import THIS as CUTOVER_FIXTURE
from following_prepare import git, reference, save, seal
from stage_adjacent_hourly170 import persist_members
from resume167_price import measure

BASE = enrollment.OPERATOR.parent.parent
BUILDS = BASE.parent / "epoch167-current-reader-20261130-v1"
READER = "bc853db9d046b8a53fc6036f22266a5e4eb7c664"
MIB = 1 << 20
COMPILE_UNIT = "horizon-167-current-reader-publisher-20261130-v1.service"
GOOD = "7ad2d189f7e94e70a38c781354912448"


def immutable(path):
    meta = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
         and meta.st_uid == meta.st_gid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o022,
         "foreign sealed evidence " + str(path))
    return reference(path)


def native_release():
    native = Path(__file__).resolve().parent.relative_to(REPO)
    files = ["main.rs", "lifecycle.rs", "price.rs", "profile167.rs", "reader_resume.rs"]
    paths = [str(native / name) for name in files] + [str(native.parent / "custody.rs")]
    revision = git(REPO, "log", "-1", "--format=%H", "HEAD", "--", *paths).decode().strip()
    git(REPO, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    return revision


def build_pin(folder):
    stamp = folder.name.removeprefix("qa-")
    need(folder.parent == BUILDS and folder.name == "qa-" + stamp
         and len(stamp) == 19 and stamp.isascii() and stamp.isdigit() and folder.resolve(strict=True) == folder
         and folder.stat().st_uid == 0 and folder.stat().st_mode & 0o077 == 0,
         "use the funded epoch 167 publisher build")
    identity = immutable(folder / "native-build-identity")
    release, invocation = Path(identity["path"]).read_text().splitlines()
    need(release == native_release() and len(invocation) == 32
         and all(char in "0123456789abcdef" for char in invocation),
         "different epoch 167 publisher build identity")
    journal = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json",
                                      "_PID=1", f"UNIT={COMPILE_UNIT}", f"INVOCATION_ID={invocation}",
                                      f"MESSAGE_ID={GOOD}"], text=True)
    markers = [json.loads(row) for row in journal.splitlines()]
    need(len(markers) == 1 and markers[0]["UNIT"] == COMPILE_UNIT, "missing native build exit")
    names = ("publication", "publication.d", "TESTS.log", "native-build-identity")
    members = {name: immutable(folder / name) for name in names}
    manifest = immutable(folder / ".OUTPUT_SHA256SUMS")
    expected = "".join(members[name]["sha256"] + "  " + name + "\n" for name in names)
    need(Path(manifest["path"]).read_text() == expected, "publisher build output digest changed")
    logs = (folder / "TESTS.log").read_text()
    need("test result: ok." in logs and "0 failed" in logs and "running 0 tests" not in logs
         and (folder / "publication").stat().st_mode & 0o777 == 0o555,
         "publisher native tests or binary mode failed")
    return dict(source=release, invocation=invocation, build=manifest, members=members,
                native_exit=markers[0]["__CURSOR"])


def reader_pin(path):
    note = immutable(path)
    folder = path.parent
    document = read(note)
    need(folder.parent == BUILDS and folder.name.startswith("qa-") and path.name == "acceptance.json"
         and document["schema"] == "horizon-current-reader-main-acceptance-v1"
         and document["reader_commit"] == READER and document["minimum_thread_stack_bytes"] == (64 << 20)
         and document["source_artifact_correspondence_accepted"] and document["full_and_plugin_capabilities_accepted"],
         "different qualified current-reader input")
    build = document["source_build_evidence"][0]
    need(immutable(BUILDS / "output" / "BUILD_EVIDENCE.json") == build, "different native reader build")
    scope = read(build)["source_scope"]
    need(scope and all(Path(path).parts and not Path(path).is_absolute() and ".." not in Path(path).parts
                       for path in scope), "invalid native reader source closure")
    git(REPO, "merge-base", "--is-ancestor", READER, "origin/account-updates")
    git(REPO, "diff", "--quiet", READER, "origin/account-updates", "--", *scope)
    for key, name in (("pipeline", "horizon_pipeline"), ("full_verifier", "verify_archive")):
        need(immutable(BUILDS / "output" / name) == document[key], "different qualified reader executable")
    return note


def operator_seal(folder):
    build = build_pin(folder)
    manifest = save(folder / "SUCCESSOR_OPERATOR_BUILD.json", build)
    members = {name: (Path(ref["path"]), 0o555 if name == "publication" else 0o444)
               for name, ref in build["members"].items()}
    members["SUCCESSOR_OPERATOR_BUILD.json"] = (Path(manifest["path"]), 0o444)
    return seal(enrollment.SUCCESSOR.parent, members, folder / "SUCCESSOR_OPERATOR_PLAN.json")


def registration(acceptance):
    path = enrollment.SUCCESSOR.with_name("deployment-seal-receipt.json")
    operator = immutable(path)
    binary = immutable(enrollment.SUCCESSOR)
    document = read(operator)
    chosen, = (entry for entry in document["members"] if entry["name"] == "publication")
    provenance, = (entry for entry in document["members"] if entry["name"] == "SUCCESSOR_OPERATOR_BUILD.json")
    build = read(dict(path=str(path.with_name(provenance["name"])), sha256=provenance["sha256"]))
    need(document["destination"] == str(path.parent) and chosen["sha256"] == binary["sha256"]
         and chosen["mode"] == "0555" and build["source"] == native_release()
         and build["members"]["publication"]["sha256"] == binary["sha256"]
         and not document["publication_authorized"] and not document["remote_mutations"],
         "changed current-reader epoch 167 admission seal")
    return dict(operator=operator, operator_binary=binary, reader_acceptance=reader_pin(acceptance), reader_commit=READER)


def native(config, *arguments, timeout=30):
    return subprocess.run([config["operator_binary"]["path"], *arguments],
                          capture_output=True, text=True, timeout=timeout)


def drained(config):
    receipt = native(config, "inspect-owner")
    need(receipt.returncode == 0, receipt.stderr)
    state = json.loads(receipt.stdout)
    owner = state["owner"]
    need(state["operator"] == config["operator"] and state["epoch"] == 167
         and owner["phase"] == "failed_drained" and owner["actor"] == enrollment.ORIGINAL_ACTOR,
         "original epoch 167 publisher has not failed and drained")
    return owner


def stage(directory, destination, previous, files):
    directory.mkdir(mode=0o700, exist_ok=True)
    return seal(destination, persist_members(directory / "members", files, previous), directory / "PLAN.json")


def proposal(wnew, version, head):
    args = [sys.executable, "-IB", str(wnew / "status_cycle.py"), f"--check-v{version}-handoff",
            head["path"], head["sha256"]]
    return json.loads(subprocess.check_output(args, timeout=120))


def same_reservation(old, new, config, old_owner):
    previous = old["publication167_allocation"]
    later = new["publication167_allocation"]
    need(previous["operator"] == enrollment.OPERATOR_SEAL and later["operator"] == config["operator"]
         and previous["owner"] == later["owner"] == old_owner
         and {key: value for key, value in previous.items() if key != "operator"}
             == {key: value for key, value in later.items() if key != "operator"}
         and later["charged"] and later["memory_max"] == 8 << 30 and later["cpu_micros_per_second"] == 2_000_000
         and later["metadata_bytes"] == later["additional_home"] == 16 * MIB
         and all(later[key] == 0 for key in ("additional_ram", "additional_cpu", "resource_credit_bytes", "archive_scratch_bytes")),
         "current-reader enrollment moved the serial publication charge")
    need(old["closed_167_suballocations"] == new["closed_167_suballocations"],
         "candidate changed the retained 167 suballocations")
    identity = lambda quote: {(item["unit"], item["invocation_id"])
                              for item in quote["base_169"]["native"]["observed_actors"]}
    need(identity(old) == identity(new), "another native replay entered or exited during qualification")


def physical_room(roster, geometry):
    fs = os.statvfs("/home/sol")
    home = min(roster["available_home"], fs.f_bavail * fs.f_frsize)
    return home - geometry["minimum_free_bytes"]


def qualify(current, revision, config):
    handoff_limit = fixture_limit()
    old_owner = drained(config)
    _, pdir, prior_price, version, owner, active, prior_ready = current
    head = latest_fleet()
    baseline = runpy.run_path(str(pdir / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    old_room = physical_room(baseline, measure(baseline, pdir))
    need(baseline["package"] == prior_price and baseline["writer"] == owner and baseline["fleet"] == head
         and old_room >= 0 and baseline["ram_margin"] >= handoff_limit and not baseline["resource_credit_bytes"],
         "existing roster cannot cover the isolated qualification")
    (pnew, old, wnew), prices, writers = derive(current, revision, config)
    need(not pnew.exists() and not wnew.exists(), "next live package version is occupied")
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700",
                    "tmpfs", "/tmp"], check=True)
    temp = Path("/tmp")
    for directory in (pnew.parent, wnew.parent):
        private_overlay(temp, directory)
    new_price = stage(temp / "price", pnew, pdir, prices)
    new_writer = stage(temp / "writer", wnew, old, writers)
    checked = runpy.run_path(str(pnew / "capacity.py"))["publication167_resume_roster"]()
    geometry = checked["publication167_resume_geometry"]
    room = physical_room(checked, geometry)
    need(checked["package"] == new_price and checked["writer"] == owner and checked["fleet"] == head == latest_fleet()
         and room >= 0 and checked["ram_margin"] >= handoff_limit and not checked["resource_credit_bytes"],
         "different qualified successor whole roster")
    same_reservation(baseline, checked, config, old_owner)
    refusal = native(config, "quote", new_price["path"], new_price["sha256"], timeout=120)
    need(refusal.returncode != 0 and not refusal.stdout
         and "active writer did not enroll this epoch 167 publisher" in refusal.stderr,
         "successor quote accepted the old publishing cadence")
    ready = proposal(wnew, version+1, head)
    need(ready["package"] == new_writer and ready["old_owner"] == owner and ready["fleet"] == head
         and ready["publication167_original"] == prior_ready["publication167"]
         and ready["publication167"] == prior_ready["publication167"] | config | dict(original_actor=enrollment.ORIGINAL_ACTOR)
         and ready["protected_167_publisher"]["actor"] == enrollment.ORIGINAL_ACTOR,
         "different protected actor or qualified writer enrollment")
    # The previous and candidate prices import their own sealed observer
    # modules. Start the cutover fixture with a fresh import cache.
    inputs = dict(proposal=save(temp / "HANDOFF.json", ready), pre=active["new"],
                  old_dir=str(old), new_dir=str(wnew), operation_lock=str(shared.LOCK), head=head)
    cutover = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(CUTOVER_FIXTURE), "exercise", str(temp)],
        input=json.dumps(inputs), text=True, timeout=125))
    need(cutover["exact_cli_exit"] == 0 and cutover["fixture_lock_transferred"]
         and not cutover["production_lock_transferred"], "staged 167 writer qualification failed")
    return dict(schema="horizon-current-reader-167-registration-qualification-v1",
                revision=revision, registration=config, original_failed=old_owner, price_parent=prior_price,
                writer_parent=owner, fleet=head, price_members=member_values(prices), writer_members=member_values(writers),
                handoff=ready, cutover=cutover, fitted_existing_slot=True, old_writer_quote_refused=True,
                measured_home_margins=dict(previous=old_room, successor=room), measured_home=geometry,
                production_started=False, r2_mutations=False)
