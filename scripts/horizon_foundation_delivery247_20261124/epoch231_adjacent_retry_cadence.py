"""Register the separate epoch 231 retry on the installed Foundation cadence."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-296-adjacent-v1.py"
PREVIOUS_SHA = "a5206d9f69e2af9a0fc9ac38f977e2d87b90f17ae7050e997747351a83f63651"
CYCLE = CONTROL / "cycle-epoch231-adjacent-retry-v1.py"
RELEASE = BASE / "horizon231-adjacent-retry-fleet-v1/acceptance.json"
VERSION = "adjacent-99849803-v2"
STATE = BASE / "horizon231-adjacent-99849803-runtime-v2"
UNIT = "horizon-qualify-checkpoint-continuation-231-99849803-v2.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99849803-v2")
KIND = "epoch231-private-hourly-checkpoint"
PROFILE_SHA = "53f4e4fde6e34981c4f969ec144918c427992f6dd30ce98bff9c023d906ef0ba"
PREFLIGHT_SHA = "45a7a928aab174d242296685447a049ae5ae56c97ad154760d42008edb24f5e1"


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (231, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        if version == VERSION:
            return UNIT, STATE, ROOT
        return original_paths(version)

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
    import epoch231_296_adjacent_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-adjacent-retry-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch231-adjacent-retry-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "adjacent231296.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-231296-adjacent"\n'
    native = 'str(T / "epoch231_296_adjacent_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch231_adjacent_retry_cadence as retry231Adjacent\n"
         "retry231Adjacent.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    retry231_release = retry231Adjacent.checked_release()
    assert publication_handoff.checked_image(retry231_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retry231_release["fleet"]))
    if diagnostic296_meter.registration(retry231Adjacent.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retry231Adjacent.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-231-adjacent-retry"
"""),
        (native, 'str(T / "epoch231_adjacent_retry_cadence.py"),\n           "--run-native-binding"'),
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
    prior = CONTROL / "epoch231_296_adjacent_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
