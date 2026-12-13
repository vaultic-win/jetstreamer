"""Exact next212 metadata contract; importing neither samples resources nor accesses cache."""
from io import BytesIO
import hashlib,json,re,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='scripts/horizon_foundation_delivery247_20261124/'
SOURCE_DIR=BASE+'epoch212_91692166_source/'
PARENT_DIR=BASE+'epoch212_91692166_parent_after264_v3/'
TESTS=['compatibility::tests::bounded_historical_envelopes_route_to_checkpoint_gated_exact_candidates', 'early_snapshot_tests::focused_qualification_filters_and_requires_canonical_checkpoints', 'epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91656907::retained_91656907_source_rejects_changed_bounds_and_claims', 'epoch212_presence::retained_91656907::retained_91656907_source_rejects_checkpoint_cursor_or_prefix_drift', 'epoch212_presence::retained_91656907::retained_91656907_window_preserves_exact_collisions', 'epoch212_presence::tests::only_the_bound_212_windows_enable_the_correction', 'epoch212_presence::tests::proven_collision_does_not_change_adjacent_presence', 'epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::tests::retained_following_window_requires_both_exact_collisions', 'epoch212_presence::retained_91664048::retained_91664048_window_preserves_exact_collisions', 'epoch212_presence::retained_91664048::retained_91664048_source_rejects_changed_bounds_and_claims', 'epoch212_presence::retained_91664048::retained_91664048_source_rejects_checkpoint_cursor_or_prefix_drift', 'epoch212_presence::retained_91664048::retained_91664048_recovery_rejects_false_original_success_and_identity_drift', 'epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91671049::retained_91671049_window_accepts_exact_three_prefix_collisions', 'epoch212_presence::retained_91671049::retained_91671049_actual_full_presence_matches_finalized', 'epoch212_presence::retained_91677935::retained_91677935_window_accepts_only_three_established_collisions', 'epoch212_presence::retained_91677935::retained_91677935_actual_all_positions_match_finalized', 'epoch212_presence::retained_91685157::retained_91685157_window_accepts_only_three_established_collisions', 'epoch212_presence::retained_91685157::retained_91685157_rejects_unverified_prefix_and_cursor_drift', 'epoch212_presence::retained_91685157::retained_91685157_actual_all_positions_match_finalized', 'epoch212_presence::retained_91692166::retained_91692166_limits_the_fourth_collision_to_the_qualified_span', 'epoch212_presence::retained_91692166::retained_91692166_rejects_checkpoint_cursor_and_closure_drift', 'epoch212_presence::retained_91692166::retained_91692166_rejects_unlinked_or_authorizing_gap_evidence', 'epoch212_presence::retained_91692166::retained_91692166_actual_all_positions_match_finalized']
IGNORED=['epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91671049::retained_91671049_actual_full_presence_matches_finalized', 'epoch212_presence::retained_91677935::retained_91677935_actual_all_positions_match_finalized', 'epoch212_presence::retained_91685157::retained_91685157_actual_all_positions_match_finalized', 'epoch212_presence::retained_91692166::retained_91692166_actual_all_positions_match_finalized']
TC='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/'

def commands():
    common=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--message-format=json-render-diagnostics']
    return dict(release=[TC+'cargo','build',*common],test=[TC+'cargo','test','--no-run',*common])

def recipe_fields(recipe,template=False):
    assert recipe['schema']=='foundation-212-91692166-parent-cargo-recipe-v1'
    fixture={**recipe,'source_census':None,'commit':None,'tree':None,'cwd':None,
             'cargo_lock':dict(recipe['cargo_lock'],path=None)}
    encoded=json.dumps(fixture,sort_keys=True,separators=(',',':')).encode()
    assert hashlib.sha256(encoded).hexdigest()=='55510e20df9e08b64eeb269ab1d26c64dcdb514c345b40e640a34a5273c71d46'
    assert recipe['resolved_features']==[] and recipe['argv']==commands()
    assert recipe['tests']==TESTS and recipe['ignored_tests']==IGNORED
    if template:assert recipe['source_census'] is None
    else:
        r=recipe['source_census']
        assert set(r)=={'path','sha256'} and Path(r['path']).is_absolute()
        assert Path(r['path']).name=='source-candidate.json'
        assert re.fullmatch('[0-9a-f]{64}',r['sha256']) and int(r['sha256'],16)
    assert recipe['environment']['RUSTC']==TC+'rustc' and recipe['environment']['CARGO_NET_OFFLINE']=='true'
    assert recipe['environment']['CARGO_TARGET_DIR']=='/work/target' and not any(k.startswith('JETSTREAMER_EPOCH229_') for k in recipe['environment'])
    assert recipe['proposal']==dict(cpus=[20,21],evidence_bytes=256<<20,image_bytes=12<<30,memory_bytes=28<<30,
        postexit_seconds=180,root_timing_and_admission_required=True,swap_bytes=0,tmpfs_within_memory_bytes=8<<30,wall_seconds=1200)
    assert recipe['cargo_lock']['sha256']=='3ea6eaa2020b2f1962a77ca77eb10f96772f66e5a15923fbda095eb75d9516b0'
    assert recipe['checkpoint_names']==dict(path='/var/lib/jetstreamer/horizon212-91692166-parent-build-dec13-v3/controls/epoch-hashes.txt',sha256='07d88b9f2e919548df44ee436376afc933d531fbf67fa038a18f6f69d1f19265')
    assert recipe['window']=={'epoch': 212, 'bootstrap': 91635541, 'first': 91635542, 'last': 91692166, 'blocks': 49400, 'positions': 56625, 'skips': 7225, 'strict_overlap_positions': 49616, 'strict_overlap_blocks': 43300, 'strict_overlap_skips': 6316, 'new_first': 91685158, 'new_positions': 7009, 'new_blocks': 6100, 'new_skips': 909}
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
    roots.update({'vendor/solana-runtime-3.1.12',SOURCE_DIR,PARENT_DIR,BASE+'epoch212_91692166_parent_retry_v2/',BASE+'epoch212_91692166_parent/'})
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
        'historical-runtime/protocol-schema/src/lib.rs',SOURCE_DIR+'basis.json',SOURCE_DIR+'request-plan.json',
        'jetstreamer-node/src/epoch212_presence_retained91692166.rs',PARENT_DIR+'evidence.py',PARENT_DIR+'incident.py',BASE+'epoch212_91692166_parent/build.py',
        BASE+'epoch212_91685157_source/finalized.bits',BASE+'epoch212_91685157_source/source-prospect.json'}
    assert required<={s['file'] for s in sources}
    return dict(schema='foundation-212-91692166-parent-source-group-v1',source_revision=revision,parent_sources=sources)
