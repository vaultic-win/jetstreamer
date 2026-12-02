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
from thirtieth162_inputs import RT, PREVIEW, following_interval
import thirtieth162_read as reader


STATE = RT / reader.PACKET.name
PREVIOUS = RT / "epoch162-twentyninth-input-20261202-v1"
OPERATOR = dict(path=str(PREVIOUS / "input-operator-v3/deployment-seal-receipt.json"),
                sha256="6b7c052df44e8bb6fe5a49b7a923962590ae8263a5041c65ab980b763c0c3e12")
STREAM = dict(path=str(PREVIOUS / "stream-v2/deployment-seal-receipt.json"),
              sha256="f1df51c2543e9c7bc0d8e19a39617d4f02d06f2d96776f0aca548e45f3863308")


def derive_source(interval):
    preview = read(PREVIEW)
    boot_read = read(interval.boot_read)
    boot = read(preview["generations"][str(interval.boot)])
    terminal = read(preview["generations"][str(interval.last)])
    vote = read(preview["signed_bank_reference"])
    need((boot["generation"], boot["size"]) == (interval.bootstrap_generation, 1_850_381_889)
         and (terminal["generation"], terminal["size"]) == (reader.GENERATION, reader.SIZE)
         and vote["slot"] == reader.LAST and vote["bank_hash"] and vote["last_blockhash"] and vote["vote_signature"],
         "different snapshot generation or signed checkpoint")
    verify_bank(interval.boot_read, boot, interval.boot)
    keys = ("epoch", "first", "last", "positions", "encoded_positions", "indexed_bytes", "interval_sha256")
    source = {key: preview[key] for key in keys}
    source.update(schema="horizon-162-thirtieth-terminal-generation-v1",
                  preceding_terminal=boot_read["receipt"], independent_bank_verified=False, terminal=terminal)
    contents = (json.dumps(source, indent=2) + "\n").encode()
    need(sha256(contents).hexdigest() == interval.source["sha256"], "different terminal source packet")
    return contents


def main(action):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    paths = (Path(__file__), HERE / "seal_twentysixth162_inputs.py", HERE / "quarter_twentyfifth162_inputs.py",
             HERE / "thirtieth162_inputs.py", HERE / "eleventh162_source.py",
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
            "read.py": HERE / "thirtieth162_read.py",
            "THIRTIETH_INPUT_SOURCE.json": Path(interval.source["path"]),
        }, result, state=STATE, previous="twentyninth")
        result["operator"] = install("input-operator-v3", OPERATOR, {
            "thirtieth162_read.py": HERE / "thirtieth162_read.py",
            "thirtieth162_inputs.py": HERE / "thirtieth162_inputs.py",
            "eleventh162_source.py": HERE / "eleventh162_source.py",
            "thirteenth162_inputs.py": HERE / "thirteenth162_inputs.py",
        }, result, state=STATE, previous="twentyninth")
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
