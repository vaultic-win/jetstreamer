"""Authenticate the V1043 terminal and exact failed E264 dispatcher, before any retry."""
import json
import os
from pathlib import Path
import re
from types import SimpleNamespace

if not __debug__:
    raise RuntimeError("Assertions must be enabled")


def hex_id(value,length):
    assert isinstance(value,str) and re.fullmatch('[0-9a-f]{'+str(length)+'}',value) and int(value,16)
    return value


def pin(path,digest):
    return dict(path=str(path),sha256=hex_id(digest,64))


def exact(binding,path):
    assert binding==pin(path,binding['sha256'])
    return binding


BASE=Path('/var/lib/jetstreamer')
A=SimpleNamespace(
    STATE=BASE/'horizon264-114156709-retained-private-verification-v1',
    RUNTIME=BASE/'horizon264-114156709-retained-disk-v1',
    PREVIOUS=BASE/'horizon264-114156709-retained-after212-dispatch-dec13-v2',
    DISPATCH='foundation-264-114156709-retained-verification-dispatch-v1.service',
    UNIT='qa-foundation-264-114156709-retained-private-verification-v1.service',
    COLLECTION='foundation-264-114156709-retained-verification-collect-v1.service',
    PRODUCER_IID='34d0f4c7ae774ccaa4ac91a853bcd76b',
    WATCHER_IID='aed371f831594c8395019833e58e6d9c')
V=dict(ARCHIVE=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-v1/output/epoch-264-slots-114128537-114156709.jet'),
       END=114156709, LAST_HASH='GcpAUFdRDDrsSrtuAR3iAvReQv9yD9fswMzHrBD8aUNp',
       ACCOUNTS='9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B')
PRODUCER='horizon-qualify-264-114156709-retained-disk-v1.service'
WATCHER='epoch264-114156709-retained-disk-terminal-v1.service'
GUARD='horizon-264-114156709-retained-disk-protective-v1'
T=dict(ORIGINAL=pin(A.STATE/'dispatch-scope.json','ea91a3403e4954b8a35b13efabdcc4f26e5cabbc7e657789ba79d2266121942a'))
PRIOR=pin(A.PREVIOUS/'verified-installation.json','c2a77c0f37571f4eb866baadcc6f8f36c3d716547f2bd50ccd8312dd496e145c')
REG=pin(A.RUNTIME/'cadence-registration.json','0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536')
WATCH=pin(A.RUNTIME/'terminal-watcher.json','548c55d67448f540c87e8c5d373c8eb0a94acc718c7993183425977491ef5e96')
WORKER=pin(A.STATE/'verify-private.py','4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd')
ACTOR=pin(A.PREVIOUS/'verify-private.py','a4661020177da9634f6e648485c1b485e54afd6de03b9bf91039ce0721227cb8')
SCOPE = pin(A.PREVIOUS/'dispatch-scope.json','52cd411eeb2a72d0701dd98659a61d0d9b5d0c8a55051d2cb1192bab99cd58e9')
INSTALL = pin(A.PREVIOUS/'installation.json','2ef8512fa432357382a78cc9ff0af3a50d6db987ea588c389510ac8a91d3b837')
BOOT = '6d947943ee2d44eaa0b5bf86f46c9f1f'
ABSENT = {PRODUCER,WATCHER,A.DISPATCH,A.COLLECTION,GUARD+'.service',GUARD+'.timer'}


def manager(value,unit,cpus,ram):
    iid = hex_id(value['InvocationID'],32)
    pid = value['MainPID']
    assert int(pid)>1 and pid==str(int(pid))
    assert value==dict(Id=unit,ActiveState='active',InvocationID=iid,MainPID=pid,
        ControlGroup='/system.slice/'+unit,AllowedCPUs=cpus,MemoryMax=str(ram),MemorySwapMax='0')
    return iid


