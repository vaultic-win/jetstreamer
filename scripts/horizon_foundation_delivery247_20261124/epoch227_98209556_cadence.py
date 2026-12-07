"""Enroll the guarded epoch 227 continuation through slot 98,209,556."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch264-114058310-split-v3.py"
PREVIOUS_SHA = "6285f680a05fd8c228698d6dcd890cdfa87405838d146fbbd6e5d3eaaff9ece4"
PREVIOUS_BINDING = CONTROL / "epoch264_114058310_larger_cadence.py"
PREVIOUS_RELEASE = BASE / "horizon264-114058310-split-fleet-v3/acceptance.json"
CYCLE = CONTROL / "cycle-epoch227-98209556-v1.py"
RELEASE = BASE / "horizon227-98209556-fleet-v1/acceptance.json"
ENTRY = CONTROL / "epoch231_99919374_overlap_accounting_v2.py"
END, FIRST = 98_209_556, 98_155_904
STATE = BASE / f"horizon227-checkpoint-{END}-production-v1"
UNIT = f"horizon-qualify-227-v1625-checkpoint-{END}-v1.service"
ROOT = f"/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{END}-v1"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch264_114058310_larger_cadence as previous

    release = bound(sealed(RELEASE))
    previous_release = previous.checked_release()
    assert release["schema"] == "foundation-epoch227-98209556-fleet-release-v1"
    assert release["previous_release"] == sealed(PREVIOUS_RELEASE)
    assert release["previous_binding"] == previous_release["cadence_entry"] == sealed(PREVIOUS_BINDING)
    assert release["previous_cycle"] == previous_release["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous_release["fleet"]
    assert release["cadence_entry"] == sealed(Path(__file__)) and release["cycle"] == sealed(CYCLE)
    assert release["profile"] == sealed(STATE / "profile.json")
    profile = bound(release["profile"])
    assert (profile["unit"], profile["terminal_slot"], profile["run_root"]) == (UNIT, END, ROOT)
    assert profile["producer_uid_capability_verified"] and not profile["launch_admitted"]
    fixture = bound(profile["startup_fixture"])
    assert fixture["fixture_drained"] and not fixture["actual_historical_worker_started"]
    shadow = bound(release["qualification"])
    assert shadow["same_cutoff_equivalent"] and shadow["admission_issued"] is False
    for name in ("profile", "previous_fleet", "fleet", "roster", "build"):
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
    opening = "retained227_98201772.install_route(following227)\n"
    config = "cfg['diagnostic_replays'] += following227.configuration(retained227_98201772.END)\n"
    anchor = '    cohort += "-264larger-scratch-114058310"\n'
    before_close = "            retained_227_98201772_before = following227.closed_reference(retained227_98201772.END)\n"
    await_close = "                    or (retained_227_98201772_before is None and following227.await_closed_reference(retained227_98201772.END))\n"
    native = 'str(T / "epoch264_114058310_larger_cadence.py"),\n           "--run-native-binding"'
    route = '''    retained227_98209556_release = retained227_98209556.checked_release()
    assert publication_handoff.checked_image(retained227_98209556_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained227_98209556_release["fleet"]))
    retained_227_98209556_window = following227.register(plan, retained227_98209556.END)
    if retained_227_98209556_window is not None:
        if retained_227_98209556_window == following227.closed_reference(retained227_98209556.END):
            if bound(retained_227_98209556_window)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Independently verify through slot 98,209,556 and compare the retained overlap."
        cohort += "-22798209556-" + retained_227_98209556_window["sha256"]
'''
    for before, after in (
        (opening, opening + "import epoch227_98209556_cadence as retained227_98209556\n"
         "retained227_98209556.install_route(following227)\n"),
        (config, config + "cfg['diagnostic_replays'] += following227.configuration(retained227_98209556.END)\n"),
        (anchor, anchor + route),
        ("or retained227_98201772.owns(r, f)]", "or retained227_98201772.owns(r, f) or retained227_98209556.owns(r, f)]"),
        (before_close, before_close + before_close.replace("98201772", "98209556")),
        (await_close, await_close + await_close.replace("98201772", "98209556")),
        (native, 'str(T / "epoch227_98209556_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    if sys.argv[1:2] == ["--run-native-binding"]:
        assert len(sys.argv) == 4
        import epoch227_following_cadence_v1 as following

        install_route(following)
        previous_owns = following.owns
        following.owns = lambda row, fleet, end=following.NEXT: (
            owns(row, fleet) if end == END else previous_owns(row, fleet, end) or owns(row, fleet)
        )
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
        return
    import epoch264_114058310_larger_cadence as previous

    existing = runpy.run_path(str(ENTRY))
    ops = existing["ops"]
    ref = ops["ref"]
    assert ref(ENTRY)["sha256"] == "c049beb9b5cb316b3c6eeffcd31332e978c4cc157069948cb1ee27660cb0b3a9"
    roster = release["roster"]
    if sys.argv[1:] == ["run"]:
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import epoch230_99579782_retry_status_cadence as active230
        import seven_status

        incumbent = existing["checked_release"]()
        existing["prior"]["active_sample"](ops, incumbent | {"roster": roster})
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    elif sys.argv[1:] == ["account"]:
        for path, digest in (
            (previous.BOOKED, "3927406d0aab000c6c9587c1869672db3298d18eae720e540505ccc9b3a4fc69"),
            (previous.RANGED, "62018767d597b089a936fce28cf2e10ccb03ad858710e1a2de98316a6afe11f7"),
        ):
            assert ref(path)["sha256"] == digest
            accounting = runpy.run_path(str(path))
            _, qualification, _ = accounting["context"]()
            if evidence := accounting["measure"](ops, qualification, roster["path"]):
                print(json.dumps(evidence), flush=True)
    else:
        raise SystemExit("expected run, account or --run-native-binding")


if __name__ == "__main__":
    main()
