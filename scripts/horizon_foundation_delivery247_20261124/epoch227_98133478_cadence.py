"""Enroll the Foundation epoch 227 replay through slot 98,133,478."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch266-115057217-v1.py"
PREVIOUS_SHA = "c53aa1bb50714e84d0e7cb1e8b596570fac01e9377e2dcdfa4544946b701e6e3"
CYCLE = CONTROL / "cycle-epoch227-98133478-v1.py"
RELEASE = BASE / "horizon227-checkpoint-98133478-cadence-v1/acceptance.json"
END = 98_133_478
VERIFIER = "foundation-227-98125998-checkpoint-verification-v1.service"
VERIFICATION = BASE / "horizon227-checkpoint-98125998-private-verification-v1/verification.json"
CADENCE = "foundation-publication-cadence-v222.service"
CONTROLLER = "qa-227-checkpoint-98133478-controller-v1.service"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch266_115057217_cadence as prior

    release = bound(sealed(RELEASE))
    previous = prior.checked_release()
    assert release["schema"] == "foundation-epoch227-98133478-cadence-v1"
    assert release["previous_cycle"] == previous["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["adapter"] == sealed(Path(__file__))
    for name in ("build", "fleet", "profile", "launcher", "roster", "shadow"):
        assert release[name] == sealed(Path(release[name]["path"]))
    assert release["publication_authorized"] is False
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
    opening = "successor266.install_meter(diagnostic296_meter)\n"
    config = "cfg['diagnostic_replays'] += following227.configuration(extension227.END)\n"
    fleet = '    cohort += "-266115057217"\n'
    owners = "or following227.owns(r, f, extension227.END)]"
    before_close = "            extension_before = following227.closed_reference(extension227.END)\n"
    await_close = "                    or (extension_before is None and following227.await_closed_reference(extension227.END))\n"
    binding = 'str(T / "epoch266_115057217_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (opening, opening + "import epoch227_98133478_cadence as checkpoint227_98133478\n"
         "checkpoint227_98133478.install_route(following227)\n"),
        (config, config + "cfg['diagnostic_replays'] += following227.configuration(checkpoint227_98133478.END)\n"),
        (fleet, fleet + '''    checkpoint_release = checkpoint227_98133478.checked_release()
    assert publication_handoff.checked_image(checkpoint_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(checkpoint_release["fleet"]))
    checkpoint_ref = following227.register(plan, checkpoint227_98133478.END)
    if checkpoint_ref is not None:
        if checkpoint_ref == following227.closed_reference(checkpoint227_98133478.END):
            if bound(checkpoint_ref)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Verify the checkpoint and compare the 61,999 retained positions."
        cohort += "-22798133478-" + checkpoint_ref["sha256"]
'''),
        (owners, owners[:-1] + " or following227.owns(r, f, checkpoint227_98133478.END)]"),
        (before_close, before_close + "            checkpoint_before = following227.closed_reference(checkpoint227_98133478.END)\n"),
        (await_close, await_close + "                    or (checkpoint_before is None and following227.await_closed_reference(checkpoint227_98133478.END))\n"),
        (binding, 'str(T / "epoch227_98133478_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    import epoch227_following_cadence_v1 as following
    import epoch266_115057217_cadence as prior

    checked_release()
    install_route(following)
    original = following.owns
    try:
        following.owns = lambda row, fleet, end=following.NEXT: original(row, fleet, end) or original(row, fleet, END)
        prior.run_native_binding(previous, version)
    finally:
        following.owns = original


def dispatch():
    from ordinary249.delivery248 import bound, props
    from epoch258_retry_cadence import sealed

    release = checked_release()
    proof = bound(sealed(VERIFICATION))
    assert proof["schema"] == "foundation-epoch227-98125998-private-full-and-overlap-v1"
    assert proof["positions"] == 61_999 and proof["overlap_positions"] == 54_329
    assert proof["replay_invocation"] == "19c5b5ddc16541c1b3fc8da1696b880b"
    assert proof["verification_invocation"] == "899d30ed573144578859d3101a293655"
    assert proof["publication_authorized"] is False
    result = subprocess.check_output(
        ["journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         f"UNIT={VERIFIER}", f"INVOCATION_ID={proof['verification_invocation']}",
         "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"], timeout=15,
    )
    event = json.loads(result)
    assert event["UNIT"] == VERIFIER and event["INVOCATION_ID"] == proof["verification_invocation"]
    deadline = time.monotonic() + 65
    while props(CADENCE, ["ActiveState", "Job"]) != {"ActiveState": "inactive", "Job": ""}:
        assert time.monotonic() < deadline, "awaiting Foundation cadence drain"
        time.sleep(1)
    assert f"{CYCLE} run" in props(CADENCE, ["ExecStart"])["ExecStart"]
    launcher = release["launcher"]["path"]
    subprocess.run(["/usr/bin/python3", "-IB", launcher, "--prepare-98133478"], check=True, timeout=30)
    subprocess.run(
        ["systemd-run", "--quiet", "--service-type=exec", f"--unit={CONTROLLER}",
         "--property=AllowedCPUs=8", "--property=MemoryMax=512M", "--property=MemorySwapMax=0",
         "--property=OOMPolicy=kill", "--property=RuntimeMaxSec=12h5min", "--property=LimitCORE=0",
         "/usr/bin/python3", "-IB", launcher, "--launch-98133478", release["roster"]["path"]],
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
