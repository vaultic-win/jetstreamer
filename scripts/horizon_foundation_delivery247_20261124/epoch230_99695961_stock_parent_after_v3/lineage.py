"""Evidence bridge for a V1 clone and V3 worker. No side effects on import."""
from pathlib import Path
import hashlib
import json
import os
import runpy

if not __debug__:
    raise RuntimeError('Assertions required')
V = Path('/var/lib/jetstreamer')
ORIGINAL = '43bce4c634af1a69c2234d1a6abb9e1509511f68'
OLD = '230-99695961-stock-parent-v1062-dec13-v1'
NEW = '230-99695961-stock-parent-v1065-dec13-v3'
PRIOR = V/('horizon'+OLD)
WORKER = V/'horizon230-99695961-stock-worker-v1065-dec13-v3'
ACCEPTANCE = WORKER/'worker/accepted.json'
CLONE = PRIOR/'clone/accepted.json'
CLONE_BINDING = '69c68669312a5d6335a0c366eefa3af4b948e4aeecb23318a6a9ea2f6fdfb48b'
CLONE_SEAL = '28415298c22edd770692166d6e4277711f2a1c3823af11eed6b5e9dc8a2e1451'
CLONE_PLAN = '69599c599d0c08c304ceb1f01d2c7a66f4d50c95ca0e9f7598da3ea6fa2c8ffb'
CLONE_SOURCES = 'd57855c4e5b083e24f6cf9349d10b59dfab93c7257cccfbed3905cc30ec47a9e'
CLONE_MEMBERS = '3c7624ab9998a79252d837be21c0b76839c3257a6d14b0a5d025a8561f1af8fa'
OLD_CATALOG = '3e5d82fb1ec8f0a5d8010628b163b71d1e87cb9651ba96f396600178fc122b8e'
NEW_CATALOG = 'c0b0ad5e545245defd12d6cb6c80ac4f397ddd144b2614772b4a03b0f3d332da'
WORKER_SOURCES = '9d203353967e18c713898fb290dd6b8ce561a3c536e90fa17ce3aedfdc1426fd'
WORKER_ROLE = '50bd95cefff32c9d63d06940d3b4bfa4e521c99255b365ad041bc897f6e0b53a'
WORKER_UNIT = 'qa-foundation-230-99695961-stock-worker-v1065-dec13-v3-worker.service'
FAILED_UNIT = 'qa-foundation-230-99695961-stock-worker-v1062-dec13-v1-worker.service'
FAILED_IID = 'b8930cf13aa84ee78800e295a8a67295'
FAILED_DRAIN = '8d0224e4bbc171e9eaef94ac7757bb076399f86c425859b0d51cfc872b58c8f6'
TRACE = 'cede123d61c70487bb39bd6975cc052cb43152900a03e09f9eb6cbc3689b5f3c'
V3_FILES = {
    'admit.py': '989391c5a74401b4f10b57501f648be1fabefa1b548cb0f6571fbe109673d24c',
    'build.py': '4bcb85f1d8665d3237de971eb864ae29189c6bd82e4ab040f105ae34040f62a1',
    'contract.py': '765a295fdb9a935afbb98b9079cbe19fabd1999e3a542bf049d9301af15eb52f',
    'failure.py': '1bf461bbd90527ebcfdf5f4d1f2ee231540e955ad4b5e7737bb435c6e4d03746',
    'trace.py': '5bdf39dfdcb256538353835f277df788e7bc921f076df3146ceb13b0bbac5b7a',
}


def digest(row):
    return hashlib.sha256((json.dumps(row,sort_keys=True,indent=2)+'\n').encode()).hexdigest()


def old_unit(role):
    assert role in ('clone','compiler','readback')
    return 'qa-foundation-'+OLD+'-'+role+'.service'


