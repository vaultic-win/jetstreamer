"""Extra receipt checks after the unchanged native census and locked V4 live fit."""


def time_window(observer, now, seconds):
    from datetime import datetime
    start = datetime.fromisoformat(observer['recorded_at_utc'].replace('Z', '+00:00')).timestamp()
    cadence = observer['cadence']
    end = datetime.fromisoformat(cadence['next_routine_observation_not_before_utc'].replace('Z', '+00:00')).timestamp()
    assert cadence['routine_minimum_interval_enforced'] is True
    assert cadence['observation_reason'] == 'routine' and cadence['minimum_interval_seconds'] == 1800
    assert end == start + 1800 and start <= now and now + seconds + 90 < end
    return end


def check_fitted(basis, fit, now, cpus, ram, disk):
    """Reconcile the recorded owner set even if a replay has entered verification since the report."""
    assert basis['schema'] == 'foundation-active-capacity-census-v1'
    assert all(basis[k] is False for k in ('publication_authorized','admission_issued','r2_mutations','remote_mutations'))
    assert 0 <= now - basis['recorded_unix_seconds'] < 90
    cap = basis['capacity']
    assert cap['fits'] is True and cap['candidate_disk_bytes'] == cap['candidate_total_memory_bytes'] == 0
    assert cap['protected_226_suffix_state'] == 'verified-closed'
    owners = basis['owners']
    assert not any('-verification-dispatch-' in key for key in owners)
    assert set(basis['verification_handoffs']) <= set(owners)
    controllers = basis['checkpoint_227_controllers']
    assert fit['owners'] == sorted(set(owners) | {p['Id'] for p in controllers})
    assert fit['guards'] == sorted(p['unit'] for p in basis['periodic_guards'].values())
    assert fit['cpus'] == sorted(cpus) and fit['siblings'] == sorted(cpu + 64 for cpu in cpus)
    assert fit['ram_bytes'] == ram and fit['persistent_bytes'] == disk
    assert fit['held_and_auxiliary_ram_bytes'] >= 0 and fit['extra_266_disk'] >= 0
    assert set(fit['margins']) == {'hard_ram','available_ram','disk'} and min(fit['margins'].values()) >= 0
    upload = 'horizon-upload-253-current-reader-v1.service'
    active = upload in owners
    assert cap.get('active_delivery_253_evidence_bytes', 0) == ((1 << 30) if active else 0)
    if active:
        assert owners[upload]['systemd']['InvocationID'] == 'b05302bce20f4975a4611a536b01977d'
        assert basis['active_delivery_253_launch'] == dict(
            path='/var/lib/jetstreamer/horizon253-current-reader-delivery-v1/launch.json',
            sha256='900e9ed2e2ccebcf4d2249cc9a91fd19b0a822a7745a8b30046e85c19229897c')
    else:
        assert basis.get('active_delivery_253_launch') is None
    registration = basis['active_hourly_231_registration']
    producer = 'horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service'
    watcher = 'epoch231-99958116-retained-terminal-dec12-v1.service'
    assert (registration is not None) == (producer in owners) == (watcher in owners) == ('231' in basis['periodic_guards'])
    if registration is not None:
        assert registration == dict(
            path='/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec12-v1/cadence-registration.json',
            sha256='7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8')
        assert owners[producer]['systemd']['InvocationID'] == '14166ff3fae64a5ebde694fc14d613bf'
        assert owners[watcher]['systemd']['InvocationID'] == '7084c56b7d19499dbd9a57905c55cd97'
    return dict(report=basis['completion'], observer=basis['observer'], fleet=basis['fleet'],
                verification_handoffs=basis['verification_handoffs'], active_registration_231=registration,
                active_delivery_253=basis.get('active_delivery_253_launch'))
