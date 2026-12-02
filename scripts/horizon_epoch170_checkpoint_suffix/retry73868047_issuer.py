"""Build a bound operator that spends the existing booking on a second held gate."""
from hashlib import sha256
from inspect import getsource
import json
from pathlib import Path

from derive_ram170_writer import once
from following_prepare import need
from retry73868047_price import BASE, CONTROL, FAILED, IID, ORIGINAL, PREFIX, READY, SCOPE, UNIT

ORIGINAL_OPERATOR = dict(path=str(BASE / "operator-v1/deployment-seal-receipt.json"),
                         sha256="9ec86aabc25619faf2a9efe58cf4e0a2b88a6cceda8e8e559733f7baa3d46c21")
ENROLL = "--enroll-retry-170-from-73868047"


def evaluate_retry(whole, scope, proof, disk, phase):
    drain = read(proof["unreleased_failed_attempt"])
    original = proof["previous_interface_for_retry"]
    intent = read(drain["start"])
    failed_actor = read(drain["owner"])
    account = whole[CURRENT]
    need(proof["unreleased_failed_attempt"] == FAILED and drain["scope"] == intent["interface"] == original
         and drain["permit_absent"] and drain["guard_never_armed"] and drain["native_cgroups_drained"]
         and not drain["resource_credit_bytes"] and drain["native_terminal"]["INVOCATION_ID"] == FAILED_IID
         and failed_actor["interface"] == original and failed_actor["producer_invocation_id"] == FAILED_IID
         and failed_actor["unit"] == proof["expected_producer_unit"]
         and intent["closed_comparison"] == proof["retained_comparison"] and account["producer_booking_reused"],
         "previous unarmed booking or its retained Bank changed")
    if phase == "start":
        row = account["actor"]
        need(account["scope"] == row["interface"] == original and account["intent"] == drain["start"]
             and row["phase"] == "terminal" and row["actor"] == drain["owner"] and row["invocation"] == FAILED_IID
             and row["release"] is row["guard_plan"] is None and row["native_terminal"] == drain["native_terminal"]
             and not (Path(proof["actor_path"]).parent / "SUCCESSOR_START_INTENT.json").exists(),
             "retry cannot reuse a live or different original booking")
        # The underlying evaluator expects the candidate invocation to be absent during the start quote.
        view = dict(account, scope=scope, actor=None, intent=None, producer_booking_reused=False)
    else:
        need(phase == "held" and account["scope"] == scope and account["failed_attempt"] == FAILED
             and account["original_intent"] == drain["start"] and account["intent"] == account["retry_intent"]
             and account["actor"]["invocation"] != FAILED_IID, "held fit has a foreign retry actor or intent")
        view = account
    fit = evaluate(whole | {CURRENT:view}, scope, proof, disk, phase)
    if phase == "start":
        fit["retained170_booking"] = drain["owner"]
    return fit | dict(prior_drain=FAILED)


