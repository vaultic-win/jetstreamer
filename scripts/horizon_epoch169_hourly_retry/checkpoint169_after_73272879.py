"""Prepare the epoch 169 interval after the native Bank at slot 73,272,879."""
import argparse
import ast
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_third_registration as incumbent
import successor169_operator as preceding

common = preceding.previous
bind, need, ref, one = common.bind, common.need, common.reference, common.one
STAGE = common.prior.PRIVATE / "epoch169-after-73272879-20261128.U0wfxVGi"
PAIR = common.pinned(STAGE / "CHECKPOINT_PAIR.json", "220746e70b2780c8841aacbc42401aefeec0b91c93d2ac8e810ad69316c0ec58")
NATIVE = "054b5bd7472495f62fd228a6b9456379f947805b"
BASE = incumbent.op.NEW.with_name("epoch169-from-73272879-20261128-v1")
PREP = BASE / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
KEY = "checkpoint169_73272879"
ACCOUNT = "checkpoint_169_73272879"
FIELD = "current_private169_from_73272879"
FOLLOWING = ["bootstrap", "terminal"]


def predecessor():
    pair = bind(PAIR)
    pins = pair["running_predecessor"]
    info, scope, held, grant, lease, post, index, progress = [
        bind(pins[k]) for k in ("interface", "scope", "held", "grant", "lease", "postguard",
                                "index_qualification", "first_protected_transactions")]
    need(pins["interface"] == incumbent.INTERFACE and info["scope"] == pins["scope"]
         and (pair["first"], pair["last"], pair["positions"]) == (73_272_880, 73_279_774, 6_895)
         and info["terminal"]["witness"] == pair["prior_native_bank"] and scope["terminal"] == info["terminal"]
         and grant["held"] == pins["held"] and grant["postguard"] == pins["postguard"] and post["fits"]
         and held["producer_unit"] == info["unit"] == incumbent.op.UNIT
         and held["producer_invocation_id"] == pins["invocation"] == grant["iid"] == "46762b8bc63547f480b93ce7a436ad17"
         and bind(held["intent"])["lease"] == pins["lease"] and grant["profile"] == lease["profile"]
         and progress["actor"]["invocation"] == pins["invocation"] and progress["grant"] == pins["grant"]
         and progress["cumulative_transactions"] > 0 and index["interface"] == pins["interface"],
         "different running predecessor, Bank, lease, or native index qualification")
    indexes = held["held_indexes"]
    need(indexes["invocation"] == pins["invocation"] and (indexes["uid"], indexes["gid"]) == (1001, 1003)
         and len(indexes["indexes"]) == len(index["actual"]["indexes"]) == 3 and
         {tuple(r["identity"]) for r in indexes["indexes"]} == {tuple(r["identity"]) for r in index["actual"]["indexes"]},
         "different incumbent compact indexes")
    completed = bind(pair["predecessor_stream"])
    bank = bind(pair["prior_native_bank"])
    need(completed["witness"] == pair["prior_native_bank"] and completed["exit"] == 0
         and completed["pid1"]["INVOCATION_ID"] == bank["invocation_id"]
         and bank["source"] == pair["bootstrap"] and bank["bank"]["slot"] == pair["first"] - 1,
         "different independent bootstrap Bank")
    return pair, pins, info


