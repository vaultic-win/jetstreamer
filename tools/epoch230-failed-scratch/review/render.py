"""Render an independent read-only reviewer using precisely the published qualification donor."""
import ast
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = Path('/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-qualification-dec12-v2')
KIT = BASE.with_name('horizon230-99689371-original-reference-review-dec12-v3')
V990 = dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v990/completion.json',
           sha256='4373fe03334d481ca4c0f73984ff4019dd46b4f06b4011e62ed10784f67f0195')
DONOR_HASHES = {
    'common.py': 'e7683f6745c76117c913d1de440193c02a0879db24369fe64111a240e72d8c81',
    'admit.py': '8e4fb25e80e2d8c337d4b38737bc0abc458ce216047272b51d06af89a5ad3ffa',
    'actor.py': 'daad2b49fdbbe2f448447107de52accef6e771a52467411d127b95a7e03c3cd1',
    'finish.py': 'e44d5b2923aaa483ef58700293fbe3ac425c9243b54297d58a64740c17fb8d2d',
    'main.rs': 'a211ec684828880f5513a1ccc01fde39621d5a7252590893134179fcfa656e8d',
    'evidence.rs': '667d9d5f82462114a27b20b6cc03a4e412da15a7059ddce12ecac77592e5c09d',
}
V2_REVIEW_BUILD=dict(path='/var/lib/jetstreamer/horizon230-99689371-original-reference-review-dec12-v2/control/build/accepted.json',
                     sha256='4765bd079e1efdc60db9c69e6abec2b65ce06d5bb0d56923771fcb4869439f23')
NAMESPACE_TESTS=(
    'scan::kernel_view::tests::kernel_devtmpfs_accepts_only_single_verified_disjoint_root',
    'scan::kernel_view::tests::unresolved_userspace_detached_and_changed_graph_stay_blocked',
    'scan::kernel_view::tests::changed_kernel_thread_startticks_membership_or_mount_policy_refuses',
    'scan::kernel_view::tests::actual_v2_negative_was_the_disjoint_kernel_devtmpfs_graph',
)
IGNORED=('evidence::genuine_failed_evidence',NAMESPACE_TESTS[-1])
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
NATIVE_TESTS+=NAMESPACE_TESTS
NATIVE = ('main.rs','evidence.rs','driver.rs','scan.rs','kernel_view.rs')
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
    common=once(common,"+phase+'-dec12-v2.service'","+phase+'-dec12-v3.service'")
    common=once(common,"    release=bound(release_ref)", r"""    match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion\.json',report_ref['path'])
    assert match and int(match[1])>=991
    release=bound(release_ref)""")
    common=once(common,"t in TESTS[-2:]","t in "+repr(IGNORED))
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
    actor=once(actor,"    m=C['config']()", """    m=C['config']()
    observed_role=C['runpy'].run_path(str(kit/'inputs.py'))['sandbox'](phase)""")
    actor=once(actor,"    evidence=dict(phase=phase","    evidence=dict(sandbox_role=observed_role,phase=phase")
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
    finish=once(finish,"    ad=C['bound'](result['admission'])", """    role=result['sandbox_role']
    expected=(1<<2) | ((1<<19) if phase=='proof' else 0)
    assert role['capability_mask']==expected and role['no_new_privileges'] is True
    if phase=='proof':assert role['host_pid1'] is True and role['pid1_cgroup'].startswith('0::/')
    ad=C['bound'](result['admission'])""")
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
    for name in ['driver.rs','scan.rs','kernel_view.rs','inputs.py']:
        generated[name]=(HERE/name).read_text()
    for name,src in generated.items():
        if name.endswith('.py'):
            ast.parse(src)
    return generated
