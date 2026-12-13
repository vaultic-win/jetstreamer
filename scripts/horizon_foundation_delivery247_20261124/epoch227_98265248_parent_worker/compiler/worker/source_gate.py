"""Check the immutable worker controls and actual accepted predecessor."""
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
SUPPORT=HERE if HERE.name=='controls' else HERE.parent
H=runpy.run_path(str(SUPPORT/'history.py'))
Q=H['Q']
C=runpy.run_path(str(HERE/'contract.py'))
ref,bound=Q['ref'],Q['bound']


def donor_checks(old,plan):
    assert old['schema']=='foundation-227-98257605-worker-build-v1'
    assert old['invocation_id']=='0c7dd0bb5afc4873b48b187a8e1feb54' and old['boot_id']==H['BOOT']
    assert old['feature']==C['PRIOR_FEATURE'] and old['source_revision']=='86556c060a0df4d879549c8a90b5e050ae2446fd'
    assert old['cgroup_drained'] is old['private_mount_namespace_drained'] is True and old['pid1_success']
    assert old['publication_authorized'] is old['replay_admitted'] is False
    assert old['source_manifest']['sha256']=='1bf9a52dff70779f788c2aeaa43d9e98ff1c7da41e8dc53e90f734f8546fac70'
    assert old['dependencies']==H['PRIOR']
    assert old['production_before_tests']==old['production_after_tests']==old['artifact']['sha256']=='141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81'
    assert old['artifact']['path']==str(H['DONOR']/'output'/C['PACKAGE'])
    assert old['commands']==plan['worker']['commands'] and len(old['runs'])==len(old['commands'])==11
    assert old['tests_passed']==plan['worker']['required_exact_successes']==10
    assert old['commands'][1:6]==C['vectors']()[6:]


def source_gate(control,host=False):
    assert __debug__ and control==HERE==C['KIT']/'controls'
    Q['sealed'](control)
    m=bound(ref(control/'sources.json'))
    assert m['schema']=='foundation-227-98265248-worker-kit-v1'
    assert (m['revision'],m['tree'])==(H['REV'],str(H['TREE']))
    assert m['candidate_budget']==dict(cpus=sorted(C['CPUS']),siblings=sorted(i+64 for i in C['CPUS']),
        ram=C['RAM'],swap=0,tmpfs_within_ram=C['TMPFS'],persistent=C['DISK'],seconds=C['DURATION'])
    assert m['native_release']==Q['RELEASE'] and m['acceptances']==Q['ACCEPTED']
    members=H['files']('worker')
    assert {p.name for p in control.iterdir()}==set(members)|{'worker-sources.json','sources.json','deployment-seal-receipt.json','SHA256SUMS'}
    for name,path in members.items():
        Q['file'](Q['pin'](control/name,m['operators'][str(path)]))
    scope=m['source_manifest']
    assert scope['path']==str(control/'worker-sources.json')
    rows=bound(Q['pin'](control/'worker-sources.json',scope['sha256']))
    assert len(rows)==len({r['file'] for r in rows})==scope['files'] and sum(r['bytes'] for r in rows)==scope['bytes']
    plan=bound(Q['pin'](control/'qualification-plan.json',C['PLAN_SHA']));w=C['validate_plan'](plan)
    assert m['commands']==C['vectors']() and m['toolchain']==w['toolchain'] and m['solana']==w['solana']
    packet=bound(Q['pin'](control/'source-preparation.json',C['PACKET_SHA']))
    assert packet['predecessor']==m['prefix']['predecessor']
    refs=bound(ref(control/'donor-references.json'))
    assert refs==dict(worker_acceptance=H['WORKER'],dependencies=H['PRIOR'],native_release=Q['RELEASE'])
    old=bound(H['WORKER'])
    donor_checks(old,bound(ref(control/'prior-worker-plan.json')))
    for index,(args,r) in enumerate(zip(old['commands'],old['runs'],strict=True)):
        row=bound(r)
        assert row['argv']==args and row['returncode']==0 and ref(row['log']['path'])==row['log']
        if index:C['exact_test'](row['stdout'],args[-3])
    assert old['artifact']==ref(old['artifact']['path'])
    for tool in w['toolchain'].values():assert ref(tool['path'])==tool
    if host:
        assert old['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        Q['physical_success'](bound(old['admission'])['unit'],old['invocation_id'],old['pid1_success'])
        checks,release=H['qualification'](Q['origin'](),m['operator_revision'],rows,m['operators'])
        assert checks['prefix']==m['prefix']
        return m,checks,release
    return m
