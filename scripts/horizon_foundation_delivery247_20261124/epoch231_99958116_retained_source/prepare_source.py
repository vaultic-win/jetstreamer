"""Create source-only proposal inputs from bounded metadata and accepted prior receipts."""
import datetime,json,os,runpy,stat
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
M=SimpleNamespace(**runpy.run_path(str(HERE/'metadata.py')))
D=Path('/home/ubuntu/.jetstreamer-private/231-successor-v999-evidence-dec12')
def get(p):return json.loads(Path(p).read_bytes())
def save(path,obj):
    with path.open('x') as f:json.dump(obj,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    return M.ref(path)
def main():
    refs=get(D/'metadata-refs-expanded.json');doc={k:get(r['copy']) for k,r in refs.items() if Path(r['copy']).suffix=='.json'}
    original={k:{n:r[n] for n in ['path','sha256']} for k,r in refs.items()}
    for k,r in refs.items():M.need(M.digest(Path(r['copy']).read_bytes())==r['sha256'],'copied metadata hash')
    chain=M.closure(doc,original);terminal=doc['terminal'];profile=doc['profile'];prior=doc['prior_packet']
    compact=get(D/'compact-prospect.json');census=get(D/'finalized/finalized.json');slots,edges=M.finalized(census,compact['new_slots'])
    M.need((len(slots),len(compact['prior_slots']))==(7600,28000),'exact counts')
    M.need(edges[M.SEAM]['blockhash']==chain[-1]['last_blockhash'],'actual seam header')
    listing=doc['cached_listing'];ordered=sorted((int(r['metadata']['name'].rsplit('/',1)[-1].split('-')[1]),r) for r in listing)
    target=next(r for slot,r in ordered if slot>M.SEAM);meta=target['metadata']
    M.need(meta['generation']=='1633715442173132' and meta['size']=='10297474046' and meta['name'].endswith('snapshot-99958116-EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY.tar.zst'),'nearest target identity')
    M.need(meta['crc32c']=='HKFHYg==' and meta['md5Hash']=='dgrlAft/fe1PTdVr3RBruw==','target metadata digests')
    held=[]
    for row in prior['held_inputs']:
        row=dict(row);kind=row['kind']
        if kind in ['archive','manifest']:
            actual=terminal['private_output'][kind];row.update(path=actual['path'],sha256=actual['sha256'],identity=actual['identity'])
        elif kind in ['node','worker']:row.update(profile[kind])
        # Stat-only bounded input identity; no body read or current owner/resource census.
        s=Path(row['path']).lstat();M.need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'held regular singleton')
        identity=dict(device=s.st_dev,inode=s.st_ino,bytes=s.st_size,ctime_ns=s.st_ctime_ns,mtime_ns=s.st_mtime_ns)
        if kind not in ['node','worker']:M.need(all(identity[k]==row['identity'][k] for k in identity),'receipt input identity unchanged')
        row.update(identity=identity,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode));held.append(row)
    needkeys=['terminal','full_poh','completion','strict_overlap','recovery_drain','composite','custody','profile','prior_source','cached_listing','checkpoint_table','parent_drain','worker_drain','source_request','worker_build','parent_build']
    metadata={k:original[k] for k in needkeys}
    metadata.update(compact_prospect=M.ref(D/'compact-prospect.json'),finalized=M.ref(D/'finalized/finalized.json'),index_extents=M.ref(D/'index-extents.json'),runtime_reuse_review=M.ref(D/'runtime-reuse-review.json'))
    names=Path(refs['checkpoint_table']['copy']).read_text().splitlines();M.need(len(names)==5 and names[-1].startswith('snapshot-99950049-'),'prior checkpoint table')
    names.append(Path(meta['name']).name)
    with (HERE/'epoch-hashes.txt').open('x') as f:f.write('\n'.join(names)+'\n')
    p=dict(schema='foundation-231-99958116-retained-source-inputs-v1',epoch=231,bootstrap=M.BOOT,first=M.FIRST,seam=M.SEAM,new_first=M.SEAM+1,last=M.LAST,positions=38742,blocks=35600,skips=3142,new_positions=8067,new_blocks=7600,new_skips=467,strict_overlap_positions=30675,strict_overlap_blocks=28000,strict_overlap_skips=2675,raw_write_start=118278697028,overlap_raw_write_end_exclusive=118376056735,expected_seam=chain[-1],intermediate_checkpoints=chain[:-1],metadata=metadata,held_inputs=held,compact_index=prior['compact_index'],cached_endpoint=target,checkpoint_table=M.ref(HERE/'epoch-hashes.txt'),source_rpc_pages=9,source_rpc_headers=4,source_network_queries=13,existing_seam_header_reused=False,target_metadata_authority='retained historical NY5 listing; not freshly authenticated',fresh_target_metadata_authenticated=False,gcs_metadata_attempt=M.ref(D/'finalized/gcs-retrieval.json'),new_snapshot_payload_bytes=0,snapshot_payload_read=False,archive_payload_read=False,cursor_normalization_authorized=False,replay_admitted=False,publication_authorized=False)
    print(json.dumps(save(D/'source-inputs.json',p)))
if __name__=='__main__':main()
