"""Register the epoch 231 checkpoint through slot 99881173 on Foundation."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch230-99563895-v1.py"
PREVIOUS_SHA = "dfa438418ba5713e220038a6e05228d46ecd885e23b9e402d4101c767c253718"
CYCLE = CONTROL / "cycle-epoch231-99881173-v1.py"
RELEASE = BASE / "horizon231-99881173-fleet-v1/acceptance.json"
VERSION = "adjacent-99881173-v1"
STATE = BASE / "horizon231-adjacent-99881173-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99881173-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99881173-v1")
KIND = "epoch231-private-hourly-checkpoint"
PROFILE_SHA = "b9598953155a979dde26df1037b7ae9109392d4aa7fce72c6a3dd009a500fb19"
PREFLIGHT_SHA = "afeaf4a86d4ffc3fdcc0ac2883da61ad4dfacf8dfa8ac507259d578b08a91a89"


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (231, STATE.name, KIND)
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
        assert release["schema"] == "foundation-epoch231-hourly-guard-release-fit-v1"
        assert release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch230_99563895_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99881173-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher231"] == sealed(RELEASE.parent / "epoch231_99811168_launch.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch231-99881173-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "next230Hourly.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-23099563895"\n'
    native = 'str(T / "epoch230_99563895_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch231_99881173_cadence as next231Adjacent\n"
         "next231Adjacent.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_231_adjacent_window = next231Adjacent.checked_release()
    assert publication_handoff.checked_image(next_231_adjacent_window["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_231_adjacent_window["fleet"]))
    if diagnostic296_meter.registration(next231Adjacent.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, next231Adjacent.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-231adjacent99881173"
"""),
        (native, 'str(T / "epoch231_99881173_cadence.py"),\n           "--run-native-binding"'),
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
        prior = CONTROL / "epoch230_99563895_cadence.py"
        sys.argv[0] = str(prior)
        runpy.run_path(str(prior), run_name="__main__")
