"""Bind the next private epoch 169 replay to the drained checkpoint at slot 73,279,774."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import successor169_operator as preceding

common = preceding.previous
need, bind, ref, one = common.need, common.bind, common.reference, common.one
RUNTIME = common.prior.RT
STAGE = common.prior.PRIVATE / "epoch169-after-73279774-20261129-v1"
BASE = RUNTIME / "epoch169-from-73279774-20261129-v1"
PREVIOUS = RUNTIME / "epoch169-from-73272879-20261128-v2"
PREP = BASE / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
PAIR = common.pinned(STAGE / "CHECKPOINT_PAIR.json", "f18666c241991518657497532725b6801d1d0d2a40a91e6198d8c6b5483fe0d6")
CUSTODY = common.pinned(STAGE / "PREDECESSOR_CUSTODY.json", "e61e1d9013f4f137652a94e15f47b7199621ec85010f63c5a5a589e1012dd22e")
NATIVE = "e00cf80b862e60e76c4fc2f1a6c1cbe70db1d1d0"
INPUT_SEAL = common.pinned(BASE / "input-operator-v2/deployment-seal-receipt.json", "a16b8c2a22d09a94e1846f7b550120c99c56235f01d06cfd9c6988b0ad9d2822")
VALIDATION = common.pinned(BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json", "a63daddb22e6f9b668d4720e10c412563147bc9c820a521d297d24320df4f2ab")
DEPLOYMENT = common.pinned(BASE / "static-v1/deployment-seal-receipt.json", "4fc87a6bc7d7c39f7a599ef69dd2ea02bf47a2fc79bd05f68d05ec86125d74c9")
FIELD = "current_private169_from_73279774"
KEY = "checkpoint169_73279774"
ACCOUNT = "checkpoint_169_73279774"


def predecessor():
    pair, custody = bind(PAIR), bind(CUSTODY)
    pins = pair["running_predecessor"]
    info = bind(pins["interface"])
    held, grant, lease = (bind(pins[k]) for k in ("held", "grant", "lease"))
    end = bind(custody["terminal"])
    need(custody["scope"] == pins["scope"] == info["scope"] and custody["held"] == pins["held"] == grant["held"] == end["held"]
         and custody["grant"] == end["grant"] == pins["grant"] and pins["invocation"] == held["producer_invocation_id"] == grant["iid"] == Route.previous_iid
         and grant["profile"] == lease["profile"] and bind(held["intent"])["lease"] == pins["lease"] and info["unit"] == Route.previous_unit,
         "different predecessor, live lease or authenticated input pair")
    need((pair["first"], pair["last"], pair["positions"]) == (Route.first, Route.last, Route.last - Route.first + 1)
         and info["terminal"]["witness"] == custody["next_bootstrap_witness"] == pair["prior_native_bank"]
         and bind(pair["predecessor_stream"])["witness"] == info["terminal"]["witness"]
         and bind(pins["first_protected_transactions"])["actor"]["invocation"] == Route.previous_iid,
         "previous terminal, input metadata or worker evidence diverged")
    check = bind(pins["index_qualification"])
    live = held["held_indexes"]
    need(check["interface"] == pins["interface"] and live["invocation"] == Route.previous_iid
         and (live["uid"], live["gid"]) == (1001, 1003) and len(live["indexes"]) == 3
         and {tuple(r["identity"]) for r in live["indexes"]} == {tuple(r["identity"]) for r in check["actual"]["indexes"]},
         "held original index identities changed")
    return pair, pins, info


class Route(preceding.Successor):
    first, last = 73_279_775, 73_286_733
    previous_first = 73_272_880
    previous_root = PREVIOUS
    previous_pkg = PREVIOUS / "operator-48-v1"
    previous_iid = "dc7136eaea534d32b0856eb7d15c6526"
    previous_unit = "horizon-qualify-169-from-73272879-20261128-v2.service"
    previous_alias = "/run/horizon-169-from-73272879-v2"
    previous_run = common.prior.PRIVATE / PREVIOUS.name
    base = BASE
    run = common.prior.PRIVATE / BASE.name
    pkg = BASE / "operator-48-v1"
    unit = "horizon-qualify-169-from-73279774-20261129-v1.service"
    alias = "/run/horizon-169-from-73279774-v1"
    field = FIELD
    native = NATIVE
    generations = (1634787430309089, 1634787433323987)
    sizes = (2_111_679_980, 2_110_865_222)
    sources = [Path(__file__).resolve(), Path(preceding.__file__).resolve()]

    def __init__(self, preparation_sha, terminal_sha=None):
        self.preparation = common.pinned(PREP, preparation_sha)
        super().__init__(terminal_sha)
        _, pins, _ = predecessor()
        record = bind(self.preparation)
        need(record["source_pair"] == PAIR and record["predecessor_custody"] == CUSTODY
             and self.interface == pins["interface"] and (self.held, self.grant, self.lease) == tuple(pins[k] for k in ("held", "grant", "lease")),
             "unrelated 169 preparation")

    @staticmethod
    def streamed(witness, index, slot):
        origin = (Route.previous_first - 1, Route.first - 1)[index]
        return (witness["schema"] == f"horizon-169-from-{origin}-independent-v156-bank-v1" and witness["bank"]["slot"] == slot
                and witness["version"] == "1.2.0" and witness["payload_stored"] is False)

    def members(self, scope_sha):
        info = bind(self.interface)
        files = {}
        for member in bind(info["provider"])["members"]:
            name = member["name"]
            if not name.endswith(".py"):
                continue
            path = self.previous_pkg / name
            need(path.parent == self.previous_pkg and common.digest(path) == member["sha256"], "changed previous operator " + name)
            text = path.read_text().replace(self.previous_root.name.removeprefix("epoch"), self.base.name.removeprefix("epoch"))
            text = text.replace(self.previous_alias, self.alias)
            if name == "layout.py":
                for prev, current in [(info["scope"]["sha256"], scope_sha), (info["guard"]["sha256"], self.guard["sha256"]),
                                      (info["previous_lease"]["path"], self.lease["path"]), (info["previous_lease"]["sha256"], self.lease["sha256"])]:
                    text = one(text, prev, current)
            elif name == "launch.py":
                text = text.replace("checkpoint169_73272879_postguard_", KEY + "_").replace("checkpoint_169_73272879_postguard_", ACCOUNT + "_")
                text = one(text, "CHECKPOINT169_73272879_POSTGUARD_ENROLLMENT", KEY.upper() + "_ENROLLMENT")
                text = one(text, "checkpoint-73272879-postguard-fleet-price-v1", "checkpoint-73279774-fleet-price-v1")
            elif name == "status169.py":
                text = one(text, 'FIELD = "current_private169_from_73272879_postguard"', 'FIELD = "' + self.field + '"')
                text = one(text, "checkpoint169_73272879_postguard_provider.json", KEY + "_provider.json")
                text = one(text, 'predecessor = fleet.get("current_private169_from_73265924_third")', 'predecessor = fleet.get("current_private169_from_73272879_postguard")')
                text = one(text, 'prior = l.bound(model["previous_scope"])', 'completed_scope = l.bound(model["previous_scope"])\n    prior = l.bound(completed_scope["previous_scope"])')
                text = text.replace('model["unreleased_attempt"]', 'completed_scope["unreleased_attempt"]')
                text = one(text, '"46762b8bc63547f480b93ce7a436ad17"', '"' + self.previous_iid + '"')
            elif name == "terminal_bank.py":
                text = one(text, self.banks[0]["path"], self.banks[1]["path"])
                text = one(text, self.banks[0]["sha256"], self.banks[1]["sha256"])
                text = one(text, f"TARGET = {self.first - 1}", f"TARGET = {self.last}")
            elif name == "close.py":
                text = text.replace("from-73272879-readback", "from-73279774-readback")
                text = one(text, "(73272880,6895)", "(73279775,6959)")
                text = one(text, 'manifest["bootstrap"]["slot"] == 73272879', 'manifest["bootstrap"]["slot"] == 73279774')
                text = one(text, 'manifest["terminal"]["slot"] == 73279774', 'manifest["terminal"]["slot"] == 73286733')
                text = one(text, "checkpoint slot=73279774 ", "checkpoint slot=73286733 ")
            compile(text, name, "exec")
            files[name] = text.encode()
        need(set(files) == {"layout.py", "launch.py", "status169.py", "terminal_bank.py", "close.py", "held169_outcome.py"}
             and common.digest(self.previous_pkg / "held169_outcome.py") == info["held_outcome"]["sha256"], "incomplete compact operator")
        return files


def record():
    pair, pins, _ = predecessor()
    need(os.geteuid() == 0 and BASE.stat().st_uid == 0 and not BASE.stat().st_mode & 0o077, "untrusted private directory")
    save = runpy.run_path(str(Route.previous_pkg / "layout.py"))["save"]
    intake = bind(INPUT_SEAL)
    stage = BASE / "input-operator-v2/stage.py"
    need(next(x for x in intake["members"] if x["name"] == stage.name)["sha256"] == common.digest(stage), "different input operator")
    verify = runpy.run_path(str(stage))
    _, _, witness, _ = verify["inputs"]()
    receipts = {}
    completions = {}
    for phase in ("fixture", "terminal", "bootstrap"):
        pin = ref(STAGE / (phase.upper() + "_READ_COMPLETE.json"))
        evidence = bind(pin)
        need(verify["confirm"](phase, evidence["intent"], pair, witness) == pin and bind(evidence["intent"])["operator"] == INPUT_SEAL,
             "different native " + phase + " result")
        completions[phase] = pin
        receipts[phase] = evidence["receipt"]
    end = bind(completions["terminal"])
    bank = bind(receipts["terminal"])
    normalized = save(BASE / "STREAMED_TERMINAL_BANK.json", dict(booking=end["booking"], input_completion=completions["terminal"], witness=receipts["terminal"],
                      source=bank["source"], raw_archive_readback=bank["raw_archive_readback"], pid1=end["pid1"], exit=0), 0o400)
    guard = bind(VALIDATION)
    build = ref(STAGE / "native-after-merge/COMPLETED.json")
    need(guard["seal"] == DEPLOYMENT and not guard["production_started"] and bind(ref(BASE / "static-v1/SOURCE.json"))["build_evidence"] == bind(build)["build"],
         "different sealed guard, gate or source build")
    return save(PREP, dict(schema="horizon-169-checkpoint-73279774-preparation-v1", source_pair=PAIR, predecessor_custody=CUSTODY,
                first=Route.first, last=Route.last, positions=Route.last-Route.first+1, snapshot_generations=list(Route.generations),
                bootstrap=receipts["bootstrap"], bootstrap_bank=pair["prior_native_bank"], terminal_bank=receipts["terminal"], terminal_read=normalized,
                predecessor_stream=pair["predecessor_stream"], predecessor_invocation=Route.previous_iid, predecessor_interface=pins["interface"],
                predecessor_held=pins["held"], predecessor_grant=pins["grant"], predecessor_lease=pins["lease"], predecessor_indexes=pins["index_qualification"],
                profile=bind(pins["lease"])["profile"], native_source=NATIVE, native=DEPLOYMENT, guard_validation=VALIDATION, native_build=build,
                input_operator=INPUT_SEAL, input_phases=completions, checkpoint_names=save(BASE / "checkpoints.txt", (STAGE / "checkpoints.txt").read_bytes()), production_admitted=False), 0o400)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    operations = cli.add_subparsers(dest="operation", required=True)
    operations.add_parser("record")
    operations.add_parser("check").add_argument("preparation_sha")
    issue = operations.add_parser("prepare")
    issue.add_argument("preparation_sha")
    issue.add_argument("revision")
    args = cli.parse_args()
    if args.operation == "record":
        result = record()
    else:
        route = Route(args.preparation_sha, bind(CUSTODY)["terminal"]["sha256"])
        result = preceding.check(route) if args.operation == "check" else common.prepare(args.revision, route)
    print(json.dumps(result, sort_keys=True), flush=True)
