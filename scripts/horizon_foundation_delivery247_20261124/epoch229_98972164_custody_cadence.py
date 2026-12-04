"""Use the custody-aware roster for the qualified epoch 229 replay."""

from hashlib import sha256
from pathlib import Path
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch227-266-archive-custody-v1.py"
PREVIOUS_SHA = "8b2dbb081e73cec8933b351d82aa41bc78e4098aa448b1faae4557de66e803dc"
CYCLE = CONTROL / "cycle-epoch229-98972164-custody-v1.py"
RELEASE = BASE / "horizon229-98972164-custody-launch-v1/acceptance.json"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_266_archive_custody_cadence as custody
    import epoch229_98972164_registration as replay

    release = bound(sealed(RELEASE))
    prior = custody.checked_release()
    original_ref = sealed(BASE / "horizon229-98972164-repair-fleet-v1/acceptance.json")
    original = bound(original_ref)
    assert release["schema"] == "foundation-epoch229-98972164-custody-rebound-v1"
    assert release["original"] == original_ref
    assert release["previous_cycle"] == prior["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["cycle"] == sealed(CYCLE)
    assert release["adapter"] == sealed(Path(__file__))
    assert release["registration"] == original["registration"] == sealed(Path(replay.__file__))
    for key in ("scope", "profile"):
        assert release[key] == original[key] == sealed(Path(release[key]["path"]))
    for key in ("roster", "fleet"):
        assert release[key] == prior[key] == sealed(Path(release[key]["path"]))
    assert release["launcher"] == sealed(Path(release["launcher"]["path"]))
    assert release["publication_authorized"] is False
    return release


def bind_registration(registration):
    checked_release()
    registration.RELEASE = RELEASE


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    imports = "import epoch227_266_archive_custody_cadence as archive_custody\n"
    registration = '''import epoch229_98972164_custody_cadence as custody229
custody229.bind_registration(checkpoint229_98972164)
'''
    native = 'str(T / "epoch227_98140845_cadence.py"),\n           "--run-native-binding"'
    cohort = '    cohort += "-227266-archive-custody"\n'
    for before, after in (
        (imports, imports + registration),
        (native, 'str(T / "epoch229_98972164_custody_cadence.py"),\n           "--run-native-binding"'),
        (cohort, cohort + '    cohort += "-22998972164-custody-roster"\n'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import epoch227_98140845_cadence as previous
    import epoch229_98972164_registration as replay

    bind_registration(replay)
    previous.run_native_binding(*sys.argv[2:])
