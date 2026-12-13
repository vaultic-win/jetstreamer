"""Add four dispatcher generations; all worker and collector routes remain original."""
import re
from pathlib import Path
P='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/'
H='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
def compose(text):
 start=text.index('const AFTER227_DISPATCH: &[Scope] = &[');end=text.index('\n];',start)+3
 prior=text[start:end]
 new=prior.replace('AFTER227_DISPATCH','AFTER264_DISPATCH').replace('after227-dispatch-v1','after264-114156709-dispatch-v1').replace('epoch227_after229_dispatch_v1/dispatch.py','epoch264_114156709_production/peer_dispatch.py')
 blocks=[]
 for phase in ('verification','overlap'):
  state='horizon227-98265248-private-'+phase+'-v1'
  found=re.search(r'    Scope \{\n        state: "'+state+r'",.*?\n    \},',text,re.S)
  assert found
  block=found[0].replace(state,'horizon227-98265248-'+phase+'-after264-114156709-dispatch-v1').replace('epoch227_after229_dispatch_v1/verify_private.py','epoch264_114156709_production/peer227_dispatch.py')
  blocks.append(block)
 new=new[:-3]+'\n'+ '\n'.join(blocks)+'\n];'
 text=text[:end]+'\n\n'+new+text[end:]
 start=text.index('    fn after227_replacement(');end=text.index('    fn dispatch_after231(',start)
 new=text[start:end].replace('after227_replacement','after264_replacement').replace('AFTER227_DISPATCH','AFTER264_DISPATCH').replace('selected_after227','selected_after264').replace('selected_after229','selected_after227')
 text=text[:end]+new+text[end:]
 old='&& self.after227_replacement(stage).is_none() {'
 assert text.count(old)==1;text=text.replace(old,'&& self.after227_replacement(stage).is_none() && self.after264_replacement(stage).is_none() {')
 old='let selected = self.selected_after227(stage, &target)?;'
 assert text.count(old)==1;text=text.replace(old,'let selected = self.selected_after264(stage, &target)?;')
 return text+'\n'+Path(__file__).with_name('peer_tests.rs.in').read_text()
