"""Authenticate the published prerequisite package before importing it."""
from pathlib import Path
import copy
import hashlib
import os
import runpy
import stat
import subprocess
import time

HERE=Path(__file__).resolve().parent
PACKAGE='epoch231_99958116_exec_rehearsal_retry_v2'
CHECKOUT=HERE.name==PACKAGE
C=runpy.run_path(str(HERE/'contract.py'))
N=runpy.run_path(str(HERE/'namespace.py'))
S=runpy.run_path(str(HERE/'source_contract.py'))
BASE='3fe74d4aefb6dd4d4383dd956a28e3cddc7571b1'
PREV='epoch231_99958116_guarded_retry_v3'
PREREQUISITES={
    "actor_views.py": "bedeb27258dbc7f9cbaaf3780b1753c52a417f2915f499e85d0f53055c849e28",
    "admission.py": "335539c5cb02f9cd2823078ccbdd8fd1ecc423527faaee1a7dddb59864b2c396",
    "common.py": "fd714eab1890e7c01626493d644d3509c7dec33f95cfbe8b2083ad1a3e84f0d1",
    "compiled-metadata.json": "1df3c76ff2028a2bd72e6a13e64c5700e614f7ddaa670653fa01eaab25df8eae",
    "donor-layout.json": "cc0e86b15ce814d66dd56ef46ab87d0afc030955e4cde371904e9b0a0033b013",
    "failure_policy.py": "f5eefc98be2e538cc4344fbdd7470db15d1f7d7c076f0530c42fb7ff82988db7",
    "fixture.py": "c3d8cf6703e36c9d62d044666730e40b0fca5bfe7b2423be83000c538c45bc90",
    "guard_proof.py": "b1b60c8fb120065e02ba2742c9061c356dc0a674b3e25d2ce1bd00f466290c0d",
    "history.py": "8f1fe1d7e536038cb2cfc854a7d09c00c757eb32be63e92b287f7a749f72b2d8",
    "mount_namespace.py": "158b4f3833c87439e74e26f83181788e874cbe89372c5197fec75f369feaf340",
    "operator_io.py": "471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61",
    "parent_contract.py": "98d1183ccfcbdd8a08ce5da54ac167f29303b9b2a1c6cf80e085994d9fc69998",
    "parent_gate.py": "5080ff6d618cb6905f56a3773f4d042dfea8c8b91cb82ec9628ee1908f5815a6",
    "qualify.py": "ed58d01dc715469ff7180e6197e8bd0ec1663daaf28b93beaf7d195e892723b4",
    "receipts.py": "1caf9b5f6679c76a45d1c5c9f977a21ca5c610c6ea4cd875add3e3b30374a9a5",
    "recovery.py": "2400b5c4d7d9c77fc5f45b6df1c127a6cffdb2d3adabbcb0f3ba15cc362a6e0b",
    "worker_exec_probe.py": "4713ab5cc3194611919140ceace03b966ea8ace19eb9eb4b76dd07b7de9d1a73"
}

REL=Path('scripts/horizon_foundation_delivery247_20261124')/PACKAGE
OLD=HERE.with_name(PREV) if CHECKOUT else C['EOF']
if not CHECKOUT:
    assert HERE in (C['VIEW'],C['REHEARSAL']) and os.geteuid()==0 and __debug__
    for name,expected in PREREQUISITES.items():
        file=OLD/name
        st=file.lstat()
        assert file.resolve(strict=True)==file and stat.S_ISREG(st.st_mode)
        assert (st.st_uid,st.st_nlink,st.st_mode&0o7777)==(0,1,0o444)
        assert C['sha'](file.read_bytes())==expected and st==file.lstat()

Q=runpy.run_path(str(OLD/'qualify.py'))
A,M,I,H,V=(Q[k] for k in ('A','M','I','H','V'))
R=runpy.run_path(str(OLD/'receipts.py'))
G=M['G']
assert C['ROOT']==M['ROOT'] and C['STATE']==M['STATE'] and C['UNIT']==M['UNIT']
assert C['SOURCE']==G['SOURCE'] and C['GUARD']==M['GUARD'] and C['PARENT_REVISION']==G['REVISION']
assert C['NEGATIVE']==M['ASSETS'] and C['EOF']==M['KITS']['worker-eof']
assert C['MOUNT_SHA']==M['MOUNT_SHA']==V['MOUNT_SHA']
FILES=('contract.py','inputs.py','namespace.py','prepare.py','startup.py','view.py','qualify.py',
       'lifecycle.py','source_contract.py','evidence.py','pricing6.py')


