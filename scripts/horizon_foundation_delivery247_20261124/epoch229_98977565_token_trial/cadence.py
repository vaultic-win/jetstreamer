"""Select the roster and fleet qualified for the protected Token trial."""

from pathlib import Path
import runpy
import sys

import foundation_230_99633916_overlap_cadence as previous

BASE = Path('/var/lib/jetstreamer')
KIT = BASE / 'horizon229-98977565-token-trial-fleet-v1'
RELEASE = KIT / 'acceptance.json'
CONTROL = previous.CONTROL
CYCLE = CONTROL / 'cycle-foundation-229-98977565-token-trial-v1.py'
ROSTER_SOURCE = 'tools/singleton211-launch/src/native262/foundation_roster/demotion229.rs'
FLEET_SOURCE = 'jetstreamer-r2/src/fleet/demotion229.rs'


def cycle_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    release = bound(sealed(RELEASE))
    assert release['schema'] == 'foundation-epoch229-98977565-token-trial-fleet-release-v1'
    assert release['cycle'] == sealed(CYCLE)
    return release


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = cycle_release()
    assert release['previous_release'] == sealed(previous.RELEASE)
    assert release['previous_roster'] == prior['roster'] and release['previous_fleet'] == prior['fleet']
    assert release['previous_binding'] == prior['cadence_entry']
    assert release['cadence_entry'] == release['binding'] == sealed(Path(__file__).resolve())
    assert release['admission_authorized'] is release['publication_authorized'] is False
    for key in ('collector', 'file_cache'):
        assert release[key] == prior[key] == sealed(Path(prior[key]['path'])), key
    for key in ('roster', 'fleet', 'cycle', 'build_drain', 'scope', 'profile', 'launcher'):
        assert release[key] == sealed(Path(release[key]['path'])), key
    renderer = release['tools']['render.py']
    assert renderer == sealed(KIT / 'render.py')
    render_cycle = runpy.run_path(renderer['path'])['render_cycle']
    assert CYCLE.read_text() == render_cycle(Path(prior['cycle']['path']).read_bytes(),
                                            prior['cycle']['sha256'], prior['cadence_entry']['path'])
    proof = bound(release['qualification'])
    assert proof['schema'] == 'foundation-epoch229-98977565-token-trial-qualification-v1'
    assert proof['previous_release'] == release['previous_release']
    assert proof['same_cutoff_equivalent'] is True
    assert proof['admission_issued'] is proof['publication_authorized'] is False
    for key in ('roster', 'fleet', 'scope', 'profile', 'build_drain', 'cycle'):
        assert proof[key] == release[key], key
    build = bound(bound(release['build_drain'])['build'])
    assert build['artifacts']['horizon-native262-foundation-roster'] == release['roster']
    assert build['artifacts']['jetstreamer-r2'] == release['fleet']
    sources = build['compiled_sources']
    assert {ROSTER_SOURCE, FLEET_SOURCE} <= sources.keys()
    prior_sources = bound(bound(prior['build_drain'])['build'])['compiled_sources']
    native = 'tools/singleton211-launch/src/native262/foundation_roster/'
    for module in ('trace_overlap229', 'overlap230_99633916', 'overlap266_115114663',
                   'assembly296', 'verification296', 'publication296'):
        path = native + module + '.rs'
        assert sources[path] == prior_sources[path], path
    return release


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / 'horizon249-delivery-v214-tools'))
    accepted = checked_release()
    original = previous.checked_release
    try:
        previous.checked_release = lambda: accepted
        previous.main()
    finally:
        previous.checked_release = original


if __name__ == '__main__':
    main()
