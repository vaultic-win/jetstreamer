"""Receipt-only checks for the retained source and six fixture mount inputs."""
import hashlib
import json
from pathlib import Path
import stat

V = Path('/var/lib/jetstreamer')
SOURCE = V/'horizon229-98994104-retained-source-build-dec11-v1/output/source-candidate.json'
SOURCE_SHA = '8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b'
OLD_STATE = V/'horizon229-98986209-bank98985338-disk-v1'
OLD_PLAN = V/'horizon229-98985338-causal-namespace-dec11-v1/fixture-plan.json'
OLD_PLAN_SHA = '856c18eec54038b3115cf6ab734aa9108eddfec5c7afa40d44ec1f38e5314dc3'
OLD_PROFILE_SHA = '35eef3b93d817cd8f6dccd10eacde4b8a6f1f19160c2dc2bb813139932755b1f'
LIST = Path('/home/ubuntu/.jetstreamer-private/epoch229-finalized-parent-chain.xUXayO/hourly-evidence-us-ny5-98928278.json')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-next-98994104')
NAMES = Path(__file__).resolve().with_name('epoch-hashes.txt')

def bound(path,sha):
    assert path.resolve(strict=True)==path and path.is_file() and path.stat().st_size<1<<20
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==sha,path
    return json.loads(data)

def getref(row):
    return bound(Path(row['path']),row['sha256'])

def check_census(c,metadata,start,last,npositions,produced,skips):
    assert c['epoch']==229 and c['commitment']=='finalized' and c['positions']==npositions==last-start+1
    assert c['first']==start and c['last']==last and (c['produced'],c['skipped'])==(produced,skips)
    slots=[]
    for r in c['ranges']:
        ref=r['response']
        assert metadata[ref['path']]==ref['sha256']
        source=getref(ref)
        assert source['id']==r['request']['id'] and source['jsonrpc']=='2.0'
        batch=source['result']
        assert r['request']['params']==[r['first'],r['last'],{'commitment':'finalized'}]
        assert r['first']==start and len(batch)==r['count']
        assert all(isinstance(slot,int) and r['first']<=slot<=r['last'] for slot in batch)
        slots.extend(batch)
        start=r['last']+1
    assert start==last+1 and len(slots)==produced and sorted(set(slots))==slots
    return slots

def check():
    packet=bound(SOURCE,SOURCE_SHA)
    accept=json.loads((SOURCE.parent.parent/'accepted-build.json').read_bytes())
    assert accept['proposal']==dict(path=str(SOURCE),sha256=SOURCE_SHA) and accept['actual_source_validation_succeeded'] is True
    assert accept['normal_test_count']==9 and accept['cgroup_drained'] is True
    meta=packet['metadata_refs']
    snapshots=packet['snapshot_metadata']
    listing=bound(LIST,meta[str(LIST)])['items']
    assert snapshots['fresh_terminal_metadata_authenticated'] is False
    rows=[snapshots[k] for k in ['bootstrap','direct_alternative','terminal']]
    assert all(listing.count(r)==1 for r in rows)
    assert NAMES.read_text().splitlines()==[Path(r['name']).name for r in rows]
    assert snapshots['terminal']['generation']=='1633247229070471'
    failed=json.loads((AUDIT/'authenticated-target-dec12-v1/receipt.json').read_bytes())
    assert failed['expected']==rows[2] and failed['reauthentication_required'] is True
    assert failed['exact_pinned_fields_match'] is failed['payload_read'] is False
    custody=getref(packet['bootstrap_custody'])
    assert custody['generation']==rows[0]['generation'] and custody['md5']==rows[0]['md5Hash'] and custody['crc32c']==rows[0]['crc32c']
    restore=getref(custody['readback']);remote=restore['remote_object'];file=custody['file'];p=Path(file['path']);m=p.lstat()
    assert remote['name']==rows[0]['name'] and str(remote['size'])==rows[0]['size']
    assert remote['versioned_uri']=='gs://mainnet-beta-ledger-us-ny5/'+rows[0]['name']+'#'+rows[0]['generation']
    assert file['size']==int(rows[0]['size']) and file['sha256']==restore['file']['sha256']
    assert p.resolve(strict=True)==p and stat.S_ISREG(m.st_mode) and m.st_nlink==1
    assert (m.st_uid,m.st_gid,m.st_mode&0o777,m.st_dev,m.st_ino,m.st_size,m.st_ctime_ns,m.st_mtime_ns)==tuple(file[k] for k in ('uid','gid','mode','device','inode','size','ctime_ns','mtime_ns'))
    plan=bound(OLD_PLAN,OLD_PLAN_SHA)
    assert {r['kind'] for r in plan['bindings']}=={'bootstrap','genesis','historical_worker','checkpoint_names','compact_slot_to_cid','compact_cid_to_offset'}
    for row in plan['bindings']:
        src=Path(row['path']);m=src.lstat()
        assert src.resolve()==src and stat.S_ISREG(m.st_mode) and m.st_nlink==1 and not m.st_mode&0o222
        assert (m.st_dev,m.st_ino,m.st_size,m.st_mtime_ns,m.st_ctime_ns)==tuple(row[k] for k in ('device','inode','size','mtime_ns','ctime_ns'))
    closed=packet['closed_predecessor']
    term,poh,drain=(getref(closed[k]) for k in ['terminal','completion','drain'])
    assert poh['terminal']==closed['terminal'] and drain['completion']==closed['completion']
    assert poh['full_poh_verified'] and poh['verifier_invocation']==drain['verifier_invocation']
    assert term['private_output']['terminal_checkpoint']==packet['overlap']['checkpoint']
    assert len(packet['overlap']['checkpoint'])==10
    for key in ['archive','manifest']:
        row=closed[key];assert row==term['private_output'][key]==poh[key]
        m=Path(row['path']).lstat()
        assert m.st_nlink==1 and m.st_uid==m.st_gid==1000 and m.st_mode&0o777==0o600
        assert row['identity']==dict(device=m.st_dev,inode=m.st_ino,bytes=m.st_size,mtime_ns=m.st_mtime_ns,ctime_ns=m.st_ctime_ns)
    profile=bound(OLD_STATE/'profile.json',OLD_PROFILE_SHA)
    first=check_census(getref(profile['finalized_census']),meta,98978469,98986209,7741,7200,541)
    p=AUDIT/'finalized-census.json';second=check_census(bound(p,meta[str(p)]),meta,98986210,98994104,7895,7300,595)
    slots=first+second
    assert len(slots)==14500 and sorted(set(slots))==slots and slots[-1]==98994104
    assert packet['finalized_edges']['first']['parentSlot']==first[-1]==98986209
    assert packet['finalized_edges']['first']['previousBlockhash']==packet['overlap']['checkpoint']['last_blockhash']
    assert packet['causal_repairs_preserved']==[98979572,98981869,98984299,98985338]
    return dict(source_sha256=SOURCE_SHA,names_sha256=hashlib.sha256(NAMES.read_bytes()).hexdigest(),
        bootstrap_custody_verified=True,terminal_historical_metadata_verified=True,fresh_terminal_authenticated=False,
        old_archive_identity_verified=True,old_full_poh_verified=True,positions=15636,blocks=14500,skips=1136,
        census_blocks_sha256=hashlib.sha256(json.dumps(slots,separators=(',',':')).encode()).hexdigest(),
        strict_overlap_verified=False,namespace_fixture_executed=False,archive_or_snapshot_body_read=False)

if __name__=='__main__':
    print(json.dumps(check(),sort_keys=True))
