"""Qualify the unchanged epoch 170 replay with a new barrier and append log."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from capture_73868047_unarmed import BASE, IID, LOCK, SCOPE, native_drain
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal
from funding_73800728 import physical
from next_hourly170_preflight import BODIES, LEGACY, outer_slice

RETRY = BASE / "retry-v1"
ALIAS = "/run/horizon-170-from-73868047-v1"
DRAIN = dict(path=str(BASE / f"ROOT_UNARMED_DRAIN_{IID}.json"),
             sha256="a711b43c477d816874bf13f2ad46615bd579a8f534d8a5cf8e427644c656f919")
ISSUER = dict(path=str(BASE / "operator-v1/hourly170_from_73868047_issuer.py"),
              sha256="e36117973e8974ee7a3a9a322303a7a26541eb22394bbc2f3037adf7661cb051")
SKIP = {"Type", "Restart", "KillMode", "RuntimeMaxSec", "TimeoutStopSec", "TasksMax",
        "StandardError", "ExecStart", "Description"}


def candidate():
    scope, sealed = read(SCOPE), read(DRAIN)
    actual = native_drain()
    need(all(sealed[key] == value for key, value in actual.items()), "original gate drainage changed")
    namespace = read(scope["namespace"])
    package = read(namespace["seal"])
    need(namespace["seal"] == scope["profile"]["sealed_package"]
         and namespace["source"] == scope["source_packet"] and namespace["no_host_scratch_payload"]
         and not namespace["report"]["worker_started"]
         and package["destination"] == str(BASE / "package"), "different qualified original namespace")
    for member in package["members"]:
        p = BASE / "package" / member["name"]
        need(p.resolve(strict=True) == p and p.stat().st_uid == 0 and not p.stat().st_mode & 0o222
             and reference(p)["sha256"] == member["sha256"], "changed original package member " + p.name)
    body = Path(namespace["service"]["path"]).read_text()
    need(reference(namespace["service"]["path"]) == namespace["service"], "changed original service")
    revised = dict(scope, previous_interface_for_retry=SCOPE, unreleased_failed_attempt=DRAIN)
    for field in ("actor_path", "plan_path", "release_path", "enrollment_path", "barrier"):
        revised[field] = str(RETRY / Path(scope[field]).relative_to(BASE))
    revised["log"] = str(Path(scope["run"]) / "producer-attempt2.log")
    for old, new in (
        ("BindReadOnlyPaths=" + str(BASE / "barrier") + ":", "BindReadOnlyPaths=" + str(RETRY / "barrier") + ":"),
        ("StandardOutput=append:" + scope["log"], "StandardOutput=append:" + revised["log"]),
    ):
        need(body.count(old) == 1, "different sealed retry service property")
        body = body.replace(old, new, 1)
    return scope, revised, body, namespace, package


def properties(body, revised, namespace, package):
    properties, targets = [], {}
    original = namespace["report"]["readonly_bindings"]
    members = {member["name"]: member["sha256"] for member in package["members"]}
    barrier = Path(revised["barrier"]).parent
    for line in body.splitlines():
        key, sep, value = line.partition("=")
        if not sep or key in SKIP:
            continue
        properties.append(line)
        if key != "BindReadOnlyPaths":
            continue
        source, target = value.split(":", 1)
        path = Path(source)
        info = path.stat()
        identity = [info.st_dev, info.st_ino]
        if path.is_file():
            identity += [info.st_size, info.st_mtime_ns, info.st_ctime_ns]
        if path == barrier:
            need(not any(path.iterdir()) and identity != original[target], "different empty retry barrier")
        else:
            need(identity == original[target], "changed read-only projection " + target)
        need(target not in targets, "duplicate retry namespace target")
        targets[target] = identity, members[path.name] if path.parent == BASE / "package" else None
    need(len(properties) == len(set(properties)) and targets.keys() == original.keys(),
         "different retry projection set")
    return properties, targets


def namespace_probe(body, revised, namespace, package):
    props, targets = properties(body, revised, namespace, package)
    reference_body = LEGACY / "namespace-body"
    need(reference(reference_body)["sha256"] == BODIES["namespace-body"], "different existing namespace test")
    text = reference_body.read_text()
    text = text[:text.index("gate=subprocess.run(")] + text[text.index("relevant="):]
    text = text[:text.index("print(json.dumps(")]
    workspace = HERE / "ram170_workspace.py"
    need(reference(workspace)["sha256"] == "123d7130a36b71e57db2194ceae7d4989dec9f18f7d94a4828bc23c2d063cea1",
         "different existing scratch validation")
    trailer = """
import fcntl, stat
cg = Path('/sys/fs/cgroup') / Path('/proc/self/cgroup').read_text().strip()[4:]
limits = {k: (cg / k).read_text().strip() for k in ('memory.max', 'memory.high', 'memory.swap.max', 'cpu.max')}
assert limits == {'memory.max':str(56<<30), 'memory.high':str(52<<30), 'memory.swap.max':'0', 'cpu.max':'600000 100000'}
assert (cg.parent/'memory.max').read_text().strip() == str(256<<20)
assert (cg.parent/'cpu.max').read_text().split() == ['50000', '100000']
fd = os.fstat(1)
log = Path(args['log']).lstat()
assert stat.S_ISREG(fd.st_mode) and identity(fd) == identity(log)
assert (fd.st_uid, fd.st_gid, fd.st_nlink, fd.st_size) == (0, 0, 1, 0)
assert fcntl.fcntl(1, fcntl.F_GETFL) & os.O_APPEND
scratch = mount(os.getpid(), r/'scratch')
assert not any((r/'scratch').iterdir())
print(json.dumps(dict(invocation=os.environ['INVOCATION_ID'], unit=args['unit'], readonly_bindings=checks,
                      private_mounts=True, scratch=scratch, append_log=list(identity(fd)), limits=limits,
                      same_namespace_guarded_writer_dirs=4, gate_started=False, worker_started=False)), file=sys.stderr)
