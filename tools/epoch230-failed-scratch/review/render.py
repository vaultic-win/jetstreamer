"""Render an independent read-only reviewer using precisely the published qualification donor."""
import ast
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = Path('/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-qualification-dec12-v1')
KIT = BASE.with_name('horizon230-99689371-original-reference-review-dec12-v1')
V990 = dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v990/completion.json',
           sha256='4373fe03334d481ca4c0f73984ff4019dd46b4f06b4011e62ed10784f67f0195')
DONOR_HASHES = {
    'common.py': '1097fb22d4260c3a3adb837461430565c26546444c26448a3859dd568bce84ba',
    'admit.py': '8e4fb25e80e2d8c337d4b38737bc0abc458ce216047272b51d06af89a5ad3ffa',
    'actor.py': 'fba1f4687e03d9576d359f7040c6d076424282b8748a2ac9591cabce1a158e14',
    'finish.py': 'e44d5b2923aaa483ef58700293fbe3ac425c9243b54297d58a64740c17fb8d2d',
    'main.rs': 'a211ec684828880f5513a1ccc01fde39621d5a7252590893134179fcfa656e8d',
    'evidence.rs': '667d9d5f82462114a27b20b6cc03a4e412da15a7059ddce12ecac77592e5c09d',
}
NATIVE_TESTS = (
    'evidence::tests::failed_only',
    'scan::tests::rejects_mount_inside_and_source_or_ancestor_aliases',
    'scan::tests::keeps_retry_generation_disjoint',
    'scan::tests::exact_historical_sigterm_is_drained_only_with_its_original_iid',
    'scan::tests::only_authenticated_readonly_metadata_is_observational',
    'scan::tests::rejects_actual_kernel_device_inode_lock_not_unrelated_mount',
    'scan::tests::rejects_unresolved_or_selected_indirect_kernel_handle',
    'scan::tests::disposable_ext4_fd_flags_and_kernel_alias_veto',
    'driver::tests::actual_classification_digest_binds_every_leaf_and_target_stamp',
    'driver::tests::staged_refs_reject_unknown_consumers_and_unbound_substitution',
    'driver::tests::staging_requires_every_authority_exact_owners_and_current_review_window',
    'driver::tests::rejects_different_classifier_invocation_failed_pid1_or_incomplete_drain',
    'evidence::genuine_failed_evidence',
)
NATIVE = ('main.rs','evidence.rs','driver.rs','scan.rs')
CONTROLS = ('common.py','actor.py','admit.py','finish.py','inputs.py')

def once(text,old,new):
    if text.count(old)!=1:
        raise ValueError('reviewed donor statement changed: '+old[:70])
    return text.replace(old,new)

def span(text,start,end,replacement):
    i=text.index(start)
    j=text.index(end,i+len(start))
    return once(text,text[i:j],replacement)

