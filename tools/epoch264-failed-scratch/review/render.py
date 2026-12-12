"""Render an independent read-only reviewer using precisely the published qualification donor."""
import ast
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = Path('/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1')
KIT = BASE.with_name('horizon264-114149276-original-reference-review-dec12-v1')
V990 = dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v990/completion.json',
           sha256='4373fe03334d481ca4c0f73984ff4019dd46b4f06b4011e62ed10784f67f0195')
DONOR_HASHES = {
    'common.py':'849bbeb4119c9cd16b80c32295425a3534b55f934820da7d8b25f792e1c19b12',
    'admit.py':'2fa793c17a4aae526e242c78f1044ead7ea0080cdd05382cc6258af50baa4289',
    'actor.py':'c9a12a82cecfed130fcb7f8c14adbaab4e80f865bff3bcba979ce6d435a5dc17',
    'finish.py':'05a3b4674e2eef11d957eb6c47ab23e209217201573c224a98e21b340cca7959',
    'main.rs':'f368c8a8e54429c485d5a59496b0b31c9b1c6a207bdacbb81aeefa12cca65f1c',
    'evidence.rs':'826266a53b07fa019984647e01776c7e0fe17fa59c1af2068982e027784f1f9c',
}
V3_REVIEW_BUILD=dict(path='/var/lib/jetstreamer/horizon230-99689371-original-reference-review-dec12-v3/control/build/accepted.json',
                    sha256='7e17d42c60c8593c78473fd9217990b43e445406be61392aed7a9726d9ba9bcd')
V3_REVIEW_PROOF=dict(path='/var/lib/jetstreamer/horizon230-99689371-original-reference-review-dec12-v3/control/proof/accepted.json',
                    sha256='9ebbce71bcd75164e9e73b56ac196cb178ea830e505b9afe2e368299a2753761')
KERNEL_SHA='3baede662cfde597f6737743f1ede1b5b958834a0eb6494f34ebe638c86c7e2f'
REFERENCE_REV='0702e4954c5e7bde508bfc59462dbffc045d138a'
NAMESPACE_TESTS=(
    'scan::kernel_view::tests::kernel_devtmpfs_accepts_only_single_verified_disjoint_root',
    'scan::kernel_view::tests::unresolved_userspace_detached_and_changed_graph_stay_blocked',
    'scan::kernel_view::tests::changed_kernel_thread_startticks_membership_or_mount_policy_refuses',
    'scan::kernel_view::tests::actual_v2_negative_was_the_disjoint_kernel_devtmpfs_graph',
)
IGNORED=('evidence::genuine_failed_evidence',NAMESPACE_TESTS[-1],'reproduction::genuine_seven_input_declarations_and_provenance')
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
DONOR_TESTS=NATIVE_TESTS+NAMESPACE_TESTS
NATIVE_TESTS=DONOR_TESTS+(
    'reproduction::tests::retained_identity_rejects_content_location_owner_and_time_drift',
    'reproduction::genuine_seven_input_declarations_and_provenance',
)
NATIVE = ('main.rs','evidence.rs','driver.rs','scan.rs','kernel_view.rs','reproduction.rs')
CONTROLS = ('common.py','actor.py','admit.py','finish.py','inputs.py')

