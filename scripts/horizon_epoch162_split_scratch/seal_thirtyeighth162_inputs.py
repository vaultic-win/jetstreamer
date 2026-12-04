"""Prepare and seal epoch 162's checkpoint reader and bootstrap operator."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from closed_successor import persist
from eleventh162_source import inputs, verify_bank
from following_prepare import git, need, read
from quarter_twentyfifth162_inputs import derive
from seal_twentysixth162_inputs import install
from thirtyeighth162_inputs import RT, PREVIEW, SIZES, checked_closure, following_interval
import thirtyeighth162_read as reader


STATE = RT / reader.PACKET.name
PREVIOUS = RT / "epoch162-thirtyseventh-input-20261203-v1"
OPERATOR = dict(path=str(PREVIOUS / "input-operator-v3/deployment-seal-receipt.json"),
                sha256="eda3a2e3e1bb98e0e0ca1c16545ea2bed207342c3e8b7e5d079337e68a062b18")
STREAM = dict(path=str(PREVIOUS / "stream-v2/deployment-seal-receipt.json"),
              sha256="12af30bdcc2379ccdc49b1f034ce71e33bd657bfdd66e92d0ffb7a902286b4fd")
PRIOR_ROUTE = dict(path=str(PREVIOUS / "project-route.json"), sha256=reader.ROUTE_SHA)
ROUTE = STATE / "project-route.json"
ROUTE_REPLACEMENTS = {
    "tenth162_terminal_operator.py": (
        (f"ROUTE = Path('{PRIOR_ROUTE['path']}')", f"ROUTE = Path('{ROUTE}')"),
    ),
    "eleventh162_bootstrap_operator.py": (
        ("from thirtyseventh162_read import ROUTE_SHA", "from thirtyeighth162_read import ROUTE_SHA"),
    ),
}


def project_route():
    route = read(PRIOR_ROUTE)
    account = route["gcloud_account"]
    contents = Path(PRIOR_ROUTE["path"]).read_bytes()
    need(sha256(contents).hexdigest() == reader.ROUTE_SHA, "different configured GCS project route")
    parent = derive(Path(OPERATOR["path"]).parent, OPERATOR["sha256"], ROUTE_REPLACEMENTS)
    return account, contents, {name: parent[name][0] for name in ROUTE_REPLACEMENTS}


def source_bytes(interval):
    preview = read(PREVIEW)
    boot_read = read(interval.boot_read)
    boot = read(preview["generations"][str(interval.boot)])
    terminal = read(preview["generations"][str(interval.last)])
    vote = read(preview["signed_votes"]["terminal"]["reference"])
    need((boot["generation"], boot["size"]) == (interval.bootstrap_generation, SIZES[0])
         and (terminal["generation"], terminal["size"]) == (reader.GENERATION, reader.SIZE)
         and vote["slot"] == reader.LAST and vote["bank_hash"] and vote["last_blockhash"] and vote["vote_signature"],
         "different snapshot generation or signed checkpoint")
    for key in ("block", "finalized_transaction", "native_decode"):
        read(vote[key])
    verify_bank(interval.boot_read, boot, interval.boot)
    keys = ("epoch", "first", "last", "positions", "encoded_positions", "indexed_bytes", "interval_sha256")
    source = {key: preview[key] for key in keys}
    source.update(schema="horizon-162-thirtyeighth-terminal-generation-v1",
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
            "THIRTYEIGHTH_INPUT_SOURCE.json": Path(interval.source["path"]),
            "project-route.json": ROUTE,
        }),
        "operator": ("input-operator-v3", OPERATOR, {
            "thirtyeighth162_read.py": Path(reader.__file__),
            "thirtyeighth162_inputs.py": HERE / "thirtyeighth162_inputs.py",
            "eleventh162_source.py": HERE / "eleventh162_source.py",
            "thirteenth162_inputs.py": HERE / "thirteenth162_inputs.py",
            **operator_members,
        }),
    }


def main(action):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    names = ("seal_thirtyeighth162_inputs.py", "seal_twentysixth162_inputs.py", "quarter_twentyfifth162_inputs.py",
             "thirtyeighth162_inputs.py", "eleventh162_source.py", "thirteenth162_inputs.py", "thirtyeighth162_read.py")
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
    coverage = read(preview["coverage"])
    need(pair["source_index"] == coverage["index"] and pair["source_index_manifest"] == coverage["index_manifest"]
         and pair["version_list"] == preview["version_list"],
         "different retained source provenance")
    result = dict(revision=revision, preview=PREVIEW, source=interval.source, thirtyseventh_closure=closure,
                  positions=pair["positions"], encoded_positions=pair["encoded_positions"], indexed_bytes=pair["indexed_bytes"],
                  project_route=dict(path=str(ROUTE), sha256=reader.ROUTE_SHA))
    for key, (target, inherited, added) in package_members(interval, {name: operator_source / name for name in operator_bytes}).items():
        if action == "seal":
            result[key] = install(target, inherited, added, result.copy(), state=STATE, previous="thirtyseventh")
        else:
            derive(Path(inherited["path"]).parent, inherited["sha256"], {})
    return result


def sealed_inputs(stream_sha, operator_sha):
    checked = main("check")
    git(HERE.parents[1], "merge-base", "--is-ancestor", checked["revision"], "origin/account-updates")
    pins = {}
    for name, folder, digest, parent in (
        ("stream", "stream-v2", stream_sha, STREAM),
        ("operator", "input-operator-v3", operator_sha, OPERATOR),
    ):
        directory = STATE / folder
        files = derive(directory, digest, {})
        provenance = json.loads(files["SOURCE.json"][0])
        need(provenance["quarter_core_parent"] == parent
             and all(provenance[key] == value for key, value in checked.items() if key != "revision"),
             "sealed checkpoint stage differs from the qualified input pair")
        git(HERE.parents[1], "merge-base", "--is-ancestor", provenance["revision"], "origin/account-updates")
        pins[name] = dict(path=str(directory / "deployment-seal-receipt.json"), sha256=digest)
    need(provenance["stream"]["sha256"] == pins["stream"]["sha256"]
         and provenance["stream"]["path"] == pins["stream"]["path"], "different sealed stream pairing")
    return pins


def advance(qualified):
    operator = Path(qualified["operator"]["path"]).with_name("thirtyeighth162_inputs.py")
    entry = ["/usr/bin/python3", "-IB", str(operator)]
    deadline = time.monotonic() + 9_000

    def fleet():
        return max(RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda path: path.stat().st_mtime_ns)

    def invoke(argv, timeout):
        result = subprocess.run([*entry, *argv], capture_output=True, text=True, timeout=timeout)
        print(result.stdout, end="", flush=True)
        print(result.stderr, end="", file=sys.stderr, flush=True)
        return result

    def funded_action(*action):
        deferred = {
            "ValueError: the funded terminal read would overbook the fleet or cross its next sample",
            "ValueError: bootstrap restore does not fit the current fleet",
            "ValueError: terminal run lost its cadence window",
            "ValueError: bootstrap lost its cadence window",
        }
        while time.monotonic() < deadline:
            previous = fleet()
            result = invoke(action, 460)
            if result.returncode == 0:
                return
            lines = result.stderr.rstrip().splitlines()
            last_line = lines[-1] if lines else ""
            busy = last_line == "BlockingIOError: [Errno 11] Resource temporarily unavailable"
            manager_read_timed_out = (
                not result.stdout and "in predecessor_closure" in result.stderr
                and last_line.startswith("subprocess.TimeoutExpired: Command '['/usr/bin/systemctl', 'show',")
                and "horizon-qualify-162-thirtyseventh-replay-20261203-v1.service" in last_line
            )
            if busy or manager_read_timed_out:
                time.sleep(4)
                continue
            if last_line not in deferred and "cadence needs its current accepted fleet" not in last_line:
                result.check_returncode()
            while time.monotonic() < deadline and fleet() == previous:
                time.sleep(4)
        raise TimeoutError("no accepted fleet window for epoch 162 " + action[0])

    # Each funded action computes and consumes its own fresh quote under one lock.
    funded_action("stream", "--stream-seal", qualified["stream"]["sha256"])
    subprocess.run([*entry, "verify"], check=True)
    funded_action("restore")
    subprocess.run([*entry, "bind"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "prepare", "check", "seal", "advance", "resume", "check-sealed"))
    parser.add_argument("--stream-sha256")
    parser.add_argument("--operator-sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint evidence owner")
    os.umask(0o077)
    if args.action in ("resume", "check-sealed"):
        need(args.stream_sha256 and args.operator_sha256, "use both exact existing deployment digests")
        qualified = sealed_inputs(args.stream_sha256, args.operator_sha256)
        if args.action == "resume":
            advance(qualified)
        else:
            print(json.dumps(qualified, sort_keys=True), flush=True)
    elif args.action == "advance":
        advance(main("seal"))
    else:
        print(json.dumps(main(args.action), sort_keys=True), flush=True)
