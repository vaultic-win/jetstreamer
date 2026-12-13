"""Reproduce the disk envelope from published historical measurements only."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / 'contract.py'))
OLD = HERE.with_name('epoch264_114156709_production')
HIST = HERE.with_name('epoch264_114156709_retained_v3')
GIB = 1 << 30
PINS = {
    HIST / 'prospective-budget.json': 'e54458bb562e5ae55c08cbfd9ea3f24235a938911a7dec7f40f301310a010466',
    OLD / 'budget-review.json': 'ca1e12500423cb305f096e8215cf202f0f829158fbf87168e850fc52da915a9c',
    OLD / 'resource-selection.json': '6b3b7dc81bd82166dab68fea8d8af78a3b3bf8333a768aaf0ebdc81877eead6f',
}


def ceil_divide(a, b):
    assert a >= 0 and b > 0
    return (a + b - 1) // b


def forecast(basis):
    def read(path, digest):
        raw = path.read_bytes()
        assert C['sha'](raw) == digest
        return C['decode'](raw)

    history, previous, selection = [read(k, v) for k, v in PINS.items()]
    assert selection['tree_gib'] == 704 and selection['producer_ram_gib'] == 160
    assert selection['runtime_seconds'] == 21600
    old_positions, positions = basis['strict']['positions'], basis['full']['positions']
    assert (old_positions, positions) == (28173, 34685)
    prev, last = C['PREV'], C['LAST']
    anchor = history['final_guard_anchor']
    slopes = history['projections']
    assert len(slopes) == 9
    for row in slopes:
        assert row['anchor_slot'] + row['observed_slot_gap'] == anchor['parent_slot']
        assert row['anchor_bytes'] + row['growth_bytes'] == anchor['physical_bytes']
    latest = previous['latest_physical_observation']

    def projected(row, slot):
        return row['anchor_bytes'] + ceil_divide(row['growth_bytes'] * (slot-row['anchor_slot']),
                                               row['observed_slot_gap'])

    def metrics(slot):
        return dict(recent_slope=latest['bytes'] + ceil_divide(latest['delta_bytes'] * (slot-latest['slot']),
                                                              latest['delta_slots']),
                    anchored_max=max(projected(r, slot) for r in slopes),
                    proportional_stress=ceil_divide(anchor['physical_bytes'] * (slot-C['BOOT']),
                                                    anchor['parent_slot']-C['BOOT']))

    old = metrics(prev)
    assert old['recent_slope'] == previous['full_successor_latest_slope_bytes']
    assert old['anchored_max'] == previous['historical_anchored_max_bytes']
    # The original report retained whole bytes. Round every new estimate up.
    old_stress = anchor['physical_bytes'] * old_positions // (anchor['parent_slot'] - C['BOOT'])
    assert old_stress == previous['historical_proportional_stress_bytes']
    assert old['proportional_stress'] == old_stress + 1
    current = metrics(last)
    inputs = sum(row['size'] for row in basis['proposed_readonly_bindings'])
    kept = sum(basis[k]['identity']['bytes'] for k in ('original_archive', 'original_manifest'))
    elapsed = basis['prior_history']['producer_elapsed_us']
    predicted = ceil_divide(elapsed * positions, old_positions)
    candidates = []
    sample, evidence = 10 * GIB, 128 << 20
    for cap in (704, 768, 832, 864):
        tree = cap * GIB
        candidates.append(dict(tree_gib=cap, tree_bytes=tree,
                               incremental_home_bytes=tree + sample + evidence,
                               margin_bytes={k: tree-v for k, v in current.items()}))
    return dict(schema='foundation-264-114163221-prospective-budget-v1',
                basis_sha256=C['sha'](C['encode'](basis)),
                sources={str(k.relative_to(HERE.parent)): v for k, v in PINS.items()},
                target=last, bootstrap=C['BOOT'], strict_positions=old_positions, full_positions=positions,
                latest_prior_v3_measurement=latest,
                failed_limit_measurement={k: anchor[k] for k in ('parent_slot', 'physical_bytes')},
                slope_extensions_bytes=[projected(x, last) for x in slopes], tree_forecasts_bytes=current,
                prior_recomputed_ceiling_bytes=old, prior_reported_stress_bytes=old_stress, current_terminal_tree_measurement_used=False,
                previous_limit_bytes=704 * GIB, previous_limit_change_bytes=0,
                producer_elapsed_us=elapsed, producer_estimate_us=predicted,
                prior_runtime_cap_s=selection['runtime_seconds'],
                covered_intervals_only=True, producer_cpu_candidate=list(range(28, 34)),
                guard_cpu_candidate=34, terminal_cpu_candidate=35, excluded_smt_candidate=list(range(92, 100)),
                producer_ram_candidate=160 * GIB, guard_ram=GIB, terminal_ram=2 * GIB,
                startup_scope_ram=512 << 20, swap=0,
                sampling_bytes=sample, evidence_bytes=evidence, candidates=candidates,
                selected_tree_bytes=None, proposed_stress_covering_tree_gib=864,
                existing_inputs_logical_bytes=inputs, existing_inputs_incremental_bytes=0,
                predecessor_strict_objects_logical_bytes=kept, existing_objects_counted_in_filesystem=True,
                new_archive_within_new_tree=True, bootstrap_transfer_bytes=0,
                reclamation_credited_bytes=0, reserved=False, current_fit=False,
                publication_authorized=False, admission_issued=False)
