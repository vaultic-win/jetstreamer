"""Bind the service interruption to E212's first attempt, with no reuse or success credit."""
from pathlib import Path
import os
from datetime import datetime
import re
import runpy

V=Path('/var/lib/jetstreamer')
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/incident-063016-v1034-dec13-v1')
OLD=V/'horizon212-91692166-parent-build-dec13-v1'
OLD_IMAGE=V/'horizon212-91692166-cargo-clone-dec13-v1/target.raw'
NEXT_IMAGE=V/'horizon212-91692166-cargo-clone-dec13-v2/target.raw'
OLD_UNIT='qa-foundation-212-91692166-parent-build-dec13-v1.service'
OLD_SCOPE='foundation212-91692166-cache-copy-v1.scope'
OLD_COPY_IID='37f94922c1934129862dfb4cf5bc96d1'
BOOT='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
ORIGINAL='f2e5d8235ae049518a26567d52c054e7'
REPLACEMENT='6df08ea80cb1423aaf282f593b5cd177'
REVISION='eb39c3bc71b91e0bb142877af5dddec4f6cba830'


def pin(path,sha):
    assert path.is_absolute() and re.fullmatch('[0-9a-f]{64}',sha) and int(sha,16)
    return dict(path=str(path),sha256=sha)


INCIDENT=pin(AUDIT/'incident.json','1cc08ae9f5f302c5aa4f695cb37a2f4acf7c1efe3f09b7f82992e9d2fe739872')
GUARDS=pin(AUDIT/'orphan-guards-drain.json','63c6c51c787aa9f6da5bb13c40f38faa4f0313c9391ac92636a83e8fe6154284')
CUT=pin(Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1034/completion.json'),
        '36697b413a697d635e4c305bd59b9338c58a2bf5db8aaa3b2a38d37ba93a0df9')
LAUNCH=pin(OLD/'launch.json','bad5858265f7ab542459aa0a6c63869afc0cc2a7fc9e0a52c06b603d87fc3a5f')
ADMISSION=pin(OLD/'admission.json','1356748789f53a44feab6529888b995b747c4a9a04dc34564d297a4b5ef89e79')
CUSTODY=pin(OLD_IMAGE.parent/'custody.json','57445a28a14d313d7afb0538c983da1eba7f77e523428cc5532c760852cf6f0c')
DONOR=pin(V/'horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json',
          'ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07')
REGISTRY={
  '212':OLD_UNIT,
  '227':'horizon-qualify-227-v1625-checkpoint-retained-98265248-v1.service',
  '229':'horizon-qualify-229-99001853-retained-disk-v1.service',
  '231':'horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service',
  '253':'horizon-upload-253-current-reader-v1.service'}
DISPATCHES={
  '227':'foundation-227-98265248-private-verification-dispatch-v1.service',
  '229':'foundation-229-99001853-retained-verification-dispatch-v1.service',
  '231':'foundation-231-99958116-retained-verification-dispatch-v1.service'}
PROTECTION={
  '227':'horizon-227-checkpoint-98265248-retained-protective-v1',
  '229':'horizon-229-99001853-retained-disk-protective-v1',
  '231':'horizon-231-99958116-retained-protective-dec12-v1'}
WATCHERS={
  '227':'qa-227-checkpoint-98265248-retained-controller-v1.service',
  '229':'epoch229-99001853-retained-disk-terminal-v1.service',
  '231':'epoch231-99958116-retained-terminal-dec12-v1.service'}
EXTRA={
  'foundation-227-98265248-private-overlap-dispatch-v1.service',
  'qa-foundation-227-98265248-private-verification-v1.service',
  'qa-foundation-227-98265248-private-overlap-v1.service',
  'foundation-227-98265248-private-verification-collect-v1.service',
  'foundation-227-98265248-private-overlap-collect-v1.service',
  'qa-foundation-229-99001853-retained-private-verification-v1.service',
  'foundation-229-99001853-retained-verification-collect-v1.service',
  'foundation-229-99001853-retained-strict-prefix-v1.service',
  'qa-foundation-231-99958116-retained-private-verification-v1.service',
  'foundation-231-99958116-retained-verification-collect-v1.service'}
