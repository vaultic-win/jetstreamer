"""Seal the generation-pinned input operators for the next epoch 162 replay."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from closed_successor import persist
from following_prepare import git, need, read, reference, seal
from quarter_twentyfifth162_inputs import derive
from twentysixth162_inputs import RT, SIGNED_BANK, following_interval
import twentysixth162_read as reader

STATE = RT / reader.PACKET.name
PREVIOUS = RT / "epoch162-twentyfifth-input-20261201-v1"
OPERATOR = dict(path=str(PREVIOUS / "input-operator-v3/deployment-seal-receipt.json"),
                sha256="68079e0687c0f17cec944a76ca91dae3df8ac7719b403cfc628954128f78080e")
STREAM = dict(path=str(PREVIOUS / "stream-v2/deployment-seal-receipt.json"),
              sha256="4145e6f80a93db44e59ada6b48848837b88e28e6cee76f7786712b2a4074a9d4")
PROOF = dict(path=str(reader.PACKET / "SOURCE_PROOF.json"),
             sha256="a70957696b44e0b081efc9d7912984016b71c8a0562922245c5dd5dab2b4df44")


def sources():
    revision = git(HERE.parents[1], "rev-parse", "HEAD").decode().strip()
    paths = [Path(__file__), HERE / "twentysixth162_inputs.py",
             HERE / "twentysixth162_read.py", HERE / "quarter_twentyfifth162_inputs.py"]
    need(all(git(HERE.parents[1], "show", f"{revision}:{p.relative_to(HERE.parents[1])}") == p.read_bytes()
             for p in paths), "different input controller source")
    interval = following_interval()
    checked = read(PROOF)
    need(checked["terminal_source"] == interval.source and checked["bootstrap_read"] == interval.boot_read
         and checked["signed_bank_reference"] == SIGNED_BANK and checked["last"] == reader.LAST
         and read(SIGNED_BANK)["slot"] == reader.LAST, "different authenticated checkpoint inputs")
    return revision, interval


def install(target, inherited, added, provenance, *, state=STATE, previous="twentyfifth"):
    directory = Path(inherited["path"]).parent
    names = derive(directory, inherited["sha256"], {})
    retired = {"SOURCE.json", f"{previous.upper()}_INPUT_SOURCE.json",
               f"{previous}162_inputs.py", f"{previous}162_read.py"}
    members = {name: (directory / name, mode) for name, (_, mode) in names.items()
               if name not in retired and name not in added}
    members.update({name: (path, 0o444) for name, path in added.items()})
    stage = state / (target + "-source")
    stage.mkdir(mode=0o700, exist_ok=True)
    need(stage.resolve() == stage and stage.stat().st_uid == 0 and not stage.stat().st_mode & 0o077,
         "unsafe input operator staging")
    metadata = stage / "SOURCE.json"
    persist(metadata, (json.dumps(dict(provenance, quarter_core_parent=inherited), sort_keys=True) + "\n").encode())
    members["SOURCE.json"] = metadata, 0o444
    return seal(state / target, members, stage / "PLAN.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint evidence owner")
    os.umask(0o077)
    revision, interval = sources()
    result = dict(revision=revision, proof=PROOF, interval=interval.source, signed_bank=SIGNED_BANK)
    if args.action == "seal":
        git(HERE.parents[1], "merge-base", "--is-ancestor", revision, "origin/account-updates")
        STATE.mkdir(mode=0o700, exist_ok=True)
        need(STATE.resolve() == STATE and STATE.stat().st_uid == 0 and not STATE.stat().st_mode & 0o077,
             "different protected epoch 162 input state")
        stream = install("stream-v2", STREAM, {
            "read.py": HERE / "twentysixth162_read.py",
            "TWENTYSIXTH_INPUT_SOURCE.json": Path(interval.source["path"]),
        }, result)
        operator = install("input-operator-v3", OPERATOR, {
            "twentysixth162_read.py": HERE / "twentysixth162_read.py",
            "twentysixth162_inputs.py": HERE / "twentysixth162_inputs.py",
        }, result)
        result.update(stream=stream, operator=operator)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
