"""Prepare immutable metadata and a deployment proposal; never seal or validate artifacts."""
from pathlib import Path
import datetime,hashlib,json,os,runpy,sys
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon231-99941839-retained-parent-build-dec11-v3'
DESTINATION=V/'horizon231-99941839-symbolic-head-custody-dec11-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation231-parent-single-harness-dec11')
GITDIR=Path('/home/ubuntu/workspace/jetstreamer/.git/worktrees/foundation231-parent-single-harness-dec11')
COMMON=Path('/home/ubuntu/workspace/jetstreamer/.git')
REV='65f91139ce849329d3c931431378c6dd073f5289'
IID='bb23c056115c44d1be0167e4d3db6aa5'
FAILURE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-parent-symbolic-head-dec11-v1/capture.json')
SEALER=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
def ref(path):return dict(path=str(path),sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
def save(path,value):
    data=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
    with os.fdopen(fd,'wb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    return ref(path)
def prepare(stage):
    assert os.geteuid()==0 and __debug__
    stage=Path(stage);assert stage.is_absolute() and stage.resolve()==stage and not stage.exists()
    assert not DESTINATION.exists() and not (KIT/'verified-drain.json').exists()
    w=runpy.run_path(str(HERE/'source_watches.py'));v=runpy.run_path(str(HERE/'verify-drain.py'))
    def snap(path):
        _,reference,identity=w['snapshot'](path);return dict(reference=reference,identity=identity)
    name='refs/heads/foundation231-parent-single-harness-dec11'
    head=dict(root=str(ROOT),revision=REV,gitdir=str(GITDIR),common_dir=str(COMMON),symbolic_ref=name,head=snap(GITDIR/'HEAD'),commondir=snap(GITDIR/'commondir'),backpointer=snap(GITDIR/'gitdir'),target=snap(COMMON/name))
    metadata=[snap(ROOT/'.git'),snap(GITDIR/'index')]+[head[key] for key in ('head','commondir','backpointer','target')]
    # This calls only the bounded Git-metadata predicate, not the validator.
    assert w['symbolic_head'](ROOT,GITDIR,REV,*w['snapshot'](GITDIR/'HEAD'),head)==head
    failure=json.loads(FAILURE.read_bytes());assert ref(FAILURE)['sha256']=='6a30a99c900b54c81f4c2a83b31ade74ec8df10f56428b1e94535415a63690ec'
    assert failure['raw_head_ref']==head['head']['reference'] and failure['index']==metadata[1]['reference']
    expected_initial={
        'HEAD':dict(st_dev=66305,st_ino=40927843,st_size=58,st_mtime_ns=1796986547163940162,st_ctime_ns=1796986547163986191),
        'index':dict(st_dev=66305,st_ino=40927849,st_size=3651260,st_mtime_ns=1796987778117965072,st_ctime_ns=1796987778118577479)}
    assert head['head']['identity']==expected_initial['HEAD'] and metadata[1]['identity']==expected_initial['index']
    controls=KIT/'controls';binding=ref(controls/'roster-binding.json');assert binding['sha256']==v['ORIGINAL_BINDING_SHA']
    old=json.loads(Path(binding['path']).read_bytes())
    for reference in old['controls'].values():assert ref(reference['path'])==reference
    assert ref(controls/'verify-drain.py')['sha256']==v['ORIGINAL_VALIDATOR_SHA']
    assert ref(controls/'source_watches.py')['sha256']==v['ORIGINAL_WATCH_HELPER_SHA']
    build=ref(KIT/'output/build.json');assert build['sha256']=='4e4822f66a36c80bf98c9eac4487ef37e0a868f4c768875c5e778f68f407c9c7'
    stage.mkdir(mode=0o700)
    members=[]
    for name in ('verify-drain.py','source_watches.py'):
        source=save(stage/name,(HERE/name).read_bytes())
        members.append(dict(name=name,source=source['path'],sha256=source['sha256'],mode=0o444))
    plan=dict(schema='foundation-231-symbolic-head-custody-recovery-v1',original_binding=binding,original_validator=ref(controls/'verify-drain.py'),original_watch_helper=ref(controls/'source_watches.py'),replacement_validator=ref(stage/'verify-drain.py')|{'path':str(DESTINATION/'verify-drain.py')},replacement_watch_helper=ref(stage/'source_watches.py')|{'path':str(DESTINATION/'source_watches.py')},build=build,compiled_revision=REV,compiler_invocation=IID,symbolic_head=head,checkout_metadata=metadata,failed_validator_evidence=ref(FAILURE))
    plan_ref=save(stage/'recovery-plan.json',plan)
    members.append(dict(name='recovery-plan.json',source=plan_ref['path'],sha256=plan_ref['sha256'],mode=0o444))
    deployment=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(DESTINATION),members=members))
    for row in metadata:assert snap(Path(row['reference']['path']))==row
    for reference in old['controls'].values():assert ref(reference['path'])==reference
    source_root=HERE.parents[2]
    revision=w['git'](source_root,'rev-parse','HEAD').decode().strip()
    handoff=save(stage/'preparation-handoff.json',dict(schema='foundation-231-symbolic-head-recovery-preparation-v1',prepared_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_worktree=str(source_root),source_revision=revision,source_files={name:ref(HERE/name) for name in ('verify-drain.py','source_watches.py','prepare.py','test_symbolic_head.py','test_recovery_plan.py')},original_binding=binding,original_failure=ref(FAILURE),recovery_plan=plan_ref,deployment_plan=deployment,destination=str(DESTINATION),sealer=dict(path=str(SEALER),sha256=SEALER_SHA),seal_command=['sudo','-n',str(SEALER),deployment['path'],'--plan-sha256',deployment['sha256'],'--self-sha256',SEALER_SHA],recovery_command=['sudo','-n','/usr/bin/python3','-IB',str(DESTINATION/'verify-drain.py'),plan_ref['sha256']],original_checkout_metadata_unchanged=True,original_controls_unchanged=True,compiler_run=False,artifact_readback_run=False,validator_run=False,deployed=False,source_published=False,canonical_verified_drain_present=False))
    fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
    print(json.dumps(handoff))
if __name__=='__main__':
    assert len(sys.argv)==2;prepare(sys.argv[1])
