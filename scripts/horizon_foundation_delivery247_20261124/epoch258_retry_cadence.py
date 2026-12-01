"""Enroll the epoch 258 retry without changing the Foundation timer."""

import hashlib
import json
import os
from pathlib import Path
import stat
import sys


CONTROL = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
PRIOR_RELEASE = CONTROL.parent / "horizon229-98944218-candidate-fleet-v1/acceptance.json"
PRIOR_CYCLE = CONTROL / "cycle-epoch229-98944218-candidate-v1.py"
PRIOR_CYCLE_SHA = "94082ca7fedb2d1bdd92400f0e85d2ba4e89c69562bd690c0d9a47f34ab5eda8"
RELEASE = CONTROL.parent / "horizon258-retry-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch258-current-reader-delivery-v2.py"
ADAPTER = CONTROL / "delivery261_258_retry.py"
PRIOR_LAUNCHER_SHA = "6bfad5d8377fc70b12f13d86ac7274e5c271e7b323da512f18e5ec2834abe4e2"


def sealed(path, sha=None):
    metadata = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(metadata.st_mode)
    assert metadata.st_uid == 0 and metadata.st_nlink == 1 and not metadata.st_mode & 0o222
    with path.open("rb") as stream:
        assert os.path.samestat(metadata, os.fstat(stream.fileno()))
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    assert sha is None or digest == sha, path
    return {"path": str(path), "sha256": digest}


def checked_release():
    reference = sealed(RELEASE)
    raw = RELEASE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == reference["sha256"]
    row = json.loads(raw)
    assert row["schema"] == "foundation-epoch258-retry-fleet-release-v1"
    assert row["previous_release"] == sealed(PRIOR_RELEASE)
    assert row["previous_cycle"] == sealed(PRIOR_CYCLE, PRIOR_CYCLE_SHA)
    assert row["cycle"] == sealed(CYCLE)
    assert row["controller"] == sealed(Path(__file__)) and row["adapter"] == sealed(ADAPTER)
    assert row["admission_authorized"] is False and row["publication_authorized"] is False
    return row


def observer(config):
    import delivery261_258_retry as delivery
    import epoch258_delivery_cadence
    import publication_handoff

    if config.get("retry_unit") == delivery.RETRY_UNIT258:
        return Path(publication_handoff.checked_image(checked_release()["observer"]))
    return epoch258_delivery_cadence.observer()


def run_native_binding(previous, version):
    checked_release()
    import delivery261_258_retry as delivery
    import epoch229_window_98944218_candidate_cadence_v1 as predecessor

    sys.modules["delivery261_258"] = delivery
    predecessor.run_native_binding(previous, version)


def render_cycle(raw):
    assert hashlib.sha256(raw).hexdigest() == PRIOR_CYCLE_SHA
    code = raw.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    replace("import delivery261_258 as delivery261\n",
            "import delivery261_258_retry as delivery261\n"
            "import epoch258_retry_cadence as retry258\nretry258.checked_release()\n")
    replace("        return delivery258.observer()",
            '        return retry258.observer(cfg["delivery258_claim"])')
    replace('assert fourth_release["cycle"] == sealed_226_file(Path(__file__))',
            'assert fourth_release["cycle"] == sealed_226_file(retry258.PRIOR_CYCLE)')
    replace('    fourth_closed = fourth229.register(plan)\n',
            '    retry_release = retry258.checked_release()\n'
            '    assert retry_release["previous_fleet"] == fourth_release["fleet"]\n'
            '    fleet_image = Path(publication_handoff.checked_image(retry_release["fleet"]))\n'
            '    add(plan["gates"]["258"], retry258.sealed(retry258.RELEASE))\n'
            '    fourth_closed = fourth229.register(plan)\n')
    replace('    cmd = [sys.executable, "-B", fourth229.__file__,',
            '    cmd = [sys.executable, "-B", retry258.__file__,')
    compile(code, str(CYCLE), "exec")
    return code.encode()


