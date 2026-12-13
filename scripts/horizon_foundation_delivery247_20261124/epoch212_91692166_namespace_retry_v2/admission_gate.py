"""V2 namespace admission uses the exact inhibited E212 and active E264 report."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
J=runpy.run_path(str(HERE/'joint.py'))
B,Q=J['B'],J['Q']
F=runpy.run_path(str(HERE/'fit.py'))


def request_fields(refs,report,read):
    assert refs==J['arguments'](*J['ACTUAL'],completion253=refs['staged'].get('completion',{}).get('sha256'))
    J['historical_failure'](read)
    J['report_lineage'](report,read)
    document=read(refs['qualified'])
    assert document['private']==J['S']['PRIVATE'] and document['restored']==J['S']['RESTORED']
    binds=document['scope_bindings']
    release=read(binds['roster_release'])
    assert release['source_revision']==document['private'] and release['build']==binds['native']
    complete=read(report)
    assert complete['controls']=={r:binds[r] for r in J['S']['ROLES']}
    cfg=read(complete['configuration'])
    checked=cfg['joint_91692166']['review']
    result=dict(proof=checked['proof'],builds={k:read(binds[k]) for k in J['S']['ROLES']})
    hand=read(refs['handoff'])
    J['activation'](cfg,refs,binds,result,checked['264']['report'],hand,J['failed_inert'](hand,read))
    return binds['roster_release']


def locked(census,kit,pair,ops):
    assert ops['CPUS']=={20,21} and ops['MEMORY']==7<<29 and ops['DISK']==512<<20
    assert kit in ops['KITS'].values()
    charge=(ops['CPUS'],ops['MEMORY'],ops['DISK'])
    actual=F['live'](census,kit,*charge)
    return J['check_fit'](census,actual,pair['report'],ops['bound'],*charge,pair,ops['props'])


def history(pair,census,fit,refs,report,read,ops):
    """Verify captured facts. Do not confuse a historical census with fresh admission."""
    complete=read(report)
    cfg=read(complete['configuration'])
    review=cfg['joint_91692166']['review']
    sampled=Q['timestamp'](read(complete['observer'])['recorded_at_utc'])
    old=pair['original']
    assert Q['references'](old)==J['OLD'] and Q['activation_proof'](old,J['OLD'],report,read)
    tip=J['hex_id'](old['checked_source'],40)
    binds=read(refs['qualified'])['scope_bindings']
    hand=read(refs['handoff'])
    failed=J['failed_inert'](hand,read)
    proof=dict(review['proof'],checked_tip=tip)
    result=dict(proof=proof,builds={k:read(binds[k]) for k in J['S']['ROLES']})
    verified=J['report_fields'](report,refs,binds,result,review['264']['report'],hand,failed,read,sampled)
    assert pair==dict(verified,report=report,activation=refs,original=old,
        staged253=B['controls253'](refs['staged'],read),scope_bindings=binds,proof=proof,
        roster=read(binds['roster_release'])['roster'],inhibited_212=failed,drain_212=J['PROOF'],
        failed_invocation=J['IID'],publication_authorized=False)
    assert not census.get('active_hourly_212_registration')
    assert not {J['UNIT'],*J['IDLE']}.intersection(census['owners'])
    assert not {J['UNIT'],*J['IDLE']}.intersection(census['verification_handoffs'])
    assert not any(r['unit']==J['GUARD']+'.service' for r in census['periodic_guards'].values())
    Q['stage264'](census,J['OLD']['registration'],read)
    B['stage253'](census,dict(J['OLD'],staged=refs['staged']),read)
    assert J['P']['reconcile'](census,fit,report,read,ops['CPUS'],ops['MEMORY'],ops['DISK'])==fit
