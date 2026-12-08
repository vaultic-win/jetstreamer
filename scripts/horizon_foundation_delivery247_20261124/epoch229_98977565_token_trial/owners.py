"""Reconcile the Token trial against Foundation's current receipt-bound live owners."""

import runpy
from pathlib import Path

BASE = Path('/var/lib/jetstreamer')
DISPATCH = BASE / 'horizon212-91635541-private-verification-v1/dispatch.py'
DISPATCH_SHA = 'dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4'


def platform(ops):
    assert ops['ref'](DISPATCH) == dict(path=str(DISPATCH), sha256=DISPATCH_SHA)
    return runpy.run_path(str(DISPATCH))


def checked_release(ops, proposed):
    core = platform(ops)
    manager = core['props'](core['CADENCE'], core['CADENCE_FIELDS'])
    _, _, installed = core['live_release'](manager)
    assert proposed['cadence_entry'] == installed['cadence_entry']
    assert proposed['roster'] == installed['roster']


def current_owners(ops, roster):
    geometry = platform(ops)['support_tools']()
    assert roster['schema'] in ('foundation-active-capacity-census-v1', 'foundation-epoch229-hourly-demotion-roster-v26')
    census = dict(roster, schema='foundation-active-capacity-census-v1')
    running, guard_units, supplemental, disk, ram = geometry['live_scope'](census)
    native = {name: ops['show'](name) for name in roster['owners']}
    guards = {name: ops['show'](name, 'AllowedCPUs') for name in guard_units}
    support = {name: dict(owner=running[name], receipt=receipt,
                          ram_bytes=int(running[name]['MemoryMax']), disk_bytes=geometry['SUPPORT'][name][2])
               for name, receipt in supplemental.items()}
    assert sum(owner['disk_bytes'] for owner in support.values()) == disk
    assert sum(owner['ram_bytes'] for owner in support.values()) == ram
    geometry['assert_same_running'](running, census)
    assert all(all(snapshot[key] == value for key, value in running[name].items()) for name, snapshot in native.items())
    return native, guards, support


def protect_296_turnover(margins, owners):
    """Carry the larger sequential stage until its owner enters the census."""
    publisher = 'horizon-upload-296-current-reader-v1.service'
    dispatcher = 'qa-foundation-296-v4-publication-dispatch-v1.service'
    if publisher in owners:
        return margins
    assembly_or_verifier = [owner for name, owner in owners.items() if name in {
        'foundation-296-v4-private-assembly-v1.service',
        'foundation-296-v4-private-assembly-v2.service',
        'foundation-296-v4-private-verification-v1.service',
    }]
    assert len(assembly_or_verifier) <= 1
    current_stage = sum(int(owner['MemoryMax']) for owner in assembly_or_verifier)
    publisher_ram = (32 << 30) + (0 if dispatcher in owners else (1 << 30))
    return dict(margins,
                hard_ram_bytes=margins['hard_ram_bytes'] - max(0, publisher_ram - current_stage),
                live_ram_bytes=margins['live_ram_bytes'] - publisher_ram,
                home_bytes=margins['home_bytes'] - (1 << 30) - (64 << 20))
