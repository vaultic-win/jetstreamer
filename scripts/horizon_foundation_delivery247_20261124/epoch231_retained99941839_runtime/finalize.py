"""Render an inert replay-profile candidate only after the genuine namespace closes."""
import argparse,json,os,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))

def candidate(r,completion_ref):
    M['request_fields'](r);p=r['runtime_proposal'];l=r['layout'];small=l['small_inputs']
    node_inputs=dict(genesis=small['genesis'],hourly_source=small['source'],index_projection=small['projection'],predecessor_terminal=small['predecessor_terminal'],predecessor_verification=small['predecessor_verification'],snapshot=dict(path=l['snapshot']['target'],sha256=l['snapshot']['identity']['sha256']),worker=l['images']['worker'])
    return dict(schema='foundation-epoch231-adjacent-runtime-profile-v1',epoch=231,first_slot=99919375,last_slot=99941839,positions=22465,blocks=20700,skips=1765,strict_overlap_required_positions=15114,checkpoint_slots=M['CHECKPOINTS'],
        unit=M['PRODUCER'],run_root=str(M['ROOT']),state_dir=str(M['STATE']),namespace=completion_ref,adjacent_layout=dict(path=str(M['KIT']/'layout.json'),sha256=M['sha']((json.dumps(l,sort_keys=True,indent=2)+'\n').encode())),parent_drain=r['parent_drain'],worker_drain=M['WORKER_DRAIN'],source=M['SOURCE'],
        node=l['images']['node'],worker=l['images']['worker'],node_plan_inputs=node_inputs,predecessor_verification=small['predecessor_verification'],readonly_bindings=l['indices'],metadata_aliases=l['metadata_aliases'],metadata_overlay_roots=l['metadata_overlay_roots'],checkpoint_table=small['checkpoint_table'],
        producer_cpus=p['producer_cpus'],guard_cpu=p['guard_cpu'],watcher_cpu=p['watcher_cpu'],exclusive_cpus='0-5,7,9,64-69,71,73',properties=dict(AllowedCPUs=p['producer_cpus'],MemoryMax=str(p['producer_memory_bytes']),MemorySwapMax='0',RuntimeMaxSec=str(p['duration_seconds'])),
        scratch_tmpfs_bytes=p['scratch_tmpfs_bytes'],guarded_whole_tree_cap_bytes=p['guarded_whole_tree_cap_bytes'],receipt_disk_bytes=p['receipt_disk_bytes'],control_memory_bytes=p['control_memory_bytes'],guard_ram_bytes=p['guard_ram_bytes'],
        guard=dict(path=str(M['V']/'horizon251-published-guard-20261118-v1/horizon251-standalone-guard'),sha256='938889f9dcca0b4bf271cf8c2cbad985edc3d841f944d132f1e96c8fad81386d'),guard_unit='horizon-231-99941839-retained-protective-dec11-v1.service',
        candidate_only=True,namespace_verified=True,guard_qualified=False,consumer_qualification_pending=True,full_poh_and_strict_overlap_pending=True,replay_admitted=False,publication_authorized=False)

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('request_sha');a.add_argument('completion_sha');a.add_argument('--stage',type=Path,required=True);args=a.parse_args()
    assert os.geteuid()==0 and HERE==M['KIT'] and __debug__
    request=dict(path=str(HERE/'request.json'),sha256=args.request_sha);r=M['bound'](request)
    completed=dict(path=str(HERE/'completion.json'),sha256=args.completion_sha);d=M['bound'](completed)
    checked=json.loads(M['run'](HERE/'runtime-check','finalize',request['path'],request['sha256'],completed['path'],completed['sha256']))
    assert checked['namespace_verified'] is True and checked['replay_admitted'] is False
    M['closed'](M['UNIT'],d['fixture']['invocation_id'],d['pid1_success_cursor'],d['boot_id'])
    parent=M['load_parent'](r['parent_drain']);assert r['layout']['image_sources']['node']==parent['parent']
    for row in r['layout']['indices']:M['held'](row)
    M['held'](r['layout']['snapshot']['identity'])
    for image in r['layout']['images'].values():M['artifact'](image)
    profile=candidate(r,completed)
    stage=args.stage;assert stage.is_absolute() and not stage.exists();stage.mkdir(mode=0o700)
    ref=M['write'](stage/'profile-candidate.json',profile)
    out=dict(schema='foundation-231-99941839-runtime-candidate-finalized-v1',candidate_profile=ref,request=request,namespace=completed,parent_drain=r['parent_drain'],checked=checked,
        namespace_verified=True,guard_qualified=False,consumer_qualification_pending=True,replay_admitted=False,publication_authorized=False,
        next_required=['qualify exact static guard and runtime profile','qualify native/collector/fleet and terminal/full-PoH plus strict15114 overlap lifecycle','root fresh production fit and guarded admission'])
    M['write'](stage/'candidate-ready.json',out);print(json.dumps(out))
if __name__=='__main__':main()
