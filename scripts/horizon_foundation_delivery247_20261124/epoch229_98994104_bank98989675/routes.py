"""Add generation six alongside all prior routes in E230's private source tree."""
from pathlib import Path
import json
import re
import runpy
import subprocess
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
E=SimpleNamespace(**runpy.run_path(str(HERE/'evidence.py')))
TREE=E.TREE
DONOR='89edde9223b8ed44ae03bbde8abeebc907d99fcf'
N='tools/singleton211-launch/src/native262/foundation_roster'
C='tools/horizon266-overlap-compare/src/'
F='jetstreamer-r2/src/fleet/focused_foundation.rs'
ROOT=N+'.rs'
FOCUSED=N+'/focused.rs'
HANDOFF=N+'/verification_handoff.rs'
DISK=N+'/disk230.rs'
ACTOR=(HERE/'verify_private.py').relative_to(TREE).as_posix()
M,T,H=[C+x+'_retained230_next.rs' for x in ('main','terminal','terminal/hourly')]
SLICES={
    ROOT:[12,122,(3424,3426),(5576,5579),(6953,6954),7909],
    FOCUSED:[(682,687),(1936,1942),3416,(4613,4614),(4685,4686),(4907,4917),(8588,8590),(9348,9350)],
    HANDOFF:[(191,205),(1159,1175)],
    F:[(352,358),(2951,2954),(3031,3032),3216,(3361,3371),(3402,3407),3673,
       (4494,4535),(5292,5318),6027,6035,(6113,6131),(6922,6926),6988,(7358,7359),
       (8758,8771),(8999,9111),(9129,9136)],
    M:[620,630,640,903,(910,912)],
    T:[(12,13),(2007,2009),2019],
    H:[(14,15),(18,19),(1608,1639),(3132,3134),(5044,5047)],
}
OLD=E.read(E.PRIOR/'prepared/profile.json')
PRE=E.read(E.PRIOR/'prepared/preflight.json')
RAW=E.digest((E.PRIOR/'prepared/preflight.json').read_bytes())
assert E.digest((E.PRIOR/'prepared/profile.json').read_bytes())==PRE['profile']['sha256']


def git(*args):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*args])


def donor(name):
    return git('show',DONOR+':'+name.replace('_retained230_next.rs','_retained266_next.rs')).decode()


def replace(text,old,new,count=1):
    assert text.count(old)==count,(old,count,text.count(old))
    return text.replace(old,new)


def names(s):
    return s.replace('bank98989414','bank98989675').replace('fifth','sixth').replace('FIFTH','SIXTH')


def pins(profile,preflight,parent):
    prior=E.read(E.PRIOR/'prepared/preflight.json')
    refs={OLD[k]['sha256']:profile[k]['sha256'] for k in ('worker','node','fixture_plan','compiler_drain',
             'fixture_retirement','exact_disk_namespace_fixture','failed_retained_attempt')}
    refs.update({PRE['profile']['sha256']:preflight['profile']['sha256'],
                 PRE['fixture_output']['sha256']:preflight['fixture_output']['sha256'],
                 RAW:E.digest(E.render(preflight).encode()),
                 '71f2e43b1d3a1759828bef17e2ea881203dd3596':E.P.SOURCE,
                 '2ce6c3f71b004f828120751cdba97ecd':parent['invocation'],
                 '51beb8eb33db4d699cf02812eb2f79c1':E.RES.IID})
    for a,b in refs.items():
        assert len(a)==len(b) and a!=b and re.fullmatch('[0-9a-f]+',b) and int(b,16)
    for k in ('worker','node','fixture_plan','fixture_retirement','compiler_drain','exact_disk_namespace_fixture'):
        assert names(OLD[k]['path'])==profile[k]['path'],k
    assert names(prior['fixture_output']['path'])==preflight['fixture_output']['path']
    return refs


def rewrite(text,refs):
    for old,new in refs.items():
        text=text.replace(old,new)
    return text


