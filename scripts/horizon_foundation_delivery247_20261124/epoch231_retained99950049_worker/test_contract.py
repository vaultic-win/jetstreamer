"""Pure recipe, source-map and transcript checks. No compiler or resource probe."""
from collections import Counter
import hashlib,json,re,subprocess
from pathlib import Path
CANDIDATE = 'epoch231-retained-99950049'
PREDECESSOR = 'epoch231-retained-99941839'
EXPECTED_ARGV = [['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'test', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99941839', '-p', 'jetstreamer-historical-worker-v1-6-20', '--bin', 'jetstreamer-historical-worker-v1-6-20', 'runtime::tests::candidate_range_is_closed_at_both_ends', '--', '--exact', '--test-threads=1'], ['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'build', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99950049', '-p', 'jetstreamer-historical-worker-v1-6-20', '--bin', 'jetstreamer-historical-worker-v1-6-20'], ['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'test', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99950049', '-p', 'jetstreamer-historical-worker-v1-6-20', '--bin', 'jetstreamer-historical-worker-v1-6-20', 'runtime::tests::prefix_shrink_caps_debt_without_changing_consensus_state_or_write_cursor', '--', '--exact', '--test-threads=1'], ['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'test', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99950049', '-p', 'jetstreamer-historical-worker-v1-6-20', '--bin', 'jetstreamer-historical-worker-v1-6-20', 'runtime::tests::candidate_range_is_closed_at_both_ends', '--', '--exact', '--test-threads=1'], ['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'test', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99950049', '-p', 'jetstreamer-historical-worker-v1-6-20', '--test', 'stdio', 'worker_remains_alive_across_framed_requests', '--', '--exact', '--test-threads=1']]
EXPECTED_SCOPES = ['predecessor-boundary', 'candidate-build', 'candidate-test', 'candidate-test', 'candidate-stdio']
SELECTORS = ['runtime::tests::candidate_range_is_closed_at_both_ends', 'runtime::tests::prefix_shrink_caps_debt_without_changing_consensus_state_or_write_cursor', 'runtime::tests::candidate_range_is_closed_at_both_ends', 'worker_remains_alive_across_framed_requests']
SOURCE_MANIFEST = {'files': 285, 'bytes': 4917419, 'sha256': 'f2f74888f615ab1954f7a894e3c6d8f4b064abbfbd305c3cf0a9a72ae3f7468b'}
RUNTIME_TREE = '6d938504827896217cea187985fc7fc2aea4a886'
SOURCE_BASE = '681cb008b59da9967f5f0f072911ff5f82be3bee'
ARTIFACT_CONTRACT = {'candidate_command_index': 1, 'cargo_companion_path': '/work/target/release/jetstreamer-historical-worker-v1-6-20', 'retained_path': '/work/candidate/jetstreamer-historical-worker-v1-6-20', 'stdio_command_index': 4, 'stdio_environment_key': 'JETSTREAMER_WORKER_TEST_EXECUTABLE'}
ENVIRONMENT = {'CARGO_BUILD_JOBS': '2', 'CARGO_INCREMENTAL': '0', 'CARGO_NET_OFFLINE': 'true', 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_OPTIONAL_LOCKS': '0', 'LANG': 'C', 'LC_ALL': 'C', 'LIBCLANG_PATH': '/usr/lib/llvm-21/lib', 'PATH': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin', 'RAYON_NUM_THREADS': '2', 'RUSTC': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/rustc', 'RUSTDOC': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/rustdoc', 'RUST_MIN_STACK': '67108864', 'SOLANA_RAYON_THREADS': '2'}
TOOLS = {'cargo': {'bytes': 21892464, 'path': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'sha256': '53158484d412ad73dfb4f5015f873908a92abbe499a3346de79caf56ce88850b'}, 'rustc': {'bytes': 3073664, 'path': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/rustc', 'sha256': 'be71e4cdbc12300a96d811094600f1ebf8e71ce530c05219416a414513ecdb63'}, 'rustdoc': {'bytes': 9026520, 'path': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/rustdoc', 'sha256': '43d8562f595c9b3df944e5363d94b4a57830c52224d45ebdd0633d1b46f5b9f8'}}
HISTORICAL_DONOR = {'donor_actor': {'path': '/var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/controls/build.py', 'sha256': '24fd124fb9e8c108d158e3696f4899df5b482d07067a1ec03859a7162e25bf2c'}, 'recipe': {'path': '/var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/controls/recipe.json', 'sha256': 'cd56ecf02e9adaaceecb32f9aa7e0a7eaebae0b27efd5d2a277d2669107c96da'}, 'retained_donor': {'path': '/var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/worker-drain.json', 'sha256': 'f4a54472ac46fdeaa5653fac483a968b4272fbe030545bd498619542d82978ca'}}