def unissued(I):
    """The original clone is the sole allowed predecessor of this image's next writer."""
    assert not any(os.path.lexists(PRIOR/r) for r in ('compiler','readback'))
    I['absent_units']([old_unit(r) for r in ('compiler','readback')])


def prior_documents(b,s):
    assert digest(b)==CLONE_BINDING
    # The Rust seal's raw hash is enforced by I['read'] before parsing.
    assert s['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert {r['name']:r['sha256'] for r in s['members']}==b['members']|{'binding.json':CLONE_BINDING}
    assert len(s['members'])==len(b['members'])+1
    assert b['operator_revision']==b['published_tip']==ORIGINAL
    assert b['schema']=='foundation-e230-parent-controls-v1' and b['catalog']==OLD_CATALOG
    assert digest(b['members'])==CLONE_MEMBERS and digest(b['source_files'])==CLONE_SOURCES
    assert s['destination']==str(PRIOR/'controls') and s['plan_sha256']==CLONE_PLAN
    assert b['members']['admit.py']=='aabcea8811a3ad7d1381396fdff7d95e0e27c1096d8d2da9dcf974b367116dc8'


def members(I,C,folder,expected):
    for name,sha in expected.items():
        assert Path(name).name==name
        mode=0o555 if name=='parent-link.py' else 0o444
        path=folder/name
        ident=I['identity'](path)
        assert (ident['uid'],ident['gid'],ident['mode'])==(0,0,mode)
        assert I['ref'](path)==C['pin'](path,sha)


def prior_controls(I,C):
    folder=PRIOR/'controls'
    ref=C['pin'](folder/'binding.json',CLONE_BINDING)
    seal=C['pin'](folder/'deployment-seal-receipt.json',CLONE_SEAL)
    b=I['read'](ref)
    prior_documents(b,I['read'](seal))
    members(I,C,folder,b['members'])
    return b,ref,seal


def worker_controls(I,C):
    # Never load either an old or a replacement actor from unverified metadata.
    C['worker_kit'](I)
    members(I,C,C['TIMED'],C['CLOCK_FILES'])
    folder=WORKER/'controls'
    members(I,C,folder,V3_FILES)
    ref=I['ref'](folder/'binding.json')
    seal=I['ref'](folder/'deployment-seal-receipt.json')
    b=I['read'](ref)
    assert digest(b['source_files'])==WORKER_SOURCES and b['members']==V3_FILES
    assert b['catalog']==C['W']['EXPECTED_CATALOG']
    assert b['original']==dict(binding=C['WORKER_BINDING'],seal=C['WORKER_SEAL'])
    return b,ref,seal


def lineage(I,C):
    _,p,s=prior_controls(I,C)
    _,w,z=worker_controls(I,C)
    return dict(clone_binding=p,clone_seal=s,worker_v3_binding=w,worker_v3_seal=z)


def clone_point(C,row,donor):
    assert row['schema']=='foundation-e230-stock-parent-accepted-v1' and row['role']=='clone'
    assert row['unit']==old_unit('clone') and row['physical_drain'] is True and row['pid1_success_cursor']
    assert row['catalog']==OLD_CATALOG and row['source']==C['BUILD'] and row['operator']==ORIGINAL
    assert row['binding']==C['pin'](PRIOR/'controls/binding.json',CLONE_BINDING)
    assert row['seal']==C['pin'](PRIOR/'controls/deployment-seal-receipt.json',CLONE_SEAL)
    assert row['worker'] is row['prior_clone'] is row['prior_compiler'] is None
    assert row['policy']==C['POLICY'] and row['parent_qualified'] is False
    assert row['image']==row['result']['image'] and row['image']['path']==str(C['IMAGE'])
    assert row['result']['uuid']==C['IMAGE_UUID'] and row['result']['donor']==donor['drain']
    assert row['result']['inventory']==donor['inventory']
    assert C['fixed'](row['iid'],32)
    return row['image']


def clone(I,C,expected,donor):
    assert expected==C['pin'](CLONE,expected['sha256'])==I['ref'](CLONE)
    unissued(I)
    original=prior_controls(I,C)
    assert original[0]['donor']==donor
    actor=runpy.run_path(str(PRIOR/'controls/admit.py'))
    assert actor['control']()==original
    # Never finish or reissue the clone. The historical manifest remains fixed
    # when later readback validates the compiler's own post-unmount allocation.
    assert actor['receipt']('clone',original,finish=False)==expected
    return clone_point(C,I['read'](expected),donor)


def worker_point(C,rec,expected,control,proof):
    b,ref,seal=control
    assert expected==C['pin'](ACCEPTANCE,expected['sha256'])
    assert rec['schema']=='foundation-e230-stock-worker-accepted-v3' and rec['role']=='worker'
    assert rec['unit']==rec['tests_executed_by_unit']==WORKER_UNIT
    assert rec['role_contract']['unit']==FAILED_UNIT and digest(rec['role_contract'])==WORKER_ROLE
    assert rec['backend']==rec['role_contract']['backend']==C['BACKEND']
    assert rec['source_revision']==C['BUILD'] and rec['operator']==b['operator_revision']
    assert rec['tests_passed'] is True and rec['parent_qualified'] is False
    assert len(rec['role_contract']['argv'])==16
    assert rec['accepted_tests']==rec['role_contract']['tests'] and len(rec['accepted_tests'])==19
    assert rec['original']==b['original'] and rec['clock']==b['prerequisites']
    failed=rec['previous_failure']
    assert failed==b['prerequisites']['failure']
    assert failed['refs']['drain']['sha256']==FAILED_DRAIN and failed['iid']==FAILED_IID
    assert failed['physical_drain'] is True and failed['accepted'] is False
    assert C['fixed'](rec['invocation_id'],32)!=FAILED_IID
    assert rec['synthetic_trace']==proof
    assert proof['leaf_sha256']==TRACE and (proof['count'],proof['without_token'])==(10,9)
    assert proof['historical_cause_proven'] is False and rec['policy']==C['POLICY']
    evidence=rec['evidence']
    assert evidence['original_vote']==[99695961,383,383] and evidence['original_custom']==2
    assert len(evidence['traces'])==13
    assert sorted(k for k in evidence['traces'] if k.endswith('-checkpoint'))==[
        '99665644-checkpoint','99673304-checkpoint','99681184-checkpoint','99689371-checkpoint']
    return dict(clock=rec['clock'],acceptance=expected,worker=rec['artifact']['binary'],worker_seal=rec['artifact']['seal'],
                identity=rec['artifact']['identity'],worker_drain=rec['drain'],worker_iid=rec['invocation_id'],
                build=C['BUILD'],backend=C['BACKEND'],tests=rec['accepted_tests'],evidence=evidence,
                worker_v3_binding=ref,worker_v3_seal=seal,synthetic_trace=proof,previous_failure=failed)


def worker(I,C,expected):
    assert expected==C['pin'](ACCEPTANCE,expected['sha256'])==I['ref'](ACCEPTANCE)
    control=worker_controls(I,C)
    actor=runpy.run_path(str(WORKER/'controls/admit.py'))
    active=actor['C']
    assert active['LIMIT']==1200 and active['CUSTODY']==180 and active['unit']('worker')==WORKER_UNIT
    assert active['envelope'](active['CONTROL'],I)==control
    assert actor['accepted']('worker',control,finish=False)==expected
    rec=I['read'](expected)
    # The actor independently just validated the retained transcript's raw 640 bytes.
    proof=dict(leaf_sha256=TRACE,count=10,without_token=9,signed_keys=actor['T']['KEY_HASH'],
               synthetic_store=actor['E']['SYNT'],historical_cause_proven=False)
    assert rec['evidence']==actor['E']['CONTEXT']
    return worker_point(C,rec,expected,control,proof)
