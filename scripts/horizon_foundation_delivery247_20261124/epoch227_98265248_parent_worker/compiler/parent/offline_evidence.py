"""Check the named historical JSON records without opening any cache or executable."""
from copy import deepcopy
from datetime import datetime,timedelta
import json
import os
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
H=runpy.run_path(str(HERE.parent/'history.py'))
Q=H['Q']
PRIOR=Q['pin'](Q['DIAGNOSTICS']/'horizon-foundation-seven-lane-v1022/completion.json',
               '69dff5d4a26e52045e3348bdd8f9d32e00e94e6fa9a973b72a11cc90c550cd0b')


def versions():
    """Use the actual v1022 report as the fixture for two later, simulated report numbers."""
    doc=Q['bound'](PRIOR)
    obs=Q['bound'](doc['observer'])
    fleet=Q['bound'](doc['fleet'])
    cfg=Q['bound'](doc['configuration'])
    plan=Q['bound'](Q['pin'](fleet['plan'],fleet['plan_sha256']))
    time=datetime.fromisoformat(obs['recorded_at_utc'].replace('Z','+00:00'))
    actual=Q['report'](PRIOR,Q['ACCEPTED'],time.timestamp()+1)
    assert actual==obs['cadence']['next_routine_observation_not_before_utc']
    old_bound=Q['bound']
    table={r['path']:(r,old_bound(r)) for r in (*Q['REGISTRATIONS'].values(),Q['CLOSED229'])}

    def test_version(number):
        new=Q['DIAGNOSTICS']/f'horizon-foundation-seven-lane-v{number}'
        date=time+timedelta(minutes=(number-1022)*30)
        elapsed=date.timestamp()
        stamp=lambda d:d.isoformat().replace('+00:00','Z')
        simulated=deepcopy(obs)
        simulated['recorded_at_utc']=stamp(date)
        simulated['cadence']['next_routine_observation_not_before_utc']=stamp(date+timedelta(minutes=30))
        def add(path,body):
            link=Q['pin'](path,H['sha'](json.dumps(body,sort_keys=True).encode()))
            table[str(path)]=link,body
            return link
        observer=add(Q['DIAGNOSTICS']/f'horizon-resume-observer-20261120-v{number}.json',simulated)
        conf=add(new/'reporting-config.json',cfg)
        plan_ref=add(new/'fleet-plan.json',dict(plan,observer=observer,output=str(new/'fleet.json')))
        ft=add(new/'fleet.json',dict(fleet,plan=plan_ref['path'],plan_sha256=plan_ref['sha256'],
                observer_receipt=observer['path'],observer_sha256=observer['sha256'],sampled_at_utc=stamp(date)))
        replay=add(new/'completion.json',dict(doc,configuration=conf,observer=observer,fleet=ft))
        def fixture(reference):
            given,value=table[reference['path']]
            assert given==reference
            return value
        functions=Q['report'].__globals__
        assert functions['bound'] is old_bound
        functions['bound']=fixture
        try:
            assert Q['report'](replay,Q['ACCEPTED'],elapsed+1)==simulated['cadence']['next_routine_observation_not_before_utc']
            for controls,now in ((Q['PRIOR_ACCEPTED'],elapsed+1),(Q['ACCEPTED'],elapsed-1),(Q['ACCEPTED'],elapsed+1800)):
                try:Q['report'](replay,controls,now)
                except AssertionError:pass
                else:raise AssertionError('stale or foreign completion accepted')
        finally:
            functions['bound']=old_bound
    test_version(1023)
    test_version(1024)
    return dict(actual=PRIOR,actual_deadline=actual,synthetic_versions=[1023,1024],actual_future_observation=False)


