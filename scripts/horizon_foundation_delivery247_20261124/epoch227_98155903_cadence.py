"""Enroll the adjacent epoch 227 checkpoint in Foundation's existing cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-99873490-v1.py"
PREVIOUS_SHA = "0f8a374e1191e18a5a53103b0f51d297500dfec58e8ee009699bf4fd4936ac86"
PREVIOUS_BINDING = CONTROL / "epoch231_99873490_cadence.py"
CYCLE = CONTROL / "cycle-epoch227-98155903-v1.py"
RELEASE = BASE / "horizon227-98155903-fleet-v1/acceptance.json"
PROFILE = BASE / "horizon227-checkpoint-98155903-production-v1/profile.json"
PROFILE_SHA = "8fec35952c2f67a416a4d9fb33e14b26e97101d1fe63ac7f056c387064130b46"
END = 98_155_903
FIRST = 98_148_167
UNIT = f"horizon-qualify-227-v1625-checkpoint-{END}-v1.service"
STATE = BASE / f"horizon227-checkpoint-{END}-production-v1"
ROOT = f"/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{END}-v1"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch231_99873490_cadence as prior

    release = bound(sealed(RELEASE))
    prior_release = prior.checked_release()
    assert release["schema"] == "foundation-epoch227-98155903-fleet-release-v1"
    assert release["previous_cycle"] == prior_release["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(PROFILE, PROFILE_SHA)
    shadow = bound(release["qualification"])
    assert release["previous_fleet"] == prior_release["fleet"]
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
    assert claim["live"] is True and claim["launch_invocation_id"] == row["producer"]["InvocationID"]
    assert claim["launch_receipt_sha256"] == row["launch_receipt_sha256"]
    return True


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    opening = "adjacent231Window.install_meter(diagnostic296_meter)\n"
    config = "cfg['diagnostic_replays'] += following227.configuration(adjacent227Window.END)\n"
    anchor = '    cohort += "-231adjacent99873490"\n'
    owner = "or adjacent227Window.owns(r, f)]"
    before_close = "            adjacent_227_before = following227.closed_reference(adjacent227Window.END)\n"
    await_close = "                    or (adjacent_227_before is None and following227.await_closed_reference(adjacent227Window.END))\n"
    native = 'str(T / "epoch231_99873490_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (opening, opening + "import epoch227_98155903_cadence as disjoint227Window\n"
         "disjoint227Window.install_route(following227)\n"),
        (config, config + "cfg['diagnostic_replays'] += following227.configuration(disjoint227Window.END)\n"),
        (anchor, anchor + """    disjoint_227_window = disjoint227Window.checked_release()
    assert publication_handoff.checked_image(disjoint_227_window["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(disjoint_227_window["fleet"]))
    disjoint_227 = following227.register(plan, disjoint227Window.END)
    if disjoint_227 is not None:
        if disjoint_227 == following227.closed_reference(disjoint227Window.END):
            if bound(disjoint_227)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Independently verify the private adjacent interval through slot 98,155,903."
        cohort += "-22798155903-" + disjoint_227["sha256"]
"""),
        (owner, owner[:-1] + " or disjoint227Window.owns(r, f)]"),
        (before_close, before_close + "            disjoint_227_before = following227.closed_reference(disjoint227Window.END)\n"),
        (await_close, await_close + "                    or (disjoint_227_before is None and following227.await_closed_reference(disjoint227Window.END))\n"),
        (native, 'str(T / "epoch227_98155903_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import epoch227_following_cadence_v1 as following

    checked_release()
    install_route(following)
    previous_owns = following.owns
    following.owns = lambda row, fleet, end=following.NEXT: (
        owns(row, fleet) if end == END else previous_owns(row, fleet, end) or owns(row, fleet)
    )
    sys.argv[0] = str(PREVIOUS_BINDING)
    runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
