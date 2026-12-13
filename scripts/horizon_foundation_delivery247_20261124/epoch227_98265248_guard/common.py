"""Common exact source and guard receipt checks. No host operation on import."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import stat
import subprocess

HERE = Path(__file__).resolve().parent
E = runpy.run_path(str(HERE / 'enroll.py'))
KIT, UNIT, ENTRY, NEW = (E[k] for k in ('KIT', 'UNIT', 'ENTRY', 'NEW_TESTS'))
METHOD_DIGEST = 'b788d72b03059e01d5b8c661a4371462186c09f715c5870437c77e8414392d73'
BUDGET_DIGEST = 'a69fd393f98a4fd52e3453225a6803dc38107bd5bede8ff9d62c10132d5d0507'
SEALER = KIT.parent / 'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
CPUS = {38,39}
RAM, TMP, DISK, SECONDS = 4 << 30, 512 << 20, 128 << 20, 180
SCRIPT = Path('scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_guard')
sha = E['sha']


def pin(path, digest):
    assert re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
    return {'path':str(path), 'sha256':digest}


def ref(path):
    p = Path(path)
    st = p.lstat()
    assert p.resolve() == p and stat.S_ISREG(st.st_mode)
    with p.open('rb') as f:
        digest = hashlib.file_digest(f,'sha256').hexdigest()
        for attr in ('st_dev','st_ino','st_mtime_ns','st_ctime_ns','st_size'):
            assert getattr(st,attr) == getattr(os.fstat(f.fileno()),attr) == getattr(p.lstat(),attr)
    return pin(p,digest)


def bound(r):
    p = Path(r['path'])
    st = p.lstat()
    assert st.st_uid == 0 and st.st_nlink == 1 and not st.st_mode & 0o222, p
    assert p.resolve() == p and stat.S_ISREG(st.st_mode) and st.st_size < 32 << 20
    data = p.read_bytes()
    assert pin(p,sha(data)) == r
    return json.loads(data)


def local(name, digest):
    path = HERE/name
    data = path.read_bytes()
    assert sha(data) == digest
    return json.loads(data)


METHOD = local('method-donor.json',METHOD_DIGEST)
BUDGET = local('candidate-envelope.json',BUDGET_DIGEST)
PREREQS = BUDGET['basis_evidence']['prerequisites']
TESTS = METHOD['selected_tests'] + NEW
assert len(TESTS) == len(set(TESTS)) == 7


def git(root,*args):
    return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(root),
                                    '-C',str(root),*args],timeout=42)


def generated(root, revision):
    assert root.is_absolute() and root.resolve() == root and re.fullmatch('[0-9a-f]{40}',revision)
    assert git(root,'rev-parse','HEAD').decode().strip() == revision
    assert not git(root,'status','--porcelain','--untracked-files=all')
    git(root,'merge-base','--is-ancestor',revision,'origin/account-updates')
    blobs = {}
    for rel in METHOD['source_hashes']:
        data = git(root,'show',revision+':'+rel)
        assert data == (root/rel).read_bytes()
        blobs[rel] = data
    files = E['render'](blobs,METHOD['source_hashes'])
    assert {name: sha(data) for name,data in files.items()} == METHOD['rendered_sha256']
    return files


def commands():
    prepared = {}
    for kind,original in METHOD['commands'].items():
        path = str(Path(METHOD['original_tree']) / E['SOURCE'] / ENTRY)
        assert kind in ('production','test') and original.count(path) == 1
        assert original[0] == METHOD['compiler']['path']
        assert original[-2] == '-o' and ('--test' in original) == (kind == 'test')
        assert [value for value in original if value.startswith('feature=')] == [
            'feature="epoch227-split-layout-check"','feature="epoch227-split-periodic-guard"']
        expected = '/tmp/guard-tests' if kind == 'test' else METHOD['guard']['path']
        assert original[-1] == expected
        output = expected if kind == 'test' else str(KIT/'output/guard')
        prepared[kind] = [str(KIT/ENTRY) if value==path else value for value in original[:-1]] + [output]
        assert sum(a != b for a,b in zip(prepared[kind],original,strict=True)) == (1 if kind == 'test' else 2)
    return prepared


def suite(text, new):
    lines = re.findall(r'^test ([^ ]+) \.\.\. (ok|ignored).*$',text,re.M)
    expected = METHOD['original_suite'] | ({name:'ok' for name in NEW} if new else {})
    assert len(lines) == len(expected) and dict(lines) == expected
    assert f'test result: ok. {len(expected)-1} passed; 0 failed; 1 ignored; 0 measured; 0 filtered out;' in text


def prior(*,check_binaries=True):
    a = bound(METHOD['acceptance'])
    assert a['schema'] == 'foundation-227-98257605-guard-build-accepted-v1'
    assert a['invocation_id'] == a['inv'] == METHOD['inv']
    assert a['tests_passed'] is a['cgroup_drained'] is True
    assert a['production_admitted'] is a['publication_authorized'] is False
    l,d,r = (bound(a[name]) for name in ('launch','verified_drain','recipe'))
    assert d['launch'] == a['launch'] and d['invocation_id'] == a['inv'] == l['owner']['InvocationID']
    assert d['cgroup_gone'] is True and d['pid1_success'] == a['pid1_success_cursor']
    assert d['manager'] == dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert l['admission'] == a['admission'] and bound(a['admission'])['recipe'] == a['recipe']
    assert r['commands'] == a['commands'] and r['checkout'] == METHOD['original_tree']
    for key in ('source_revision','source_hashes','commands','dependencies','compiler','recipe','verified_drain',
                'launch','admission','guard','pid1_success_cursor'):
        assert a[key] == METHOD[key]
    assert [run['argv'][1] for run in a['selected_tests']] == METHOD['selected_tests']
    suite(a['full_test_output'], False)
    b = BUDGET['basis_evidence']
    y = bound(PREREQS)
    assert y['schema'] == 'foundation-epoch227-98265248-guarded-startup-inputs-v1'
    assert y['unit'] == E['PRODUCER'] and y['run_root'] == str(E['ROOT'])
    assert y['required_strict_overlap']['positions'] == 40250 and y['output_positions'] == 47893
    assert y['guard_qualification_pending'] is y['copied_worker_eof_qualified'] is True
    assert y['production_authorized'] is y['replay_admitted'] is y['publication_authorized'] is False
    original = bound(y['previous_recovery']['predecessor'])
    assert b['previous_profile'] == bound(original['launch'])['profile']
    assert b['previous_terminal'] == original['terminal'] and b['previous_full'] == original['full']
    assert bound(b['previous_full'])['archive']['identity']['bytes'] == b['previous_archive_bytes']
    assert bound(b['previous_terminal'])['private_output'] == original['archive']
    old = bound(b['previous_profile'])
    assert old['tmpfs_bytes'] == b['previous_scratch_cap'] and old['archive_output_cap_bytes'] == b['previous_archive_cap']
    assert old['guard_acceptance'] == METHOD['acceptance']
    if not check_binaries:
        return
    for ref_in in [METHOD['compiler'],*METHOD['dependencies'],METHOD['guard']]:
        assert ref(ref_in['path']) == ref_in


def recipe(root, revision, published):
    return dict(schema='foundation-227-98265248-guard-compiler-recipe-v1',
        checkout=str(root),source_revision=revision,publication=published,kit=str(KIT),unit=UNIT,
        sources={name:pin(KIT/name,h) for name,h in METHOD['rendered_sha256'].items()},
        input_hashes=METHOD['source_hashes'],donor_acceptance=METHOD['acceptance'],commands=commands(),
        compiler=METHOD['compiler'],dependency_identities=METHOD['dependencies'],
        method=pin(KIT/'method-donor.json',METHOD_DIGEST),candidate_envelope=pin(KIT/'candidate-envelope.json',BUDGET_DIGEST),
        prerequisites=PREREQS,selected_test_commands=[['/tmp/guard-tests',name,'--exact','--test-threads=1'] for name in TESTS],
        full_test_command=['/tmp/guard-tests','--test-threads=1'],cpus=sorted(CPUS),siblings=sorted(i+64 for i in CPUS),
        ram=RAM,disk=DISK,private_tmpfs_within_memory=TMP,maximum_seconds=SECONDS,
        current_resource_fit_performed=False,compiler_started=False,tests_passed=False,production_admitted=False,
        publication_authorized=False)


def envelope(b, p):
    assert b['schema']=='foundation-227-98265248-guard-candidate-envelope-v1'
    assert b['unit']==p['unit']==E['PRODUCER'] and b['run_root']==p['run_root']==str(E['ROOT'])
    assert b['scratch_bytes']==160<<30 and b['scratch_trip_bytes']==(160<<30)-(64<<20)
    assert b['archive_cap_bytes']==20<<30 and b['home_cap_bytes']==(20<<30)+(80<<20)
    assert b['bootstrap_bytes']==p['inputs'][1]['stamp'][2]==10215888051
    assert b['bootstrap_copy_in_scratch'] is b['bootstrap_charge_included_in_scratch'] is True
    assert b['production_envelope_qualified'] is b['current_resource_fit_performed'] is False
    assert b['production_admitted'] is b['publication_authorized'] is False
    assert b['producer_memory_bytes']==208<<30 and b['guard_memory_bytes']==1<<30
    assert b['controller_memory_bytes']==512<<20 and b['maximum_worker_vmas']==3500000
    assert b['scratch_inodes']==1048576 and p['placement_proposed_only'] is True
    cpus=b['producer_cpus']+b['guard_cpus']+b['controller_cpus']
    assert cpus==[38,39,40,41,44,45] and b['excluded_siblings']==[x+64 for x in cpus]
    assert all(p[k]==b[k] for k in ('producer_cpus','guard_cpus','controller_cpus'))
    # The old tentative 38–45 contiguous reservation includes two unused siblings.
    assert p['excluded_siblings']==b['excluded_siblings'][:4]+[106,107]+b['excluded_siblings'][4:]
    assert b['production_receipts']==str(E['RUNTIME']/'guard-receipts')
    assert b['startup_receipts']==str(E['FIXTURE']/'guard-receipts')
    basis=b['basis_evidence']
    assert basis['previous_positions']==p['required_strict_overlap']['positions']==40250
    assert basis['positions']==p['output_positions']==47893
    assert basis['prerequisites']==PREREQS and b['producer_memory_bytes']-b['scratch_bytes']==48<<30
    for before,after,cap in [('previous_archive_bytes','scaled_archive','archive_cap_bytes'),
                             ('previous_archive_cap','scaled_archive_cap','archive_cap_bytes'),
                             ('previous_scratch_cap','scaled_scratch_cap','scratch_bytes')]:
        assert (basis[before]*47893+40249)//40250==basis[after]<=b[cap]


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()


def save(path, data):
    with path.open('xb') as f:
        os.fchmod(f.fileno(),0o400)
        f.write(data);f.flush();os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return ref(path)


def source_confirmation(root, revision):
    assert root.is_absolute() and root.resolve()==root
    assert git(root,'rev-parse','HEAD').decode().strip()==revision
    assert not git(root,'status','--porcelain','--untracked-files=all')
    tip=git(root,'rev-parse','origin/account-updates').decode().strip()
    git(root,'merge-base','--is-ancestor',revision,tip)
    paths=[SCRIPT/n for n in PREPARED]+[Path(n) for n in METHOD['source_hashes']]
    for name in paths:
        data=git(root,'show',revision+':'+str(name))
        assert data==(root/name).read_bytes() and data==git(root,'show',tip+':'+str(name))
        if name.parent==SCRIPT:assert data==(HERE/name.name).read_bytes()
    return dict(schema='foundation-227-98265248-guard-operator-publication-v1',source_revision=revision,
                tracked_tip=tip,operator_inputs={name:sha((HERE/name).read_bytes()) for name in PREPARED},
                input_hashes=METHOD['source_hashes'],remote_contained=True,publication_authorized=False)


PREPARED=('common.py','enroll.py','build.py','qualify.py','capacity.py','prepare.py',
          'candidate-envelope.json','method-donor.json')


def verify_inputs(root, revision, data):
    pub=bound(data['publication'])
    expected=source_confirmation(root,revision)
    # Later additive source commits can advance the remote while the sealed recipe stays unchanged.
    git(root,'merge-base','--is-ancestor',revision,pub['tracked_tip'])
    git(root,'merge-base','--is-ancestor',pub['tracked_tip'],expected['tracked_tip'])
    assert pub==dict(expected,tracked_tip=pub['tracked_tip'])
    assert data==recipe(root,revision,pin(KIT/'source-publication.json',sha(encode(pub))))
    envelope(BUDGET,bound(PREREQS))
    prior()
    files=generated(root,revision)
    for name,body in files.items():
        assert (KIT/name).read_bytes()==body and ref(KIT/name)==data['sources'][name]
    return root
