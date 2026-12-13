"""Add the exact V7 guard route to all retained V4 guard source bytes."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
OLD=runpy.run_path(str(HERE.with_name('epoch227_98265248_guard_v4_after212')/'common.py'))
E=OLD['E'];sha=E['sha'];once=E['once'];ENTRY=E['ENTRY'];SPLIT=E['SPLIT']
PREIMAGE=OLD['METHOD']['rendered_sha256']
OLD_ROUTE='EPOCH227_98265248_SCOPED_UNIT';NEW_ROUTE='EPOCH227_98265248_BOOTSTRAP_UNIT'
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v7')
UNIT='qa-foundation-227-98265248-retained-guard-build-dec13-v7.service'
PRODUCER='horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7')
VISIBLE=E['VISIBLE']
RUNTIME=KIT.parent/'horizon227-checkpoint-98265248-retained-production-v7'
FIXTURE=KIT.parent/'horizon227-checkpoint-98265248-retained-startup-fixture-v7'
ROUTE_TESTS=[n.replace('_scoped_','_bootstrap_') for n in E['NEW_TESTS']]
NEW_TESTS=ROUTE_TESTS+['split227::tests::epoch227_98265248_bootstrap_replays_actual_v6_guard_and_mount_rejection']

def render(blobs):
 donor=E['render'](blobs,OLD['METHOD']['source_hashes'],OLD['BASE']['rendered_sha256'])
 assert {n:sha(v) for n,v in donor.items()}==PREIMAGE
 files=dict(donor);src=files[ENTRY].decode()
 old='const '+OLD_ROUTE+': &str =\n    "'+E['PRODUCER']+'";'
 src=once(src,old,old+'\nconst '+NEW_ROUTE+': &str =\n    "'+PRODUCER+'";')
 src=once(src,'            | '+OLD_ROUTE,'            | '+OLD_ROUTE+'\n            | '+NEW_ROUTE)
 files[ENTRY]=src.encode();src=files[SPLIT].decode()
 start=src.index('            super::'+OLD_ROUTE+' => Some((')
 old=src[start:src.index('            )),\n',start)+len('            )),\n')]
 assert old.count('-v4/')==2
 src=once(src,old,old+old.replace(OLD_ROUTE,NEW_ROUTE).replace('-v4/','-v7/'))
 for expr in ('self.unit','self.scope.unit'):
  old=expr+' == super::'+OLD_ROUTE+' {'
  src=once(src,old,expr+' == super::'+OLD_ROUTE+' || '+expr+' == super::'+NEW_ROUTE+' {')
 old='self.scope.unit != super::'+OLD_ROUTE
 src=once(src,old,old+' && self.scope.unit != super::'+NEW_ROUTE)
 old='const SCOPED_HOST: &str = "'+str(E['ROOT'])+'";'
 src=once(src,old,old+'\nconst BOOTSTRAP_HOST: &str = "'+str(ROOT)+'";')
 old='        super::'+OLD_ROUTE+' => Some(Path::new(SCOPED_HOST)),'
 src=once(src,old,old+'\n'+old.replace(OLD_ROUTE,NEW_ROUTE).replace('SCOPED_HOST','BOOTSTRAP_HOST'))
 old='super::'+OLD_ROUTE+'] {'
 src=once(src,old,'super::'+OLD_ROUTE+',super::'+NEW_ROUTE+'] {')
 for old,new in [('host != Path::new(SCOPED_HOST),','host != Path::new(SCOPED_HOST) && host != Path::new(BOOTSTRAP_HOST),'),
                 (' | super::'+OLD_ROUTE+') {',' | super::'+OLD_ROUTE+' | super::'+NEW_ROUTE+') {')]:
  assert src.count(old)==2
  src=src.replace(old,new)
 marker='    #[cfg(feature = "epoch227-split-periodic-guard")]\n    #[test]\n    fn epoch227_98225281_checkpoint_'
 start=src.index('    fn alias_source_scoped(')
 old=src[start:src.index(marker,start)]
 new=old.replace(OLD_ROUTE,NEW_ROUTE).replace('SCOPED_HOST','BOOTSTRAP_HOST').replace('-v4','-v7')
 new=new.replace('alias_source_scoped(', 'alias_source_bootstrap(').replace('check_alias_scoped(', 'check_alias_bootstrap(')
 for a,b in zip(E['NEW_TESTS'],ROUTE_TESTS,strict=True):
  new=once(new,'fn '+a.split('::')[-1]+'()', 'fn '+b.split('::')[-1]+'()')
 src=once(src,old,old+new+(HERE/'actual_case.rs').read_text());files[SPLIT]=src.encode()
 assert {n for n in files if files[n]!=donor[n]}=={ENTRY,SPLIT}
 assert src.count(NEW_ROUTE)==src.count(OLD_ROUTE) and src.count('BOOTSTRAP_HOST')==src.count('SCOPED_HOST')+1
 for n in OLD['TESTS']+NEW_TESTS:assert src.count('fn '+n.split('::')[-1]+'()')==1
 files.update({name:(HERE/name).read_bytes() for name in ('v6-guard-plan.json','v6-mount-observation.json')})
 return files
