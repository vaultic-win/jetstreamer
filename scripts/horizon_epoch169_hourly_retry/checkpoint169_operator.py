"""Qualify and stage the compact epoch 169 operator for the checkpoint at slot 73,272,879."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import successor169_operator as preceding

base = preceding.previous
bind, need, ref, one = base.bind, base.need, base.reference, base.one
prior = preceding.Successor
STAGE = base.prior.PRIVATE / "epoch169-after-73265924-20261128.Kmm87nlo"
ROOT = base.prior.RT / "epoch169-from-73265924-20261128-v1"
PAIR = base.pinned(STAGE / "CHECKPOINT_PAIR.json", "77bafa9caf5b3416769bfddc5ed97b2c03661e0c6671308fff0fab8b29c7f494")


class Checkpoint(prior):
    first, last = 73_265_925, 73_272_879
    base = ROOT
    run = preceding.previous.prior.PRIVATE / ROOT.name
    pkg = ROOT / "operator-48-v1"
    alias = "/run/horizon-169-from-73265924-v1"
    unit = "horizon-qualify-169-from-73265924-20261128-v1.service"
    field = "current_private169_from_73265924"
    previous_iid = "06c73ab4de3142cc861bc9a8415c791c"
    previous_root, previous_pkg = prior.base, prior.pkg
    previous_unit, previous_first = prior.unit, prior.first
    previous_alias, previous_run = prior.alias, prior.run
    generations = (1634787429957937, 1634787431028628)
    sizes = (2_100_964_921, 2_105_286_531)
    native = "2e2550c2cdb97bdada3be3aafe7df67bc5715c8b"
    sources = [Path(__file__).resolve(), Path(preceding.__file__).resolve()]
    writer_key = "checkpoint169_73265924"
    accounting_key = "checkpoint_169_73265924"

    def __init__(self, preparation_sha, terminal_sha=None):
        need(re.fullmatch(r"[0-9a-f]{64}", preparation_sha), "expected preparation SHA-256")
        self.preparation = base.pinned(ROOT / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json", preparation_sha)
        super().__init__(terminal_sha)
        info = bind(self.interface)
        need(self.interface == PREVIOUS_INTERFACE and info["terminal"]["witness"] == self.banks[0]
             and self.held == HELD and self.grant == GRANT and self.lease == LEASE
             and bind(self.preparation)["source_pair"] == PAIR and self.validation == GUARD,
             "different incumbent, source or native scope")

    @staticmethod
    def streamed(witness, index, slot):
        source_slot = (prior.first - 1, prior.last)[index]
        return (witness["schema"] == f"horizon-169-from-{source_slot}-independent-v156-bank-v1"
                and witness["version"] == "1.2.0" and not witness["payload_stored"]
                and witness["bank"]["slot"] == slot)

    def members(self, scope_sha):
        info = bind(self.interface)
        previous_info = bind(info["previous_interface"])
        model = bind(info["scope"])
        old_iid = bind(info["previous_held"])["producer_invocation_id"]
        start = model["first_slot"]
        stop = model["last_slot"]
        need((start, stop) == (self.previous_first, self.first - 1), "different predecessor interval")
        files = {}
        for member in bind(info["provider"])["members"]:
            name = member["name"]
            if not name.endswith(".py"):
                continue
            path = self.previous_pkg / name
            need(path.parent == self.previous_pkg and base.digest(path) == member["sha256"], "changed " + name)
            text = path.read_text().replace(f"from-{start-1}", f"from-{stop}")
            if name == "layout.py":
                for old, new in ((info["scope"]["sha256"], scope_sha), (info["guard"]["sha256"], self.guard["sha256"]),
                                 (info["previous_lease"]["path"], self.lease["path"]),
                                 (info["previous_lease"]["sha256"], self.lease["sha256"])):
                    text = one(text, old, new)
            elif name == "launch.py":
                text = text.replace("successor169_", self.writer_key + "_")
                text = text.replace("successor_169_", self.accounting_key + "_")
                text = one(text, "SUCCESSOR169_ENROLLMENT", self.writer_key.upper() + "_ENROLLMENT")
                text = one(text, "horizon-169-successor-fleet-price-v1", f"horizon-169-checkpoint-{stop}-fleet-price-v1")
            elif name == "status169.py":
                text = one(text, "successor169_provider.json", self.writer_key + "_provider.json")
                text = one(text, f'FIELD = "{info["field"]}"', f'FIELD = "{self.field}"')
                text = one(text, f'predecessor = fleet.get("{previous_info["field"]}")', f'predecessor = fleet.get("{info["field"]}")')
                text = one(text, old_iid, self.previous_iid)
            elif name == "terminal_bank.py":
                text = one(text, self.banks[0]["path"], self.banks[1]["path"])
                text = one(text, self.banks[0]["sha256"], self.banks[1]["sha256"])
                text = one(text, f"TARGET = {stop}", f"TARGET = {self.last}")
            elif name == "close.py":
                text = one(text, f'({start},{stop - start + 1})', f'({self.first},{self.last - self.first + 1})')
                text = one(text, f'manifest["bootstrap"]["slot"] == {start-1}', f'manifest["bootstrap"]["slot"] == {stop}')
                text = one(text, f'manifest["terminal"]["slot"] == {stop}', f'manifest["terminal"]["slot"] == {self.last}')
                text = one(text, f"checkpoint slot={stop} ", f"checkpoint slot={self.last} ")
            ast.parse(text, filename=name)
            files[name] = text.encode()
        need(set(files) == {"layout.py", "launch.py", "status169.py", "terminal_bank.py", "close.py"}, "incomplete operator")
        return files


PREVIOUS_INTERFACE = base.pinned(prior.base / "INTERFACE_48.json", "6e0f373ff218e09660f615f00ae3711c1de6620d64d6af5762a90862ed473486")
HELD = base.pinned(prior.base / "split-v1/HELD_OWNER.json", "ff8a013b7ef69a85a764c48782ab2527850b32a3ed6c00fe2b5bbc84207f4821")
GRANT = base.pinned(prior.base / "split-v1/GRANT.json", "dd5dc377474ff40a041d0e7d64c291821e40f089d3cab25248c17549b72c01f9")
LEASE = base.pinned(prior.base / "split-v1/LEASE.json", "e9c6102e4f0656140e8c99f8e8646fdd81c4587486c33d28f63647a55ace69e2")
GUARD = base.pinned(ROOT / "static-proof-v1/NATIVE_GUARD_VALIDATED.json", "628bcfd656a08bac54dd7669bdbf6a89f16607f6d9bbbb38c92a646615d7ee76")


def record():
    pair, info, held, grant, lease, guard = map(bind, (PAIR, PREVIOUS_INTERFACE, HELD, GRANT, LEASE, GUARD))
    need(os.getuid() == 0 and ROOT.resolve(strict=True) == ROOT and ROOT.stat().st_uid == 0
         and ROOT.stat().st_mode & 0o077 == 0 and ROOT.stat().st_dev == STAGE.stat().st_dev,
         "unsafe private evidence location")
    model = bind(info["scope"])
    expected = (Checkpoint.first, Checkpoint.last, Checkpoint.last - Checkpoint.first + 1)
    need((pair["first"], pair["last"], pair["positions"]) == expected
         and model["terminal"]["witness"] == info["terminal"]["witness"] == pair["prior_native_bank"]
         and (info["first_slot"], info["last_slot"]) == (prior.first, expected[0]-1)
         and info["unit"] == held["producer_unit"] == prior.unit and held["producer_invocation_id"] == grant["iid"] == Checkpoint.previous_iid
         and bind(held["intent"])["lease"] == LEASE and grant["held"] == HELD and grant["profile"] == lease["profile"]
         and lease["profile"]["producer_memory_max"] == 48 << 30 and lease["profile"]["guard_memory_max"] == 1 << 30,
         "different previous Bank, actor, lease or cap")
    refs = [ref(STAGE / name) for name in ("incoming/BOOTSTRAP_CUSTODY.json", "bank/TERMINAL_BANK_WITNESS.json")]
    for name, item in zip(("BOOTSTRAP", "TERMINAL"), refs):
        verified = bind(ref(STAGE / f"{name}_VERIFIED.json"))
        need({"path": verified["receipt"], "sha256": verified["receipt_sha256"]} == item
             and not verified["production_launch"], "different input readback")
        bind(item)
    names = [Path(pair[k]["name"]).name for k in ("bootstrap", "terminal")]
    save = runpy.run_path(str(prior.pkg / "layout.py"))["save"]
    built = ref(STAGE / "native/COMPLETED.json")
    need(guard["seal"] == ref(ROOT / "static-v1/deployment-seal-receipt.json")
         and bind(ref(ROOT / "static-v1/SOURCE.json"))["source_commit"] == Checkpoint.native
         and bind(ref(ROOT / "static-v1/SOURCE.json"))["build_evidence"] == bind(built)["build"],
         "changed native package, sources or completed build")
    return save(ROOT / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json", dict(
        schema="horizon-169-checkpoint-73265924-preparation-v1", first=expected[0], last=expected[1], positions=expected[2],
        source_pair=PAIR, snapshot_generations=list(Checkpoint.generations), bootstrap=refs[0],
        bootstrap_bank=pair["prior_native_bank"], terminal_bank=refs[1], terminal_read=ref(STAGE / "TERMINAL_READ_COMPLETE.json"),
        predecessor_invocation=Checkpoint.previous_iid, predecessor_interface=PREVIOUS_INTERFACE, predecessor_held=HELD,
        predecessor_grant=GRANT, predecessor_lease=LEASE, profile=lease["profile"], native_source=Checkpoint.native,
        native=guard["seal"], guard_validation=GUARD, native_build=built,
        checkpoint_names=save(ROOT / "checkpoints.txt", ("\n".join(names)+"\n").encode()), production_admitted=False), 0o400)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    command = cli.add_subparsers(dest="action", required=True)
    command.add_parser("record")
    command.add_parser("check").add_argument("preparation_sha256")
    prepare = command.add_parser("prepare")
    prepare.add_argument("preparation_sha256")
    prepare.add_argument("previous_terminal_sha256")
    prepare.add_argument("published_revision")
    args = cli.parse_args()
    if args.action == "record":
        result = record()
    elif args.action == "check":
        result = preceding.check(Checkpoint(args.preparation_sha256))
    else:
        route = Checkpoint(args.preparation_sha256, args.previous_terminal_sha256)
        result = base.prepare(args.published_revision, route)
    print(json.dumps(result, sort_keys=True))
