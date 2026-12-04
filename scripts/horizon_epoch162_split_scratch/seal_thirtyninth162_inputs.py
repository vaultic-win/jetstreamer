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
from thirtyninth162_inputs import RT, PREVIEW, PREVIEW_ROOT, checked_closure, following_interval, source_bytes
import thirtyninth162_read as reader


STATE = RT / reader.PACKET.name
PREVIOUS = RT / "epoch162-thirtyeighth-input-20261203-v1"
OPERATOR = dict(path=str(PREVIOUS / "input-operator-v3/deployment-seal-receipt.json"),
                sha256="e00644d84afc543f1b7b28a1923369814c3fa26f8dddd83ab9c0da9477caa664")
STREAM = dict(path=str(PREVIOUS / "stream-v2/deployment-seal-receipt.json"),
              sha256="bfef7b94fefce17b82396c79f8d6c32b531a9918ebac1473b0c4ed0cef2a4046")
PRIOR_ROUTE = dict(path=str(PREVIOUS / "project-route.json"), sha256=reader.ROUTE_SHA)
ROUTE = STATE / "project-route.json"
ROUTE_REPLACEMENTS = {
    "tenth162_terminal_operator.py": (
        (f"ROUTE = Path('{PRIOR_ROUTE['path']}')", f"ROUTE = Path('{ROUTE}')"),
    ),
    "eleventh162_bootstrap_operator.py": (
        ("from thirtyeighth162_read import ROUTE_SHA", "from thirtyninth162_read import ROUTE_SHA"),
    ),
}


def project_route():
    route = read(PRIOR_ROUTE)
    account = route["gcloud_account"]
    contents = Path(PRIOR_ROUTE["path"]).read_bytes()
    need(sha256(contents).hexdigest() == reader.ROUTE_SHA, "different configured GCS project route")
    parent = derive(Path(OPERATOR["path"]).parent, OPERATOR["sha256"], ROUTE_REPLACEMENTS)
    return account, contents, {name: parent[name][0] for name in ROUTE_REPLACEMENTS}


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
            "THIRTYNINTH_INPUT_SOURCE.json": Path(interval.source["path"]),
            "project-route.json": ROUTE,
        }),
        "operator": ("input-operator-v3", OPERATOR, {
            "thirtyninth162_read.py": Path(reader.__file__),
            "thirtyninth162_inputs.py": HERE / "thirtyninth162_inputs.py",
            "eleventh162_source.py": HERE / "eleventh162_source.py",
            "thirteenth162_inputs.py": HERE / "thirteenth162_inputs.py",
            **operator_members,
        }),
    }


def main(action):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    names = ("seal_thirtyninth162_inputs.py", "seal_twentysixth162_inputs.py", "quarter_twentyfifth162_inputs.py",
             "thirtyninth162_inputs.py", "eleventh162_source.py", "thirteenth162_inputs.py", "thirtyninth162_read.py")
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes()
             for path in (HERE / name for name in names)), "different input controller source")
    if action == "seal":
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    contents = source_bytes()
    account, route_bytes, operator_bytes = project_route()
    if action == "preview":
        return dict(revision=revision, preview=PREVIEW,
                    source=dict(path=str(PREVIEW_ROOT / "TERMINAL_SOURCE.json"), sha256=reader.SOURCE_SHA),
                    predecessor_activation_pending=True, account=account, route_sha256=reader.ROUTE_SHA)
    interval = following_interval()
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
    result = dict(revision=revision, preview=PREVIEW, source=interval.source, thirtyeighth_closure=closure,
                  positions=pair["positions"], encoded_positions=pair["encoded_positions"], indexed_bytes=pair["indexed_bytes"],
                  project_route=dict(path=str(ROUTE), sha256=reader.ROUTE_SHA))
    for key, (target, inherited, added) in package_members(interval, {name: operator_source / name for name in operator_bytes}).items():
        if action == "seal":
            result[key] = install(target, inherited, added, result.copy(), state=STATE, previous="thirtyeighth")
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
    operator = Path(qualified["operator"]["path"]).with_name("thirtyninth162_inputs.py")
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
                and "horizon-qualify-162-thirtyeighth-replay-20261203-v1.service" in last_line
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