def placement(text):
    return (text.replace('const ALL_CPUS: &str = "0-5"', 'const ALL_CPUS: &str = "0-7"')
           .replace('"0-3"','"0-5"').replace('"0-5,64-69"','"0-7,64-71"')
           .replace('guard_cpu: 4','guard_cpu: 6').replace('terminal_cpu: 5','terminal_cpu: 7')
           .replace('("5", "5,69")','("7", "7,71")').replace('"5,69"','"7,71"')
           .replace('["guard_cpu"] == 4','["guard_cpu"] == 6').replace('["terminal_cpu"] == 5','["terminal_cpu"] == 7')
           .replace('"guard_cpu": 4','"guard_cpu": 6').replace('"terminal_cpu": 5','"terminal_cpu": 7')
           .replace('144_u64 << 30','192_u64 << 30').replace('144 << 30','192 << 30')
           .replace(str(144<<30),str(E.RES.RAM)).replace('fourth causal229','sixth causal229'))


def proof_gate(profile,fleet):
    fields=('copied_worker_eof_drain','parent_confirmation')
    getter=lambda key:('evidence(profile, "' + key + '")?' if fleet
                       else 'binding(&profile["'+key+'"])?.sealed()?')
    return '''
    let eof = %s;
    let confirm = %s;
    ensure!(profile["copied_worker_eof_required"] == true
        && profile["copied_worker_eof_qualified"] == true
        && profile["replay_placement_pending"] == false
        && profile["launchable"] == false && profile["production_admitted"] == false
        && profile["causal_proof_complete"] == false && profile["publication_authorized"] == false
        && profile["copied_worker_eof_drain"]["sha256"] == "%s"
        && profile["parent_confirmation"]["sha256"] == "%s"
        && profile["compiler_drain"]["sha256"] == "%s"
        && profile["fixture_retirement"]["sha256"] == "%s"
        && profile["fixture_plan"]["sha256"] == "%s"
        && profile["exact_disk_namespace_fixture"]["sha256"] == "%s"
        && proof["copied_worker_eof_drain"] == profile["copied_worker_eof_drain"]
        && proof["parent_confirmation"] == profile["parent_confirmation"]
        && eof["schema"] == "foundation-229-98989675-eof-namespace-drain-v1"
        && eof["producer"]["InvocationID"].as_str().is_some_and(|s| s.len() == 32)
        && eof["guard_invocation"].as_str().is_some_and(|s| s.len() == 32)
        && eof["pid1_success_cursor"].as_str().is_some_and(|s| !s.is_empty())
        && eof["guard_pid1_success_cursor"].as_str().is_some_and(|s| !s.is_empty())
        && eof["negative_fixture"] == profile["exact_disk_namespace_fixture"]
        && eof["confirmation"] == profile["parent_confirmation"]
        && eof["parent_drain"] == profile["compiler_drain"]
        && eof["parent"] == compiler["parent"] && eof["worker"] == profile["worker"]
        && eof["source"] == compiler["source_revision"]
        && eof["fixture_drained"] == true && eof["guard_drained"] == true && eof["producer_drained"] == true
        && eof["namespace_preflight_passed"] == true && eof["privileges_dropped"] == true
        && eof["worker_started"] == true && eof["copied_worker_eof_qualified"] == true
        && eof["stdin_bytes_sent"] == 0 && eof["initialize_request_sent"] == false
        && eof["replay_requested"] == false && eof["production_admitted"] == false
        && eof["causal_proof_complete"] == false && eof["publication_authorized"] == false
        && confirm["verified_drain"] == profile["compiler_drain"]
        && confirm["postexit"] == compiler["postexit_admission"]
        && confirm["parent"] == compiler["parent"] && confirm["worker"] == profile["worker"]
        && confirm["readback_physically_drained"] == true && confirm["replay_admitted"] == false
        && confirm["publication_authorized"] == false, "sixth worker copy or parent readback differs");
'''%(getter(fields[0]),getter(fields[1]),*(profile[key]['sha256'] for key in fields+(
    'compiler_drain','fixture_retirement','fixture_plan','exact_disk_namespace_fixture')))


