"""Register both private Foundation successors under the existing cadence."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch296-codec-window-128109410-v1.py"
PREVIOUS_SHA = "ead12a4c3a8240b752f3553a7fe0499299e6322669c7016537918f0ace308ae3"
CYCLE = CONTROL / "cycle-epoch231-296-adjacent-v1.py"
RELEASE = BASE / "horizon231-296-adjacent-fleet-v1/acceptance.json"
ROUTES = {
    "adjacent-99849803-v1": (
        231, "horizon231-adjacent-99849803-runtime-v1", "epoch231-private-hourly-checkpoint",
        "horizon-qualify-checkpoint-continuation-231-99849803-v1.service",
        "checkpoint-continuation-231-99849803-v1",
        "8ead144b3edd311f189427427b69c781c6b977d7bbd1ac7b292787d430738327",
        "ac1b4674c9ec9c69d57fa7457a2dcd4ca1a74d8b25ace2b0e52519d5448e31e7",
        "foundation-epoch231-hourly-guard-release-fit-v1",
    ),
    "codec-window-128115710-v1": (
        296, "horizon296-codec-window-128115710-v1", "epoch296-private-codec-window-qualification",
        "horizon-qualify-296-codec-window-128115710-v1.service",
        "qualification-296-codec-window-128115710-v1",
        "7801d15ae68faf5fb15ec4b2d12e352f19e0ece972a5c5996cbfd405ecb6913b",
        "ab035917edcd8e4e11fde1d7ebca3e87cd15f211dd87e0bea5b44d20f74a333a",
        "foundation-epoch296-codec-window-guard-release-fit-v1",
    ),
}


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    for version, (epoch, state, kind, *_) in ROUTES.items():
        assert version not in meter.FOCUSED and version not in meter.ATTEMPTS
        meter.FOCUSED[version] = (epoch, state, kind)
        meter.ATTEMPTS += (version,)

    def attempt_paths(version):
        if version not in ROUTES:
            return original_paths(version)
        _, state, _, unit, root, *_ = ROUTES[version]
        return unit, BASE / state, Path("/home/ubuntu/.jetstreamer-private") / root

    def registration(version):
        row = original_registration(version)
        if version not in ROUTES or row is None:
            return row
        _, state, _, unit, _, profile_sha, preflight_sha, release_schema = ROUTES[version]
        _, launch = row
        profile = meter.sealed(BASE / state / "profile.json")
        preflight = meter.sealed(BASE / state / "preflight.json")
        assert profile["sha256"] == profile_sha and preflight["sha256"] == preflight_sha
        assert launch["unit"] == unit and launch["profile"] == profile
        admission = meter.bound(launch["admission"])
        assert admission["preflight"] == preflight and admission["profile"] == profile
        release = meter.bound(launch["guard_release_fit"])
        assert release["schema"] == release_schema and release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch296_codec_window_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-231-296-adjacent-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["launcher296"] == sealed(RELEASE.parent / "launch296.py")
    assert release["collector296"] == sealed(RELEASE.parent / "epoch296_feature_terminal.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-231-296-adjacent-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    for version, (_, state, _, _, _, profile_sha, preflight_sha, _) in ROUTES.items():
        assert release["profiles"][version] == sealed(BASE / state / "profile.json", profile_sha)
        assert release["preflights"][version] == sealed(BASE / state / "preflight.json", preflight_sha)
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "codec296.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-296codec128109410"\n'
    native = 'str(T / "epoch296_codec_window_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch231_296_adjacent_cadence as adjacent231296\n"
         "adjacent231296.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + '''    adjacent_release = adjacent231296.checked_release()
    assert publication_handoff.checked_image(adjacent_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(adjacent_release["fleet"]))
    for adjacent_version in adjacent231296.ROUTES:
        if diagnostic296_meter.registration(adjacent_version) is not None:
            diagnostic296_meter.register_attempt(plan, adjacent_version, ordinary_replay=False, include_focused=True)
    cohort += "-231296-adjacent"
'''),
        (native, 'str(T / "epoch231_296_adjacent_cadence.py"),\n           "--run-native-binding"'),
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
    prior = CONTROL / "epoch296_codec_window_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
