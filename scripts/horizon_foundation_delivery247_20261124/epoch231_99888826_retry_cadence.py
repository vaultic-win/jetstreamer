"""Enroll the retained epoch 231 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch224-96804790-v1.py"
PREVIOUS_CYCLE_SHA = "68a4d908d88ce29debca549da23532c26bcb50628bacb31afa8b941ba57efe4a"
PREVIOUS_BINDING = CONTROL / "epoch224_96804790_cadence.py"
PREVIOUS_BINDING_SHA = "7d87e594ed80ffb1cb7d1794d5bbe32249f8dd68e5d96399d723e618a9bef6d5"
CYCLE = CONTROL / "cycle-epoch231-99888826-retry-v2.py"
RELEASE = BASE / "horizon231-99888826-retained-retry-fleet-v2/acceptance.json"
VERSION = "retained-retry-99888826-v2"
STATE = BASE / "horizon231-99888826-retained-retry-runtime-v2"
UNIT = "horizon-qualify-checkpoint-continuation-231-99888826-retained-retry-v2.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99888826-retained-retry-v2")
KIND = "epoch231-private-hourly-checkpoint"
PROFILE_SHA = "7b01117f9e7cf983a30684bfc7702c835ab79d32b73cb48660e4bcb5516b7a38"
PREFLIGHT_SHA = "d94502dde2a914f49328fccb63f8fcdb137551f482ef604f4bb2d38cedacba07"
PRESTART_SHA = "bf366a0f7beb02576f20771691c43978c3420a6ff6defd78fd8abd933b65b1f4"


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
        guarded = meter.bound(launch["guard_release_fit"])
        assert guarded["schema"] == "foundation-epoch231-hourly-guard-release-fit-v1"
        assert guarded["invocation_id"] == launch["invocation_id"]
        assert guarded["roster"] == admission["roster"] and guarded["guard_plan"] == launch["guard_plan"]
        assert guarded["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch224_96804790_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99888826-retained-retry-fleet-release-v2"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch231_99811168_launch.py")
    assert release["prestart"] == sealed(STATE / "adjacent-prestart-qualification.json", PRESTART_SHA)
    assert release["failed_terminal"] == sealed(
        BASE / "horizon231-99888826-retained-runtime-v1/terminal.json",
        "57add3f00323953d0d0a79cb4665e4ca5277a6fc70f34cc28fa14c686c5fdd7b",
    )
    check = bound(release["terminal_qualification"])
    assert check["binary"] == release["collector"] and check["tests_passed"] == release["terminal_tests"]
    assert check["absent_launch_refused"] and check["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch231-99888826-retained-retry-fleet-shadow-v2"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "retained224_96804790.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-224hourly96804790"\n'
    native = 'str(T / "epoch224_96804790_cadence.py"),\n           "--run-native-binding"'
    inject = '''    retained_231_release = retry231_99888826.checked_release()
    assert publication_handoff.checked_image(retained_231_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_231_release["fleet"]))
    if diagnostic296_meter.registration(retry231_99888826.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retry231_99888826.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-231retained99888826retry"
'''
    for before, after in (
        (meter, meter + "import epoch231_99888826_retry_cadence as retry231_99888826\n"
         "retry231_99888826.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        (native, 'str(T / "epoch231_99888826_retry_cadence.py"),\n           "--run-native-binding"'),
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
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status

        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