def compiler(parent,reader):
    assert parent['confirmation']==C['CONFIRMED'] and parent['drain']==C['DRAIN']
    assert parent['readback_invocation']==C['READ_IID'] and parent['confirmation_source']==C['CONFIRM_SOURCE']
    assert reader(parent['confirmation'])['readback_admission']==C['POST']
    d=reader(parent['drain'])
    assert d['postexit_admission']==C['POST'] and d['unique_cargo_files_rehashed_from_unmounted_ext4']==1981
    assert d['build']==C['BUILD'] and d['admission']==C['ADMISSION'] and d['launch']==C['LAUNCH']
    witness=parent['admission_controller']
    assert witness['transition']==C['ref'](G['OPERATOR']/'transition.json',C['TRANSITION'])
    assert parent['compiler_invocation']==d['invocation']==C['IID']
    assert parent['node']==C['ref'](G['PARENT']/'output/jetstreamer-node',C['NODE_SHA'])
    assert parent['revision']==C['PARENT_REVISION'] and parent['worker']==C['WORKER']
    assert parent['parent_copy_source']['sha256']==C['HISTORICAL_SHA']
    assert parent['boot_id']==C['BOOT']
    return parent


def render(eof,layout,old):
    # Only the unchanged replay contract comes from the closed structural donor.
    # Replace every execution path and proof with this generation's real evidence.
    parent=layout['parent']
    negative=eof['negative']
    ref=C['ref'](C['EOF']/'verified-drain.json',C['sha'](C['encode'](eof)))
    p=copy.deepcopy(old)
    p.update(schema='foundation-231-99958116-retained-retry-candidate-v2',
        unit=C['UNIT'],guard_unit=C['GUARD_UNIT'],watcher_unit=C['WATCHER'],
        state_dir=str(C['STATE']),run_root=str(C['ROOT']),parent_confirmation=parent['confirmation'],
        scope_confirmation=C['EVIDENCE'],compiled_parent=dict(admission=C['ADMISSION'],launch=C['LAUNCH'],build=C['BUILD'],
                             invocation=C['IID'],revision=C['PARENT_REVISION']),
        workerless_fixture=negative,zero_frame_eof_fixture=ref,eof_stdout=eof['stdout'],
        namespace_scope=eof['scope'],previous_profile=A['HISTORY']['REFS']['profile'],
        node=C['NODE'],node_copy_source=parent['node'],node_copy_bytes=layout['file_bindings'][-2]['size'],
        node_exec_view=dict(C['NODE'],mode=0o555,uid=0,gid=1000,required_mount_flags=['ro','nosuid','nodev'],
                            forbidden_mount_flags=['noexec'],qualification_pending=True),
        worker=layout['worker'],readonly_bindings=layout['file_bindings'],metadata=layout['metadata'],
        metadata_aliases=layout['metadata_aliases'],indices=layout['indices'],snapshot=layout['snapshot'],
        qualified_mount_helper=eof['mount_helper'],environment=layout['environment'],
        archive=str(C['ROOT']/'output/epoch-231-slots-99919375-99958116.jet'),
        worker_execution_route=dict(method='parent-hash-copy-then-exec',source_mount_noexec=True,
           parent_revision=parent['revision'],parent_historical_sha256=parent['parent_copy_source']['sha256'],
           qualification=ref,scratch_tmpfs_bytes=96<<30))
    p['node_plan_inputs']['worker']=p['worker']
    assert p['source']==layout['metadata']['source']==p['node_plan_inputs']['hourly_source']
    assert p['node_plan_inputs']['snapshot']==C['ref'](layout['snapshot']['target'],layout['snapshot']['identity']['sha256'])
    p['lifecycle'].pop('corrected_264_memory_required_bytes')
    p['lifecycle']['prior_epoch264_closure_required']=True
    p['outstanding_gates'][2]='New source union for the exact replacement actor, roster, collector and fleet'
    return C['profile'](p)


def prerequisites(parent_ref,negative_ref,eof_ref,reader=M['bound']):
    assert parent_ref==C['CONFIRMED']
    assert negative_ref==C['NEGATIVE_DRAIN'] and eof_ref==C['EOF_DRAIN']
    G['exact'](parent_ref,G['PARENT']/'qualified-parent.json')
    G['exact'](negative_ref,C['NEGATIVE']/'verified-drain.json')
    G['exact'](eof_ref,C['EOF']/'verified-drain.json')
    d=R['validate'](eof_ref,reader)
    assert d['negative']==negative_ref and d['parent_confirmation']==parent_ref
    assert reader(d['request'])['revision']==reader(reader(negative_ref)['request'])['revision']==BASE
    assert d['phase']=='worker-eof' and reader(d['request'])['operator_hashes']==PREREQUISITES
    scope=reader(d['scope'])
    layout=scope['profile']
    compiler(layout['parent'],reader)
    p=render(d,layout,reader(A['HISTORY']['REFS']['profile']))
    assert p['zero_frame_eof_fixture']==eof_ref and p['workerless_fixture']==negative_ref
    return p,layout


