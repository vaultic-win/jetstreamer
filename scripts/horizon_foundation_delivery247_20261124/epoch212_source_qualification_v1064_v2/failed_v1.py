"""Read exactly the original E0618 evidence, independently of live service state."""
from pathlib import Path
import hashlib
import json

if not __debug__:
    raise RuntimeError('Assertions required')

BASE='43bce4c634af1a69c2234d1a6abb9e1509511f68'
RUST='tools/horizon257-source-profile/src/bin/epoch212_source_qualification_v1063.rs'
SOURCE='1e130c312d318c59b24dd8ec9dd94a197fa2e1a520cd2c8848d5c7d945e2a4f6'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation-post229-controls-v1064-dec13-root')
ROOT=Path('/var/lib/jetstreamer/horizon212-91720454-source-policy-build-dec13-v1')
UNIT='qa-foundation-212-91720454-source-policy-build-dec13-v1.service'
IID='6a0dfe07b7004e7c81edc1d37822fa82'
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
FAILURE=dict(
    path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-91720454-source-policy-build-failed-v1064-dec13-v1.json',
    sha256='85480bdf4cf95b41d991f8d319a6439cb32921a57d1a4e9eb36f27efb9e9c901')
MEMBERS={
    'admission': ('admission.json',21202,'c31082192d5ce0a632102e053d6856cc859688a1df63853793f34a3b5c82a9af'),
    'start': ('launch.json',2376,'4676e96efaf97047800d4012bc5ed63a099dd416c34bc8207bcecf616c6690fa'),
    'failure': ('exit.json',885,'28909f626be7c1097bfda4dae0013c112d8ccadceb60ba2299eeb55d024d48b8'),
    'failed_command': ('output/failed-command.json',2868,'0adea0ceef4f763a43b589586a5b441cd77f0b645e2d61e87fd4dbc9ff8e574e'),
    'stderr': ('stderr.log',1446,'10060bb0660e936d530099cb7029d0d87c6fbc8a7a7d5175a7dee5738d96dbe0'),
    'stdout': ('stdout.log',1137,'5f02e858c61df405b42d2f5a91fe275f2181a784e61547bb139cabb4e2d87425'),
}
PINS={k:dict(path=str(ROOT/name),sha256=sha) for k,(name,size,sha) in MEMBERS.items()}


def records(stable,identity):
    def read(ref,size):
        path=Path(ref['path'])
        before=path.lstat()
        assert before.st_gid==0 and before.st_size==size
        data=stable(path,size,uid=0,mode=0o400)
        assert identity(before)==identity(path.lstat()) and len(data)==size
        assert hashlib.sha256(data).hexdigest()==ref['sha256']
        return json.loads(data) if path.suffix=='.json' else data.decode()
    drain=read(FAILURE,6418)
    assert all(drain[k]==ref for k,ref in PINS.items())
    return drain,{k:read(ref,MEMBERS[k][1]) for k,ref in PINS.items()}


