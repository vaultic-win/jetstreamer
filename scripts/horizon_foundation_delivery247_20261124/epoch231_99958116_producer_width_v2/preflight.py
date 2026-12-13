"""Recompute the genuine actor acceptance before each production admission."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];R=runpy.run_path(str(T['PRODUCTION']/'rehearsal.py'));need=C['need']
FRESH=C['ref']('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-next-99958116-gcs-v1020.json',
'ef8362ca30698df516f5a365e4bbb74601a1d19928a251e522f6a8276f2d97dd')
def qualify(acceptance_ref,readfn):
    accepted=readfn(acceptance_ref)
    if 'metadata_projection' in accepted:
        schema=accepted['metadata_projection']['schema']
        assert schema in ('foundation-231-actor-metadata-projection-v2','foundation-231-actor-metadata-projection-v3')
        module='projection_v3.py' if schema.endswith('-v3') else 'projection.py'
        readfn=runpy.run_path(str(HERE/module))['mapped_reader'](accepted,readfn)
    e=accepted['execution_evidence']
    need(set(e)=={'scope','attempt','stderr','terminal','drain','guard_samples','source_containment'}, 'complete independent actor evidence')
    scope=readfn(e['scope']);observed=readfn(e['attempt']);stderr=readfn(e['stderr'],binary=True)
    terminal=readfn(e['terminal']);drain=readfn(e['drain']);guards=[readfn(r) for r in e['guard_samples']]
    profile=readfn(C['PROFILE']);admission=readfn(scope['admission'])
    R['authority'](scope,admission,readfn(R['PARENT_VIEW']),readfn(R['REJECTION_SOURCE']),profile)
    expected=R['finish'](e['scope'],scope,observed,stderr,terminal,drain,guards)
    need(all(accepted[k]==v for k,v in expected.items()), 'acceptance differs from actual independently collected evidence')
    source=readfn(e['source_containment'])
    need(admission['source_containment']==e['source_containment'] and source['profile']==C['PROFILE']
         and source['actor']==accepted['actor'] and source['publication_authorized'] is False, 'actual admitted source provenance')
    fresh=readfn(FRESH)
    need(fresh['matched'] is True and fresh['metadata_only'] is True and fresh['prior']==profile['source'], 'fresh exact terminal identity')
    need(fresh['observed']==fresh['expected'] and fresh['observed']['generation']=='1633715442173132'
         and fresh['observed']['size']==10297474046, 'terminal generation/length')
    preflight=dict(schema='foundation-231-99958116-production-preflight-v1',profile=C['PROFILE'],
        production_namespace_qualification=acceptance_ref,
        terminal_metadata=C['ref'](C['STATE']/'fresh-terminal-metadata.json',FRESH['sha256']),
        replay_admitted=False,publication_authorized=False)
    for key in ('parent_confirmation','workerless_fixture','zero_frame_eof_fixture','namespace_scope','predecessor_terminal','predecessor_composite'):
        preflight[key]=profile[key];readfn(profile[key])
    return preflight,accepted,source
