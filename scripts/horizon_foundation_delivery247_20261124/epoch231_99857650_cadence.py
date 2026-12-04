"""Register the epoch 231 checkpoint through slot 99857650 on Foundation."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch296-128129775-v1.py"
PREVIOUS_SHA = "731fb4b4d585598061f2aa5f0c8aac5f89a23f2b430e909bbaa2a12820129b61"
CYCLE = CONTROL / "cycle-epoch231-99857650-v1.py"
RELEASE = BASE / "horizon231-99857650-fleet-v1/acceptance.json"
VERSION = "adjacent-99857650-v1"
STATE = BASE / "horizon231-adjacent-99857650-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99857650-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99857650-v1")
KIND = "epoch231-private-hourly-checkpoint"
PROFILE_SHA = "4a62dcd013d04c51e32c9d508a892d89469a5b32b3555215491626401f7fd7a1"
PREFLIGHT_SHA = "207b2ea3b2f31c616e3950c0d0367bdca0ab7f7560d3921c304ebb67bc6a5e63"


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
    import epoch296_128129775_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99857650-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher231"] == sealed(RELEASE.parent / "epoch231_99811168_launch.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch231-99857650-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "codec296Following.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-296codec128129775"\n'
    native = 'str(T / "epoch296_128129775_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch231_99857650_cadence as next231Adjacent\n"
         "next231Adjacent.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_231_release = next231Adjacent.checked_release()
    assert publication_handoff.checked_image(next_231_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_231_release["fleet"]))
    if diagnostic296_meter.registration(next231Adjacent.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, next231Adjacent.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-231adjacent99857650"
"""),
        (native, 'str(T / "epoch231_99857650_cadence.py"),\n           "--run-native-binding"'),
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
    prior = CONTROL / "epoch296_128129775_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
