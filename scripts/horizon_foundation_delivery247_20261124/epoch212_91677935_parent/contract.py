"""Exact next212 metadata contract; importing neither samples resources nor accesses cache."""
import hashlib,json,re,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE={'path': '/home/ubuntu/.jetstreamer-private/epoch212-91677935-source-dec12-v1/source.json', 'sha256': 'ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34'}
SOURCE_CANONICAL_SHA='ad40eac0484c78cc3011429bea4180b1b5c652d3a9e0717cacd81200112513db'
BASE='scripts/horizon_foundation_delivery247_20261124/'
SOURCE_DIR=BASE+'epoch212_91677935_source/'
PARENT_DIR=BASE+'epoch212_91677935_parent/'
TESTS=['compatibility::tests::bounded_historical_envelopes_route_to_checkpoint_gated_exact_candidates', 'early_snapshot_tests::focused_qualification_filters_and_requires_canonical_checkpoints', 'epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91656907::retained_91656907_source_rejects_changed_bounds_and_claims', 'epoch212_presence::retained_91656907::retained_91656907_source_rejects_checkpoint_cursor_or_prefix_drift', 'epoch212_presence::retained_91656907::retained_91656907_window_preserves_exact_collisions', 'epoch212_presence::tests::only_the_bound_212_windows_enable_the_correction', 'epoch212_presence::tests::proven_collision_does_not_change_adjacent_presence', 'epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::tests::retained_following_window_requires_both_exact_collisions', 'epoch212_presence::retained_91664048::retained_91664048_window_preserves_exact_collisions', 'epoch212_presence::retained_91664048::retained_91664048_source_rejects_changed_bounds_and_claims', 'epoch212_presence::retained_91664048::retained_91664048_source_rejects_checkpoint_cursor_or_prefix_drift', 'epoch212_presence::retained_91664048::retained_91664048_recovery_rejects_false_original_success_and_identity_drift', 'epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91671049::retained_91671049_window_accepts_exact_three_prefix_collisions', 'epoch212_presence::retained_91671049::retained_91671049_actual_full_presence_matches_finalized', 'epoch212_presence::retained_91677935::retained_91677935_window_accepts_only_three_established_collisions', 'epoch212_presence::retained_91677935::retained_91677935_actual_all_positions_match_finalized']
IGNORED=['epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91671049::retained_91671049_actual_full_presence_matches_finalized', 'epoch212_presence::retained_91677935::retained_91677935_actual_all_positions_match_finalized']
TC='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/'

def commands():
    common=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--message-format=json-render-diagnostics']
    return dict(release=[TC+'cargo','build',*common],test=[TC+'cargo','test','--no-run',*common])

def source_fields(reference,data):
    assert reference==SOURCE
    # Exact packet binding preserves every Bank field, raw cursor and provenance flag.
    assert hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()==SOURCE_CANONICAL_SHA
    return True

def prefix_fields(source,prefix):
    source_fields(SOURCE,source)
    assert prefix['admitted'] is False and prefix['future_strict_positions']==35508
    assert prefix['drain_sha256']=='e8d21661b5d661b77a21fa17e897170190b43e34ba80376d2d28341746ee9284'
    assert prefix['full']['sha256']=='6cae9a4c7f7d0a736740caac62d53e58332f9eb94c7741a942145830e60a2dbf'
    assert prefix['strict']['sha256']=='fb4527436d551e445874d5d9d94b35d333ebc2a77ab9abc17b6295f1b42e865b'
    terminal=prefix['native_checkpoint']
    assert prefix['checkpoint_obligations']==source['known_checkpoints']|{'91671049':terminal}
    assert set(terminal)==set(source['known_checkpoints']['91664048'])
    assert terminal['slot']==91671049 and terminal['slot_complete'] is True
    assert terminal['last_blockhash']==source['headers']['91671050']['previousBlockhash']
    assert terminal['next_write_version']==92103290853
    assert prefix['prefix_raw_range']=={'start':source['raw_cold_start'],'end':terminal['next_write_version']}
    assert source['new_bounds']==[terminal['slot']+1,91677935]
    return True

