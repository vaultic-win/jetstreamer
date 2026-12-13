"""Dispatch-only extension of the retained E227 V7 full and strict verification routes."""
from pathlib import Path
from hashlib import sha256

HERE=Path(__file__).resolve().parent
ACTOR='scripts/horizon_foundation_delivery247_20261124/'+HERE.name+'/dispatch.py'
OLD='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/verify_private.py'
TEST='retained227_after231_229_preserves_both_original_workers_and_collectors'
SELECTORS=[dict(name='native262::foundation_roster::verification_handoff::tests::'+TEST,ignored=False)]
OLD_SHA='ae564430ae15c405048e19e0aed04963173f718b1d137e2e5354d3e37af1228b'


def once(text,old,new):
    assert text.count(old)==1 and old!=new,old
    return text.replace(old,new)


def render(text):
    assert 'AFTER227V7_DISPATCH' in text and 'AFTER231_229_DISPATCH' not in text
    assert sha256((HERE.parents[2]/OLD).read_bytes()).hexdigest()==OLD_SHA
    raw=(HERE/'dispatch.py').read_text()
    assert raw and 'OLD_SHA=' in raw and OLD_SHA in raw
    route='const AFTER231_229_DISPATCH: &[Scope] = &[\n'
    for phase in ('verification','overlap'):
        prior=f'horizon227-98265248-private-{phase}-v7'
        start=text.index('    Scope {\n        state: "'+prior+'",')
        end=text.index('\n    },',start)+7
        source=text[start:end]
        assert source.endswith('    },') and 'digest_admission: false' in source
        renamed=once(source,'"'+prior+'"','"'+prior[:-3]+'-after231-229-dec13-v1"')
        route+=once(renamed,OLD,ACTOR)+'\n'
    route+='];\n\n'
    begin=text.index('    fn after227v7(&self, stage: Stage)')
    end=text.index('    fn dispatch_after231',begin)
    old=text[begin:end]
    methods=old.replace('after227v7','after231_229').replace('AFTER227V7_DISPATCH','AFTER231_229_DISPATCH').replace('selected_after256','selected_after227v7')
    assert methods.count('selected_after227v7')==2
    test=(HERE/'test.rs.in').read_text().replace('OLD_SHA',OLD_SHA).replace('NEW_SHA',sha256(raw.encode()).hexdigest())
    marker='impl Scope {\n    fn selected_264'
    check='&& self.after227v7(stage).is_none() {'
    call='let selected = self.selected_after227v7(stage, &target)?;'
    tests='mod tests {\n    use super::*;\n'
    edits=[(marker,route+marker),(old,old+methods),
           (check,check[:-1]+'&& self.after231_229(stage).is_none() {'),
           (call,call.replace('selected_after227v7','selected_after231_229')),(tests,tests+test)]
    out=text
    for before,after in edits:out=once(out,before,after)
    assert out.count(ACTOR)==2 and out.count('fn '+TEST+'()')==1
    inverse=out
    for before,after in reversed(edits):inverse=once(inverse,after,before)
    assert inverse==text
    return out,ACTOR,raw,SELECTORS[0].copy()


def apply(text):
    return render(text)[0]
