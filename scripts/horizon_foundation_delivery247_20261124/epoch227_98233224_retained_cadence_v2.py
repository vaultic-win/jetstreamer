"""Fix the retained 227 observer's local binding while retaining its native release."""

from hashlib import sha256
from pathlib import Path
import runpy
import symtable
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
ORIGINAL = BASE / "horizon227-98233224-retained-fleet-v1/acceptance.json"
ACCEPTANCE = BASE / "horizon227-98233224-retained-cadence-repair-v2/acceptance.json"
CYCLE = CONTROL / "cycle-epoch227-98233224-retained-v2.py"
SCHEMA = "foundation-epoch227-98233224-retained-cadence-repair-v2"
ORIGINAL_SHA = "f3f1f6793d670b08de0d18f3282a5f5e963e5fc7ceed487807d004b5ea7bc3ea"


def render_cycle(original, raw):
    assert sha256(raw).hexdigest() == original["cycle"]["sha256"]
    source = raw.decode()
    old = """    retained227 = epoch227_retained.checked_release()
    assert publication_handoff.checked_image(retained227["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained227["fleet"]))
"""
    assert source.count(old) == 1
    corrected = source.replace(old, old.replace("retained227", "checkpoint227_release"))
    symbols, = (row for row in symtable.symtable(corrected, str(CYCLE), "exec").get_children()
                if row.get_name() == "fleet")
    assert symbols.lookup("retained227").is_global()
    assert symbols.lookup("checkpoint227_release").is_local()
    compile(corrected, str(CYCLE), "exec")
    return corrected.encode()


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch227_98233224_retained_cadence as prior

    original = prior.checked_release()
    release = bound(sealed(ACCEPTANCE))
    assert release["schema"] == SCHEMA
    assert release["previous_release"] == sealed(ORIGINAL, ORIGINAL_SHA)
    assert release["previous_binding"] == original["binding"]
    assert release["previous_fleet"] == release["fleet"] == original["fleet"]
    assert release["roster"] == original["roster"] and release["qualification"] == original["qualification"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["cycle"] == sealed(CYCLE)
    actual = render_cycle(original, Path(original["cycle"]["path"]).read_bytes())
    assert CYCLE.read_bytes() == actual
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
    import epoch227_98233224_retained_cadence as prior

    if sys.argv[1:] == ["run"]:
        # The previous entry still validates its immutable acceptance. Only
        # the path passed to runpy changes for this interpreter.
        prior.CYCLE, saved_cycle = CYCLE, prior.CYCLE
        saved_check = prior.checked_release

        def checked_original():
            prior.CYCLE = saved_cycle
            try:
                return saved_check()
            finally:
                prior.CYCLE = CYCLE

        prior.checked_release = checked_original
        prior.main()
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        path = str(CONTROL / "epoch227_98233224_retained_cadence.py")
        sys.argv[0] = path
        runpy.run_path(path, run_name="__main__")


if __name__ == "__main__":
    main()
