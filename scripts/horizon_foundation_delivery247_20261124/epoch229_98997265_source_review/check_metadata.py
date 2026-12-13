"""Offline review of six fixed closed records. Not an operational acceptance tool.

No subprocess, network, payload, linked reference, journal or service access.
Prints a source-review conclusion only; cannot admit a repair or replay.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

HERE = Path(__file__).resolve().parent
REVIEW_SHA = "5cc0d5583290034b6f81714915076e0f430265405f55d0a50342a42114f7552b"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def load():
    raw = (HERE / "review.json").read_bytes()
    require(sha256(raw).hexdigest() == REVIEW_SHA, "changed review")
    review = json.loads(raw)
    docs = {}
    for name, ref in review["approved_metadata"].items():
        fd = os.open(ref["path"], os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= 1 << 20,
                    "metadata shape")
            with os.fdopen(fd, "rb", closefd=False) as f:
                data = f.read((1 << 20) + 1)
            after = os.fstat(fd)
            require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
                     before.st_ctime_ns) == (after.st_dev, after.st_ino, after.st_size,
                     after.st_mtime_ns, after.st_ctime_ns), "changing metadata")
            require(len(data) == ref["bytes"] and sha256(data).hexdigest() == ref["sha256"],
                    "changed fixed metadata: " + name)
            docs[name] = json.loads(data)
        finally:
            os.close(fd)
    return review, docs


def check(review, docs):
    require(set(docs) == {"terminal", "cause", "registration", "exit", "profile", "preflight"},
            "exact six metadata files")
    f = review["failure"]
    t, c, r, e, p, pre = (docs[k] for k in
                         ("terminal", "cause", "registration", "exit", "profile", "preflight"))
    def ref(name):
        x = review["approved_metadata"][name]
        return {"path": x["path"], "sha256": x["sha256"]}
    require(t["invocation_id"] == r["invocation_id"] == e["producer_invocation"] == f["invocation"]
            and t["boot_id"] == e["boot_id"] == c["boot"].replace("-", "") == f["boot"],
            "invocation/boot differs")
    require(t["unit"] == r["unit"] == e["properties"]["Id"] == f["unit"]
            and t["producer_pid"] == r["main_pid"] == e["producer_pid"] == f["parent_pid"],
            "unit/parent differs")
    require(t["launch"] == e["launch"] == c["launch"] == ref("registration")
            and t["pid1_exit"] == c["pid1"] == ref("exit") and c["terminal"] == ref("terminal")
            and r["profile"] == pre["profile"] == ref("profile"), "cross-reference differs")
    require(t["state"] == "failed-needs-repair" and t["producer_drained"] is True
            and t["guard_drained"] is True and t["private_output"] is None,
            "failure or drain differs")
    require(e["properties"]["Result"] == "exit-code"
            and e["properties"]["ExecMainStatus"] == "1"
            and e["properties"]["MainPID"] == "0", "PID1 failure differs")
    require((c["slot"], c["entry"], c["transaction"]) == (98997265, 420, 438)
            and int(c["journal_us"]) == f["journal_us"], "failure location differs")
    needle = ("historical execution mismatch at slot 98997265 entry 420 transaction 438 signature "
              + f["signature"] + ": expected None, got Some(InstructionError { instruction_index: 0, error: Custom(2) })")
    require(c["message"].endswith(needle)
            and c["message"].startswith("error: historical worker batch failed from slot 98997264 entry 2214 through slot 98997265 entry 434:"),
            "exact mismatch differs")
    require(p["worker"] == r["worker"] == f["worker"] and p["node"] == f["node"]
            and p["source_revision"] == p["parent_source_revision"] == "020072ed000f238993ace34744ea21f4d6ef6195",
            "image/source differs")
    require(p["causal_repairs_preserved"] == [98979572,98981869,98984299,98985338,98989414,98989675]
            and p["required_signed_repair_count"] == 21
            and p["signed_registry_sha256"] == review["preserved"]["signed_registry_digest"],
            "prior repair scope differs")
    require((p["first_slot"], p["last_slot"], p["expected_positions"], p["expected_blocks"], p["expected_skips"])
            == (98978469,99001853,23385,21800,1585)
            and p["retained_checkpoints"] == review["preserved"]["checkpoints"]
            and all(len(x) == 10 for x in p["retained_checkpoints"])
            and p["strict_overlap_required"]["strict_comparison_required"] is True
            and p["strict_overlap_required"]["all_ten_checkpoint_fields_required"] is True
            and p["strict_overlap_required"]["history_exception_allowed"] is False
            and (p["strict_overlap_required"]["first"], p["strict_overlap_required"]["last"],
                 p["strict_overlap_required"]["positions"], p["strict_overlap_required"]["raw_write_start"],
                 p["strict_overlap_required"]["raw_write_end_exclusive"])
                == (98978469,98994104,15636,114826385320,114874997569),
            "coverage/checkpoint contract differs")
    require(p["causal_proof_complete"] is False, "new causal proof is not supplied")
    require(t["last_slot"] == p["last_slot"] and t["recorded_positions"] == p["expected_positions"],
            "planned terminal fields differ")
    require(all(x is None for x in review["unknown"].values()), "unproven causal claim")
    require(review["current_authority"] == dict(source_review=True, metadata_review=True,
            network=False, credential_access=False, raw_payload_read=False, live_poll=False,
            trace_directory_access=False, compile=False, admit=False, replay=False,
            remote_mutation=False, push=False), "authority broadened")
    return dict(schema="foundation-229-98997265-offline-metadata-check-v1", passed=True,
                fixed_metadata_count=6, execution_failure_slot=f["slot"],
                verified_achieved_endpoint=None, new_native_cause_proven=False,
                program_identity_known=False, repair_selected=False,
                replay_authorized=False, publication_authorized=False)


if __name__ == "__main__":
    print(json.dumps(check(*load()), sort_keys=True))
