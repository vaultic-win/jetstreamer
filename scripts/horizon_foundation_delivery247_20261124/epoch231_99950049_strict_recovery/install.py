"""Install two idle recovery handlers under a new, independently fitted scope.

This script never starts verification or restarts any previous process. The
dispatcher makes its own fresh, locked admission when explicitly invoked.
"""
import json
import os
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/'prepare.py'))
A=B['A']
P=B['P']
STATE=P['state']
RAM=512<<20


def installation_scope(h):
    scope=B['INSTALL'];group='/system.slice/'+scope
    assert Path('/proc/self/cgroup').read_text().strip()=='0::'+group
    assert h['props'](scope,'ActiveState,ControlGroup,MemoryMax,MemorySwapMax')==dict(
        ActiveState='active',ControlGroup=group,MemoryMax=str(RAM),MemorySwapMax='0')


def validate_effective(unit,reference,scope_digest,row):
    assert unit in (P['dispatch'],P['collect'])
    assert row['LoadState']=='loaded' and Path(row['FragmentPath']).resolve()==Path(reference['path'])
    assert (row['ActiveState'],row['MainPID'],row['ControlPID'],row['ControlGroup'],row['Job'])==('inactive','0','0','','')
    assert (row['AllowedCPUs'],row['CPUAffinity'],row['MemoryMax'],row['MemorySwapMax'])==('44','44',str(A['ADMIN_RAM']),'0')
    assert row['CapabilityBoundingSet']==row['AmbientCapabilities']=='cap_dac_override'
    assert (row['ProtectSystem'],row['ProtectHome'],row['PrivateNetwork'],row['NoNewPrivileges'])==('strict','read-only','yes','yes')
    assert (row['Type'],row['RuntimeMaxUSec'],row['TasksMax'],row['KillMode'],row['Restart'])==('exec','4min','64','control-group','no')
    protected=set(A['protected_members'](P));dispatch=unit==P['dispatch']
    if dispatch:protected.update(map(str,(A['OLD'],A['PRODUCTION'],A['PRIOR_STATE'])))
    assert set(row['ReadOnlyPaths'].split())==protected
    assert row['ReadWritePaths']==str(A['V'] if dispatch else STATE)
    argv=f'/usr/bin/python3 -IB {STATE}/verify-private.py '+('dispatch '+scope_digest if dispatch else 'collect')
    assert 'argv[]='+argv+' ;' in row['ExecStart'] and not row['OnSuccess']


def check_owner_set(census):
    assert census['capacity']['checkpoint_227_controller_memory_bytes']==0 and not census['checkpoint_227_controllers']
    assert {A['PRODUCER'],A['WATCHER'],A['GUARD'],A['OLD_UNIT'],P['unit'],P['dispatch'],P['collect']}.isdisjoint(census['owners'])


def standing_fit(census):
    check_owner_set(census)
    fit=A['fresh_fit'](census,A['CPUS']|{A['ADMIN_CPU']},A['RAM']+A['ADMIN_RAM']+RAM,A['EVIDENCE']+2*A['ADMIN_EVIDENCE'])
    assert fit['cpus']==[38,39,40,41,44] and fit['siblings']==[102,103,104,105,108]
    return fit


def main():
    assert os.geteuid()==0 and __debug__ and len(sys.argv)==3
    h=A['helper']();installation_scope(h)
    prepared_ref=dict(path=sys.argv[1],sha256=sys.argv[2]);prepared=A['bound'](prepared_ref)
    assert prepared['schema']=='foundation-epoch231-strict-recovery-prepared-v1' and prepared['sealed'] is True
    assert prepared['installation_performed'] is prepared['worker_started'] is prepared['publication_authorized'] is False
    assert prepared['actor']==A['ref'](STATE/'verify-private.py')
    assert {x.name for x in STATE.iterdir()}=={Path(x).name for x in A['protected_members'](P)}
    release=A['bound'](prepared['verification_release'])
    current=B['make_release'](prepared['compiler_references'])
    # Unrelated commits are admissible only after rehashing all current blobs.
    assert release['source_equivalence']['current_paths']==current['source_equivalence']['current_paths']
    assert release==current|dict(source_equivalence=release['source_equivalence'])
    assert prepared['operator_revision']==release['operator_revision']
    actor=runpy.run_path(str(STATE/'verify-private.py'))
    reference,scope,loaded=actor['load_scope'](P,prepared['scope']['sha256'])
    assert reference==prepared['scope'] and loaded==release
    assert scope==B['scope_for'](prepared['verification_release'],release)
    assert scope['actor']==prepared['actor']
    units=prepared['units']
    assert set(units)=={P['dispatch'],P['collect']}
    templates=B['render'](reference['sha256'])
    for unit,ref in units.items():
        assert ref==A['ref'](STATE/unit) and templates[unit]==(STATE/unit).read_text()
    seal=A['ref'](STATE/'deployment-seal-receipt.json')
    sealed=A['bound'](seal)
    assert sealed['destination']==str(STATE) and sealed['plan_sha256']==prepared['plan']['sha256']
    assert A['bound'](prepared['plan'])['destination']==str(STATE)
    closed=actor['retained'](scope)
    targets={unit:Path('/run/systemd/system')/unit for unit in units}
    fields=('LoadState,FragmentPath,ActiveState,MainPID,ControlPID,ControlGroup,Job,AllowedCPUs,CPUAffinity,'
            'MemoryMax,MemorySwapMax,CapabilityBoundingSet,AmbientCapabilities,ProtectSystem,ProtectHome,PrivateNetwork,'
            'NoNewPrivileges,ReadOnlyPaths,ReadWritePaths,ExecStart,OnSuccess,Type,RuntimeMaxUSec,TasksMax,KillMode,Restart')
    with actor['admission_census'](release) as (census_ref,census):
        assert actor['retained'](scope)==closed
        for unit in (P['unit'],P['dispatch'],P['collect']):
            h['drained'](unit)
            assert h['props'](unit,'LoadState,InvocationID')==dict(LoadState='not-found',InvocationID='')
        assert all(not p.exists() and not p.is_symlink() for p in targets.values())
        fit=standing_fit(census)
        for unit in (P['collect'],P['dispatch']):
            targets[unit].symlink_to(units[unit]['path'])
        A['run']('/usr/bin/systemctl','daemon-reload',timeout=60)
        effective={unit:h['props'](unit,fields) for unit in units}
        for unit,row in effective.items():validate_effective(unit,units[unit],reference['sha256'],row)
        h['drained'](P['unit']); assert actor['retained'](scope)==closed
        receipt=A['immutable'](STATE/'installation.json',dict(schema='foundation-epoch231-strict-recovery-installed-v1',
            prepared=prepared_ref,verification_release=prepared['verification_release'],scope=reference,
            census=census_ref,fit=fit,units=units,effective=effective,original_failure=A['FAILURE'],seal=seal,
            old_attempt_unchanged=True,full_poh_repeated=False,worker_admitted=False,publication_authorized=False))
    print(json.dumps(dict(installation=receipt,root_dispatch=['sudo','-n','/usr/bin/systemctl','start',P['dispatch']])))


if __name__=='__main__':main()
