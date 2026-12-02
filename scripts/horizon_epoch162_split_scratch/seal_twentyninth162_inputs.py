"""Seal the Bank reader and bootstrap operator for epoch 162’s next interval."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from following_prepare import git, need, read
from eleventh162_source import inputs, verify_bank
from quarter_twentyfifth162_inputs import derive
from seal_twentysixth162_inputs import install
from twentyninth162_inputs import RT, PREVIEW, following_interval
import twentyninth162_read as reader


STATE = RT / reader.PACKET.name
PREVIOUS = RT / "epoch162-twentyeighth-input-20261202-v1"
OPERATOR = dict(path=str(PREVIOUS / "input-operator-v3/deployment-seal-receipt.json"),
                sha256="5de1e589fa89875966a6362f1e709ba8e5cb83dac0fd1c7927cd17927728e7a6")
STREAM = dict(path=str(PREVIOUS / "stream-v2/deployment-seal-receipt.json"),
              sha256="720c923d3bc585a02ea722712165797c6077f9fd7f6e1ada1a4c2c067f5e30c5")


def derive_source(interval):
    preview = read(PREVIEW)
    boot_read = read(interval.boot_read)
    boot = read(preview["generations"][str(interval.boot)])
    terminal = read(preview["generations"][str(interval.last)])
    vote = read(preview["signed_bank_reference"])
    need((boot["generation"], boot["size"]) == (interval.bootstrap_generation, 1_849_995_553)
         and (terminal["generation"], terminal["size"]) == (reader.GENERATION, reader.SIZE)
         and vote["slot"] == reader.LAST and vote["bank_hash"] and vote["last_blockhash"] and vote["vote_signature"],
         "different snapshot generation or signed checkpoint")
    verify_bank(interval.boot_read, boot, interval.boot)
    keys = ("epoch", "first", "last", "positions", "encoded_positions", "indexed_bytes", "interval_sha256")
    source = {key: preview[key] for key in keys}
    source.update(schema="horizon-162-twentyninth-terminal-generation-v1",
                  preceding_terminal=boot_read["receipt"], independent_bank_verified=False, terminal=terminal)
    contents = (json.dumps(source, indent=2) + "\n").encode()
    need(sha256(contents).hexdigest() == interval.source["sha256"], "different terminal source packet")
    return contents


def main(action):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    paths = (Path(__file__), HERE / "seal_twentysixth162_inputs.py", HERE / "quarter_twentyfifth162_inputs.py",
             HERE / "twentyninth162_inputs.py", HERE / "eleventh162_source.py",
             HERE / "thirteenth162_inputs.py", Path(reader.__file__))
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes()
             for path in paths), "different input controller source")
    interval = following_interval()
    contents = derive_source(interval)
    if action == "source":
        sys.stdout.buffer.write(contents)
        return
    source = inputs(interval)
    preview = read(PREVIEW)
    need(all(source[key] == preview[key] for key in ("source_index", "source_index_manifest", "version_list")),
         "different retained source provenance")
    result = dict(revision=revision, preview=PREVIEW, source=interval.source, held=interval.held, grant=interval.grant)
    if action == "seal":
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        need(STATE.resolve(strict=True) == STATE and STATE.stat().st_uid == 0
             and not STATE.stat().st_mode & 0o077, "different protected epoch 162 input state")
        result["stream"] = install("stream-v2", STREAM, {
            "read.py": HERE / "twentyninth162_read.py",
            "TWENTYNINTH_INPUT_SOURCE.json": Path(interval.source["path"]),
        }, result, state=STATE, previous="twentyeighth")
        result["operator"] = install("input-operator-v3", OPERATOR, {
            "twentyninth162_read.py": HERE / "twentyninth162_read.py",
            "twentyninth162_inputs.py": HERE / "twentyninth162_inputs.py",
            "eleventh162_source.py": HERE / "eleventh162_source.py",
            "thirteenth162_inputs.py": HERE / "thirteenth162_inputs.py",
        }, result, state=STATE, previous="twentyeighth")
    else:
        for pin in (STREAM, OPERATOR):
            derive(Path(pin["path"]).parent, pin["sha256"], {})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("source", "check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint evidence owner")
    os.umask(0o077)
    result = main(args.action)
    if result is not None:
        print(json.dumps(result, sort_keys=True), flush=True)
