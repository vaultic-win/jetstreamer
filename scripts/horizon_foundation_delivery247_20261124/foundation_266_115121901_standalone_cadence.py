"""Enroll the guarded standalone epoch 266 interval in the Foundation observation."""
from pathlib import Path
import sys

import foundation_230_99641735_stock_cadence as previous

BASE, CONTROL = previous.BASE, previous.CONTROL
RELEASE = BASE / "horizon266-115121901-standalone-roster-release-v1/acceptance.json"
STATE = BASE / "horizon266-115121901-standalone-disk-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-266-115121901-standalone-v1")
UNIT = "horizon-qualify-266-115121901-standalone-disk-v1.service"
VERSION = "115121901-standalone-disk-v1"
KIND = "epoch266-private-115121901-standalone-disk-window"
SCHEMA = "foundation-epoch266-115121901-standalone-roster-release-v1"


def cycle_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA
    for key in ("roster", "fleet", "cycle"):
        assert release[key] == sealed(Path(release[key]["path"])), key
    return release


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = cycle_release()
    assert release["previous_release"]["sha256"] == sealed(previous.RELEASE)["sha256"]
    assert bound(release["previous_release"]) == prior
    assert release["previous_binding"] == prior["cadence_entry"]
    assert release["previous_roster"] == prior["roster"] and release["previous_fleet"] == prior["fleet"]
    assert release["cadence_entry"] == release["binding"] == sealed(Path(__file__))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for key in ("scope", "profile", "launcher", "collector", "preflight", "file_cache",
                "status_adoption", "successor264_114086812", "boundary212_91635541_owner_build", "stock230_99641735"):
        assert release[key] == prior[key], key
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    for key in ("roster", "fleet", "previous_release", "build_drain"):
        assert proof[key] == release[key], key
    scope = release["standalone266_115121901"]
    for key in ("profile", "preflight", "collector", "launcher"):
        assert scope[key] == sealed(Path(scope[key]["path"])), key
    for key in ("profile", "preflight", "collector"):
        assert scope[key] == proof[key], key
    return release


def install_meter(meter):
    if not (STATE / "cadence-registration.json").is_file() or VERSION in meter.ATTEMPTS:
        return
    assert VERSION not in meter.FOCUSED
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    meter.FOCUSED[VERSION] = (266, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

    def registration(version):
        observed = original_registration(version)
        if version != VERSION or observed is None:
            return observed
        reference, row = observed
        assert row["profile"] == meter.sealed(STATE / "profile.json")
        admitted = meter.bound(row["admission"])
        assert admitted["preflight"] == meter.sealed(STATE / "preflight.json")
        release = meter.bound(row["guard_release_fit"])
        assert release["schema"] == "foundation-epoch266-115121901-disk-guard-release-fit-v1"
        assert release["invocation_id"] == row["invocation_id"]
        assert release["roster"] == admitted["roster"] and release["guard_plan"] == row["guard_plan"]
        assert release["publication_authorized"] is False
        startup = meter.bound(release["startup_release"])
        assert startup["disk_layout"]["filesystem"] == "ext4"
        assert startup["producer"]["producer_invocation_id"] == row["invocation_id"]
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == reference and watcher["publication_authorized"] is False
        return observed

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def render_cycle(source):
    endpoint = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()"
    anchor = '        cohort += "-epoch230-99641735-stock-disk"\n' + endpoint
    assert source.count(anchor) == 1
    source = source.replace(anchor, anchor.removesuffix(endpoint) + """    import foundation_266_115121901_standalone_cadence as standalone266
    next266 = standalone266.cycle_release()
    assert publication_handoff.checked_image(next266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))
    if standalone266.VERSION in diagnostic296_meter.ATTEMPTS:
        diagnostic296_meter.register_attempt(plan, standalone266.VERSION, ordinary_replay=False, include_focused=True)
        cohort += "-epoch266-115121901-standalone-disk"
""" + endpoint)
    assert source.count(str(previous.CONTROL / "foundation_230_99641735_stock_cadence.py")) == 1
    return source.replace(str(previous.CONTROL / "foundation_230_99641735_stock_cadence.py"),
                          str(CONTROL / "foundation_266_115121901_standalone_cadence.py"))


def main():
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    if sys.argv[1:2] == ["--render-cycle"]:
        assert len(sys.argv) == 4
        rendered = render_cycle(Path(sys.argv[2]).read_text())
        compile(rendered, sys.argv[3], "exec")
        Path(sys.argv[3]).write_text(rendered)
        return
    accepted = checked_release()
    import diagnostic296_meter
    install_meter(diagnostic296_meter)
    original = previous.checked_release
    try:
        previous.checked_release = lambda: accepted
        previous.main()
    finally:
        previous.checked_release = original


if __name__ == "__main__":
    main()
