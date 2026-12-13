"""Add a V3 private-propagation restart without removing the V1/V2 guard routes."""
from pathlib import Path
import hashlib,re,runpy
HERE=Path(__file__).resolve().parent
V2=runpy.run_path(str(HERE/'enroll_v2.py'))
D=V2['D']
sha=V2['sha'];once=D['once'];SOURCE,ENTRY,SPLIT=(D[k] for k in ('SOURCE','ENTRY','SPLIT'))
def successor(value):
 text=str(value).replace('-v2','-v3')
 assert text!=str(value)
 return Path(text) if isinstance(value,Path) else text
KIT,UNIT,PRODUCER,ROOT,RUNTIME,FIXTURE=(successor(V2[k]) for k in ('KIT','UNIT','PRODUCER','ROOT','RUNTIME','FIXTURE'))
VISIBLE=V2['VISIBLE']
OLD='EPOCH227_98265248_RETRY_UNIT';NEW='EPOCH227_98265248_PRIVATE_UNIT'
NEW_TESTS=[n.replace('_retry_','_private_') for n in V2['NEW_TESTS']]

def render(blobs,hashes,originals):
 donor=V2['render'](blobs,hashes,originals)
 files=dict(donor)
 src=files[ENTRY].decode()
 old='const '+OLD+': &str =\n    "'+V2['PRODUCER']+'";'
 src=once(src,old,old+'\nconst '+NEW+': &str =\n    "'+PRODUCER+'";')
 src=once(src,'            | '+OLD,'            | '+OLD+'\n            | '+NEW)
 files[ENTRY]=src.encode()
 src=files[SPLIT].decode()
 start=src.index('            super::'+OLD+' => Some((')
 old=src[start:src.index('            )),\n',start)+len('            )),\n')]
 src=once(src,old,old+old.replace(OLD,NEW).replace('-v2/','-v3/'))
 for expr in ('self.unit','self.scope.unit'):
  old=expr+' == super::'+OLD+' {'
  src=once(src,old,expr+' == super::'+OLD+' || '+expr+' == super::'+NEW+' {')
 src=once(src,'(self.scope.unit != super::'+OLD,'((self.scope.unit != super::'+OLD+' && self.scope.unit != super::'+NEW+')')
 src=src.replace('if scope.unit == super::'+OLD+' {','if matches!(scope.unit.as_str(), super::'+OLD+' | super::'+NEW+') {')
 src=once(src,'const RETRY_VISIBLE: &str =','const PRIVATE_HOST: &str = "'+str(ROOT)+'";\nconst RETRY_VISIBLE: &str =')
 a=src.index("fn producer_root_path<'a>")
 b=src.index('fn alias_source(',a)
 src=src[:a]+(HERE/'private_routes.rs').read_text()+'\n'+src[b:]
 src=once(src,'fn alias_source(table: &str, host: &MountPin) -> Result<PathBuf> {',
  'fn alias_source(table: &str, host: &MountPin) -> Result<PathBuf> { alias_source_for(table,host,Path::new(RETRY_HOST)) }\nfn alias_source_for(table: &str, host: &MountPin, root: &Path) -> Result<PathBuf> {')
 src=once(src,'let rel = Path::new(RETRY_HOST).strip_prefix(mount)?;','let rel = root.strip_prefix(mount)?;')
 old='fn check_alias(\n    table: &str, source: &Path, producer: &MountPin, output: &MountPin,\n) -> Result<()> {'
 src=once(src,old,old+' check_alias_for(table,source,producer,output,Path::new(RETRY_HOST)) }\nfn check_alias_for(table: &str, source: &Path, producer: &MountPin, output: &MountPin, root: &Path) -> Result<()> {')
 src=once(src,'path.starts_with(RETRY_HOST)','path.starts_with(root)')
 src=src.replace('v.starts_with("shared:")','v.starts_with("shared:") || v.starts_with("master:") || v.starts_with("propagate_from:")')
 src=once(src,'alias_source(&mount_table(Path::new("/proc/self/mountinfo"))?, &host)?','alias_source_for(&mount_table(Path::new("/proc/self/mountinfo"))?, &host, root)?')
 src=once(src,'check_alias(&mount_table(&proc_dir.join("mountinfo"))?, &source, &private, &scope.home_output)?','check_alias_for(&mount_table(&proc_dir.join("mountinfo"))?, &source, &private, &scope.home_output, root)?')
 marker='    #[cfg(feature = "epoch227-split-periodic-guard")]\n    #[test]\n    fn epoch227_'
 start=src.index(marker+'98265248_retry_retained_checkpoint_')
 stop=src.index(marker+'98225281_checkpoint_',start)
 old=src[start:stop]
 new=old.replace('_retry_', '_private_').replace(OLD,NEW).replace('RETRY_HOST','PRIVATE_HOST').replace('-v2','-v3')
 new=new.replace('alias_source(', 'alias_source_private(').replace('check_alias(', 'check_alias_private(')
 # Local aliases preserve test syntax while selecting the exact third root.
 prefix='    fn alias_source_private(t: &str,p: &MountPin)->Result<PathBuf>{alias_source_for(t,p,Path::new(PRIVATE_HOST))}\n    fn check_alias_private(t: &str,s: &Path,p: &MountPin,o: &MountPin)->Result<()>{check_alias_for(t,s,p,o,Path::new(PRIVATE_HOST))}\n'
 src=once(src,old,old+prefix+new)
 files[SPLIT]=src.encode()
 assert {n for n in files if files[n]!=donor[n]}=={ENTRY,SPLIT}
 for n in V2['NEW_TESTS']+NEW_TESTS:assert src.count('fn '+n.split('::')[-1]+'()')==1
 return files
