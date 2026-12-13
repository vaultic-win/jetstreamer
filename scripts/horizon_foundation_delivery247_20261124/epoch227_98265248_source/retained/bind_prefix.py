"""Materialize successor parent includes from two pinned, independently closed verifications.

Usage: bind_prefix.py FULL_DRAIN_SHA256 STRICT_DRAIN_SHA256 NEW_DIRECTORY
Reads proof metadata only. Does not query services, transfer data or build a worker.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from shutil import rmtree

V = Path("/var/lib/jetstreamer")
PRIVATE = Path("/home/ubuntu/.jetstreamer-private")
PRODUCTION = V / "horizon227-checkpoint-98257605-retained-production-v1"
FULL = V / "horizon227-98257605-private-verification-v1"
OLD_STRICT = V / "horizon227-98257605-private-overlap-v1"
STRICT = V / "horizon227-98257605-strict-recovery-dec12-v1"
AUDIT = PRIVATE / "queue-audit-20261210.vrXfEf6g"
CLOSURE = AUDIT / "227-strict-collector-closure-v997.json"
FAILURE = AUDIT / "227-strict-98257605-timeout-v994-dec12-v1/failure.json"
FAILED_IID = "a238f994f2574c51b482f4a0d2a85b1d"
STRICT_IID = "cdd0e16bc5374851bbfd365de73b3ac8"
COLLECT_IID = "2f6fbf12a89447a59ea6484e615ae7b7"
STRICT_UNIT = "qa-foundation-227-98257605-strict-recovery-v1.service"
COLLECT_UNIT = "foundation-227-98257605-strict-recovery-collect-v1.service"
FULL_SHA = "f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65"
STRICT_SHA = "6f11885de17fcc5ad1b8d28e40cda30b35fd543de507012484eb6eced46d9fca"
PLAN_SHA = "4e51f753c90c2a4f1a73bd2b72d631077dc1f9523f4fb17078d6dddfd85521ff"
ARC = PRIVATE / "qualification-227-v1625-retained-98257605-v1/output/epoch-227-through-98257605.jet"
IID = "36826db1a4e547b29b2c6cffdab1bd7d"
UNIT = "horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service"
BOOT = "6d947943ee2d44eaa0b5bf86f46c9f1f"
PROFILE = "bd7d33df9b267eddee6a355687de15c9627fc7c0c7cc8023baef45a8063d4bc0"
LAUNCH = "f2ecbdd5972c386337ff0849791ec8f7d7c382aef95efbafd220c12a7ac74f7b"
WORKER = "141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81"
SLOTS = [98217355, 98225281, 98233224, 98241655, 98249569, 98257605]
ACCOUNTS = "F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs"
BLOCK = "AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW"
SCHEMA = {"slot", "accounts_hash", "bank_hash", "last_blockhash", "capitalization",
          "transaction_count", "tick_height", "slot_complete", "write_count", "next_write_version"}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(s):
    require(isinstance(s,str) and re.fullmatch("[0-9a-f]{64}",s) and int(s,16), "invalid digest")
    return s


def ref(path, checksum):
    return {"path": str(path), "sha256": digest(checksum)}


def read(reference, path, *, manifest=False):
    require(reference == ref(path,reference["sha256"]), "unexpected evidence path")
    require(path.resolve(strict=True) == path and path.is_absolute(), "aliased evidence path")
    with os.fdopen(os.open(path, os.O_NOFOLLOW | os.O_RDONLY), "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= 4 << 20,
                "evidence file boundary")
        if manifest:
            require((before.st_uid, before.st_gid, stat.S_IMODE(before.st_mode)) == (1000,1000,0o600),
                    "manifest owner/mode differs from verifier's custody contract")
        else:
            require(before.st_uid == 0 and before.st_mode & 0o222 == 0, "unsealed proof")
        data = stream.read((4 << 20) + 1)
        def identity(st):
            return st.st_dev, st.st_ino, st.st_size, st.st_ctime_ns, st.st_mtime_ns
        require(identity(os.fstat(stream.fileno())) == identity(before) == identity(path.lstat()), "evidence changed")
    require(len(data) == before.st_size and sha256(data).hexdigest() == reference["sha256"], "evidence digest")
    return data


def obj(reference, path):
    return json.loads(read(reference,path))


def flags(doc, true=(), false=("publication_authorized",)):
    require(all(doc.get(k) is True for k in true) and all(doc.get(k) is False for k in false),
            "invalid proof disposition")


def verify_pid1(pointer, path, unit, iid, cursor=None):
    rows = [json.loads(line) for line in read(pointer,path).splitlines()]
    matches = [row for row in rows if row.get("MESSAGE_ID") == "7ad2d189f7e94e70a38c781354912448"
               and row.get("_PID") == "1" and row.get("INVOCATION_ID") == iid and row.get("_BOOT_ID") == BOOT
               and row.get("UNIT") == unit and row.get("MESSAGE") == f"{unit}: Deactivated successfully."]
    require(len(matches) == 1 and (cursor is None or matches[0]["__CURSOR"] == cursor), "missing PID1 success")


def drained(directory, checksum, phase, completion_path):
    pointer = ref(directory/"verified-drain.json",checksum)
    drain = obj(pointer,directory/"verified-drain.json")
    require((directory,phase) in ((FULL,"verification"),(STRICT,"overlap")), "foreign verifier directory")
    unit = STRICT_UNIT if directory == STRICT else "qa-foundation-227-98257605-private-verification-v1.service"
    iid = drain["verifier_invocation"]
    require(re.fullmatch("[0-9a-f]{32}", iid) and drain["boot_id"] == BOOT, "unbound drain")
    flags(drain, ("verifier_drained","guarded_producer_closed"))
    verify_pid1(drain["pid1"],directory/"pid1.jsonl",unit,iid,drain["pid1_success_cursor"])
    launch = obj(drain["launch"],directory/"launch.json")
    require((launch["owner"]["Id"], launch["owner"]["InvocationID"]) == (unit,iid), "different verifier")
    complete = obj(drain["completion"],completion_path)
    require(complete["launch"] == drain["launch"] and complete["verifier_invocation"] == iid
            and complete["producer_invocation"] == IID, "verifier invocation drift")
    return pointer, drain["completion"], complete


def prefix_rows(manifest, archive, rows, profile):
    require(list(sorted(map(int,rows))) == SLOTS, "six actual retained checkpoints required")
    for slot in SLOTS:
        row = rows[str(slot)]
        require(set(row) == SCHEMA and row["slot"] == slot and row["slot_complete"] is True, "checkpoint completeness")
        for k in ("slot","tick_height","capitalization","transaction_count","write_count","next_write_version"):
            require(type(row[k]) is int and 0 <= row[k] < 2**64, "invalid checkpoint counter")
        for k in ("accounts_hash","bank_hash","last_blockhash"):
            require(isinstance(row[k],str) and re.fullmatch("[1-9A-HJ-NP-Za-km-z]{32,44}",row[k]),"invalid checkpoint hash")
    expected = profile["semantic_contract"]["observed_retained_checkpoints"]
    require({str(slot):rows[str(slot)] for slot in SLOTS[:-1]} == expected, "historical tuple drift")
    runtime = manifest["runtime"]
    require((runtime["runtime_profile"],runtime["runtime_admission"],runtime["genesis_hash"]) ==
            ("solana-v1.6.25","candidate","5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d"),
            "wrong historical runtime or mainnet genesis")
    require(manifest["bootstrap_archive_sha256"] is None, "unexpected manifest schema/anchor")
    start, last = rows[str(SLOTS[0])], rows[str(SLOTS[-1])]
    require(manifest["bootstrap"] == start and manifest["terminal"] == last, "terminal or bootstrap drift")
    require((manifest["epoch"], manifest["output_slot_start"], manifest["output_slot_count"]) == (227,98217356,40250),
            "prefix extent")
    require(manifest["archive_sha256"] == digest(archive) and manifest["worker_executable_sha256"] == WORKER,
            "archive/worker substitution")
    require((last["accounts_hash"],last["last_blockhash"]) == (ACCOUNTS,BLOCK), "wrong terminal identity")
    require(start["next_write_version"] == 112109474228 and start["write_count"] == 0, "bootstrap cursor")
    require(last["next_write_version"] >= 112208418753 and manifest["emitted_raw_write_versions"] ==
            {"start": start["next_write_version"],"end":last["next_write_version"]}, "raw cursor drift")
    return rows


def validate_recovery(full, completion, drain, failure, plan, result, closure):
    flags(drain, ("verifier_drained","guarded_producer_closed"),
          ("publication_authorized","normalization_authorized","original_unit_succeeded"))
    flags(completion, ("full_poh_verified","strict_overlap_verified","verified"),
          ("publication_authorized","normalization_authorized","original_unit_succeeded"))
    flags(failure, ("no_cgroup",), ("publication_authorized","strict_verified"))
    flags(closure)
    require(failure["schema"] == "foundation-epoch227-98257605-strict-timeout-v1" and
            failure["attempt"]["InvocationID"] == completion["failed_invocation"] == FAILED_IID and
            failure["attempt"]["Id"] == "qa-foundation-227-98257605-private-overlap-v1.service" and
            failure["attempt"]["ExecMainStatus"] == "1" and failure["timed_out_seconds"] == 1710 and
            failure["plan"] == ref(OLD_STRICT/"comparison-plan.json",PLAN_SHA), "unbound original failure")
    require(drain["failure"] == completion["failure"] ==
            ref(FAILURE,"77e521c722f0b2a9d540905ac945b1eeb7fc337c982a408758867f94f0327724"),
            "foreign timeout receipt")
    require(full == completion["full_poh"] == drain["full_poh"] == closure["full_poh"] and
            failure["full_poh"] == ref(FULL/"completion.json",full["completion"]["sha256"]) and
            failure["full_drain"] == full["drain"], "different full verification")
    require(completion["comparison_plan"] == result["plan"] == ref(STRICT/"comparison-plan.json",PLAN_SHA),
            "different comparison plan")
    require(plan == dict(schema="foundation-epoch227-98257605-retained-overlap-plan-v1",
                         producer_invocation=IID,producer_boot_id=BOOT,publication_authorized=False,
                         launch_sha256=LAUNCH,terminal_sha256=completion["terminal"]["sha256"],
                         verification_drain_sha256=FULL_SHA,verification_sha256=full["completion"]["sha256"]),
            "unbound comparison")
    require(closure["schema"] == "foundation-strict-collector-reconciliation-v1" and
            (closure["epoch"],closure["verified_positions"],closure["overlap"]) == (227,40250,32214) and
            closure["boot"] == BOOT and closure["terminal"] == completion["terminal"] and
            closure["verification"] == ref(STRICT/"verified-drain.json",STRICT_SHA) and
            closure["strict"] == completion["strict_overlap"] == drain["strict_overlap"] and
            closure["worker_invocation"] == completion["verifier_invocation"] == drain["verifier_invocation"] == STRICT_IID and
            closure["collector_invocation"] == COLLECT_IID and
            closure["worker_success"]["__CURSOR"] == drain["pid1_success_cursor"], "unbound collector")
    for name, unit, invocation in (("worker_success", STRICT_UNIT, STRICT_IID),
                                   ("collector_start", COLLECT_UNIT, COLLECT_IID),
                                   ("collector_end", COLLECT_UNIT, COLLECT_IID)):
        event = closure[name]
        require((event["_PID"], event["_BOOT_ID"], event["UNIT"], event["INVOCATION_ID"]) ==
                ("1", BOOT, unit, invocation) and event["__CURSOR"], "different PID 1 record")
        expected = "Started " + unit + " - " if name == "collector_start" else unit + ": Deactivated successfully."
        require(event["MESSAGE"].startswith(expected) if name == "collector_start" else event["MESSAGE"] == expected,
                "unsuccessful unit event")
    published = closure["collector_record"]
    require(published["_BOOT_ID"] == BOOT and published["_SYSTEMD_INVOCATION_ID"] == COLLECT_IID and
            json.loads(published["MESSAGE"]) == closure["verification"], "foreign collector acceptance")
    moments = [int(closure[k]["__MONOTONIC_TIMESTAMP"]) for k in
               ("worker_success", "collector_start", "collector_record", "collector_end")]
    require(all(x < y for x, y in zip(moments, moments[1:])), "invalid recovery order")
    for key, unit in (("worker_state",STRICT_UNIT),("collector_state",COLLECT_UNIT)):
        state = closure[key]
        require(state["Id"] == unit and state["ActiveState"] == "inactive" and
                state["MainPID"] == state["ControlPID"] == state["ExecMainStatus"] == "0" and
                state["ControlGroup"] == state["Job"] == "" and state["Result"] == "success", "incomplete drain")
    require(result["raw_write_versions"] == {"start":112109474228,"end":112208418753} and
            result["retained_checkpoints"]["98257605"]["next_write_version"] == 112232703399, "cursor substitution")


def native(full_sum, strict_sum):
    require((full_sum, strict_sum) == (FULL_SHA, STRICT_SHA), "unqualified E227 evidence pair")
    profile = obj(ref(PRODUCTION/"profile.json",PROFILE),PRODUCTION/"profile.json")
    launch_ref = ref(PRODUCTION/"launch.json",LAUNCH)
    launch = obj(launch_ref,PRODUCTION/"launch.json")
    require(launch["profile"] == ref(PRODUCTION/"profile.json",PROFILE) and launch["invocation_id"] == IID, "producer launch")
    fdrain, fref, full = drained(FULL,full_sum,"verification",PRODUCTION/"verification-run-v1/completion.json")
    read(ref(FULL/"completion.json",fref["sha256"]),FULL/"completion.json")
    sdrain, sref, strict = drained(STRICT,strict_sum,"overlap",STRICT/"completion.json")
    flags(full,("verified","full_poh_verified"))
    flags(strict,("verified","full_poh_verified","strict_overlap_verified"),("publication_authorized","normalization_authorized"))
    require(full["schema"] == "foundation-epoch227-adjacent-private-verification-completion-v1"
            and strict["schema"] == "foundation-epoch227-98257605-strict-recovery-completion-v1","foreign proof schema")
    require((full["epoch"],full["positions"],full["blocks"],full["skipped_slots"],full["terminal_blockhash"])
            == (227,40250,37800,2450,BLOCK),"full verification extent")
    require((strict["overlap_positions"],strict["overlap_blocks"],strict["overlap_skipped_slots"]) ==
            (32214,30300,1914) and strict["full_poh"] == {"completion":fref,"drain":fdrain}
            and strict["terminal"] == full["terminal"] and strict["verifier_invocation"] != full["verifier_invocation"],
            "strict verification binding")
    terminal = obj(full["terminal"],PRODUCTION/"terminal.json")
    flags(terminal,("producer_drained","guard_drained","terminal_checkpoint_verified"))
    require((terminal["epoch"],terminal["unit"],terminal["invocation_id"],terminal["exit_status"],terminal["protective_stop"],
             terminal["terminal_accounts_hash"],terminal["terminal_blockhash"],terminal["launch"]) ==
            (227,UNIT,IID,0,None,ACCOUNTS,BLOCK,launch_ref),"producer closure")
    verify_pid1(terminal["pid1"],PRODUCTION/"pid1.jsonl",UNIT,IID)
    body = ref(ARC,full["archive"]["sha256"])
    require(full["archive"]["path"] == str(ARC) and terminal["private_output"] == body, "archive identity")
    st = ARC.lstat()
    require(ARC.resolve() == ARC and stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1
            and not st.st_mode & 0o222 and full["archive"]["identity"] ==
            dict(bytes=st.st_size,inode=st.st_ino,device=st.st_dev,ctime_ns=st.st_ctime_ns,mtime_ns=st.st_mtime_ns),
            "archive stamp changed after full verification")
    manifest = read(full["manifest"],Path(str(ARC)+".segment.json"),manifest=True)
    result_ref = strict["strict_overlap"]
    result = obj(result_ref,STRICT/"result.json")
    flags(result,("strict_overlap_accepted",),("publication_authorized","normalization_authorized"))
    require(result["schema"] == "foundation-epoch227-98257605-retained-overlap-v1"
            and (result["epoch"],result["first_slot"],result["last_slot"],result["positions"],result["blocks"],result["skips"],
                 result["full_positions"],result["full_blocks"],result["full_skips"]) ==
            (227,98217356,98249569,32214,30300,1914,40250,37800,2450), "strict result extent")
    require(result["successor_invocation"] == IID and result["successor_verification"] == fref and result["successor_drain"] == fdrain
            and result["successor_terminal"] == full["terminal"] and result["successor_archive"] == body
            and result["predecessor_verification"] == profile["predecessor_verification"]
            and result["predecessor_drain"] == profile["predecessor_poh_drain"]
            and result["raw_write_versions"] == {"start":112109474228,"end":112208418753}, "strict source provenance")
    closure_ref = ref(CLOSURE,"3950ee1c140c6a6df3d77c883b60c15c3428172b1cb50ed38b7f02fbfd3f3173")
    failure = obj(strict["failure"], FAILURE)
    plan = obj(strict["comparison_plan"], STRICT/"comparison-plan.json")
    require(obj(failure["plan"],OLD_STRICT/"comparison-plan.json") == plan, "comparison changed after timeout")
    validate_recovery(dict(completion=fref,drain=fdrain), strict, obj(sdrain,STRICT/"verified-drain.json"),
                      failure, plan, result, obj(closure_ref,CLOSURE))
    digest(result["normalized_sha256"])
    rows = prefix_rows(json.loads(manifest),body["sha256"],result["retained_checkpoints"],profile)
    proof = dict(launch=launch_ref, terminal=full["terminal"], manifest=full["manifest"], archive=body,
                 full=fref, full_drain=fdrain, strict=sref, strict_drain=sdrain, strict_result=result_ref,
                 original_failure=strict["failure"],comparison_plan=strict["comparison_plan"],
                 collector_closure=closure_ref, original_unit_succeeded=False,
                 producer_invocation=IID, terminal_raw_next_write_version=rows["98257605"]["next_write_version"])
    return manifest, rows, proof


def encode(doc):
    return (json.dumps(doc, sort_keys=True, indent=2)+"\n").encode()


def stage(full_sum, strict_sum, target):
    require(target.is_absolute() and not target.exists() and not target.is_symlink(), "new output directory required")
    manifest, rows, proof = native(full_sum, strict_sum)
    identities = ('pub(super) const MANIFEST_SHA: &str = "' + proof["manifest"]["sha256"] + '";\n'
                  'pub(super) const ARCHIVE_SHA: &str = "' + proof["archive"]["sha256"] + '";\n').encode()
    members = {"retained_98265248-predecessor.json":manifest,"retained_98265248-checkpoints.json":encode(rows),
               "retained_98265248_identity.rs":identities,"native-binding.json":encode(proof)}
    private_stage = Path(tempfile.mkdtemp(prefix=".prefix-",dir=target.parent))
    try:
        for name,raw in members.items():
            path = private_stage/name
            with path.open("xb") as f:
                os.fchmod(f.fileno(),0o400)
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
        # A concurrently completed binding has members, so rename refuses to overwrite it.
        private_stage.rename(target)
    finally:
        if private_stage.exists():
            rmtree(private_stage)
    print(sha256(members["native-binding.json"]).hexdigest(),target/"native-binding.json")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    stage(sys.argv[1],sys.argv[2],Path(sys.argv[3]))
