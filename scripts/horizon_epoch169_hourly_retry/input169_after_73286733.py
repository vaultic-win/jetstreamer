"""Prepare the serial input reader for epoch 169 after the accepted Bank at 73,286,733."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horizon_epoch170_checkpoint_suffix"))
from closed_successor import persist
from following_prepare import git, need, read, reference, seal

RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
STATE = RUNTIME / "epoch169-from-73286733-20261129-v1"
INPUT = Path("/home/sol/.jetstreamer-private/epoch169-after-73286733-20261129-v1")
PRIOR = RUNTIME / "epoch169-from-73279774-20261129-v1/input-operator-v2"
PARENT = dict(path=str(PRIOR / "deployment-seal-receipt.json"),
              sha256="a16b8c2a22d09a94e1846f7b550120c99c56235f01d06cfd9c6988b0ad9d2822")
PACKAGE = STATE / "input-operator-v1"
PAIR = "c9f462fa9aa8aded638c413ac00f9fd02ef3d52524047cfc185c59062b4dc74d"
CUSTODY = "f27e9ca5587f484221c7d1e34864325dd6ed411e84b42bb850dc5fe7df18ebd5"
NAMES = "96aafaf2c4c340897a5a2230119395c02e24e1d37e7fe7dc3113627e8a4633bf"
BOOTSTRAP_SHA = "23cf173e87330de66ccab73a060f61e318ab1ed2e4d2f0efff8225c747a68513"
IID = "0022ad083bb94e0bbcb86498a1d15ab4"


def replace(source, substitutions):
    for old in substitutions:
        need(old in source, "missing input operator binding " + old)
    pattern = "|".join(re.escape(key) for key in sorted(substitutions, key=len, reverse=True))
    return re.sub(pattern, lambda match: substitutions[match[0]], source)


def derive():
    parent = read(PARENT)
    need(parent["destination"] == str(PRIOR) and {m["name"] for m in parent["members"]} == {"stage.py", "stream.py"},
         "different sealed input operator")
    files = {}
    for entry in parent["members"]:
        name = entry["name"]
        path = PRIOR / name
        need(path.resolve(strict=True) == path and reference(path)["sha256"] == entry["sha256"],
             "changed input operator " + name)
        files[name] = path.read_text()
    common = {"73279774": "73286733",
              "7211d5c47fc411c211242b48e0a078ff22ee2ed425caeb163046f82c6f73fc44": BOOTSTRAP_SHA,
              "f18666c241991518657497532725b6801d1d0d2a40a91e6198d8c6b5483fe0d6": PAIR}
    files["stage.py"] = replace(files["stage.py"], common | {
        "input-operator-v2": "input-operator-v1",
        "e61e1d9013f4f137652a94e15f47b7199621ec85010f63c5a5a589e1012dd22e": CUSTODY,
        "bb2d9a1164c2ae32fe0318ab5b3f7a082ab5e35e6233da257c29907a0cf49eec": NAMES,
        "dc7136eaea534d32b0856eb7d15c6526": IID,
        "checkpoint_169_73272879_postguard_accounting": "checkpoint_169_73279774_accounting",
        "(1634787430309089,2111679980,1634787433323987,2110865222)": "(1634787433323987,2110865222,1634787437083270,2112627774)",
        "q['sixth_162_accounting']['charged']": "(q['sixth_162_accounting']['charged'] and q['seventh_162_accounting']['charged'] "
            "and q['eighth_162_accounting']['writer_enrolled'])",
    })
    files["stream.py"] = replace(files["stream.py"], common | {
        "SLOT = 73_286_733": "SLOT = 73_293_577",
        "(73_279_775, SLOT, 6_959)": "(73_286_734, SLOT, 6_844)",
        "'1634787433323987' and pin['size'] == 2_110_865_222": "'1634787437083270' and pin['size'] == 2_112_627_774",
    })
    for name, source in files.items():
        compile(source, name, "exec")
    return files


def verify_sources(stage):
    pair, custody, witness, _ = stage["inputs"]()
    metadata = read(pair["source_metadata"])
    completed = read(metadata["bootstrap_read"])
    stream = read(pair["predecessor_stream"])
    end = read(custody["terminal"])
    terminal = end["archive"]["typed_manifest"]["terminal"]
    need(pair["source_metadata"]["sha256"] == "46f584d928e9d669ee34f9424196d0a76133178b76c923fdf5a48424ef5c7019"
         and (pair["first"], pair["last"], pair["positions"]) == (73_286_734, 73_293_577, 6_844)
         and metadata["predecessor_terminal"] == custody["terminal"] and end["private_checkpoint_matched"]
         and not end["canonical_writes"] and not end["resource_credit_bytes"]
         and stream["input_completion"] == metadata["bootstrap_read"] and completed["exit"] == 0
         and stream["witness"] == completed["receipt"] == custody["next_bootstrap_witness"] == pair["prior_native_bank"]
         and metadata["bootstrap"] == completed["source"] == pair["bootstrap"] == witness["source"]
         and metadata["terminal"] == pair["terminal"] and terminal["slot"] == witness["bank"]["slot"] == pair["first"]-1
         and terminal["bank_hash"] == witness["bank"]["bank_hash"] and terminal["accounts_hash"] == witness["accounts_hash"]
         and terminal["slot_complete"] and stream["raw_archive_readback"] == witness["raw_archive_readback"],
         "checkpoint continuity, generation pin or prior full stream changed")
    return dict(pair=reference(INPUT/"CHECKPOINT_PAIR.json"), custody=reference(INPUT/"PREDECESSOR_CUSTODY.json"),
                predecessor=custody["terminal"], bootstrap_witness=pair["prior_native_bank"],
                bootstrap_sha256=BOOTSTRAP_SHA, terminal_metadata=pair["terminal_metadata"])


def prepare(install):
    sources = derive()
    stage = {"__name__": "private_input_stage"}
    exec(compile(sources["stage.py"], "stage.py", "exec"), stage)
    checked = verify_sources(stage)
    need(stage["P"] == INPUT and stage["ROOT"] == STATE and stage["OP"] == PACKAGE and stage["IID"] == IID,
         "wrong input directories or producer")
    result = dict(checked, members={n: sha256(s.encode()).hexdigest() for n,s in sources.items()},
                  phases=["fixture", "terminal", "bootstrap"])
    if install:
        repo = HERE.parents[1]
        rev = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
        need(os.geteuid() == 0 and git(repo, "show", rev+":"+str(Path(__file__).resolve().relative_to(repo)))
             == Path(__file__).read_bytes(), "input generator must match published source")
        STATE.mkdir(mode=0o700, exist_ok=True)
        need(STATE.resolve(strict=True) == STATE and STATE.stat().st_uid == 0 and not STATE.stat().st_mode & 0o077
             and STATE.stat().st_dev == INPUT.stat().st_dev, "untrusted input preparation filesystem")
        directory = STATE/"input-source-v1"
        directory.mkdir(mode=0o700, exist_ok=True)
        files = {}
        for name, source in sources.items():
            path = directory/name
            persist(path, source.encode())
            files[name] = path, 0o444
        result.update(revision=rev, operator=seal(PACKAGE, files, STATE/"INPUT_OPERATOR_V1_PLAN.json"))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["check", "seal"])
    print(json.dumps(prepare(cli.parse_args().action == "seal"), sort_keys=True))
