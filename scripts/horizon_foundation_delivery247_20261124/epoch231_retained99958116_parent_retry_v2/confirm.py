"""Confirm the independent parent readback scope has physically drained."""
import json,os,runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;M=runpy.run_path(str(HERE/'common.py'));KIT=M['KIT']
def main():
    assert __debug__ and os.geteuid()==0 and HERE==M['CONTROL'] and len(sys.argv)==2
    reference=dict(path=str(KIT/'verified-drain.json'),sha256=sys.argv[1]);d=M['bound'](reference);a=M['bound'](d['postexit_admission'])
    unit='foundation231-99958116-parent-readback-dec13-v2.scope';assert a['unit']==unit
    iid=a['owner']['InvocationID'];assert iid
    events=[json.loads(x) for x in M['run']('journalctl','-b','-u',unit,'-o','json','--no-pager').splitlines()]
    closed=[e for e in events if e.get('_PID')=='1' and e.get('INVOCATION_ID')==iid and e.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(closed)==1
    M['success'](unit,iid,closed[0]['__CURSOR'],a['boot_id'])
    assert d['cgroup_drained'] is d['mount_drained'] is True and d['exact_runtime_namespace_preflight_pending'] is True
    assert d['replay_admitted'] is d['publication_authorized'] is d['causal_bank_test_run'] is False
    receipt=dict(schema='foundation-231-99958116-parent-qualified-v1',verified_drain=reference,readback_admission=d['postexit_admission'],readback_unit=unit,readback_invocation=iid,readback_pid1_success=closed[0]['__CURSOR'],parent=d['parent'],worker=d['worker'],source_revision=d['source_revision'],physical_readback_scope_drained=True,replay_admitted=False,publication_authorized=False)
    print(json.dumps(M['save'](KIT/'qualified-parent.json',receipt)))
if __name__=='__main__':main()
