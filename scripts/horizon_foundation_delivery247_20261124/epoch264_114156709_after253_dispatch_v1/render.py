"""Pure additive E264 dispatcher overlay; preserve the staged E253 generation."""
from pathlib import Path
import hashlib,json,re,runpy,subprocess
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
PRIOR=runpy.run_path(str(HERE.with_name('epoch253_staged_delivery_v3')/'render.py'))
DONOR='3059499cd61d3c9e7cfbf2a0d111b0f59496d714'
RESTORED_DONOR='cb0683afdea385845ad10a6348c067f9ed79ddae'
MODULE='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
ALIAS=MODULE[:-3]+'_after253_dispatch_dec13_v1.rs'
SOURCE=HERE.relative_to(REPO).as_posix()+'/dispatch.py'
SHA=lambda data:hashlib.sha256(data).hexdigest()
def git(*args):return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(REPO),'-C',str(REPO),*args],timeout=60)
def once(text,old,new):
 assert text.count(old)==1,old
 return text.replace(old,new)
def module():
 s=git('show',DONOR+':'+MODULE).decode()
 s=once(s,'impl Scope {\n    fn selected_264', (HERE/'route.rs.in').read_text()+'\nimpl Scope {\n    fn selected_264')
 marker='    fn dispatch_after231(&self, stage: Stage) -> Result<&Scope> {'
 extra="""    fn after253_replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch { return None; }
        AFTER253_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after253(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after253_replacement(stage) else { return self.selected_after264(stage,target); };
        let base=Path::new("/var/lib/jetstreamer");
        if target == base.join(new.state).join(self.units[0]) { return Ok(new); }
        let old=self.selected_after264(stage,target)?;
        ensure!(target == base.join(old.state).join(self.units[0]), "foreign E264 after253 dispatcher");
        Ok(old)
    }
"""
 s=once(s,marker,extra+marker)
 s=once(s,'&& self.after227_replacement(stage).is_none() && self.after264_replacement(stage).is_none() {','&& self.after227_replacement(stage).is_none() && self.after264_replacement(stage).is_none()\n            && self.after253_replacement(stage).is_none() {')
 s=once(s,'let selected = self.selected_after264(stage, &target)?;','let selected = self.selected_after253(stage, &target)?;')
 s=once(s,'mod tests {\n    use super::*;\n','mod tests {\n    use super::*;\n'+(HERE/'route-test.rs.in').read_text())
 return s

def render():
 values,old=PRIOR['render']();values[MODULE]=module();values[SOURCE]=(HERE/'dispatch.py').read_text()
 aliases={n:v['compiled_copy'] for n,v in old['paths'].items()};aliases[MODULE]=ALIAS;aliases[SOURCE]=SOURCE
 return values,dict(schema='foundation-264-after253-dispatch-source-overlay-v1',donor=DONOR,restored_donor=RESTORED_DONOR,
  paths={n:dict(compiled_copy=aliases[n],compiled_sha256=SHA(t.encode())) for n,t in values.items()},
  changed=[MODULE],added=[SOURCE],selectors=json.loads((HERE/'selectors.json').read_text()),
  compiled=False,admission_issued=False,collector_unchanged=True)

def source(base,private,restored,tip):
 for rev in (base,private,restored,tip):assert re.fullmatch('[0-9a-f]{40}',rev)
 for a,b in ((RESTORED_DONOR,base),(base,private),(private,restored),(restored,tip)):git('merge-base','--is-ancestor',a,b)
 values,out=render();prior_values,prior_overlay=PRIOR['render']()
 for name,text in values.items():
  assert git('show',private+':'+name)==text.encode(),name
  for rev in (restored,tip):assert git('show',rev+':'+out['paths'][name]['compiled_copy'])==text.encode(),name
 for name in prior_values:
  if name!=PRIOR['SOURCE']:
   assert git('show',restored+':'+name)==git('show',base+':'+name)==git('show',tip+':'+name),name
  for rev in (restored,tip):assert git('show',rev+':'+prior_overlay['paths'][name]['compiled_copy'])==prior_values[name].encode(),name
 for name,alias,digest,canonical in json.loads((HERE.with_name('epoch253_staged_delivery_v3')/'donor-overlay.json').read_text())['aliases']:
  for rev in (restored,tip):assert SHA(git('show',rev+':'+alias))==digest,alias
 assert git('diff','--name-only',base,restored).decode().splitlines()==[]
 for retained in ('tools/singleton211-launch/src/native262/foundation_roster_publication253_staged_v2.rs',
                  'tools/singleton211-launch/src/native262/foundation_roster/publication253_staged_v2.rs'):
  for rev in (private,restored,tip):assert git('show',rev+':'+retained)==git('show',base+':'+retained),retained
 out.update(base=base,private=private,restored=restored,checked_tip=tip,
  retained_aliases={v['compiled_copy']:v['compiled_sha256'] for v in prior_overlay['paths'].values()},
  required_tests=[r['selector'] for r in out['selectors']])
 return out
