"""Turn over the guarded epoch 227 replay after the 98,118,328 overlap closes."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-99819190-v1.py"
PREVIOUS_SHA = "d7c0b23cd91eedfa87e0f7e06a26a55566bf13fc7544666485ac1cbf37f0ee99"
CYCLE = CONTROL / "cycle-epoch227-98125998-v1.py"
RELEASE = BASE / "horizon227-checkpoint-98125998-cadence-v1/acceptance.json"
END = 98_125_998
VERIFIER = "foundation-227-98118328-checkpoint-verification-v1.service"
VERIFICATION = BASE / "horizon227-checkpoint-98118328-private-verification-v1/verification.json"
CADENCE = "foundation-publication-cadence-v222.service"
CONTROLLER = "qa-227-checkpoint-98125998-controller-v1.service"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch231_99819190_cadence as prior

    release = bound(sealed(RELEASE))
    previous = prior.checked_release()
    assert release["schema"] == "foundation-epoch227-98125998-cadence-v1"
    assert release["previous_cycle"] == previous["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["adapter"] == sealed(Path(__file__))
    for name in ("fleet", "profile", "launcher", "roster"):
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
    opening = "extension231.install_meter(diagnostic296_meter)\n"
    configuration = "cfg['diagnostic_replays'] += following227.configuration(following227.FOLLOWING)\n"
    fleet_hook = '    cohort += "-23199819190"\n'
    owners = "or following227.owns(r, f, following227.FOLLOWING)]"
    before_close = "            following_before = following227.closed_reference(following227.FOLLOWING)\n"
    await_close = "                    or (following_before is None and following227.await_closed_reference(following227.FOLLOWING))\n"
    binding = 'str(T / "epoch231_99819190_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (opening, opening + "import epoch227_98125998_cadence as extension227\n"
         "extension227.install_route(following227)\n"),
        (configuration, configuration + "cfg['diagnostic_replays'] += following227.configuration(extension227.END)\n"),
        (fleet_hook, fleet_hook + '''    extension_release = extension227.checked_release()
    assert publication_handoff.checked_image(extension_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(extension_release["fleet"]))
    extension_ref = following227.register(plan, extension227.END)
    if extension_ref is not None:
        if extension_ref == following227.closed_reference(extension227.END):
            if bound(extension_ref)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Verify the checkpoint and compare the 54,329 retained positions."
        cohort += "-22798125998-" + extension_ref["sha256"]
'''),
        (owners, owners[:-1] + " or following227.owns(r, f, extension227.END)]"),
        (before_close, before_close + "            extension_before = following227.closed_reference(extension227.END)\n"),
        (await_close, await_close + "                    or (extension_before is None and following227.await_closed_reference(extension227.END))\n"),
        (binding, 'str(T / "epoch227_98125998_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    import epoch227_following_cadence_v1 as following
    import epoch231_99819190_cadence as prior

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
    assert proof["schema"] == "foundation-epoch227-98118328-private-full-and-overlap-v1"
    assert proof["positions"] == 54_329 and proof["overlap_positions"] == 47_186
    assert proof["replay_invocation"] == "f8987a38156a4d6d9401e47e88b8759c"
    assert proof["verification_invocation"] == "ff7b81f58549459e8ccd18e429f0c4a0"
    assert proof["publication_authorized"] is False
    result = subprocess.check_output(
        ["journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         f"UNIT={VERIFIER}", f"INVOCATION_ID={proof['verification_invocation']}",
         "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"], timeout=15,
    )
    event = json.loads(result)
    assert event["UNIT"] == VERIFIER and event["INVOCATION_ID"] == proof["verification_invocation"]
    deadline = time.monotonic() + 100
    while props(CADENCE, ["ActiveState", "Job"]) != {"ActiveState": "inactive", "Job": ""}:
        assert time.monotonic() < deadline, "awaiting Foundation cadence drain"
        time.sleep(1)
    assert f"{CYCLE} run" in props(CADENCE, ["ExecStart"])["ExecStart"]
    launcher = release["launcher"]["path"]
    subprocess.run(["/usr/bin/python3", "-IB", launcher, "--prepare-extension"], check=True, timeout=30)
    subprocess.run(
        ["systemd-run", "--quiet", "--service-type=exec", f"--unit={CONTROLLER}",
         "--property=AllowedCPUs=8", "--property=MemoryMax=512M", "--property=MemorySwapMax=0",
         "--property=OOMPolicy=kill", "--property=RuntimeMaxSec=11h5min", "--property=LimitCORE=0",
         "/usr/bin/python3", "-IB", launcher, "--launch-extension", release["roster"]["path"]],
        check=True, timeout=20,
    )


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] == ["--dispatch"]:
        sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
        dispatch()
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
        run_native_binding(*sys.argv[2:])
