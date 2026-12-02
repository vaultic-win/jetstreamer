"""Carry the staged epoch 258 owner into the native status pass."""

from pathlib import Path
import sys


CONTROL = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
PREVIOUS = CONTROL / "cycle-epoch229-98962939-retained-v1.py"
STATUS = CONTROL / "epoch258_recovery_native_status.py"
CYCLE = CONTROL / "cycle-epoch229-retained-258-native-status-v1.py"
PREVIOUS_SHA = "27a0225c43e769437cf4c56b620e64ff49eb4bc6f913f28b166dd7968f18915d"


def render(raw):
    from epoch229_retained98962939 import checked_source, substitute

    return substitute(checked_source(raw, PREVIOUS_SHA), (
        ('    assert retained_release["cycle"] == sealed_226_file(Path(__file__))',
         f'    assert retained_release["cycle"] == sealed_226_file(Path({str(PREVIOUS)!r}))'),
        ('    cmd = [sys.executable, "-B", retained229.__file__,',
         f'    cmd = [sys.executable, "-B", {str(STATUS)!r},'),
    ))


def run_native_binding(previous, version):
    import delivery261_258_recovery as recovery
    import delivery261_258_retry as prior
    import epoch229_retained98962939 as retained229

    # The sealed inner status binding imports the prior module by name.
    # This pass must use the same owner selector as the accepted fleet.
    sys.modules[prior.__name__] = recovery
    try:
        retained229.run_native_binding(previous, version)
    finally:
        sys.modules[prior.__name__] = prior


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4
    action, previous, output = sys.argv[1:]
    if action == "--run-native-binding":
        run_native_binding(previous, output)
    else:
        assert action == "--cycle"
        value = render(Path(previous).read_bytes())
        compile(value, output, "exec")
        with Path(output).open("x") as stream:
            stream.write(value)
