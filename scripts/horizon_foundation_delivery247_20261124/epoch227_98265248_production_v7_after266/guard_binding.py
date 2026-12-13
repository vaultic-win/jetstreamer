"""Authenticate actual V7 guard compiler output and closure; import is inert."""
from pathlib import Path
import re
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v7')
UNIT='qa-foundation-227-98265248-retained-guard-build-dec13-v7.service'
OLD=dict(path='/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v4/accepted-build.json',sha256='814e613dc53ad70745e8d1457c70af42c30b99133823cf86e0838504802b2cad')
FAILED=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v6-inert-startup-guard-failure-dec13-v1/failure.json',sha256='afe972c3c3f7200c7f589f3d4e7019dada3cea3442ffce5e38ae2f20e2bf5522')
SOURCES={'horizon_standalone_guard_bin.rs': '0cd10460d4b8d2753415d6041bc8d7bd7c349af6d32af47587ea6139de95bd7e', 'horizon_standalone_guard_handoff.rs': '8398eca5b4edd6dc4c67ae5860ad1bcb0da28afe337865f2a64f9c64ba4a7027', 'horizon_standalone_guard_native227.rs': '77eeb85678f9c6c6b520cfb3689f5461e4666a9ed6924ed8736ca72b7711f10d', 'horizon_standalone_guard_root.rs': 'd52579995b7062ab7fa9f0ec33e6d78c3c2b56566a900cbf56afd6c08d86254d', 'horizon_standalone_guard_split227.rs': '59ff3af6fc4a93f434317cc8e867ca9812b9e7ad0b8db4bc57c22065a381a8ee', 'v6-guard-plan.json': '2cbc74dc602b3245485c9756465aaaf727897892be033afad55a23f6f1034597', 'v6-mount-observation.json': '6d00c90f9deaed67092bbead08e47320365fde0ff58e859d2d5fe3a5223dd775'}
TESTS=['split227::tests::epoch227_98241655_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98249569_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98249569_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98257605_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98257605_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_retry_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_retry_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_retry_rejects_foreign_private_mounts', 'split227::tests::epoch227_98265248_retry_binds_exact_worker_cgroup_and_visible_root', 'split227::tests::epoch227_98265248_private_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_private_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_private_rejects_foreign_private_mounts', 'split227::tests::epoch227_98265248_private_binds_exact_worker_cgroup_and_visible_root', 'split227::tests::epoch227_98265248_scoped_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_scoped_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_scoped_rejects_foreign_scoped_mounts', 'split227::tests::epoch227_98265248_scoped_binds_exact_worker_cgroup_and_visible_root', 'split227::tests::epoch227_98265248_bootstrap_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_bootstrap_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_bootstrap_rejects_foreign_bootstrap_mounts', 'split227::tests::epoch227_98265248_bootstrap_binds_exact_worker_cgroup_and_visible_root', 'split227::tests::epoch227_98265248_bootstrap_replays_actual_v6_guard_and_mount_rejection']

def pin(ref,path):
 assert ref==dict(path=str(path),sha256=ref['sha256']) and re.fullmatch('[0-9a-f]{64}',ref['sha256']) and int(ref['sha256'],16)
 return ref

def validate(reference,read):
 a=read(pin(reference,KIT/'accepted-build.json'));old=read(OLD);failure=read(FAILED)
 assert a['schema']=='foundation-227-98265248-guard-build-accepted-v7'
 assert a['tests_passed'] is a['cgroup_drained'] is True
 assert a['production_admitted'] is a['publication_authorized'] is False
 assert a['prior_guard']==OLD and a['failed_fixture']==FAILED
 assert old['guard']['sha256']=='1dcb4750161786b666339ca312c0316fb421301c7af66235def2fa3b88190f25'
 assert failure['guard_released'] is failure['worker_started'] is False and failure['physically_drained'] is True
 assert a['source_hashes']==SOURCES
 pin(a['guard'],KIT/'output/guard');assert a['guard']['sha256']!=old['guard']['sha256']
 assert re.fullmatch('[0-9a-f]{40}',a['source_revision']) and re.fullmatch('[0-9a-f]{32}',a['invocation_id'])
 assert a['inv']==a['invocation_id']!=old['invocation_id']
 assert [r['argv'] for r in a['selected_tests']]==[['/tmp/guard-tests',n,'--exact','--test-threads=1'] for n in TESTS]
 for row in a['selected_tests']:
  lines=row['output'].splitlines();assert lines.count('running 1 test')==1 and lines.count('test '+row['argv'][1]+' ... ok')==1
  assert sum(x.startswith('test result: ok. 1 passed; 0 failed; 0 ignored;') for x in lines)==1
 assert '104 passed; 0 failed; 1 ignored;' in a['full_test_output'] and 'FAILED' not in a['full_test_output']
 pattern=r'^test ([^ ]+) \.\.\. (ok|ignored).*$'
 got=re.findall(pattern,a['full_test_output'],re.M);baseline=re.findall(pattern,old['full_test_output'],re.M)
 expected=dict(baseline)|{n:'ok' for n in TESTS if n not in dict(baseline)}
 assert len(got)==len(expected)==105 and dict(got)==expected
 d=read(pin(a['verified_drain'],KIT/'verified-drain.json'))
 assert d['schema']=='foundation-227-98265248-guard-build-drain-v7' and d['invocation_id']==a['invocation_id']
 assert d['launch']==a['launch'] and d['pid1_success']==a['pid1_success_cursor'] and d['cgroup_gone'] is True and d['production_admitted'] is False
 assert d['manager']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
 events=[e for e in d['pid1_events'] if e.get('MESSAGE')==UNIT+': Deactivated successfully.'];assert len(events)==1
 event=events[0];assert event['_PID']=='1' and event['UNIT']==UNIT and event['INVOCATION_ID']==a['invocation_id'] and event['__CURSOR']==a['pid1_success_cursor']
 build=read(pin(a['build'],KIT/'output/build.json'))
 for k in ('source_revision','source_hashes','guard','selected_tests','full_test_output','recipe','invocation_id'):assert build[k]==a[k]
 assert build['tests_passed'] is True and build['production_admitted'] is build['publication_authorized'] is False
 recipe=read(pin(a['recipe'],KIT/'compiler-recipe.json'))
 assert recipe['failed_fixture']==FAILED and recipe['donor_acceptance']==OLD
 assert recipe['sources']=={n:dict(path=str(KIT/n),sha256=h) for n,h in SOURCES.items()}
 assert recipe['source_revision']==a['source_revision'] and recipe['commands']==a['commands']==build['commands']
 assert recipe['compiler']==a['compiler']==old['compiler'] and recipe['dependency_identities']==a['dependencies']==old['dependencies']
 for kind,argv in old['commands'].items():assert a['commands'][kind]==[x.replace('guard-build-dec13-v4','guard-build-dec13-v7') for x in argv]
 return dict(acceptance=reference,guard=a['guard'],drain=a['verified_drain'],invocation_id=a['invocation_id'])

def qualified(read,ref):return validate(ref(KIT/'accepted-build.json'),read)
