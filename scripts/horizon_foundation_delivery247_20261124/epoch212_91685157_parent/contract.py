"""Exact next212 metadata contract; importing neither samples resources nor accesses cache."""
from io import BytesIO
import hashlib,json,re,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE={'path': '/home/ubuntu/.jetstreamer-private/epoch212-91685157-source-dec12-v1/source.json', 'sha256': 'b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10'}
SOURCE_CANONICAL_SHA='9ec80fb57995e0823d83e4df952797d7f520f5b2e3a00dd55584bcd8bb688fc5'
BASE='scripts/horizon_foundation_delivery247_20261124/'
SOURCE_DIR=BASE+'epoch212_91685157_source/'
PARENT_DIR=BASE+'epoch212_91685157_parent/'
TESTS=['compatibility::tests::bounded_historical_envelopes_route_to_checkpoint_gated_exact_candidates', 'early_snapshot_tests::focused_qualification_filters_and_requires_canonical_checkpoints', 'epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91656907::retained_91656907_source_rejects_changed_bounds_and_claims', 'epoch212_presence::retained_91656907::retained_91656907_source_rejects_checkpoint_cursor_or_prefix_drift', 'epoch212_presence::retained_91656907::retained_91656907_window_preserves_exact_collisions', 'epoch212_presence::tests::only_the_bound_212_windows_enable_the_correction', 'epoch212_presence::tests::proven_collision_does_not_change_adjacent_presence', 'epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::tests::retained_following_window_requires_both_exact_collisions', 'epoch212_presence::retained_91664048::retained_91664048_window_preserves_exact_collisions', 'epoch212_presence::retained_91664048::retained_91664048_source_rejects_changed_bounds_and_claims', 'epoch212_presence::retained_91664048::retained_91664048_source_rejects_checkpoint_cursor_or_prefix_drift', 'epoch212_presence::retained_91664048::retained_91664048_recovery_rejects_false_original_success_and_identity_drift', 'epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91671049::retained_91671049_window_accepts_exact_three_prefix_collisions', 'epoch212_presence::retained_91671049::retained_91671049_actual_full_presence_matches_finalized', 'epoch212_presence::retained_91677935::retained_91677935_window_accepts_only_three_established_collisions', 'epoch212_presence::retained_91677935::retained_91677935_actual_all_positions_match_finalized', 'epoch212_presence::retained_91685157::retained_91685157_window_accepts_only_three_established_collisions', 'epoch212_presence::retained_91685157::retained_91685157_rejects_unverified_prefix_and_cursor_drift', 'epoch212_presence::retained_91685157::retained_91685157_actual_all_positions_match_finalized']
IGNORED=['epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91671049::retained_91671049_actual_full_presence_matches_finalized', 'epoch212_presence::retained_91677935::retained_91677935_actual_all_positions_match_finalized', 'epoch212_presence::retained_91685157::retained_91685157_actual_all_positions_match_finalized']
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
    assert hashlib.sha256(json.dumps(prefix,sort_keys=True,separators=(",",":")).encode()).hexdigest()=="e488c5ae94bca8dd9525f6707d11ecb645e9a4e31137dd2fe89c7c4cf7efcb5e"
    assert prefix['admitted'] is False and prefix['future_strict_positions']==42394
    assert prefix['drain_sha256']=='a935bceb7eb8ee6ff115e2bfe4ac21d5f0517323dc1c28672099f66b37db10f9'
    assert prefix['full']['sha256']=='37b92009dd0388f034937de07a6322599c47119133b5452e97fd9388ded187fe'
    assert prefix['strict']['sha256']=='779f8212811ef69388520439fc95166497db079e0c59e68b4269f8282bea9492'
    terminal=prefix['native_checkpoint']
    assert prefix['checkpoint_obligations']==source['known_checkpoints']|{'91677935':terminal}
    assert set(terminal)==set(source['known_checkpoints']['91671049'])
    assert terminal['slot']==91677935 and terminal['slot_complete'] is True
    assert terminal['last_blockhash']==source['headers']['91677936']['previousBlockhash']
    assert terminal['next_write_version']==92118811955
    assert prefix['prefix_raw_range']=={'start':source['raw_cold_start'],'end':terminal['next_write_version']}
    assert source['new_bounds']==[terminal['slot']+1,91685157]
    return True

