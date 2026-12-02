"""Compose and qualify the verified epoch 172 publisher on the live cadence."""

import argparse
import ast
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from enroll167 import member, once
from qualify_current167 import CUTOVER_FIXTURE, immutable, latest_fleet, member_values, proposal, shared, stage
from standalone167 import REPO
from fixture167 import private_overlay
from following_prepare import ROOT, git, need, read, reference, save
from derive143_bootstrap_retry import read_package
from stage_next_hourly170_cadence import lift

STATE = ROOT / "epoch172-exact-publication-v1"
STATUS = STATE / "fallback-ready-tools-v1"
OPERATOR = STATE / "admission-tools-v2"
KEY = "publication172"
SIZE = 114_876_760_099
DIGEST = "277695cb2f889e4345faa671827418d3e8e654a5b711c76c23bd2d47c034c240"
STAGED_ETAG = "e7cb2c8503992579251ac0b971eec4dc-1712"


def config(reader_gate_retry=False):
    build = read(immutable(STATE / "NATIVE_PUBLISHER_PHYSICAL_BUILD.json"))
    proof = immutable(STATUS / "QUALIFICATION.json")
    ready = read(proof)
    inputs = immutable(STATE / "VERIFIED_INPUTS_FOR_ADMISSION.json")
    workspace = read(inputs)
    closure = workspace["prior_publication"]
    need(build["deployment"] == immutable(OPERATOR / "deployment-seal-receipt.json")
         and build["artifact"] == immutable(OPERATOR / "publication")
         and not build["publisher_started"] and workspace["epoch"] == 172
         and workspace["archive"]["sha256"] == DIGEST and workspace["archive"]["stamp"]["length"] == SIZE
         and read(closure)["verified_native_ready_pair"] and ready["epoch"] == 172
         and not (ready["archive_mutations"] or ready["status_mutations"] or ready["publication_authorized"])
         and immutable(STATUS / "jetstreamer-r2")["sha256"] == ready["native_binary"]["sha256"],
         "incomplete native delivery, reader or ready-status qualification")
    original = dict(operator=build["deployment"], operator_binary=build["artifact"],
                    verified_inputs=inputs, verified_scan=workspace["verified_scan"],
                    serial_predecessor=closure, status_tool=immutable(STATUS / "deployment-seal-receipt.json"),
                    status_qualification=proof)
    if not reader_gate_retry:
        return original
    retry = immutable(STATE / "NATIVE_PUBLISHER_READER_GATE_BUILD.json")
    evidence = read(retry)
    operator = STATE / "admission-tools-v3"
    seal = immutable(operator / "deployment-seal-receipt.json")
    binary = immutable(operator / "publication")
    artifact = read(evidence["build"])
    historical = evidence["historical_owner"]
    need(evidence["deployment"] == seal and evidence["artifact"] == binary
         and artifact["source"] == "1870056fd3436aeddf8fb0130b6be8f1b44790f9"
         and artifact["artifact"]["sha256"] == binary["sha256"] and not evidence["publisher_started"]
         and historical["phase"] == "failed_drained"
         and read(historical["actor"])["attempt"] == historical["attempt"]
         and read(historical["attempt"])["operator"] == original["operator"],
         "different qualified epoch 172 retry build or failed owner")
    registration = original | dict(operator=seal, operator_binary=binary, retry_build=retry,
                                   historical_owner=historical)
    scope = native(registration, "check-scope")
    scope.check_returncode()
    need(json.loads(scope.stdout) == evidence["preflight"], "different native epoch 172 retry scope")
    return registration


