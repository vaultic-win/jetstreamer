"""Source-only E256 delivery enrollment over the qualified E266 V2 private map."""
from pathlib import Path
import hashlib,json,subprocess
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
DONOR='193fab2bed0e012df625708740d1bcf4f7509e97'
BASE='cd6d0ea26eb68f57e05fd2f46d91688e8fde720c'
MODULE='tools/singleton211-launch/src/native262/foundation_roster.rs'
SOURCE='tools/singleton211-launch/src/native262/foundation_roster/publication256_recovery_v1.rs'
ALIAS='tools/singleton211-launch/src/native262/foundation_roster_publication256_recovery_v1.rs'
def git(*args):return subprocess.check_output(['git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(REPO),'-C',str(REPO),*args],timeout=60)
def once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
VMODULE='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
VALIAS='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_after256_recovery_dec13_v1.rs'
ACTORS={e:f"scripts/horizon_foundation_delivery247_20261124/epoch256_delivery_recovery_v1/dispatch{e}.py" for e in (212,266)}
SELECTORS=json.loads((HERE/'peer-selectors.json').read_bytes())
def apply(text):
    assert 'AFTER256_DISPATCH' not in text
    assert all(text.count(path)==1 for path in (
        'epoch212_91692166_retained_retry_v2/verify_private.py',
        'epoch266_115174703_retained/verify_private.py'))
    start='impl Scope {\n    fn selected_264'
    text=once(text,start,(HERE/'route.rs.in').read_text()+'\n'+start)
    marker='    fn dispatch_after231(&self, stage: Stage) -> Result<&Scope> {'
    extra="""    fn after256(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER256_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after256(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after256(stage) else {
            return self.selected_after266_retained(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after266_retained(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign retained verification dispatcher");
        Ok(old)
    }
"""
    text=once(text,marker,extra+marker)
    old='&& self.after266_retained(stage).is_none() {'
    text=once(text,old,old[:-1]+'&& self.after256(stage).is_none() {')
    text=once(text,'let selected = self.selected_after266_retained(stage, &target)?;',
              'let selected = self.selected_after256(stage, &target)?;')
    tests='mod tests {\n    use super::*;\n'
    text=once(text,tests,tests+(HERE/'route-test.rs.in').read_text())
    assert len(SELECTORS)==len(set(row['selector'] for row in SELECTORS))==2
    for epoch,row in zip((212,266),SELECTORS,strict=True):
        assert row['ignored'] is False and text.count(ACTORS[epoch])==1
        assert text.count('fn '+row['selector'].split('::')[-1]+'()')==1
    return text


def roster():
 s=git('show',DONOR+':'+MODULE).decode()
 s=once(s,'mod publication256;','mod publication256;\nmod publication256_recovery_v1;')
 marker='    let active_keeper_266 = before.contains(keeper266::UNIT)'
 # A different epoch with a distinct CPU group and independent output is
 # eligible only when the normal owner, guard, RAM and disk gates also pass.
 s=once(s,marker,"""    let active_publication_256_recovery = before.contains(publication256_recovery_v1::UNIT).then(|| {
        ensure!(active_publication_256.is_none() && active_publication_253.is_none()
            && !before.contains(replay256::UNIT)
            && !matches!(&quote, Some(Quote::FullReplay(full)) if full.epoch == 256),
            "epoch 256 retry overlaps an original publisher or replay");
        publication256_recovery_v1::active(n)
    }).transpose()?;
"""+marker)
 aux='        (publication256::UNIT, active_publication_256.as_ref()),'
 s=once(s,aux,aux+'\n        (publication256_recovery_v1::UNIT, active_publication_256_recovery.as_ref()),')
 # Legacy readers match by epoch alone. First remove a verified exact retry claim.
 previous='    publication256::reconcile_fleet(n, &mut admission_fleet, active_publication_256.as_ref())?;'
 s=once(s,previous,'    publication256_recovery_v1::reconcile_fleet(n, &mut admission_fleet, active_publication_256_recovery.as_ref())?;\n'+previous)
 a=s.index('    if active_publication_256.is_some() {')
 b=s.index('    if active_publication_253.is_some() {',a)
 block=s[a:b].replace('active_publication_256','active_publication_256_recovery').replace('publication256::','publication256_recovery_v1::')
 s=s[:b]+block+s[b:]
 old='    let delivery_256_disk = active_publication_256.as_ref().map_or(0, |_| publication256::EVIDENCE);'
 s=once(s,old,"""    let delivery_256_disk = capacity::add(
        active_publication_256.as_ref().map_or(0, |_| publication256::EVIDENCE),
        active_publication_256_recovery.as_ref().map_or(0, |_| publication256_recovery_v1::EVIDENCE))?;""")
 s=once(s,'if let Some(publisher) = active_publication_256.as_ref() {','if let Some(publisher) = active_publication_256.as_ref().or(active_publication_256_recovery.as_ref()) {')
 start='    if publication256::action(&root) {'
 s=once(s,start,'    if publication256_recovery_v1::action(&root) {\n        return publication256_recovery_v1::run(&root, args.collect());\n    }\n'+start)
 return s

def render():
 donor=json.loads((HERE/'donor-overlay.json').read_text())
 assert donor['donor']==DONOR and donor['base']==BASE and len(donor['aliases'])==18
 values={row[0]:git('show',DONOR+':'+row[0]).decode() for row in donor['aliases']}
 for name,alias,h,original in donor['aliases']:
  assert hashlib.sha256(values[name].encode()).hexdigest()==h,name
  assert git('show',BASE+':'+alias)==values[name].encode(),alias
  assert hashlib.sha256(git('show',BASE+':'+name)).hexdigest()==original,name
 values[VMODULE]=apply(values[VMODULE]);values[MODULE]=roster();values[SOURCE]=(HERE/'publication256_recovery_v1.rs').read_text()
 paths={row[0]:row[1] for row in donor['aliases']};paths[VMODULE]=VALIAS;paths[MODULE]=ALIAS;paths[SOURCE]=SOURCE
 return values,dict(schema='foundation-256-recovery-delivery-source-overlay-v1',donor=DONOR,base=BASE,
  donor_plan=donor['donor_plan'],changed=[MODULE,VMODULE],added=[SOURCE,*ACTORS.values()],
  paths={n:dict(compiled_copy=paths[n],compiled_sha256=hashlib.sha256(t.encode()).hexdigest()) for n,t in values.items()},
  original_collector_unchanged=True,compiled=False,admission_issued=False)


def source(base,private,restored,tip):
 """Check immutable source revisions only; never build, stage, seal or fetch."""
 import re
 for revision in (base,private,restored,tip):
  assert re.fullmatch('[0-9a-f]{40}',revision)
 for parent,child in ((BASE,base),(base,private),(private,restored),(restored,tip)):
  git('merge-base','--is-ancestor',parent,child)
 values,overlay=render()
 changed=git('diff','--name-only','--no-renames',base,private).decode().splitlines()
 assert set(changed)==set(values),(changed,values.keys())
 donor=json.loads((HERE/'donor-overlay.json').read_text())
 for name,text in values.items():
  data=text.encode();row=overlay['paths'][name]
  assert git('show',private+':'+name)==data,name
  for revision in (restored,tip):
   assert git('show',revision+':'+row['compiled_copy'])==data,(revision,name)
 for name,alias,digest,canonical in donor['aliases']:
  assert hashlib.sha256(git('show',base+':'+name)).hexdigest()==canonical,name
  for revision in (restored,tip):
   assert git('show',revision+':'+name)==git('show',base+':'+name),name
   assert hashlib.sha256(git('show',revision+':'+alias)).hexdigest()==digest,alias
 assert set(git('diff','--name-only','--no-renames',base,restored).decode().splitlines())=={SOURCE,ALIAS,VALIAS}
 for old in ('tools/singleton211-launch/src/native262/foundation_roster_publication253_staged_v3.rs',
             'tools/singleton211-launch/src/native262/foundation_roster/publication253_staged_v3.rs',
             'tools/singleton211-launch/src/native262/foundation_roster/publication256.rs',
             'tools/singleton211-launch/src/native262/foundation_roster/publication256_git_dispatch.rs',
             'tools/singleton211-launch/src/native262/foundation_roster_publication253_staged_v2.rs',
             'tools/singleton211-launch/src/native262/foundation_roster/publication253_staged_v2.rs'):
  for revision in (restored,tip):assert git('show',revision+':'+old)==git('show',BASE+':'+old),old
 for epoch,actor in ACTORS.items():
  for revision in (private,restored,tip):assert git('show',revision+':'+actor)==git('show',base+':'+actor)
 selectors=json.loads((HERE/'selectors.json').read_text())+SELECTORS
 return dict(overlay,base=base,private=private,restored=restored,checked_tip=tip,
  foundation_base=BASE,required_tests=[r['selector'] for r in selectors],
  selectors=selectors,retained_aliases={row[1]:row[2] for row in donor['aliases']})
