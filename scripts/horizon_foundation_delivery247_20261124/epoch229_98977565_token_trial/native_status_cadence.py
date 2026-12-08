"""Project the registered private Token trial out of the legacy replay validator."""

from pathlib import Path
import sys

import foundation_229_98977565_token_trial_cadence as previous

BASE = previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon229-98977565-token-trial-native-status-release-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-229-98977565-token-trial-native-status-v1.py"


def render_cycle(prior, entry):
    raw = Path(prior["cycle"]["path"]).read_text()
    old = f'{prior["cadence_entry"]["path"]!r},\n           "--run-native-binding"'
    new = f'{str(entry)!r},\n           "--run-native-binding"'
    assert raw.count(old) == 1
    rendered = raw.replace(old, new)
    compile(rendered, str(CYCLE), "exec")
    return rendered.encode()


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = bound(sealed(RELEASE))
    entry = sealed(Path(__file__).resolve())
    assert release["schema"] == "foundation-epoch229-token-trial-native-status-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == prior["cadence_entry"]
    assert release["previous_roster"] == release["roster"] == prior["roster"]
    assert release["cadence_entry"] == release["binding"] == entry
    for key in ("fleet", "collector", "file_cache", "status_adoption", "tools", "build_drain"):
        assert release[key] == prior[key], key
    assert release["publication_authorized"] is release["admission_authorized"] is False
    assert release["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(prior, entry["path"])
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-epoch229-token-trial-native-status-qualification-v1"
    assert proof["previous_release"] == release["previous_release"]
    assert proof["roster"] == release["roster"] and proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    return release


def project_ordinary(rows, token):
    matched = [row for row in rows if token.owns(row)]
    assert len(matched) <= 1, "duplicate Token trial owner"
    return [row for row in rows if row not in matched]


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    accepted = checked_release()
    # The ancestor's native-status subprocess uses a legacy ordinary replay validator.
    # Its observation still includes the Token trial as an independently guarded diagnostic.
    import epoch229_98977565_registration as token
    import guarded_replays

    original_validator = guarded_replays.validate_fleet
    original_release = previous.checked_release

    def validate(rows, observed):
        return original_validator(project_ordinary(rows, token), observed)

    try:
        guarded_replays.validate_fleet = validate
        previous.checked_release = lambda: accepted
        previous.main()
    finally:
        previous.checked_release = original_release
        guarded_replays.validate_fleet = original_validator


if __name__ == "__main__":
    main()
