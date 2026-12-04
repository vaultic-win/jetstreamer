"""Keep the adjacent 231 cadence bindings distinct."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-99881173-v1.py"
PREVIOUS_SHA = "aad7e68ff2322cf4ca2dcaba5f73bdc871086214347873372ad756b6c0180bd8"
CYCLE = CONTROL / "cycle-epoch231-99881173-v2.py"
REPAIR = BASE / "horizon231-99881173-fleet-v1/cadence-repair.json"


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    old = "import epoch231_99881173_cadence as next231Adjacent\nnext231Adjacent.install_meter(diagnostic296_meter)\n"
    new = old.replace("next231Adjacent", "next231Through99881173")
    assert source.count(old) == 1
    source = source.replace(old, new)
    start = source.index("    next_231_adjacent_window = next231Adjacent.checked_release()\n")
    finish = source.index('    cohort += "-231adjacent99881173"\n', start)
    section = source[start:finish]
    assert section.count("next231Adjacent") == 3
    source = source[:start] + section.replace("next231Adjacent", "next231Through99881173") + source[finish:]
    assert "import epoch231_99857650_cadence as next231Adjacent\n" in source
    assert "next_231_release = next231Adjacent.checked_release()\n" in source
    compile(source, str(CYCLE), "exec")
    return source.encode()


def checked_repair():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch231_99881173_cadence as prior

    release = prior.checked_release()
    correction = bound(sealed(REPAIR))
    assert correction["schema"] == "foundation-epoch231-99881173-cadence-repair-v1"
    assert correction["previous_cycle"] == release["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert correction["cycle"] == sealed(CYCLE) and correction["binding"] == sealed(Path(__file__))
    assert correction["fleet"] == release["fleet"]
    assert correction["publication_authorized"] is False
    assert render_cycle(PREVIOUS.read_bytes()) == CYCLE.read_bytes()
    return correction


if __name__ == "__main__":
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_repair()
    import epoch230_99556007_closed_status as closed230
    import seven_status

    closed230.install(seven_status)
    runpy.run_path(str(CYCLE), run_name="__main__")
