"""Pure retained231 recipe/evidence contracts; no compiler or admission."""
from pathlib import Path
import hashlib,json,re,subprocess,tomllib
FEATURE='epoch231-retained-99958116-diagnostic'
FEATURES=['epoch231-adjacent-99849803-diagnostic','epoch231-adjacent-99857650-diagnostic','epoch231-adjacent-99865367-diagnostic','epoch231-adjacent-99873490-diagnostic','epoch231-adjacent-99881173-diagnostic','epoch231-checkpoint-continuation-diagnostic','epoch231-hourly-checkpoint-diagnostic','epoch231-retained-99958116-diagnostic']
PREFIX='checkpoint_continuation231::adjacent::route::tests::'
TESTS=[PREFIX+n for n in ["retained_requires_all_six_checkpoints", "actual_source_checkpoints_and_recovered_predecessor","retained_successor_plan_requires_build_bound_worker_and_source_pins"]]+[
"checkpoint_continuation231::adjacent::tests::adjacent_dispatch_requires_exact_scope",
"checkpoint_continuation231::adjacent::tests::adjacent_restart_keeps_the_terminal_checkpoint_pending_until_replay",
"checkpoint_continuation231::tests::entrypoint_rejects_other_plans_and_routes_before_dispatch",
"checkpoint_continuation231::tests::restart_checks_native_consensus_and_uses_only_the_live_initialized_cursor"]
TESTS.append(PREFIX+'retained_retry_requires_fresh_unit_and_root_together')
IGNORED=[PREFIX+"actual_source_checkpoints_and_recovered_predecessor"]
SOURCE={'path':'/var/lib/jetstreamer/horizon231-99958116-retained-source-build-dec12-v1/output/source-candidate.json','sha256':'42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7'}
TC='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/'
REQUIRED_ENV={'JETSTREAMER_EPOCH231_99958116_SOURCE_SHA256','JETSTREAMER_EPOCH231_99958116_WORKER_SHA256'}

def commands():
    common=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--features',FEATURE]
    return [[TC+'cargo','build',*common,'--message-format=json-render-diagnostics'],
            [TC+'cargo','test','--no-run',*common,'--message-format=json-render-diagnostics']]

def test_command(harness,name):
    assert name in TESTS and Path(harness).is_absolute()
    return [str(harness),name,*(['--ignored'] if name in IGNORED else []),'--exact','--test-threads=1']

def harness_artifact(messages,package,features):
    assert messages and messages[-1]=={'reason':'build-finished','success':True}
    rows=[r for r in messages if r.get('reason')=='compiler-artifact' and r.get('package_id')==package and r.get('executable') and r.get('target',{}).get('name')=='jetstreamer-node']
    assert len(rows)==1
    row=rows[0];assert row['profile']['test'] is True and sorted(row['features'])==sorted(features)
    path=Path(row['executable']);rel=path.relative_to('/work')
    assert rel.parts[:3]==('target','release','deps') and '..' not in rel.parts and str(path) in row['filenames']
    return path

def recipe_fields(recipe,template=False):
    assert recipe['feature']==FEATURE and recipe['resolved_features']==FEATURES
    assert recipe['test_selectors']==TESTS and recipe['ignored_tests']==IGNORED and recipe['argv']==commands()
    assert set(recipe['late_bound_environment'])==REQUIRED_ENV
    assert 'post_build' not in recipe and recipe['environment']['RUSTC']==TC+'rustc'
    assert recipe['environment']['CARGO_NET_OFFLINE']=='true' and recipe['environment']['CARGO_TARGET_DIR']=='/work/target'
    assert recipe['proposal']['logical_cpu_ids']==[16,17] and recipe['proposal']['excluded_smt_cpu_ids']==[80,81]
    assert recipe['proposal']['wall_seconds']==900 and recipe['proposal']['postexit_verification_allowance_seconds']==180
    assert recipe['proposal']['cgroup_bytes']==28<<30 and recipe['proposal']['private_ext4_hard_cap']==12<<30
    assert recipe['proposal']['tmpfs_bytes_included']==8<<30 and recipe['proposal']['swap_bytes']==0
    assert recipe['cargo_lock']['sha256']=='3ea6eaa2020b2f1962a77ca77eb10f96772f66e5a15923fbda095eb75d9516b0'
    if template:assert recipe['commit'] is recipe['tree'] is recipe['cwd'] is None
    else:
        for k in ['commit','tree']:assert re.fullmatch('[0-9a-f]{40}',recipe[k]) and recipe[k]!='0'*40
        assert Path(recipe['cwd']).is_absolute()
    return True

