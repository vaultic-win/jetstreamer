"""Finish the saved v858 status with the private trace correctly classified."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

import foundation_v858_native_recovery as previous

CONTROL = previous.CONTROL
RELEASE = previous.BASE / "horizon-foundation-v858-native-recovery-v2/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-v858-native-recovery-v2.py"
SCHEMA = "foundation-v858-native-recovery-v2-release-v1"
RECOVERED = Path("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v858")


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
    for key in ("fleet", "roster", "build_drain", "qualification", "collector", "file_cache"):
        assert release[key] == base[key], key
    return release


def render_cycle(base, raw):
    assert sha256(raw).hexdigest() == base["cycle"]["sha256"]
    source = raw.decode()
    recover = "if len(sys.argv)==3 and sys.argv[1]=='recover-fleet':"
    native = 'str(T / "foundation_v858_native_recovery.py"),\n           "--run-native-binding"'
    resume = """if sys.argv[1:] == ["finish-v858-native"]:
    n = 858
    assert (root(n) / "completion.json").is_file()
    assert (root(n) / "fleet-acceptance.json").is_file()
"""
    for before, after in (
        (recover, resume + recover),
        (native, 'str(T / "foundation_v858_native_recovery_v2.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def install_private_trace(meter, registration):
    owns = meter.owns

    def registered(row):
        if row.get("producer", {}).get("Id") != registration.UNIT:
            return owns(row)
        source, launch = registration.registration()
        assert source is not None and row["epoch"] == 229
        assert row["phase"] == "diagnostic-qualification" and row["ordinary_replay_claim"] is False
        assert row["producer"]["InvocationID"] == launch["invocation_id"]
        assert row["scratch_path"] == str(registration.ROOT)
        return True

    meter.owns = registered


def main():
    assert __debug__
    sys.path.insert(0, str(previous.BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    import cadence_file_cache

    assert Path(cadence_file_cache.__file__).resolve() == Path(release["file_cache"]["path"])
    cadence_file_cache.install()
    if sys.argv[1:] == ["run"]:
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import epoch296_128287189_direct_split_cadence as prior
        import seven_status

        incumbent = prior.previous.previous.incumbent_module()
        existing = runpy.run_path(str(incumbent.ENTRY))
        baseline = existing["checked_release"]()
        existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        if (RECOVERED / "completion.json").is_file() and not (RECOVERED / "native-status/completion.json").is_file():
            sys.argv[1:] = ["finish-v858-native"]
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter
        import epoch229_98977566_registration as trace

        install_private_trace(diagnostic296_meter, trace)
        prior = release["previous_binding"]["path"]
        sys.argv[0] = prior
        runpy.run_path(prior, run_name="__main__")


if __name__ == "__main__":
    main()