def recipe_fields(recipe,template=False):
    assert recipe['schema']=='foundation-212-91685157-parent-cargo-recipe-v1'
    fixture={**recipe,'commit':None,'tree':None,'cwd':None,
             'cargo_lock':dict(recipe['cargo_lock'],path=None)}
    encoded=json.dumps(fixture,sort_keys=True,separators=(',',':')).encode()
    assert hashlib.sha256(encoded).hexdigest()=='168f8b63f66f9e3b84624a51787af25cd6681aef25925cda83d39a2177d3b2a5'
    assert recipe['resolved_features']==[] and recipe['argv']==commands()
    assert recipe['tests']==TESTS and recipe['ignored_tests']==IGNORED
    assert recipe['source_census']==SOURCE
    assert recipe['environment']['RUSTC']==TC+'rustc' and recipe['environment']['CARGO_NET_OFFLINE']=='true'
    assert recipe['environment']['CARGO_TARGET_DIR']=='/work/target' and not any(k.startswith('JETSTREAMER_EPOCH229_') for k in recipe['environment'])
    assert recipe['proposal']==dict(cpus=[20,21],evidence_bytes=256<<20,image_bytes=12<<30,memory_bytes=28<<30,
        postexit_seconds=180,root_timing_and_admission_required=True,swap_bytes=0,tmpfs_within_memory_bytes=8<<30,wall_seconds=1200)
    assert recipe['cargo_lock']['sha256']=='3ea6eaa2020b2f1962a77ca77eb10f96772f66e5a15923fbda095eb75d9516b0'
    assert recipe['checkpoint_names']==dict(path='/var/lib/jetstreamer/horizon212-91685157-parent-build-dec12-v1/controls/epoch-hashes.txt',sha256='14e2731a80b2ae0842b3c5416bed2f0a1fd8e758651e9b4da6434f1ef52923c3')
    assert recipe['window']=={'epoch': 212, 'bootstrap': 91635541, 'first': 91635542, 'last': 91685157, 'blocks': 43300, 'positions': 49616, 'skips': 6316, 'strict_overlap_positions': 42394, 'strict_overlap_blocks': 37000, 'strict_overlap_skips': 5394, 'new_first': 91677936, 'new_positions': 7222, 'new_blocks': 6300, 'new_skips': 922}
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
    inherited=set(donor_names)
    assert len(inherited)==len(donor_names)
    # Hash immutable Git objects in batches instead of spawning two Git processes per path.
    listing=subprocess.check_output([*git,'ls-tree','-rz','--full-tree',revision])
    entries={}
    for row in listing.split(b'\0'):
        if not row:
            continue
        header,name=row.decode().split('\t',1)
        if name not in inherited and not any(name.startswith(root.rstrip('/')+'/') for root in roots):
            continue
        mode,kind,oid=header.split()
        assert kind=='blob' and mode in {'100644','100755','120000'}
        assert name not in entries and re.fullmatch('[0-9a-f]{40}',oid)
        entries[name]=(mode,oid)
    assert inherited<=set(entries),('missing inherited parent sources',inherited-set(entries))
    sources=[]
    names=sorted(entries)
    for offset in range(0,len(names),64):
        batch=names[offset:offset+64]
        ids=''.join(entries[name][1]+'\n' for name in batch).encode()
        stream=BytesIO(subprocess.check_output([*git,'cat-file','--batch'],input=ids))
        for name in batch:
            mode,oid=entries[name]
            actual,kind,length=stream.readline().decode().split()
            assert (actual,kind)==(oid,'blob')
            body=stream.read(int(length))
            assert len(body)==int(length) and stream.read(1)==b'\n'
            assert hashlib.sha1(b'blob '+length.encode()+b'\0'+body).hexdigest()==oid
            sources.append(dict(file=name,mode=mode,git=oid,bytes=len(body),sha256=hashlib.sha256(body).hexdigest()))
        assert not stream.read()
    required={'jetstreamer-node/src/epoch212_presence.rs','jetstreamer-node/src/epoch212_presence_retained91685157.rs',
        'historical-runtime/protocol-schema/src/lib.rs',SOURCE_DIR+'source-prospect.json',SOURCE_DIR+'finalized.bits',SOURCE_DIR+'qualification-plan.json'}
    assert required<={s['file'] for s in sources}
    return dict(schema='foundation-212-91685157-parent-source-group-v1',source_revision=revision,parent_sources=sources)
