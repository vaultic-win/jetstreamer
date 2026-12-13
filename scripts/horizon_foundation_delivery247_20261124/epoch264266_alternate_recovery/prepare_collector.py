"""Pure in-memory sealer manifest and root operator recipe. No staging or launch."""
from pathlib import Path
import hashlib,json,runpy
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'collector.py'))
FILES=('collector.py','owner.py','original_alternate_headers.py','recovery-policy.json','fit.py','role229.py','contract.py')
SHARED={'peer229.py':('epoch229_99001853_postincident_enrollment_v5/peer229.py','c8f1317f728c9de3fa8900d21ae6d2095b2febeb2d6007dfb0a75ea86652d994'),
        'operator_io.py':('epoch231_99958116_launcher_v4/operator_io.py','471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61')}


def render():
    members=[]
    for name in (*FILES,*SHARED):
        source=HERE.parent/SHARED[name][0] if name in SHARED else HERE/name
        sha=hashlib.sha256(source.read_bytes()).hexdigest()
        if name in SHARED:assert sha==SHARED[name][1]
        members.append(dict(name=name,source=str(source),sha256=sha,mode=0o444))
    b=C['policy']();kit=b['kit']
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=kit,members=members)
    return dict(deployment_plan=plan,release=C['manifest'](),release_sha256=C['release'](),
        unit=b['unit'],properties=C['properties'](),argv=['/usr/bin/python3','-IB',kit+'/collector.py',C['release'](),'ACTUAL_ADMISSION_SHA256'],
        full_fit=dict(source_sha256='a712d5b607a2bf476440e4a9adea31aabe1b9c621e4fae5a7c6e04854376644c',role_sha256='d0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60',
            schema='foundation-264-alternate-collector-fit-v2',required_fields=['completion','census','evidence','fit','created'],memory_bytes=128<<20,disk_bytes=2<<20,cpus=[30,31],excluded_siblings=[94,95],
            execution_seconds=60,reporting_headroom_seconds=90),
        required_admission_fields=['schema=foundation-264-alternate-collector-admission-v2','unit','release_sha256','actor','properties','failed_capture','retrieval','fresh_fit','cadence_deadline','output_directory','source_qualified=false','replay_admitted=false','publication_authorized=false'],
        required_permit_fields=['schema=foundation-264-alternate-collector-permit-v2','admission_sha256','unit','invocation_id','pid','ticks','issued','expires'],
        root_sequence=['Publish and verify exact source containment; qualify all members and frozen release against the new native basis.',
            'Use the qualified sealer on this exact plan. Create fresh root:root 0700 KIT/output and the separate collector-owner directory. No original directory changes.',
            'Read the latest accepted compatible report; under the existing cycle lock run unchanged full fit.live on the original current native census with this contract. Save full fit, actual source publication, and immutable admission.',
            'Start exactly one inert Type=exec invocation-gated collector service with the exact properties and argv. Verify original owner set, guards, E229 closure, actual IID/PID/ticks/exe/cgroup/private network and mount namespace, effective settings, and fit.confirm before release.',
            'Write immutable owner launch (owner, admission, start_ticks, private_namespace); write KIT/launch.json permit tied to that actual invocation and a fresh deadline; fsync empty launch.ready marker last. The actor waits at most 15s.',
            'After exact actor exit, save owner exit {exit,launch,admission,report,stdout,stderr}; the report is actual parsed stdout reference. Run owner.py --launch-sha ACTUAL --exit-sha ACTUAL once closed.',
            'Only owner.py genuine PID1 success plus physical/cgroup/namespace drain yields the new collector drain. Retain original exit1 and all bytes. No retry or E264 RPC permitted.'],
        operational_action=False,qualification=False,source_qualified=False,replay_admitted=False,publication_authorized=False)


if __name__=='__main__':print(json.dumps(render(),sort_keys=True,indent=2))
