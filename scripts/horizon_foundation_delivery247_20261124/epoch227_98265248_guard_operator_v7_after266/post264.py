"""Exact drained E264 replay / failed-before-admission supplement; no verifier credit."""
from datetime import datetime
from pathlib import Path
import os

if not __debug__:
    raise RuntimeError('Assertions must be enabled')

V=Path('/var/lib/jetstreamer')
R=V/'horizon264-114156709-retained-disk-v1'
D=V/'horizon264-114156709-retained-after212-dispatch-dec13-v2'
W=V/'horizon264-114156709-retained-private-verification-v1'
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
PRODUCER='horizon-qualify-264-114156709-retained-disk-v1.service'
WATCHER='epoch264-114156709-retained-disk-terminal-v1.service'
GUARD='horizon-264-114156709-retained-disk-protective-v1'
DISPATCH='foundation-264-114156709-retained-verification-dispatch-v1.service'
VERIFIER='qa-foundation-264-114156709-retained-private-verification-v1.service'
COLLECTOR='foundation-264-114156709-retained-verification-collect-v1.service'
PRODUCER_IID='34d0f4c7ae774ccaa4ac91a853bcd76b'
WATCHER_IID='aed371f831594c8395019833e58e6d9c'
DISPATCH_IID='a0c1dcea8069446290b6fa181689c29a'
GUARD_IID='7e91eea9385b4dbeba38e421519867e0'
def pin(path,sha):return dict(path=str(path),sha256=sha)
REG=pin(R/'cadence-registration.json','0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536')
TERMINAL=pin(R/'terminal.json','0e91a50b6a5d26163c4fbf0113d17c5e85e2c2685fcb925bfe47c8c8c9b11a60')
INTENT=pin(R/'terminal-drain-intent.json','52f5d9f7ab31f93581b60ee59e70c56126e650acb55d9f3dbc801499abe7a1bc')
EXIT=pin(R/'exit/pid1-exit.json','cbb41fe6da985e1bfa101bb71065467a5cb5aaf54434f5d3146246b70a704633')
WATCH=pin(R/'terminal-watcher.json','548c55d67448f540c87e8c5d373c8eb0a94acc718c7993183425977491ef5e96')
DISPATCH_REF=pin(D/f'dispatch-{DISPATCH_IID}.json','9294264e4a598037dacbff999f552986b2717d3832980afd21be2a8e8017fc4a')
FAILURE=pin(A/'264-114156709-dispatch-after212v2-failure-v1043/failure.json','095f6dca1df49f726459fc4be0f57c0f117c92974d4b161dfbd01af8bf3029d0')
INSTALL=pin(D/'verified-installation.json','c2a77c0f37571f4eb866baadcc6f8f36c3d716547f2bd50ccd8312dd496e145c')
SCOPE=pin(D/'dispatch-scope.json','52cd411eeb2a72d0701dd98659a61d0d9b5d0c8a55051d2cb1192bab99cd58e9')
ACTOR=pin(D/'verify-private.py','a4661020177da9634f6e648485c1b485e54afd6de03b9bf91039ce0721227cb8')
NATIVE=pin(V/'horizon212-91692166-joint-controls-dec13-v2-native/accepted-build.json','792851a89114134f86a4da11611b6e1d3417dd7c2018f9357509166621202371')
REFS=dict(registration=REG,terminal=TERMINAL,intent=INTENT,exit=EXIT,watcher=WATCH,dispatch=DISPATCH_REF,failure=FAILURE)
ABSENT={PRODUCER,WATCHER,GUARD+'.service',GUARD+'.timer',DISPATCH,VERIFIER,COLLECTOR}
NO_WORKER=('admission.json','launch.json','poh-completion.json','strict-overlap.json','completion.json','verified-drain.json')

def stamp(s):return datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()

def drained(m,unit,iid=None,retired_success=False):
    assert m['Id']==unit and m['ActiveState'] in ('inactive','failed')
    assert all(m[k]==v for k,v in dict(MainPID='0',ControlPID='0',ControlGroup='',Job='').items())
    if retired_success:
        assert (unit,iid) in ((PRODUCER,PRODUCER_IID),(WATCHER,WATCHER_IID))
        assert m['ActiveState']=='inactive' and m['Result']=='success' and m['ExecMainStatus']=='0'
        assert m['InvocationID'] in (iid,'')
    elif iid is not None:assert m['InvocationID']==iid


