"""Prepare the independent zero-entry stock Bank witness for the next epoch 230 segment."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon230-99657573-stock-frozen-bank-dec10-v3"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99657573-stock-frozen-bank-dec10-v3")
UNIT = "horizon-qualify-230-99657573-stock-frozen-bank-dec10-v3.service"
COLD = 99_649_822
END = 99_657_573
STOCK = BASE / "horizon230-99641735-bootstrap-bank-v2"
PRIOR = BASE / "horizon230-99649822-stock-disk-v1/terminal.json"
PRODUCER_IID = "ce3457c74d4a443ba5cc8993b9415a4a"
PROOF = BASE / "horizon230-99649822-stock-private-verification-v1/verified-drain.json"
PREVIOUS_REGISTRATION = BASE / "horizon230-99649822-stock-disk-v1/cadence-registration.json"
SOURCE = BASE / "horizon230-99657573-next-source-dec10-v1/source-proposal.json"
SOURCE_SHA = "0b240535b25b6d92b4470ac6d87b927137937ceec5396b91848c3bd793f8368f"
CUSTODY = BASE / "horizon230-99649822-ram-bootstrap-custody-dec10-v1/proof/custody.json"
CUSTODY_SHA = "7bf66edd54cff75b93166c4daf2de6b7b29f4bc227bfd64f6ec7f13e71ab910a"
STOCK_SCOPE = "2ae7ed4ef2194ee3413d6585f2d512076e708397c15a4db7194926622b1cf084"
STOCK_DRAIN = "6d3061c1c53b343fe2c059856959a16ea03ca2a4c9500fc45d97298dfb8a71bf"
OLD_ACTOR = BASE / "horizon230-99641735-corrected-bank-dec10-v1/probe-230.py"
OLD_SHA = "aa2e72fccd7dfc5ce32f1e8d2f8edeff6c167bf19b7840c5b9d80b4ff07a622c"
CONSENSUS = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
             "transaction_count", "tick_height", "slot_complete")
ROSTER = STATE / "native-roster-release.json"
ROSTER_SHA = None  # Pinned in the immutable operator package after the native build.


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
    original = 'required_ram = RAM + GUARD_RAM'
    assert s.count(original) == 1
    s = s.replace(original, 'required_ram = RAM + GUARD_RAM + preparation_resources(scope, roster, owners, guards, excluded)')
    aux = 'assert actual - guards == owners.keys(), (actual - guards, owners.keys())'
    assert s.count(aux) == 1
    s = s.replace(aux, 'assert actual - guards == owners.keys() | auxiliary_services(scope), (actual - guards, owners.keys())')
    resource_import = """
def auxiliary_services(scope):
    return set(runpy.run_path(scope["scope_preparer"]["path"])["auxiliary_owners"]())

def preparation_resources(scope, roster, owners, guards, excluded):
    return runpy.run_path(scope["scope_preparer"]["path"])["charge_auxiliary"](excluded, set(owners))
