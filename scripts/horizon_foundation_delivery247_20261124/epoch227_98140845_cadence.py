"""Enroll the Foundation epoch 227 replay through checkpoint 98,140,845."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch266-115063169-v2.py"
PREVIOUS_SHA = "7d122b53479d10f807f3fc413981cbc303f05885f857ab4b960aa618550eab4b"
PREVIOUS_BINDING = CONTROL / "epoch266_115063169_cadence_v2.py"
CYCLE = CONTROL / "cycle-epoch227-98140845-v1.py"
RELEASE = BASE / "horizon227-checkpoint-98140845-cadence-v1/acceptance.json"
END = 98_140_845
VERIFIER = "foundation-227-98133478-checkpoint-verification-v1.service"
VERIFICATION = BASE / "horizon227-checkpoint-98133478-private-verification-v1/verification.json"
RETRY229 = BASE / "horizon229-98972164-repair-fleet-v1/acceptance.json"
VERIFICATION_SHA = "8509bbae88ddddc14911222870b4e4c5cbd9ca840f825da4a08b556eb6645fde"
CADENCE = "foundation-publication-cadence-v222.service"
CONTROLLER = "qa-227-checkpoint-98140845-controller-v1.service"


def verified_predecessor():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

    reference = sealed(VERIFICATION, VERIFICATION_SHA)
    proof = bound(reference)
    assert proof["schema"] == "foundation-epoch227-98133478-private-full-and-overlap-v1"
    assert (proof["positions"], proof["overlap_positions"]) == (69_479, 61_999)
    assert proof["replay_invocation"] == "de452402afdc45b59461c80bdff4cb6e"
    assert proof["verification_invocation"] == "2313fb1cb47544d39f59610474013963"
    assert proof["publication_authorized"] is False
    output = subprocess.check_output(
        ["journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         f"UNIT={VERIFIER}", f"INVOCATION_ID={proof['verification_invocation']}",
         "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"], timeout=15,
    )
    event = json.loads(output)
    assert event["UNIT"] == VERIFIER and event["INVOCATION_ID"] == proof["verification_invocation"]
    return reference


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch266_115063169_cadence_v2 as prior

    release = bound(sealed(RELEASE))
    previous = prior.checked_release()
    assert release["schema"] == "foundation-epoch227-98140845-cadence-v1"
    assert release["previous_cycle"] == previous["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["adapter"] == sealed(Path(__file__))
    assert release["predecessor"] == sealed(VERIFICATION, VERIFICATION_SHA)
    for name in ("build", "fleet", "profile", "launcher", "roster", "shadow"):
        assert release[name] == sealed(Path(release[name]["path"]))
    shadow = bound(release["shadow"])
    assert shadow["same_cutoff_equivalent"] and not shadow["admission_issued"]
    assert all(release[key] == shadow[key] for key in ("build", "previous_fleet", "roster", "fleet"))
    retry = bound(sealed(RETRY229))
    assert retry["schema"] == "foundation-epoch229-98972164-repair-fleet-release-v1"
    assert all(retry[key] == release[key] for key in ("cycle", "roster", "fleet", "build", "shadow"))
    for name in ("scope", "profile", "registration", "launcher"):
        assert retry[name] == sealed(Path(retry[name]["path"]))
    assert release["publication_authorized"] is False and retry["publication_authorized"] is False
    return release


def install_route(following):
    previous = following.route

    def route(end):
        if end != END:
            return previous(end)
        return (BASE / f"horizon227-checkpoint-{end}-production-v1",
                f"horizon-qualify-227-v1625-checkpoint-{end}-v1.service",
                f"/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{end}-v1")

    following.route = route


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    opening = "checkpoint266_115063169.install_meter(diagnostic296_meter)\n"
    config = "cfg['diagnostic_replays'] += following227.configuration(checkpoint227_98133478.END)\n"
    fleet = '    cohort += "-266115063169"\n'
    retry_config = "cfg['diagnostic_replays'] += signed_retry229.configuration()\n"
    retry_owners = "and not signed_retry229.owns(r)\n"
    retry_close = "            signed_retry_before = signed_retry229.closed_reference()\n"
    retry_wait = "                    or (signed_retry_before is None and signed_retry229.await_closed_reference())\n"
    owners = "or following227.owns(r, f, checkpoint227_98133478.END)]"
    before_close = "            checkpoint_before = following227.closed_reference(checkpoint227_98133478.END)\n"
    await_close = "                    or (checkpoint_before is None and following227.await_closed_reference(checkpoint227_98133478.END))\n"
    binding = 'str(T / "epoch266_115063169_cadence_v2.py"),\n           "--run-native-binding"'
    for before, after in (
        (opening, opening + "import epoch227_98140845_cadence as checkpoint227_98140845\n"
         "checkpoint227_98140845.install_route(following227)\n"
         "import epoch229_98972164_registration as checkpoint229_98972164\n"),
        (config, config + "cfg['diagnostic_replays'] += following227.configuration(checkpoint227_98140845.END)\n"),
        (retry_config, retry_config + "cfg['diagnostic_replays'] += checkpoint229_98972164.configuration()\n"),
        (retry_owners, "and not signed_retry229.owns(r) and not checkpoint229_98972164.owns(r)\n"),
        (retry_close, retry_close + "            checkpoint229_before = checkpoint229_98972164.closed_reference()\n"),
        (retry_wait, retry_wait + "                    or (checkpoint229_before is None and checkpoint229_98972164.await_closed_reference())\n"),
        (fleet, fleet + '''    following_checkpoint_release = checkpoint227_98140845.checked_release()
    assert publication_handoff.checked_image(following_checkpoint_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(following_checkpoint_release["fleet"]))
    next_checkpoint = following227.register(plan, checkpoint227_98140845.END)
    if next_checkpoint is not None:
        if next_checkpoint == following227.closed_reference(checkpoint227_98140845.END):
            if bound(next_checkpoint)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Verify the checkpoint and compare the 69,479 retained positions."
        cohort += "-22798140845-" + next_checkpoint["sha256"]
    matched_retry = checkpoint229_98972164.register(plan)
    retry_launch, _ = checkpoint229_98972164.registration()
    if retry_launch is not None:
        cohort += "-22998972164-" + (matched_retry or retry_launch)["sha256"]
'''),
        (owners, owners[:-1] + " or following227.owns(r, f, checkpoint227_98140845.END)]"),
        (before_close, before_close + "            following_checkpoint_before = following227.closed_reference(checkpoint227_98140845.END)\n"),
        (await_close, await_close + "                    or (following_checkpoint_before is None and following227.await_closed_reference(checkpoint227_98140845.END))\n"),
        (binding, 'str(T / "epoch227_98140845_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    import epoch227_following_cadence_v1 as following
    import epoch229_98972164_registration as retry
    import epoch229_retained98970796_registration as retained

    checked_release()
    install_route(following)
    original = following.owns
    original_retained = retained.owns
    original_argv = sys.argv
    try:
        following.owns = lambda row, fleet, end=following.NEXT: original(row, fleet, end) or original(row, fleet, END)
        retained.owns = lambda row: original_retained(row) or retry.owns(row)
        sys.argv = [str(PREVIOUS_BINDING), "--run-native-binding", previous, version]
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
    finally:
        following.owns = original
        retained.owns = original_retained
        sys.argv = original_argv


def dispatch():
    from ordinary249.delivery248 import props

    release = checked_release()
    assert release["predecessor"] == verified_predecessor()
    assert props(CADENCE, ["ActiveState", "Job"]) == {"ActiveState": "inactive", "Job": ""}
    assert f"{CYCLE} run" in props(CADENCE, ["ExecStart"])["ExecStart"]
    launcher = release["launcher"]["path"]
    subprocess.run(
        ["systemd-run", "--quiet", "--service-type=exec", f"--unit={CONTROLLER}",
         "--property=AllowedCPUs=8", "--property=MemoryMax=512M", "--property=MemorySwapMax=0",
         "--property=OOMPolicy=kill", "--property=RuntimeMaxSec=14h5min", "--property=LimitCORE=0",
         "/usr/bin/python3", "-IB", launcher, "--launch-98140845", release["roster"]["path"]],
        check=True, timeout=20,
    )


if __name__ == "__main__":
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    if sys.argv[1:] == ["--dispatch"]:
        dispatch()
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        run_native_binding(*sys.argv[2:])
