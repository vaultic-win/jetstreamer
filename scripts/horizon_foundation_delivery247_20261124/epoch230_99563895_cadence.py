"""Enroll the private Foundation epoch 230 interval through slot 99,563,895."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch227-98163407-v1.py"
PREVIOUS_SHA = "2c2a70b4334ab7b836bf09f3a2e04a11e21dee8597e6d8dce8cc6072b9a32d49"
PREVIOUS_BINDING = CONTROL / "epoch227_98163407_cadence.py"
CYCLE = CONTROL / "cycle-epoch230-99563895-v1.py"
RELEASE = BASE / "horizon230-99563895-fleet-v1/acceptance.json"
VERSION = "following-99556007-v1"
WINDOWS = {
    VERSION: (
        230, "horizon230-following-99556007-runtime-v1", "epoch230-private-following-99556007-window",
        "horizon-qualify-230-following-99556007-v1.service", "qualification-230-following-99556007-v1",
        "bf18700890a394602a31bf7c77ca6a7a7de3601085906192355267f2a8ae712a",
        "37a6096f018cd538e250e82bc2340196b17fb44fa91ff0cd5e328ed09be83200",
        "foundation-epoch230-following-guard-release-fit-v1",
    ),
}


def install_meter(meter):
    previous_paths = meter.attempt_paths
    previous_registration = meter.registration
    for version, (epoch, state, kind, *_) in WINDOWS.items():
        assert version not in meter.FOCUSED and version not in meter.ATTEMPTS
        meter.FOCUSED[version] = (epoch, state, kind)
        meter.ATTEMPTS += (version,)

    def paths(version):
        if version not in WINDOWS:
            return previous_paths(version)
        _, state, _, unit, root, *_ = WINDOWS[version]
        return unit, BASE / state, Path("/home/ubuntu/.jetstreamer-private") / root

    def registration(version):
        row = previous_registration(version)
        if version not in WINDOWS or row is None:
            return row
        _, launch = row
        unit, state, _ = paths(version)
        *_, profile_sha, preflight_sha, release_schema = WINDOWS[version]
        profile = meter.sealed(state / "profile.json")
        preflight = meter.sealed(state / "preflight.json")
        assert profile["sha256"] == profile_sha and preflight["sha256"] == preflight_sha
        assert launch["unit"] == unit and launch["profile"] == profile
        admission = meter.bound(launch["admission"])
        assert admission["preflight"] == preflight and admission["profile"] == profile
        release = meter.bound(launch["guard_release_fit"])
        assert release["schema"] == release_schema and release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = paths
    meter.registration = registration


def install_status(status, meter):
    import math

    previous = status.placement
    version = "following-99556007-v1"

    def placement(epoch, sample):
        if epoch != 230:
            return previous(epoch, sample)
        unit, _, root = meter.attempt_paths(version)
        rows = [row for row in sample["diagnostic_replays"] if row["producer_unit"] == unit]
        if not rows:
            return previous(epoch, sample)
        row, = rows
        registration, launch = meter.registration(version)
        owner = status.props(unit, status.FIELDS)
        if (owner["ActiveState"], owner["SubState"]) != ("active", "running"):
            return None
        assert owner["InvocationID"] == launch["invocation_id"] and owner["NRestarts"] == "0"
        assert int(owner["MainPID"]) == launch["main_pid"]
        assert row["status"] == "observed" and row["expected_producer_invocation_id"] == launch["invocation_id"]
        observation = row["observation"]
        assert observation["invocation_binding_stable"] and observation["scratch_path"] == str(root)
        work = observation["useful_work"]
        if not work["sufficient_for_rates"]:
            return None
        assert work["journal_invocation_id"] == launch["invocation_id"]
        last = work["last"]["slot"]
        assert 99_556_007 < last <= 99_563_895
        profile = status.bound(launch["profile"])
        closed = status.bound(profile["prior_terminal"])
        verified = status.bound(profile["prior_playback"])
        assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
        assert verified["schema"] == "foundation-epoch230-99556007-full-poh-v1"
        assert verified["native_terminal"] == closed["native_terminal"]
        assert (verified["last_slot"], verified["positions"], verified["poh_blocks"]) == (99_556_007, 8306, 7800)
        archive = Path(next(arg.split("=", 1)[1] for arg in profile["argv"] if arg.startswith("--horizon-output=")))
        assert archive.is_relative_to(root / "work/output")
        first_epoch_slot, last_epoch_slot = 99_437_434, 99_791_404
        retained = verified["last_slot"] - first_epoch_slot + 1
        measured = work["slots_per_second"]
        assert math.isfinite(measured) and measured > 0
        allowance = 12 * 3600
        model = dict(remaining_slot_range=[first_epoch_slot, last_epoch_slot], window_slots_executed=last - 99_556_007,
                     completed_window_positions=retained, window_positions_credited=0, replay_slots_per_sec=measured,
                     repair_and_turnover_seconds=allowance, delivery_seconds=status.DELIVERY_SECONDS)
        seconds = math.ceil((last_epoch_slot - first_epoch_slot + 1 - retained) / measured)
        return (owner, None, "replay", archive, seconds + allowance + status.DELIVERY_SECONDS,
                [registration, profile["prior_terminal"], profile["prior_playback"]], model)

    status.placement = placement


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch227_98163407_cadence as prior

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-99563895-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == prior.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    _, state, _, _, _, profile_sha, preflight_sha, _ = WINDOWS[VERSION]
    assert release["profile"] == sealed(BASE / state / "profile.json", profile_sha)
    assert release["preflight"] == sealed(BASE / state / "preflight.json", preflight_sha)
    assert release["launcher230"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch230-following-99556007-terminal-chain.sh")
    shadow = bound(release["qualification"])
    assert shadow["schema"] == "foundation-epoch230-99563895-fleet-shadow-v1"
    assert shadow["same_cutoff_equivalent"] and shadow["admission_issued"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector", "build"):
        assert release[name] == shadow[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "successors230296.install_meter(diagnostic296_meter)\n"
    status = "successors230296.install_status(focused_foundation_status, diagnostic296_meter)\n"
    anchor = '        cohort += "-22798163407-" + next_227_window["sha256"]\n'
    native = 'str(T / "epoch227_98163407_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch230_99563895_cadence as next230Hourly\n"
         "next230Hourly.install_meter(diagnostic296_meter)\n"),
        (status, status + "next230Hourly.install_status(focused_foundation_status, diagnostic296_meter)\n"),
        (anchor, anchor + """    next230_hourly = next230Hourly.checked_release()
    assert publication_handoff.checked_image(next230_hourly["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next230_hourly["fleet"]))
    if diagnostic296_meter.registration(next230Hourly.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, next230Hourly.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-23099563895"
"""),
        (native, 'str(T / "epoch230_99563895_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
    if sys.argv[1:] == ["run"]:
        import epoch230_99556007_closed_status as closed230
        import seven_status

        closed230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
