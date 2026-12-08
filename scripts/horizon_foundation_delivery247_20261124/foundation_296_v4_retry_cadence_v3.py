"""Register the retained epoch 227 replay in the native status pass."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

import foundation_296_v4_retry_cadence_v2 as previous

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon296-v4-native-roster-release-v2-cadence-v3/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-296-v4-root-and-native-v3.py"
NATIVE = CONTROL / "foundation_212_live_floor_cadence.py"
SAVED = Path("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v864")


def render_cycle(parent, raw, entry):
    assert sha256(raw).hexdigest() == parent["cycle"]["sha256"]
    source = raw.decode()
    native = 'str(T / "foundation_212_live_floor_cadence.py"),\n           "--run-native-binding"'
    recovery = "if len(sys.argv)==3 and sys.argv[1]=='recover-fleet':"
    assert source.count(native) == source.count(recovery) == 1
    source = source.replace(native, repr(str(entry)) + ',\n           "--run-native-binding"')
    source = source.replace(recovery, '''if sys.argv[1:] == ["finish-v864-native"]:
    n = 864
    assert (root(n) / "completion.json").is_file()
    assert (root(n) / "fleet-acceptance.json").is_file()
''' + recovery)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    parent = previous.checked_release()
    accepted = bound(sealed(RELEASE))
    entry = Path(__file__).resolve()
    assert accepted["schema"] == "foundation-epoch227-98241655-native-status-release-v3"
    assert accepted["previous_release"] == sealed(previous.RELEASE)
    assert accepted["previous_binding"] == parent["cadence_entry"]
    assert accepted["previous_roster"] == parent["roster"]
    assert accepted["binding"] == accepted["cadence_entry"] == sealed(entry)
    assert accepted["admission_authorized"] is accepted["publication_authorized"] is False
    for key in ("build_drain", "collector", "file_cache", "fleet", "roster"):
        assert accepted[key] == parent[key] == sealed(Path(parent[key]["path"])), key
    assert accepted["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), entry)
    proof = bound(accepted["qualification"])
    assert proof["schema"] == "foundation-epoch227-98241655-native-status-qualification-v1"
    assert proof["previous_release"] == accepted["previous_release"]
    assert proof["binding"] == accepted["cadence_entry"] and proof["roster"] == accepted["roster"]
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    return parent, accepted


def run_native_binding():
    import epoch227_98241655_cadence as retained
    import epoch227_checkpoint_status as checkpoint_status

    original = checkpoint_status.owns
    try:
        checkpoint_status.owns = lambda row, fleet: original(row, fleet) or retained.owns(row, fleet)
        runpy.run_path(str(NATIVE), run_name="__main__")
    finally:
        checkpoint_status.owns = original


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    parent, accepted = checked_release()
    if sys.argv[1:2] == ["--run-native-binding"]:
        assert len(sys.argv) == 4
        run_native_binding()
        return
    assert sys.argv[1:] == ["run"]
    original = runpy.run_path
    from ordinary249.delivery248 import bound, ref

    def route(path, *args, **kwargs):
        if Path(path) != Path(parent["cycle"]["path"]):
            return original(path, *args, **kwargs)
        completion = SAVED / "native-status/completion.json"
        if not completion.is_file():
            proof = bound(accepted["qualification"])
            for name, expected in proof["saved_cutoff"].items():
                assert ref(SAVED / name) == expected
            sys.argv[1:] = ["finish-v864-native"]
        return original(str(CYCLE), *args, **kwargs)

    try:
        runpy.run_path = route
        previous.main()
    finally:
        runpy.run_path = original


if __name__ == "__main__":
    main()