def reference_review(C):
    build=C['bound'](V3_REVIEW_BUILD);proof=C['bound'](V3_REVIEW_PROOF)
    manifest=C['bound'](build['manifest'])
    assert manifest['source_revision']==REFERENCE_REV and manifest['member_hashes']['kernel_view.rs']==KERNEL_SHA
    assert build['tests_passed']==list(DONOR_TESTS)
    assert build['artifact']==proof['artifact'] and build['manifest']==proof['manifest']
    for phase,row in [('build',build),('proof',proof)]:
        assert row['phase']==phase and row['unit']==f'qa-foundation-230-99689371-original-reference-{phase}-dec12-v3.service'
        assert row['physical_drain']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
        assert row['pid1_success']['INVOCATION_ID']==row['invocation_id'] and row['pid1_success']['UNIT']==row['unit']
        assert row['pid1_success']['_PID']=='1' and row['pid1_success']['MESSAGE']==row['unit']+': Deactivated successfully.'
        assert row['bytes_retired']==0 and row['disposition_authorized'] is row['publication_authorized'] is False
    evidence=proof['dry_review']
    assert evidence['selected_shards']==[0,1,2,3] and evidence['retained_input_bytes_rehashed']==20859659246 and evidence['retained_passes']==1
    assert evidence['bytes_retired']==0 and evidence['disposition_authorized'] is evidence['publication_authorized'] is False
    assert evidence['live_observations']['kernel_only_devtmpfs_namespaces']
    return build,proof,manifest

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
    main=once(data['main.rs'].split('fn requested(')[0],'mod evidence;','mod driver;\nmod evidence;\nmod scan;\nmod reproduction;')
    main+='const GUARD: &str = "horizon-264-114149276-retained-disk-protective-v1.service";\nconst TIMER: &str = "horizon-264-114149276-retained-disk-protective-v1.timer";\nconst WATCHER: &str = "epoch264-114149276-retained-disk-terminal-v1.service";\nconst ORIGINAL_UNITS: [&str; 7] = [UNIT,GUARD,TIMER,WATCHER,\n    "foundation-264-114149276-retained-verification-dispatch-v1.service",\n    "qa-foundation-264-114149276-retained-private-verification-v1.service",\n    "foundation-264-114149276-retained-verification-collect-v1.service"];\nfn main() -> Result<()> { driver::main() }\n'
    evidence=data['evidence.rs'].replace('pinned_json(', 'pinned_control(')
    evidence=once(evidence,'fn held_bindings(', 'pub(super) fn held_bindings(')
    evidence+='\npub(super) fn pinned_json(path: &Path, max: u64, expected: &str) -> Result<Value> { reproduction::pinned_json(path,max,expected) }\n'
    common=once(data['common.py'],BASE.name,KIT.name)
    common=span(common,'SOURCES =','RAM =',f'SOURCES = {NATIVE!r}\nCONTROLS = {CONTROLS!r}\nTESTS = {NATIVE_TESTS!r}\nPHASES = ("build","proof")\n')
    common=once(common,'original-scratch-','original-reference-')
    common=once(common,"    release=bound(release_ref)", r"""    match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion\.json',report_ref['path'])
    assert match and int(match[1])>=992
    release=bound(release_ref)""")
    common=once(common,"t == 'evidence::genuine_failed_evidence'","t in "+repr(IGNORED))
    common=common.replace('epoch264-failed-scratch','epoch264-reference-review').replace('epoch264_failed_scratch','epoch264_reference_review')
    common=once(common,'foundation-264-failed-scratch-source-qualification-v1','foundation-264-original-reference-review-build-v1')
    admit=once(data['admit.py'],"    a=ap.parse_args();","    ap.add_argument('--review-inputs',nargs=2)\n    a=ap.parse_args();")
    admit=once(admit,"    selection=C['selections']",'''    inputs=C['runpy'].run_path(str(kit/'inputs.py'))
    if phase=='proof':
        assert a.review_inputs,'proof requires actual review inputs'
        review=inputs['verify'](C,row(a.review_inputs),row(a.report),row(a.release))
    else:
        assert a.review_inputs is None
    duration=240 if phase=='build' else 780
    selection=C['selections']''')
    admit=admit.replace("C['DURATION']","duration").replace('epoch264-failed-scratch','epoch264-reference-review')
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
    actor=data['actor.py'].replace('epoch264-failed-scratch','epoch264-reference-review')
    actor=once(actor,"    m=C['config']()", """    m=C['config']()
    observed_role=C['runpy'].run_path(str(kit/'inputs.py'))['sandbox'](phase)""")
    actor=once(actor,"    evidence=dict(phase=phase","    evidence=dict(sandbox_role=observed_role,phase=phase")
    actor=span(actor,"        scope=C['SCOPES']", "    assert not list(scratch.iterdir())",'''        b=C['bound'](ad['acceptance'])
        artifact=kit/'output/build/epoch264-reference-review'
        assert b['artifact']==C['ref'](artifact) and b['tests_passed']==list(C['TESTS'])
        plan=launch['proof_plan']
        assert plan==C['ref'](folder/'proof-plan.json') and C['bound'](plan)['admission']==launch['admission']
        row=capture([str(artifact),'proof',plan['path'],plan['sha256']],0,out,env)
        data=json.loads(Path(row['stdout']['path']).read_bytes())
        assert b['artifact']==C['ref'](artifact)
        evidence.update(dry_review=data,proof_plan=plan,acceptance=ad['acceptance'],artifact=b['artifact'],commands=[row])
''')
    actor=span(actor,'def check_classification(', "if __name__==", '')
    finish=data['finish.py'].replace('epoch264-failed-scratch','epoch264-reference-review')
    finish=once(finish,"    ad=C['bound'](result['admission'])", """    role=result['sandbox_role']
    expected=(1<<2) | ((1<<19) if phase=='proof' else 0)
    assert role['capability_mask']==expected and role['no_new_privileges'] is True
    if phase=='proof':assert role['host_pid1'] is True and role['pid1_cgroup'].startswith('0::/')
    ad=C['bound'](result['admission'])""")
    finish=span(finish,"        scope=C['SCOPES']", "    for n,(row,cmd)",'''        b=C['bound'](ad['acceptance'])
        assert result['acceptance']==ad['acceptance']==C['ref'](kit/'control/build/accepted.json')
        assert result['artifact']==b['artifact']==C['ref'](kit/'output/build/epoch264-reference-review')
        plan=launch['proof_plan'];assert plan==result['proof_plan']==C['ref'](d/'proof-plan.json')
        commands=[[b['artifact']['path'],'proof',plan['path'],plan['sha256']]]
        data=json.loads((out/'00.stdout').read_bytes())
        assert data==result['dry_review'] and data['schema']=='foundation-264-original-dry-reference-evidence-v1'
        assert data['plan']==plan and data['admission']==launch['admission'] and data['census']==ad['census']
        assert data['retained_passes']==1 and data['retained_input_bytes_rehashed']==26961723602
        assert data['bytes_retired']==0 and data['disposition_authorized'] is data['publication_authorized'] is False
        assert data['selected_shards']==sorted(r['shard'] for r in C['bound'](plan)['classifications'])
        assert set(data['classification_results'])=={str(i) for i in data['selected_shards']}
''')
    finish=once(finish,"else:accepted['classification']=result['classification']",
                "else:accepted.update(dry_review=result['dry_review'],proof_plan=result['proof_plan'])")
    generated={'main.rs':main,'common.py':common,'actor.py':actor,'admit.py':admit,'finish.py':finish,'evidence.rs':evidence}
    for name in ['driver.rs','scan.rs','kernel_view.rs','reproduction.rs','inputs.py']:
        generated[name]=(HERE/name).read_text()
    assert hashlib.sha256(generated['kernel_view.rs'].encode()).hexdigest()==KERNEL_SHA
    for name,src in generated.items():
        if name.endswith('.py'):
            ast.parse(src)
    return generated