INTERRUPTED=EXTRA|set(REGISTRY.values())|set(DISPATCHES.values())|set(WATCHERS.values())|{
    name+suffix for name in PROTECTION.values() for suffix in ('.service','.timer')}


def idle(row,unit):
    assert row['Id']==unit and row['ActiveState'] in ('failed','inactive')
    assert row['Job']==''
    if unit.endswith('.service'):
        assert row['MainPID']==row['ControlPID']=='0' and row['ControlGroup']==''


def journal(events,unit,iid):
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert len(events)>=2 and len({e['__CURSOR'] for e in events})==len(events)
    for event in events:
        assert event['_BOOT_ID']==BOOT.replace('-','') and event['_PID']=='1'
        assert event['UNIT']==unit and event['INVOCATION_ID']==iid and event['__CURSOR']
    stamps=[int(e['__MONOTONIC_TIMESTAMP']) for e in events]
    assert stamps==sorted(stamps) and stamps[0]>0


def failed(row,unit,iid,events):
    idle(row,unit)
    assert row['ActiveState']=='failed' and row['InvocationID']==iid
    assert row['ExecMainCode']==row['ExecMainStatus']=='1' and row['Result']=='exit-code'
    journal(events,unit,iid)
    assert any(e['message'].endswith('code=exited, status=1/FAILURE') for e in events)
    assert any(e['message'].endswith("Failed with result 'exit-code'.") for e in events)


def restarted(row,unit):
    assert row['unit']==unit and row['physically_drained'] is True
    assert row['original_iid']!=row['replacement_iid'] and row['original_pid']>1
    events=row['original_stop']
    journal(events,unit,row['original_iid'])
    assert any(e['message'].startswith('Stopping '+unit) for e in events)
    assert any(e['message'].startswith('Stopped '+unit) for e in events)
    # A manual stop also produces a PID1 deactivation message. Never accept it as a build.
    failed(row['exit_properties'],unit,row['replacement_iid'],row['replacement_exit'])
    assert int(events[-1]['__MONOTONIC_TIMESTAMP'])<=int(row['replacement_exit'][0]['__MONOTONIC_TIMESTAMP'])


