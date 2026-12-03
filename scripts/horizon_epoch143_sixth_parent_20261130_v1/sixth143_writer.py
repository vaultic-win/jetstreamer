"""Derive the sixth 143 reader and its enrollment from the active sealed writer."""
from hashlib import sha256
import json
from pathlib import Path
import re

from sixth143_launch_members import BASE, read, need, once
from sixth143_inputs import IID
from fifth143_writer import after
from stage_next_hourly170_cadence import lift, require_live_incumbent

FIFTH_READER = "3f746d73e28ddc347d0f41d364273485e47c2bde2b137d72997f773f8ec2bb28"
FIFTH_CONTRACT = "0c4e99f231bae690f737d662a5b2eea45f4ead7a40e72f667d8249145577012d"
FIFTH_PREFIX = "34d142edd84b6710787bcc4ea14b98f553acc0269dd66c25ded108f974ef1e92"


def reader(body, contract):
    need(sha256(body).hexdigest() == FIFTH_READER, "different enrolled fifth reader")
    # The final function belongs to the older 170 handoff and stays on the fifth reader.
    source, original_170 = body.decode().split("\ndef preceding170_config(fleet, config):")
    need("import fifth73794079_status as current" in original_170, "missing fifth reader's 170 handoff")
    source = source.replace("fifth", "sixth")
    for before, new in (
        ("Bank 61,808,486", "Bank 61,818,362"),
        ("import fourth_hourly143 as previous", "import fifth_hourly143 as previous"),
        ("bootstrap=61_808_486, terminal=61_818_362", "bootstrap=61_818_362, terminal=61_819_933"),
        (FIFTH_CONTRACT, contract["sha256"]),
        ("sixth-hourly-20261129", "sixth-hourly-20261130"),
        ('date="20261129"', 'date="20261130"'),
        ("private-fourth-hourly-independent-acceptance", "private-fifth-hourly-independent-acceptance"),
        ('"379ae43bb99f4d03bdd925547a831ab5"', "PREVIOUS_IID"),
        ("PROFILE = FirstHourlyProfile(", f"PREVIOUS_IID = {IID!r}\n\nPROFILE = FirstHourlyProfile("),
        ("previous.profile_for(parent)", "previous.PROFILE"),
        ('and accepted["terminal_slot"] == PROFILE.bootstrap',
         f'and contract["prefix_acceptance"]["sha256"] == {FIFTH_PREFIX!r}\n'
         '         and accepted["terminal_slot"] == PROFILE.bootstrap'),
        ('and row["actor"]["producer_invocation_id"] == accepted["producer_invocation_id"]',
         'and row["actor"]["contract"] == previous.PROFILE.contract\n'
         '         and row["native_terminal"]["invocation_id"] == row["actor"]["producer_invocation_id"] == PREVIOUS_IID'),
    ):
        source = once(source, before, new)
    return source


def transition(version, owner, active, ready, static):
    source = Path(__file__).with_name("sixth143_transition.py").read_text()
    source = once(source, "import transition_v125 as prior", f"import transition_v{version} as prior")
    source = source.replace("V125_", f"V{version}_")
    for key, value in (("OWNER", owner), ("PACKAGE", ready["package"]), ("READY_SHA", active["ready"]["sha256"]),
                       ("CONTRACT", static["contract"]), ("OPERATOR", static["operator"])):
        source = once(source, key + " = None", f"{key} = {value!r}")
    return source


