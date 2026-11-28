"""Derive the next protected launch of epoch 143's fourth hourly interval."""
import ast
from pathlib import Path

from fourth143_operator import BASE, once

ATTEMPT = BASE / "retry-v2"
DRAIN = {
    "path": str(BASE / "UNRELEASED_FOURTH_DRAIN_e81c9492e49b45dd9490c1bb7ab107fb.json"),
    "sha256": "154e535680370f0ae7350fb48f06cc054603ea01de7167f4e08e87f62711e8c9",
}


def guard(source):
    return once(source, "RECEIPTS = BASE / 'guard-receipts'",
                "RECEIPTS = BASE / 'retry-v2/guard-receipts'")


def launcher(source):
    body = once(source, "BASE = telemetry.BASE", f"""ORIGINAL = telemetry.BASE
BASE = ORIGINAL / 'retry-v2'
DRAIN = {DRAIN!r}""")
    body = once(body, 'contract_ref["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")',
                'contract_ref["path"] == str(ORIGINAL / "contract-v1/LAUNCH_PROFILE.json")')
    body = once(body, '    operator = contract["operator"]\n',
                '''    closure = read(DRAIN)
    need(closure["owner"] == ref(ORIGINAL / "HELD_OWNER.json")
         and closure["output_absent"] and closure["cgroup_drained"] and closure["permit_absent"]
         and not (ORIGINAL / "barrier/allow").exists() and not closure["resource_credit_bytes"],
         "missing exact unreleased fourth attempt")
    operator = ref(BASE / "operator-v2/deployment-seal-receipt.json")
''')
    body = once(body, 'str(BASE / "operator-v1/deployment-seal-receipt.json")',
                'str(BASE / "operator-v2/deployment-seal-receipt.json")')
    body = body.replace('member(BASE / "tools-v1",', 'member(ORIGINAL / "tools-v1",')
    body = once(body, 'member(BASE / "node-v1",', 'member(ORIGINAL / "node-v1",')
    body = once(body, '    floor = minimum + min(GIB, quote["home_margin"] // 4)\n', '''    before = read(closure["prestart"])["fourth_hourly_143_accounting"]["minimum_sibling_floor"]
    refusal = read(closure["postguard_refusal"])
    observed = refusal["fourth_hourly_143_accounting"]["minimum_sibling_floor"]
    need(0 < observed - before < 4 * GIB and not refusal["fits"],
         "unrelated pre-permit floor observations")
    buffer = max(GIB, observed - before + GIB)
    need(quote["home_margin"] > buffer, "fourth retry cannot fund its observed floor increase")
    floor = minimum + buffer
    booking["unreleased_predecessor"] = DRAIN
    booking["pre_permit_floor_increase_bytes"] = observed - before
''')
    return body


def account(source):
    body = once(source, "def native():\n    return guarded_owner(manager(UNIT), BASE)\n", f'''
DRAIN = {DRAIN!r}
ATTEMPT = BASE / "retry-v2"


def native():
    closure = read(DRAIN)
    need(closure["owner"] == ref(BASE / "HELD_OWNER.json")
         and closure["permit_absent"] and closure["cgroup_drained"] and closure["output_absent"]
         and not closure["resource_credit_bytes"] and not (BASE / "barrier/allow").exists(),
         "unverified fourth 143 attempt")
    current = guarded_owner(manager(UNIT), ATTEMPT)
    if current:
        booking = read(read(current["actor"])["booking"])
        need(current["iid"] != closure["invocation"] and booking["unreleased_predecessor"] == DRAIN,
             "fourth 143 retry lost its immutable predecessor")
    return current
''')
    return body


def observer(source):
    body = once(source, "from evidence import bound, checked, need",
                "from copy import copy\n\nfrom evidence import bound, checked, need")
    body = once(source, "PROFILE.guard_directory = telemetry.RECEIPTS", f'''DRAIN = {DRAIN!r}
FIRST_PROFILE = copy(PROFILE)
FIRST_PROFILE.guard_directory = PROFILE.base / "guard-receipts"
FIRST_PROFILE.guard_reader = telemetry
PROFILE.gate = PROFILE.base / "tools-v1/hold-143"
PROFILE.base = PROFILE.base / "retry-v2"
PROFILE.guard_directory = telemetry.RECEIPTS''')
    body = once(body, "    row = observe(context, PROFILE)\n", '''    closure = checked(DRAIN)
    old = checked(closure["owner"])
    need(closure["owner"] == bound(FIRST_PROFILE.base / "HELD_OWNER.json")
         and closure["invocation"] == old["producer_invocation_id"] and closure["permit_absent"]
         and closure["cgroup_drained"] and closure["output_absent"]
         and not closure["resource_credit_bytes"], "unproven fourth 143 history")
    if (PROFILE.base / "HELD_OWNER.json").exists():
        prior = context.fleet.get(PROFILE.field)
        if prior and prior["held_owner"] == closure["owner"]:
            need(prior["phase"] == "terminal" and prior["actor"] == old, "previous attempt still owns 143")
            context = copy(context)
            context.fleet = {key: value for key, value in context.fleet.items() if key != PROFILE.field}
        row = observe(context, PROFILE)
        need(row and checked(row["actor"]["booking"])["unreleased_predecessor"] == DRAIN,
             "fourth 143 retry lacks the native predecessor")
    else:
        row = observe(context, FIRST_PROFILE)
        need(row and row["phase"] == "terminal" and row["held_owner"] == closure["owner"],
             "fourth 143 predecessor still owns resources")
''')
    return body


def derive(*, launch, capture, telemetry, price, writer):
    modules = {
        "launch_fourth_hourly143.py": launcher(launch),
        "capture_fourth_hourly143.py": capture,
        "fourth143_guard.py": guard(telemetry),
        "fourth143_account.py": account(price),
        "fourth_hourly143.py": observer(writer),
    }
    for name, content in modules.items():
        ast.parse(content, filename=name)
    return modules
