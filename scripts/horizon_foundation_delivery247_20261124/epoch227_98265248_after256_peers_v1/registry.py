"""Add after227v7 dispatch choices while preserving every prior handler route."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch256_delivery_recovery_v1')
PREFIX='scripts/horizon_foundation_delivery247_20261124/'+HERE.name+'/'
SELECTORS=[dict(name=f'native262::foundation_roster::verification_handoff::tests::retained{e}_after227v7_preserves_worker_and_collect',ignored=False) for e in (212,266)]
def once(text,old,new):
 assert text.count(old)==1,old
 return text.replace(old,new)
def apply(text):
 assert 'AFTER256_DISPATCH' in text and 'AFTER227V7_DISPATCH' not in text
 route=(OLD/'route.rs.in').read_text().replace('AFTER256_DISPATCH','AFTER227V7_DISPATCH').replace('-after256-','-after227v7-').replace('epoch256_delivery_recovery_v1/','epoch227_98265248_after256_peers_v1/')
 marker='impl Scope {\n    fn selected_264'
 text=once(text,marker,route+'\n'+marker)
 begin=text.index('    fn after256(&self, stage: Stage)')
 end=text.index('    fn dispatch_after231',begin)
 old=text[begin:end];new=old.replace('after256','after227v7').replace('AFTER256_DISPATCH','AFTER227V7_DISPATCH').replace('selected_after266_retained','selected_after256')
 text=once(text,old,old+new)
 text=once(text,'&& self.after256(stage).is_none() {','&& self.after256(stage).is_none() && self.after227v7(stage).is_none() {')
 text=once(text,'let selected = self.selected_after256(stage, &target)?;','let selected = self.selected_after227v7(stage, &target)?;')
 tests=(OLD/'route-test.rs.in').read_text().replace('recovery256_dispatch','recovery227v7_dispatch').replace('AFTER256_DISPATCH','AFTER227V7_DISPATCH').replace('after256','after227v7')
 tests=once(tests,'        let mut known = vec![original];','        let mut known = vec![original, &AFTER256_DISPATCH[i]];')
 marker='mod tests {\n    use super::*;\n';text=once(text,marker,marker+tests)
 for row in SELECTORS:assert text.count('fn '+row['name'].split('::')[-1]+'()')==1
 for epoch in (212,266):assert text.count(PREFIX+f'dispatch{epoch}.py')==1
 return text
