"""Render fresh v2 units from the preserved v1 source; never run a fixture."""
import ast,hashlib,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
V1=HERE.with_name('epoch266_115161723_namespace')/'render_fixtures.py'
V1_SHA='a8649faa2d216a53e7c3a01e731ce17fe3f145f4d3f6d5cb6510f09e2891f1da'
def once(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
def render(phase):
    assert hashlib.sha256(V1.read_bytes()).hexdigest()==V1_SHA
    s=runpy.run_path(str(V1))['render'](phase).decode()
    for a,b in [('horizon266-115161723-retained-workerless-dec12-v1','horizon266-115161723-retained-workerless-dec12-v2'),('horizon266-115161723-retained-worker-eof-dec12-v1','horizon266-115161723-retained-worker-eof-dec12-v2'),('horizon-qualify-266-115161723-retained-namespace-dec12-v1.service','horizon-qualify-266-115161723-retained-namespace-dec12-v2.service'),('horizon-qualify-266-115161723-retained-worker-eof-dec12-v1.service','horizon-qualify-266-115161723-retained-worker-eof-dec12-v2.service'),('qualification-266-115161723-retained-v1','qualification-266-115161723-retained-v2'),('namespace-v1','namespace-v2'),("+'-namespace-drain-v1'","+'-namespace-drain-v2'")]:s=s.replace(a,b)
    s=once(s,"    sample=bound(release['guard_sample'])","""    transport=runpy.run_path(str(KIT/'guard_proof.py'))
    sample=transport['readable'](release['guard_copy'],KIT,ready,scope_hash,UNIT,release['guard_plan'],d['guard'])
    assert release['guard_sample']==release['guard_copy']['original']""")
    s=once(s,"        mkdir(guarddir,0o700,0,0)","        mkdir(guarddir,0o700,0,0)\n        mkdir(KIT/'guard-proof-readable',0o2750,0,1000)")
    s=once(s,"            save(KIT/'release.json',dict(ready=ready,guard_sample=ref(file)))","""            assert props(GUARD,['MainPID','ControlPID','ControlGroup','Job'])==dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
            transport=runpy.run_path(str(KIT/'guard_proof.py'))
            guard_copy=transport['create'](file,KIT,ready,scope['sha256'],UNIT,plan,gr)
            save(KIT/'release.json',dict(ready=ready,guard_sample=ref(file),guard_plan=plan,guard_copy=guard_copy))""")
    s=once(s,"        observed=json.loads((KIT/'stdout').read_bytes())","""        transport['recheck'](guard_copy,KIT,ready,scope['sha256'],UNIT,plan,gr)
        observed=json.loads((KIT/'stdout').read_bytes())""")
    s=once(s,"source_candidate=binding['candidate'],negative_fixture=negative,","source_candidate=binding['candidate'],prior_failure=binding['prior_failure'],guard_copy=guard_copy,guard_plan=plan,negative_fixture=negative,")
    s=once(s,"'negative_fixture':negative}","'negative_fixture':negative,'prior_failure':binding['prior_failure']}")
    ast.parse(s)
    assert "bound(release['guard_sample'])" not in s
    return s.encode()
if __name__=='__main__':
    for phase in ('workerless','eof'):
        with (HERE/('fixture_'+phase+'.py')).open('xb') as f:f.write(render(phase))