def retained_config():
    previous = config(True)
    build = immutable(STATE / "NATIVE_PUBLISHER_STAGED_RECOVERY_BUILD.json")
    evidence = read(build)
    operator = STATE / "admission-tools-v4"
    seal = immutable(operator / "deployment-seal-receipt.json")
    binary = immutable(operator / "publication")
    owner = evidence["historical_owner"]
    need(evidence["deployment"] == seal and evidence["artifact"] == binary
         and not evidence["publisher_started"] and owner["phase"] == "failed_drained"
         and read(owner["actor"])["attempt"] == owner["attempt"]
         and read(owner["actor"])["invocation"] == owner["event"]["invocation"]
         and read(owner["attempt"])["operator"] == previous["operator"],
         "different qualified retained epoch 172 publisher or drained owner")
    registration = previous | dict(operator=seal, operator_binary=binary, retry_build=build,
                                   historical_owner=owner, retained_staged=dict(bytes=SIZE, etag=STAGED_ETAG))
    scoped = native(registration, "check-scope")
    scoped.check_returncode()
    need(json.loads(scoped.stdout) == evidence["preflight"], "different retained epoch 172 publisher scope")
    return registration


def cadence_module():
    body = (HERE / "cadence167.py").read_text().replace("167", "172")
    body = once(body, '"36794abc2e5d96ea751fee8fc0272ac2facddd0d93b8468bd0ea34c4f8c55460"', repr(DIGEST))
    body = once(body, "118_648_483_090", f"{SIZE:_}")
    body = once(body, '''         and static["archive_sha256"] == acceptance["archive_sha256"] == ARCHIVE_SHA
         and static["archived_object_bytes"] == acceptance["archive_bytes"] == LENGTH,''',
                '''         and static["archive"]["sha256"] == acceptance["archive_sha256"] == ARCHIVE_SHA
         and static["archive"]["stamp"]["length"] == LENGTH and acceptance["exact_coverage"] == 432_000
         and static["prior_publication"] == REGISTRATION["serial_predecessor"]
         and checked(REGISTRATION["serial_predecessor"])["verified_native_ready_pair"],''')
    old = (HERE / "cadence.py").read_text()
    estimator, = (item for item in ast.parse(old).body if isinstance(item, ast.FunctionDef) and item.name == "estimate")
    estimate = ast.get_source_segment(old, estimator).replace("168", "172")
    return body + "\n\n" + estimate + "\n"


def cycle(source, before):
    after = before + 1
    gate = f"FAILED166_VERSION >= {after}"
    source = lift(source, before, after)
    line = "    import publication167_bindings"
    source = once(source, line, line + f"\nif {gate}:\n    import publication172\n    import publication172_bindings")
    line = "            modules += [publication167, publication167_bindings, publication167_resume_bindings, adopt167_original]"
    source = once(source, line, line + f"\n        if {gate}:\n            modules += [publication172, publication172_bindings]")
    line = "        c.publication167 = publication167.sample(c.now)"
    source = once(source, line, line + f"\n    if {gate}:\n        c.publication172 = publication172.sample(c.now)")
    line = "        if epoch==172:\n            after,extra=finalizing172.publish(c,old,prior)"
    source = once(source, line, f'''        if epoch == 172 and {gate} and getattr(c, "publication172", None):
            after,extra=publication172.forecast(c, old, None)
        elif epoch==172:
            after,extra=finalizing172.publish(c,old,prior)''')
    line = "    need(extra <= publishers.keys()"
    source = once(source, line, f"    if {gate}:\n        publishers = publication172.publishers(c.publication172, publishers)\n" + line)
    line = "        unit, invocation = publishers[epoch]"
    source = once(source, line, f'''        if epoch == 172 and {gate}:
            proof = publication172.staged(c, archives[epoch])
            prior = c.staged_deliveries.setdefault(epoch, proof)
            need(prior == proof, 'epoch 172 staged identity changed during status refresh')
            del archives[epoch]
            continue
''' + line)
    line = "            tools[167] = publication167.status_tool"
    source = once(source, line, line + f'''
        if {gate}:
            publishers = publication172.publishers(c.publication172, publishers)
            receipts[172] = publication172.RECEIPTS
            inherited_terminal = terminal
            terminal = lambda unit, invocation: (publication172.terminal(c, unit, invocation)
                if unit == publication172.UNIT else inherited_terminal(unit, invocation))
            tools[172] = publication172.status_tool''')
    line = "        publication167.install(fleet, a['receipts'].get('167'), c.publication167)"
    return once(source, line, line + f'''
    if {gate}:
        publication172.install(fleet, a['receipts'].get('172'), c.publication172)''')


