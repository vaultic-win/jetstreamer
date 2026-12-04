"""Enroll the private epoch 229 repair without changing the observation schedule."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch296-128122396-v1.py"
PREVIOUS_SHA = "7479a688d472885c015f7176df49b6c67c6a8acd4d7a60c8f6da321197848083"
CYCLE = CONTROL / "cycle-epoch229-98975264-v1.py"
RELEASE = BASE / "horizon229-98975264-repair-fleet-v1/acceptance.json"
SCOPE = BASE / "horizon229-98975264-repair-scope-v1/scope-v2.json"
SCOPE_SHA = "2de683cf82b6e040dd32a747f5fb49359318642a9d3339373ab830ccd408381b"
STATE = BASE / "horizon229-98975264-repair-production-v1"
REGISTRATION = "epoch229_98975264_registration.py"
LAUNCHER = "epoch229_98975264_launch.py"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch296_128122396_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch229-98975264-repair-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["registration"] == sealed(CONTROL / REGISTRATION)
    assert release["launcher"] == sealed(RELEASE.parent / LAUNCHER)
    assert release["scope"] == sealed(SCOPE, SCOPE_SHA)
    assert release["profile"] == sealed(STATE / "profile.json")
    assert bound(release["profile"])["source"] == release["scope"]
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch229-98975264-repair-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    imports = "import epoch229_98972164_registration as checkpoint229_98972164\n"
    config = "cfg['diagnostic_replays'] += checkpoint229_98972164.configuration()\n"
    fleet = '    cohort += "-296codec128122396"\n'
    owns = "and not checkpoint229_98972164.owns(r)"
    closed = "            checkpoint229_before = checkpoint229_98972164.closed_reference()\n"
    retry = "                    or (checkpoint229_before is None and checkpoint229_98972164.await_closed_reference())\n"
    native = 'str(T / "epoch296_128122396_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (imports, imports + "import epoch229_98975264_registration as checkpoint229_98975264\n"
         "import epoch229_98975264_cadence as checkpoint229_next\n"),
        (config, config + "cfg['diagnostic_replays'] += checkpoint229_98975264.configuration()\n"),
        (fleet, fleet + '''    checkpoint229_release = checkpoint229_next.checked_release()
    assert publication_handoff.checked_image(checkpoint229_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(checkpoint229_release["fleet"]))
    new_retry_closed = checkpoint229_98975264.register(plan)
    new_retry_launch, _ = checkpoint229_98975264.registration()
    if new_retry_launch is not None:
        cohort += "-22998975264-" + (new_retry_closed or new_retry_launch)["sha256"]
    cohort += "-22998975264-repair"
'''),
        (owns, owns + " and not checkpoint229_98975264.owns(r)"),
        (closed, closed + "            checkpoint229_next_before = checkpoint229_98975264.closed_reference()\n"),
        (retry, retry + "                    or (checkpoint229_next_before is None and checkpoint229_98975264.await_closed_reference())\n"),
        (native, 'str(T / "epoch229_98975264_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
    prior = CONTROL / "epoch296_128122396_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
