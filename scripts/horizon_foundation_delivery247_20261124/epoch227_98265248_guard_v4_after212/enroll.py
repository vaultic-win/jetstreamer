"""Extend the verified V3 guard with one explicitly scoped fourth attempt."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
V3=runpy.run_path(str(HERE/'enroll_v3.py'))
V2,D,sha,once,SOURCE,ENTRY,SPLIT,VISIBLE=(V3[k] for k in ('V2','D','sha','once','SOURCE','ENTRY','SPLIT','VISIBLE'))
OLD=V3['NEW']
NEW='EPOCH227_98265248_SCOPED_UNIT'
NEW_TESTS=[n.replace('_private_','_scoped_') for n in V3['NEW_TESTS']]
PREIMAGE={'horizon_standalone_guard_bin.rs': '7386a309173f3a539f91ceb58a16fca2e1727cc2fca3238c02d83c440b22bbea', 'horizon_standalone_guard_handoff.rs': '8398eca5b4edd6dc4c67ae5860ad1bcb0da28afe337865f2a64f9c64ba4a7027', 'horizon_standalone_guard_native227.rs': '77eeb85678f9c6c6b520cfb3689f5461e4666a9ed6924ed8736ca72b7711f10d', 'horizon_standalone_guard_root.rs': 'd52579995b7062ab7fa9f0ec33e6d78c3c2b56566a900cbf56afd6c08d86254d', 'horizon_standalone_guard_split227.rs': '10f17cd9a62413acfc4fce7869c14f500faac1d754957985a5e4d2f833772c6c'}
def successor(value):
    assert str(value).count('-v3')==1
    text=str(value).replace('-v3','-v4')
    return Path(text) if isinstance(value,Path) else text
KIT,UNIT,PRODUCER,ROOT,RUNTIME,FIXTURE=(successor(V3[k]) for k in ('KIT','UNIT','PRODUCER','ROOT','RUNTIME','FIXTURE'))

def render(blobs,hashes,originals):
    donor=V3['render'](blobs,hashes,originals)
    assert {n:sha(b) for n,b in donor.items()}==PREIMAGE
    files=dict(donor)
    src=files[ENTRY].decode()
    old='const '+OLD+': &str =\n    "'+V3['PRODUCER']+'";'
    src=once(src,old,old+'\nconst '+NEW+': &str =\n    "'+PRODUCER+'";')
    src=once(src,'            | '+OLD,'            | '+OLD+'\n            | '+NEW)
    files[ENTRY]=src.encode()
    src=files[SPLIT].decode()
    start=src.index('            super::'+OLD+' => Some((')
    old=src[start:src.index('            )),\n',start)+len('            )),\n')]
    assert old.count('-v3/')==2
    src=once(src,old,old+old.replace(OLD,NEW).replace('-v3/','-v4/'))
    for expr in ('self.unit','self.scope.unit'):
        old=expr+' == super::'+OLD+' {'
        src=once(src,old,expr+' == super::'+OLD+' || '+expr+' == super::'+NEW+' {')
    old='self.scope.unit != super::'+OLD
    src=once(src,old,old+' && self.scope.unit != super::'+NEW)
    old='const PRIVATE_HOST: &str = "'+str(V3['ROOT'])+'";'
    src=once(src,old,old+'\nconst SCOPED_HOST: &str = "'+str(ROOT)+'";')
    old='        super::'+OLD+' => Some(Path::new(PRIVATE_HOST)),'
    src=once(src,old,old+'\n'+old.replace(OLD,NEW).replace('PRIVATE_HOST','SCOPED_HOST'))
    old='super::'+OLD+'] {'
    src=once(src,old,'super::'+OLD+',super::'+NEW+'] {')
    for old,new in [('host != Path::new(PRIVATE_HOST),','host != Path::new(PRIVATE_HOST) && host != Path::new(SCOPED_HOST),'),
                    (' | super::'+OLD+') {',' | super::'+OLD+' | super::'+NEW+') {')]:
        assert src.count(old)==2
        src=src.replace(old,new)
    marker='    #[cfg(feature = "epoch227-split-periodic-guard")]\n    #[test]\n    fn epoch227_98225281_checkpoint_'
    start=src.index('    fn alias_source_private(')
    old=src[start:src.index(marker,start)]
    new=old.replace(OLD,NEW).replace('PRIVATE_HOST','SCOPED_HOST').replace('-v3','-v4')
    new=new.replace('alias_source_private(', 'alias_source_scoped(').replace('check_alias_private(', 'check_alias_scoped(')
    for a,b in zip(V3['NEW_TESTS'],NEW_TESTS,strict=True):
        new=once(new,'fn '+a.split('::')[-1]+'()', 'fn '+b.split('::')[-1]+'()')
    src=once(src,old,old+new)
    files[SPLIT]=src.encode()
    assert {n for n in files if files[n]!=donor[n]}=={ENTRY,SPLIT}
    assert src.count(NEW)==src.count(OLD) and src.count('SCOPED_HOST')==src.count('PRIVATE_HOST')
    for n in V2['NEW_TESTS']+V3['NEW_TESTS']+NEW_TESTS:
        assert src.count('fn '+n.split('::')[-1]+'()')==1
    return files
