"""Offline metadata review and inert packet construction. No operations or payload IO."""
from pathlib import Path
import hashlib,json,runpy,stat
HERE=Path(__file__).resolve().parent
BASE=HERE.with_name('epoch264_114163221_source')
C=runpy.run_path(str(BASE/'contract.py'))
P=runpy.run_path(str(BASE/'prior.py'))
PINS_SHA='f5a27422c3105a9b0524fa70c57a3343f76be436535e177ab76d5c007554ad3a'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def pins():
    raw=(HERE/'pins.json').read_bytes();need(sha(raw)==PINS_SHA,'source pins');return json.loads(raw)
def document(ref):
    path=Path(ref['path']);s=path.lstat()
    need(path.is_absolute() and path.resolve()==path and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=2<<20,'bounded metadata')
    need(path.suffix in ('.json','.txt'),'metadata only')
    raw=path.read_bytes();need(sha(raw)==ref['sha256'] and s==path.lstat(),'metadata digest/identity')
    return C['decode'](raw)
def rpc(read=document):
    p=pins();cap=read(p['rpc_capture']);need(cap['sha256']==p['rpc_sha256'],'exact archived RPCs')
    need(cap['authenticated_gcs'] is False and cap['source_qualified'] is False,'preserve unfinished GCS')
    root=Path(p['rpc_directory']);seen=set()
    def one(q):
        names=[q['id']+'.request.json',q['id']+'.response.json'];values=[]
        for name in names:
            need(name in cap['sha256'] and name not in seen,'unique RPC member');seen.add(name)
            values.append(read(dict(path=str(root/name),sha256=cap['sha256'][name])))
        need(values[0]==q,'exact finalized request');return C['response'](q,values[1])
    slots=[v for q in C['pages']() for v in one(q)]
    edges={str(s):one(C['boundary'](s)) for s in C['boundaries'](slots)}
    summary=C['assess'](slots,edges)
    need(seen==set(cap['sha256']) and summary==cap['rpc_summary']==p['rpc_summary'],'complete genuine RPC coverage')
    ix=read(p['index_only']);need(ix==p['expected_index_summary'] and ix['full']==p['full'] and ix['new']==p['new'],'historical index receipt')
    need(ix['finalized_capture']==p['rpc_capture']['sha256'] and ix['physical_drain'] is True and ix['exit']==0,'historical index closure')
    return dict(summary=summary,files=len(seen),new_slots=slots,edges=edges,native_index_rechecked=False)
def retained(read=P['read']):
    value=P['basis'](read)
    need(value==pins()['basis'],'all exact prior fields and failure/repair history')
    return value

def gcs(proof,read=document):
    """The root supplies current authenticated receipts. Historical rows alone fail."""
    p=pins();need(proof['schema']=='foundation-264-114163221-fresh-gcs-v1','new GCS scope')
    need(proof['qualified_controls']==p['current_controls'] and proof['authenticated'] is True and proof['payload_bytes_read']==0,'current capture authority')
    need(set(proof['objects'])==set(p['gcs']),'three exact generations')
    need(type(proof['observed_unix_secs']) is int and type(proof['max_age_seconds']) is int and 0<proof['max_age_seconds']<=1800,'bounded native freshness')
    need(type(proof['not_before_unix_secs']) is int and proof['observed_unix_secs']>=proof['not_before_unix_secs']>0,'current selected freshness boundary')
    for slot,expected in p['gcs'].items():
        row=read(proof['objects'][slot]);need(row['authenticated'] is True and row['metadata_only'] is True,'actual authentication')
        need(row['observed_unix_secs']==proof['observed_unix_secs'],'one authenticated capture cycle')
        need(row['url']==expected['url'] and row['expected']==expected and row['observed']==expected,'exact pinned identity')
        raw=read(row['metadata']);role={114128536:'bootstrap',114156709:'seam',114163221:'discovery'}[int(slot)]
        actual=C['identity'](role,raw)
        need(actual=={k:v for k,v in expected.items() if k!='url'},'genuine raw normalized metadata')
        argv=read(row['request']);need(argv==['gcloud','storage','objects','describe',expected['url'],'--format=json','--quiet'],'generation-pinned command')
    return proof

def packet(gcs_ref):
    p=pins();basis=retained();rr=rpc();proof=gcs(document(gcs_ref))
    return dict(schema='foundation-264-114163221-native-source-packet-v1',epoch=264,
        first_slot=114128537,seam_slot=114156709,last_slot=114163221,bootstrap_slot=114128536,
        pins_sha256=PINS_SHA,gcs=gcs_ref,current_controls=p['current_controls'],
        finalized_new_slots=rr['new_slots'],finalized_edges=rr['edges'],basis=basis,
        full=p['full'],new=p['new'],resource_policy=p['resource_policy'],
        new_snapshot_payload_bytes=0,native_index_verified=False,current_fit=False,
        replay_admitted=False,publication_authorized=False)

if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser();a.add_argument('--gcs');a.add_argument('--gcs-sha256');args=a.parse_args()
    value=packet(dict(path=args.gcs,sha256=args.gcs_sha256)) if args.gcs else dict(rpc=rpc(),retained=retained(),fresh_gcs=False,source_qualified=False)
    print(json.dumps(value,sort_keys=True,indent=2))
