"""Pure recipe, source-map and transcript checks. No compiler or resource probe."""
from collections import Counter
import hashlib,json,re,subprocess
from pathlib import Path
CANDIDATE = 'epoch231-retained-99958116'
PREDECESSOR = 'epoch231-retained-99950049'
EXPECTED_ARGV = [['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'test', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99950049', '-p', 'jetstreamer-historical-worker-v1-6-20', '--bin', 'jetstreamer-historical-worker-v1-6-20', 'runtime::tests::candidate_range_is_closed_at_both_ends', '--', '--exact', '--test-threads=1'], ['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'build', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99958116', '-p', 'jetstreamer-historical-worker-v1-6-20', '--bin', 'jetstreamer-historical-worker-v1-6-20'], ['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'test', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99958116', '-p', 'jetstreamer-historical-worker-v1-6-20', '--bin', 'jetstreamer-historical-worker-v1-6-20', 'runtime::tests::prefix_shrink_caps_debt_without_changing_consensus_state_or_write_cursor', '--', '--exact', '--test-threads=1'], ['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'test', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99958116', '-p', 'jetstreamer-historical-worker-v1-6-20', '--bin', 'jetstreamer-historical-worker-v1-6-20', 'runtime::tests::candidate_range_is_closed_at_both_ends', '--', '--exact', '--test-threads=1'], ['/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'test', '--offline', '--locked', '--release', '--no-default-features', '--jobs', '2', '--features', 'epoch231-retained-99958116', '-p', 'jetstreamer-historical-worker-v1-6-20', '--test', 'stdio', 'worker_remains_alive_across_framed_requests', '--', '--exact', '--test-threads=1']]
EXPECTED_SCOPES = ['predecessor-boundary', 'candidate-build', 'candidate-test', 'candidate-test', 'candidate-stdio']
SELECTORS = ['runtime::tests::candidate_range_is_closed_at_both_ends', 'runtime::tests::prefix_shrink_caps_debt_without_changing_consensus_state_or_write_cursor', 'runtime::tests::candidate_range_is_closed_at_both_ends', 'worker_remains_alive_across_framed_requests']
SOURCE_MANIFEST = {'bytes': 4924701, 'files': 291, 'sha256': 'd3b43928e8b2720a4bb61ef369254aa5beb65dd2677b1095d26f7ee3266ddff7'}
RUNTIME_TREE = '6a947540ef8edd45f19fc371c94842f206ad5301'
SOURCE_BASE = '43f84c29889102144895948481056aea80bd9ab5'
ARTIFACT_CONTRACT = {'candidate_command_index': 1, 'cargo_companion_path': '/work/target/release/jetstreamer-historical-worker-v1-6-20', 'retained_path': '/work/candidate/jetstreamer-historical-worker-v1-6-20', 'stdio_command_index': 4, 'stdio_environment_key': 'JETSTREAMER_WORKER_TEST_EXECUTABLE'}
ENVIRONMENT = {'CARGO_BUILD_JOBS': '2', 'CARGO_INCREMENTAL': '0', 'CARGO_NET_OFFLINE': 'true', 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_OPTIONAL_LOCKS': '0', 'LANG': 'C', 'LC_ALL': 'C', 'LIBCLANG_PATH': '/usr/lib/llvm-21/lib', 'PATH': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin', 'RAYON_NUM_THREADS': '2', 'RUSTC': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/rustc', 'RUSTDOC': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/rustdoc', 'RUST_MIN_STACK': '67108864', 'SOLANA_RAYON_THREADS': '2'}
TOOLS = {'cargo': {'bytes': 21892464, 'path': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo', 'sha256': '53158484d412ad73dfb4f5015f873908a92abbe499a3346de79caf56ce88850b'}, 'rustc': {'bytes': 3073664, 'path': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/rustc', 'sha256': 'be71e4cdbc12300a96d811094600f1ebf8e71ce530c05219416a414513ecdb63'}, 'rustdoc': {'bytes': 9026520, 'path': '/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/rustdoc', 'sha256': '43d8562f595c9b3df944e5363d94b4a57830c52224d45ebdd0633d1b46f5b9f8'}}
HISTORICAL_DONOR = {'donor_actor': {'path': '/var/lib/jetstreamer/horizon231-99950049-retained-worker-build-dec12-v1/controls/build.py', 'sha256': '4d4e024e0c7cf5a30b331cdb2531a8b926afa2ad620215b642e3165687a2b399'}, 'recipe': {'path': '/var/lib/jetstreamer/horizon231-99950049-retained-worker-build-dec12-v1/controls/recipe.json', 'sha256': 'eed41557e9fbca5ac8185458f82c12fae568b7998d5607d028f9344f4abab573'}, 'retained_donor': {'path': '/var/lib/jetstreamer/horizon231-99950049-retained-worker-build-dec12-v1/worker-drain.json', 'sha256': '22caffc439a6153a6348fc74304c353d26b53f08095527a2ab8beeb8c19b5efb'}}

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


def validate_published(checkout,tip,manifest_path,recipe,lineage_path):
    data=Path(manifest_path).read_bytes();assert hashlib.sha256(data).hexdigest()==SOURCE_MANIFEST['sha256']
    lineage=json.loads(Path(lineage_path).read_bytes());assert lineage['build']==SOURCE_BASE
    assert lineage['worker_manifest']==SOURCE_MANIFEST
    g=lambda *args:subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(checkout),'-C',str(checkout),*args])
    g('merge-base','--is-ancestor',lineage['base'],SOURCE_BASE)
    g('merge-base','--is-ancestor',SOURCE_BASE,tip)
    assert set(g('diff','--name-only',lineage['base'],SOURCE_BASE).decode().splitlines())==set(lineage['copies'])
    rows=json.loads(data)
    for row in rows:
        path=row['file'];route=lineage['copies'].get(path)
        if route:
            assert hashlib.sha256(g('show',tip+':'+path)).hexdigest()==route['restored_sha256']
            assert route['compiled_sha256']==row['sha256']
            path=route['copy']
        assert hashlib.sha256(g('show',tip+':'+path)).hexdigest()==row['sha256'],path
    return True


