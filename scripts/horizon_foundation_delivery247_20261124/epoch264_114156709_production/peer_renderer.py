"""Pure transformation of accepted dispatch source; no running actor is edited."""
import ast,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch227_after229_dispatch_v1')
P='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/'
def replace_function(text,name,new):
 node,=[n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name]
 lines=text.splitlines(keepends=True);start=min([node.lineno]+[d.lineno for d in node.decorator_list])-1
 return ''.join(lines[:start])+new.rstrip()+'\n'+''.join(lines[node.end_lineno:])
def render(gate):
 text=(OLD/'dispatch.py').read_text()
 text=text.replace('after227','after264-114156709').replace('epoch227_after229_dispatch_v1/dispatch.py','epoch264_114156709_production/peer_dispatch.py')
 text=text.replace("TOOLS=V/'horizon227-checkpoint-98265248-retained-launch-tools-v1'","TOOLS=V/'horizon264-114156709-retained-disk-v1'")
 text=text.replace('63c95bcf2aa9078bad22f10736d9edb9716f52657b482849561b1e0271643fd3',hashlib.sha256(gate.encode()).hexdigest())
 start=text.index('PREVIOUS = STATE if');end=text.index('\nCPUS',start)
 text=text[:start]+"PREVIOUS = V / NEW.name.replace('after264-114156709-dispatch-v1','after227-dispatch-v1')"+text[end:]
 start=text.index('PREVIOUS_NAMES=');end=text.index('\ndef ref',start)
 text=text[:start]+"PREVIOUS_NAMES={'verify-private.py',SCOPE,CATALOG,'SHA256SUMS',DISPATCH,'installation.json','verified-installation.json'}\n"+text[end:]
 text=text.replace('source_proof.py','source_gate.py')
 text=replace_function(text,'capture',CAPTURE)
 text=replace_function(text,'check_original',CHECK_ORIGINAL)
 text=text.replace('label="verified-installation.json" if EPOCH=="231" else "installation.json"','label="verified-installation.json"')
 text=text.replace('after264-114156709-{EPOCH}', 'after264-114156709-{EPOCH}')
 for name in ('PREVIOUS_231=', 'PRIOR_ACTOR='):
  start=text.index(name);end=text.index('\n',start);text=text[:start]+text[end:]
 at=text.rindex('if __name__ == \"__main__\":');text=text[:at]+DECLARATIONS+'\n'+text[at:]
 other=(HERE/'peer227_dispatch.py.in').read_text().replace('E264_GATE_SHA',hashlib.sha256(gate.encode()).hexdigest())
 for s in (text,other):ast.parse(s)
 strict=(OLD/'strict_prefix.py').read_text()
 strict=strict.replace("TOOLS=V/'horizon227-checkpoint-98265248-retained-launch-tools-v1'","TOOLS=V/'horizon264-114156709-retained-disk-v1'").replace('63c95bcf2aa9078bad22f10736d9edb9716f52657b482849561b1e0271643fd3',hashlib.sha256(gate.encode()).hexdigest()).replace('source_proof.py','source_gate.py').replace("TOOLS/'launch-plan.json'","TOOLS/'controls-plan.json'").replace("gate['PACKAGE']+'strict_prefix.py'","gate['P']+'peer229_strict.py'")
 strict=strict.replace("control['prior_controls']['builds']['collector']",repr(dict(path='/var/lib/jetstreamer/horizon229-99001853-controls-v1029-dec13-v1-collector/accepted-build.json',sha256='c8ccaa1fbeaff137bf8e6380838c3953405530399745c5933fc1c06a63ee54f8')))
 ast.parse(strict)
 return {P+'peer_dispatch.py':text,P+'peer227_dispatch.py':other,P+'peer229_strict.py':strict}
CAPTURE="""def capture(h,unused=False):
    prior=runpy.run_path(checked(PREVIOUS/'verify-private.py',PREVIOUS_ACTOR)['path'],init_globals={'EPOCH':EPOCH})
    assert prior['NEW']==PREVIOUS and prior['STATE']==STATE
    ancestor=prior['capture'](h,unused)
    replaced=members(h,PREVIOUS,PREVIOUS_NAMES,unused)
    assert replaced['verify-private.py']==PREVIOUS_ACTOR
    assert replaced['verified-installation.json']==PREVIOUS_ACCEPTED[EPOCH]
    accepted=h['bound'](ref(PREVIOUS/'verified-installation.json',PREVIOUS_ACCEPTED[EPOCH]))
    old=h['bound'](ref(PREVIOUS/SCOPE,replaced[SCOPE]))
    assert accepted['scope']==ref(PREVIOUS/SCOPE,replaced[SCOPE])
    assert accepted['installation']==ref(PREVIOUS/'installation.json',replaced['installation.json'])
    assert accepted['switched'] is accepted['original_link_retained'] is accepted['original_files_unchanged'] is True
    assert accepted['publication_authorized'] is accepted['admission_issued'] is accepted['unit_started_by_operator'] is False
    assert old['predecessor']==ancestor
    assert old['plan']==ref(V/'horizon227-checkpoint-98265248-retained-launch-tools-v1/launch-plan.json',PREVIOUS_PLAN)
    for name in ('registration','watcher'):
        assert old[name]==accepted[name]==ancestor[name]
    assert old['worker_scope']==accepted['worker_scope']==ref(STATE/SCOPE,ancestor['original'][SCOPE])
    return dict(original=ancestor['original'],replaced=replaced,ancestry=ancestor,
                registration=ancestor['registration'],watcher=ancestor['watcher'])
"""
CHECK_ORIGINAL="""def check_original(v,h,proof):
    previous=runpy.run_path(checked(PREVIOUS/'verify-private.py',PREVIOUS_ACTOR)['path'],init_globals={'EPOCH':EPOCH})
    assert previous['NEW']==PREVIOUS and previous['STATE']==STATE
    assert proof['original']==proof['ancestry']['original']
    assert proof['registration']==proof['ancestry']['registration'] and proof['watcher']==proof['ancestry']['watcher']
    return previous['check_original'](v,h,proof['ancestry'])
"""
DECLARATIONS="""PREVIOUS_ACTOR='e6c1baa98823f83f79b51c5bb2a80129d106b3a657cff0a61fad1140404515bf'
PREVIOUS_ACCEPTED={'229':'6aa0ce8f4ab987fe69aac93fa5a6c61664db433ff5d4d6cf35bc941f3eded2f3','231':'7efec0e59cac5115973ddcb1dc9c5ef350ba2c982f424ab85d403cb47135c05e'}
PREVIOUS_PLAN='b265e3591c9c448116973c1b92369985d151ac20fa4178938deede3b83d1eee9'
"""
