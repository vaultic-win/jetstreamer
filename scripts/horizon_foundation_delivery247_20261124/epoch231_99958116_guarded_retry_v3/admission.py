"""Use the exact qualified parent controls for the separate namespace fixtures."""
from datetime import datetime
from pathlib import Path
import os
import runpy
import subprocess
import time

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE/'common.py'))
G = M['G']
REPAIR = runpy.run_path(str(HERE/'recovery.py'))
HISTORY = runpy.run_path(str(HERE/'history.py'))
TOOLS = G['PARENT']/'controls'
PINS = {
    'qualification.py': 'ab29694631d4452a8db60058173f5a6a32e93d4b81b3fa0e2b1c6d4bd44c1fd6',
    'common.py': 'a4773c61bf31014f05849fddb288d6a8a57589a17df7af8744cae472f70d78b0',
    'parent_source.py': '70c4093d70cd9f53f860b0dc846d57d6e5a857458ef74ee69b28192ad0960146',
    'contract.py': '98d1183ccfcbdd8a08ce5da54ac167f29303b9b2a1c6cf80e085994d9fc69998',
    'verify-drain.py': G['READBACK']['sha256'],
    'confirm.py': G['CONFIRM_SOURCE']['sha256'],
}
PACKAGE = Path('scripts/horizon_foundation_delivery247_20261124')/M['PACKAGE']
FILES = ('common.py','fixture.py','qualify.py','admission.py','parent_gate.py','guard_proof.py',
         'worker_exec_probe.py','receipts.py','history.py','actor_views.py','recovery.py')
PRIVATE = G['REVISION']
BASE = '7f86284a53d0043597bcf8a56080a923d0f24ac3'
RELEASE = G['ACCEPTED_RELEASE']
OPERATOR = G['OPERATOR']
OPERATOR_SHA = G['OPERATOR_SHA']
HELPER_SHA = G['HELPER_SHA']


def paths(tree):
    own = tree/PACKAGE
    before = own.with_name(M['PAST'])
    parent = own.with_name(M['PARENT_PACKAGE'])
    return {n:own/n for n in FILES} | {
        'operator_io.py': own.with_name(M['ACTOR'])/'operator_io.py',
        'mount_namespace.py': before/'mount_namespace.py',
        'failure_policy.py': before/'failure_policy.py',
        'compiled-metadata.json': before/'compiled-metadata.json',
        'donor-layout.json': before/'donor-layout.json',
        'parent_contract.py': parent/'contract.py',
    }


def published(tree, revision):
    assert tree.resolve(strict=True)==tree and M['digest'](revision,40)
    def git(*args):
        return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(tree),
                                       '-C',str(tree),*args],env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'})
    tip=git('rev-parse','origin/account-updates').decode().strip()
    for ancestor,descendant in ((BASE,revision),(PRIVATE,revision),(revision,tip)):
        git('merge-base','--is-ancestor',ancestor,descendant)
    assert git('rev-parse','HEAD').decode().strip()==revision
    assert not git('status','--porcelain','--untracked-files=all')
    members=paths(tree)
    hashes={}
    for name,file in members.items():
        assert file.resolve(strict=True)==file and file.is_file()
        rel=str(file.relative_to(tree))
        raw=file.read_bytes()
        assert raw==git('show',revision+':'+rel)==git('show',tip+':'+rel),name
        if name not in FILES:
            assert raw==git('show',BASE+':'+rel)
        hashes[name]=M['sha'](raw)
    assert hashes['mount_namespace.py']==M['MOUNT_SHA']
    assert hashes['operator_io.py']=='471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61'
    assert hashes['parent_contract.py']==PINS['contract.py']
    parent=(tree/PACKAGE).with_name(M['PARENT_PACKAGE'])
    for name,sha in PINS.items():
        assert M['sha'](git('show',tip+':'+str((parent/name).relative_to(tree))))==sha
    return hashes,tip


def qualified_helpers(transition_sha):
    # Load only the separately sealed E231 controller and its V2 dependencies.
    assert __debug__ and os.geteuid()==0 and M['digest'](transition_sha)
    for name,sha in PINS.items():
        assert M['ref'](TOOLS/name)['sha256']==sha
    assert M['ref'](OPERATOR/'parent_operator.py')['sha256']==OPERATOR_SHA
    assert M['ref'](OPERATOR/'current266.py')['sha256']==HELPER_SHA
    operator=runpy.run_path(str(OPERATOR/'parent_operator.py'))
    binding,launch,j,witness=operator['checked_operator'](transition_sha)
    q,common=launch['Q'],launch['M']
    assert common['REV']==PRIVATE and common['CONTROL']==TOOLS
    assert not q['CHECKOUT'] and q['CPUS']==M['CPUS']==j['P']['CPUS']
    assert q['RELEASE']==j['RELEASE']==binding['release'] and q['RELEASE']['sha256']==RELEASE
    assert len(q['checked_sources']())==22
    assert witness['verified264']==j['CLOSURE264']
    return q,common,j,operator,witness


