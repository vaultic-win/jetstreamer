"""Source-only E253 staged enrollment over the complete qualified E264 private map."""
from pathlib import Path
import hashlib,json,subprocess
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
DONOR='9b8cb171edcbdacb66ece9ee041805ba7198d6fd'
BASE='589daffa050e02b71d752899a50e6a3a7175b340'
MODULE='tools/singleton211-launch/src/native262/foundation_roster.rs'
SOURCE='tools/singleton211-launch/src/native262/foundation_roster/publication253_staged_v3.rs'
ALIAS='tools/singleton211-launch/src/native262/foundation_roster_publication253_staged_v3.rs'
def git(*args):return subprocess.check_output(['git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(REPO),'-C',str(REPO),*args],timeout=60)
def once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def roster():
 s=git('show',DONOR+':'+MODULE).decode()
 s=once(s,'mod publication253;','mod publication253;\nmod publication253_staged_v3;')
 marker='    let active_keeper_266 = before.contains(keeper266::UNIT)'
 s=once(s,marker,'''    let active_publication_253_staged = before.contains(publication253_staged_v3::UNIT).then(|| {
        ensure!(active_publication_253.is_none() && active_publication_256.is_none()
            && !before.contains(replay253::UNIT)
            && !matches!(&quote, Some(Quote::FullReplay(full)) if full.epoch == 253),
            "staged epoch 253 delivery overlaps an original publisher or replay");
        publication253_staged_v3::active(n)
    }).transpose()?;
'''+marker)
 s=once(s,'        (publication253::UNIT, active_publication_253.as_ref()),','        (publication253::UNIT, active_publication_253.as_ref()),\n        (publication253_staged_v3::UNIT, active_publication_253_staged.as_ref()),')
 s=once(s,'    publication253::reconcile_fleet(n, &mut admission_fleet, active_publication_253.as_ref())?;','    publication253_staged_v3::reconcile_fleet(n, &mut admission_fleet, active_publication_253_staged.as_ref())?;\n    publication253::reconcile_fleet(n, &mut admission_fleet, active_publication_253.as_ref())?;')
 a=s.index('    if active_publication_253.is_some() {');b=s.index('    if let Some((singleton_epoch',a)
 block=s[a:b].replace('active_publication_253','active_publication_253_staged').replace('publication253::','publication253_staged_v3::')
 s=s[:b]+block+s[b:]
 s=once(s,'    let delivery_253_disk = active_publication_253.as_ref().map_or(0, |_| publication253::EVIDENCE);','    let delivery_253_disk = capacity::add(\n        active_publication_253.as_ref().map_or(0, |_| publication253::EVIDENCE),\n        active_publication_253_staged.as_ref().map_or(0, |_| publication253_staged_v3::EVIDENCE))?;')
 s=once(s,'    if publication253::action(&root) {','    if publication253_staged_v3::action(&root) {\n        return publication253_staged_v3::run(&root, args.collect());\n    }\n    if publication253::action(&root) {')
 return s

def render():
 donor=json.loads((HERE/'donor-overlay.json').read_text())
 values={row[0]:git('show',DONOR+':'+row[0]).decode() for row in donor['aliases']}
 values[MODULE]=roster();values[SOURCE]=(HERE/'publication253_staged_v3.rs').read_text()
 paths={row[0]:row[1] for row in donor['aliases']};paths[MODULE]=ALIAS;paths[SOURCE]=SOURCE
 return values,dict(schema='foundation-253-staged-delivery-source-overlay-v3',donor=DONOR,base=BASE,
  donor_plan=donor['donor_plan'],changed=[MODULE],added=[SOURCE],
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
 assert set(git('diff','--name-only','--no-renames',base,restored).decode().splitlines())=={SOURCE,ALIAS}
 for old in ('tools/singleton211-launch/src/native262/foundation_roster_publication253_staged_v2.rs',
             'tools/singleton211-launch/src/native262/foundation_roster/publication253_staged_v2.rs'):
  for revision in (restored,tip):assert git('show',revision+':'+old)==git('show',BASE+':'+old),old
 selectors=json.loads((HERE/'selectors.json').read_text())
 return dict(overlay,base=base,private=private,restored=restored,checked_tip=tip,
  foundation_base=BASE,required_tests=[r['selector'] for r in selectors],
  selectors=selectors,retained_aliases={row[1]:row[2] for row in donor['aliases']})