def derive(files, owner, active, ready, static, revision, guard):
    package = ready["package"]
    old = Path(package["path"]).parent
    match = re.fullmatch(r"tools-cold168-retry5-failed166-v(\d+)-entry146", old.name)
    need(match and read(owner) == active and read(active["ready"]) == ready
         and active["new"]["program"] == str(old / "status_cycle.py")
         and ready["fifth_hourly143_contract"]["sha256"] == FIFTH_CONTRACT
         and "sixth_hourly143_contract" not in ready
         and static["contract"]["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready) == ("publication172.py" in files), "different or repeated sixth enrollment")
    return derive_next(files,owner,active,ready,static,revision,guard,
                       preceding="fifth",upcoming="sixth",next_reader=reader,make_transition=transition)


def derive_next(files,owner,active,ready,static,revision,guard,*,preceding,upcoming,next_reader,make_transition):
    """Carry every registered sibling and replace only the new 143 interval's projections."""
    package = ready["package"]
    old = Path(package["path"]).parent
    match = re.fullmatch(r"tools-cold168-retry5-failed166-v(\d+)-entry146",old.name)
    version = int(match[1])
    new = version + 1
    target = old.with_name(f"tools-cold168-retry5-failed166-v{new}-entry146")

    def body(name):
        return files[name][0].decode()

    before, current = f"{preceding}_hourly143", f"{upcoming}_hourly143"
    cycle = lift(body("status_cycle.py"), version, new)
    for marker in (f"import {before}", f"modules.extend([{before},{before}.telemetry])",
                   f"forecaster = {before}", f"status143 = {before}",
                   f"successor = fleet.get({before}.PROFILE.field) or successor"):
        cycle = after(cycle, marker, [f"if FAILED166_VERSION >= {new}:", "    " + marker.replace(before,current)])
    population = after(body("hourly_population.py"),f"import {before} as {preceding}",[f"import {current} as {upcoming}"])
    prior_row = "fourth_row" if preceding == "fifth" else "rows[-1][1]"
    population = after(population, f"rows.append(({preceding}.PROFILE, {preceding}.census(context, {prior_row})))"
                       if preceding != "fifth" else "rows.append((fifth.PROFILE, fifth.census(context,fourth_row)))",
                       [f"rows.append(({upcoming}.PROFILE, {upcoming}.census(context, rows[-1][1])))"])
    legacy = after(body(before+".py"),"def legacy_fleet(fleet):",
                   [f"    from {current} import legacy_fleet as before_{upcoming}",f"    fleet = before_{upcoming}(fleet)"])
    changes = {
        "status_cycle.py":cycle,"hourly_population.py":population,before+".py":legacy,
        current+".py":next_reader(files[before+".py"][0],static["contract"]),
        upcoming+"143_guard.py":guard,f"transition_v{new}.py":make_transition(version,owner,active,ready,static),
    }
    pattern = rf"(cutover|[vV])({version - 1}|{version})(?!\d)"
    cut = re.sub(pattern, lambda m: m[1] + str(int(m[2]) + 1), body(f"cutover{version}.py"))
    need(f"OLD = BASE / {old.name!r}" in cut and f"NEW = BASE / {target.name!r}" in cut,
         "different writer cutover paths")
    older = read(read(ready["old_owner"])["ready"])["package"]
    cut = once(cut, older["sha256"], package["sha256"])
    cut = once(cut, ready["old_owner"]["sha256"], owner["sha256"])
    cut = require_live_incumbent(cut, ready)
    if "publication172" in ready and f"publication172=transition_v{new}.publisher172()" not in cut:
        marker = f"publication167=transition_v{new}.adopt167_169.current(fleet)"
        cut = once(cut, marker, f"publication172=transition_v{new}.publisher172(), " + marker)
    changes[f"cutover{new}.py"] = cut
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        source = body(name)
        marker = repr(old.name) + ")"
        need(source.count(marker) == count, "different enrolled writer path in " + name)
        changes[name] = source.replace(marker, repr(old.name) + ", " + repr(target.name) + ")")
    output = {name: value for name, value in files.items() if name != "SHA256SUMS"}
    for name, source in changes.items():
        compile(source, name, "exec")
        output[name] = (source.encode(), files.get(name, (None, 0o444))[1])
    history = json.loads(body("SOURCE.json"))
    history.update(source_commit=revision, preceding_writer=owner, preceding_package=package,
                   **{current+"_contract":static["contract"],current+"_operator":static["operator"],
                      current+"_inputs":static["inputs"],"updated":sorted(changes)})
    output["SOURCE.json"] = json.dumps(history, indent=2, sort_keys=True).encode() + b"\n", 0o444
    return target, output
