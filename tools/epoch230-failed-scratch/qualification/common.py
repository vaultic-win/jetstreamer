"""Immutable recipe inputs and checks shared by the two independent admissions."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

V = Path('/var/lib/jetstreamer')
KIT = V / 'horizon230-99689371-original-failed-scratch-qualification-dec12-v2'
DONOR = V / 'horizon266-115155416-controls-union-v989-dec12-v1-native'
BASE_RELEASE = '3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab'
BASE_INPUTS = '23927f1463d7f20d97a8caa7db24f5d36def1b79bcc476a185662bb380814200'
BASE_REV = '858a99b973d3084c4d18d2eef6c37423a328cae6'
PUBLISHED = Path('/home/ubuntu/workspace/jetstreamer')
COMMON = V / 'horizon229-98994104-bank98989414-parent-build-dec12-v1/controls/common.py'
COMMON_SHA = 'fea1b1f8f6aea98b91fd4d15a0de4995538efb8ac903904737e8eddc29baaa03'
FITTER = V / 'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'
FITTER_SHA = 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
PROJECT = DONOR / 'account_controller.py'
PROJECT_SHA = '8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab'
SOURCES = ('main.rs','consumers.rs','evidence.rs','retire.rs')
CONTROLS = ('common.py','admit.py','actor.py','finish.py')
SCOPES = ('accounts-state/0','accounts-state/1','accounts-state/2','accounts-state/3','unpacked/accounts')
TESTS = (
 'tests::numeric_generation_bounds',
 'tests::custody_and_post_rename_fields',
 'evidence::tests::failed_only',
 'consumers::tests::rejects_mount_inside_and_source_or_ancestor_aliases',
 'consumers::tests::keeps_retry_generation_disjoint',
 'retire::tests::interrupted_move_reuses_same_parked_inode_without_accepting_an_absence',
 'retire::tests::substituted_contents_or_dual_membership_stays_intact',
 'retire::tests::beneath_rejects_symlink_and_parent_traversal',
 'evidence::genuine_failed_evidence',
 'retire::disposable_batch_recovery',
)
PHASES = ('build', *(f'classify-{i}' for i in range(len(SCOPES))))
RAM = 2 << 30
DISK = 512 << 20
DURATION = 240
CPUS = {32,33}
LOCK = V / 'horizon-seven-publication-controller-v222/cycle.lock'

def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def ref(p):
    return dict(path=str(p),sha256=sha(p))

def bound(row):
    p=Path(row['path'])
    m=p.lstat()
    assert p.resolve(strict=True)==p and p.is_file() and m.st_uid==0 and m.st_nlink==1 and not m.st_mode & 0o222
    assert ref(p)==row
    return json.loads(p.read_bytes())

def write(p,value):
    with p.open('x') as f:
        os.fchmod(f.fileno(),0o400)
        json.dump(value,f,indent=2,sort_keys=True); f.write('\n')
        f.flush(); os.fsync(f.fileno())
    return ref(p)

def call(*args,timeout=100):
    return subprocess.check_output(args,text=True,timeout=timeout).strip()

def git(tree,*args):
    return subprocess.check_output(['runuser','-u','ubuntu','--','git','-c','safe.directory='+str(tree),'-C',str(tree),*args])

def tip():
    rev=git(PUBLISHED,'rev-parse','origin/account-updates').decode().strip()
    assert git(PUBLISHED,'ls-remote','origin','refs/heads/account-updates').decode().split()==[rev,'refs/heads/account-updates']
    return rev

def read_module(p,h):
    assert sha(p)==h and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode & 0o222
    return runpy.run_path(str(p))

def unit(phase):
    assert phase in PHASES
    return 'qa-foundation-230-99689371-original-scratch-'+phase+'-dec12-v2.service'

def props(name,keys):
    return dict(line.split('=',1) for line in call('systemctl','show','--property='+','.join(keys),name).splitlines())

def selections(release_ref,report_ref):
    release=bound(release_ref)
    baseline=bound(dict(path=str(DONOR/'native-roster-release.json'),sha256=BASE_RELEASE))
    basebuild=bound(baseline['build'])
    assert release['schema']==baseline['schema'] and release['producer_admitted'] is release['publication_authorized'] is False
    kit=Path(release_ref['path']).parent
    assert kit.parent==V and Path(release_ref['path'])==kit/'native-roster-release.json'
    build=bound(release['build']); drain=bound(ref(kit/'verified-drain.json'))
    assert release['build']==ref(kit/'accepted-build.json') and build['artifact']==release['roster']==ref(kit/'output/horizon-native262-foundation-roster')
    assert build['tests_passed'] is True and build['publication_authorized'] is False and build['source_revision']==release['source_revision']
    assert drain['physically_drained'] and drain['pid1_success']==build['pid1_success']
    assert drain['build']==build['native_build']==ref(kit/'output/build.json')
    assert drain['launch']==build['launch']==ref(kit/'launch.json')
    launch=bound(build['launch'])
    assert launch['admission']==build['admission']==ref(kit/'admission.json')
    assert drain['invocation_id']==build['invocation_id']==launch['owner']['InvocationID'] and drain['unit']==bound(launch['admission'])['unit']
    for test in basebuild['additional_exact_tests']:
        assert 'test '+test+' ... ok' in build['additional_exact_tests'][test].splitlines(),test
    assert any('retained266_115155416' in t for t in basebuild['additional_exact_tests'])
    helper=read_module(COMMON,COMMON_SHA)
    helper['success'](drain['unit'],drain['invocation_id'],drain['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
    rev=tip()
    git(PUBLISHED,'merge-base','--is-ancestor',BASE_REV,release['source_revision'])
    git(PUBLISHED,'merge-base','--is-ancestor',release['source_revision'],rev)
    for name,h in build['source_hashes'].items():
        assert hashlib.sha256(git(PUBLISHED,'show',rev+':'+name)).hexdigest()==h,name
    deadline=datetime.datetime.fromisoformat(helper['routine_deadline'](report_ref)).timestamp()
    return dict(release=release_ref,artifact=release['roster'],build=release['build'],drain=ref(kit/'verified-drain.json'),report=report_ref,deadline=deadline,shared_revision=rev)

def compiler_vectors(donor):
    deps=PUBLISHED/'target/release/deps'
    selected={}
    for name in ['anyhow','libc','serde','serde_json','sha2','tempfile']:
        rows=[(Path(p),h) for p,h in donor['dependency_hashes'].items() if Path(p).parent==deps and Path(p).name.startswith('lib'+name+'-') and p.endswith('.rlib')]
        assert len(rows)==1,name
        p,h=rows[0];selected[name]=dict(path=str(p),sha256=h)
    out=KIT/'output/build'
    def rustc(tests):
        name='native-tests' if tests else 'epoch230-failed-scratch'
        cmd=[donor['compiler']['path'],'--out-dir',str(out),'--edition=2024','--crate-name','epoch230_failed_scratch','-C','opt-level=1','-C','debuginfo=0','-C','link-arg=-Wl,--threads=1','-L','dependency='+str(deps)]
        for crate,row in selected.items():
            if tests or crate!='tempfile':
                cmd+=['--extern',crate+'='+row['path']]
        if tests:cmd+=['--test']
        return [*cmd,str(KIT/'main.rs'),'--emit=link='+str(out/name)+',dep-info='+str(out/(name+'.d'))]
    commands=[rustc(True),*[[str(out/'native-tests'),'--exact',t,'--test-threads=1',*(['--ignored'] if t in TESTS[-2:] else [])] for t in TESTS],rustc(False)]
    return dict(compiler=donor['compiler'],dependencies=selected,tests=list(TESTS),commands=commands)

def config():
    m=bound(ref(KIT/'manifest.json'))
    assert m['schema']=='foundation-230-failed-scratch-source-qualification-v1'
    for n in (*SOURCES,*CONTROLS):
        assert sha(KIT/n)==m['member_hashes'][n],n
    return m