def retry_price(body, original, registration):
    publication, seal = original["operator_binary"], original["operator"]
    body = once(body, f"operator = Path({publication['path']!r})",
                f"operator = Path({registration['operator_binary']['path']!r})")
    body = once(body, f"immutable(operator, {publication['sha256']!r})",
                f"immutable(operator, {registration['operator_binary']['sha256']!r})")
    return once(body, f'immutable(operator.with_name("deployment-seal-receipt.json"), {seal["sha256"]!r})',
                f'immutable(operator.with_name("deployment-seal-receipt.json"), {registration["operator"]["sha256"]!r})')


def retry_cadence(body):
    return once(body, '    need(actor["unit"] == attempt["unit"] == UNIT and attempt["operator"] == REGISTRATION["operator"]',
                '''    historical = REGISTRATION["historical_owner"]
    old_actor = ref == historical["actor"]
    need((old_actor and owner == historical and attempt["operator"] == ORIGINAL["operator"])
         or (not old_actor and attempt["operator"] == REGISTRATION["operator"]
             and actor["attempt"] != historical["attempt"]
             and actor["invocation"] != historical["event"]["invocation"]),
         "different original or replacement epoch 172 attempt")
    need(actor["unit"] == attempt["unit"] == UNIT''')


def derive(current, revision, registration):
    pv, pdir, pseal, version, owner, active, inherited = current
    old = Path(inherited["package"]["path"]).parent
    pnew = pdir.with_name(f"issued-price-v{pv+1}")
    wnew = old.with_name(f"tools-cold168-retry5-failed166-v{version+1}-entry146")
    price = read_package(pdir, pseal["sha256"])
    writer = read_package(old, inherited["package"]["sha256"])
    history = json.loads(price["SOURCE.json"][0])
    retry = "historical_owner" in registration
    retained = "retained_staged" in registration
    original = history.get(KEY)
    if retry:
        prior = config(retained)
        need(original == inherited.get(KEY) == prior, "different incumbent epoch 172 registration")
        if retained:
            need(history.get("publication172_original") == inherited.get("publication172_original") == config(),
                 "different historical epoch 172 registration")
        else:
            need("publication172_original" not in history and "publication172_original" not in inherited,
                 "epoch 172 already retried")
        history["publication172_original"] = original
    else:
        need(KEY not in history and KEY not in inherited, "epoch 172 already enrolled")
    need(history["publication167_current_reader"]["operator"] == inherited["publication167"]["operator"],
         "serial publisher enrollment moved")
    prices = {name: (body.replace(bytes(pdir), bytes(pnew)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in price.items() if name != "SHA256SUMS"}
    history.update(revision=revision, prior_shared_price=pseal, publication172=registration)
    member(prices, "SOURCE.json", json.dumps(history, sort_keys=True, indent=2) + "\n")
    body = prices["capacity.py"][0].decode()
    if retry:
        body = retry_price(body, original, registration)
    else:
        line = '    return thirteenth_price["account"](priced, base["native"]["raw"]["thirteenth_hourly_143_owner"],\n                                        thirteenth_owner["native"](), thirteenth143, thirteenth_owner)'
        body = once(body, line, line.replace("return ", "whole = ") + f'''
    operator = Path({registration["operator_binary"]["path"]!r})
    immutable(operator, {registration["operator_binary"]["sha256"]!r})
    immutable(operator.with_name("deployment-seal-receipt.json"), {registration["operator"]["sha256"]!r})
    debit = subprocess.run([str(operator), "account"], input=json.dumps(whole), text=True,
                           check=True, capture_output=True, timeout=120)
    whole = json.loads(debit.stdout)
    if whole["publication172_allocation"]["charged"]:
        helper = Path(__file__).with_name("resume167_price.py")
        immutable(helper, {reference(HERE / "resume167_price.py")["sha256"]!r})
        whole["publication172_geometry"] = runpy.run_path(str(helper))["measure172"](whole, helper.parent)
    return whole''')
        prices["resume167_price.py"] = (HERE / "resume167_price.py").read_bytes(), 0o444
        # The earlier 167 method pins this same helper by digest.
        old_digest = sha256(price["resume167_price.py"][0]).hexdigest()
        new_digest = reference(HERE / "resume167_price.py")["sha256"]
        if old_digest != new_digest:
            body = once(body, old_digest, new_digest)
    member(prices, "capacity.py", body)

    writers = {name: item for name, item in writer.items() if name != "SHA256SUMS"}
    cycle_body = writer["status_cycle.py"][0].decode()
    member(writers, "status_cycle.py", lift(cycle_body, version, version+1) if retry else cycle(cycle_body, version))
    if retained:
        cadence_body = writer["publication172.py"][0].decode()
    elif retry:
        cadence_body = retry_cadence(writer["publication172.py"][0].decode())
        cadence_body = once(cadence_body, "from publication172_bindings import BINARY_SHA, OPERATOR, REGISTRATION",
                            "from publication172_bindings import BINARY_SHA, OPERATOR, ORIGINAL, REGISTRATION")
    else:
        cadence_body = cadence_module()
    member(writers, "publication172.py", cadence_body)
    member(writers, "publication172_bindings.py", "from pathlib import Path\n"
           f"OPERATOR = Path({registration['operator_binary']['path']!r})\n"
           f"BINARY_SHA = {registration['operator_binary']['sha256']!r}\nREGISTRATION = {registration!r}\n"
           + (f"ORIGINAL = {original!r}\n" if retry else ""))
    transition = (HERE / ("transition_retry172.py" if retry else "transition172.py")).read_text()
    transition = once(transition, "import transition_previous as prior", f"import transition_v{version} as prior")
    for name, value in (("OWNER", owner), ("PACKAGE", inherited["package"]), ("READY_SHA", active["ready"]["sha256"])):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    transition += f"\nV{version}_SHA = OWNER['sha256']\nV{version}_SEAL = PACKAGE['sha256']\n"
    member(writers, f"transition_v{version+1}.py", transition)
    cut = re.sub(rf"(cutover|[vV])({version-1}|{version})(?!\d)",
                 lambda match: match[1] + str(int(match[2])+1), writer[f"cutover{version}.py"][0].decode())
    cut = once(cut, read(read(inherited["old_owner"])["ready"])["package"]["sha256"], inherited["package"]["sha256"])
    cut = once(cut, inherited["old_owner"]["sha256"], owner["sha256"])
    if not retry:
        publisher = f"publication167=transition_v{version+1}.adopt167_169.current(fleet)"
        cut = once(cut, publisher, f"publication172=transition_v{version+1}.publisher172(), " + publisher)
    member(writers, f"cutover{version+1}.py", cut)
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        content = writer[name][0].decode()
        anchor = repr(old.name) + ")"
        need(content.count(anchor) == count, "different writer ancestry in " + name)
        member(writers, name, content.replace(anchor, repr(old.name) + ", " + repr(wnew.name) + ")"))
    member(writers, "SOURCE.json", json.dumps(dict(revision=revision, prior_writer=owner, prior_price=pseal,
                                                   publication172=registration), sort_keys=True, indent=2) + "\n")
    return (pnew, old, wnew), prices, writers


def native(registration, *args):
    return subprocess.run([registration["operator_binary"]["path"], *args],
                          capture_output=True, text=True, timeout=150)


def qualify(current, revision, registration):
    _, pdir, price, version, owner, active, _ = current
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use private mounts for publication qualification")
    head = latest_fleet()
    (pnew, old, wnew), prices, writers = derive(current, revision, registration)
    need(not pnew.exists() and not wnew.exists(), "next shared provider or writer already issued")
    subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700",
                    "tmpfs", "/tmp"], check=True)
    temp = Path("/tmp")
    for parent in (pnew.parent, wnew.parent):
        private_overlay(temp, parent)
    staged_price = stage(temp / "price", pnew, pdir, prices)
    staged_writer = stage(temp / "writer", wnew, old, writers)
    whole = runpy.run_path(str(pnew / "capacity.py"))["whole_roster"]()
    quote = whole["publication172_allocation"]
    geometry = whole["publication172_geometry"]
    historical = registration.get("historical_owner")
    expected_endpoint = None
    if historical:
        actor = read(historical["actor"])
        expected_endpoint = dict(actor=historical["actor"], invocation=actor["invocation"],
                                 phase=historical["phase"], terminal=historical["event"])
    need(whole["package"] == staged_price and whole["writer"] == owner and whole["fleet"] == head == latest_fleet()
         and not whole["resource_credit_bytes"] and quote["charged"]
         and (quote["owner"] == historical if historical else quote["owner"]["phase"] == "reserved")
         and quote["operator"] == registration["operator"] and whole["ram_margin"] > 0
         and whole["available_home"] > geometry["minimum_free_bytes"], "qualified publisher lost its physical booking")
    refusal = native(registration, "quote", staged_price["path"], staged_price["sha256"])
    need(refusal.returncode != 0 and not refusal.stdout
         and "active writer did not enroll this epoch 172 publisher" in refusal.stderr,
         "successor quote accepted the incumbent writer")
    ready = proposal(wnew, version+1, head)
    need(ready["package"] == staged_writer and ready["old_owner"] == owner and ready["fleet"] == head
         and ready[KEY] == registration and ready["protected_172_publisher"] == expected_endpoint,
         "different qualified writer registration")
    # The retained recovery fixture re-reads the live roster before and after
    # transferring the isolated writer lock. Preserve the production clock.
    cutover_timeout = 270 if "retained_staged" in registration else 150
    inputs = dict(proposal=save(temp / "HANDOFF.json", ready), pre=active["new"],
                  old_dir=str(old), new_dir=str(wnew), operation_lock=str(shared.LOCK), head=head,
                  cutover_timeout=cutover_timeout)
    fixture = json.loads(subprocess.check_output([sys.executable, "-IB", str(CUTOVER_FIXTURE), "exercise", str(temp)],
                                                  input=json.dumps(inputs), text=True, timeout=cutover_timeout + 70))
    need(fixture["exact_cli_exit"] == 0 and fixture["fixture_lock_transferred"]
         and not fixture["production_lock_transferred"] and fixture["endpoints"]["publication172"] == expected_endpoint,
         "publication enrollment did not preserve the private roster and clock")
    work = STATE / f"registration-{time.time_ns()}"
    work.mkdir(mode=0o700)
    return save(work / "QUALIFICATION.json", dict(revision=revision, registration=registration,
                price_parent=price, writer_parent=owner, fleet=head, writer_members=member_values(writers),
                price_members=member_values(prices), cutover=fixture, old_writer_quote_refused=True,
                admission_started=False))