def extend(name,current,profile,refs):
    raw=donor(name).splitlines(keepends=True)
    assert 'sixth229_98994104' not in current and 'bank98989675' not in current
    for indices in SLICES[name]:
        a,z=(indices,indices) if type(indices)==int else indices
        original=''.join(raw[a-1:z])
        addition=placement(rewrite(names(original),refs))
        assert original!=addition and original.endswith('\n'),(name,a,z)
        if name==F and a==5292:
            addition=replace(addition,'    Ok(())',proof_gate(profile,True)+'    Ok(())')
        if name==F and a==8999:
            marker='        for (pointer, value) in [\n'
            addition=replace(addition,marker,marker+'''
            ("/properties/AllowedCPUs",json!("0-3")),
            ("/properties/MemoryMax",json!("154618822656")),
            ("/producer_ram_bytes",json!(144_u64 << 30)),
            ("/guard_cpu",json!(4)), ("/terminal_cpu",json!(5)),
            ("/unit",json!(FIFTH_98994104_229_UNIT)),
            ("/worker/sha256",json!("'''+OLD['worker']['sha256']+'''")),
''')
        assert addition not in current,(name,a)
        current=replace(current,original,original+addition)
    if name in (ROOT,FOCUSED):
        for field,count,sep in ([('UNIT',3,', '),('GUARD',1,', '),('FLAG',2,' | ')]
                                if name==ROOT else [('UNIT',2,', ')]):
            original='fifth229_98994104::'+field+sep
            current=replace(current,original+'disk229_trace::'+field,
                            original+names(original)+'disk229_trace::'+field,count)
    if name==H:
        original='EPOCH229_98994104_FIFTH_DISK.unit, '
        current=replace(current,original+'EPOCH229_98986209_TRACE',
                        original+names(original)+'EPOCH229_98986209_TRACE',3)
    if name==F:
        for key,value in (
            ('FIFTH_98994104_229_UNIT].contains','FIFTH_98994104_229_UNIT, SIXTH_98994104_229_UNIT].contains'),
            ('|| fifth_causal229;', '|| fifth_causal229 || sixth_causal229;'),
            ('let cap = if fifth_causal229','let cap = if sixth_causal229 { SIXTH_98994104_229_CAP } else if fifth_causal229'),
            ('if fifth_causal229 {4}', 'if sixth_causal229 {6} else if fifth_causal229 {4}'),
            ('if fifth_causal229 {5}', 'if sixth_causal229 {7} else if fifth_causal229 {5}'),
            ('if fifth_causal229 { "bank98989414-disk" }',
             'if sixth_causal229 { "bank98989675-disk" } else if fifth_causal229 { "bank98989414-disk" }')):
            current=replace(current,key,value)
    return current


def terminal_fixture():
    """Synthetic proof for the collector's negative policy test only."""
    a,b,c=E.Q.PROOFS
    def witness(slot,ordinal,digest):
        return dict(block_transaction_index=ordinal,fee=5000,slot=slot,status='success',wire_sha256=digest)
    return E.render(dict(schema='foundation-229-bank98989675-causal-proof-v1',
        source=dict(sha256=a),producer_invocation_id='2'*32,publication_authorized=False,
        worker_executable='/test/worker',worker_pid=42,worker_sha256=E.SEL.WORKER,
        independent_full_poh_required=True,stock_after_one_leaf_reinsertion='Bov8UZcG4BrSCDhxuudgchSjVHa4zFQzy8xmwsSRwJ2x',
        banks=[dict(slot=98989674,bank_hash='AExXD7sF6mDBMoMs8VhhT9NY1FTJbKmHbEDV1sNdzKEx',
                    last_blockhash='GAgrS8SnCJYskBPMvjHv4LGy3WVLCkmXTf85pYg3kStw'),
               dict(slot=98989675,bank_hash='DT4qp8nTipZ3spEZp3v5xnQUs2exWbYVhegRSGF8yqfh',
                    last_blockhash='C8i6MaXvDGPaPDYVMQGKfgLkSNaK8RA3TFt4EunzAS6d')],
        signed_sources=[dict(sha256=b),dict(sha256=c)],
        signed_archive_witnesses=dict(entry_and_ordinal_within_entry=[[98989675,0,0],[98989676,3,0]],
                                      token=witness(98989675,469,b),vote=witness(98989676,0,c))))


