"""Select the roster and fleet qualified for the protected Token trial."""

from pathlib import Path
import runpy
import sys

import foundation_r2_status_retirement_cadence as previous

BASE = Path('/var/lib/jetstreamer')
KIT = BASE / 'horizon229-98977565-token-trial-fleet-v1'
RELEASE = KIT / 'acceptance.json'
CONTROL = previous.CONTROL
CYCLE = CONTROL / 'cycle-foundation-229-98977565-token-trial-v1.py'
ROSTER_SOURCE = 'tools/singleton211-launch/src/native262/foundation_roster/demotion229.rs'
FLEET_SOURCE = 'jetstreamer-r2/src/fleet/demotion229.rs'
RECOVERED_230_SOURCE = 'tools/singleton211-launch/src/native262/foundation_roster/overlap230_99633916.rs'
RECOVERED_230_SHA = 'e935fb2a78bc636ec2653c7e4c15c98747db594078948be6855343facd7f19f2'
EXPIRED_228_SOURCE = 'jetstreamer-r2/src/status_fallback_inactive/foundation_expired.rs'
READER_296_SOURCE = 'jetstreamer-r2/src/current_reader/foundation296.rs'
READER_296_SHA = 'd1f20098bcecc9cf7856c13d5093152b3f887b82f7d28a3b5df40749930fc118'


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
    for key in ('collector', 'file_cache', 'status_adoption'):
        assert release[key] == prior[key] == sealed(Path(prior[key]['path'])), key
    for key in ('roster', 'fleet', 'cycle', 'build_drain', 'scope', 'profile', 'launcher'):
        assert release[key] == sealed(Path(release[key]['path'])), key
    assert all(release['tools'].get(name) == tool for name, tool in prior['tools'].items())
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
    assert build['schema'] == 'foundation-epoch229-98977565-token-trial-linked-build-v3-result-v1'
    recipe = bound(build['recipe'])
    assert recipe['previous_release'] == release['previous_release']
    assert build['artifacts']['horizon-native262-foundation-roster'] == release['roster']
    assert build['artifacts']['jetstreamer-r2'] == release['fleet']
    sources = build['compiled_sources']
    assert {ROSTER_SOURCE, FLEET_SOURCE, EXPIRED_228_SOURCE} <= sources.keys()
    assert sources[RECOVERED_230_SOURCE] == RECOVERED_230_SHA
    assert sources[READER_296_SOURCE] == READER_296_SHA
    prior_sources = bound(bound(prior['build_drain'])['build'])['compiled_sources']
    native = 'tools/singleton211-launch/src/native262/foundation_roster/'
    for module in ('trace_overlap229', 'overlap266_115114663',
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