def issue(current, revision, registration, proof):
    _, pdir, price, version, owner, _, _ = current
    value = read(proof)
    head = latest_fleet()
    (pnew, old, wnew), prices, writers = derive(current, revision, registration)
    cutover = value["cutover"]
    need(value["revision"] == revision and value["registration"] == registration
         and value["price_parent"] == price and value["writer_parent"] == owner
         and value["price_members"] == member_values(prices) and value["writer_members"] == member_values(writers)
         and cutover["exact_cli_exit"] == 0 and cutover["fixture_lock_transferred"]
         and not cutover["production_lock_transferred"] and value["old_writer_quote_refused"] and not value["admission_started"],
         "different qualified enrollment lineage")
    work = Path(proof["path"]).parent
    staged_writer = stage(work / "writer", wnew, old, writers)
    ready = proposal(wnew, version+1, head)
    need(ready["package"] == staged_writer and ready["old_owner"] == owner and ready["fleet"] == head == latest_fleet()
         and ready[KEY] == registration, "different live epoch 172 handoff")
    due = subprocess.check_output(["systemctl", "show", ready["timer"], "-p", "NextElapseUSecRealtime", "--value"],
                                  text=True).strip()
    cutoff = int(subprocess.check_output(["date", "-u", "-d", due, "+%s"], text=True))
    need(cutoff - time.time() > 180, "writer activation needs the current accepted observation")
    staged_price = stage(work / "price", pnew, pdir, prices)
    handoff = save(work / f"HANDOFF-{time.time_ns()}.json", ready)
    return save(work / f"ISSUED-{time.time_ns()}.json", dict(
        price=staged_price, writer=staged_writer, proposal=handoff, qualification=proof, version=version+1))


