"""Pure publisher membership validation after the observer and fleet join."""


def checked_replays_after227(config, live, closed, all_paths, claims, owners, fleet, ref, v7, joint=None):
    """Validate each substituted launch and match its PID against the same fleet cut."""
    allowed = {212, 264, 266}
    assert set(live) == set(owners)
    assert set(closed) == set(all_paths) - set(live)
    assert {**live, **closed} == all_paths and set(claims) == set(all_paths)
    rows = {}
    if v7.registered(config):
        meta = config[v7.KEY]
        rows[227] = (meta['activation']['registration'], meta['review']['claim'], v7.PRODUCER)
    if joint is not None and joint.KEY in config:
        assert 227 in rows
        meta = config[joint.KEY]
        registrations = meta['activation']['registrations']
        assert set(registrations) in (set(), {'231'}, {'231', '229'})
        assert set(registrations) == set(meta['review']['claims'])
        for e, link in registrations.items():
            current = meta['review']['claims'][e]
            assert current['registration'] == link['registration'] and current['watcher'] == link['watcher']
            rows[int(e)] = (current['registration'], current['claim'], joint.PEERS[e]['UNIT'])
    allowed.update(rows)
    assert set(live) <= allowed
    # The current observer excludes ordinary playback and delivery from these
    # diagnostic epochs. Keep those unrelated fleet entries in the original.
    active = [row for row in fleet['active'] if row['epoch'] in (212, 227, 229, 231, 264, 266)]
    assert {row['epoch'] for row in active} == set(live) and len(active) == len(live)
    for epoch, (registration, claim, unit) in rows.items():
        assert ref(all_paths[epoch]) == registration == config['live_diagnostics'][str(epoch)]
        assert claims[epoch] == claim and claim['epoch'] == epoch and claim['unit'] == unit
        if epoch not in live:
            continue
        at_cut, = (row for row in active if row['epoch'] == epoch)
        assert registration == dict(path=at_cut['launch_receipt'], sha256=at_cut['launch_receipt_sha256'])
        assert at_cut['producer'] == fleet['unit_census'][unit]
        for owner in (owners[epoch], at_cut['producer']):
            assert owner['InvocationID'] == claim['invocation_id']
            assert str(owner['MainPID']) == str(claim['main_pid'])
            assert owner['NRestarts'] == '0'
    return allowed