def historical():
    # All references are small, immutable metadata linked from the two exact accepted builds.
    worker=Q['bound'](H['WORKER'])
    prior=json.loads((H['OP']/H['OLD_PACKET']/'qualification-plan.json').read_bytes())
    gate=runpy.run_path(str(HERE.parent/'worker/source_gate.py'))
    gate['donor_checks'](worker,prior)
    donor=Q['bound'](H['PARENT'])
    records={H['PARENT']['path']:donor}
    refs={H['PARENT']['path']:H['PARENT']}
    for name in ('admission','launch','build','source','source_manifest','original_target_custody'):
        r=donor[name]
        assert r['path'].endswith('.json') and Path(r['path']).parent.is_relative_to(Path(H['PARENT']['path']).parent)
        refs[r['path']]=r
        records[r['path']]=Q['bound'](r)
    def load(reference):
        assert reference==refs[reference['path']]
        return records[reference['path']]
    assert donor['worker']==worker['artifact'] and donor['boot_id']==worker['boot_id']==H['BOOT']
    original=Path(H['PARENT']['path']).parent/'controls/recipe.json'
    template=json.loads((H['OP']/H['OLD_PARENT']/'recipe-template.json').read_bytes())
    def check_template(path):
        assert path==original
        return template
    def historical_link(reference):
        assert reference in (donor['parent'],donor['worker'])
    def historical_cursor(unit,iid,cursor,boot):
        assert (unit,iid,cursor,boot)==tuple(donor[k] for k in ('unit','invocation','pid1_success_cursor','boot_id'))
    inspect=runpy.run_path(str(HERE/'donor.py'))['inspect_donor']
    common=dict(M,bound=load,read=check_template,file=historical_link,current_boot=lambda:H['BOOT'],success=historical_cursor)
    assert inspect(H['PARENT'],common)==donor
    for field,bad in [('target_image_postexit_allocated_bytes',5494366208),('worker',donor['parent']),('tests',{}),
                      ('cgroup_drained',False),('mount_drained',False),('publication_authorized',True),
                      ('locked_registry_packages',1170),('image_filesystem_uuid',M['IMAGE_UUID'])]:
        records[H['PARENT']['path']]=dict(donor,**{field:bad})
        try:inspect(H['PARENT'],common)
        except AssertionError:pass
        else:raise AssertionError('accepted altered donor '+field)
    records[H['PARENT']['path']]=donor
    return dict(worker=H['WORKER'],parent=H['PARENT'],source_files=len(load(donor['source_manifest'])['parent_sources']),
                tests=[worker['tests_passed'],len(donor['tests'])],mutations_rejected=8,
                historical_cursor_compared_only=True,artifact_files_opened=False,cache_checked=False)


def prefix():
    review=runpy.run_path(str(H['OP']/H['SOURCE']/'retained/review_includes.py'))
    files=review['render']()
    for name,data in files.items():
        assert data==(H['OP']/H['INCLUDES']/name).read_bytes()==(H['TREE']/H['INCLUDES']/name).read_bytes()
    packet=json.loads((HERE.parent/'source-preparation.json').read_bytes())
    r=packet['prospect']
    prospect=review['B']['obj'](r,Path(r['path']))
    fields=prospect['successor_positions']
    assert [fields[k] for k in ('first','last','positions','blocks','skips','indexed_bytes','rpc_page_count')]==[98257606,98265248,7643,7100,543,5881632619,20]
    assert all(prospect['retained'][k]==v for k,v in packet['full'].items())
    assert prospect['headers']['98265248']['blockhash']==packet['new_segment']['terminal_blockhash']
    assert prospect['retained']['bootstrap']['path']==M['C']['SNAPSHOT']
    assert packet['observed_checkpoints']==json.loads(files['retained_98265248-checkpoints.json'])
    return dict(generated_files={n:H['sha'](data) for n,data in files.items()},
       raw_end=packet['previous_raw_end'],prospect=r,archive_checked=False,bootstrap_checked=False)


if __name__=='__main__':
    assert __debug__ and os.geteuid()==0
    if sys.argv[1:]==['review']:
        print(json.dumps(dict(history=historical(),prefix=prefix(),cadence=versions()),sort_keys=True))
    elif sys.argv[1:]==['group']:
        old=Q['bound'](H['PARENT'])
        print(json.dumps(Q['bound'](old['source_manifest'])))
    else:
        raise SystemExit('review or group required')
