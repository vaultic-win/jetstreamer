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
KIT, UNIT, ENTRY = (E[k] for k in ('KIT', 'UNIT', 'ENTRY'))
NEW=E['V2']['NEW_TESTS']+E['V3']['NEW_TESTS']+E['NEW_TESTS']
METHOD_DIGEST = 'b788d72b03059e01d5b8c661a4371462186c09f715c5870437c77e8414392d73'
BUDGET_DIGEST = 'a69fd393f98a4fd52e3453225a6803dc38107bd5bede8ff9d62c10132d5d0507'
SEALER = KIT.parent / 'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
CPUS = {38,39}
RAM, TMP, DISK, SECONDS = 4 << 30, 512 << 20, 128 << 20, 180
SCRIPT = Path('scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_guard_v4_after212')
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
    with p.open('rb') as f:
        data=f.read()
        for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_mtime_ns','st_ctime_ns','st_size'):
            assert getattr(st,k)==getattr(os.fstat(f.fileno()),k)==getattr(p.lstat(),k)
    assert len(data)==st.st_size and pin(p,sha(data)) == r
    return json.loads(data)


def local(name, digest):
    path = HERE/name
    data = path.read_bytes()
    assert sha(data) == digest
    return json.loads(data)


BASE = local('method-donor.json',METHOD_DIGEST)
HISTORY = runpy.run_path(str(HERE/'history.py'))
PREVIOUS = runpy.run_path(str(HERE/'restart_checks.py'))
BRIDGE = runpy.run_path(str(HERE/'bridge.py'))
METHOD = dict(BASE,acceptance=HISTORY['DONOR'],
    rendered_sha256={'horizon_standalone_guard_bin.rs': '96896c2252f4c718b7f3db66fa471c2bb351b6fc2bd6954dcdf181ae243c57be', 'horizon_standalone_guard_handoff.rs': '8398eca5b4edd6dc4c67ae5860ad1bcb0da28afe337865f2a64f9c64ba4a7027', 'horizon_standalone_guard_native227.rs': '77eeb85678f9c6c6b520cfb3689f5461e4666a9ed6924ed8736ca72b7711f10d', 'horizon_standalone_guard_root.rs': 'd52579995b7062ab7fa9f0ec33e6d78c3c2b56566a900cbf56afd6c08d86254d', 'horizon_standalone_guard_split227.rs': '82126d9b15d04735323e641e42707e2bf2d1c7809d6805516283d82177b60fc5'},
    selected_tests=BASE['selected_tests']+E['D']['NEW_TESTS'],
    original_suite=BASE['original_suite']|{name:'ok' for name in E['D']['NEW_TESTS']})
DONOR_BUDGET = local('candidate-envelope.json',BUDGET_DIGEST)
BUDGET = dict(DONOR_BUDGET,unit=E['PRODUCER'],run_root=str(E['ROOT']),visible_root=str(E['VISIBLE']),
    production_receipts=str(E['RUNTIME']/'guard-receipts'),startup_receipts=str(E['FIXTURE']/'guard-receipts'),
    schema='foundation-227-98265248-guard-candidate-envelope-v4')
PREREQS = BUDGET['basis_evidence']['prerequisites']
TESTS = METHOD['selected_tests'] + NEW
assert len(TESTS) == len(set(TESTS)) == 19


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
    files = E['render'](blobs,METHOD['source_hashes'],BASE['rendered_sha256'])
    assert {name: sha(data) for name,data in files.items()} == METHOD['rendered_sha256']
    return files


def commands(destination=KIT):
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
        output = expected if kind == 'test' else str(destination/'output/guard')
        prepared[kind] = [str(destination/ENTRY) if value==path else value for value in original[:-1]] + [output]
        assert sum(a != b for a,b in zip(prepared[kind],original,strict=True)) == (1 if kind == 'test' else 2)
    return prepared


def suite(text, new):
    lines = re.findall(r'^test ([^ ]+) \.\.\. (ok|ignored).*$',text,re.M)
    expected = METHOD['original_suite'] | ({name:'ok' for name in NEW} if new else {})
    assert len(lines) == len(expected) and dict(lines) == expected
    assert f'test result: ok. {len(expected)-1} passed; 0 failed; 1 ignored; 0 measured; 0 filtered out;' in text


