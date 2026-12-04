"""Enroll the qualified Foundation 230 and 296 successors in one observer generation."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch227-98155903-v1.py"
PREVIOUS_SHA = "580fce94437a4e7233c57e179f67d6bf0bdca04b556ef818ecfc6202d4062ba7"
CYCLE = CONTROL / "cycle-epoch230-296-successor-v1.py"
RELEASE = BASE / "horizon230-296-successor-fleet-v1/acceptance.json"

WINDOWS = {
    "following-99547701-v1": (
        230, "horizon230-following-99547701-runtime-v1", "epoch230-private-following-99547701-window",
        "horizon-qualify-230-following-99547701-v1.service", "qualification-230-following-99547701-v1",
        "5dc2f2943b126055a20552238c7c436d82521cef089a218eb662759068a16ad2",
        "db8fd6d1531e829ab7d64d3d0497d9873d4c568c324b140d34e2ec5e026f9e31",
        "foundation-epoch230-following-guard-release-fit-v1",
    ),
    "codec-window-128179866-v1": (
        296, "horizon296-codec-window-128179866-v1", "epoch296-private-codec-window-qualification",
        "horizon-qualify-296-codec-window-128179866-v1.service", "qualification-296-codec-window-128179866-v1",
        "b443ff65a46acc8b923e5d3bf9dba791546d758669edee31e048db0825f1bc8e",
        "1ed986bef8cb31458540b59394a7dbf850245d3a33d3c84d5f7ba5d4bdb614c3",
        "foundation-epoch296-codec-window-guard-release-fit-v1",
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
    version = "following-99547701-v1"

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
        assert 99_547_701 < last <= 99_556_007
        profile = status.bound(launch["profile"])
        closed = status.bound(profile["prior_terminal"])
        verified = status.bound(profile["prior_playback"])
        assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
        assert verified["schema"] == "foundation-epoch230-99547701-full-poh-v1"
        assert verified["native_terminal"] == closed["native_terminal"]
        assert (verified["last_slot"], verified["positions"], verified["poh_blocks"]) == (99_547_701, 7540, 7000)
        archive = Path(next(arg.split("=", 1)[1] for arg in profile["argv"] if arg.startswith("--horizon-output=")))
        assert archive.is_relative_to(root / "work/output")
        first_epoch_slot, last_epoch_slot = 99_437_434, 99_791_404
        retained = verified["last_slot"] - first_epoch_slot + 1
        measured = work["slots_per_second"]
        assert math.isfinite(measured) and measured > 0
        allowance = 12 * 3600
        model = dict(remaining_slot_range=[first_epoch_slot, last_epoch_slot], window_slots_executed=last - 99_547_701,
                     completed_window_positions=retained, window_positions_credited=0, replay_slots_per_sec=measured,
                     repair_and_turnover_seconds=allowance, delivery_seconds=status.DELIVERY_SECONDS)
        seconds = math.ceil((last_epoch_slot - first_epoch_slot + 1 - retained) / measured)
        return (owner, None, "replay", archive, seconds + allowance + status.DELIVERY_SECONDS,
                [registration, profile["prior_terminal"], profile["prior_playback"]], model)

    status.placement = placement


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch227_98155903_cadence as previous
    import epoch230_99547701_closed_status as close_status

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-296-successor-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["close_status"] == sealed(Path(close_status.__file__))
    for epoch, state, _, _, _, profile_sha, preflight_sha, _ in WINDOWS.values():
        assert release[f"profile{epoch}"] == sealed(BASE / state / "profile.json", profile_sha)
        assert release[f"preflight{epoch}"] == sealed(BASE / state / "preflight.json", preflight_sha)
    assert release["profile"] == release["profile230"] and release["preflight"] == release["preflight230"]
    assert release["launcher230"] == release["launcher296"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch230-following-99547701-terminal-chain.sh")
    assert release["collector296"] == sealed(BASE / WINDOWS["codec-window-128179866-v1"][1] / "terminal-collector-v1.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch230-296-successor-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    opening = "disjoint227Window.install_route(following227)\n"
    native = 'str(T / "epoch227_98155903_cadence.py"),\n           "--run-native-binding"'
    # Insert after the previous fleet binding regardless of whether epoch 227 has registered.
    anchor = '        cohort += "-22798155903-" + disjoint_227["sha256"]\n'
    assert source.count(anchor) == 1
    for before, after in (
        (opening, opening + "import epoch230_296_successor_cadence as successors230296\n"
         "successors230296.install_meter(diagnostic296_meter)\n"
         "successors230296.install_status(focused_foundation_status, diagnostic296_meter)\n"
         "import seven_status\n"
         "import epoch230_99547701_closed_status as closed230FollowingWindow\n"
         "closed230FollowingWindow.install(seven_status)\n"),
        (anchor, anchor + """    successor_windows_release = successors230296.checked_release()
    assert publication_handoff.checked_image(successor_windows_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(successor_windows_release["fleet"]))
    for version in successors230296.WINDOWS:
        if diagnostic296_meter.registration(version) is not None:
            diagnostic296_meter.register_attempt(plan, version, ordinary_replay=False, include_focused=True)
    cohort += "-23099556007-296128179866"
"""),
        (native, 'str(T / "epoch230_296_successor_cadence.py"),\n           "--run-native-binding"'),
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
    prior = CONTROL / "epoch227_98155903_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
