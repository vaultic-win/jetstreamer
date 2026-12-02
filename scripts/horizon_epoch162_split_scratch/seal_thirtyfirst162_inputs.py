"""Prepare and seal epoch 162's checkpoint reader and bootstrap operator."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from closed_successor import persist
from eleventh162_source import inputs, verify_bank
from following_prepare import git, need, read
from quarter_twentyfifth162_inputs import derive
from seal_twentysixth162_inputs import install
from thirtyfirst162_inputs import RT, PREVIEW, SIZES, checked_closure, following_interval, require_handoff
import thirtyfirst162_read as reader


STATE = RT / reader.PACKET.name
PREVIOUS = RT / "epoch162-thirtieth-input-20261202-v1"
OPERATOR = dict(path=str(PREVIOUS / "input-operator-v3/deployment-seal-receipt.json"),
                sha256="0bff15de64ffdd66929c21b66e8588d757a7c24daf68dc688810e2798d365dd1")
STREAM = dict(path=str(PREVIOUS / "stream-v2/deployment-seal-receipt.json"),
              sha256="b0d638c0d6e8b15512e9c35b1c31688b28370e5d364bb955cd5f80037a79600e")


def source_bytes(interval):
    preview = read(PREVIEW)
    boot_read = read(interval.boot_read)
    boot = read(preview["generations"][str(interval.boot)])
    terminal = read(preview["generations"][str(interval.last)])
    vote = read(preview["signed_bank_reference"])
    need((boot["generation"], boot["size"]) == (interval.bootstrap_generation, SIZES[0])
         and (terminal["generation"], terminal["size"]) == (reader.GENERATION, reader.SIZE)
         and vote["slot"] == reader.LAST and vote["bank_hash"] and vote["last_blockhash"] and vote["vote_signature"],
         "different snapshot generation or signed checkpoint")
    for key in ("block", "finalized_transaction", "native_decode"):
        read(vote[key])
    checked_closure(interval, verify_bank(interval.boot_read, boot, interval.boot))
    keys = ("epoch", "first", "last", "positions", "encoded_positions", "indexed_bytes", "interval_sha256")
    source = {key: preview[key] for key in keys}
    source.update(schema="horizon-162-thirtyfirst-terminal-generation-v1",
                  preceding_terminal=boot_read["receipt"], independent_bank_verified=False, terminal=terminal)
    contents = (json.dumps(source, indent=2) + "\n").encode()
    need(sha256(contents).hexdigest() == interval.source["sha256"], "different terminal source packet")
    return contents


def directory(path, owner, group, mode):
    try:
        path.mkdir(mode=mode)
    except FileExistsError:
        pass
    else:
        os.chown(path, owner, group)
        path.chmod(mode)
    st = path.lstat()
    need(stat.S_ISDIR(st.st_mode) and path.resolve(strict=True) == path
         and (st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)) == (owner, group, mode)
         and st.st_dev == Path("/home/sol").stat().st_dev, "unsafe checkpoint directory: " + str(path))


def package_members(interval):
    return {
        "stream": ("stream-v2", STREAM, {
            "read.py": Path(reader.__file__),
            "THIRTYFIRST_INPUT_SOURCE.json": Path(interval.source["path"]),
        }),
        "operator": ("input-operator-v3", OPERATOR, {
            "thirtyfirst162_read.py": Path(reader.__file__),
            "thirtyfirst162_inputs.py": HERE / "thirtyfirst162_inputs.py",
            "eleventh162_source.py": HERE / "eleventh162_source.py",
            "thirteenth162_inputs.py": HERE / "thirteenth162_inputs.py",
        }),
    }


def main(action):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    names = ("seal_thirtyfirst162_inputs.py", "seal_twentysixth162_inputs.py", "quarter_twentyfifth162_inputs.py",
             "thirtyfirst162_inputs.py", "eleventh162_source.py", "thirteenth162_inputs.py", "thirtyfirst162_read.py")
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes()
             for path in (HERE / name for name in names)), "different input controller source")
    if action == "seal":
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    interval = following_interval()
    contents = source_bytes(interval)
    if action in ("prepare", "seal"):
        directory(STATE, 0, 0, 0o700)
        directory(interval.packet, 0, 1003, 0o710)
        directory(interval.packet / "bank", 1001, 1003, 0o700)
        persist(Path(interval.source["path"]), contents)
    pair = inputs(interval)
    preview = read(PREVIEW)
    need(all(pair[key] == preview[key] for key in ("source_index", "source_index_manifest", "version_list")),
         "different retained source provenance")
    result = dict(revision=revision, preview=PREVIEW, source=interval.source, thirtieth_closure=require_handoff(interval),
                  positions=pair["positions"], encoded_positions=pair["encoded_positions"], indexed_bytes=pair["indexed_bytes"])
    for key, (target, inherited, added) in package_members(interval).items():
        if action == "seal":
            result[key] = install(target, inherited, added, result.copy(), state=STATE, previous="thirtieth")
        else:
            derive(Path(inherited["path"]).parent, inherited["sha256"], {})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint evidence owner")
    os.umask(0o077)
    print(json.dumps(main(args.action), sort_keys=True), flush=True)
