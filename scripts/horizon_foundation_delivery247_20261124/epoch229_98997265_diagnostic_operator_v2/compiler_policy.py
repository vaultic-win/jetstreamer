"""Exact A+B compiler policy. Importing this module does no host observation."""
from pathlib import Path
import hashlib,json,re,stat
BASE=Path('/var/lib/jetstreamer')
BUILD=BASE/'horizon229-98997265-diagnostic-ab-build-dec13-v2'
KITS={'build':BUILD}
UNITS={'build':'qa-foundation-229-98997265-diagnostic-ab-build-dec13-v2.service'}
PACKAGE=OPERATOR=Path('scripts/horizon_foundation_delivery247_20261124/epoch229_98997265_diagnostic_compiler_v2')
RUST='tools/horizon257-source-profile/src/bin/epoch229_98997265_diagnostic_ab_v2.rs'
SOURCE_SHA='553ae497b9d97acd8717dae9a90a152ea4ce3c4e529d0d67f83ff89fda576e8f'
REVIEW_PATH='scripts/horizon_foundation_delivery247_20261124/epoch229_98997265_source_review/review.json'
PLAN_PATH='scripts/horizon_foundation_delivery247_20261124/epoch229_98997265_source_review/diagnostic-plan.json'
POLICY={REVIEW_PATH:'5cc0d5583290034b6f81714915076e0f430265405f55d0a50342a42114f7552b',PLAN_PATH:'6f699639d79e4089502d5570be397ff0f3c5275d81eb565336ef431f31457b96'}
TOOLS={'openssl':{'path':'/usr/bin/openssl','sha256':'74c01ffc59480036fe7f3b0a423ba39f93fe68104a9ee4b24e301acc4d65cb91'},
       'curl':{'path':'/usr/bin/curl','sha256':'d90fe31761b6ac228a75507b62186b3ed00ccf1f0fc5c7ce704bbe3936e31343'},
       'journalctl':{'path':'/usr/bin/journalctl','sha256':'3edc1c23c2a22a73a41c27171ca1d3d5cbc0c81fbfc716c56bca7d1f2242f65e'}}
CAPTURES={'scope':'A+B compiler only; no log, RPC, payload or replay access', 'review_sha256':POLICY[REVIEW_PATH],'plan_sha256':POLICY[PLAN_PATH],'host_tools':TOOLS}
INPUT_SHA='ba4e11ae53e7de9604f66905bd949a828d79b33390c9bc6545211fe3219b4ad2'
SELECTORS=('tests::exact_journal_synthetic_identity', 'tests::foreign_journal_refused', 'tests::ambiguous_parent_refused', 'tests::exact_rpc', 'tests::query_seek', 'tests::base64_canonical', 'tests::base58_zeros', 'tests::shortvec_strict', 'tests::http_success', 'tests::http_refusals', 'tests::rpc_null_wrong_slot', 'tests::journal_caps', 'tests::signed_legacy_wire_shape', 'tests::no_extra_instruction_permission')
BACKEND='tests::pinned_openssl_ed25519_positive_and_negative'

def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(st):
    # Reading an old file can change its access time.
    return (st.st_dev, st.st_ino, st.st_size, st.st_uid, st.st_gid, st.st_mode, st.st_nlink,
            st.st_mtime_ns, st.st_ctime_ns)


def stable(path, limit, *, uid=None, mode=None):
    path = Path(path)
    st = path.lstat()
    assert path.is_absolute() and path.resolve(strict=True) == path
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and 0 < st.st_size <= limit
    assert uid is None or st.st_uid == uid
    assert mode is None or stat.S_IMODE(st.st_mode) == mode
    data = path.read_bytes()
    assert len(data) == st.st_size and identity(path.lstat()) == identity(st)
    return data


def require_tests(row, text):
    names = row['required_selectors']
    assert type(row['required_passed']) is int and len(set(names)) == len(names) == row['required_passed']
    ignored = row['required_ignored']
    assert text.count('test result: ok.') == 1
    assert f'test result: ok. {len(names)} passed; 0 failed; {ignored} ignored;' in text
    passed = [s[5:-7] for s in text.splitlines() if s.startswith('test ') and s.endswith(' ... ok')]
    assert sorted(passed) == sorted(names)


def package(tree):
    tree=Path(tree)
    for name,sha in POLICY.items():assert digest(stable(tree/name,1<<20))==sha
    assert digest(stable(tree/RUST,1<<20))==SOURCE_SHA
    assert digest(stable(tree/PACKAGE/'compiler-inputs.json',1<<20))==INPUT_SHA
    return tree/PACKAGE


def rpc_review(tree):
    package(tree)
    return {},CAPTURES


def validate_plans(tree,plans):
    assert plans=={}
    return plans


def check_assets():
    for ref in TOOLS.values():
        p=Path(ref['path']);s=p.lstat()
        assert s.st_gid==0
        assert digest(stable(p,32<<20,uid=0,mode=0o755))==ref['sha256']


def recipes(tree):
    tree=Path(tree);package(tree)
    donor=json.loads(stable(tree/PACKAGE/'compiler-inputs.json',1<<20))
    prefix=donor['prefix'];out=BUILD/'output';native=str(tree/RUST)
    assert prefix[0]==donor['rustc']['path'] and '--edition=2024' in prefix
    commands=[dict(phase='compile-tests',argv=prefix+['--test','--emit=link,dep-info',native,'-o',str(out/'diagnostic-ab-tests')]),
              dict(phase='ordinary-tests',argv=[str(out/'diagnostic-ab-tests'),'--test-threads=1'],required_selectors=SELECTORS,required_passed=14,required_ignored=1),
              dict(phase='exact-ed25519-backend',argv=[str(out/'diagnostic-ab-tests'),BACKEND,'--exact','--ignored','--test-threads=1'],required_selectors=[BACKEND],required_passed=1,required_ignored=0,environment={'E229_DIAGNOSTIC_OPENSSL_SHA256':TOOLS['openssl']['sha256']}),
              dict(phase='compile-normal',argv=prefix+['--emit=link,dep-info',native,'-o',str(out/'diagnostic-ab')])]
    return {'build':dict(cwd=str(tree),rustc=donor['rustc'],dependencies=donor['dependencies'],commands=commands)}


def accepted_build(control,spec):
    assert control['mode']=='build' and control['unit']==UNITS['build']
    assert control['schema']=='foundation-229-98997265-ab-source-bounded-v1'
    assert control['source_sha256']==SOURCE_SHA and control['rpc']==CAPTURES
    assert control['tests_passed'] is control['physically_drained'] is True
    assert control['authenticated_gcs_checked'] is control['original_index_comparison'] is False
    assert control['proposal'] is control['compiler_acceptance'] is None
    for k in ('source_qualified','publication_authorized','replay_admitted','normalization_authorized'):assert control[k] is False
    assert control['artifact']['path']==str(BUILD/'output/diagnostic-ab')
    assert control['commands']==spec['recipes']['build']['commands']
    assert control['pid1_success'].startswith('s=')
    assert re.fullmatch('[0-9a-f]{32}',control['invocation_id']) and int(control['invocation_id'],16)
    assert set(control['depfiles'])=={'diagnostic-ab.d','diagnostic-ab-tests.d'}
    assert control['normal_test_count']==14 and control['ignored_selected_count']==1
    for command,result in zip(control['commands'],control['command_results'],strict=True):
        assert command['phase']==result['phase'] and command['argv']==result['argv'] and result['exit_code']==0
        assert result['environment']==command.get('environment',{})
        if 'required_passed' in command:require_tests(command,result['stdout'])