def validate_recipe(recipe, template=False):
    assert recipe['feature']==CANDIDATE and recipe['argv']==EXPECTED_ARGV
    assert recipe['test_count']==4 and recipe['test_selectors']==SELECTORS
    assert recipe['command_scopes']==EXPECTED_SCOPES and recipe['final_candidate_build_index']==1
    assert recipe['artifact_contract']==ARTIFACT_CONTRACT
    assert recipe['source_manifest']==SOURCE_MANIFEST and recipe['source_base_revision']==SOURCE_BASE
    assert recipe['materialized_runtime_subtree']==RUNTIME_TREE
    assert recipe['environment']==ENVIRONMENT and recipe['toolchain']==TOOLS
    assert recipe['historical_donor']==HISTORICAL_DONOR
    assert recipe['cwd_in_clean_worker_checkout']=='historical-runtime/v1_6_20'
    assert recipe['proposal']==dict(cgroup_bytes=24<<30,home_handback_limit=64<<20,logical_cpus=2,noswap_tmpfs_bytes_included=8<<30,swap_bytes=0,wall_seconds=1000)
    assert recipe['cargo_lock']['sha256']=='d9038a43fe60e95b82fbf96535b15b23fb31dda6a7f04053fdbe514c5408843f'
    assert 'dependency_test_overlay' not in recipe and 'production_source_restored_before_command_index' not in recipe
    assert [a[-4] for a in recipe['argv'] if a[1]=='test']==SELECTORS
    if template: assert recipe['commit'] is None and recipe['tree'] is None
    else:
        assert re.fullmatch('[0-9a-f]{40}',recipe['commit']) and recipe['commit']!='0'*40
        assert re.fullmatch('[0-9a-f]{40}',recipe['tree']) and recipe['tree']!='0'*40
    return True

def validate_transcript(transcript,recipe):
    assert transcript.count('running 1 test')==4
    assert transcript.count('test result: ok. 1 passed; 0 failed')==4
    actual=Counter(line for line in transcript.splitlines() if line.startswith('test ') and line.endswith(' ... ok'))
    assert actual==Counter(f'test {name} ... ok' for name in recipe['test_selectors'])
    return True

def validate_sources(checkout,revision,manifest_path,recipe):
    data=Path(manifest_path).read_bytes();assert hashlib.sha256(data).hexdigest()==SOURCE_MANIFEST['sha256']
    scope=json.loads(data)
    assert len(scope)==SOURCE_MANIFEST['files'] and sum(s['bytes'] for s in scope)==SOURCE_MANIFEST['bytes']
    git=['git','-c','safe.directory='+str(checkout),'-C',str(checkout)]
    def g(*args):return subprocess.check_output([*git,*args])
    listing=g('ls-tree','-r',revision,'--','.cargo/config.toml','historical-runtime/v1_6_20','historical-runtime/fixtures','historical-runtime/protocol-schema').decode()
    tree={p:(mode,kind,oid) for line in listing.splitlines() for header,p in [line.split('\t',1)] for mode,kind,oid in [header.split()]}
    assert tree=={s['file']:(s['mode'],'blob',s['git']) for s in scope}
    assert g('rev-parse',revision+':historical-runtime/v1_6_20').decode().strip()==RUNTIME_TREE
    for row in scope:
        raw=g('show',revision+':'+row['file'])
        assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],row['file']
    if revision==recipe['commit']:
        assert g('rev-parse',revision+'^{tree}').decode().strip()==recipe['tree']
    return True
