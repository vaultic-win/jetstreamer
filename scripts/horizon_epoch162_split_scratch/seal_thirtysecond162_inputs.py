"""Prepare and seal epoch 162's checkpoint reader and bootstrap operator."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from closed_successor import persist
from eleventh162_source import inputs, verify_bank
from following_prepare import git, need, read
from quarter_twentyfifth162_inputs import derive
from seal_twentysixth162_inputs import install
from thirtysecond162_inputs import RT, PREVIEW, SIZES, checked_closure, following_interval
import thirtysecond162_read as reader


STATE = RT / reader.PACKET.name
PREVIOUS = RT / "epoch162-thirtyfirst-input-20261202-v1"
OPERATOR = dict(path=str(PREVIOUS / "input-operator-v3/deployment-seal-receipt.json"),
                sha256="2259a0e38c09f56e2f474fab9c93471676c942e6e1793301430be271f77f9636")
STREAM = dict(path=str(PREVIOUS / "stream-v2/deployment-seal-receipt.json"),
              sha256="0f298c2cb8bec9be4fb7cb96c86875cedcc992d44380726656f9d77c02b5eb60")
PRIOR_ROUTE = dict(path="/home/sol/.jetstreamer-private/epoch162-second-hourly-20261128-v1/BOOTSTRAP_CUSTODY.json",
                   sha256="d4b8475ba06485a5123df5b88f37e00ad76fb106a0b23be484a127aa58f97b16")
ROUTE = STATE / "project-route.json"
ROUTE_REPLACEMENTS = {
    "tenth162_terminal_operator.py": (
        (f"ROUTE = Path('{PRIOR_ROUTE['path']}')", f"ROUTE = Path('{ROUTE}')"),
    ),
    "eleventh162_bootstrap_operator.py": (
        ("from eleventh162_read import ROUTE_SHA", "from thirtysecond162_read import ROUTE_SHA"),
    ),
}


def project_route():
    route = read(PRIOR_ROUTE)
    account = f"gce-ci@{route['billing_project']}.iam.gserviceaccount.com"
    contents = (json.dumps(dict(route, gcloud_account=account), sort_keys=True) + "\n").encode()
    need(sha256(contents).hexdigest() == reader.ROUTE_SHA, "different configured GCS project route")
    parent = derive(Path(OPERATOR["path"]).parent, OPERATOR["sha256"], ROUTE_REPLACEMENTS)
    return account, contents, {name: parent[name][0] for name in ROUTE_REPLACEMENTS}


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
    verify_bank(interval.boot_read, boot, interval.boot)
    keys = ("epoch", "first", "last", "positions", "encoded_positions", "indexed_bytes", "interval_sha256")
    source = {key: preview[key] for key in keys}
    source.update(schema="horizon-162-thirtysecond-terminal-generation-v1",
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


def package_members(interval, operator_members):
    return {
        "stream": ("stream-v2", STREAM, {
            "read.py": Path(reader.__file__),
            "THIRTYSECOND_INPUT_SOURCE.json": Path(interval.source["path"]),
            "project-route.json": ROUTE,
        }),
        "operator": ("input-operator-v3", OPERATOR, {
            "thirtysecond162_read.py": Path(reader.__file__),
            "thirtysecond162_inputs.py": HERE / "thirtysecond162_inputs.py",
            "eleventh162_source.py": HERE / "eleventh162_source.py",
            "thirteenth162_inputs.py": HERE / "thirteenth162_inputs.py",
            **operator_members,
        }),
    }


def main(action):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    names = ("seal_thirtysecond162_inputs.py", "seal_twentysixth162_inputs.py", "quarter_twentyfifth162_inputs.py",
             "thirtysecond162_inputs.py", "eleventh162_source.py", "thirteenth162_inputs.py", "thirtysecond162_read.py")
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes()
             for path in (HERE / name for name in names)), "different input controller source")
    if action == "seal":
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    interval = following_interval()
    contents = source_bytes(interval)
    account, route_bytes, operator_bytes = project_route()
    if action == "preview":
        return dict(revision=revision, preview=PREVIEW, source=interval.source, predecessor=interval.grant,
                    account=account, route_sha256=reader.ROUTE_SHA)
    preview = read(PREVIEW)
    boot = read(preview["generations"][str(interval.boot)])
    closure = checked_closure(interval, verify_bank(interval.boot_read, boot, interval.boot))
    if action in ("prepare", "seal"):
        directory(STATE, 0, 0, 0o700)
        directory(interval.packet, 0, 1003, 0o710)
        directory(interval.packet / "bank", 1001, 1003, 0o700)
        persist(Path(interval.source["path"]), contents)
        persist(ROUTE, route_bytes)
    operator_source = STATE / "project-operator-source"
    if action == "seal":
        directory(operator_source, 0, 0, 0o700)
        for name, body in operator_bytes.items():
            persist(operator_source / name, body)
    pair = inputs(interval)
    need(all(pair[key] == preview[key] for key in ("source_index", "source_index_manifest", "version_list")),
         "different retained source provenance")
    result = dict(revision=revision, preview=PREVIEW, source=interval.source, thirtyfirst_closure=closure,
                  positions=pair["positions"], encoded_positions=pair["encoded_positions"], indexed_bytes=pair["indexed_bytes"],
                  project_route=dict(path=str(ROUTE), sha256=reader.ROUTE_SHA))
    for key, (target, inherited, added) in package_members(interval, {name: operator_source / name for name in operator_bytes}).items():
        if action == "seal":
            result[key] = install(target, inherited, added, result.copy(), state=STATE, previous="thirtyfirst")
        else:
            derive(Path(inherited["path"]).parent, inherited["sha256"], {})
    return result


def advance():
    qualified = main("seal")
    operator = Path(qualified["operator"]["path"]).with_name("thirtysecond162_inputs.py")
    entry = ["/usr/bin/python3", "-IB", str(operator)]
    subprocess.run([*entry, "stream", "--stream-seal", qualified["stream"]["sha256"]], check=True)
    for phase in ("verify", "restore", "bind"):
        subprocess.run([*entry, phase], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "prepare", "check", "seal", "advance"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint evidence owner")
    os.umask(0o077)
    if args.action == "advance":
        advance()
    else:
        print(json.dumps(main(args.action), sort_keys=True), flush=True)