def render(donor):
    for name,digest in DONOR_HASHES.items():
        if hashlib.sha256(donor[name]).hexdigest()!=digest:
            raise ValueError('unexpected donor bytes: '+name)
    data={n:s.decode() for n,s in donor.items()}
    main=once(data['main.rs'].split('fn main() -> Result<()> {')[0],'mod consumers;\nmod evidence;\nmod retire;',
              'mod driver;\nmod evidence;\nmod scan;')+'fn main() -> Result<()> { driver::main() }\n'
    common=once(data['common.py'],BASE.name,KIT.name)
    common=span(common,'SOURCES =','RAM =',f'SOURCES = {NATIVE!r}\nCONTROLS = {CONTROLS!r}\nTESTS = {NATIVE_TESTS!r}\nPHASES = ("build","proof")\n')
    common=once(common,'original-scratch-','original-reference-')
    common=once(common,"t in TESTS[-2:]","t == 'evidence::genuine_failed_evidence'")
    common=common.replace('epoch230-failed-scratch','epoch230-reference-review').replace('epoch230_failed_scratch','epoch230_reference_review')
    common=once(common,'foundation-230-failed-scratch-source-qualification-v1','foundation-230-original-reference-review-build-v1')
    admit=once(data['admit.py'],"    a=ap.parse_args();","    ap.add_argument('--review-inputs',nargs=2)\n    a=ap.parse_args();")
    admit=once(admit,"    selection=C['selections']",'''    inputs=C['runpy'].run_path(str(kit/'inputs.py'))
    if phase=='proof':
        assert a.review_inputs,'proof requires actual review inputs'
        review=inputs['verify'](C,row(a.review_inputs),row(a.report),row(a.release))
    else:
        assert a.review_inputs is None
    duration=240 if phase=='build' else 780
    selection=C['selections']''')
    admit=admit.replace("C['DURATION']","duration").replace('epoch230-failed-scratch','epoch230-reference-review')
    admit=once(admit,"        options=['AllowedCPUs",'''        proof_plan=None
        if phase=='proof':
            proof_plan=C['write'](folder/'proof-plan.json',dict(**review,admission=admission))
        options=['AllowedCPUs''')
    admit=once(admit,"'RuntimeMaxSec=240'","f'RuntimeMaxSec={duration}'")
    launch_marker="        C['call']('systemd-run'"
    proof_sandbox="""        if phase=='proof':
            # /proc cross-UID identity/stat/maps and read-only LOOP_GET_STATUS64.
            options.remove('PrivateDevices=yes')
            options.remove('CapabilityBoundingSet=CAP_DAC_READ_SEARCH')
            options+=['PrivateDevices=no','DevicePolicy=closed','DeviceAllow=block-loop r',
                      'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','ProtectProc=default','ProcSubset=all']
"""
    admit=once(admit,launch_marker,proof_sandbox+launch_marker)
    admit=once(admit,"dict(admission=admission,owner=own","dict(admission=admission,proof_plan=proof_plan,owner=own")
    actor=data['actor.py'].replace('epoch230-failed-scratch','epoch230-reference-review')
    actor=span(actor,"        scope=C['SCOPES']", "    assert not list(scratch.iterdir())",'''        b=C['bound'](ad['acceptance'])
        artifact=kit/'output/build/epoch230-reference-review'
        assert b['artifact']==C['ref'](artifact) and b['tests_passed']==list(C['TESTS'])
        plan=launch['proof_plan']
        assert plan==C['ref'](folder/'proof-plan.json') and C['bound'](plan)['admission']==launch['admission']
        row=capture([str(artifact),'proof',plan['path'],plan['sha256']],0,out,env)
        data=json.loads(Path(row['stdout']['path']).read_bytes())
        assert b['artifact']==C['ref'](artifact)
        evidence.update(dry_review=data,proof_plan=plan,acceptance=ad['acceptance'],artifact=b['artifact'],commands=[row])
''')
    actor=span(actor,'def check_classification(', "if __name__==", '')
    finish=data['finish.py'].replace('epoch230-failed-scratch','epoch230-reference-review')
    finish=span(finish,"        scope=C['SCOPES']", "    for n,(row,cmd)",'''        b=C['bound'](ad['acceptance'])
        assert result['acceptance']==ad['acceptance']==C['ref'](kit/'control/build/accepted.json')
        assert result['artifact']==b['artifact']==C['ref'](kit/'output/build/epoch230-reference-review')
        plan=launch['proof_plan'];assert plan==result['proof_plan']==C['ref'](d/'proof-plan.json')
        commands=[[b['artifact']['path'],'proof',plan['path'],plan['sha256']]]
        data=json.loads((out/'00.stdout').read_bytes())
        assert data==result['dry_review'] and data['schema']=='foundation-230-original-dry-reference-evidence-v1'
        assert data['plan']==plan and data['admission']==launch['admission'] and data['census']==ad['census']
        assert data['retained_passes']==1 and data['retained_input_bytes_rehashed']==20859659246
        assert data['bytes_retired']==0 and data['disposition_authorized'] is data['publication_authorized'] is False
        assert data['selected_shards']==sorted(r['shard'] for r in C['bound'](plan)['classifications'])
        assert set(data['classification_results'])=={str(i) for i in data['selected_shards']}
''')
    finish=once(finish,"else:accepted['classification']=result['classification']",
                "else:accepted.update(dry_review=result['dry_review'],proof_plan=result['proof_plan'])")
    generated={'main.rs':main,'common.py':common,'actor.py':actor,'admit.py':admit,'finish.py':finish,'evidence.rs':data['evidence.rs']}
    for name in ['driver.rs','scan.rs','inputs.py']:
        generated[name]=(HERE/name).read_text()
    for name,src in generated.items():
        if name.endswith('.py'):
            ast.parse(src)
    return generated
