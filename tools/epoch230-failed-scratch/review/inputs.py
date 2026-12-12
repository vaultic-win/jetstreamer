"""Validate the root's selected original classifier evidence; never create a staging attestation."""
import re
import time
from pathlib import Path

BASE=Path('/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-qualification-dec12-v1')
V990=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v990/completion.json',
          sha256='4373fe03334d481ca4c0f73984ff4019dd46b4f06b4011e62ed10784f67f0195')
CATEGORIES=('system_and_user_services_jobs_timers_paths_sockets','on_success_failure_templates_generators_and_environment',
            'gent_queue_retry_and_scheduled_registrations','sealed_prepared_launches_and_delayed_prehooks',
            'native_owner_guard_auxiliary_and_retained_mounts','kernel_handles_namespaces_and_message_queues','reproduction_and_failed_generation_metadata')

def original(C,build_ref):
    assert build_ref['path']==str(BASE/'control/build/accepted.json')
    b=C['bound'](build_ref);m=C['bound'](b['manifest'])
    assert b['manifest']==C['ref'](BASE/'manifest.json') and m['schema']=='foundation-230-failed-scratch-source-qualification-v1'
    assert b['phase']=='build' and b['unit']=='qa-foundation-230-99689371-original-scratch-build-dec12-v1.service'
    assert b['tests_passed']==m['recipe']['tests'] and len(b['tests_passed'])==10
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
    assert staging['schema']=='foundation-230-original-independent-staging-review-v1'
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
        assert v['acceptance']['path']==str(BASE/'control'/phase/'accepted.json')
        a=C['bound'](v['acceptance'])
        assert a['boot_id']==b['boot_id'] and a['manifest']==b['manifest'] and a['artifact']==b['artifact']
        assert a['phase']==phase and a['classification']['scope']=='accounts-state/'+str(v['shard'])
        C['read_module'](C['COMMON'],C['COMMON_SHA'])['success'](a['unit'],a['invocation_id'],a['pid1_success']['__CURSOR'],a['boot_id'])
    assert staging['retirement_authorized'] is staging['publication_authorized'] is False
    return dict(schema='foundation-230-original-readonly-review-plan-v1',v990_completion=V990,
                inputs=refs,classifier_build=request['classifier_build'],classifications=request['classifications'],independent_staging=request['independent_staging'])