ACCEPTED_V3 = pin(E['V3']['KIT']/'accepted-build.json','af284386151a2a2647ee55bccae8ed9f1da8952850a777d8e563f8458e991bbc')
FAILED_V3 = pin('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v3-workerless-bootstrap-failure-dec13-v1/failure.json','3a66eeb3e514258357f92045d2133e03d3590057a0856bd652f0b3f6ab43fc1e')


def closed_attempt(read):
    a, failure = read(ACCEPTED_V3), read(FAILED_V3)
    assert a['schema']=='foundation-227-98265248-guard-build-accepted-v3'
    assert a['source_revision']=='bc18704c0716876da36424f0b9bff1b038cf5e64'
    assert a['source_hashes']==E['PREIMAGE'] and a['source_inputs']==METHOD['source_hashes']
    assert a['tests_passed'] is a['cgroup_drained'] is True
    assert a['production_admitted'] is a['publication_authorized'] is False
    assert [x['argv'][1] for x in a['selected_tests']]==TESTS[:-len(E['NEW_TESTS'])]
    assert '95 passed; 0 failed; 1 ignored;' in a['full_test_output']
    assert a['verified_drain']==pin(E['V3']['KIT']/'verified-drain.json','01bfd9584257d0966e8bff9daaa06f02da11e305c4aec8ce15b7340393567fcd')
    d = read(a['verified_drain'])
    assert d['launch']==a['launch'] and d['invocation_id']==a['inv']==a['invocation_id']=='5ed30625339048498bf2bd99d8a83f6a'
    assert d['pid1_success']==a['pid1_success_cursor'] and d['cgroup_gone'] is True
    assert failure['schema']=='foundation-227-98265248-v3-workerless-bootstrap-failure-v1'
    assert failure['unit']=='horizon-qualify-227-98265248-retained-workerless-dec13-v3.service'
    assert failure['invocation_id']=='11c383491f554eaabdc3c7c8a4331f8a' and failure['exit_status']==1
    assert failure['failed_at']=='mount_namespace.py:157' and '/proc/1/ns/mnt' in failure['reason']
    assert failure['baseline_rechecked'] is failure['physically_drained'] is True
    for key in ('ready_observed','guard_released','worker_denial_qualified','production_admitted','publication_authorized'):
        assert failure[key] is False
    assert len(failure['drain'])==2
    for row in failure['drain']:
        assert row['both_cgroups_absent'] is row['main_process_absent'] is True
        assert row['actor']['InvocationID']==failure['invocation_id'] and row['actor']['ExecMainStatus']=='1'
        for name in ('actor','guard'):
            state=row[name]
            assert state['MainPID']==state['ControlPID']=='0' and state['Job']==state['ControlGroup']==''
    return dict(guard=ACCEPTED_V3,failure=FAILED_V3)


def prior(*,check_binaries=True):
    closed_attempt(bound)
    a = PREVIOUS['previous'](bound,BASE,E,HISTORY,PREREQS,suite,commands)
    y = bound(PREREQS)
    assert y['schema'] == 'foundation-epoch227-98265248-guarded-startup-inputs-v1'
    assert y['unit'] == HISTORY['UNIT'] and y['run_root'] == str(E['VISIBLE'])
    assert y['required_strict_overlap']['positions'] == 40250 and y['output_positions'] == 47893
    assert y['guard_qualification_pending'] is y['copied_worker_eof_qualified'] is True
    assert y['production_authorized'] is y['replay_admitted'] is y['publication_authorized'] is False
    assert y['node']['sha256']=='415e84de407be58b27a7466937d025ab2169e17ad77f8b376e4e659393601fbe'
    assert y['worker']['sha256']=='4c58f250520a3da3b206cf0d08106a9fb0d0d7e0adc4a8dc22133d9e6b702c12'
    assert len(y['bindings'])==len(y['inputs'])==7
    if not check_binaries:
        return
    for value in [a['compiler'],*a['dependencies'],a['guard']]:
        assert ref(value['path']) == value


