"""Observe the retained, guarded epoch 227 checkpoint in the Foundation fleet."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon227-98233224-retained-cadence-repair-v2/acceptance.json"
RELEASE = BASE / "horizon227-98233224-retained-observer-v3/acceptance.json"
CYCLE = CONTROL / "cycle-epoch227-98233224-retained-v3.py"
SCHEMA = "foundation-epoch227-98233224-retained-observer-v3"
DIAGNOSTICS = Path("/home/ubuntu/.codex/diagnostics")
FAILED_SAMPLE = DIAGNOSTICS / "horizon-resume-observer-20261120-v855.json"
FAILED_DIR = DIAGNOSTICS / "horizon-foundation-seven-lane-v855"
PRIOR_COMPLETION = DIAGNOSTICS / "horizon-foundation-seven-lane-v854/completion.json"
END, FIRST = 98_233_224, 98_217_356
STATE = BASE / f"horizon227-checkpoint-{END}-retained-production-v1"
UNIT = f"horizon-qualify-227-v1625-checkpoint-retained-{END}-v1.service"
ROOT = f"/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-{END}-v1"


def install_route(following):
    old_route = following.route

    def route(end):
        return (STATE, UNIT, ROOT) if end == END else old_route(end)

    following.route = route


def owns(row, fleet):
    producer = row.get("producer", {})
    if producer.get("Id") != UNIT:
        return False
    assert row["epoch"] == 227 and row["phase"] == "diagnostic-qualification"
    assert row["bounds"] == [FIRST, END] and row["ordinary_replay_claim"] is False
    assert producer == fleet["unit_census"][UNIT]
    claim, = (item for item in fleet["diagnostics"] if item["unit"]["Id"] == UNIT)
    assert claim["live"] and claim["launch_invocation_id"] == producer["InvocationID"]
    assert claim["launch_receipt_sha256"] == row["launch_receipt_sha256"]
    return True


def preserved_cutoff():
    from ordinary249.delivery248 import bound, ref
    from epoch258_retry_cadence import sealed

    release = bound(sealed(RELEASE))
    marker = bound(release["interrupted_cutoff"])
    assert marker["schema"] == "foundation-interrupted-status-cutoff-v855"
    assert marker["observer"] == ref(FAILED_SAMPLE)
    assert marker["observer"]["sha256"] == "26766222ee3749fe5dba5ac3dee09054e3c6f6426ca9537c8062acd3edf8b42e"
    prior_ref = sealed(PRIOR_COMPLETION)
    prior = bound(prior_ref)
    assert marker["previous_completion"] == prior_ref and marker["statuses"] == prior["statuses"]
    assert marker["previous_fleet"] == prior["fleet"]
    assert marker["publication_authorized"] is False
    assert not (FAILED_DIR / "status-audit.json").exists() and not (FAILED_DIR / "completion.json").exists()
    return marker


def render_cycle(previous, raw):
    assert sha256(raw).hexdigest() == previous["cycle"]["sha256"]
    source = raw.decode()
    module_start = "from epoch292_cadence_cutoff import interrupted_cutoff\n"
    # The v855 resource sample was taken before the observer knew this
    # producer. Preserve it as the minimum-interval predecessor and inherit
    # the status lineage of the last completed cutoff.
    skip = """    if n==855:
        retained227_observer.preserved_cutoff()
        n+=1
        continue
"""
    registration = """    current227 = following227.register(plan, retained227_observer.END)
    if current227 is not None:
        if current227 == following227.closed_reference(retained227_observer.END):
            if bound(current227)["terminal_checkpoint_verified"]:
                plan["gates"]["227"]["next_action"] = "Verify the archive through slot 98,233,224 and compare the retained overlap."
        cohort += "-22798233224-" + current227["sha256"]
"""
    for old, new in (
        (module_start, "import epoch227_98233224_retained_cadence_v3 as retained227_observer\n" + module_start),
        ("    if n==486:\n", skip + "    if n==486:\n"),
        ("    prior_index=290 if n==292 and preserved_cutoff is not None else n-1\n",
         "    prior_index=290 if n==292 and preserved_cutoff is not None else n-1\n"
         "    if n==856:\n        assert retained227_observer.preserved_cutoff()['observer']==ref(old)\n        prior_index=854\n"),
        ("adjacent227_98225281.install_route(following227)\n",
         "adjacent227_98225281.install_route(following227)\nretained227_observer.install_route(following227)\n"),
        ("cfg['diagnostic_replays'] += following227.configuration(adjacent227_98225281.END)\n",
         "cfg['diagnostic_replays'] += following227.configuration(adjacent227_98225281.END)\n"
         "cfg['diagnostic_replays'] += following227.configuration(retained227_observer.END)\n"),
        ("    cohort += \"-epoch227-98233224-retained\"\n",
         "    cohort += \"-epoch227-98233224-retained\"\n" + registration),
        ("or adjacent227_98225281.owns(r, f)]",
         "or adjacent227_98225281.owns(r, f) or retained227_observer.owns(r, f)]"),
        ("            retained_227_98225281_before = following227.closed_reference(adjacent227_98225281.END)\n",
         "            retained_227_98225281_before = following227.closed_reference(adjacent227_98225281.END)\n"
         "            current_227_before = following227.closed_reference(retained227_observer.END)\n"),
        ("                    or (retained_227_98225281_before is None and following227.await_closed_reference(adjacent227_98225281.END))\n",
         "                    or (retained_227_98225281_before is None and following227.await_closed_reference(adjacent227_98225281.END))\n"
         "                    or (current_227_before is None and following227.await_closed_reference(retained227_observer.END))\n"),
        ('str(T / "epoch227_98233224_retained_cadence.py"),\n           "--run-native-binding"',
         'str(T / "epoch227_98233224_retained_cadence_v3.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_98233224_retained_cadence_v2 as previous

    before = previous.checked_release()
    after = bound(sealed(RELEASE))
    assert after["schema"] == SCHEMA and after["previous_release"] == sealed(PREVIOUS)
    assert after["previous_binding"] == before["binding"] and after["previous_fleet"] == before["fleet"]
    assert after["fleet"] == before["fleet"] and after["roster"] == before["roster"]
    assert after["qualification"] == before["qualification"]
    assert after["cycle"] == sealed(CYCLE)
    assert after["binding"] == after["cadence_entry"] == sealed(Path(__file__).resolve())
    assert after["publication_authorized"] is after["admission_authorized"] is False
    assert CYCLE.read_bytes() == render_cycle(before, Path(before["cycle"]["path"]).read_bytes())
    assert preserved_cutoff()["previous_fleet"] is not None
    return after


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    if sys.argv[1:] == ["run"]:
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status
        import epoch296_128287189_direct_split_cadence as prior

        incumbent = prior.previous.previous.incumbent_module()
        existing = runpy.run_path(str(incumbent.ENTRY))
        baseline = existing["checked_release"]()
        existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import epoch227_following_cadence_v1 as following

        install_route(following)
        prior_owns = following.owns

        def current_owns(row, fleet, end=following.NEXT):
            if end == END:
                return owns(row, fleet)
            return prior_owns(row, fleet, end) or owns(row, fleet)

        following.owns = current_owns
        path = release["previous_binding"]["path"]
        sys.argv[0] = path
        runpy.run_path(path, run_name="__main__")


if __name__ == "__main__":
    main()
