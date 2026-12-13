"""Pure source plan/recipe helpers. No execution, admission, filesystem staging or network."""
from pathlib import Path
import hashlib
import json
import re
import runpy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
C=runpy.run_path(str(HERE/'contract.py'))
S='scripts/horizon_foundation_delivery247_20261124/'
RUST='tools/horizon257-source-profile/src/bin/epoch229_98997265_diagnostic_ab.rs'
REVIEW=HERE.with_name('epoch229_98997265_source_review')
REVIEW_SHA='5cc0d5583290034b6f81714915076e0f430265405f55d0a50342a42114f7552b'
PLAN_SHA='6f699639d79e4089502d5570be397ff0f3c5275d81eb565336ef431f31457b96'
FIT_SHA='a712d5b607a2bf476440e4a9adea31aabe1b9c621e4fae5a7c6e04854376644c'
ROLE_SHA='d0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60'
PEER_SHA='c8f1317f728c9de3fa8900d21ae6d2095b2febeb2d6007dfb0a75ea86652d994'
SIG='4hMS9SJ8TAwnjXW15u6wFJhrmjuE95eqtu7TV5VECCHdghUQ3mXChYqcQbdRr9SvwVDunVGd2AjKoy96ALaRus7Y'
URL='https://api.mainnet-beta.solana.com'
UNIT=C['unit']('capture')
BUILD='/var/lib/jetstreamer/horizon229-98997265-diagnostic-ab-build-dec13-v1'


def digest(b):return hashlib.sha256(b).hexdigest()

def ref(x):
    assert set(x)=={'path','sha256'} and isinstance(x['path'],str)
    assert x['path'].startswith('/') and '..' not in Path(x['path']).parts
    C['fixed'](x['sha256'])
    return dict(x)


def request():
    return dict(jsonrpc='2.0',id=98997265,method='getTransaction',params=[SIG,
        dict(commitment='finalized',encoding='base64',maxSupportedTransactionVersion=0)])


def properties():
    return ['AllowedCPUs=0-1','CPUAffinity=0 1','MemoryMax=536870912','MemorySwapMax=0',
            'TasksMax=96','RuntimeMaxSec=90s','UMask=0077','NoNewPrivileges=yes',
            'ProtectSystem=strict','ProtectHome=read-only','PrivateDevices=yes',
            'PrivateNetwork=no','PrivateMounts=yes','CapabilityBoundingSet=CAP_DAC_READ_SEARCH',
            'Restart=no','KillMode=control-group','OOMPolicy=kill','RestrictSUIDSGID=yes',
            'LimitFSIZE=67108864','TemporaryFileSystem=/tmp:size=16M,noswap,nodev,nosuid,mode=1777',
            'ReadWritePaths='+str(C['CONTROL']/'output')]


def source_check():
    for name,sha in [('review.json',REVIEW_SHA),('diagnostic-plan.json',PLAN_SHA)]:
        assert digest((REVIEW/name).read_bytes())==sha
    assert digest((HERE/'fit.py').read_bytes())==FIT_SHA
    assert digest((HERE/'role229.py').read_bytes())==ROLE_SHA
    peer=HERE.with_name('epoch229_99001853_postincident_enrollment_v5')/'peer229.py'
    assert digest(peer.read_bytes())==PEER_SHA
    assert (HERE/'fit.py').read_bytes()==(HERE.with_name('epoch264266_alternate_native')/'fit.py').read_bytes()
    return dict(fit=FIT_SHA,role229=ROLE_SHA,peer229=PEER_SHA,
                native=digest((ROOT/RUST).read_bytes()),review=REVIEW_SHA,plan=PLAN_SHA)