def release_failed_unit(current):
    owner = current["owner"]
    if owner["phase"] != "failed_drained":
        return
    unit = current["unit"]
    properties = "Id,LoadState,ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result"
    command = ["systemctl", "show", unit, "-p", properties]
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        status = dict(line.split("=", 1) for line in subprocess.check_output(
            command, text=True, timeout=15).splitlines())
        if status["LoadState"] == "not-found":
            return
        need(status["Id"] == unit and status["ActiveState"] == "failed"
             and status["InvocationID"] == owner["event"]["invocation"]
             and status["MainPID"] == status["ControlPID"] == "0"
             and not status["ControlGroup"] and not status["Job"] and status["Result"] != "success",
             "different failed epoch 172 publisher")
        subprocess.run(["systemctl", "reset-failed", unit], check=True, timeout=15)
        deadline = time.monotonic() + 10
        while "LoadState=not-found" not in subprocess.check_output(command, text=True, timeout=15).splitlines():
            need(time.monotonic() < deadline, "the failed transient publisher remains loaded")
            time.sleep(0.1)


def dispatch(registration, socket):
    need(socket.is_absolute() and socket.resolve(strict=True) == socket and socket.is_socket()
         and socket.stat().st_uid == 1001, "use the repository owner's live SSH agent")
    subprocess.run(["/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/env", f"SSH_AUTH_SOCK={socket}",
                    "/usr/bin/ssh-add", "-l"], stdout=subprocess.DEVNULL, check=True)
    _, _, provider, _, _, _, ready = shared.current()
    need(ready[KEY] == registration, "epoch 172 is not enrolled on the current writer")
    owner = native(registration, "inspect-owner")
    owner.check_returncode()
    current = json.loads(owner.stdout)
    need(current["operator"] == registration["operator"] and current["epoch"] == 172
         and current["owner"]["phase"] in ("reserved", "failed_drained"), "another publisher occupies the slot")
    scope = native(registration, "check-scope")
    scope.check_returncode()
    checked = json.loads(scope.stdout)
    uploader = checked["native"]
    inputs = read(registration["verified_inputs"])
    archive = Path(inputs["archive"]["path"])
    need(checked["scope"] is True and checked["archive"] == str(archive) and checked["threads"] == 2
         and reference(uploader["path"]) == uploader, "different verified archive or native uploader")
    static = read(inputs["static"])
    repository = static["plan_before_fresh_admission"]["repository"]
    subprocess.run(["/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/env", f"SSH_AUTH_SOCK={socket}",
                    "/usr/bin/git", "-C", repository, "fetch", "origin", "account-updates"], check=True, timeout=45)
    document = json.loads(subprocess.check_output(
        [uploader["path"], "inventory", str(archive.parent), "--epochs", "172-172"], timeout=60))
    row, = document["entries"]
    need(document["schema"] == "jetstreamer-horizon-r2-inventory-v1" and not document["anomalies"]
         and (document["first_epoch"], document["last_epoch"], row["epoch"]) == (172, 172, 172),
         "inventory did not authenticate the exact publisher scope")
    if "retained_staged" in registration:
        need(row["state"] == "archive-only" and row["archive_length"] == SIZE
             and row["archive_etag"] == STAGED_ETAG and row["sidecar_sha256"] is None,
             "different authenticated staged epoch 172 object")
    inventory = save(STATE / f"R2_FRESH_{time.time_ns()}.json", document)
    release_failed_unit(current)
    admitted = native(registration, "admit", provider["path"], provider["sha256"],
                      inventory["path"], inventory["sha256"], str(socket))
    admitted.check_returncode()
    result = json.loads(admitted.stdout)
    argv = result["root_dispatch_argv"]
    pin = result["attempt"]
    unit = current["unit"]
    need(result["starts_publication"] is False
         and argv[0] == "/usr/bin/systemd-run" and f"--unit={unit}" in argv
         and argv[-4:] == [registration["operator_binary"]["path"], "enter", pin["path"], pin["sha256"]]
         and read(pin)["inventory"] == inventory, "unbound native admission arguments")
    subprocess.run(argv, check=True)
    return dict(attempt=pin, inventory=inventory, unit=unit)


