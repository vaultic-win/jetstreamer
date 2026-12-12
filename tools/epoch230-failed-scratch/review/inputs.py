"""Validate the root's selected original classifier evidence; never create a staging attestation."""
import re
import time
from pathlib import Path

BASE=Path('/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-qualification-dec12-v2')
V990=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v990/completion.json',
          sha256='4373fe03334d481ca4c0f73984ff4019dd46b4f06b4011e62ed10784f67f0195')
CATEGORIES=('system_and_user_services_jobs_timers_paths_sockets','on_success_failure_templates_generators_and_environment',
            'gent_queue_retry_and_scheduled_registrations','sealed_prepared_launches_and_delayed_prehooks',
            'native_owner_guard_auxiliary_and_retained_mounts','kernel_handles_namespaces_and_message_queues','reproduction_and_failed_generation_metadata')

CLASSIFIED=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-original-scratch-classified-v990-v2.json',
                sha256='cc767c8e9c44bb3627aecf4e5dd886af66a8b77a8b15bf91c489aa4d70b59990')
SOURCE_REV='f1bf31d69f89dbeebc4a622b864753834eee02cc'
ORIGINAL_BUILD_SHA='40f278d4e6cc7875e25a59738243d42843895fed317dc746d2d8075cbb1d189a'
def classification_summary(C):
    actual=C['bound'](CLASSIFIED)
    assert actual['accounts_state']==dict(candidate_files=423253,leaf_allocated_bytes=198044381184)
    assert actual['qualification']==dict(path=str(BASE/'control/build/accepted.json'),sha256=ORIGINAL_BUILD_SHA)
    assert actual['retired_bytes']==0 and actual['disposition_authorized'] is False
    return actual

def original(C,build_ref):
    assert build_ref==classification_summary(C)['qualification']
    b=C['bound'](build_ref);m=C['bound'](b['manifest'])
    assert b['manifest']==C['ref'](BASE/'manifest.json') and m['schema']=='foundation-230-failed-scratch-source-qualification-v1'
    assert b['phase']=='build' and b['unit']=='qa-foundation-230-99689371-original-scratch-build-dec12-v2.service'
    assert b['tests_passed']==m['recipe']['tests'] and len(b['tests_passed'])==10 and m['source_revision']==SOURCE_REV
    assert b['artifact']==C['ref'](BASE/'output/build/epoch230-failed-scratch') and not b['publication_authorized']
    return b,m

def verify(C,refs,report,release):
    request=C['bound'](refs)
    assert request['schema']=='foundation-230-original-review-inputs-v1'
    assert set(request)=={'schema','classifier_build','classifications','independent_staging'}
    assert C['bound'](V990)['observer']['sha256']=='d52a4d06a2eb5b055c8ba7d89e765b65ceff6123702593ef659259a04b9b0246'
    v=re.fullmatch(r'/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion.json',report['path'])
    assert v and int(v[1])>=990 and (int(v[1])>990 or report==V990)
    b,m=original(C,request['classifier_build'])
    assert request['classifier_build']==C['config']()['original_compiler_acceptance']
    staging=C['bound'](request['independent_staging'])
    assert staging['schema']=='foundation-230-original-independent-staging-review-v2'
    assert staging['native_release']==release and staging['current_report']==report
    assert staging['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()==b['boot_id']
    assert staging['reviewed_unix_seconds']<=time.time()<staging['expires_unix_seconds']
    assert staging['expires_unix_seconds']-staging['reviewed_unix_seconds']<=1800
    indexes=[v['shard'] for v in request['classifications']]
    assert indexes and indexes==sorted(set(indexes)) and all(type(i) is int and 0<=i<=3 for i in indexes)
    assert staging['selected_shards']==indexes and staging['reviewed_classifications']==request['classifications']
    assert set(staging['inventory'])==set(CATEGORIES)
    for v in request['classifications']:
        phase='classify-'+str(v['shard'])
        assert v['acceptance']==classification_summary(C)['scopes'][str(v['shard'])]['accepted']
        assert v['acceptance']['path']==str(BASE/'control'/phase/'accepted.json')
        a=C['bound'](v['acceptance'])
        assert a['boot_id']==b['boot_id'] and a['manifest']==b['manifest'] and a['artifact']==b['artifact']
        assert a['phase']==phase and a['classification']['scope']=='accounts-state/'+str(v['shard'])
        C['read_module'](C['COMMON'],C['COMMON_SHA'])['success'](a['unit'],a['invocation_id'],a['pid1_success']['__CURSOR'],a['boot_id'])
    assert staging['retirement_authorized'] is staging['publication_authorized'] is False
    return dict(schema='foundation-230-original-readonly-review-plan-v1',v990_completion=V990,
                inputs=refs,classified_summary=CLASSIFIED,classifier_build=request['classifier_build'],classifications=request['classifications'],independent_staging=request['independent_staging'])

def role_caps(phase,status):
    fields=dict(line.split(':',1) for line in status.splitlines() if ':' in line)
    mask=(1<<2) | ((1<<19) if phase=='proof' else 0)
    assert phase in ('build','proof') and fields['NoNewPrivs'].strip()=='1'
    assert all(int(fields[k].strip(),16)==mask for k in ('CapEff','CapPrm','CapBnd')), 'role-specific Linux capability mismatch'
    return mask

def sandbox(phase):
    mask=role_caps(phase,Path('/proc/self/status').read_text())
    observed=dict(capability_mask=mask,no_new_privileges=True)
    if phase=='proof':
        assert Path('/proc/1/ns/pid').stat().st_ino==Path('/proc/self/ns/pid').stat().st_ino
        assert Path('/proc/1/exe').readlink().name=='systemd'
        v=Path('/proc/1/cgroup').read_text().strip()
        assert v.startswith('0::/') and '\n' not in v
        assert (Path('/sys/fs/cgroup')/v[3:].lstrip('/')).is_dir()
        observed.update(host_pid1=True,pid1_cgroup=v)
    return observed