def validate(drain,docs,recipes,rpc,prior,empty,build_root):
    assert set(docs)==set(PINS) and all(drain[k]==ref for k,ref in PINS.items())
    assert drain['schema']=='foundation-212-91720454-source-policy-build-failed-drain-v1'
    assert drain['accepted'] is drain['production_replay'] is drain['qualification'] is False
    assert drain['physically_drained'] is True and drain['exit_code']==1
    assert drain['invocation_id']==IID and drain['boot_id'].replace('-','')==BOOT
    admission,start,exit_doc,failed=(docs[k] for k in ('admission','start','failure','failed_command'))
    assert all(row['unit']==UNIT for row in (drain,admission,start,exit_doc,failed))
    assert admission['schema']=='foundation-e212-reader-policy-offline-admission-v1'
    assert admission['mode']=='build' and admission['published']==BASE and admission['boot']==BOOT
    assert admission['source']==dict(path=str(ROOT/'sources.json'),sha256='2cdb60fb605715db984129d83394790113906d456a39814e9e267984d05fd723')
    assert admission['actor']==dict(path=str(ROOT/'actor.py'),sha256='3a26f11da238533d086979763ab3dda2e2608d56678a28f3123719f05a720e8b')
    assert admission['report']==dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1064/completion.json',
                                     sha256='928316cc54bf2169d56e83409ccb7d43195535f69392bf9d1c59fe10f0407136')
    assert admission['evidence']['sample']==1797201749 and admission['fit']['e229']['state']=='failed-terminal'
    assert admission['gcs'] is admission['compiler_acceptance'] is None and admission['prior_comparison']==prior
    assert admission['rpc']==failed['rpc']==rpc
    for key in ('source_qualified','publication_authorized','replay_admitted'):
        assert admission[key] is failed[key] is False
    assert start['admission']==failed['admission']==PINS['admission']
    assert exit_doc==dict(unit=UNIT,exit=1,admission=PINS['admission'],launch=PINS['start'],
                          stdout=PINS['stdout'],stderr=PINS['stderr'])
    owner=start['owner']
    assert owner['Id']==UNIT and owner['InvocationID']==failed['invocation_id']==IID
    assert owner['ActiveState']=='active' and owner['MainPID']=='4092825' and start['start_ticks']==33357973
    assert start['private_namespace']==dict(device=5,inode=4026535173)

    # Replay the original test-compile vector on paper. Only source and destination move.
    build=recipes['build']
    first=build['commands'][0]
    args=first['argv'].copy()
    assert first['phase']=='test-compile' and args[-5]==build['source']['path']
    assert args[-1]==str(build_root/'output/source-tests')
    args[-5],args[-1]=str(TREE/RUST),str(ROOT/'output/source-tests')
    cmd=failed['command']
    assert cmd==dict(phase='test-compile',argv=args,exit_code=1,stdout=docs['stdout'].removesuffix('\n'))
    assert docs['stderr'].endswith(f"subprocess.CalledProcessError: Command '{args}' returned non-zero exit status 1.\n")
    for line in ('error[E0618]: expected function, found `Capture`',args[-5]+':3426:17',
                 '3326 |       let capture = bound;', '3426 |       let fresh = capture(&mut i, &basis, LAST, &retrieved, true)?;'):
        assert cmd['stdout'].count(line)==1

    first,last=drain['pid1']
    assert first['EXIT_CODE']=='exited' and first['EXIT_STATUS']=='1' and last['UNIT_RESULT']=='exit-code'
    assert first['__CURSOR']!=last['__CURSOR']
    assert int(first['__MONOTONIC_TIMESTAMP'])<int(last['__MONOTONIC_TIMESTAMP'])
    for row,mid in ((first,'98e322203f7a4ed290d09fe03c09fe15'),(last,'d9b373ed55a64feb8242e02dbe79a49c')):
        assert row['_BOOT_ID']==BOOT and row['_UID']=='0' and row['_PID']=='1'
        assert row['UNIT']==UNIT and row['INVOCATION_ID']==IID and row['MESSAGE_ID']==mid
        assert row['__CURSOR'].startswith('s=')
    checks=drain['checks']
    assert len(checks)==2
    assert admission['created']<=start['authorized']<=int(first['__REALTIME_TIMESTAMP'])/1e6
    assert int(last['__REALTIME_TIMESTAMP'])/1e6<=checks[0]['checked']<checks[1]['checked']<=drain['observed_at']
    for row in checks:
        assert row['missing_pid']==int(owner['MainPID']) and row['namespace']==start['private_namespace']
        assert row['cgroup_absent'] is True and row['scan']==empty
        assert row['properties']==dict(ActiveState='failed',ControlGroup='',ControlPID='0',ExecMainCode='1',
            ExecMainStatus='1',InvocationID=IID,Job='',LoadState='loaded',MainPID='0',NRestarts='0',Result='exit-code')