def recipe_fields(recipe,template=False):
    assert recipe['schema']=='foundation-212-91677935-parent-cargo-recipe-v1'
    fixture={**recipe,'commit':None,'tree':None,'cwd':None,
             'cargo_lock':dict(recipe['cargo_lock'],path=None)}
    encoded=json.dumps(fixture,sort_keys=True,separators=(',',':')).encode()
    assert hashlib.sha256(encoded).hexdigest()=='68016c40c8ef07bb1bca3f47befdc35249664a972bc9b269456b6b05093ab17b'
    assert recipe['resolved_features']==[] and recipe['argv']==commands()
    assert recipe['tests']==TESTS and recipe['ignored_tests']==IGNORED
    assert recipe['source_census']==SOURCE
    assert recipe['environment']['RUSTC']==TC+'rustc' and recipe['environment']['CARGO_NET_OFFLINE']=='true'
    assert recipe['environment']['CARGO_TARGET_DIR']=='/work/target' and not any(k.startswith('JETSTREAMER_EPOCH229_') for k in recipe['environment'])
    assert recipe['proposal']==dict(cpus=[20,21],evidence_bytes=256<<20,image_bytes=12<<30,memory_bytes=28<<30,
        postexit_seconds=180,root_timing_and_admission_required=True,swap_bytes=0,tmpfs_within_memory_bytes=8<<30,wall_seconds=1200)
    assert recipe['cargo_lock']['sha256']=='3ea6eaa2020b2f1962a77ca77eb10f96772f66e5a15923fbda095eb75d9516b0'
    assert recipe['checkpoint_names']==dict(path='/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/controls/epoch-hashes.txt',sha256='f064af57b1ae3ebb668431c39e2a566e28388ab819ead4e8930c701ad794f4ee')
    assert recipe['window']=={'epoch': 212, 'bootstrap': 91635541, 'first': 91635542, 'last': 91677935, 'blocks': 37000, 'positions': 42394, 'skips': 5394, 'strict_overlap_positions': 35508, 'strict_overlap_blocks': 31000, 'strict_overlap_skips': 4508, 'new_first': 91671050, 'new_positions': 6886, 'new_blocks': 6000, 'new_skips': 886}
    if template:assert recipe['commit'] is recipe['tree'] is recipe['cwd'] is recipe['cargo_lock']['path'] is None
    else:
        for k in ('commit','tree'):assert re.fullmatch('[0-9a-f]{40}',recipe[k]) and recipe[k]!='0'*40
        assert Path(recipe['cwd']).is_absolute() and recipe['cargo_lock']['path']==str(Path(recipe['cwd'])/'Cargo.lock')
    return True

def feature_closure(cargo):
    assert tomllib.loads(cargo)['features']['default']==[]
    return []

def source_group(repo,revision,donor_names):
    # Retain the donor's singleton files; enumerate all crate/source/watch roots at
    # the final revision, including the new cfg(test) include outside node/src.
    git=['git','-c','safe.directory='+str(repo),'-C',str(repo)]
    roots={n.split('/')[0] for n in donor_names if n.startswith(('jetstreamer-','historical-runtime/'))}
    roots.update({'vendor/solana-runtime-3.1.12',SOURCE_DIR,PARENT_DIR})
    names=set(donor_names)
    listing=subprocess.check_output([*git,'ls-tree','-rz',revision,'--',*sorted(roots)])
    for row in listing.split(b'\0'):
        if row:names.add(row.decode().split('\t',1)[1])
    sources=[]
    for name in sorted(names):
        row=subprocess.check_output([*git,'ls-tree',revision,'--',name]).decode().strip()
        assert row,('missing inherited parent source',name)
        header,path=row.split('\t');mode,kind,oid=header.split();assert kind=='blob' and path==name and mode in {'100644','100755','120000'}
        body=subprocess.check_output([*git,'show',revision+':'+name])
        sources.append(dict(file=name,mode=mode,git=oid,bytes=len(body),sha256=hashlib.sha256(body).hexdigest()))
    required={'jetstreamer-node/src/epoch212_presence.rs','jetstreamer-node/src/epoch212_presence_retained91677935.rs',
        'historical-runtime/protocol-schema/src/lib.rs',SOURCE_DIR+'source-prospect.json',SOURCE_DIR+'finalized.bits',SOURCE_DIR+'qualification-plan.json'}
    assert required<={s['file'] for s in sources}
    return dict(schema='foundation-212-91677935-parent-source-group-v1',source_revision=revision,parent_sources=sources)