def render_launcher(raw):
    assert hashlib.sha256(raw).hexdigest() == PRIOR_LAUNCHER_SHA
    code = raw.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    replace('RELEASE = BASE / "horizon258-delivery-cadence-v1"',
            'RELEASE = BASE / "horizon258-retry-fleet-v1"')
    replace('ROSTER = BASE / "horizon258-delivery-roster-v1/horizon-native262-foundation-roster"',
            'ROSTER = RELEASE / "horizon-native262-foundation-roster"')
    replace('PLAN = TERMINAL / "epoch-258/reader-plan.json"',
            'PREPARATION = BASE / "horizon258-reader-manifest-equivalence-30748f809-v1"\n'
            'PLAN = PREPARATION / "reader-plan.json"\n'
            'PRIOR_CLOSURE = PREPARATION / "prior-publisher-closure.json"\n'
            'PRIOR_UNIT = "horizon-upload-258-current-reader-v1.service"')
    replace('STATE = BASE / "horizon258-current-reader-delivery-v1"',
            'STATE = BASE / "horizon258-current-reader-delivery-v2"')
    replace('\nUNIT = "horizon-upload-258-current-reader-v1.service"',
            '\nUNIT = "horizon-upload-258-current-reader-v2.service"')
    replace('ref(RELEASE / "installed.json", "d352fdc155785207d75af3642c88165c05a58be1adaf33eb1cfa009caad7587f")',
            'ref(RELEASE / "installed.json")')
    replace('    uploader = ref(UPLOADER', '''    released = json.loads((RELEASE / "acceptance.json").read_bytes())
    assert released["schema"] == "foundation-epoch258-retry-fleet-release-v1"
    assert released["launcher"] == ref(Path(__file__)) and released["admission_authorized"] is False
    prior = ref(PRIOR_CLOSURE, "99b57b892c5f4453ed5d899fa148b7f75a9af97147124703e25054891173db65")
    prior_body = json.loads(PRIOR_CLOSURE.read_bytes())
    assert prior_body["schema"] == "foundation-epoch258-reader-retry-prior-closure-v1"
    assert properties(PRIOR_UNIT, ",".join(prior_body["failed_terminal"])) == prior_body["failed_terminal"]
    for leaf in ("failed_claim", "failed_launch"):
        record = prior_body[leaf]
        assert ref(Path(record["path"])) == record
    uploader = ref(UPLOADER''')
    replace('"1c95b5070cf1c603681db1572870c51bdc572ab6f5d9f7bfc622aca26d1d9a8c"',
            '"22dd69e9c136e95ef76ac45b2a2806c33adad4e1238b7e4eb6895a2d31e1cbdd"')
    replace('    plan = json.loads(PLAN.read_bytes())',
            '    assert prior_body["corrected_reader_plan"] == reader\n    plan = json.loads(PLAN.read_bytes())')
    replace('    assert playback == TERMINAL / "epoch-258/playback" and playback.resolve(strict=True) == playback',
            '    assert playback == PREPARATION / "playback" and playback.resolve(strict=True) == playback')
    replace('    ref(ROSTER, "c0376fb318ce64220204350b9999408be529f9dd6b3544e9e07c3d8a453f92b1")',
            '    assert ref(ROSTER) == released["roster"]')
    replace('"receipt_scratch_maximum_bytes": 1 << 30}',
            '"receipt_scratch_maximum_bytes": 1 << 30, "prior_publisher_closure": prior}')
    replace('assert "cycle-epoch258-current-reader-delivery-v1.py run ;"',
            'assert "cycle-epoch258-current-reader-delivery-v2.py run ;"')
    replace('            "uploader":uploader, "authenticated_missing_pair":bound_inventory, "staging_copy_required":False,',
            '            "uploader":uploader, "authenticated_missing_pair":bound_inventory, "staging_copy_required":False,\n'
            '            "prior_publisher_closure":prior,')
    replace('    assert names.difference(guards) == set(fit["owners"]), names.symmetric_difference(set(fit["owners"]) | set(guards))',
            '''    controls = set()
    reserved_control = 0
    if fit.get("active_diagnostic_229_registration"):
        supervisor = "qa-229-hourly-98944218-candidate-controller-v1.service"
        replay = fit["active_diagnostic_229_registration"]
        launch_path = Path(replay["path"])
        assert ref(launch_path) == replay
        launched = json.loads(launch_path.read_bytes())
        assert launched["invocation_id"] == "cecbce8614e7456ab30588196c5cf75f"
        assert fit["owners"][launched["unit"]]["systemd"]["InvocationID"] == launched["invocation_id"]
        actual = properties(supervisor, "InvocationID,ActiveState,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax")
        assert actual == {"InvocationID":"a3c762d0340b4a44a3159799c8d77aba","ActiveState":"active",
                          "MainPID":"905106","ControlGroup":"/system.slice/"+supervisor,"AllowedCPUs":"11",
                          "MemoryMax":"536870912","MemorySwapMax":"0"}
        controls.add(supervisor)
        reserved_control = int(actual["MemoryMax"])
    assert names.difference(guards) == set(fit["owners"]) | controls''')
    replace('    needed = cap["required_remaining_memory_bytes"]',
            '    needed = cap["required_remaining_memory_bytes"] + reserved_control')
    replace('mem["MemTotal"] >= cap["required_hard_memory_bytes"]',
            'mem["MemTotal"] >= cap["required_hard_memory_bytes"] + reserved_control')
    compile(code, "launch_epoch258_retry.py", "exec")
    return code.encode()


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__
    command, source, destination = sys.argv[1:]
    if command == "--run-native-binding":
        run_native_binding(source, destination)
    else:
        render = {"--cycle": render_cycle, "--launcher": render_launcher}[command]
        rendered = render(Path(source).read_bytes())
        with Path(destination).open("xb") as output:
            output.write(rendered)