def terminal(t):
    assert t['schema']=='foundation-epoch264-114156709-retained-disk-terminal-v1'
    assert (t['epoch'],t['unit'],t['launch'],t['invocation_id'])==(264,PRODUCER,REG,A.PRODUCER_IID)
    assert t['boot_id']==BOOT and t['state']=='checkpoint-verified' and t['failure'] is None
    assert t['producer_drained'] is t['guard_drained'] is True and t['publication_authorized'] is False
    assert (t['bootstrap_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(114128536,114128537,114156709,28173)
    p=t['producer']
    assert (p['Id'],p['InvocationID'],p['ExecMainStatus'],p['Result'])==(PRODUCER,A.PRODUCER_IID,'0','success')
    assert t['guard']['Id']==GUARD+'.service' and t['guard']['ActiveState'] in ('inactive','failed')
    assert t['timer']['Id']==GUARD+'.timer' and t['timer']['ActiveState']=='inactive'
    out=t['private_output']
    assert out['native_manifest_complete_verified'] is True
    assert out['archive']['path']==str(V['ARCHIVE']) and out['manifest']['path']==str(V['ARCHIVE'])+'.segment.json'
    cp=out['terminal_checkpoint']
    assert cp['slot_complete'] is True and cp['slot']==V['END']
    assert cp['last_blockhash']==V['LAST_HASH'] and cp['accounts_hash']==V['ACCOUNTS']



AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
FAILURE=pin(AUDIT/'264-114156709-dispatch-after212v2-failure-v1043/failure.json',
            '095f6dca1df49f726459fc4be0f57c0f117c92974d4b161dfbd01af8bf3029d0')
FAILED='a0c1dcea8069446290b6fa181689c29a'
DISPATCH=pin(A.PREVIOUS/('dispatch-'+FAILED+'.json'),'9294264e4a598037dacbff999f552986b2717d3832980afd21be2a8e8017fc4a')
TERMINAL=pin(A.RUNTIME/'terminal.json','0e91a50b6a5d26163c4fbf0113d17c5e85e2c2685fcb925bfe47c8c8c9b11a60')
EXIT=pin(A.RUNTIME/'exit/pid1-exit.json','cbb41fe6da985e1bfa101bb71065467a5cb5aaf54434f5d3146246b70a704633')
V1043=pin(Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1043/completion.json'),
          'd4c99c9b409dca0cb46dc960ce2e59ea53fe923f7ab8193cbd4f4735d9cd3fc2')
DRAINED=dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
NATIVE=pin(BASE/'horizon212-91692166-joint-controls-dec13-v2-native/accepted-build.json',
           '792851a89114134f86a4da11611b6e1d3417dd7c2018f9357509166621202371')


def evidence(read):
    f=read(FAILURE)
    assert f['schema']=='foundation-264-114156709-dispatch-after212v2-failure-v1'
    assert f['invocation_id']==FAILED and f['physically_drained'] is True
    assert f['unit']==A.DISPATCH and f['native']==NATIVE and f['installation']==PRIOR
    assert f['boot'].replace('-','')==BOOT and f['registration']==REG and f['dispatch']==DISPATCH
    assert f['admission_issued'] is f['publication_authorized'] is f['verifier_started'] is f['verification_accepted'] is False
    assert f['error']==f['diagnostic']['MESSAGE']=='first-hourly replay terminal does not close the sampled private replay'
    assert f['diagnostic']['_SYSTEMD_INVOCATION_ID']==FAILED and f['diagnostic']['_SYSTEMD_UNIT']==A.DISPATCH
    assert f['diagnostic']['_PID']=='2314519' and f['diagnostic']['_COMM']=='horizon-native2'
    assert f['diagnostic']['_SYSTEMD_CGROUP']==f['owner']['ControlGroup'] and f['diagnostic']['_BOOT_ID']==BOOT
    event,=[e for e in f['pid1'] if e['__CURSOR']==f['pid1_exit']]
    assert (event['_BOOT_ID'],event['UNIT'],event['INVOCATION_ID'],event['_UID'],event['_PID'])==(BOOT,A.DISPATCH,FAILED,'0','1')
    assert event['MESSAGE_ID']=='98e322203f7a4ed290d09fe03c09fe15' and event['EXIT_CODE']=='exited' and event['EXIT_STATUS']=='1'
    post=f['post']
    assert DRAINED.items()<=post.items()
    assert post['Id']==A.DISPATCH and post['InvocationID']==FAILED and post['ActiveState']==post['SubState']=='failed'
    assert post['Result']=='exit-code' and post['ExecMainStatus']=='1' and post['NRestarts']=='0'
    assert post['ExecMainPID']==f['owner']['MainPID'] and f['guard_after_exit'].startswith('s=')
    t=read(TERMINAL)
    terminal(t)
    assert f['terminal']==TERMINAL and f['actual_schema']==t['schema']
    assert f['expected_schema']=='foundation-epoch264-114156709-retained-disk-terminal-v3'
    assert t['pid1_exit']==EXIT and read(EXIT)['properties']==t['producer']
    assert t['guard']['InvocationID']=='7e91eea9385b4dbeba38e421519867e0'
    assert t['guard']['ActiveState']=='failed' and DRAINED.items()<=t['guard'].items()
    assert t['private_output']['independent_full_poh_verified'] is False
    d=read(DISPATCH)
    assert manager(d['owner'],A.DISPATCH,'35',1<<30)==FAILED and d['owner']==f['owner']
    assert d['scope']==SCOPE and d['actor']==ACTOR and d['publication_authorized'] is False
    c=d['closure']
    assert c['registration']==REG and c['watcher']==WATCH and c['terminal']==TERMINAL
    assert read(REG)['invocation_id']==A.PRODUCER_IID and read(WATCH)['watcher']['InvocationID']==A.WATCHER_IID
    assert set(c['pid1_success'])=={PRODUCER,WATCHER} and all(i.startswith('s=') for i in c['pid1_success'].values())
    return dict(failure=FAILURE,dispatch=DISPATCH,closure=c,prior_installation=PRIOR,
                dispatcher=FAILED,verification_accepted=False,publication_authorized=False)


def sampled(ref,reg,fleet,observer,config,staged,read):
    assert ref==REG and reg['invocation_id']==A.PRODUCER_IID
    assert fleet['active']==([staged] if staged else [])
    item,=[p for p in observer['diagnostic_replays'] if p['range']=='264-264']
    assert (item['producer_unit'],item['expected_producer_invocation_id'])==(PRODUCER,A.PRODUCER_IID)
    assert item['status']=='unavailable'
    p=fleet['unit_census'][PRODUCER]
    assert p['Id']==PRODUCER and p['ActiveState']=='inactive' and p['MainPID']=='0' and not p['ControlGroup']
    assert p['InvocationID'] in ('',A.PRODUCER_IID)
    assert all(r in config['evidence_additions']['264'] for r in (REG,WATCH,TERMINAL,DISPATCH,FAILURE))
    return evidence(read)


def absence(row,read,props,exists):
    assert row==evidence(read)
    for name in ('admission.json','launch.json','completion.json','verified-drain.json'):
        assert not exists(A.STATE/name)
    for unit in (PRODUCER,WATCHER,A.UNIT,A.COLLECTION):
        fields=dict(DRAINED,ActiveState='inactive')
        assert props(unit,list(fields))==fields
        assert not exists(Path('/sys/fs/cgroup/system.slice')/unit)
    for unit,source in ((GUARD+'.service',read(TERMINAL)['guard']),(A.DISPATCH,read(FAILURE)['post'])):
        expected={k:source[k] for k in (*DRAINED,'ActiveState','InvocationID','Result','ExecMainStatus','ExecMainPID','NRestarts')}
        assert props(unit,list(expected))==expected
        assert not exists(Path('/sys/fs/cgroup/system.slice')/unit)
    assert props(GUARD+'.timer',['ActiveState','Job'])==dict(ActiveState='inactive',Job='')


def live(census,row,read,props):
    absence(row,read,props,os.path.lexists)
    missing=ABSENT|{A.UNIT}
    assert missing.isdisjoint(census['owners']) and missing.isdisjoint(census['verification_handoffs'])
    assert '264' not in census['periodic_guards'] and census.get('active_hourly_264_registration') is None
    assert missing.isdisjoint(g['unit'] for g in census['periodic_guards'].values())
