"""Seal the Bank reader and bootstrap operator for epoch 162’s next interval."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from following_prepare import git, need
from eleventh162_source import inputs
from seal_twentysixth162_inputs import install
from second_interval import bind
from twentyseventh162_inputs import RT, PREVIEW, following_interval
import twentyseventh162_read as reader


STATE = RT / reader.PACKET.name
PREVIOUS = RT / "epoch162-twentysixth-input-20261201-v1"
OPERATOR = dict(path=str(PREVIOUS / "input-operator-v3/deployment-seal-receipt.json"),
                sha256="1f127606956dfe49779e345171314d968d9afc8752d9791f49d6c7d6eb4b7ad6")
STREAM = dict(path=str(PREVIOUS / "stream-v2/deployment-seal-receipt.json"),
              sha256="af920ead2976480d8cec2c7b56ddad0e67b9223d869a53cfd4c9c548aa5f650e")


def main(action):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    paths = (Path(__file__), HERE / "seal_twentysixth162_inputs.py",
             HERE / "twentyseventh162_inputs.py", Path(reader.__file__))
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes()
             for path in paths), "different input controller source")
    interval = following_interval()
    source = inputs(interval)
    vote = bind(bind(PREVIEW)["signed_bank_reference"])
    need(source["first"] == 70_167_292 and source["last"] == vote["slot"] == reader.LAST
         and vote["bank_hash"] and vote["vote_signature"], "different signed checkpoint")
    result = dict(revision=revision, preview=PREVIEW, source=interval.source, held=interval.held, grant=interval.grant)
    if action == "seal":
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        need(STATE.resolve(strict=True) == STATE and STATE.stat().st_uid == 0
             and not STATE.stat().st_mode & 0o077, "different protected epoch 162 input state")
        result["stream"] = install("stream-v2", STREAM, {
            "read.py": HERE / "twentyseventh162_read.py",
            "TWENTYSEVENTH_INPUT_SOURCE.json": Path(interval.source["path"]),
        }, result, state=STATE, previous="twentysixth")
        result["operator"] = install("input-operator-v3", OPERATOR, {
            "twentyseventh162_read.py": HERE / "twentyseventh162_read.py",
            "twentyseventh162_inputs.py": HERE / "twentyseventh162_inputs.py",
        }, result, state=STATE, previous="twentysixth")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint evidence owner")
    os.umask(0o077)
    print(json.dumps(main(args.action), sort_keys=True), flush=True)