def test_results(recipe,results):
    recipe_fields(recipe)
    assert set(results)==set(TESTS) and len(results)==len(TESTS)
    for name,txt in results.items():
        lines=txt.splitlines()
        assert lines.count('test '+name+' ... ok')==1 and txt.count('running 1 test')==1
        assert txt.count('test result: ok. 1 passed; 0 failed')==1
    return True

def feature_closure(cargo):
    table=tomllib.loads(cargo)['features'];found=set()
    def visit(name):
        assert name in table
        if name in found:return
        found.add(name)
        for child in table[name]:assert '/' not in child and not child.startswith('dep:');visit(child)
    visit(FEATURE);assert found==set(FEATURES)
    return sorted(found)

def source_fields(reference,data):
    assert reference==SOURCE
    assert data['schema']=='foundation-231-99958116-retained-source-candidate-v1' and data['epoch']==231
    assert [data[k] for k in ['bootstrap_slot','first_slot','last_slot','positions','blocks','skips']]==[99919374,99919375,99958116,38742,35600,3142]
    assert data['new_segment']==dict(first=99950050,last=99958116,positions=8067,blocks=7600,skips=467)
    overlap=data['strict_overlap']
    assert [overlap[k] for k in ['positions','blocks','skips','raw_write_end_exclusive']]==[30675,28000,2675,118376056735]
    assert overlap['cursor_normalization_authorized'] is False and overlap['all_ten_checkpoint_fields_required'] is True
    assert data['predecessor_composite']['sha256']=='1d040182389e40b8939487b4b8bf5b38e578245271a7504cd77cc84491eea503'
    assert data['new_worker_parent_required'] is True and data['new_snapshot_payload_bytes']==0
    assert data['normalization_authorized'] is data['original_unit_succeeded'] is False
    assert data['replay_admitted'] is data['publication_authorized'] is False
    return True

def source_group(repo,revision,donor_names):
    # Bind all source files under the donor's crate roots, plus its exact singleton inputs.
    git=['git','-c','safe.directory='+str(repo),'-C',str(repo)]
    roots={n.split('/')[0] for n in donor_names if n.startswith(('jetstreamer-','historical-runtime/'))}
    roots.add('vendor/solana-runtime-3.1.12')
    names=set(donor_names)
    listing=subprocess.check_output([*git,'ls-tree','-rz',revision,'--',*sorted(roots)])
    for row in listing.split(b'\0'):
        if row:names.add(row.decode().split('\t',1)[1])
    sources=[]
    for name in sorted(names):
        row=subprocess.check_output([*git,'ls-tree',revision,'--',name]).decode().strip()
        if not row:continue
        header,path=row.split('\t');mode,kind,oid=header.split();assert kind=='blob' and path==name and mode in {'100644','100755','120000'}
        body=subprocess.check_output([*git,'show',revision+':'+name])
        sources.append(dict(file=name,mode=mode,git=oid,bytes=len(body),sha256=hashlib.sha256(body).hexdigest()))
    required={'jetstreamer-node/src/checkpoint_continuation231/adjacent/retained_99958116.rs','historical-runtime/protocol-schema/src/lib.rs'}
    assert required<={s['file'] for s in sources}
    return dict(schema='foundation-231-99958116-parent-source-group-v1',source_revision=revision,parent_sources=sources)