class Route(preceding.Successor):
    first, last = 73_272_880, 73_279_774
    previous_root, previous_pkg, previous_unit = incumbent.op.NEW, incumbent.op.OP, incumbent.op.UNIT
    previous_first = 73_265_925
    previous_alias = incumbent.op.ALIAS
    previous_run = common.prior.PRIVATE / previous_root.name
    previous_iid = "46762b8bc63547f480b93ce7a436ad17"
    base = BASE
    run = common.prior.PRIVATE / base.name
    pkg = base / "operator-48-v1"
    unit = "horizon-qualify-169-from-73272879-20261128-v1.service"
    alias = "/run/horizon-169-from-73272879-v1"
    field = FIELD
    native = NATIVE
    generations = (1634787431028628, 1634787430309089)
    sizes = (2_105_286_531, 2_111_679_980)
    sources = [Path(__file__).resolve(), Path(preceding.__file__).resolve(), Path(incumbent.__file__).resolve()]

    def __init__(self, preparation_sha, terminal_sha=None):
        self.preparation = common.pinned(PREP, preparation_sha)
        super().__init__(terminal_sha)
        pair, pins, info = predecessor()
        record = bind(self.preparation)
        need(record["source_pair"] == PAIR and self.interface == pins["interface"] and
             (self.held, self.grant, self.lease) == (pins["held"], pins["grant"], pins["lease"])
             and self.banks[0] == info["terminal"]["witness"] and record["predecessor_indexes"] == pins["index_qualification"]
             and record["predecessor_stream"] == pair["predecessor_stream"],
             "source preparation does not bind the incumbent's verified checkpoint and indexes")

    @staticmethod
    def streamed(witness, index, slot):
        source_slot = (Route.previous_first - 1, Route.first - 1)[index]
        return (witness["schema"] == f"horizon-169-from-{source_slot}-independent-v156-bank-v1"
                and witness["bank"]["slot"] == slot and witness["version"] == "1.2.0" and witness["payload_stored"] is False)

    def members(self, scope_sha):
        info = bind(self.interface)
        files = {}
        for item in bind(info["provider"])["members"]:
            name = item["name"]
            if not name.endswith(".py"):
                continue
            old = self.previous_pkg / name
            need(old.parent == self.previous_pkg and common.digest(old) == item["sha256"], "changed operator member " + name)
            text = old.read_text().replace(self.previous_root.name.removeprefix("epoch"), self.base.name.removeprefix("epoch"))
            text = text.replace(self.previous_alias, self.alias).replace(self.previous_pkg.name, self.pkg.name)
            if name == "layout.py":
                for a, b in [(info["scope"]["sha256"], scope_sha), (info["guard"]["sha256"], self.guard["sha256"]),
                             (info["previous_lease"]["path"], self.lease["path"]), (info["previous_lease"]["sha256"], self.lease["sha256"])]:
                    text = one(text, a, b)
            elif name == "launch.py":
                text = text.replace(incumbent.op.KEY + "_", KEY + "_").replace(incumbent.op.ACCOUNT + "_", ACCOUNT + "_")
                text = one(text, incumbent.op.KEY.upper() + "_ENROLLMENT", KEY.upper() + "_ENROLLMENT")
                text = one(text, "checkpoint-73265924-third-fleet-price-v1", "checkpoint-73272879-fleet-price-v1")
            elif name == "status169.py":
                text = one(text, incumbent.op.KEY + "_provider.json", KEY + "_provider.json")
                text = one(text, f'FIELD = "{incumbent.op.FIELD}"', f'FIELD = "{self.field}"')
                text = one(text, 'predecessor = fleet.get("current_private169_from_73259077")', f'predecessor = fleet.get("{incumbent.op.FIELD}")')
                text = one(text, "06c73ab4de3142cc861bc9a8415c791c", self.previous_iid)
                # These two failures belong to the preceding interval. Keep its sealed history available to the reader.
                text = one(text, '    failed = l.bound(model["failed_attempt"])',
                           '    prior = l.bound(model["previous_scope"])\n    failed = l.bound(prior["failed_attempt"])')
                text = one(text, 'model["closed_retry"]', 'prior["closed_retry"]')
                text = one(text, 'model["retry_terminal"]', 'prior["retry_terminal"]')
            elif name == "terminal_bank.py":
                text = one(text, self.banks[0]["path"], self.banks[1]["path"])
                text = one(text, self.banks[0]["sha256"], self.banks[1]["sha256"])
                text = one(text, f"TARGET = {self.first - 1}", f"TARGET = {self.last}")
            elif name == "close.py":
                text = text.replace("from-73265924-readback", "from-73272879-readback")
                for a, b in [("(73265925,6955)", f"({self.first},{self.last-self.first+1})"),
                             ('manifest["bootstrap"]["slot"] == 73265924', f'manifest["bootstrap"]["slot"] == {self.first-1}'),
                             ('manifest["terminal"]["slot"] == 73272879', f'manifest["terminal"]["slot"] == {self.last}'),
                             ("checkpoint slot=73272879 ", f"checkpoint slot={self.last} ")]:
                    text = one(text, a, b)
            ast.parse(text, filename=name)
            files[name] = text.encode()
        need(set(files) == {"layout.py", "launch.py", "status169.py", "terminal_bank.py", "close.py", "held169_outcome.py"}
             and files["held169_outcome.py"] == Path(info["held_outcome"]["path"]).read_bytes(),
             "missing incumbent executable index or closure checks")
        return files