def terminal(name,refs):
    text=rewrite(donor(C+'terminal/'+name).replace('bank98989414','bank98989675'),refs)
    [check]=[line for line in text.splitlines() if 'fifth_closure::check(' in line]
    text=replace(text,check,check+'\n'+check.replace('fifth_closure','sixth_closure'))
    text+='\n#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_closure.rs"]\nmod sixth_closure;\n'
    if name=='causal229_fifth_poh.rs':
        marker='        env["fifth_causal_discriminator"] = serde_json::from_str(include_str!("fifth-terminal-policy-fixture.json")).unwrap();'
        text=replace(text,marker,marker+'''
        env["fifth_causal_discriminator"]["worker_sha256"] = json!("'''+E.SEL.WORKER+'''");
        env["sixth_causal_discriminator"] = serde_json::from_str(include_str!("sixth-terminal-policy-fixture.json")).unwrap();''')
        checks='\n'.join(line for line in text.splitlines() if '/causal_229_evidence/fifth_causal_discriminator/' in line)
        assert len(checks.splitlines())==4
        text=replace(text,checks,checks+'\n'+checks.replace('fifth_causal_discriminator','sixth_causal_discriminator')+'''
            ("/private_output/causal_229_evidence/sixth_causal_discriminator/signed_archive_witnesses/vote/block_transaction_index", json!(1)),
            ("/private_output/causal_229_evidence/sixth_causal_discriminator/worker_sha256", json!("foreign")),''')
    return text


def selectors():
    prior=E.read(E.PRIOR/'prepared/control-selectors.json')
    result=json.loads(names(json.dumps(prior)))
    result['schema']='foundation229-sixth-98989675-control-selectors-v1'
    for row in prior['collector']:
        if '::fifth_discriminator::' in row['selector']:
            result['collector'].append(dict(row,selector=row['selector'].replace('hourly229_fifth_causal','hourly229_sixth_causal')))
    for label,count in [('native',9),('collector',37),('fleet',4)]:
        assert len(result[label])==len({v['selector'] for v in result[label]})==count
    return result


def changes(base,profile,preflight,parent):
    refs=pins(profile,preflight,parent)
    assert set(base)==set(SLICES)
    assert all('99698428' in body for body in base.values())
    edits={name:extend(name,body,profile,refs) for name,body in base.items()}
    native=placement(rewrite(names(donor(N+'/fifth229_98994104.rs')),refs))
    edits[N+'/sixth229_98994104.rs']=replace(native,'    policy(&profile)?;',proof_gate(profile,False)+'    policy(&profile)?;')
    edits[N+'/strict229_sixth.rs']=names(donor(N+'/strict229_fifth.rs'))
    for name in ('causal229_fifth_poh.rs','hourly229_98994104_fifth.rs'):
        edits[C+'terminal/'+names(name)]=terminal(name,refs)
    edits[C+'terminal/sixth-terminal-policy-fixture.json']=terminal_fixture()
    for name,text in E.P.consumer_sources(profile['node']['path'],profile['worker']['path'],E.SEL.WORKER).items():
        edits[C+'terminal/'+name]=text
    assert len(edits)==13 and DISK not in edits
    return edits