def derive(files, provider, preceding_writer, receiver, revision):
    previous = json.loads(files["binding.json"][0])
    need(previous["interface"] == ORIGINAL and previous["receiver"]["path"] ==
         str(BASE / "observer-modules-v1/deployment-seal-receipt.json")
         and Path(receiver["path"]).parent == CONTROL / "observer-modules", "wrong issuer lineage")
    out = {key: member for key, member in files.items() if key != "SHA256SUMS"}
    issuer = PREFIX + "_issuer.py"
    need(sha256(files[issuer][0]).hexdigest() == "e36117973e8974ee7a3a9a322303a7a26541eb22394bbc2f3037adf7661cb051"
         and sha256(files["bounded_successor.py"][0]).hexdigest()
             == "615b697c2d1c5836b099b42af54b2586ba4a18cc9e1d8b636103af2daff157ab",
         "different original issuer or held launcher")
    changes = {key:data.decode() for key,(data,_) in out.items() if key.endswith(".py")}
    def edit(name, old, new):
        changes[name] = once(changes[name], old, new)
    edit(issuer, "DEP = ATTEMPT = ROOT", 'DEP = ATTEMPT = ROOT/"retry-v1"')
    edit(issuer, '"--enroll-170-from-73868047"', repr(ENROLL))
    edit(issuer, 'OPERATOR==ROOT/"operator-v1"', 'OPERATOR==DEP/"operator-v1"')
    edit(issuer, 'str(ROOT/"NEXT_HOURLY_WRITER_INTERFACE.json")', 'str(DEP/"RETRY_WRITER_INTERFACE.json")')
    same = f'source["{PREFIX}_interface"] == BINDING["interface"]'
    edit(issuer, same, f'source["{PREFIX}_interface"] == BINDING["original_interface"]\n'
                       f'             and source["{READY}"] == BINDING["interface"]\n'
                       f'             and source["{PREFIX}_retry_drain"] == BINDING["failed_attempt"]')
    edit(issuer, f'source["{PREFIX}_receiver"] == BINDING["receiver"]',
         f'source["{PREFIX}_receiver"] == BINDING["original_receiver"]\n'
         f'             and source["{PREFIX}_retry_receiver"] == BINDING["receiver"]')
    edit(issuer, f'if "{PREFIX}_interface" not in ready', f'if "{READY}" not in ready')
    edit(issuer, f'initial_ready["{PREFIX}_interface"]==ready["{PREFIX}_interface"]==BINDING["interface"]',
         f'initial_ready["{READY}"]==ready["{READY}"]==BINDING["interface"]\n'
         f'         and initial_ready["{PREFIX}_interface"]==ready["{PREFIX}_interface"]==BINDING["original_interface"]\n'
         f'         and initial_ready["{PREFIX}_retry_drain"]==ready["{PREFIX}_retry_drain"]==BINDING["failed_attempt"]')
    edit(issuer, 'fit = funding.evaluate(whole,scope_ref,proof,disk,phase)',
         'fit = funding.evaluate_retry(whole,scope_ref,proof,disk,phase)')
    edit(issuer, 'return dict(fit,closed_comparison=old',
         'need(writer(require_registration=not preliminary)[0] == active and current_provider() == (PROVIDER,ACTUAL_PROVIDER)\n'
         '         and whole["fleet"] == prior.current_fleet()[1], "retry price superseded during census")\n'
         '    return dict(fit,closed_comparison=old')
    edit(issuer, 'need(intent["interface"] == scope_ref', 'need(intent["prior_drain"] == BINDING["failed_attempt"]\n'
         '         and intent["interface"] == scope_ref')
    funding = "funding_73868047.py"
    changes[funding] += f'\nFAILED = {FAILED!r}\nFAILED_IID = {IID!r}\n\n' + getsource(evaluate_retry)

    name = "bounded_successor.py"
    edit(name, f'/ "{BASE.name}/operator-v1"', f'/ "{BASE.name}/retry-v1/operator-v1"')
    edit(name, 'spec=package/UNIT', 'spec=Path(i["retry_service"]["path"])\n'
         '    need(spec == D/"service-v1"/UNIT and i["retry_service"] == ns["service"]\n'
         '         and ns["prior_drain"] == i["unreleased_failed_attempt"] == q.BINDING["failed_attempt"],\n'
         '         "different qualified retry service or original gate exit")')
    edit(name, 'unit=Path(i["profile"]["sealed_package"]["path"]).with_name(UNIT)',
         'unit=Path(i["retry_service"]["path"])\n'
         '    need(unit == D/"service-v1"/UNIT and digest(unit)==i["retry_service"]["sha256"], "retry service changed")')
    edit(name, 'producer_unit=UNIT,guard_unit=GUARD,guard_floor=fit["guard_floor"]',
         'prior_drain=i["unreleased_failed_attempt"],producer_unit=UNIT,guard_unit=GUARD,guard_floor=fit["guard_floor"]')
    edit(name, 'if getattr(q, "RETRY", False):\n            previous=q.bound(i["unreleased_failed_attempt"])["terminal"]',
         'if HOURLY_RAM:\n            previous=q.bound(i["unreleased_failed_attempt"])["units"][0]')
    edit(name, 'need(q.state(UNIT)==s, "producer changed during validation")',
         'need(iid != q.bound(i["unreleased_failed_attempt"])["native_terminal"]["INVOCATION_ID"]\n'
         '         and q.state(UNIT)==s, "producer is the old invocation or changed during validation")')

    name = "continuation_progress.py"
    edit(name, f'HOURLY_RAM_ROOT = ROOT.parent/"{BASE.name}"',
         f'HOURLY_RAM_ROOT = ROOT.parent/"{BASE.name}"/"retry-v1"')
    binding = dict(previous, provider=provider, preceding_writer=preceding_writer, interface=SCOPE, receiver=receiver,
                   original_interface=ORIGINAL, original_receiver=previous["receiver"], failed_attempt=FAILED,
                   original_operator=ORIGINAL_OPERATOR, source_revision=revision)
    for name, source in changes.items():
        compile(source, name, "exec")
        out[name] = source.encode(), files[name][1]
    out["binding.json"] = (json.dumps(binding, indent=2)+"\n").encode(), 0o444
    return out
