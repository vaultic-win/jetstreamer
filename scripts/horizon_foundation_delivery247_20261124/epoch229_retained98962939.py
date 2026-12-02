"""Extend the guarded Foundation cadence through epoch 229 slot 98,962,939."""

import hashlib
from pathlib import Path
import sys


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch258-staged-recovery-v1.py"
RELEASE = BASE / "horizon229-98962939-retained-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch229-98962939-retained-v1.py"
REGISTRATION = CONTROL / "epoch229_retained98962939_registration.py"
PREVIOUS_SHA = "8fb4b48caa22ed10b8fc6ed28567c8f04348c5961e1732f0c00a949206afe2c4"
SCOPE_SHA = "6ededb6c1fd3dc089b0adfe9d395b3e0aea91f93ba59148a4570e58f052a74f5"
PREDECESSOR_SHA = "08d022c28c1dacb67d4951ba730fdb87a5a34ced95bfd1774a17180299c4ef19"


def checked_source(raw, expected):
    assert hashlib.sha256(raw).hexdigest() == expected
    return raw.decode()


def substitute(code, replacements):
    for before, after in replacements:
        assert code.count(before) == 1, before
        code = code.replace(before, after)
    return code


def rename_scope(code):
    return (code.replace("98955115-bank98949359", "98962939-retained")
            .replace("foundation-epoch229-bank98949359-fleet-release-v1",
                     "foundation-epoch229-retained98962939-fleet-release-v1")
            .replace("9fac62ca63a4410513548950192265c9bf8d16931973dd9a4e84b2c034efc039", SCOPE_SHA))


def render_launch(raw):
    code = rename_scope(checked_source(raw, "c7415684e48589be97956da490b2ddc3cbcf53e0d28fa630c4ef165e8db8c794"))
    first, last = code.index("def check_previous("), code.index("def validate_scope(")
    code = code[:first] + f'''def check_previous(source):
    proof = shared.read(source["predecessor_verification"])
    assert proof["schema"] == "foundation-epoch229-98955115-private-full-and-overlap-v1"
    predecessor = {{"path": str(PREVIOUS / "terminal.json"), "sha256": "{PREDECESSOR_SHA}"}}
    terminal = shared.read(predecessor)
    invocation = "224a2094ac964cf29052ccd5291396dd"
    assert proof["terminal"] == predecessor
    assert proof["slots"] == [FIRST, 98_955_115]
    assert proof["positions"] == 15_849 and proof["overlap_positions"] == 8_542
    assert proof["replay_invocation"] == terminal["invocation_id"] == invocation
    assert proof["archive"] == terminal["private_output"]
    assert proof["terminal_blockhash"] == "6ikk6nmUKUqMqDYrx6bCMk5bCudns8BZXTgpj38FaFWg"
    assert terminal["producer"]["MainPID"] == "0" and terminal["guard_drained"]
    assert terminal["terminal_checkpoint_verified"] and terminal["exit_status"] == 0
    assert terminal["protective_stop"] is None
    assert not proof["publication_authorized"] and not terminal["publication_authorized"]
    for unit in (
        "horizon-qualify-229-hourly-98955115-bank98949359-v1.service",
        "qa-229-hourly-98955115-bank98949359-controller-v1.service",
        "horizon-229-hourly-98955115-bank98949359-protective-v1.service",
        "epoch229-98955115-overlap-retry-v1.service",
    ):
        require_drained(unit)
    assert shared.props("horizon-229-hourly-98955115-bank98949359-protective-v1.timer",
                        "ActiveState,Job") == {{"ActiveState": "inactive", "Job": ""}}


''' + code[last:]
    return substitute(code, (
        ('PREVIOUS = BASE / "horizon229-98947168-scratch96-production-v1"',
         'PREVIOUS = BASE / "horizon229-98955115-bank98949359-production-v1"'),
        ("98_939_266, 98_939_267, 98_955_115", "98_939_266, 98_939_267, 98_962_939"),
        ("Hae7ewNEj2ZAacYmnSD9C22S9xjGVBM5s2mqznqJnN55", "8WpvrLN237ng5bWix13JhL26xdrsUEFh8PFqx1uY6Ktn"),
        ('BLOCKHASH = "6ikk6nmUKUqMqDYrx6bCMk5bCudns8BZXTgpj38FaFWg"',
         'BLOCKHASH = "6B3uiHHWqRRomCtCWGNgnt7fEZ6rz3mCsfyciMvNVtCY"'),
        ("    check_prior_failure(source)\n", ""),
        ("roster-v14", "roster-v15"),
        ("-229-bank98949359-launch-", "-229-retained98962939-launch-"),
        ("Verify PoH and compare all 8,542 overlapping positions.",
         "Verify PoH and compare all 15,849 overlapping positions."),
    ))


