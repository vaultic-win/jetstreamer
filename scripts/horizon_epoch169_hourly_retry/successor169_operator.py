"""Prepare the compact 169 interval after the Bank at 73,259,077, retaining its predecessor in custody."""
import argparse
import ast
import json
from pathlib import Path
import re
import runpy
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import next169_operator as previous

bind, need, one = previous.bind, previous.need, previous.one


class Successor:
    first, last = 73_259_078, 73_265_924
    previous_iid = "02db717f7c2c4d3b804a5e40aa1160f4"
    previous_root = previous.BASE
    previous_pkg = previous.PKG
    previous_unit = previous.UNIT
    previous_first = previous.FIRST
    previous_alias = previous.ALIAS
    previous_run = previous.RUN
    base = previous.prior.RT / "epoch169-from-73259077-20261128-v1"
    run = previous.prior.PRIVATE / base.name
    pkg = base / "operator-48-v1"
    unit = "horizon-qualify-169-from-73259077-20261128-v1.service"
    alias = "/run/horizon-169-from-73259077-v1"
    field = "current_private169_from_73259077"
    native = "be78af31b6435ba513383d78b6506319ae8c8ec6"
    preparation = previous.pinned(base / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json",
                                  "9cb2f060ced7bfe687131d5778f7957e2d7c5ba6b78d32a30d37c4dda889619b")
    sources = [Path(__file__).resolve()]
    generations = (1634787430542781, 1634787429957937)
    sizes = (2_104_050_325, 2_100_964_921)

    def __init__(self, terminal_sha=None):
        record = bind(self.preparation)
        pair = bind(record["source_pair"])
        need((record["first"], record["last"], record["positions"]) == (self.first, self.last, self.last-self.first+1)
             and record["native_source"] == self.native and record["snapshot_generations"] == list(self.generations)
             and record["predecessor_invocation"] == self.previous_iid and not record["production_admitted"],
             "different registered successor inputs")
        self.interface = record["predecessor_interface"]
        self.profile = record["profile"]
        self.held, self.grant, self.lease = (record["predecessor_"+k] for k in ("held", "grant", "lease"))
        self.banks = [record["bootstrap_bank"], record["terminal_bank"]]
        self.custody = record["bootstrap"]
        self.bootstrap_dir = Path(self.custody["path"]).parent
        self.metadata = [pair["bootstrap_metadata"], pair["terminal_metadata"]]
        self.terminal_read = record["terminal_read"]
        self.seal, self.validation = record["native"], record["guard_validation"]
        proof = bind(self.validation)
        self.guard, self.gate = proof["guard"], proof["hold"]
        need(record["checkpoint_names"] == previous.reference(self.base/"checkpoints.txt") and proof["seal"] == self.seal
             and self.banks[0] == pair["prior_native_bank"] and self.metadata == [previous.reference(Path(r["path"])) for r in self.metadata],
             "successor checkpoint or native proof changed")
        self.terminal = None
        if terminal_sha is not None:
            need(re.fullmatch("[a-f0-9]{64}", terminal_sha), "expected exact predecessor terminal SHA-256")
            self.terminal = previous.pinned(self.previous_root/"split-v1/TERMINAL.json", terminal_sha)

    @staticmethod
    def streamed(witness, index, slot):
        if index == 0:
            return previous.original_stream(witness, index, slot)
        return (witness["schema"] == "horizon-169-from-73259077-independent-v156-bank-v1"
                and witness["version"] == "1.2.0" and witness["payload_stored"] is False)

    def inputs(self):
        return previous.inputs(self)

    def history(self):
        need(self.terminal is not None, "a completed predecessor is required")
        info = bind(self.interface)
        model, end, held, grant, lease = map(bind, (info["scope"], self.terminal, self.held, self.grant, self.lease))
        package = bind(info["provider"])
        reader = Path(info["reader"]["path"])
        need(reader == self.previous_pkg/"status169.py" and previous.reference(reader) == info["reader"],
             "different sealed terminal reader")
        status = runpy.run_path(str(reader))
        event = status["native_end"](status["api"](), held)
        need(package["destination"] == str(self.previous_pkg) and model["unit"] == info["unit"] == self.previous_unit
             and model["first_slot"] == self.previous_first and model["last_slot"] == self.first-1
             and model["terminal"]["witness"] == self.banks[0] and end["private_checkpoint_matched"]
             and not end["canonical_writes"] and not end["complete_epoch"] and end["resource_credit_bytes"] == 0
             and end["held"] == grant["held"] == self.held and end["grant"] == self.grant
             and event == end["pid1"] and held["producer_invocation_id"] == grant["iid"] == self.previous_iid
             and held["producer_unit"] == info["unit"] and event["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
             and lease["profile"] == grant["profile"] == self.profile,
             "different compact predecessor, terminal verifier or booking")
        image = Path(end["image_path"])
        inode = image.lstat()
        archive = end["archive"]
        manifest = archive["typed_manifest"]
        need(image.resolve(strict=True) == image and stat.S_ISREG(inode.st_mode) and inode.st_uid == 0
             and not inode.st_mode & 0o222 and inode.st_nlink == 1 and image == self.previous_run/"mutable.ext4"
             and end["image"] == held["mounts"]["image"] == [inode.st_dev, inode.st_ino, inode.st_size]
             and inode.st_size == model["quota"]["home_output"] == 4 << 30
             and 0 < archive["bytes"] < inode.st_size and archive["sha256"] == manifest["archive_sha256"]
             and all(re.fullmatch("[a-f0-9]{64}", archive[k]) for k in ("sha256", "manifest_sha256"))
             and (manifest["epoch"], manifest["output_slot_start"], manifest["output_slot_count"]) == (169, self.previous_first, model["position_count"])
             and manifest["terminal"]["slot"] == self.first-1 and manifest["worker_executable_sha256"] == model["capped_worker"]["sha256"]
             and manifest["runtime"]["runtime_profile"] == "solana-v1.5.6"
             and manifest["runtime"]["runtime_revision"] == "01e4d0a1e9917701d1a148e1043b0ccf545c27f1"
             and end["terminal_bank"]["observed_writes"] == manifest["terminal"]["write_count"]
             and end["terminal_bank"]["observed_next_write_version"] == manifest["terminal"]["next_write_version"],
             "predecessor archive, inode or Bank cursor changed")
        return info, model, end, manifest

    def members(self, scope_sha):
        info = bind(self.interface)
        verified = bind(info["provider"])
        files = {}
        for member in verified["members"]:
            name = member["name"]
            if not name.endswith(".py"):
                continue
            path = self.previous_pkg / name
            need(path.parent == self.previous_pkg and previous.digest(path) == member["sha256"], "changed predecessor member "+name)
            text = path.read_text().replace("from-73252243", "from-73259077")
            if name == "layout.py":
                text = one(text, info["scope"]["sha256"], scope_sha)
                text = one(text, info["guard"]["sha256"], self.guard["sha256"])
                text = one(text, info["previous_lease"]["path"], self.lease["path"])
                text = one(text, info["previous_lease"]["sha256"], self.lease["sha256"])
            elif name == "launch.py":
                text = text.replace("next169_", "successor169_").replace("next_169_", "successor_169_")
                text = one(text, "NEXT169_ENROLLMENT", "SUCCESSOR169_ENROLLMENT")
                text = one(text, "horizon-169-next-fleet-price-v1", "horizon-169-successor-fleet-price-v1")
            elif name == "status169.py":
                text = one(text, "next169_provider.json", "successor169_provider.json")
                text = one(text, 'FIELD = "'+previous.FIELD+'"', 'FIELD = "'+self.field+'"')
                text = one(text, 'predecessor = fleet.get("current_private169_adjacent_hourly")',
                           'predecessor = fleet.get("'+previous.FIELD+'")')
                text = one(text, previous.IID, self.previous_iid)
            elif name == "terminal_bank.py":
                text = one(text, self.banks[0]["path"], self.banks[1]["path"])
                text = one(text, self.banks[0]["sha256"], self.banks[1]["sha256"])
                text = one(text, "TARGET = 73259077", f"TARGET = {self.last}")
                text = one(text, '"--grep=historical checkpoint slot=73252243 "', 'f"--grep=historical checkpoint slot={TARGET} "')
            elif name == "close.py":
                text = text.replace("169-next-readback", "169-from-73259077-readback")
                text = one(text, "(73252244,6834)", f"({self.first},{self.last-self.first+1})")
                text = one(text, 'manifest["bootstrap"]["slot"] == 73252243', f'manifest["bootstrap"]["slot"] == {self.first-1}')
                text = one(text, 'manifest["terminal"]["slot"] == 73259077', f'manifest["terminal"]["slot"] == {self.last}')
                text = one(text, "checkpoint slot=73259077 ", f"checkpoint slot={self.last} ")
            ast.parse(text, filename=name)
            files[name] = text.encode()
        need(set(files) == {"layout.py", "launch.py", "status169.py", "terminal_bank.py", "close.py"}, "incomplete receiver")
        return files


def check(route):
    _, names, _, _ = route.inputs()
    files = route.members("0"*64)
    fixture = {"__name__": "successor_fixture"}
    exec(compile(files["terminal_bank.py"], "terminal_bank.py", "exec"), fixture)
    layout = {"__name__": "successor_fixture"}
    exec(compile(files["layout.py"], "layout.py", "exec"), layout)
    grant = bind(route.grant)
    need(layout["PKG"] == route.pkg and layout["RUN"] == route.run and layout["UNIT"] == route.unit
         and layout["DONOR"] == Path(route.lease["path"]) and layout["DONOR_SHA"] == route.lease["sha256"]
         and layout["profile"](44) == grant["profile"] and fixture["TARGET"] == route.last,
         "different successor actor, booking or checkpoint")
    return dict(preparation=route.preparation, previous_invocation=route.previous_iid, checkpoints=names,
                members=sorted(files), terminal_fixture=fixture["fixture"](), production_started=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--prepare", metavar="PUBLISHED_REVISION")
    cli.add_argument("--previous-terminal-sha256")
    args = cli.parse_args()
    if bool(args.prepare) != bool(args.previous_terminal_sha256):
        cli.error("--prepare requires --previous-terminal-sha256")
    successor = Successor(args.previous_terminal_sha256)
    result = previous.prepare(args.prepare, successor) if args.prepare else check(successor)
    print(json.dumps(result, sort_keys=True))
