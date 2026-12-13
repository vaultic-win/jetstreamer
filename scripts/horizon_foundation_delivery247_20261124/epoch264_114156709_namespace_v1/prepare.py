"""Render independent namespace/EOF kits. Preparation never launches a fixture."""
from pathlib import Path
import argparse,ast,copy,hashlib,json,os,re,runpy
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'controls.py'));C=H['C']
SELF_FILES=C['OPERATOR_FILES']
SEALER=C['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
OLD_NEG='horizon264-114149276-retained-workerless-dec12-v3'
OLD_POS='horizon264-114149276-retained-worker-eof-dec12-v4'
DONORS=json.loads((HERE/'donor-map.json').read_bytes())
def rawref(path):return H['ref'](path)
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def donor(phase,name):
    r=DONORS[phase][name];p=Path(r['path']);s=p.lstat()
    assert p.resolve()==p and s.st_uid==0 and not s.st_mode&0o222 and s.st_size<256<<10
    b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==r['sha256'];return b.decode()

def transform(phase,name,text):
    neg=C['KITS']['workerless'].name;pos=C['KITS']['eof'].name
    substitutions=[(OLD_NEG,neg),(OLD_POS,pos),('horizon264-114149276-retained-worker-eof-dec12-v3',pos),
        ('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v2-fixture-v4-worker-eof',str(C['ROOTS']['eof'])),
        ('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v2-fixture-v3-worker-eof',str(C['ROOTS']['eof'])),
        ('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v2-fixture-v3',str(C['ROOTS']['workerless'])),
        ('horizon-qualify-264-114149276-retained-namespace-dec12-v3.service',C['UNITS']['workerless']),
        ('horizon-qualify-264-114149276-retained-worker-eof-dec12-v4.service',C['UNITS']['eof']),
        ('horizon-qualify-264-114149276-retained-worker-eof-dec12-v3.service',C['UNITS']['eof'])]
    for old,new in substitutions:text=text.replace(old,new)
    text=text.replace('114149276','114156709')
    if name=='fixture.py':
        old="RELEASE=BASE/'horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/native-roster-release.json'"
        assert old in text;text=text.replace(old,"RELEASE=Path("+repr(C['NATIVE']['path'])+")")
        text=text.replace('97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3',C['NATIVE']['sha256'])
        start=text.index('def native_quote():');end=text.index('def profile():',start)
        replacement="""def native_quote():
    h=runpy.run_path(str(KIT/'controls.py'))
    return h['quote'](bound(ref(KIT/'source-binding.json')))
def fit(proof,release):
    h=runpy.run_path(str(KIT/'controls.py'))
    return h['fit'](bound(ref(KIT/'source-binding.json')),proof,release,KIT)

"""
        text=text[:start]+replacement+text[end:]
        if phase=='workerless':
            assert 'snapshot verification: 4 snapshot hash(es)' in text and '3 post-bootstrap checkpoint(s)' in text
            text=text.replace('snapshot verification: 4 snapshot hash(es)','snapshot verification: 5 snapshot hash(es)').replace('3 post-bootstrap checkpoint(s)','4 post-bootstrap checkpoint(s)')
        assert 'controls-cpuquote-v1004' not in text
    ast.parse(text,filename=name)
    assert '114149276' not in text and 'retained-v2-fixture' not in text
    return text.encode()

def profile(binding,candidate,phase,files,scope):
    d=copy.deepcopy(scope['profile']);kit=C['KITS'][phase];run=C['ROOTS'][phase];oldroot=d['run_root'];oldkit=Path(scope['profile']['checkpoint_names']['path']).parent
    def relocate(value):
        if isinstance(value,str):return value.replace(oldroot,str(run)).replace(str(oldkit),str(kit))
        if isinstance(value,list):return [relocate(x) for x in value]
        if isinstance(value,dict):return {k:relocate(v) for k,v in value.items()}
        return value
    d=relocate(d);d.update(run_root=str(run),unit=C['UNITS'][phase],last_slot=114156709,source=binding['candidate'],source_acceptance=binding['acceptance'],checkpoint_chain=[candidate[k] for k in ('cold','older_intermediate','intermediate','seam')])
    d['readonly_bindings']=copy.deepcopy(candidate['held_inputs'])
    for row in d['readonly_bindings']:
        suffix=Path(row['destination']).relative_to('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v3');row['destination']=str(run/suffix)
    d['argv'][6]='--qualification-end-slot=114156709';d['argv'][7]='--horizon-output='+str(run/'output/epoch-264-slots-114128537-114156709.jet')
    d['checkpoint_names']=C['ref'](kit/'epoch-hashes.txt',candidate['checkpoint_names']['sha256'])
    d['slot_ranges']=C['ref'](kit/'slot-ranges.json',hashlib.sha256(files['slot-ranges.json']).hexdigest())
    d['environment']['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256']=d['slot_ranges']['sha256']
    route=d['worker_execution_route'];route['probe_helper']=C['ref'](kit/'worker_exec_probe.py',hashlib.sha256(files['worker_exec_probe.py']).hexdigest())
    return d

def render(binding,phase,stage,read=H['bound'],read_donor=donor):
    candidate=C['source'](binding,read);kit=C['KITS'][phase]
    assert binding['negative_fixture'] is None if phase=='workerless' else binding['negative_fixture']['path']==str(C['KITS']['workerless']/'verified-drain.json')
    files={name:(HERE/name).read_bytes() for name in SELF_FILES}
    for name in ('fixture.py','mount_namespace.py','guard_proof.py','worker_exec_probe.py'):files[name]=transform(phase,name,read_donor(phase,name))
    names=Path(candidate['checkpoint_names']['path']).read_bytes();assert hashlib.sha256(names).hexdigest()==candidate['checkpoint_names']['sha256'] and len(names.splitlines())==5
    files['epoch-hashes.txt']=names;files['slot-ranges.json']=encode(C['manifest'](candidate,C['ROOTS'][phase]))
    scope_ref=C['ref'](C['V']/(OLD_NEG if phase=='workerless' else OLD_POS)/'scope.json','960a1f7fc92a750cd762842672758dca52d3554dd197414d88d0fa26adaed71b' if phase=='workerless' else '9060c27005089f682efb03770dae887d66e2317a16ab19c9deed76a37f30000d')
    d=profile(binding,candidate,phase,files,read(scope_ref))
    files['namespace-plan.json']=encode(dict(schema='foundation-264-114156709-namespace-plan-v1',phase=phase,profile=d,source=binding['candidate'],source_acceptance=binding['acceptance'],production_assignment=C['assignment'](),namespace_qualified=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False))
    files['source-binding.json']=encode(binding)
    for name,body in files.items():
        if name.endswith('.py'):ast.parse(body,filename=name)
    manifest=dict(schema='foundation-264-114156709-namespace-package-v1',phase=phase,destination=str(kit),files={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},donors=DONORS[phase],production_admitted=False,publication_authorized=False)
    files['package.json']=encode(manifest)
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=[dict(name=n,source=str(stage/n),sha256=hashlib.sha256(b).hexdigest(),mode=0o444) for n,b in files.items()])
    files['deployment-plan.json']=encode(plan);plan_sha=hashlib.sha256(files['deployment-plan.json']).hexdigest()
    sealer="""from pathlib import Path
import hashlib,json,os,subprocess
STAGE=Path(STAGE_LITERAL);KIT=Path(KIT_LITERAL);PLAN=PLAN_LITERAL
SEALER=Path(SEALER_LITERAL);SHA=SHA_LITERAL
assert __name__=='__main__' and os.geteuid()==0 and __debug__
assert not os.path.lexists(KIT)
assert hashlib.sha256((STAGE/'deployment-plan.json').read_bytes()).hexdigest()==PLAN
assert hashlib.sha256(SEALER.read_bytes()).hexdigest()==SHA
subprocess.run([str(SEALER),str(STAGE/'deployment-plan.json'),'--plan-sha256',PLAN,'--self-sha256',SHA],check=True)
r=json.loads((KIT/'deployment-seal-receipt.json').read_bytes());assert r['plan_sha256']==PLAN and r['sealer_sha256']==SHA
print(json.dumps(dict(kit=str(KIT),plan_sha256=PLAN,fixture_started=False)))
"""
    for marker,value in [('STAGE_LITERAL',str(stage)),('KIT_LITERAL',str(kit)),('PLAN_LITERAL',plan_sha),('SEALER_LITERAL',str(SEALER)),('SHA_LITERAL',SEALER_SHA)]:sealer=sealer.replace(marker,repr(value))
    ast.parse(sealer);files['seal.py']=sealer.encode()
    return files,dict(phase=phase,kit=str(kit),plan_sha256=plan_sha,profile_sha256=hashlib.sha256(encode(d)).hexdigest(),files={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},fixture_started=False,production_admitted=False,publication_authorized=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['review','prepare']);p.add_argument('--phase',choices=list(C['KITS']),required=True)
    p.add_argument('--acceptance',nargs=2,required=True);p.add_argument('--candidate',nargs=2,required=True);p.add_argument('--report',nargs=2,required=True)
    p.add_argument('--registration231',nargs=2);p.add_argument('--completion253');p.add_argument('--negative');p.add_argument('--revision',required=True);p.add_argument('--stage',type=Path,required=True)
    a=p.parse_args();assert os.geteuid()==0 and __debug__ and a.stage.is_absolute() and not os.path.lexists(a.stage)
    assert (a.phase=='eof')==bool(a.negative) and re.fullmatch('[a-f0-9]{40}',a.revision)
    tree=HERE.parents[2];ops={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in SELF_FILES}
    binding=dict(schema='foundation-264-114156709-namespace-source-binding-v1',static_acceptance=C['ACCEPT'],static_proposal=C['PROPOSAL'],acceptance=C['ref'](*a.acceptance),candidate=C['ref'](*a.candidate),namespace_revision=a.revision,namespace_worktree=str(tree),operator_hashes=ops,controls=dict(release=C['NATIVE'],report=C['ref'](*a.report),registration231=C['ref'](*a.registration231) if a.registration231 else None,completion253=a.completion253),negative_fixture=C['ref'](C['KITS']['workerless']/'verified-drain.json',a.negative) if a.negative else None,prior_namespace_failure=C['ref']('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114149276-namespace-484-v1009-dec12-v2/failed-drain.json','700cab5fc535b312c21765430f456a9b614de65885e4ba99c1223b1be06c8dbd'),prior_eof_failure=C['ref']('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114149276-namespace-484-v1009-dec12-v3/eof-failed-drain.json','1138a9797ccd6ecce20c2ee6ec0a003b0867dc6589cdd07952a224c311874b8c'),production_admitted=False,publication_authorized=False)
    H['published'](binding);files,review=render(binding,a.phase,a.stage)
    if a.action=='prepare':
        a.stage.mkdir(mode=0o700)
        for name,body in files.items():
            with (a.stage/name).open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(body);f.flush();os.fsync(f.fileno())
        with (a.stage/'prepared.json').open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(encode(review));f.flush();os.fsync(f.fileno())
    print(json.dumps(review,sort_keys=True))
if __name__=='__main__':main()