def record():
    pair, pins, info = predecessor()
    need(os.geteuid() == 0 and BASE.resolve(strict=True) == BASE and BASE.stat().st_uid == 0
         and not BASE.stat().st_mode & 0o077 and BASE.stat().st_dev == STAGE.stat().st_dev, "untrusted private receipts")
    save = runpy.run_path(str(Route.previous_pkg / "layout.py"))["save"]
    lease = bind(pins["lease"])
    receipts = [ref(STAGE / p) for p in ("incoming/BOOTSTRAP_CUSTODY.json", "bank/TERMINAL_BANK_WITNESS.json")]
    for label, descriptor in zip(FOLLOWING, receipts, strict=True):
        verified = bind(ref(STAGE / (label.upper() + "_VERIFIED.json")))
        need(descriptor == dict(path=verified["receipt"], sha256=verified["receipt_sha256"]) and not verified["production_launch"],
             "missing authenticated " + label + " completion")
    validation = ref(BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json")
    guard = bind(validation)
    built = ref(STAGE / "native/COMPLETED.json")
    deployed = ref(BASE / "static-v1/deployment-seal-receipt.json")
    sources = bind(ref(BASE / "static-v1/SOURCE.json"))
    need(guard["seal"] == deployed and sources["source_commit"] == NATIVE
         and sources["build_evidence"] == bind(built)["build"] and not guard["production_started"], "changed native enrolment")
    names = [Path(pair[key]["name"]).name for key in FOLLOWING]
    return save(PREP, dict(schema="horizon-169-checkpoint-73272879-preparation-v1", source_pair=PAIR,
                first=Route.first, last=Route.last, positions=Route.last-Route.first+1, snapshot_generations=list(Route.generations),
                bootstrap=receipts[0], bootstrap_bank=pair["prior_native_bank"], terminal_bank=receipts[1],
                terminal_read=ref(STAGE / "TERMINAL_READ_COMPLETE.json"), predecessor_stream=pair["predecessor_stream"],
                predecessor_invocation=Route.previous_iid, predecessor_interface=pins["interface"], predecessor_held=pins["held"],
                predecessor_grant=pins["grant"], predecessor_lease=pins["lease"], predecessor_indexes=pins["index_qualification"],
                profile=lease["profile"], native_source=NATIVE, native=deployed, guard_validation=validation, native_build=built,
                checkpoint_names=save(BASE / "checkpoints.txt", ("\n".join(names)+"\n").encode()), production_admitted=False), 0o400)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    actions.add_parser("source")
    actions.add_parser("record")
    actions.add_parser("check").add_argument("preparation")
    prepare = actions.add_parser("prepare")
    prepare.add_argument("preparation")
    prepare.add_argument("previous_terminal")
    prepare.add_argument("published_revision")
    args = cli.parse_args()
    if args.action == "source":
        pair, owner, info = predecessor()
        result = dict(pair=PAIR, previous=owner, first=pair["first"], last=pair["last"], positions=pair["positions"])
    elif args.action == "record":
        result = record()
    elif args.action == "check":
        result = preceding.check(Route(args.preparation))
    else:
        result = common.prepare(args.published_revision, Route(args.preparation, args.previous_terminal))
    print(json.dumps(result, sort_keys=True))