def source_acceptance(bound,success,lineage_path):
    lineage=json.loads(Path(lineage_path).read_bytes())
    acceptance=lineage['source_acceptance'];proposal=lineage['source_proposal']
    assert acceptance=={'path':'/var/lib/jetstreamer/horizon231-99958116-retained-source-build-dec12-v1/accepted-build.json','sha256':'827ec6a27059b06c1d54173dc59cdf081355d3f68e0f0f6a2d085d37a412c909'}
    assert proposal=={'path':'/var/lib/jetstreamer/horizon231-99958116-retained-source-build-dec12-v1/output/source-candidate.json','sha256':'42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7'}
    b=bound(acceptance);src=bound(proposal)
    assert b['proposal']==proposal and b['tests_passed'] and b['cgroup_drained']
    assert b['actual_source_validation_succeeded'] and b['normal_test_count']==7 and b['ignored_test_count']==1
    assert b['publication_authorized'] is b['archive_payload_scanned'] is False
    assert src['epoch']==231 and src['bootstrap_slot']==99919374 and src['last_slot']==99958116
    assert (src['positions'],src['blocks'],src['skips'])==(38742,35600,3142)
    assert src['new_worker_parent_required'] and src['runtime_binary_reuse_permitted'] is False
    assert src['predecessor_composite']['sha256']=='1d040182389e40b8939487b4b8bf5b38e578245271a7504cd77cc84491eea503'
    assert src['normalization_authorized'] is src['publication_authorized'] is False
    launch=bound(b['launch']);ad=bound(launch['admission'])
    assert b['invocation_id']==launch['owner']['InvocationID'] and b['admission']==launch['admission']
    cursor=b['pid1_success'];assert ';b=' in cursor
    boot=cursor.split(';b=',1)[1].split(';',1)[0]
    success(ad['unit'],b['invocation_id'],cursor,boot)
    return src
