"""Run the accepted Foundation cycle with corrected epoch 227 and 266 status handling."""
import runpy
import sys
from pathlib import Path
from symtable import symtable

STANDING = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
sys.path.insert(0, str(STANDING))
sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")

import epoch227_98209556_overlap_cadence as accepted
import epoch227_98209556_overlap_cadence_fixed as fixed
import epoch266_115107409_retry_cadence as previous


def checked_cycle():
    release = accepted.checked_release()
    baseline = previous.checked_release()
    raw = previous.CYCLE.read_bytes()
    corrected = fixed.render_cycle(raw, baseline["cycle"]["sha256"])
    old = accepted.CYCLE.read_bytes()
    uncorrected = corrected.replace(
        b"import epoch227_98209556_overlap_cadence as overlap227\n"
        b"    overlap227_release = overlap227.checked_release()",
        b"import epoch227_98209556_overlap_cadence as retained227\n"
        b"    overlap227_release = retained227.checked_release()",
    )
    assert old == uncorrected and corrected != old
    symbols = symtable(corrected.decode(), str(accepted.CYCLE), "exec")
    fleet, = (table for table in symbols.get_children() if table.get_name() == "fleet")
    assert fleet.lookup("retained227").is_global() and fleet.lookup("overlap227").is_local()
    anchor = b"        if e in closed: continue\n        if e == 263 and epoch263_retained_completion.retaining(previous):"
    carry = b"""        if e in closed: continue
        if e == 266 and e not in replays:
            replay_status = retained266_replay_status
            if replay_status.is_file() and previous == ref(replay_status):
                done = bound(previous)
                intent = bound(done['intent'])
                assert done['key'] == 'epoch-266.epoch-status.json'
                assert done['authenticated_exact_byte_readback'] and not intent['publication_authorized']
                assert bound(done['readback']) == bound(intent['payload'])
                wd = out / str(e)
                wd.mkdir(mode=0o700, exist_ok=True)
                if (wd / 'before.json').exists():
                    assert ref(wd / 'before.json')['sha256'] == done['readback']['sha256']
                record(wd / 'completion.json', done)
                continue
        if e == 263 and epoch263_retained_completion.retaining(previous):"""
    assert corrected.count(anchor) == 1
    corrected = corrected.replace(anchor, carry)
    adoption = b"focused_foundation_status.adopt(statuses)\n"
    replay_status = b"""retained266_replay_status = V / 'horizon266-115107409-retry-status-v1/completion.json'
if 266 in statuses and retained266_replay_status.is_file():
    correction = ref(retained266_replay_status)
    completed = bound(correction)
    intent266 = bound(completed['intent'])
    payload266 = bound(intent266['payload'])
    previous266 = bound(statuses[266])
    assert completed['authenticated_exact_byte_readback']
    assert completed['key'] == previous266['key'] == 'epoch-266.epoch-status.json'
    assert bound(completed['readback']) == payload266 and payload266['phase'] == 'replay'
    assert payload266['epoch'] == 266 and not intent266['publication_authorized']
    if bound(intent266['previous']) == previous266:
        statuses[266] = correction
    else:
        assert dt.datetime.fromisoformat(bound(previous266['readback'])['sampled_at_utc']) >= (
            dt.datetime.fromisoformat(payload266['sampled_at_utc'])
        )
"""
    assert corrected.count(adoption) == 1
    return release, corrected.replace(adoption, replay_status + adoption)


def main():
    assert __debug__
    release, corrected = checked_cycle()
    if sys.argv[1:] == ["check"]:
        compile(corrected, str(accepted.CYCLE), "exec")
        return
    assert sys.argv[1:] == ["run"]
    import epoch296_128287189_direct_split_cadence as prior
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import epoch230_99579782_retry_status_cadence as active230
    import seven_status

    incumbent = prior.previous.previous.incumbent_module()
    existing = runpy.run_path(str(incumbent.ENTRY))
    baseline = existing["checked_release"]()
    existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    cycle_path = str(accepted.CYCLE)
    sys.argv[0] = cycle_path
    exec(compile(corrected, cycle_path, "exec"), {
        "__name__": "__main__", "__file__": cycle_path, "__package__": "",
    })


if __name__ == "__main__":
    main()
