"""Exact next212 metadata contract; importing neither samples resources nor accesses cache."""
import hashlib,json,re,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE={'path':'/var/lib/jetstreamer/horizon212-91664048-retained-source-inputs-v1/source-prospect.json','sha256':'55beec7127bd357e0e1815fbfec2a5e972680ee7d387e0b2383db23e23699b88'}
SOURCE_CANONICAL_SHA='668322b5f086ff4ce7674e4e6c7e5c7407fb12754a428ff20305bc988c2f4f0d'
BASE='scripts/horizon_foundation_delivery247_20261124/'
SOURCE_DIR=BASE+'epoch212_91664048_source/'
PARENT_DIR=BASE+'epoch212_91664048_parent/'
TESTS=['compatibility::tests::bounded_historical_envelopes_route_to_checkpoint_gated_exact_candidates', 'early_snapshot_tests::focused_qualification_filters_and_requires_canonical_checkpoints', 'epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91656907::retained_91656907_source_rejects_changed_bounds_and_claims', 'epoch212_presence::retained_91656907::retained_91656907_source_rejects_checkpoint_cursor_or_prefix_drift', 'epoch212_presence::retained_91656907::retained_91656907_window_preserves_exact_collisions', 'epoch212_presence::tests::only_the_bound_212_windows_enable_the_correction', 'epoch212_presence::tests::proven_collision_does_not_change_adjacent_presence', 'epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::tests::retained_following_window_requires_both_exact_collisions', 'epoch212_presence::retained_91664048::retained_91664048_window_preserves_exact_collisions', 'epoch212_presence::retained_91664048::retained_91664048_source_rejects_changed_bounds_and_claims', 'epoch212_presence::retained_91664048::retained_91664048_source_rejects_checkpoint_cursor_or_prefix_drift', 'epoch212_presence::retained_91664048::retained_91664048_recovery_rejects_false_original_success_and_identity_drift', 'epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry']
IGNORED=['epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry', 'epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry']
TC='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/'

def commands():
    common=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--message-format=json-render-diagnostics']
    return dict(release=[TC+'cargo','build',*common],test=[TC+'cargo','test','--no-run',*common])

def source_fields(reference,data):
    assert reference==SOURCE
    # Exact packet binding preserves every Bank field, raw cursor and provenance flag.
    assert hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()==SOURCE_CANONICAL_SHA
    return True

def recipe_fields(recipe,template=False):
    assert recipe['schema']=='foundation-212-91664048-parent-cargo-recipe-v1'
    assert recipe['resolved_features']==[] and recipe['argv']==commands()
    assert recipe['tests']==TESTS and recipe['ignored_tests']==IGNORED
    assert recipe['source_census']==SOURCE
    assert recipe['environment']['RUSTC']==TC+'rustc' and recipe['environment']['CARGO_NET_OFFLINE']=='true'
    assert recipe['environment']['CARGO_TARGET_DIR']=='/work/target' and not any(k.startswith('JETSTREAMER_EPOCH229_') for k in recipe['environment'])
    assert recipe['proposal']==dict(cpus=[38,39],evidence_bytes=256<<20,image_bytes=12<<30,memory_bytes=28<<30,
        postexit_seconds=180,root_timing_and_admission_required=True,swap_bytes=0,tmpfs_within_memory_bytes=8<<30,wall_seconds=1200)
    assert recipe['cargo_lock']['sha256']=='3ea6eaa2020b2f1962a77ca77eb10f96772f66e5a15923fbda095eb75d9516b0'
    assert recipe['checkpoint_names']==dict(path='/var/lib/jetstreamer/horizon212-91664048-parent-build-dec11-v1/controls/epoch-hashes.txt',sha256='b83408bc8aa4fe839b07608c0459cba457b9508dbe9368b3e36829b4f1dd57da')
    assert recipe['window']==dict(epoch=212,bootstrap=91635541,first=91635542,last=91664048,positions=28507,blocks=24900,skips=3607,
        new_first=91656908,new_positions=7141,new_blocks=6200,new_skips=941,strict_overlap_positions=21366,strict_overlap_blocks=18700,strict_overlap_skips=2666)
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
        if not row:continue
        header,path=row.split('\t');mode,kind,oid=header.split();assert kind=='blob' and path==name and mode in {'100644','100755','120000'}
        body=subprocess.check_output([*git,'show',revision+':'+name])
        sources.append(dict(file=name,mode=mode,git=oid,bytes=len(body),sha256=hashlib.sha256(body).hexdigest()))
    required={'jetstreamer-node/src/epoch212_presence.rs','jetstreamer-node/src/epoch212_presence_retained91664048.rs',
        'historical-runtime/protocol-schema/src/lib.rs',SOURCE_DIR+'prepared/source-prospect.json'}
    assert required<={s['file'] for s in sources}
    return dict(schema='foundation-212-91664048-parent-source-group-v1',source_revision=revision,parent_sources=sources)