def history(read):
    data=read(INCIDENT)
    assert data['schema']=='foundation-unattended-restart-20261213-v1'
    assert data['boot_id']==BOOT and data['predecessor']==CUT and data['guard_drain']==GUARDS
    assert data['fleet']==read(CUT)['fleet'] and data['all_interrupted_drained'] is True
    assert data['verification_accepted'] is data['publication_authorized'] is False and data['reclaimed_bytes']==0
    command=data['upgrade_command'].split()
    assert command[:2]==['systemctl','restart'] and set(REGISTRY.values())<=set(command[2:])
    orphan=read(GUARDS)
    assert orphan['boot_id']==BOOT and orphan['production_authorized'] is False
    assert set(orphan['guards'])=={'229','231'}
    rows=data['epochs']
    assert rows.keys()==REGISTRY.keys()
    for label,unit in REGISTRY.items():
        r=rows[label]
        assert str(r['epoch'])==label and r['publication_authorized'] is False
        restarted(r,unit)
        if label in DISPATCHES:
            assert r['guard_drained'] is True
            idle(r['timer_exit'],PROTECTION[label]+'.timer')
            idle(r['guard_exit'],PROTECTION[label]+'.service')
            dispatch=r['dispatch']
            assert dispatch['unit']==DISPATCHES[label]
            failed(dispatch['exit_properties'],dispatch['unit'],dispatch['invocation_id'],dispatch['journal'])
            if label=='227':
                controller=r['controller']
                idle(controller['exit_properties'],WATCHERS[label])
                journal(controller['journal'],WATCHERS[label],controller['exit_properties']['InvocationID'])
            else:
                watched=orphan['guards'][label]
                assert watched['registration']==r['registration'] and watched['producer']==r['exit_properties']
                assert watched['guard_after']==r['guard_exit']
                idle(watched['timer_after'],PROTECTION[label]+'.timer')
                restarted(r['watcher'],WATCHERS[label])
    first=rows['212']
    assert first['registration']==LAUNCH
    assert (first['original_iid'],first['original_pid'],first['replacement_iid'])==(ORIGINAL,1246226,REPLACEMENT)
    launch=read(LAUNCH)
    assert launch['admission']==ADMISSION
    owner=launch['owner']
    assert (owner['InvocationID'],owner['MainPID'],owner['ControlGroup'])==(ORIGINAL,'1246226','/system.slice/'+OLD_UNIT)
    admission=read(ADMISSION)
    assert admission['schema']=='foundation-212-91692166-parent-compiler-admission-v1'
    assert admission['unit']==OLD_UNIT and admission['boot_id']==BOOT and admission['revision']==REVISION
    assert admission['report_completion']==CUT and admission['target_image']==str(OLD_IMAGE)
    assert admission['publication_authorized'] is admission['replay_admitted'] is False
    assert admission['source_manifest']==pin(OLD/'controls/parent-sources.json','a44f7ac3bb29f051825941fea3ddd68272c973d72c4cb8b2910409ed5c671c37')
    assert admission['target_custody']==pin(OLD/'target-custody.json',CUSTODY['sha256'])
    c=read(CUSTODY)
    assert read(admission['target_custody'])==c
    assert c['scope']==OLD_SCOPE and c['scope_iid']==OLD_COPY_IID and c['boot_id']==BOOT
    assert c['donor']==admission['cache_donor']==DONOR
    assert c['image']['path']==str(OLD_IMAGE) and c['image']['filesystem_uuid']=='656f8979-87c9-5967-8276-6bd7f3b2627b'
    assert (c['image']['device'],c['image']['inode'])==(66305,93884189)
    assert (c['original_image']['device'],c['original_image']['inode'])==(66305,4084181)
    return dict(incident=INCIDENT,guard_drain=GUARDS,predecessor=CUT,launch=LAUNCH,admission=ADMISSION,
                custody=CUSTODY,original_iid=ORIGINAL,replacement_iid=REPLACEMENT,boot=BOOT,
                original_unit=OLD_UNIT,failed_target_reused=False,compiler_success_claimed=False)


def independent(clone,scope_iid,proof):
    assert proof['custody']==CUSTODY and proof['failed_target_reused'] is False
    assert scope_iid!=OLD_COPY_IID and re.fullmatch('[0-9a-f]{32}',scope_iid) and int(scope_iid,16)
    assert clone['path']==str(NEXT_IMAGE) and clone['filesystem_uuid']=='0504a8e4-6f7a-5595-b455-8568b796a3ef'
    assert clone['device']==66305 and clone['inode']>0 and clone['inode'] not in (93884189,4084181)


def absent(proof,props):
    assert proof['original_unit']==OLD_UNIT and proof['incident']==INCIDENT
    # PID1 may retain the failed unit or unload it. Never reset it or reuse the first target.
    row=props(OLD_UNIT,['Id','ActiveState','MainPID','ControlPID','ControlGroup','Job','InvocationID'])
    idle(row,OLD_UNIT)
    assert row['InvocationID'] in ('',REPLACEMENT)
    assert not (Path('/sys/fs/cgroup/system.slice')/OLD_UNIT).exists()
    for scope in (OLD_SCOPE,'foundation212-91692166-parent-readback-v1.scope'):
        row=props(scope,['ActiveState','ControlGroup','Job'])
        assert row==dict(ActiveState='inactive',ControlGroup='',Job='')
        assert not (Path('/sys/fs/cgroup/system.slice')/scope).exists()
    for path in (OLD/'verified-drain.json',OLD/'qualification.json'):
        assert not os.path.lexists(path)


