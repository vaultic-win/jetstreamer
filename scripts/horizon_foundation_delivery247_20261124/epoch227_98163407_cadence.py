"""Enroll the private epoch 227 interval through slot 98,163,407."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch266-115069270-v2.py"
PREVIOUS_SHA = "401d6417ed2221da0fa5975f35e82dc22c5ff0bd0b36876df93fa11a917c965d"
PREVIOUS_BINDING = CONTROL / "epoch266_115069270_cadence.py"
CYCLE = CONTROL / "cycle-epoch227-98163407-v1.py"
RELEASE = BASE / "horizon227-98163407-fleet-v1/acceptance.json"
PROFILE = BASE / "horizon227-checkpoint-98163407-production-v1/profile.json"
PROFILE_SHA = "cab896b68ebb059a2e103c13211fbd4718dd58bb31768d6f40ec171e418080c3"
END = 98_163_407
FIRST = 98_155_904
UNIT = f"horizon-qualify-227-v1625-checkpoint-{END}-v1.service"
STATE = PROFILE.parent
ROOT = f"/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{END}-v1"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch266_115069270_cadence as prior
    import epoch266_115069270_cadence_repair as repaired

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch227-98163407-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == repaired.checked_fleet(prior.checked_release())
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(PROFILE, PROFILE_SHA)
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
    opening = "disjoint227Window.install_route(following227)\n"
    config = "cfg['diagnostic_replays'] += following227.configuration(disjoint227Window.END)\n"
    anchor = '    cohort += "-266115069270"\n'
    before_close = "            disjoint_227_before = following227.closed_reference(disjoint227Window.END)\n"
    await_close = "                    or (disjoint_227_before is None and following227.await_closed_reference(disjoint227Window.END))\n"
    native = 'str(T / "epoch266_115069270_cadence.py"),\n           "--run-native-binding"'
    route = """    next227_adjacent = next227Adjacent.checked_release()
    assert publication_handoff.checked_image(next227_adjacent["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next227_adjacent["fleet"]))
    next_227_window = following227.register(plan, next227Adjacent.END)
    if next_227_window is not None:
        if next_227_window == following227.closed_reference(next227Adjacent.END):
            if bound(next_227_window)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Independently verify the private interval through slot 98,163,407."
        cohort += "-22798163407-" + next_227_window["sha256"]
"""
    for before, after in (
        (opening, opening + "import epoch227_98163407_cadence as next227Adjacent\n"
         "next227Adjacent.install_route(following227)\n"),
        (config, config + "cfg['diagnostic_replays'] += following227.configuration(next227Adjacent.END)\n"),
        (anchor, anchor + route),
        ("or disjoint227Window.owns(r, f)]", "or disjoint227Window.owns(r, f) or next227Adjacent.owns(r, f)]"),
        (before_close, before_close + "            next_227_before = following227.closed_reference(next227Adjacent.END)\n"),
        (await_close, await_close + "                    or (next_227_before is None and following227.await_closed_reference(next227Adjacent.END))\n"),
        (native, 'str(T / "epoch227_98163407_cadence.py"),\n           "--run-native-binding"'),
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
        import epoch227_following_cadence_v1 as following

        install_route(following)
        previous_owns = following.owns
        following.owns = lambda row, fleet, end=following.NEXT: (
            owns(row, fleet) if end == END else previous_owns(row, fleet, end) or owns(row, fleet)
        )
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