def evidence(read):
    d={k:read(r) for k,r in REFS.items()}
    r,t,i,x,w,a,f=(d[k] for k in ('registration','terminal','intent','exit','watcher','dispatch','failure'))
    assert (r['unit'],r['invocation_id'],r['main_pid'])==(PRODUCER,PRODUCER_IID,1349038)
    assert t['schema']=='foundation-epoch264-114156709-retained-disk-terminal-v1'
    assert (t['epoch'],t['unit'],t['invocation_id'],t['launch'])==(264,PRODUCER,PRODUCER_IID,REG)
    assert t['boot_id']==BOOT and t['state']=='checkpoint-verified' and t['failure'] is None
    assert t['producer_drained'] is t['guard_drained'] is True and t['publication_authorized'] is False
    assert (t['bootstrap_slot'],t['first_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(114128536,114128537,114128537,114156709,28173)
    drained(t['producer'],PRODUCER,PRODUCER_IID);drained(t['guard'],GUARD+'.service',GUARD_IID)
    assert t['producer']['Result']=='success' and t['producer']['ExecMainStatus']=='0'
    assert t['timer']['Id']==GUARD+'.timer' and t['timer']['ActiveState']=='inactive' and t['timer']['Job']==''
    assert x['schema']=='foundation-epoch264-114156709-retained-disk-pid1-exit-v1'
    assert x['boot_id']==BOOT and x['producer_invocation']==PRODUCER_IID and x['producer_pid']==1349038
    assert x['launch']==i['launch']==REG and x['properties']==t['producer']
    assert t['pid1_exit']==i['pid1_exit']==EXIT and i['timer_invocation_id']=='0f72b11a7995409c93bde9f37b10028d'
    out=t['private_output']
    assert out['native_manifest_complete_verified'] is True and out['independent_full_poh_verified'] is False
    assert out['archive']['sha256']=='1c05b9b4b995449f3a4ff1814f118fa683013cb15eb3d670644c0c905ffec9bd'
    assert out['archive']['identity']['bytes']==12733085834
    assert out['manifest']['sha256']=='d042738c3afeae37aeaa23c503bd232429d75bf1a16b202ef76269bc93a0c9c1'
    cp=out['terminal_checkpoint']
    assert cp['slot']==114156709 and cp['slot_complete'] is True
    assert cp['accounts_hash']=='9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B'
    assert cp['last_blockhash']=='GcpAUFdRDDrsSrtuAR3iAvReQv9yD9fswMzHrBD8aUNp'
    assert w['unit']==WATCHER and w['registration']==REG and w['watcher']['InvocationID']==WATCHER_IID
    assert w['watcher']['OnSuccess']==DISPATCH and w['publication_authorized'] is False
    assert a['scope']==SCOPE and a['actor']==ACTOR and a['publication_authorized'] is False
    closure=a['closure']
    assert closure['registration']==REG and closure['terminal']==TERMINAL and closure['watcher']==WATCH
    assert set(closure['pid1_success'])=={PRODUCER,WATCHER}
    for unit,cursor in closure['pid1_success'].items():assert isinstance(cursor,str) and cursor.startswith('s=')
    event,=[e for e in t['manager_events'] if e['MESSAGE_ID']=='7ad2d189f7e94e70a38c781354912448']
    assert (event['UNIT'],event['INVOCATION_ID'],event['_PID'],event['_UID'],event['_BOOT_ID'])==(PRODUCER,PRODUCER_IID,'1','0',BOOT)
    assert event['__CURSOR']==closure['pid1_success'][PRODUCER]
    assert f['schema']=='foundation-264-114156709-dispatch-after212v2-failure-v1'
    assert f['boot'].replace('-','')==BOOT and f['unit']==DISPATCH and f['invocation_id']==DISPATCH_IID
    assert f['physically_drained'] is True
    assert all(f[k] is False for k in ('admission_issued','verifier_started','verification_accepted','publication_authorized'))
    assert (f['registration'],f['terminal'],f['dispatch'],f['installation'],f['native'])==(REG,TERMINAL,DISPATCH_REF,INSTALL,NATIVE)
    assert f['actual_schema']==t['schema'] and f['expected_schema']=='foundation-epoch264-114156709-retained-disk-terminal-v3'
    assert f['error']=='first-hourly replay terminal does not close the sampled private replay'
    assert f['owner']==a['owner'] and f['owner']['InvocationID']==DISPATCH_IID
    drained(f['post'],DISPATCH,DISPATCH_IID)
    assert f['post']['Result']=='exit-code' and f['post']['ExecMainStatus']=='1'
    event,=[e for e in f['pid1'] if e.get('EXIT_STATUS')=='1' and e.get('EXIT_CODE')=='exited']
    assert (event['UNIT'],event['INVOCATION_ID'],event['_PID'],event['_UID'],event['_BOOT_ID'])==(DISPATCH,DISPATCH_IID,'1','0',BOOT)
    assert event['__CURSOR']==f['pid1_exit'] and f['guard_after_exit'].startswith('s=')
    diag=f['diagnostic'];assert diag['_SYSTEMD_UNIT']==DISPATCH and diag['_SYSTEMD_INVOCATION_ID']==DISPATCH_IID
    assert diag['_BOOT_ID']==BOOT and diag['MESSAGE']==f['error']
    assert int(event['__REALTIME_TIMESTAMP'])>=int(diag['__REALTIME_TIMESTAMP'])
    return dict(schema='foundation-227-inert-post264-failed-dispatch-v1',references=REFS,
        producer_invocation=PRODUCER_IID,watcher_invocation=WATCHER_IID,dispatcher_invocation=DISPATCH_IID,
        failure_observed_at=f['observed_at'],pid1_success=closure['pid1_success'],pid1_failure=f['pid1_exit'],
        verification_accepted=False,publication_authorized=False)


def report_owner(reference,registration,fleet,observer,config,read,staged=None):
    proof=evidence(read)
    assert reference==REG and registration==read(REG)
    assert stamp(observer['recorded_at_utc'])>=stamp(proof['failure_observed_at'])
    rows=list(fleet['active'])
    if staged is not None:rows.remove(staged)
    assert not rows
    row,=[r for r in observer['diagnostic_replays'] if r['range']=='264-264']
    assert row['status']=='unavailable' and row['producer_unit']==PRODUCER
    assert row['expected_producer_invocation_id']==PRODUCER_IID
    producer=fleet['unit_census'][PRODUCER]
    # Fleet stores the manager properties it sampled; no fabricated native projection.
    assert producer['Id']==PRODUCER and producer['InvocationID'] in (PRODUCER_IID,'')
    assert producer['ActiveState']=='inactive' and producer['MainPID']=='0' and producer['ControlGroup']==''
    assert producer['Result']=='success' and producer['ExecMainStatus']=='0'
    assert all(r in config['evidence_additions']['264'] for r in REFS.values())
    return proof


def no_owners(census):
    assert ABSENT.isdisjoint(census['owners']) and ABSENT.isdisjoint(census['verification_handoffs'])
    assert '264' not in census['periodic_guards'] and census.get('active_hourly_264_registration') is None
    assert ABSENT.isdisjoint(g['unit'] for g in census['periodic_guards'].values())


def live(census,proof,read,props,exists=os.path.lexists,boot=lambda:Path("/proc/sys/kernel/random/boot_id").read_text()):
    assert boot().strip().replace("-","")==BOOT
    assert proof==evidence(read)
    no_owners(census)
    for unit,iid in ((PRODUCER,PRODUCER_IID),(WATCHER,WATCHER_IID),(DISPATCH,DISPATCH_IID),
                     (GUARD+'.service',GUARD_IID),(VERIFIER,''),(COLLECTOR,'')):
        fields=['Id','ActiveState','MainPID','ControlPID','ControlGroup','Job','InvocationID','Result','ExecMainStatus']
        m=props(unit,fields);drained(m,unit,iid,retired_success=unit in (PRODUCER,WATCHER))
        if unit in (DISPATCH,GUARD+'.service'):
            assert m['ActiveState']=='failed' and m['Result']=='exit-code' and m['ExecMainStatus']=='1'
        if unit in (VERIFIER,COLLECTOR):
            assert m['ActiveState']=='inactive' and m['Result']=='success' and m['ExecMainStatus']=='0'
        assert not exists('/sys/fs/cgroup/system.slice/'+unit)
    timer=props(GUARD+'.timer',['Id','ActiveState','Job'])
    assert timer==dict(Id=GUARD+'.timer',ActiveState='inactive',Job='')
    assert all(not exists(W/name) for name in NO_WORKER)
    return proof
