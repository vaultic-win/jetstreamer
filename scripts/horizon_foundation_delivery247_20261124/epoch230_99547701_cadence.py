"""Register the guarded epoch 230 checkpoint through slot 99,547,701."""
from hashlib import sha256
from pathlib import Path
import math
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch227-98148166-v1.py"
PREVIOUS_SHA = "72fa708d26ba1894394658718b997b5b32aeb765cb25b3ac95bb1c63afd4f22b"
CYCLE = CONTROL / "cycle-epoch230-99547701-v1.py"
RELEASE = BASE / "horizon230-99547701-fleet-v1/acceptance.json"
VERSION = "following-99540161-v1"
STATE = BASE / "horizon230-following-99540161-runtime-v1"
UNIT = "horizon-qualify-230-following-99540161-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-following-99540161-v1")
KIND = "epoch230-private-following-99540161-window"
PROFILE_SHA = "a9e9804de6d5b9a2b6259d168e3c16a375caad97d75c2e6ed0e36120179756e5"
PREFLIGHT_SHA = "eea7d0a0c167f5533dcd6472d4c1932c2afa73897a02620d7f434e9124bec159"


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
        assert 99_540_161 < last <= 99_547_701
        profile = status.bound(launch["profile"])
        closed = status.bound(profile["prior_terminal"])
        previous = status.bound(profile["prior_playback"])
        assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
        assert previous["schema"] == "foundation-epoch230-99540161-full-poh-v1" and previous["poh_blocks"] == 7_600
        assert previous["native_terminal"] == closed["native_terminal"]
        assert previous["last_slot"] == 99_540_161 and previous["positions"] == 8083
        archive = Path(next(arg.split("=", 1)[1] for arg in profile["argv"] if arg.startswith("--horizon-output=")))
        assert archive.is_relative_to(ROOT / "work/output")
        first_epoch_slot, last_epoch_slot = 99_437_434, 99_791_404
        retained = 102_728
        measured = work["slots_per_second"]
        assert math.isfinite(measured) and measured > 0
        allowance = 12 * 3600
        seconds = math.ceil((last_epoch_slot - first_epoch_slot + 1 - retained) / measured)
        model = dict(remaining_slot_range=[first_epoch_slot, last_epoch_slot],
                     window_slots_executed=last - 99_540_161, completed_window_positions=retained,
                     window_positions_credited=0, replay_slots_per_sec=measured,
                     repair_and_turnover_seconds=allowance, delivery_seconds=status.DELIVERY_SECONDS)
        return (owner, None, "replay", archive, seconds + allowance + status.DELIVERY_SECONDS,
                [registration, profile["prior_terminal"], profile["prior_playback"]], model)

    status.placement = placement


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_98148166_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-99547701-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher230"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch230-following-99540161-terminal-chain.sh")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch230-99547701-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "adjacent227Window.install_route(following227)\n"
    anchor = '        cohort += "-22798148166-" + adjacent_227["sha256"]\n'
    native = 'str(T / "epoch227_98148166_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch230_99547701_cadence as following230Window\n"
         "following230Window.install_meter(diagnostic296_meter)\n"
         "following230Window.install_status(focused_foundation_status, diagnostic296_meter)\n"
         "import epoch230_99540161_closed_status as closed230Window\n"
         "import seven_status\n"
         "closed230Window.install(seven_status)\n"),
        (anchor, anchor + """    next_230_release = following230Window.checked_release()
    assert publication_handoff.checked_image(next_230_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_230_release["fleet"]))
    if diagnostic296_meter.registration(following230Window.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, following230Window.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-230following99547701"
"""),
        (native, 'str(T / "epoch230_99547701_cadence.py"),\n           "--run-native-binding"'),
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
    prior = CONTROL / "epoch227_98148166_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