"""
    s=s.replace("def fit_candidate(scope, native_ref):",resource_import+"\n\ndef fit_candidate(scope, native_ref):")
    timing='assert 0 <= age < 1800 - TIMEOUT - 150, "require the next accepted cut or native enrollment"'
    assert s.count(timing)==1
    s=s.replace(timing,'assert 0 <= age < 1800\n        allotted = min(TIMEOUT, int(1800-age-75))\n        assert allotted >= 640, "insufficient time for the measured 616s cold restore and the guard drain before the next accepted cut"')
    s=s.replace('f"RuntimeMaxSec={TIMEOUT}"','f"RuntimeMaxSec={allotted}"').replace('deadline = time.monotonic() + TIMEOUT','deadline = time.monotonic() + allotted')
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
    assert type(expected["next_write_version"]) is int and expected["next_write_version"] > 0
    assert result["comparison"] == dict(consensus_match=True, differing_consensus_fields=[],
                                        write_version_cursor_match=(cold["next_write_version"] == expected["next_write_version"]))


def validate_release(native, operator, release, build):
    assert native == operator["native_release"]
    assert build["tests_passed"] and build["artifact"] == release["roster"]
    assert build["source_revision"] == release["source_revision"] == operator["revision"]


def make_scope(stock_digest, native, completion):
    assert stock_digest == STOCK_DRAIN and native == ref(ROSTER, ROSTER_SHA)
    release = bound(native)
    validate_release(native, bound(ref(STATE / "operator-source.json")), release, bound(release["build"]))
    stock = bound(ref(STOCK / "scope.json", STOCK_SCOPE))
    old = ref(STOCK / "verified-drain.json", STOCK_DRAIN)
    old_result = bound(old)
    assert old_result["producer_drained"] and old_result["guard_drained"]
    assert stock["backend"] == old_result["result"]["worker_handshake"]["backend_id"] == "solana-v1.6.20"
    assert stock["worker_sha256"] == "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c"
    ref(stock["worker_source"], stock["worker_sha256"])
    for field in ("guard", "probe", "mount_helper"):
        assert ref(stock[field]["path"]) == stock[field]
    registration = bound(ref(PREVIOUS_REGISTRATION, "988de9ea820bfdf484ce8a74bbd65d2ee3beec5c639969b977262ea5ab80a5fb"))
    assert registration["invocation_id"] == PRODUCER_IID
    predecessor = ref(PRIOR)
    terminal = bound(predecessor)
    verify = bound(bound(ref(PROOF))["completion"])
    assert terminal["invocation_id"] == verify["producer_invocation"] == PRODUCER_IID
    assert terminal["unit"] == registration["unit"] and terminal["last_slot"] == COLD
    assert terminal["producer"]["ExecMainStatus"] == "0" and terminal["producer"]["Result"] == "success"
    assert (verify["positions"], verify["blocks"]) == (8087, 7600)
    assert verify["skipped_slots"] == 487 and verify["terminal"] == predecessor
    assert verify["publication_authorized"] is False
    assert verify["full_poh_verified"] and verify["publication_authorized"] is False
    assert verify["terminal"] == predecessor and verify["archive"] == terminal["private_output"]["archive"]
    assert terminal["producer_drained"] and terminal["guard_drained"] and terminal["state"] == "checkpoint-verified"
    bank = terminal["private_output"]["terminal_checkpoint"]
    proposal = bound(ref(SOURCE, SOURCE_SHA))
    assert proposal["epoch"] == 230 and (proposal["first_slot"], proposal["last_slot"]) == (COLD + 1, END)
    assert (proposal["positions"], proposal["finalized_blocks"], proposal["skipped_slots"]) == (7751, 7300, 451)
    assert proposal["edges"][str(COLD)]["blockhash"] == proposal["edges"][str(COLD+1)]["previousBlockhash"] == bank["last_blockhash"]
    custody = bound(ref(CUSTODY, CUSTODY_SHA))
    meta = proposal["input_metadata"]["bootstrap"]
    assert bank["slot"] == custody["slot"] == meta["slot"] == COLD
    assert bank["accounts_hash"] == meta["accounts_hash"]
    assert int(custody["generation"]) == int(meta["generation"]) == 1633495974371476
    assert custody["crc32c"] == meta["crc32c_hash"] and custody["md5"] == meta["md5_hash"]
    volatile = Path("/run/foundation-checkpoint-ram/230/custody.json")
    assert ref(volatile)["sha256"] == CUSTODY_SHA
    path = Path(custody["path"])
    options = subprocess.check_output(["findmnt", "--mountpoint", str(path.parent), "-n", "-o", "FSTYPE,OPTIONS"], text=True).strip()
    assert options.startswith("tmpfs ") and {"ro","noswap","noexec","nodev","nosuid"} <= set(options.split(" ",1)[1].split(","))
    gcs = bound(ref(CUSTODY.with_name("gcs-restore.json"), custody["readback_sha256"]))
    st=path.lstat()
    assert st.st_dev == custody["device"] == gcs["file"]["device"] and st.st_ino == custody["inode"] == gcs["file"]["inode"]
    assert st.st_mtime_ns == gcs["file"]["mtime_ns"] and gcs["file"]["sha256"] == custody["sha256"]
    file = dict(path=str(path), device=st.st_dev, inode=st.st_ino, size=st.st_size,
                ctime_ns=st.st_ctime_ns, mtime_ns=st.st_mtime_ns, sha256=custody["sha256"])
    assert file["size"] == meta["size"] == 10477755437
    assert file["sha256"] == "ba526930a68efca6d0fd29f617cb62b3cf93cb7c7fec179fb5f92907045e40df"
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



AUX_SERVICE = "foundation-230-99657573-bank-handoff-v3.service"
AUX_LIMIT = 512 << 20
RAM_STAGE = Path("/run/foundation-checkpoint-ram")

def properties(unit):
    names="ActiveState,MainPID,InvocationID,MemoryMax,MemorySwapMax,AllowedCPUs"
    return dict(line.split("=",1) for line in subprocess.check_output(["systemctl","show",unit,"-p",names],text=True).splitlines())

def auxiliary_owners():
    result={}
    own = properties(AUX_SERVICE)
    if own["ActiveState"] in ("active","activating") and int(own["MainPID"]):
        assert int(own["MainPID"]) == os.getpid()
        assert int(own["MemoryMax"]) == AUX_LIMIT and own["MemorySwapMax"] == "0" and own["InvocationID"] and own["AllowedCPUs"] == "39"
        result[AUX_SERVICE]=AUX_LIMIT
    next_input="foundation-264-114114098-ram-snapshot-intake-v1.service"
    transfer=properties(next_input)
    if transfer["ActiveState"] in ("active","activating") and int(transfer["MainPID"]):
        launch=json.loads((RAM_STAGE/"264/launch.json").read_bytes())
        assert transfer["InvocationID"] == launch["owner"]["InvocationID"] and transfer["AllowedCPUs"]=="30-31"
        assert int(transfer["MemoryMax"])==(19<<30)+(64<<20) and transfer["MemorySwapMax"]=="0"
        assert launch["source_sha256"]=="368e9c47a9be0ab10d97c5f27327352a1956bb65206614a6382bc8ce0062d373"
        result[next_input]=int(transfer["MemoryMax"])
    units=subprocess.check_output(["systemctl","list-units","--type=service","--state=active,activating","--no-legend","--plain","qa-foundation-229-98979572-*"],text=True)
    for line in units.splitlines():
        name=line.split()[0]
        assert name.startswith("qa-foundation-229-98979572-") and any(tag in name for tag in ("build","cargo","compiler"))
        owner=properties(name)
        if owner["ActiveState"] not in ("active","activating") or not int(owner["MainPID"]): continue
        assert owner["MemorySwapMax"]=="0" and owner["AllowedCPUs"]=="20-21"
        assert 0<int(owner["MemoryMax"])<=int(40.25*(1<<30)) and len(owner["InvocationID"])==32
        result[name]=int(owner["MemoryMax"])
    return result

def charge_auxiliary(excluded, already_priced=()):
    assert {32,33,34,35,36,37,38} <= excluded and not ({30,31,39,94,95,103} & excluded)
    aux=auxiliary_owners()
    charge=sum(cap for name, cap in aux.items() if name not in already_priced)
    for epoch, cap in [(230,11<<30),(264,15<<30)]:
        base=RAM_STAGE/str(epoch)
        if not base.exists():
            assert epoch!=230
            continue
        if epoch==264 and "foundation-264-114114098-ram-snapshot-intake-v1.service" in aux:
            continue
        held=bound(ref(base/"custody.json"))
        assert held["epoch"]==epoch and held["remaining_ram_charge"]==cap
        payload=Path(held["path"])
        assert payload.parent==base/"payload" and payload.lstat().st_dev==held["device"] and payload.lstat().st_ino==held["inode"]
        assert payload.stat().st_size==held["bytes"] and not payload.stat().st_mode & 0o222
        charge+=cap
    for payload in Path("/run").glob("foundation229-cold-worker-handoff-dec10-v*/payload"):
        result=subprocess.run(["findmnt","--mountpoint",str(payload),"-n","-o","FSTYPE,OPTIONS"],text=True,capture_output=True)
        if result.returncode==1: continue
        assert result.returncode==0 and result.stdout.startswith("tmpfs ") and "noswap" in result.stdout
        size=os.statvfs(payload).f_blocks*os.statvfs(payload).f_frsize
        assert size==64<<20
        charge+=size
    return charge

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
    source = "scripts/horizon_foundation_delivery247_20261124/epoch230_99657573_bank.py"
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
    assert bound(ref(STATE/"operator-source.json"))["revision"] == args.revision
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