def render_registration(raw):
    code = rename_scope(checked_source(raw, "814df9217016a35253098aa3a7648bfd7b2cc9d6c704108b5c27e4688e934924"))
    return substitute(code, (
        ("(98939267, 98955115)", "(98939267, 98962939)"),
        ("Compare signed parent Bank hashes at 98949358 and 98949359, confirm child 98949360, then verify 98955115.",
         "Replay through 98,962,939, then verify PoH and compare all 15,849 retained positions."),
    ))


def render_cycle(raw):
    code = checked_source(raw, PREVIOUS_SHA)
    anchor = "repair227.checked_release()\nimport epoch258_delivery_cadence"
    registration_anchor = "cfg['diagnostic_replays'] += eighth229.configuration()\n"
    fleet_anchor = "    active_private_intervals = set()\n"
    retry_anchor = "            eighth_before = eighth229.closed_reference()\n"
    return substitute(code, (
        (anchor,
         "repair227.checked_release()\nimport epoch229_retained98962939 as retained229\n"
         "import epoch229_retained98962939_registration as ninth229\n"
         "retained229.checked_release()\nimport epoch258_delivery_cadence"),
        (registration_anchor, registration_anchor + "cfg['diagnostic_replays'] += ninth229.configuration()\n"),
        (fleet_anchor, '''    retained_release = retained229.checked_release()
    assert retained_release["cycle"] == sealed_226_file(Path(__file__))
    assert publication_handoff.checked_image(retained_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_release["fleet"]))
    ninth_closed = ninth229.register(plan)
    ninth_launch, _ = ninth229.registration()
    add(plan["gates"]["229"], sealed_226_file(retained229.RELEASE))
    if ninth_launch:
        cohort += "-229retained98962939-" + (ninth_closed or ninth_launch)["sha256"]
''' + fleet_anchor),
        ("and not eighth229.owns(r)", "and not eighth229.owns(r) and not ninth229.owns(r)"),
        (retry_anchor, retry_anchor + "            ninth_before = ninth229.closed_reference()\n"),
        ("                    or (eighth_before is None and eighth229.await_closed_reference())",
         "                    or (eighth_before is None and eighth229.await_closed_reference())\n"
         "                    or (ninth_before is None and ninth229.await_closed_reference())"),
        ('    cmd = [sys.executable, "-B", repair227.__file__,',
         '    cmd = [sys.executable, "-B", retained229.__file__,'),
    ))


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_repair_cadence as repair227

    row = bound(sealed(RELEASE))
    assert row["schema"] == "foundation-epoch229-retained98962939-fleet-release-v1"
    assert row["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert row["previous_fleet"] == repair227.checked_release()["fleet"]
    assert row["cycle"] == sealed(CYCLE)
    assert row["adapter"] == sealed(Path(__file__)) and row["registration"] == sealed(REGISTRATION)
    assert row["admission_authorized"] is False and row["publication_authorized"] is False
    return row


def run_native_binding(previous, version):
    import epoch227_repair_cadence as repair227
    import epoch229_bank98949359_registration as eighth
    import epoch229_retained98962939_registration as ninth

    checked_release()
    original = eighth.owns
    try:
        eighth.owns = lambda row: original(row) or ninth.owns(row)
        repair227.run_native_binding(previous, version)
    finally:
        eighth.owns = original


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4
    action, previous, output = sys.argv[1:]
    if action == "--run-native-binding":
        run_native_binding(previous, output)
    else:
        render = {
            "--cycle": render_cycle, "--launcher": render_launch, "--registration": render_registration,
        }[action]
        code = render(Path(previous).read_bytes())
        compile(code, output, "exec")
        with Path(output).open("x") as stream:
            stream.write(code)
