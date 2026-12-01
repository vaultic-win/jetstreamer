"""Bind the next epoch 169 interval to the verified slot 73,389,294 closure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73382400 as predecessor
from following_prepare import git, need, read, reference, save, seal
from derive_ram170_writer import once
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run


prior = predecessor.prior
P = predecessor.P.with_name("epoch169-after-73389294-20261201-v1")
PREV = predecessor.ROOT
ROOT = PREV.with_name("epoch169-from-73389294-20261201-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FIRST, LAST = 73_389_295, 73_396_174
IID = "73fb8952ca804c84931656d6bb434356"
PAIR_SHA = "965370cb1de8c4da98c3b39391e22d5f3cd2c1e781f9ca6815fc18e79c932a73"
BOOT_HASH = "a07f9c48844f374b2b2f231e11f049b62d9490b722a0a0667f6f0705bae13f49"
META = dict(path=str(P / "GENERATION_73396174.json"),
            sha256="6f6378e53f2d925ee12471bea04055bf5c5624a6d2d4678a2e510db7595ad0e6")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="445651307baa1acad551e872f5558c60ce7ded61451e0dfccb407befcb4187d2")
TERMINAL = dict(path=str(PREV / "split-v1/TERMINAL.json"),
                sha256="202c821371775382211895d082cbbed5f2332ea701d100714c66749b1d0bb244")
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73382400_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="3f24d4424b7a2b6f0b3028d96818b8b802e596b9740d40f5d2af4def3cc3bdf9")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="3b8a3697f5c85845eeee9612fa97bc6de83b8c5336b213bc402a7e72b155130e")
BANK = dict(path=str(PREV / "STREAMED_TERMINAL_BANK.json"),
            sha256="a2308870b4a6b09936dc765bc330c296a849e24dc667fe5a5874b18a8a4b4f60")
ACCOUNTING = "checkpoint_169_73382400_accounting"


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787439194827, 2142287310, 1634787440930099, 2143658523),
                               stream_ref=BANK)


def check_closure():
    terminal, grant, progress = (read(pin) for pin in (TERMINAL, GRANT, PROGRESS))
    need(terminal["private_checkpoint_matched"] and terminal["grant"] == progress["grant"] == GRANT
         and terminal["held"] == progress["held"] == grant["held"]
         and terminal["archive"]["typed_manifest"]["terminal"]["slot"] == FIRST - 1
         and progress["actor"]["invocation"] == grant["iid"] == IID
         and progress["transaction_delta"] > 0 and not progress["canonical_or_r2_writes"],
         "different verified predecessor or protected replay progress")


def physical_operator():
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(git(repo, "show", revision + ":" + str(Path(__file__).relative_to(repo))) == Path(__file__).read_bytes(),
         "unpublished successor input operator")
    handoff = reference(ROOT / "INPUT_HANDOFF.json")
    source = read(handoff)
    operator = source["operator"]
    old = ROOT / "input-operator-v1"
    need(operator == reference(old / "deployment-seal-receipt.json") and source["predecessor"] == TERMINAL,
         "different qualified successor packet")
    prior.package(operator)
    stage = (old / "stage.py").read_text()
    stage = once(stage, "OP = ROOT/'input-operator-v1'", "OP = ROOT/'input-operator-v2'")
    anchor = "    physical = runpy.run_path(str(source))['compiler_disk']({'ref':ref,'read':read}, provider, q)"
    stage = once(stage, anchor, """    for member in read(q['package'])['members']:
        if member['name'] == 'compiler_funding_146.py':
            source = provider / member['name']
            need(ref(source)['sha256'] == member['sha256'], 'different shared finalizer physical model')
            break
""" + anchor)
    compile(stage, "stage.py", "exec")
    staging = ROOT / "input-source-v2"
    staging.mkdir(mode=0o700, exist_ok=True)
    prior.persist(staging / "stage.py", stage.encode(), 0o444)
    members = {"stage.py": (staging / "stage.py", 0o444), "stream.py": (old / "stream.py", 0o444)}
    deployed = seal(ROOT / "input-operator-v2", members, ROOT / "INPUT_OPERATOR_V2_PLAN.json")
    return save(ROOT / "INPUT_PHYSICAL_HANDOFF.json", dict(
        source_revision=revision, inputs=handoff, operator=deployed, predecessor=TERMINAL,
    ))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "close", "physical"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the bound receipt owner")
    os.umask(0o077)
    check_closure()
    if args.mode == "check":
        material()
        result = dict(first=FIRST, last=LAST, terminal=TERMINAL)
    else:
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if args.mode == "physical":
                result = physical_operator()
            else:
                result = run("close", sys.modules[__name__], accounting=ACCOUNTING,
                             closed_options=dict(progress=PROGRESS))
    print(json.dumps(result, sort_keys=True), flush=True)