def inactive_expected(data):
    expected={}
    for item in data['epochs'].values():
        expected[item['unit']]=item['replacement_iid']
        if 'dispatch' in item:
            d=item['dispatch']
            expected[d['unit']]=d['invocation_id']
            g=item['guard_exit']
            expected[g['Id']]=g['InvocationID']
        if 'watcher' in item:
            watcher=item['watcher']
            expected[watcher['unit']]=watcher['replacement_iid']
        if 'controller' in item:
            controller=item['controller']['exit_properties']
            expected[controller['Id']]=controller['InvocationID']
    assert set(expected)|EXTRA=={u for u in INTERRUPTED if u.endswith('.service')}
    return expected


def no_interrupted_owners(data,props,cgroup_exists):
    expected=inactive_expected(data)
    for name in sorted(INTERRUPTED):
        if name.endswith('.timer'):
            assert props(name,['Id','ActiveState','Job'])==dict(Id=name,ActiveState='inactive',Job='')
        else:
            row=props(name,['Id','ActiveState','MainPID','ControlPID','ControlGroup','Job','InvocationID'])
            idle(row,name)
            if name in expected:assert row['InvocationID'] in ('',expected[name])
            assert not cgroup_exists(name)


def census_absent(census):
    assert not INTERRUPTED.intersection(census['owners'])
    assert not INTERRUPTED.intersection(census['verification_handoffs'])
    assert not INTERRUPTED.intersection(row['unit'] for row in census['periodic_guards'].values())
    assert not PROTECTION.keys() & {str(e) for e in census['periodic_guards']}
    assert not census['checkpoint_227_controllers']
    for k in ('active_diagnostic_227_registration','active_diagnostic_229_registration',
              'active_hourly_231_registration','active_delivery_253_launch'):
        assert census.get(k) is None,k
    assert census['capacity'].get('active_delivery_253_evidence_bytes',0)==0
    assert census['capacity']['checkpoint_227_controller_memory_bytes']==0


def report_incident(completion,read,successor=None,staged_row=None,closed_successor=None):
    assert completion['observer']!=read(CUT)['observer']
    proof=history(read)
    observer=read(completion['observer'])
    old=read(INCIDENT)
    stamp=datetime.fromisoformat(observer['recorded_at_utc'].replace('Z','+00:00'))
    assert stamp>=datetime.fromisoformat(old['observed_at'])
    fleet=read(completion['fleet'])
    assert fleet['sampled_at_utc']==observer['recorded_at_utc']
    assert fleet['publication_authorized'] is False
    if successor is None:
        assert fleet['active']==[]
    else:
        expected=read(successor)
        assert expected['epoch']==264
        assert successor['path']==str(V/'horizon264-114156709-retained-disk-v1/cadence-registration.json')
        rows=list(fleet['active'])
        if staged_row is not None:
            assert staged_row['epoch']==253 and staged_row['ordinary_replay_claim'] is False
            rows.remove(staged_row)
        if closed_successor is None:
            only,=rows
            assert only['epoch']==264 and only['producer']==fleet['unit_census'][expected['unit']]
            assert only['producer']['InvocationID']==expected['invocation_id']
            assert only['producer']['MainPID']==str(expected['main_pid'])
        else:
            assert not rows
            helper=runpy.run_path(str(Path(__file__).resolve().parent/'post264.py'))
            assert closed_successor==helper['report_owner'](successor,expected,fleet,observer,read(completion['configuration']),read,staged_row)
    assert not observer['replays']
    config=read(completion['configuration'])
    for label,r in old['epochs'].items():
        evidence=config['evidence_additions'][label]
        assert INCIDENT in evidence and r['registration'] in evidence
        if label in WATCHERS:
            assert GUARDS in evidence
            row,=[o for o in observer['diagnostic_replays'] if o['range']==label+'-'+label]
            assert row['status']=='unavailable' and row['producer_unit']==r['unit']
            assert row['expected_producer_invocation_id']==r['original_iid']
        owner=fleet['unit_census'][r['unit']]
        assert owner['Id']==r['unit'] and owner['MainPID']=='0' and owner['ControlGroup']==''
        assert owner['ActiveState']=='failed' and owner['InvocationID']==r['replacement_iid']
        assert owner['Result']=='exit-code' and owner['ExecMainStatus']=='1'
    return proof
