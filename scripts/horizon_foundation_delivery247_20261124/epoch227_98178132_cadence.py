"""Enroll the retained private epoch 227 interval through slot 98,178,132."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch230-99571829-v1.py"
PREVIOUS_SHA = "263ffe3cb9c6d80243983a995c7c9ef2e8f9a915ee128e06788d38e630a6b406"
PREVIOUS_BINDING = CONTROL / "epoch230_99571829_cadence.py"
CYCLE = CONTROL / "cycle-epoch227-98178132-v1.py"
RELEASE = BASE / "horizon227-98178132-fleet-v1/acceptance.json"
PROFILE = BASE / "horizon227-checkpoint-98178132-production-v1/profile.json"
END = 98_178_132
FIRST = 98_155_904
UNIT = f"horizon-qualify-227-v1625-checkpoint-{END}-v1.service"
STATE = PROFILE.parent
ROOT = f"/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{END}-v1"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch230_99571829_cadence as prior

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch227-98178132-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    prior_release = prior.checked_release()
    assert release["previous_fleet"] == prior_release["fleet"]
    assert release["previous_binding"] == prior_release["binding"] == sealed(PREVIOUS_BINDING)
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(PROFILE)
    shadow = bound(release["qualification"])
    assert shadow["same_cutoff_equivalent"] and shadow["admission_issued"] is False
    for name in ("previous_fleet", "fleet", "roster", "build"):
        assert release[name] == shadow[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def install_route(following):
    prior = following.route

    def route(end):
        return (STATE, UNIT, ROOT) if end == END else prior(end)

    following.route = route


def owns(row, fleet):
    if row.get("producer", {}).get("Id") != UNIT:
        return False
    assert row["epoch"] == 227 and row["phase"] == "diagnostic-qualification"
    assert row["bounds"] == [FIRST, END] and row["ordinary_replay_claim"] is False
    assert row["producer"] == fleet["unit_census"][UNIT]
    claim, = (item for item in fleet["diagnostics"] if item["unit"]["Id"] == UNIT)
    assert claim["live"] and claim["launch_invocation_id"] == row["producer"]["InvocationID"]
    assert claim["launch_receipt_sha256"] == row["launch_receipt_sha256"]
    return True


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    opening = "retained227.install_route(following227)\n"
    config = "cfg['diagnostic_replays'] += following227.configuration(retained227.END)\n"
    anchor = '    cohort += "-230retained99571829"\n'
    before_close = "            retained_227_before = following227.closed_reference(retained227.END)\n"
    await_close = "                    or (retained_227_before is None and following227.await_closed_reference(retained227.END))\n"
    native = 'str(T / "epoch230_99571829_cadence.py"),\n           "--run-native-binding"'
    route = """    retained227_98178132_release = retained227_98178132.checked_release()
    assert publication_handoff.checked_image(retained227_98178132_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained227_98178132_release["fleet"]))
    retained_227_98178132_window = following227.register(plan, retained227_98178132.END)
    if retained_227_98178132_window is not None:
        if retained_227_98178132_window == following227.closed_reference(retained227_98178132.END):
            if bound(retained_227_98178132_window)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Independently verify the private interval through slot 98,178,132 and compare the retained overlap."
        cohort += "-22798178132-" + retained_227_98178132_window["sha256"]
"""
    for before, after in (
        (opening, opening + "import epoch227_98178132_cadence as retained227_98178132\n"
         "retained227_98178132.install_route(following227)\n"),
        (config, config + "cfg['diagnostic_replays'] += following227.configuration(retained227_98178132.END)\n"),
        (anchor, anchor + route),
        ("or retained227.owns(r, f)]", "or retained227.owns(r, f) or retained227_98178132.owns(r, f)]"),
        (before_close, before_close + "            retained_227_98178132_before = following227.closed_reference(retained227_98178132.END)\n"),
        (await_close, await_close + "                    or (retained_227_98178132_before is None and following227.await_closed_reference(retained227_98178132.END))\n"),
        (native, 'str(T / "epoch227_98178132_cadence.py"),\n           "--run-native-binding"'),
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
        import epoch227_following_cadence_v1 as following

        install_route(following)
        previous_owns = following.owns
        following.owns = lambda row, fleet, end=following.NEXT: (
            owns(row, fleet) if end == END else previous_owns(row, fleet, end) or owns(row, fleet)
        )
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
