"""Bind the actual retained predecessor terminal, complete PoH, strict overlap, and drain."""
from pathlib import Path
import argparse, hashlib, json, os, stat

PLAN=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115155416/retained-source-dec12-v1/source-prospect.json')
PLAN_SHA='d48ff17c9ef3a4de5b10761ffdf978412dca470292c3537e8a2da66deeb2ce1c'
V=Path('/var/lib/jetstreamer')
R=V/'horizon266-115150480-retained-disk-dec12-v1'
Q=V/'horizon266-115150480-retained-private-verification-v1'
OUTPUT=PLAN.parent/'predecessor-closure-binding.json'
PRODUCER='d94a38175527494da9d1b778b4ed5f74'
PATHS=dict(terminal=R/'terminal.json',full_poh=Q/'poh-completion.json',strict_overlap=Q/'strict-overlap.json',completion=Q/'completion.json',drain=Q/'verified-drain.json',launch=Q/'launch.json')

def read(p,immutable=True):
    p=Path(p);s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=32<<20,p
    if immutable:assert s.st_uid==0 and not s.st_mode&0o222,p
    b=p.read_bytes();q=p.lstat()
    assert (s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_size,q.st_ctime_ns),p
    return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest()),json.loads(b)

def bound(r,immutable=True):
    ref,value=read(r['path'],immutable)
    assert ref==r
    return value

def hex32(s):return isinstance(s,str) and len(s)==32 and s!='0'*32 and all(c in '0123456789abcdef' for c in s)

def output(r,expected):
    p=Path(expected);assert str(p)==r['path'] and p.resolve()==p
    s=p.lstat()
    assert s.st_uid==s.st_gid==1000 and s.st_nlink==1 and stat.S_ISREG(s.st_mode) and s.st_mode&0o7777==0o600
    assert r['identity']==dict(device=s.st_dev,inode=s.st_ino,bytes=s.st_size,ctime_ns=s.st_ctime_ns,mtime_ns=s.st_mtime_ns)

def validate(refs,docs,plan,prior):
    t,f,s,c,d,l=[docs[k] for k in ('terminal','full_poh','strict_overlap','completion','drain','launch')]
    assert t['schema']=='foundation-epoch266-115150480-retained-disk-terminal-v1' and t['unit']=='horizon-qualify-266-115150480-retained-disk-v1.service'
    assert t['launch']==plan['registration']
    assert t['state']=='checkpoint-verified' and t['failure'] is None and t['guard_drained'] and t['producer_drained'] and t['producer']['Result']=='success' and t['producer']['ExecMainStatus']=='0'
    assert t['invocation_id']==f['producer_invocation']==s['successor_invocation']==c['producer_invocation']==PRODUCER
    assert (t['bootstrap_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(115133733,115133734,115150480,16747)
    assert f['schema']=='foundation-epoch266-115150480-independent-private-poh-v1' and f['full_poh_verified'] and (f['positions'],f['blocks'],f['skipped_slots'])==(16747,13200,3547)
    assert t['private_output']['bootstrap_checkpoint']==plan['cold']
    seam=t['private_output']['terminal_checkpoint']
    assert set(seam)==set(plan['cold']) and seam['slot']==115150480 and seam['slot_complete']
    assert seam['accounts_hash']=='GqHUR2h7JH8RzCGZyZ71PEqGzXcUnZFKZtQMudUgLoMH' and seam['last_blockhash']==prior['finalized_edges']['115150480']['blockhash'] and seam['next_write_version']>plan['intermediate']['next_write_version']
    assert c['schema']=='foundation-epoch266-115150480-independent-private-full-and-overlap-v1' and c['full_poh']==refs['full_poh'] and c['strict_overlap']==refs['strict_overlap'] and c['strict_overlap_verified'] and c['overlap_positions']==10029
    assert all(c[k]==v for k,v in f.items() if k!='schema')
    assert c['terminal']==l['terminal']==s['successor']==refs['terminal']
    assert s['successor_full_poh']==refs['full_poh'] and s['successor_archive']==f['archive']==t['private_output']['archive'] and f['manifest']==t['private_output']['manifest']
    old=prior['closed_predecessor']
    assert s['schema']=='foundation-epoch266-115150480-strict-retained-overlap-v1' and s['strict_overlap_accepted'] and (s['first_slot'],s['last_slot'],s['positions'],s['blocks'],s['skipped_slots'])==(115133734,115143762,10029,7400,2629)
    assert s['predecessor']==old['terminal'] and s['predecessor_verified_drain']==old['drain'] and s['predecessor_full_poh']==old['completion'] and s['predecessor_archive']==old['archive']
    assert (s['raw_write_start'],s['raw_write_end_exclusive'])==(188195934302,188224526877) and len(s['normalized_sha256'])==64 and all(c in '0123456789abcdef' for c in s['normalized_sha256'])
    assert d['completion']==refs['completion'] and d['launch']==refs['launch']==f['launch'] and hex32(f['verifier_invocation']) and d['verifier_invocation']==l['owner']['InvocationID']==f['verifier_invocation']
    assert d['pid1_success_cursor'].startswith('s=') and d['guarded_producer_closed']
    assert all(v['publication_authorized'] is False for v in (t,f,s,c,d))
    return seam

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('drain_sha256')
    args=parser.parse_args()
    assert os.geteuid()==0 and __debug__
    pr,plan=read(PLAN);assert pr['sha256']==PLAN_SHA
    profile=bound(plan['profile']);prior=bound(plan['prior_prospect'])
    observed={k:read(p) for k,p in PATHS.items()}
    refs={k:v[0] for k,v in observed.items()};docs={k:v[1] for k,v in observed.items()}
    assert refs['drain']['sha256']==args.drain_sha256
    seam=validate(refs,docs,plan,prior)
    for k,p in [('archive',profile['archive']),('manifest',profile['archive']+'.segment.json')]:output(docs['full_poh'][k],p)
    body=dict(schema='foundation-266-115155416-predecessor-closure-binding-v1',plan=pr,receipts=refs,actual_predecessor_checkpoint=seam,producer_invocation=PRODUCER,verifier_invocation=docs['drain']['verifier_invocation'],successor_replay_admitted=False,publication_authorized=False)
    assert all(read(p)==observed[k] for k,p in PATHS.items())
    if OUTPUT.exists():r,existing=read(OUTPUT);assert existing==body
    else:
        with OUTPUT.open('xb') as f:
            f.write((json.dumps(body,sort_keys=True,indent=2)+'\n').encode());f.flush();os.fsync(f.fileno());os.fchmod(f.fileno(),0o400)
        directory=os.open(OUTPUT.parent,os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
        r,_=read(OUTPUT)
    print(json.dumps(r))

if __name__=='__main__':main()
