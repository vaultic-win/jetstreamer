"""Separate the retained checkpoint receipt from the bounded replay's PID 1 state."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

import foundation_v856_native_recovery as previous

BASE = previous.BASE
CONTROL = previous.CONTROL
CYCLE = CONTROL / "cycle-foundation-v856-native-recovery-v2.py"
RELEASE = BASE / "horizon-foundation-v856-native-recovery-v2/acceptance.json"
SCHEMA = "foundation-v856-native-recovery-v2-release-v1"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    base = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA and release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == base["binding"] and release["previous_fleet"] == base["fleet"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["cycle"] == sealed(CYCLE)
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for name in ("fleet", "roster", "build_drain", "qualification"):
        assert release[name] == base[name], name
    return release


def render_cycle(base, raw):
    assert sha256(raw).hexdigest() == base["cycle"]["sha256"]
    source = raw.decode()
    # The older split route still uses its PID 1 properties after the retained
    # route has registered its receipt. Keep the latter in its own local.
    point = "    current227 = following227.register(plan, retained227_observer.END)\n"
    suffix = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    assert source.count(point) == source.count(suffix) == 1
    start = source.index(point)
    end = source.index(suffix, start)
    block = source[start:end]
    assert block.count("current227") == 5
    source = source[:start] + block.replace("current227", "retained227_registration") + source[end:]
    native = 'str(T / "foundation_v856_native_recovery.py"),\n           "--run-native-binding"'
    assert source.count(native) == 1
    source = source.replace(native, 'str(T / "foundation_v856_native_recovery_v2.py"),\n           "--run-native-binding"')
    compile(source, str(CYCLE), "exec")
    return source.encode()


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
        prior = release["previous_binding"]["path"]
        sys.argv[0] = prior
        runpy.run_path(prior, run_name="__main__")


if __name__ == "__main__":
    main()