def check_prior(layout,context,negative,eof):
    parent=layout['parent']
    assert M['ref'](C['COMPANION']['path'])==C['COMPANION']
    A['approved_admissions'](parent,context)
    A['parent_closed'](parent)
    A['REPAIR']['runtime']()
    assert A['predecessor']('worker-eof',negative,parent['confirmation'])==layout['file_bindings']
    d=M['bound'](eof)
    for unit,iid,cursor in [(d['unit'],d['producer']['InvocationID'],d['pid1_success_cursor']),
                            (d['unit'].replace('.service','-guard.service'),d['guard_invocation'],d['guard_pid1_success_cursor'])]:
        M['closed'](unit,iid,cursor,G['BOOT'])
    controller='foundation231-99958116-worker-eof-controller-retry-dec13-v3.scope'
    assert M['props'](controller,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
    assert not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/controller)
    root=Path(d['retained_root']['path'])
    assert root==C['EOF']/'consumed-fixture-root' and root.resolve(strict=True)==root
    assert (root.stat().st_dev,root.stat().st_ino)==tuple(M['bound'](d['scope'])['root_identity'])
    assert M['bound_views'](layout)==layout
    for alias in layout['metadata_aliases']:
        assert M['ref'](alias['copy']['path'])==alias['copy']
        assert M['stable'](alias['original']['path'])==M['stable'](alias['copy']['path'])
    assert M['ref'](layout['node']['path'])==layout['node']
    assert M['ref'](layout['worker']['path'])==layout['worker']
    assert M['ref'](C['GUARD']['path'])==C['GUARD']


def paths(tree):
    donor=A['paths'](tree)
    return {name:tree/REL/name for name in FILES}|{k:donor[k] for k in ('mount_namespace.py','actor_views.py','operator_io.py')}


def provenance(tree,revision):
    prior,tip=A['published'](tree,revision)
    assert prior==PREREQUISITES
    def git(*args):
        return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree),*args],
                                       env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'})
    git('merge-base','--is-ancestor',BASE,revision)
    hashes={}
    for name,path in paths(tree).items():
        assert path.resolve(strict=True)==path
        rel=str(path.relative_to(tree))
        raw=path.read_bytes()
        assert raw==git('show',revision+':'+rel)==git('show',tip+':'+rel),rel
        hashes[name]=M['sha'](raw)
    assert git('rev-parse','origin/account-updates').decode().strip()==tip
    return hashes,tip


def wider(old,new):
    assert M['sha'](old)=='977dafc2908d636e8ff8debade5c863889b932ad74de74ad291df0b5d6c94685'
    assert old.count(b'CPUS={16,17}')==1
    assert new==old.replace(b'CPUS={16,17}',b'CPUS={16,17,18,19,26,27}')


def helper_paths(tree,context):
    q,_,j,_,witness=context
    original=q['checked_sources']()
    members=dict(original)
    members['current266.py']=G['OPERATOR']/'current266.py'
    members['pricing.py']=tree/REL/'pricing6.py'
    assert len(members)==22 and set(members)==set(q['FILES'])
    wider(M['stable'](original['pricing.py']),members['pricing.py'].read_bytes())
    assert M['ref'](members['current266.py'])['sha256']==G['HELPER_SHA']
    assert j['RELEASE']==q['RELEASE'] and witness['transition']['sha256']==C['TRANSITION']
    return members


def check_fit(context,request,basis,pair):
    q,common,j,_,witness=context
    phase=request['phase']
    assert HERE==C['KITS'][phase] and phase in C['PHASES']
    if phase=='actor-rehearsal':
        helpers=helper_paths(Path(request['source_tree']),context)
        for name,original in helpers.items():
            assert M['ref'](HERE/name)['sha256']==M['sha'](original.read_bytes())==request['helpers'][name]
        j=runpy.run_path(str(HERE/'current266.py'))
        assert j['RELEASE']==q['RELEASE'] and j['BUILDS']==request['active_controls']
        assert j['P']['HERE']==HERE
    budget=C['budget'](phase)
    cpus,ram,disk=set(budget['cpus']),budget['ram_bytes'],budget['home_bytes']
    assert j['P']['CPUS']==cpus and pair['report']==request['report']
    assert pair['scope_bindings']['roster_release']==q['RELEASE']==request['release']
    assert pair['peer264']['closed']==witness['verified264']
    A['window'](pair,time.time())
    j['J']['fresh'](basis,time.time())
    fit=q['F']['live'](basis,HERE,cpus,ram,disk)
    j['check_fit'](basis,fit,request['report'],common['bound'],cpus,ram,disk,pair,common['props'])
    assert fit['registered_controller_227'] is None
    assert fit['ram_bytes']==ram and fit['persistent_bytes']==disk
    assert fit['cpus']==budget['cpus'] and fit['siblings']==budget['siblings']
    assert min(fit['margins'].values())>=0
    A['window'](pair,time.time())
    return fit