def advance(revision, registration, socket):
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = shared.current()
        _, pdir, price, _, owner, _, ready = current
        handoff = None
        if ready.get(KEY) != registration:
            ledger = read(immutable(pdir / "SOURCE.json"))
            previous = ledger["prior_shared_price"] if ledger.get(KEY) == registration else price
            for path in sorted(STATE.glob("registration-*/QUALIFICATION.json"), reverse=True):
                proof = immutable(path)
                record = read(proof)
                if (record["revision"], record["registration"], record["price_parent"], record["writer_parent"]) == (
                        revision, registration, previous, owner):
                    break
            else:
                raise ValueError("no publisher qualification for the current writer and provider")
            if previous != price:
                pv, _, _, *rest = current
                current = pv - 1, Path(previous["path"]).parent, previous, *rest
            handoff = read(issue(current, revision, registration, proof))
    if handoff:
        version = handoff["version"]
        writer = Path(handoff["writer"]["path"])
        name = f"cutover{version}.py"
        cutover = writer.with_name(name)
        entry, = (row for row in read(handoff["writer"])["members"] if row["name"] == name)
        need(immutable(cutover)["sha256"] == entry["sha256"], "changed sealed publisher cutover")
        command = [sys.executable, "-IB", str(cutover), "--cutover", handoff["proposal"]["path"]]
        result = subprocess.run(command, stderr=subprocess.PIPE, text=True)
        print(result.stderr, end="", file=sys.stderr, flush=True)
        if result.returncode:
            active = writer.parent.parent / f"FAILED166_CADENCE_V{version}_ACTIVE.json"
            missing = f"FileNotFoundError: [Errno 2] No such file or directory: '{active}'"
            if missing not in result.stderr.splitlines():
                result.check_returncode()
            deadline = time.monotonic() + 45
            while not active.is_file() and time.monotonic() < deadline:
                time.sleep(0.25)
            _, _, live_price, live_version, _, live, ready = shared.current()
            need(live_price == handoff["price"] and live_version == version
                 and live["ready"]["sha256"] == handoff["proposal"]["sha256"] and ready[KEY] == registration,
                 "publisher activation did not settle on its qualified writer")
    return dispatch(registration, socket)


