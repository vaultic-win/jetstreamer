"""Verify the exact E231 fleet correction against accepted V4 inputs without touching running lanes."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/'epoch231_99958116_width_controls/review.py'
assert __debug__ and hashlib.sha256(PRIOR.read_bytes()).hexdigest()=='92643a6107e0e6bdd2bce44964e951e2f25d2d505f077c990aeaa67ba6184a82'
W4=runpy.run_path(str(PRIOR))
for key in ('read','sha','ref','pinned','git','encode','leaves','blobs','preflight_document',
            'ENV_KEY','PREFLIGHT','PROJECT','V','A','ACTUAL_PREFLIGHT','old','W','OLD','OLD_TREE',
            'FLEET_REGISTRY_SHA','kit_for','donor','RELEASE','RELEASE_SHA','ORIGINAL','bound'):
    globals()[key]=W4[key]

BASE=A/'231-99958116-fleet-repair-v1029-dec13-v1'
STEM='horizon'+BASE.name
TREE=W/'foundation231-fleet-repair-private-v1029-dec13'
PUBLIC='866214bb4a06980bc8ea5678fd841c0039dffaaa'
FILE='jetstreamer-r2/src/fleet.rs'
FILE_SHA='0e2369c89b3b77de2d211cbc834f0acc3e7d4c63eb82b46813f007082970b968'
TEST='fleet::tests::actual_epoch231_v4_launch_registration_and_raw_units_are_bound'
REPORT=ref(Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1028/completion.json'),
           '7380e6cd5fc55a51f54cda1e72e3a77094e17e25a30e0460dfe5bf7aff801ba5')
OBS=ref(Path('/home/ubuntu/.codex/diagnostics/horizon-resume-observer-20261120-v1029.json'),
           '1c655f338397280daa7e6e97d38943445eb2ceeed0a97384345c41749d94df5f')
PLAN=ref(Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1029/fleet-plan.json'),
           'a1b37541f5e7e46d45773fb9fb891a24bf7199642470579a2d64b755cd79ef78')
REG=ref(V/'horizon231-99958116-retained-runtime-dec12-v1/cadence-registration.json',
           '7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8')
BUILD='85fa3dbd0ad1e6f2a994aebef7b48807a3f5eeac'
RESTORED='924314b715b14902c5f5b78f556b8121f74b1919'
FOCUSED='jetstreamer-r2/src/fleet/focused_foundation.rs'
ALIASES={FILE:'jetstreamer-r2/src/fleet_launch231_v1029.rs',FOCUSED:'jetstreamer-r2/src/fleet/focused_foundation_launch231_v1029.rs'}
OLD_HASH={FILE:FILE_SHA,FOCUSED:'e2b69621a0deafe4dbd92bc72c1f658c10737f6e97c81a6bb9105bc3be5c1349'}
REPAIRED={'jetstreamer-r2/src/fleet.rs': '4006d65b880b2adbf633608b98f50b51269130b146ca86dd50b9c00dbcec5eb7', 'jetstreamer-r2/src/fleet/focused_foundation.rs': '6e0b0b6df6cb58e6ee5dc915929283fc5c229978254e3621167347c7678e3275'}
ADDED={'jetstreamer-r2/src/fleet_launch231_v1029.rs': '4006d65b880b2adbf633608b98f50b51269130b146ca86dd50b9c00dbcec5eb7', 'jetstreamer-r2/src/fleet/focused_foundation_launch231_v1029.rs': '6e0b0b6df6cb58e6ee5dc915929283fc5c229978254e3621167347c7678e3275'}

def authenticated():
    c=bound(REPORT)
    assert c['controls']=={k:ref(kit_for(k)/'accepted-build.json',v[0]) for k,v in W4['INPUTS'].items()}
    assert bound(c['configuration'])['after231_dispatches']['review']['release']==ref(RELEASE,RELEASE_SHA)
    path=Path(OBS["path"]);st=path.lstat()
    assert path.resolve()==path and st.st_uid==0 and st.st_nlink==1 and st.st_mode&0o7777 in (0o600,0o400)
    raw=path.read_bytes();assert sha(raw)==OBS["sha256"]
    obs=json.loads(raw)
    cad=obs['cadence']
    assert dict(path=cad['previous_sample'],sha256=cad['previous_sample_sha256'])==c['observer']
    assert cad['previous_sample_recorded_at_utc']=='2026-12-13T03:18:02Z' and cad['minimum_interval_seconds']==1800
    assert cad['observed_interval_seconds']==1855 and obs['recorded_at_utc']=='2026-12-13T03:48:57Z'
    assert cad['routine_minimum_interval_enforced'] is True and cad['next_routine_observation_not_before_utc']=='2026-12-13T04:18:57Z'
    plan=bound(PLAN);assert plan['observer']==OBS
    row,=[x for x in plan['diagnostics'] if x['epoch']==231]
    doc=bound(REG)
    assert row['launch_receipt']==REG and row['invocation_id']==doc['invocation_id']=='14166ff3fae64a5ebde694fc14d613bf'
    assert row['unit']==doc['unit'] and row['scratch_path']==doc['run_root']
    assert doc['main_pid']==835932 and doc['process_start_ticks']==26318912
    assert doc['diagnostic_only'] and not doc['canonical_epoch_publication_authorized']
    return dict(last_accepted=REPORT,failed_cut_observer=OBS,plan=PLAN,diagnostic_231=row,next_cut=cad['next_routine_observation_not_before_utc'],
                new_report_accepted=False)

def translated(mapping):
    result=mapping.copy()
    for name in ALIASES.keys() & result.keys():
        assert result[name]==OLD_HASH[name]
        result[name]=REPAIRED[name]
    return result

def compare_compiled(k,donor,result,revision):
    assert k=='fleet' and result['source_revision']==revision==BUILD and donor['source_revision']==ORIGINAL
    assert len(donor['source_hashes'])==712 and result['source_hashes']==translated(donor['source_hashes'])
    field=leaves(k)
    assert result[field]=={name:translated(m) for name,m in donor[field].items()}
    assert set().union(*(m.keys() for m in result[field].values()))==set(result['source_hashes'])
    assert result[field]['libhorizon_singleton211_launch.d']==donor[field]['libhorizon_singleton211_launch.d']
    assert set(result['additional_exact_tests'])==set(donor['additional_exact_tests'])|{TEST}

def review(online=False):
    history,maps,published=W4['previous']()
    evidence=authenticated()
    assert git(TREE,'rev-parse','HEAD').decode().strip()==BUILD and not git(TREE,'status','--porcelain')
    assert git(TREE,'show','-s','--format=%P',BUILD).decode().split()==[ORIGINAL]
    assert git(TREE,'diff','--name-status','--no-renames',ORIGINAL,BUILD).decode().splitlines()==sorted('M\t'+name for name in ALIASES)
    assert git(TREE,'show','-s','--format=%P',RESTORED).decode().split()==[PUBLIC,'d3708687efbf4b50a193e3b130a443783f49f407']
    assert git(TREE,'show','-s','--format=%P','d3708687efbf4b50a193e3b130a443783f49f407').decode().split()==[BUILD]
    adds=sorted(git(TREE,'diff','--name-status','--no-renames',PUBLIC,RESTORED).decode().splitlines())
    assert adds==sorted('A\t'+name for name in ADDED)
    for name,alias in ALIASES.items():
        repaired=git(TREE,'show',BUILD+':'+name)
        assert ADDED[alias]==REPAIRED[name]==sha(repaired) and repaired==git(TREE,'show',RESTORED+':'+alias)
    repaired=git(TREE,'show',BUILD+':'+FILE)
    assert ('fn '+TEST.split('::')[-1]+'()').encode() in repaired and REG["sha256"].encode() in repaired
    assert len(maps)==878 and len(published)==922 and blobs(TREE,BUILD,maps,True)==translated(maps)
    assert published[FILE]==FILE_SHA
    public={**published,**ADDED}
    assert blobs(TREE,RESTORED,public)==public
    if online:
        operator=HERE.parents[2]
        assert not git(operator,'status','--porcelain')
        revision=git(operator,'rev-parse','HEAD').decode().strip()
        tip=git(TREE,'rev-parse','origin/account-updates').decode().strip()
        for commit in (RESTORED,BUILD,revision):
            git(TREE,'merge-base','--is-ancestor',commit,tip)
        assert not git(TREE,'diff','--name-only','--no-renames','--diff-filter=DMRTUXB',PUBLIC,tip)
        assert blobs(TREE,tip,public)==public
        operators=[str(f.relative_to(operator)) for f in HERE.glob('*.py')]
        assert len(operators)>=2 and blobs(operator,revision,operators,True)==blobs(TREE,tip,operators)
    return dict(schema='foundation-231-99958116-v1029-fleet-repair-review-v1',history=history,build=BUILD,
        restored=RESTORED,aliases=ALIASES,added=ADDED,preflight=preflight_document(ACTUAL_PREFLIGHT),report=evidence,
        selectors={'fleet':[{'name':TEST,'ignored':True}]},active_inputs=len(maps),published_paths=len(public),
        retained_native=history['donors']['native'],publication_authorized=False)

def reconcile(census,fit,report):
    # Fresh fit only. The last accepted 1028 reference and the actual failed
    # 1029 observation have distinct roles and neither substitutes for the other.
    path=HERE.parent/'epoch227_98265248_guard/capacity.py'
    assert sha(path.read_bytes())=='8afd4d87b1fadcf4dc6600e9c0221cab505286f19ed38496e20f55875e911fcc'
    m=runpy.run_path(str(path))
    assert report==authenticated() and census['completion']==REPORT
    assert census['active_hourly_231_registration']==REG
    assert m['NATIVE']==ref(RELEASE,RELEASE_SHA)
    m['reconcile'](census,fit,REPORT,bound,{8,9,10,11},6<<30,128<<20,REG['sha256'])
