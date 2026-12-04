"""Use the qualified archive custody controls in Foundation's existing cadence."""

from hashlib import sha256
from pathlib import Path

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch227-98140845-v1.py"
PREVIOUS_SHA = "0b6d4d099dbcf4b34068ff512afab79a87ee5f4be076eb22c0dea592a496f7f8"
CYCLE = CONTROL / "cycle-epoch227-266-archive-custody-v1.py"
RELEASE = BASE / "horizon266-115052244-custody-build-v2/cadence-acceptance.json"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_98140845_cadence as previous

    release = bound(sealed(RELEASE))
    prior = previous.checked_release()
    assert release["schema"] == "foundation-227-266-archive-custody-cadence-v1"
    assert release["previous_cycle"] == prior["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == prior["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["adapter"] == sealed(Path(__file__))
    for name in ("build", "fleet", "roster", "shadow"):
        assert release[name] == sealed(Path(release[name]["path"]))
    shadow = bound(release["shadow"])
    assert shadow["same_cutoff_equivalent"] and not shadow["admission_issued"]
    assert all(release[name] == shadow[name] for name in ("previous_fleet", "fleet", "roster", "build"))
    assert release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    imports = "import epoch229_98972164_registration as checkpoint229_98972164\n"
    cohort = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    assert source.count(imports) == 1 and source.count(cohort) == 1
    source = source.replace(imports, imports + "import epoch227_266_archive_custody_cadence as archive_custody\n")
    source = source.replace(cohort, '''    custody_release = archive_custody.checked_release()
    assert publication_handoff.checked_image(custody_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(custody_release["fleet"]))
    cohort += "-227266-archive-custody"
''' + cohort)
    compile(source, str(CYCLE), "exec")
    return source.encode()