def source():
    revision = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__).resolve(), *(HERE / name for name in
                ("cadence167.py", "cadence.py", "transition172.py", "transition_retry172.py", "resume167_price.py"))):
        need(git(REPO, "show", f"{revision}:{path.relative_to(REPO)}") == path.read_bytes(),
             "unpublished epoch 172 enrollment input " + path.name)
    return revision


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check", "qualify", "issue", "dispatch", "advance"))
    cli.add_argument("proof", type=Path, nargs="?")
    cli.add_argument("--ssh-agent", type=Path)
    retry = cli.add_mutually_exclusive_group()
    retry.add_argument("--reader-gate-retry", action="store_true")
    retry.add_argument("--retained-staged-recovery", action="store_true")
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "run as the bound campaign owner")
    os.umask(0o077)
    revision = source()
    registration = retained_config() if args.retained_staged_recovery else config(args.reader_gate_retry)
    if args.mode in ("dispatch", "advance"):
        need(args.ssh_agent is not None, "provide the repository owner's SSH agent")
        need(os.environ.get("HORIZON_S3_ENDPOINT"), "load the configured R2 environment before publisher dispatch")
        result = (dispatch(registration, args.ssh_agent) if args.mode == "dispatch"
                  else advance(revision, registration, args.ssh_agent))
    else:
        with shared.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            parent = shared.current()
            if args.mode == "check":
                paths, prices, writers = derive(parent, revision, registration)
                result = dict(paths=list(map(str, paths)), provider_members=len(prices), writer_members=len(writers))
            elif args.mode == "qualify":
                result = qualify(parent, revision, registration)
            else:
                need(args.proof is not None and args.proof.parent.parent == STATE and args.proof.name == "QUALIFICATION.json",
                     "use an exact epoch 172 registration qualification")
                result = issue(parent, revision, registration, immutable(args.proof))
    print(json.dumps(result), flush=True)