"""
    program = workspace.read_text() + "\n" + text + trailer
    compile(program, "<170-retry-namespace>", "exec")
    stamp = str(time.time_ns())
    unit = "horizon-170-retry-73868047-namespace-" + stamp
    args = dict(run=revised["run"], alias=ALIAS, targets=targets, unit=unit, log=revised["log"])
    props += ["PrivateNetwork=yes", "TasksMax=64", "RuntimeMaxSec=120s", "StandardError=journal",
              "SyslogIdentifier=" + unit]
    with outer_slice(stamp) as parent:
        subprocess.run(["systemd-run", "--wait", "--quiet", "--collect", "--service-type=exec",
                        "--unit=" + unit, "--slice=" + parent, *["--property=" + item for item in props],
                        "--", "/usr/bin/python3", "-IB", "-c", program, json.dumps(args)],
                       check=True, timeout=150)
    journal = subprocess.check_output(["journalctl", "-q", "--no-pager", "-o", "json",
                                       "_SYSTEMD_UNIT=" + unit + ".service", "SYSLOG_IDENTIFIER=" + unit], text=True)
    event, = map(json.loads, journal.splitlines())
    report = json.loads(event["MESSAGE"])
    need(report["unit"] == unit and report["invocation"] == event["_SYSTEMD_INVOCATION_ID"]
         and event["_UID"] == "1001" and event["_GID"] == "1003"
         and report["readonly_bindings"] == {key: item[0] for key, item in targets.items()}
         and report["scratch"]["bytes"] == 40 << 30 and report["private_mounts"]
         and not report["gate_started"] and not report["worker_started"]
         and Path(revised["log"]).stat().st_size == 0, "unexpected workerless namespace result")
    return report


def qualify(scope, revised, body, namespace, package):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__), HERE / "next_hourly170_preflight.py", HERE / "ram170_workspace.py"):
        need(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes(),
             "unpublished workerless namespace source " + path.name)
    need(reference(ISSUER["path"]) == ISSUER, "different sealed price and writer reader")
    api = runpy.run_path(ISSUER["path"])
    provider, pin = api["current_provider"]()
    writer, _ = api["writer"]()
    whole = runpy.run_path(str(provider / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    disk = physical(whole, provider, candidate=32 << 20)
    need(whole["package"] == pin and whole["writer"] == writer and not whole["resource_credit_bytes"]
         and whole["ram_margin"] >= 256 << 20 and disk["margin"] >= 0, "workerless namespace does not fit")
    RETRY.mkdir(mode=0o755, exist_ok=True)
    barrier = Path(revised["barrier"]).parent
    barrier.mkdir(mode=0o755, exist_ok=True)
    for dir_path in (RETRY, barrier):
        info = dir_path.lstat()
        need(dir_path.resolve(strict=True) == dir_path and stat.S_ISDIR(info.st_mode)
             and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, 0, 0o755),
             "unsafe retry control directory")
    log = Path(revised["log"])
    if not os.path.lexists(log):
        os.close(os.open(log, os.O_CREAT | os.O_NOFOLLOW | os.O_EXCL | os.O_WRONLY, 0o600))
    info = log.lstat()
    need(stat.S_ISREG(info.st_mode) and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode),
         info.st_nlink, info.st_size) == (0, 0, 0o600, 1, 0), "different empty retry log")
    report = namespace_probe(body, revised, namespace, package)
    need(api["current_provider"]() == (provider, pin) and api["writer"]()[0] == writer,
         "registration changed during workerless namespace qualification")
    candidate()
    staging = RETRY / "service-source"
    staging.mkdir(mode=0o700, exist_ok=True)
    path = staging / scope["expected_producer_unit"]
    persist(path, body.encode())
    service = seal(RETRY / "service-v1", {path.name: (path, 0o444)}, staging / "PLAN.json")
    proposal = reference(Path(service["path"]).with_name(path.name))
    receipt = save(RETRY / "NAMESPACE.json", dict(schema="horizon-170-same-unit-retry-namespace-v1",
        report=report, service=proposal, service_seal=service, seal=namespace["seal"],
        source=scope["source_packet"], prior_drain=DRAIN, predecessor_namespace=scope["namespace"],
        parser_preflight=scope["source_preflight"], provider=pin, writer=writer, fleet=whole["fleet"],
        source_commit=revision, no_host_scratch_payload=True))
    revised.update(namespace=receipt, profile=dict(scope["profile"], namespace=receipt), retry_service=proposal)
    return save(RETRY / "RETRY_WRITER_INTERFACE.json", revised)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "qualify"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the held replay evidence owner")
    if args.action == "check":
        scope, revised, _, _, _ = candidate()
        result = dict(drain=DRAIN, first=scope["first_new_slot"], last=scope["last"], barrier=revised["barrier"],
                      log=revised["log"], worker_started=False)
    else:
        old = os.umask(0o022)
        try:
            with LOCK.open("rb") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                result = qualify(*candidate())
        finally:
            os.umask(old)
    print(json.dumps(result, sort_keys=True), flush=True)