def recipe(root, revision, published):
    return dict(schema='foundation-227-98265248-guard-compiler-recipe-v4',
        checkout=str(root),source_revision=revision,publication=published,kit=str(KIT),unit=UNIT,
        sources={name:pin(KIT/name,h) for name,h in METHOD['rendered_sha256'].items()},
        input_hashes=METHOD['source_hashes'],donor_acceptance=METHOD['acceptance'],commands=commands(),
        compiler=METHOD['compiler'],dependency_identities=METHOD['dependencies'],
        method=pin(KIT/'method-donor.json',METHOD_DIGEST),candidate_envelope=pin(KIT/'candidate-envelope.json',BUDGET_DIGEST),
        prerequisites=PREREQS,attempt_v3=closed_attempt(bound),prior_failure=HISTORY['check'](bound),retry_envelope=BUDGET,
        bridge_revision=BRIDGE['REVISION'],bridge_original=BRIDGE['ORIGINAL'],
        selected_test_commands=[['/tmp/guard-tests',name,'--exact','--test-threads=1'] for name in TESTS],
        full_test_command=['/tmp/guard-tests','--test-threads=1'],cpus=sorted(CPUS),siblings=sorted(i+64 for i in CPUS),
        ram=RAM,disk=DISK,private_tmpfs_within_memory=TMP,maximum_seconds=SECONDS,
        current_resource_fit_performed=False,compiler_started=False,tests_passed=False,production_admitted=False,
        publication_authorized=False)


def envelope(b, p):
    assert b['schema']=='foundation-227-98265248-guard-candidate-envelope-v4'
    assert p['unit']==E['D']['PRODUCER'] and p['run_root']==str(E['VISIBLE'])==b['visible_root']
    assert b==BUDGET and E['ROOT']!=E['VISIBLE']
    assert b['unit']==E['PRODUCER'] and b['run_root']==str(E['ROOT'])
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
    files=BRIDGE['inputs'](git,root,CPUS)
    return dict(schema='foundation-227-98265248-guard-operator-publication-v4',
                bridge={n:sha(body) for n,body in files.items()},bridge_revision=BRIDGE['REVISION'],source_revision=revision,
                tracked_tip=tip,operator_inputs={name:sha((HERE/name).read_bytes()) for name in PREPARED},
                input_hashes=METHOD['source_hashes'],remote_contained=True,publication_authorized=False)


PREPARED=('common.py','enroll.py','build.py','qualify.py','capacity.py','prepare.py',
          'candidate-envelope.json','method-donor.json','history.py','restart_checks.py',
          'bridge.py','donor.py','bind_alias.rs','bind_alias_tests.rs','enroll_v2.py','enroll_v3.py','private_routes.rs','borrowed-sources.json','joint.py',
          'source_gate.py','transition.py','transition_runner.py','dispatch.py','pricing.py','fit.py','account_controller.py',
          'incident.py','source_proof.py','epoch227.py','qualified_release.py','staged253.py')
SEALED=PREPARED+tuple(BRIDGE['ORIGINAL'])


def verify_inputs(root, revision, data):
    pub=bound(data['publication'])
    expected=source_confirmation(root,revision)
    # Later additive source commits can advance the remote while the sealed recipe stays unchanged.
    git(root,'merge-base','--is-ancestor',revision,pub['tracked_tip'])
    git(root,'merge-base','--is-ancestor',pub['tracked_tip'],expected['tracked_tip'])
    assert pub==dict(expected,tracked_tip=pub['tracked_tip'])
    for name,digest in pub['bridge'].items():
        assert name in BRIDGE['ORIGINAL'] and ref(KIT/name)==pin(KIT/name,digest)
    assert data==recipe(root,revision,pin(KIT/'source-publication.json',sha(encode(pub))))
    envelope(BUDGET,bound(PREREQS))
    prior()
    files=generated(root,revision)
    for name,body in files.items():
        assert (KIT/name).read_bytes()==body and ref(KIT/name)==data['sources'][name]
    return root