def build_recipe(openssl_sha):
    C['fixed'](openssl_sha)
    p=json.loads((HERE/'compiler-inputs.json').read_bytes())
    source=str(ROOT/RUST)
    out=BUILD+'/output'
    base=p['prefix']
    return dict(schema='foundation-229-98997265-ab-build-recipe-v1',compiler=p,
        source=source,source_sha256=source_check()['native'],
        compiled_include={str(REVIEW/'review.json'):REVIEW_SHA},
        commands=[base+['--test','--emit=link,dep-info',source,'-o',out+'/diagnostic-ab-tests'],
                  [out+'/diagnostic-ab-tests','--test-threads=1'],
                  [out+'/diagnostic-ab-tests','tests::pinned_openssl_ed25519_positive_and_negative','--exact','--ignored','--test-threads=1'],
                  base+['--emit=link,dep-info',source,'-o',out+'/diagnostic-ab']],
        command_environment={"2":{'E229_DIAGNOSTIC_OPENSSL_SHA256':openssl_sha}},
        ordinary_tests=14,explicit_ignored_tests=1,actual_native_tests_run=False,
        acceptance_requires=['All four commands exit zero under separately admitted compiler.',
            'Exactly 14 ordinary tests pass and one is ignored; the named OpenSSL test then passes explicitly.',
            'Record actual Rust source, include, compiler and three rlib hashes and depfile/build scope.',
            'Bind the actual OpenSSL executable SHA and normal runtime library environment to RFC8032 positive and altered-message rejection.',
            'Record actual artifact hash, PID1 success and complete compiler/cgroup drain.'],
        no_new_cargo_dependency_graph=True,replay_authorized=False,publication_authorized=False)


def admission(*,binary,compiler_acceptance,executables,report,fresh_fit,deadline,
              output_device,output_inode,revision):
    """Root supplies actual verified receipts after qualification and its fresh locked fit.

    This pure formatter does not authenticate those claims or grant admission.
    Do not seal or execute its output without the controlling owner's checks.
    """
    source_check()
    assert re.fullmatch('[0-9a-f]{40}',revision)
    assert set(executables)=={'journalctl','curl','openssl'}
    for name,value in executables.items():
        assert ref(value)['path']=='/usr/bin/'+name
    assert ref(binary)['path']==str(C['CONTROL']/'diagnostic-ab')
    assert ref(compiler_acceptance)['path']==BUILD+'/accepted-build.json'
    assert re.fullmatch(r'/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v[0-9]+/completion.json',ref(report)['path'])
    assert isinstance(deadline,int) and not isinstance(deadline,bool) and deadline>0
    assert isinstance(output_device,int) and isinstance(output_inode,int) and min(output_device,output_inode)>0
    return dict(schema='foundation-229-98997265-ab-admission-v1',phase='A+B',unit=UNIT,
        source_revision=revision,self_binary=ref(binary),compiler_acceptance=ref(compiler_acceptance),
        executables={n:ref(x) for n,x in executables.items()},completion=ref(report),fresh_fit=ref(fresh_fit),
        review_sha256=REVIEW_SHA,diagnostic_plan_sha256=PLAN_SHA,
        post229_role_sha256=ROLE_SHA,fit_source_sha256=FIT_SHA,
        cpus=[0,1],excluded_siblings=[64,65],ram_bytes=512<<20,output_bytes=64<<20,
        private_tmpfs_included_bytes=16<<20,runtime_seconds=90,headroom_seconds=150,
        cadence_deadline=deadline,output_device=output_device,output_inode=output_inode,
        url=URL,network_request=request(),service_properties=properties(),
        replay_authorized=False,publication_authorized=False,source_qualified=False)


def permit(*,admission_sha,invocation,pid,ticks,service_start,issued,expires):
    C['fixed'](admission_sha);C['fixed'](invocation,32)
    assert pid>1 and ticks>0 and service_start<=issued<=service_start+15
    assert issued+70<=expires<=service_start+90
    return dict(schema='foundation-229-98997265-ab-permit-v1',admission_sha256=admission_sha,
                unit=UNIT,invocation_id=invocation,main_pid=pid,start_ticks=ticks,
                service_started_unix_seconds=service_start,issued_unix_seconds=issued,
                expires_unix_seconds=expires)


if __name__=='__main__':
    print(json.dumps(dict(schema='foundation-229-98997265-ab-source-check-v1',
                         sources=source_check(),operational_action=False),sort_keys=True))
