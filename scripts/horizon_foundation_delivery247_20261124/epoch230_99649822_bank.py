"""Prepare the independent zero-entry stock Bank witness for the next epoch 230 segment."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon230-99649822-stock-frozen-bank-dec10-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99649822-stock-frozen-bank-dec10-v1")
UNIT = "horizon-qualify-230-99649822-stock-frozen-bank-dec10-v1.service"
COLD = 99_641_735
END = 99_649_822
STOCK = BASE / "horizon230-99641735-bootstrap-bank-v2"
PRIOR = BASE / "horizon230-99641735-corrected-disk-v1/terminal.json"
PRIOR_SHA = "70468347a47cbf996fe66251b53b15d687a220070fff78c74165000c88703160"
PROOF = BASE / "horizon230-99641735-corrected-private-verification-v4/verified-drain.json"
PROOF_SHA = "d9e43490118ed473e21f6093fcfe437ceaa77790f050053e19a01068b1170c7f"
SOURCE = BASE / "horizon230-99649822-next-source-dec10-v1/source-proposal.json"
SOURCE_SHA = "5a6301b5f9eb37a400e4de6be9dcc6d703e97ae3a69913fb77e8872a68eea962"
CUSTODY = BASE / "horizon230-99641735-successor-bootstrap-intake-dec10-v1/custody.json"
CUSTODY_SHA = "00616994efb0657e5000009c9b0f3fe085df8708465cfbb531c2893737b23ff4"
STOCK_SCOPE = "2ae7ed4ef2194ee3413d6585f2d512076e708397c15a4db7194926622b1cf084"
STOCK_DRAIN = "6d3061c1c53b343fe2c059856959a16ea03ca2a4c9500fc45d97298dfb8a71bf"
OLD_ACTOR = BASE / "horizon230-99641735-corrected-bank-dec10-v1/probe-230.py"
OLD_SHA = "aa2e72fccd7dfc5ce32f1e8d2f8edeff6c167bf19b7840c5b9d80b4ff07a622c"
CONSENSUS = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
             "transaction_count", "tick_height", "slot_complete")
ROSTER = BASE / "horizon264-114114098-private-verification-controls-dec10-v1/native-roster-release.json"
ROSTER_SHA = "c01412e4695e12fe28368614a9fbe5b4530de1b1ca9271b4054abf2b4edb0a05"


def ref(path, sha=None, owner_writable=False):
    path = Path(path)
    st = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not st.st_mode & (0o022 if owner_writable else 0o222)
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
        end = os.fstat(f.fileno())
        assert (end.st_dev, end.st_ino, end.st_size, end.st_ctime_ns) == (st.st_dev, st.st_ino, st.st_size, st.st_ctime_ns)
    if sha:
        assert digest == sha, path
    return {"path": str(path), "sha256": digest}


def bound(binding, owner_writable=False):
    assert ref(binding["path"], binding["sha256"], owner_writable) == binding
    data = Path(binding["path"]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == binding["sha256"]
    return json.loads(data)


def actor_image():
    ref(OLD_ACTOR, OLD_SHA)
    s = OLD_ACTOR.read_text()
    for old, new in [
        ("horizon230-99641735-corrected-bank-dec10-v1", STATE.name),
        ("qualification-230-99641735-corrected-bank-dec10-v1", ROOT.name),
        ("horizon-qualify-230-99641735-corrected-bank-dec10-v1.service", UNIT),
        ('scope["workerless"]["sha256"]', 'scope["preceding_stock_witness"]["sha256"]'),
        ('scope["stock_bank"]', 'scope["predecessor_terminal"]'),
        ('scope["corrected_build"]', 'scope["preceding_stock_witness"]'),
    ]:
        assert old in s
        s = s.replace(old, new)
    return s.encode()


def compare(result, terminal, prior_witness, invocation):
    expected = terminal["private_output"]["terminal_checkpoint"]
    assert result["schema"] == "foundation-historical-bootstrap-bank-probe-v1"
    assert result["invocation_id"] == invocation and invocation != terminal["invocation_id"]
    assert result["worker_handshake"] == prior_witness["result"]["worker_handshake"]
    assert result["reference"] == expected and expected["slot"] == COLD
    assert result["publication_authorized"] is False and result["replay_entries_processed"] == 0
    cold = result["checkpoint"]
    assert all(type(cold[k]) is type(expected[k]) and expected[k] == cold[k] for k in CONSENSUS)
    assert type(cold["write_count"]) is int and cold["write_count"] == 0
    assert type(cold["next_write_version"]) is int and cold["next_write_version"] > 0
    assert expected["next_write_version"] == 117232131776
    assert result["comparison"] == dict(consensus_match=True, differing_consensus_fields=[],
                                        write_version_cursor_match=(cold["next_write_version"] == expected["next_write_version"]))


def make_scope(stock_digest, native, completion):
    assert stock_digest == STOCK_DRAIN and native == ref(ROSTER, ROSTER_SHA)
    stock = bound(ref(STOCK / "scope.json", STOCK_SCOPE))
    old = ref(STOCK / "verified-drain.json", STOCK_DRAIN)
    old_result = bound(old)
    assert old_result["producer_drained"] and old_result["guard_drained"]
    assert stock["backend"] == old_result["result"]["worker_handshake"]["backend_id"] == "solana-v1.6.20"
    assert stock["worker_sha256"] == "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c"
    ref(stock["worker_source"], stock["worker_sha256"])
    for field in ("guard", "probe", "mount_helper"):
        assert ref(stock[field]["path"]) == stock[field]
    predecessor = ref(PRIOR, PRIOR_SHA)
    terminal = bound(predecessor)
    verify = bound(bound(ref(PROOF, PROOF_SHA))["completion"])
    assert verify["full_poh_verified"] and verify["publication_authorized"] is False
    assert verify["terminal"] == predecessor and verify["archive"] == terminal["private_output"]["archive"]
    assert terminal["producer_drained"] and terminal["guard_drained"] and terminal["state"] == "checkpoint-verified"
    bank = terminal["private_output"]["terminal_checkpoint"]
    proposal = bound(ref(SOURCE, SOURCE_SHA))
    assert proposal["epoch"] == 230 and (proposal["first_slot"], proposal["last_slot"]) == (COLD + 1, END)
    assert (proposal["positions"], proposal["finalized_blocks"], proposal["skipped_slots"]) == (8087, 7600, 487)
    assert proposal["edges"][str(COLD)]["blockhash"] == proposal["edges"][str(COLD+1)]["previousBlockhash"] == bank["last_blockhash"]
    custody = bound(ref(CUSTODY, CUSTODY_SHA))
    meta = proposal["input_metadata"]["bootstrap"]
    assert bank["slot"] == custody["slot"] == meta["slot"] == COLD
    assert bank["accounts_hash"] == meta["accounts_hash"]
    assert int(custody["generation"]) == int(meta["generation"]) == 1633495973816648
    assert custody["crc32c"] == meta["crc32c_hash"] and custody["md5"] == meta["md5_hash"]
    file = custody["file"]
    assert file["size"] == meta["size"] == 10466621581
    assert file["sha256"] == "b249d03e8606ba79a6baf38f7c856a870efae2fb97b188ff768330c53cd9534a"
    path = Path(file["path"])
    st = path.lstat()
    assert path.resolve() == path and st.st_uid == 0 and st.st_nlink == 1 and stat.S_ISREG(st.st_mode) and not st.st_mode & 0o222
    identity = ("device", "inode", "size", "ctime_ns", "mtime_ns")
    assert tuple(file[k] for k in identity) == (st.st_dev, st.st_ino, st.st_size, st.st_ctime_ns, st.st_mtime_ns)
    genesis = stock["bindings"][1]
    ref(genesis["path"], genesis["sha256"])
    genesis["destination"] = str(ROOT / "ledger" / Path(genesis["path"]).name)
    first = {k: file[k] for k in (*identity, "path", "sha256")}
    first.update(kind="bootstrap", destination=str(ROOT / "input" / path.name))
    stock.pop("workerless")
    stock.pop("actor_source", None)
    current = bound(completion)
    assert Path(completion["path"]).parent.parent == Path("/home/ubuntu/.codex/diagnostics")
    assert bound(current["observer"], owner_writable=True)["recorded_at_utc"] and bound(current["fleet"], owner_writable=True)
    stock.update(root=str(ROOT), ledger=str(ROOT/"ledger"), scratch=str(ROOT/"scratch"), unit=UNIT,
                 worker=str(ROOT/"historical-worker"), snapshot=first["destination"], bindings=[first, genesis],
                 reference=bank, bootstrap_custody=ref(CUSTODY), predecessor_terminal=predecessor, predecessor_poh=ref(PROOF),
                 preceding_stock_witness=old, successor_source=ref(SOURCE), accepted_observation=completion,
                 native_release=native, actor=ref(STATE/"probe-230.py"),
                 check_bank_output=ref(STATE/"prepare-230.py"), scope_preparer=ref(STATE/"prepare-230.py"),
                 source_revision=bound(ref(STATE/"operator-source.json"))["revision"])
    assert stock["replay_authorized"] is False and stock["publication_authorized"] is False
    return stock


def write_file(path, data, mode):
    if not path.exists():
        with path.open("xb") as f:
            os.fchmod(f.fileno(), mode)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    assert ref(path) and path.read_bytes() == data and stat.S_IMODE(path.stat().st_mode) == mode


def record(path, value, mode=0o400):
    write_file(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode(), mode)
    return ref(path)


def main():
    import argparse
    import runpy
    import time
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("prepare", "quote", "seal"))
    parser.add_argument("revision")
    parser.add_argument("completion", type=Path)
    parser.add_argument("completion_sha")
    args = parser.parse_args()
    assert __debug__ and os.getuid() == 0
    source = "scripts/horizon_foundation_delivery247_20261124/epoch230_99649822_bank.py"
    git = ["git", "-c", "safe.directory=/home/ubuntu/workspace/jetstreamer", "-C", "/home/ubuntu/workspace/jetstreamer"]
    subprocess.run([*git, "merge-base", "--is-ancestor", args.revision, "origin/account-updates"], check=True)
    installed = subprocess.check_output([*git, "show", f"{args.revision}:{source}"])
    assert installed == subprocess.check_output([*git, "show", "origin/account-updates:" + source])
    assert installed == Path(__file__).read_bytes()
    if not STATE.exists():
        STATE.mkdir(mode=0o750)
        os.chown(STATE, 0, 1000)
    assert STATE.resolve() == STATE and STATE.stat().st_uid == 0 and not STATE.stat().st_mode & 0o022
    write_file(STATE/"prepare-230.py", installed, 0o555)
    write_file(STATE/"probe-230.py", actor_image(), 0o555)
    record(STATE/"operator-source.json", dict(revision=args.revision, source=source, previous_actor=ref(OLD_ACTOR)))
    scope = make_scope(STOCK_DRAIN, ref(ROSTER, ROSTER_SHA), ref(args.completion, args.completion_sha))
    if args.op == "prepare":
        print(json.dumps(dict(scope=scope, production_admitted=False)))
    elif args.op == "seal":
        binding = record(STATE / "scope.json", scope, 0o440)
        os.chown(STATE / "scope.json", 0, 1000)
        assert ref(STATE / "scope.json") == binding
        print(json.dumps(binding))
    else:
        actor = runpy.run_path(str(STATE/"probe-230.py"))
        native = bound(scope["native_release"])["roster"]
        assert ref(native["path"]) == native
        root = BASE / f"horizon262-foundation-roster-230-bank-quote-{time.time_ns()}"
        output = subprocess.check_output([native["path"], str(root), "--active-census-ready-226"], timeout=90)
        census = json.loads(output)
        assert ref(root / "roster.json") == census
        fit = actor["fit_candidate"](scope, census)
        print(json.dumps(record(STATE/f"quote-{time.time_ns()}.json", dict(fit=fit, native_release=scope["native_release"],
                         bootstrap=scope["bootstrap_custody"], predecessor_poh=scope["predecessor_poh"],
                         preceding_stock_witness=scope["preceding_stock_witness"], admission_issued=False))))


if __name__ == "__main__":
    main()
