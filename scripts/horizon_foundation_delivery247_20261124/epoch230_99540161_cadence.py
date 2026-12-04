"""Register the guarded epoch 230 checkpoint through slot 99,540,161."""
from hashlib import sha256
from pathlib import Path
import math
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch296-128143444-v1.py"
PREVIOUS_SHA = "657c4bfc4036e7d0e413e87c7560f53e68f2de84e4c82aa14ac258deaa724d30"
CYCLE = CONTROL / "cycle-epoch230-99540161-v1.py"
RELEASE = BASE / "horizon230-99540161-fleet-v1/acceptance.json"
VERSION = "following-99532078-v1"
STATE = BASE / "horizon230-following-99532078-runtime-v1"
UNIT = "horizon-qualify-230-following-99532078-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-following-99532078-v1")
KIND = "epoch230-private-following-99532078-window"
PROFILE_SHA = "10e4f6c3aba2b939dbf4f14d7f2ceae27f66b459c20a3355c7f2fdca9f83f638"
PREFLIGHT_SHA = "be697f6b1ff0850a750f55aa64f39348c9dbd43693c5cd802acc25ebf3e0b2ce"


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (230, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

    def registration(version):
        row = original_registration(version)
        if version != VERSION or row is None:
            return row
        _, launch = row
        profile = meter.sealed(STATE / "profile.json")
        preflight = meter.sealed(STATE / "preflight.json")
        assert profile["sha256"] == PROFILE_SHA and preflight["sha256"] == PREFLIGHT_SHA
        assert launch["unit"] == UNIT and launch["profile"] == profile
        admission = meter.bound(launch["admission"])
        assert admission["preflight"] == preflight and admission["profile"] == profile
        release = meter.bound(launch["guard_release_fit"])
        assert release["schema"] == "foundation-epoch230-following-guard-release-fit-v1"
        assert release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def install_status(status, meter):
    previous_placement = status.placement

    def placement(epoch, sample):
        active = [row for row in sample["diagnostic_replays"] if row["producer_unit"] == UNIT]
        if epoch != 230 or not active:
            return previous_placement(epoch, sample)
        row, = active
        registration, launch = meter.registration(VERSION)
        owner = status.props(UNIT, status.FIELDS)
        if (owner["ActiveState"], owner["SubState"]) != ("active", "running"):
            return None
        assert owner["InvocationID"] == launch["invocation_id"]
        assert int(owner["MainPID"]) == launch["main_pid"] and owner["NRestarts"] == "0"
        assert row["status"] == "observed" and row["expected_producer_invocation_id"] == launch["invocation_id"]
        observation = row["observation"]
        assert observation["invocation_binding_stable"] and observation["scratch_path"] == str(ROOT)
        work = observation["useful_work"]
        if not work["sufficient_for_rates"]:
            return None
        assert work["journal_invocation_id"] == launch["invocation_id"]
        last = work["last"]["slot"]
        assert 99_532_078 < last <= 99_540_161
        profile = status.bound(launch["profile"])
        closed = status.bound(profile["prior_terminal"])
        previous = status.bound(profile["prior_playback"])
        assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
        assert previous["all_positions_read"] and previous["full_poh_verified"]
        assert previous["native_terminal"] == closed["native_terminal"]
        assert previous["last_slot"] == 99_532_078 and previous["slots"] == 7742
        archive = Path(next(arg.split("=", 1)[1] for arg in profile["argv"] if arg.startswith("--horizon-output=")))
        assert archive.is_relative_to(ROOT / "work/output")
        first_epoch_slot, last_epoch_slot = 99_437_434, 99_791_404
        retained = 94_645
        measured = work["slots_per_second"]
        assert math.isfinite(measured) and measured > 0
        allowance = 12 * 3600
        seconds = math.ceil((last_epoch_slot - first_epoch_slot + 1 - retained) / measured)
        model = dict(remaining_slot_range=[first_epoch_slot, last_epoch_slot],
                     window_slots_executed=last - 99_532_078, completed_window_positions=retained,
                     window_positions_credited=0, replay_slots_per_sec=measured,
                     repair_and_turnover_seconds=allowance, delivery_seconds=status.DELIVERY_SECONDS)
        return (owner, None, "replay", archive, seconds + allowance + status.DELIVERY_SECONDS,
                [registration, profile["prior_terminal"], profile["prior_playback"]], model)

    status.placement = placement


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch296_128143444_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-99540161-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher230"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch230-following-99532078-terminal-chain.sh")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch230-99540161-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "next296Window.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-296codec128143444"\n'
    native = 'str(T / "epoch296_128143444_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch230_99540161_cadence as next230Window\n"
         "next230Window.install_meter(diagnostic296_meter)\n"
         "next230Window.install_status(focused_foundation_status, diagnostic296_meter)\n"),
        (anchor, anchor + """    next_230_release = next230Window.checked_release()
    assert publication_handoff.checked_image(next_230_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_230_release["fleet"]))
    if diagnostic296_meter.registration(next230Window.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, next230Window.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-230following99540161"
"""),
        (native, 'str(T / "epoch230_99540161_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import diagnostic296_meter

    checked_release()
    install_meter(diagnostic296_meter)
    prior = CONTROL / "epoch296_128143444_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