def approved_admissions(accepted,context):
    q,common,j,operator,witness=context
    assert accepted['admission_controller']==witness
    d=common['bound'](accepted['drain'])
    assert operator['compiled_admission'](j,witness,common)==d['admission']
    operator['reviewed_admission'](j,witness,'readback',common['bound'](d['postexit_admission']),common['bound'])
    assert d['source_revision']==PRIVATE and d['independent_verifier']==G['READBACK']
    return witness


def window(pair,now):
    cut=datetime.fromisoformat(pair['deadline'].replace('Z','+00:00')).timestamp()
    assert cut-1800<=now<cut-M['WALL']-M['RESERVE'], 'fixture requires more report headroom'
    return cut


def review(report,tree,tip,context):
    q,common,j,operator,witness=context
    pair=operator['review_pair'](q,j,report,tree,common)
    assert pair['peer264']['closed']==witness['verified264']
    assert pair['scope_bindings']['roster_release']==q['RELEASE']
    assert pair['report']==report and pair['publication_authorized'] is False
    REPAIR['report_fields'](pair,report)
    source=runpy.run_path(str(TOOLS/'parent_source.py'))
    scope=source['validate_published'](tree,tip,TOOLS/'parent-sources.json',TOOLS/'parent-source-lineage.json')
    assert scope['compiled_files']==3549 and scope['private_build']==PRIVATE
    assert source['git'](tree,'rev-parse','origin/account-updates').decode().strip()==tip
    window(pair,time.time())
    return pair


def price(context,kit,report,pair,census):
    q,common,j,_,witness=context
    assert kit in M['KITS'].values() and HERE==kit
    assert pair['report']==report and pair['scope_bindings']['roster_release']==q['RELEASE']
    window(pair,time.time())
    assert pair['peer264']['closed']==witness['verified264']
    j['J']['fresh'](census,time.time())
    fit=q['F']['live'](census,kit,M['CPUS'],M['RAM'],M['DISK'])
    j['check_fit'](census,fit,report,common['bound'],M['CPUS'],M['RAM'],M['DISK'],pair,common['props'])
    assert fit['registered_controller_227'] is None
    window(pair,time.time())
    return fit


def parent_closed(parent):
    M['closed'](parent['compiler_unit'],parent['compiler_invocation'],parent['compiler_cursor'],parent['boot_id'])
    unit=parent['readback_unit']
    assert M['props'](unit,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    import json
    cursor=parent['readback_cursor']
    e=json.loads(M['run']('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
    assert e['__CURSOR']==cursor and e['_PID']=='1' and e['_UID']=='0' and e['UNIT']==unit
    assert e['INVOCATION_ID']==parent['readback_invocation'] and e['_BOOT_ID']==parent['boot_id'].replace('-','')
    assert e['MESSAGE'].endswith('Deactivated successfully.')
    for name in ['node','worker','confirmation_source','readback_source']:
        assert M['ref'](parent[name]['path'])==parent[name]


def predecessor(phase,reference,confirmation):
    assert phase in M['KITS']
    if phase=='workerless':
        assert reference is None
        return None
    G['exact'](reference,M['ASSETS']/'verified-drain.json')
    receipts=runpy.run_path(str(HERE/'receipts.py'))
    d=receipts['validate'](reference)
    assert d['phase']=='workerless' and d['negative'] is None and d['parent_confirmation']==confirmation
    scope=M['bound'](d['scope'])
    assert scope['boot_id']==G['BOOT']
    for unit,iid,cursor in [(d['unit'],d['producer']['InvocationID'],d['pid1_success_cursor']),
                            (d['unit'].replace('.service','-guard.service'),d['guard_invocation'],d['guard_pid1_success_cursor'])]:
        M['closed'](unit,iid,cursor,scope['boot_id'])
    controller='foundation231-99958116-workerless-controller-retry-dec13-v3.scope'
    assert M['props'](controller,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/controller).exists()
    checked=M['bound_views'](scope['profile'])
    assert checked==scope['profile']
    assert d['physical_closure']==dict(matching_mounts=[],consumers=[],namespace_pids=[],namespace_handles=[])
    root=Path(d['retained_root']['path'])
    assert root.resolve(strict=True)==root
    assert (root.lstat().st_dev,root.lstat().st_ino)==tuple(scope['root_identity'])
    return checked['file_bindings']
