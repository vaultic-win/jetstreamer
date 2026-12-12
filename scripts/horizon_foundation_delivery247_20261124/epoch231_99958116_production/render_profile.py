"""Read only the named closed metadata and render an inert candidate to stdout."""
from pathlib import Path
import copy
import hashlib
import json
import runpy
import stat

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / 'contract.py'))
L = runpy.run_path(str(HERE / 'lifecycle.py'))
ALLOWED = {C[key]['path']: C[key]['sha256'] for key in
           ('SOURCE', 'PARENT', 'NEGATIVE', 'EOF', 'EOF_STDOUT', 'EOF_SCOPE', 'PREDECESSOR', 'COMPOSITE', 'DONOR_PROFILE')}


def bound(reference):
    p = Path(reference['path'])
    C['need'](ALLOWED.get(str(p)) == reference['sha256'], 'read outside named closed metadata')
    before = p.lstat()
    C['need'](p.resolve() == p and stat.S_ISREG(before.st_mode) and before.st_nlink == 1
              and before.st_uid == 0 and not before.st_mode & 0o222 and before.st_size <= 1 << 20, 'metadata custody')
    raw = p.read_bytes()
    after = p.lstat()
    C['need']((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
              (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns), 'metadata changed')
    C['need'](len(raw) == before.st_size and hashlib.sha256(raw).hexdigest() == reference['sha256'], 'metadata digest')
    return json.loads(raw)


def render(reader=bound):
    source, parent, negative, eof, stdout, scope, prior, composite, donor = (
        reader(C[k]) for k in ('SOURCE', 'PARENT', 'NEGATIVE', 'EOF', 'EOF_STDOUT', 'EOF_SCOPE',
                              'PREDECESSOR', 'COMPOSITE', 'DONOR_PROFILE'))
    overlap = C['source_fields'](source)
    archive = C['predecessor_fields'](prior, composite, source)
    ns = C['fixture_fields'](negative, eof, stdout, scope, parent)
    C['need'](donor['positions'] == 30675 and donor['scratch_tmpfs_bytes'] == 96 << 30
              and donor['properties']['MemoryMax'] == str(192 << 30), 'successful donor envelope')
    life = L['validate'](L['projection']())
    node = C['ref'](C['STATE'] / 'images/jetstreamer-node', C['NODE_SHA'])
    # Keep every fixture source binding noexec. A separate, sealed parent image
    # is the sole executable view; it is an additional qualification gate.
    plan_inputs = dict(genesis=ns['metadata']['genesis'], hourly_source=C['SOURCE'],
                       index_projection=ns['metadata']['projection'], predecessor_terminal=C['PREDECESSOR'],
                       predecessor_verification=C['COMPOSITE'],
                       snapshot=C['ref'](ns['snapshot']['target'], ns['snapshot']['identity']['sha256']),
                       worker=ns['worker'])
    p = dict(
        schema='foundation-231-99958116-production-candidate-v1', epoch=231,
        first_slot=C['FIRST'], last_slot=C['LAST'], bootstrap_slot=C['BOOTSTRAP'], positions=C['POSITIONS'],
        blocks=C['BLOCKS'], skips=C['SKIPS'], checkpoint_slots=C['CHECKPOINTS'],
        strict_overlap=copy.deepcopy(overlap), strict_overlap_required_positions=C['OVERLAP_POSITIONS'],
        unit=C['UNIT'], guard_unit=C['GUARD_UNIT'], watcher_unit=C['WATCHER'],
        state_dir=str(C['STATE']), run_root=str(C['ROOT']), source=C['SOURCE'], parent_confirmation=C['PARENT'],
        predecessor_terminal=C['PREDECESSOR'], predecessor_composite=C['COMPOSITE'], predecessor_archive=archive,
        workerless_fixture=C['NEGATIVE'], zero_frame_eof_fixture=C['EOF'], eof_stdout=C['EOF_STDOUT'],
        namespace_scope=C['EOF_SCOPE'], previous_profile=C['DONOR_PROFILE'],
        node=node, node_copy_source=parent['parent'], node_copy_bytes=49_777_536,
        node_exec_view=dict(path=node['path'], sha256=node['sha256'], mode=0o555, uid=0, gid=1000,
                            required_mount_flags=['ro', 'nosuid', 'nodev'], forbidden_mount_flags=['noexec'],
                            qualification_pending=True),
        worker=ns['worker'], readonly_bindings=ns['file_bindings'], metadata=ns['metadata'],
        metadata_aliases=ns['metadata_aliases'], indices=ns['indices'], snapshot=ns['snapshot'],
        qualified_mount_helper=eof['mount_helper'], guard=C['GUARD'], node_plan_inputs=plan_inputs,
        expected_terminal_accounts_hash=C['END_ACCOUNTS'], expected_terminal_blockhash=C['END_BLOCKHASH'],
        producer_cpus='16-19', guard_cpu=C['GUARD_CPU'], watcher_cpu=C['WATCHER_CPU'],
        exclusive_cpus='16-19,26-27,80-83,90-91', lifecycle=life,
        properties=dict(AllowedCPUs='16-19', CPUAffinity='16-19', MemoryMax=str(L['PRODUCER']),
                        MemorySwapMax='0', RuntimeMaxSec='32400', TasksMax='1024', KillMode='control-group',
                        Restart='no', LimitCORE='0'),
        environment=dict(JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION=ns['worker']['path'],
                         JETSTREAMER_ALLOW_CANDIDATE_RUNTIME='1', TMPDIR=str(C['ROOT'] / 'scratch'),
                         CLOUDSDK_CONFIG=str(C['ROOT'] / 'scratch/isolated-empty-gcloud'),
                         RAYON_NUM_THREADS='4', TOKIO_WORKER_THREADS='2', MALLOC_ARENA_MAX='2', RUST_MIN_STACK='67108864'),
        worker_execution_route=dict(method='parent-hash-copy-then-exec', source_mount_noexec=True,
                                    parent_revision=C['PARENT_REVISION'], parent_historical_sha256=C['HISTORICAL_SHA'],
                                    qualification=C['EOF'], scratch_tmpfs_bytes=96 << 30),
        archive=str(C['ROOT'] / f'output/epoch-231-slots-{C["FIRST"]}-{C["LAST"]}.jet'),
        verification=dict(full_positions=C['POSITIONS'], full_blocks=C['BLOCKS'], full_skips=C['SKIPS'],
                          strict_positions=C['OVERLAP_POSITIONS'], strict_blocks=C['OVERLAP_BLOCKS'],
                          strict_skips=C['OVERLAP_SKIPS'], raw_write_range=C['RAW_RANGE'],
                          all_record_fields_required=True, all_ten_checkpoint_fields_required=True,
                          checkpoint_slots=C['CHECKPOINTS'][1:-1], normalization_authorized=False,
                          predecessor_original_verifier_succeeded=False,
                          successor_after='actual full-PoH plus strict raw-overlap completion and collector drain'),
        terminal_metadata_authority=source['target_snapshot'],
        outstanding_gates=['fresh authenticated pinned terminal metadata', 'sealed executable parent view and namespace qualification',
                           'merged additive native, collector and fleet source union including corrected E264 and E253',
                           'matched native, collector and fleet builds with exact current source acceptance',
                           'qualified automatic full-PoH and strict-overlap handoff installed',
                           'fresh full-roster capacity and current owner/guard equality',
                           'actual guarded startup, active worker and invocation-bound first progress'],
        candidate_only=True, consumer_qualification_pending=True, production_namespace_qualified=False,
        live_fit_performed=False, resources_reserved=False, replay_admitted=False, publication_authorized=False,
    )
    return p


if __name__ == '__main__':
    print(C['encode'](render()).decode(), end='')
