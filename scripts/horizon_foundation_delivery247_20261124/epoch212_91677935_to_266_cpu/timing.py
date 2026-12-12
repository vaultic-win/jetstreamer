"""Read the retained v1005 routine records and estimate timing. No live clock or service access."""
from datetime import datetime,timedelta
import hashlib
import json
from pathlib import Path
import stat

CUT=Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1005')
AUDIT=Path('/var/lib/jetstreamer/horizon-foundation-r2-periodic-status-v1/20261212T152356Z-v1005')
TARGET=91677935


def load(path,digest):
    path=Path(path)
    s=path.lstat()
    assert path.resolve()==path and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    return json.loads(raw)


def bound(ref):
    return load(ref['path'],ref['sha256'])


def estimate():
    assert __debug__
    c=load(CUT/'completion.json','10c1b7140b90db473cc7dd56849beffec91160652cc03a44287a480b57f289e6')
    r=load(AUDIT/'board-recovery-completion.json','abfa04e2fc205e3660160f51b52ffaa5a2bd6783768a1d997ad29afa24b53c5f')
    a=bound(r['original_audit'])
    assert a['refreshed']==r['refreshed'] and not r['inactive_or_unresolved']
    assert a['accepted_fleet']==r['accepted_fleet']==c['fleet']
    obs,fleet,board=bound(c['observer']),bound(c['fleet']),bound(r['dashboard'])
    assert obs['cadence']['observation_reason']=='routine'
    assert board['revision']==778 and board['accepted_fleet']==c['fleet'] and board['native_observer']==c['observer']
    assert board['measurements']==bound(a['dashboard'])['measurements']
    assert fleet['observer_sha256']==c['observer']['sha256']
    status=bound(r['refreshed']['212']['completion'])
    assert status['authenticated_exact_byte_readback'] and not status['sidecar_race_detected']
    document=bound(status['readback'])
    assert document['epoch']==212 and document['phase']=='replay'
    assert document['sampled_at_utc']==obs['recorded_at_utc']==fleet['sampled_at_utc']=='2026-12-12T15:23:56Z'
    sample=datetime.fromisoformat(obs['recorded_at_utc'])
    assert sample==datetime.fromisoformat(board['sampled_at'])
    m=board['measurements']['212']
    producer,=[row for row in fleet['active'] if row['epoch']==212]
    assert producer['launch_receipt_sha256']==m['launch']['sha256']=='59069e235162f889ebfd4c89349137520ea6dcd5f16bd80f6ec7b0fe03c8d3b6'
    assert producer['producer']['InvocationID']==m['invocation_id']=='024f341b6d3f4cd8a813d94616f2e1c8'
    elapsed=(m['last_observed_us']-m['first_observed_us'])/1e6
    assert elapsed==45.002501 and m['last_observed_us']<=sample.timestamp()*1e6
    remaining=TARGET-m['last_slot']
    measured=(m['last_slot']-m['first_slot'])/elapsed
    assert remaining==17645 and abs(measured-m['measured_slots_per_second'])<1e-6
    def eta(rate):
        return (sample+timedelta(seconds=remaining/rate)).isoformat()
    assert eta(measured)==m['checkpoint_eta']
    recommended=datetime.fromisoformat('2026-12-12T16:30:00+00:00')
    return dict(sample=obs['recorded_at_utc'],registration=m['launch'],producer=m['invocation_id'],
                first=m['first_slot'],last=m['last_slot'],elapsed=elapsed,remaining=remaining,
                measured=measured,checkpoint_eta=m['checkpoint_eta'],reported=m['reported_slots_per_second'],
                reported_rate_projection=eta(m['reported_slots_per_second']),recommend_before=recommended.isoformat(),
                rate_to_reach_then=remaining/(recommended-sample).total_seconds(),
                guaranteed_deadline=False,live_check=False,admission=False,
                dashboard=r['dashboard'],fleet=c['fleet'],readback=status['readback'])


if __name__=='__main__':
    print(json.dumps(estimate(),sort_keys=True,indent=2))
