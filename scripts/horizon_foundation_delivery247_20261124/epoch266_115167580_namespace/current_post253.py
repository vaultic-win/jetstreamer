"""Report an E253 exit without retiring inputs or launching a verifier.

Only the scheduled native acceptance may capture a phase. Metadata review
and report preparation validate the selected collector without probing PID 1.
The publisher consumes the exact phase bound to the accepted fleet plan.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from datetime import datetime, timedelta, UTC

if not __debug__:
    raise RuntimeError("Assertions are required for this reporter")

V = Path("/var/lib/jetstreamer")
AUDIT = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g")
ROOT = "/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1"
UNIT = "horizon-qualify-253-singleton-v1.service"
GUARD = "horizon-253-singleton-protective-v1.service"
TIMER = "horizon-253-singleton-protective-v1.timer"
IID = "00e28e2e5b2448018371d93079d949c9"
PID = 143455
TIMER_IID = "7aa6999a69fc4eaaae43ab687ae9437a"
BOOT = "6d947943ee2d44eaa0b5bf86f46c9f1f"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
BASE = V / "horizon253-full-replay-runtime-v1"
TOOL = "horizon-epoch253-commit-source"
COMMIT = V / "horizon253-commit-source-v1"
BUILD = V / "horizon253-terminal-build-dec12-v1"
INSTALL = AUDIT / "253-full-terminal-v1016-dec12-v1/tool-installed.json"
CLOSED = V / "horizon253-local-delivery-handoff-v1/completion.json"
REG = dict(path=str(BASE / "cadence-registration.json"),
           sha256="da0333b4a6b964c673eab2aff10009395356bff95931ca59d461fd96f574e030")
TOKEN = dict(path=str(V / "horizon253-singleton-dispatch-v2/tokens" / IID),
             sha256="6c1f1eb2656700dbbb30ea753f58719d3e59cad0895bd39ad70ca4b0419155dc")
PINS = "1c0d78d8f751f96efaef3ff2ef357c76cc0967a7145e1383ca9df8f4729c5191"
SOURCES = "5417dc914dbcea61c77da0ae2a543b8466412df50c541f7e13bfcefad3960690"
SOURCE_REV = "a319a73e36140e5482b04d296613a0a952eb1682"
SEALER = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
SIGNATURE = dict(epoch=253, invocation_id=IID, boot_id=BOOT, main_pid=PID, publication_authorized=False)
REPLAY = dict(range="253-253", controller_unit=UNIT, producer_unit=UNIT,
              expected_controller_invocation_id=IID, expected_producer_invocation_id=IID,
              scratch_path=ROOT, worker_executable_basename="historical-worker")
CHECKPOINT = dict(slot=109727021, generation=1638818595616653,
                  accounts_hash="7EGrk6PbFbfESkcdSVbkMAjKBjKDStxL6EeQsTv2icQo")
FIRST, LAST, BOOTSTRAP = 109296000, 109727999, 109294896
REQUIREMENT = dict(first_slot=FIRST, last_slot=LAST, positions=432000,
                   warmup_positions=FIRST-BOOTSTRAP-1, checkpoint_slot=CHECKPOINT["slot"],
                   checkpoint_generation=CHECKPOINT["generation"],
                   checkpoint_accounts_hash=CHECKPOINT["accounts_hash"],
                   post_checkpoint_positions=LAST-CHECKPOINT["slot"],
                   full_local_verification_pending=True, local_playback_pending=True,
                   archive_digest_readback_pending=True, public_ready=False)
STATIC = dict(SIGNATURE, schema="foundation-epoch253-terminal-custody-v1",
              state="static-custody-verified", unit=UNIT, registration=REG, guard_token=TOKEN,
              guard_timer_invocation=TIMER_IID, control_count=17, control_pins_sha256=PINS,
              terminal_checked=False, capacity_released=False)
PHASE_FILE = "epoch253-transition.json"
BINDING = "terminal_collector253"
PENDING = "Producer exit confirmed. Check the native archive and protective guard before releasing capacity or admitting independent verification."
DRAINED = "Local commit and guard drain confirmed. Verify all 432,000 positions and plugin playback before any upload or public readback."
IGNORED = {
    "hourly230::tests::first_7871_reads_the_accepted_source_and_predecessor",
    "tests::actual_static_custody_rejects_changed_guard_admission_and_checkpoint",
    "tests::epoch253_actual_static_custody_rejects_changed_guards_mounts_and_checkpoint",
}


def digest(value):
    assert isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) and value != "0"*64
    return value


def reference(row, path):
    assert set(row) == {"path", "sha256"} and row["path"] == str(path)
    return digest(row["sha256"])


def same(a, b):
    # A JSON boolean must not pass as an integer or vice versa.
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def immutable(path, mode=None):
    obj = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(obj.st_mode)
    assert obj.st_nlink == 1 and obj.st_uid == obj.st_gid == 0 and not obj.st_mode & 0o222
    if mode is not None:
        assert stat.S_IMODE(obj.st_mode) == mode
    return obj


def identity(document, *, producer="unit"):
    same({k:document[k] for k in SIGNATURE}, SIGNATURE)
    assert document[producer] == UNIT


def registered(claim):
    assert claim["schema"] == "foundation-epoch253-replay-cadence-registration-v1"
    assert claim["unit"] == UNIT and claim["epoch"] == 253 and claim["invocation_id"] == IID
    assert claim["run_root"] == ROOT and claim["main_pid"] == PID
    assert claim["publication_authorized"] is claim["ready"] is False
    assert claim["profile"]["sha256"] == "7472f477c0838fe5afe28fe27bce0d99b9da7afc807a2d93aeab5e35fdc2dcfb"


def activate(options, install_digest):
    if install_digest is not None:
        options[BINDING] = dict(path=str(INSTALL), sha256=digest(install_digest))


def merge(base, overrides, result):
    if BINDING in base:
        assert overrides[BINDING] == base[BINDING], "repeat the qualified E253 collector"
    if BINDING in overrides:
        reference(overrides[BINDING], INSTALL)
        result[BINDING] = dict(overrides[BINDING])


def proof(installed, accepted, drain, seal):
    for row in (installed, accepted, drain, seal):
        assert row["publication_authorized"] is False
    assert installed["terminal_observed"] is accepted["terminal_observed"] is False
    h = reference(installed["artifact"], COMMIT/TOOL)
    assert reference(accepted["artifact"], BUILD/"output"/TOOL) == h
    assert accepted["schema"] == "foundation-epoch253-terminal-compiler-v1"
    assert accepted["tests_passed"] is True and len(accepted["commands"]) == 6
    assert reference(accepted["inputs"], BUILD/"sources.json") == SOURCES
    assert accepted["source_revision"] == SOURCE_REV and seal["sealer_sha256"] == SEALER
    same(accepted["static_custody"], STATIC)
    assert accepted["source_hashes"][f"tools/{TOOL}/src/custody.json"] == PINS
    exact = accepted["additional_exact_tests"]
    assert set(exact) == IGNORED
    for name, transcript in exact.items():
        assert f"test {name} ... ok" in transcript and "test result: ok. 1 passed; 0 failed" in transcript
    for e, count in ((253, 13), (256, 12), (257, 7)):
        normal = accepted["normal_tests"][f"horizon-epoch{e}-commit-source"]
        assert f"test result: ok. {count} passed; 0 failed;" in normal
    assert accepted["verified_drain"] == installed["verified_drain"]
    assert drain["unit"] == "qa-foundation-253-terminal-build-dec12-v1.service"
    assert re.fullmatch(r"[0-9a-f]{32}", drain["invocation_id"])
    assert drain["invocation_id"] == accepted["invocation_id"]
    assert drain["launch"] == accepted["launch"] and drain["build"] == accepted["native_build"]
    assert drain["pid1_success"] == accepted["pid1_success"] and f";b={BOOT};" in drain["pid1_success"]
    assert drain["physically_drained"] is True
    assert seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"] == str(COMMIT)
    member, = [v for v in seal["members"] if v["name"] == TOOL]
    assert member["source"] == accepted["artifact"]["path"]
    assert member["sha256"] == h and member["mode"] == "0555" and member["bytes"] > 0
    return member["bytes"]


def qualification(bindings, ref, bound):
    if BINDING not in bindings:
        return []
    ir = bindings[BINDING]
    reference(ir, INSTALL)
    installed = bound(ir)
    ar, dr, sr = (installed[k] for k in ("acceptance", "verified_drain", "seal"))
    reference(ar, BUILD/"accepted-build.json")
    reference(dr, BUILD/"verified-drain.json")
    reference(sr, COMMIT/"deployment-seal-receipt.json")
    length = proof(installed, bound(ar), bound(dr), bound(sr))
    assert immutable(COMMIT/TOOL, 0o555).st_size == length
    assert ref(COMMIT/TOOL) == installed["artifact"]
    return [ir, ar, dr, sr]


PRODUCER_FIELDS = "Id,LoadState,ActiveState,SubState,Result,InvocationID,MainPID,ControlPID,ControlGroup,Job,ExecMainPID,ExecMainCode,ExecMainStatus,NRestarts"
GUARD_FIELDS = "Id,LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job"
TIMER_FIELDS = "Id,LoadState,ActiveState,InvocationID,Unit,Job"


def exists(path):
    # Never turn a permission error, broken symlink or transient I/O error
    # into proof of absence.
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


def show(unit, fields):
    raw = subprocess.check_output(["/usr/bin/systemctl", "show", unit, "--no-pager",
                                   "--property="+fields], text=True, timeout=12)
    items = [r.split("=", 1) for r in raw.splitlines()]
    row = dict(items)
    assert len(items) == len(row) and set(row) == set(fields.split(",")) and row["Id"] == unit
    return row


def cgroup(unit):
    return exists(Path("/sys/fs/cgroup/system.slice") / unit)


def is_active(p, group):
    assert p["Id"] == UNIT and p["Job"] == "" and p["Result"] == "success"
    assert p["ExecMainStatus"] == p["NRestarts"] == p["ControlPID"] == "0"
    if p["ActiveState"] == "active":
        assert p["LoadState"] == "loaded" and p["SubState"] == "running" and group
        assert p["MainPID"] == p["ExecMainPID"] == str(PID) and p["InvocationID"] == IID
        assert p["ControlGroup"] == "/system.slice/" + UNIT
        return True
    assert p["ActiveState"] == "inactive" and p["SubState"] == "dead"
    assert p["LoadState"] in ("not-found", "loaded") and p["InvocationID"] in ("", IID)
    assert not group and p["MainPID"] == "0" and not p["ControlGroup"]
    if p["ExecMainPID"] == "0":
        assert not p["InvocationID"] and p["ExecMainCode"] == "0"
    else:
        assert p["ExecMainPID"] == str(PID) and p["ExecMainCode"] == "1"
    return False


def producer():
    assert Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "") == BOOT
    return is_active(show(UNIT, PRODUCER_FIELDS), cgroup(UNIT))


def timer_state(t, *, pending=False):
    assert t["Id"] == TIMER and t["Job"] == ""
    if t["ActiveState"] == "active":
        assert pending and t["LoadState"] == "loaded" and t["Unit"] == GUARD
        assert t["InvocationID"] == TIMER_IID
    else:
        assert t["ActiveState"] == "inactive" and t["InvocationID"] in ("", TIMER_IID)
        assert (t["LoadState"], t["Unit"]) in (("not-found", ""), ("loaded", GUARD))


def guard_drained(g, group):
    assert g["Id"] == GUARD and g["LoadState"] in ("not-found", "loaded")
    assert g["ActiveState"] in ("inactive", "failed") and not group
    assert g["MainPID"] == g["ControlPID"] == "0"
    assert not g["ControlGroup"] and not g["Job"]


def pid1_event(lines):
    line, = lines.splitlines()
    event = json.loads(line)
    assert event["UNIT"] == UNIT and event["INVOCATION_ID"] == IID and event["_BOOT_ID"] == BOOT
    assert event["_PID"] == "1" and event["_UID"] == "0" and event["MESSAGE_ID"] == SUCCESS
    assert event["MESSAGE"] == f"{UNIT}: Deactivated successfully."
    assert event.get("UNIT_RESULT", "success") == "success"
    assert f";b={BOOT};" in event["__CURSOR"]
    mono, when = int(event["__MONOTONIC_TIMESTAMP"]), int(event["__REALTIME_TIMESTAMP"])
    assert mono > 15764904935 and when > 1796885150773184
    return dict(unit=UNIT, invocation_id=IID, boot_id=BOOT, manager_message_id=SUCCESS,
                terminal_cursor=event["__CURSOR"], terminal_monotonic_us=mono, terminal_realtime_us=when)


def exited():
    # Same success-or-error filter as the independent E253 collector. A
    # second matching message, an earlier stop attempt or an error refuses.
    command = ["/usr/bin/journalctl", "--quiet", "--no-pager", "--output=json", "-n", "2",
               "_BOOT_ID="+BOOT, "_PID=1", "UNIT="+UNIT, "INVOCATION_ID="+IID,
               r"--grep=Deactivated successfully\.|Failed with result|Main process exited|Stopping |Killing process|Timed out"]
    return pid1_event(subprocess.check_output(command, timeout=15))


def terminal(t, event):
    identity(t)
    assert t["schema"] == "foundation-epoch253-committed-cohort-source-v1"
    assert t["state"] == "local-cohort-committed"
    same(t["verified_checkpoint"], CHECKPOINT)
    bank = t["terminal_bank"]
    scalars = {"slot", "capitalization", "transaction_count", "tick_height", "write_count", "next_write_version"}
    hashes = {"bank_hash", "accounts_hash", "last_blockhash"}
    assert set(bank) == scalars | hashes | {"slot_complete"}
    assert bank["slot_complete"] is True and CHECKPOINT["slot"] <= bank["slot"] <= LAST
    assert all(type(bank[k]) is int and 0 <= bank[k] < 2**64 for k in scalars)
    for k in hashes:
        assert type(bank[k]) is list and len(bank[k]) == 32
        assert all(type(v) is int and 0 <= v < 256 for v in bank[k])
    j = t["journal_evidence"]
    for key in ("terminal_cursor", "terminal_realtime_us", "terminal_monotonic_us", "manager_message_id"):
        assert j[key] == event[key]
    assert 1796885150773184 < j["native_realtime_us"] <= j["terminal_realtime_us"]
    assert 15764904935 < j["native_monotonic_us"] <= j["terminal_monotonic_us"]
    assert j["native_cursor"] == t["native_journal_cursor"] and f";b={BOOT};" in j["native_cursor"]
    assert j["terminal_cursor"] == t["terminal_journal_cursor"] != j["native_cursor"]
    assert t["cohort_receipt"]["path"] == j["reported"]
    tx = digest(j["transaction"])
    assert j["reported"].startswith(ROOT+"/state/destination-") and j["reported"].endswith(f"/batch-{tx}.json")
    digest(t["cohort_receipt"]["sha256"])
    out = Path(ROOT) / "output"
    h, side = (digest(t[key]["sha256"]) for key in ("archive", "sidecar"))
    checksum = (h+"  epoch-253.jet\n").encode()
    assert hashlib.sha256(checksum).hexdigest() == side
    assert t["archive"]["path"] == str(out/"epoch-253.jet")
    assert t["sidecar"]["path"] == str(out/"epoch-253.jet.sha256")
    a, b = t["archive"]["identity"], t["sidecar"]["identity"]
    assert a["device"] == b["device"] > 0 and a["inode"] != b["inode"]
    for f in (a, b):
        assert f["uid"] == f["gid"] == 1000 and f["mode"] == stat.S_IFREG | 0o440
        assert type(f["length"]) is int and f["length"] > 0 and f["inode"] > 0 and f["link_count"] == 1
    assert b["length"] == len(checksum)


def committed(doc, event):
    identity(doc, producer="producer")
    assert doc["schema"] == "foundation-epoch253-committed-guard-drain-v1"
    assert doc["registration"] == REG and doc["guard_token"] == TOKEN
    assert doc["control_pins_sha256"] == PINS and doc["capacity_released"] is True
    assert doc["fresh_fleet_admission_pending"] is doc["fresh_target_inventory_pending"] is True
    assert doc["guard"]["unit"] == GUARD and doc["timer"]["unit"] == TIMER
    assert doc["timer"]["original_invocation_id"] == TIMER_IID
    timer_state(doc["timer"]["owner"])
    guard_drained(doc["guard"]["owner"], False)
    same(doc["verification_requirement"], REQUIREMENT)
    terminal(doc["terminal"], event)


def completion(ref, bound, collector, event):
    assert collector, "supply --installed253 with the qualified collector installation SHA-256"
    immutable(CLOSED, 0o400)
    receipt = ref(CLOSED)
    doc = bound(receipt)
    committed(doc, event)
    # This action has no reconcile flag. It verifies the exact producer
    # commit and file identities without scanning the archive or stopping
    # the timer. A changed output is not an accepted post-exit status.
    checked = subprocess.check_output([str(COMMIT / TOOL), "--epoch253"], timeout=35)
    same(json.loads(checked), doc["terminal"])
    timer_state(show(TIMER, TIMER_FIELDS))
    guard_drained(show(GUARD, GUARD_FIELDS), cgroup(GUARD))
    assert bound(receipt) == doc and immutable(CLOSED, 0o400)
    return receipt


def capture(bindings, ref, bound):
    registered(bound(REG))
    if producer():
        assert not exists(CLOSED)
        return None
    event = exited()
    collector = qualification(bindings, ref, bound)
    bound(TOKEN)
    if exists(CLOSED):
        closed = completion(ref, bound, collector, event)
    else:
        # This is deliberately conservative even after PID 1 reports
        # success. Guard activity may change as the timer fires. Neither
        # guard absence nor timer inactivity is a release witness.
        timer_state(show(TIMER, TIMER_FIELDS), pending=True)
        closed = None
    assert not producer() and exists(CLOSED) == bool(closed)
    return dict(SIGNATURE, schema="foundation-report-epoch253-exit-v1", unit=UNIT,
                registration=REG, guard_token=TOKEN, pid1=event, collector=collector,
                completion=closed, phase="local-committed" if closed else "exit-pending",
                replay_active=False, credit_authorized=False, reader_verified=False,
                new_admission_authorized=False, guard_drain_confirmed=bool(closed))


def configure(config, prior, document):
    assert config["diagnostic_replays"] and all(
        r["range"] != "253-253" for r in config["diagnostic_replays"])
    previous = [r["range"] for r in prior["replays"]]
    assert previous in ([], ["253-253"])
    assert config["replays"] == ([REPLAY] if previous else [])
    if document is not None:
        assert document["registration"] == REG and document["invocation_id"] == IID
        config["replays"] = []
    else:
        assert previous, "a closed singleton cannot return to ordinary replay"


def sample(document, observer, config):
    assert config["replays"] == ([REPLAY] if document is None else [])
    assert [r["range"] for r in observer["replays"]] == (["253-253"] if document is None else [])
    assert observer["diagnostic_replays"] and not any(
        r["range"] == "253-253" for r in observer["diagnostic_replays"])
    if document is not None:
        stamp = datetime.fromisoformat(observer["recorded_at_utc"])
        assert document["pid1"]["terminal_realtime_us"] <= int(stamp.timestamp()*1e6)
        assert document["registration"] == REG


def load_phase(folder, observer, bindings, ref, bound):
    path = folder / PHASE_FILE
    phase = None
    if exists(path):
        r = ref(path)
        document = bound(r)
        phase = (r, document)
    sample(phase and phase[1], observer, bound(ref(folder/"observer-config.json")))
    recheck(phase, bindings, ref, bound)
    return phase


def recheck(phase, bindings, ref, bound):
    if phase is None:
        assert producer() and not exists(CLOSED), "E253 exited during the active cut"
        return
    receipt, document = phase
    same(bound(receipt), document)
    same(capture(bindings, ref, bound), document)
    return receipt


def gate(phase, plan, *, apply):
    assert UNIT in plan["tracked_units"]
    assert all(r["epoch"] != 253 for r in [*plan["diagnostics"], *plan["pipeline_claims"]])
    if phase is None:
        return
    receipt, row = phase
    done = row["completion"]
    entry = plan["gates"]["253"]
    refs = [receipt, REG, TOKEN, *row["collector"]]
    if done:
        refs.append(done)
    note = DRAINED if done else PENDING
    if apply:
        if done and GUARD not in plan["tracked_units"]:
            plan["tracked_units"].append(GUARD)
        entry.update(state="blocked-qualification", next_action=note)
        for item in refs:
            if item not in entry["evidence"]:
                entry["evidence"].append(item)
    assert not done or GUARD in plan["tracked_units"]
    assert entry["state"] == "blocked-qualification" and entry["next_action"] == note
    assert all(item in entry["evidence"] for item in refs)


def inventory(record):
    assert (record["first_epoch"], record["last_epoch"], record["requested_epochs"], record["anomalies"]) == (201,300,100,0)
    assert sorted(x["epoch"] for x in record["entries"]) == list(range(201,301))
    row, = [e for e in record["entries"] if e["epoch"] == 253]
    assert row["state"] == "missing", "E253 remote state changed before independent verification"
    return row


def reconcile(phase, plan, result):
    gate(phase, plan, apply=False)
    inventory(result["inventory"])
    current = result["unit_census"][UNIT]
    assert current["Id"] == UNIT
    active = [r for r in result["active"] if r["epoch"] == 253]
    if phase is None:
        assert len(active) == 1 and current["InvocationID"] == IID
        assert current["ActiveState"] == "active" and current["MainPID"] == str(PID)
        return
    assert not active and current["ActiveState"] == "inactive" and current["SubState"] == "dead"
    assert current["LoadState"] in ("loaded", "not-found") and current["InvocationID"] in ("", IID)
    assert current["MainPID"] == "0" and not current["ControlGroup"]
    if phase[1]["completion"]:
        guard = result["unit_census"][GUARD]
        assert guard["Id"] == GUARD and guard["ActiveState"] in ("inactive", "failed")
        assert guard["MainPID"] == "0" and not guard["ControlGroup"]


def project(phase, prior, stamp, stages, close):
    receipt, row = phase
    done = row["completion"]
    assert bool(done) == (close is not None)
    at = datetime.fromtimestamp(row["pid1"]["terminal_realtime_us"]/1e6, UTC)
    assert prior["epoch"] == 253 and at <= stamp
    started = datetime.fromisoformat(prior["started_at"])
    assert started <= at
    evidence = dict(launch=REG, invocation_id=IID, boot_id=BOOT, owner=None,
                    exit_evidence=receipt, pid1=row["pid1"], operator_owner="Foundation root",
                    collector_evidence=row["collector"], guard_drain_confirmed=bool(done),
                    no_replay_credit=True, actual_replay_advancing=False,
                    slot_is_verified_checkpoint=False, independent_verification_credited=False,
                    publication_authorized=False, new_admission_authorized=False)
    budget = dict(stages)
    if done:
        committed(close, row["pid1"])
        t = close["terminal"]
        slot = t["terminal_bank"]["slot"]
        size = t["archive"]["identity"]["length"]
        evidence.update(closed_producer=done, terminal=t, verification_requirement=REQUIREMENT)
        budget.pop("archive_close_and_manifest", None)
        work = "Waiting for independent verification"
        note = (f"Local archive committed. The manifest checkpoint is {CHECKPOINT['slot']:,} "
                f"and the terminal Bank is {slot:,}. The guard drained. Full PoH, playback "
                "and delivery remain pending.")
        basis = "Admission, independent verification, publication and readback."
    else:
        # Retain the previous accepted position. A PID 1 success by itself
        # is neither evidence for the target slot nor an archive boundary.
        slot = prior["slot"]
        assert type(slot) is int and BOOTSTRAP <= slot <= LAST
        size = 0
        work = "Checking local commit and guard"
        note = (f"The producer exited successfully. The last reported position was {slot:,}. "
                "Local output custody and guard drain still need confirmation.")
        basis = "Closure checks, independent verification, publication and readback."
        evidence.update(prior_reported_slot=slot, archive_commit_unconfirmed=True)
    budget["verification_admission"] = 1200
    lane = dict(epoch=253, slot=slot, progress_first=FIRST, progress_last=LAST,
                state="Stalled", executing_replay=False, work=work, attention=note,
                phase_started_at=at.isoformat(), phase_observed_at=stamp.isoformat(),
                started_at=started.isoformat(), eta_basis=basis,
                eta=(stamp+timedelta(seconds=sum(budget.values()))).isoformat())
    return dict(lane=lane, evidence=evidence, started=started, stamp=stamp, size=size,
                allowances=budget, phase="verification")


def classify(phase, path, claim, prior, stamp, stages, bindings, ref, bound):
    assert phase and ref(path) == REG
    same(claim, bound(REG))
    done = phase[1]["completion"]
    state = project(phase, prior, stamp, stages, bound(done) if done else None)
    state["recheck"] = lambda: recheck(phase, bindings, ref, bound)
    return state


WAITING = {
    212:(91677935, "private_verification_drain", "bb528739faa3b9c545a0ba6b195067f8b6b237ed3f5ee9a47df39451966e919d"),
    231:(99950049, "strict_drain", "e6506598afee50e5c4a58ae14f280d79b766e8456a4c9ac455683a00fbcaa3fd"),
}


def waiting(epoch, note, lane, state, measured, cut, stages, bound):
    """Anchor an unchanged waiting estimate to the actual sample.

    The original reporter budgets 1,800 seconds for preparation and uses
    two slots per second plus standard verification and delivery allowances.
    Keep that same estimate and make its basis inspectable. A new
    registration, owner or checkpoint must use its own forecast.
    """
    if epoch not in WAITING or not state:
        return
    last, proof_key, preparation_sha = WAITING[epoch]
    if preparation_sha not in {r["sha256"] for r in note["evidence"]}:
        return
    ev = state["evidence"]
    assert not (ev.get("owner") or ev["native_invocation_claimed"] or lane["executing_replay"])
    assert lane["through"] == lane["slot"] == last and ev["slot_is_verified_checkpoint"]
    assert ev[proof_key] and state["phase"] == "verification"
    assert state["started"] <= cut <= state["stamp"] <= cut+timedelta(minutes=5)
    assert datetime.fromisoformat(ev["accepted_cut"]) == cut
    remaining = (epoch+1)*432000-1-last
    seconds = remaining/2 + 1800 + sum(stages.values())
    if state["allowances"] != {"remaining_full_epoch":seconds}:
        # A later custom phase budget must not be replaced by the fallback.
        return
    previous = state["recheck"]

    def recheck():
        for r in note["evidence"]:
            bound(r)
        return previous()

    state.update(stamp=cut, recheck=recheck)
    end = cut + timedelta(seconds=seconds)
    basis = "30 minutes for preparation, then 2 slots/s plus verification and delivery."
    lane.update(eta=end.isoformat(), eta_basis=basis)
    state["lane"].update(eta=end.isoformat(), eta_basis=basis)
    estimate = dict(sample=cut.isoformat(), checkpoint=last, closure=ev[proof_key],
                    remaining_positions=remaining, preparation_seconds=1800,
                    assumed_slots_per_second=2, stage_seconds=stages, completion=end.isoformat(),
                    measured_replay_rate=False)
    ev.update(waiting_estimate=estimate, preparation_evidence=note["evidence"])
    measured["waiting_estimate"] = estimate

