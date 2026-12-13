"""Render the published guard first and then add only the restart route."""
from pathlib import Path
import hashlib
import re
import runpy

HERE = Path(__file__).resolve().parent
def sha(body):
    return hashlib.sha256(body).hexdigest()

assert sha((HERE / 'donor.py').read_bytes()) == '2a093c7a98d8aa8742bb26aa7d0a88ceae6b0032fcbe40b181defd81e8c3d9fc'
D = runpy.run_path(str(HERE / 'donor.py'))
def successor(old):
    before, suffix = str(old).rsplit('-v1', 1)
    assert suffix in ('', '.service')
    value = before+'-v2'+suffix
    return Path(value) if isinstance(old,Path) else value


KIT, UNIT, PRODUCER, ROOT, RUNTIME, FIXTURE = (
    successor(D[k]) for k in ('KIT', 'UNIT','PRODUCER','ROOT','RUNTIME','FIXTURE'))
VISIBLE = D['ROOT']
SOURCE, ENTRY, SPLIT, once = (D[k] for k in ('SOURCE','ENTRY','SPLIT','once'))
NEW_TESTS = [
    'split227::tests::epoch227_98265248_retry_retained_checkpoint_uses_its_exact_mount_and_ceiling',
    'split227::tests::epoch227_98265248_retry_rejects_foreign_identity_storage_and_startup_bindings',
    'split227::tests::epoch227_98265248_retry_rejects_foreign_private_mounts',
    'split227::tests::epoch227_98265248_retry_binds_exact_worker_cgroup_and_visible_root',
]
OLD = 'EPOCH227_98265248_RETAINED_UNIT'
NEW = 'EPOCH227_98265248_RETRY_UNIT'


def pair(text, old, new):
    return once(text, old, old + new)


def extend_entry(src):
    line='const '+OLD+': &str =\n    "'+D['PRODUCER']+'";'
    src=pair(src,line,'\nconst '+NEW+': &str =\n    "'+PRODUCER+'";')
    src=pair(src,'            | '+OLD,'\n            | '+NEW)
    signature='fn workers(unit: &Unit, worker_root: &Path) -> Result<Vec<(u32, u64)>> {'
    return pair(src,signature,'\n    let worker_root = split227::retry_worker_root(&unit.cgroup, worker_root)?;')


def extend_split(src):
    start = src.index('            super::'+OLD+' => Some((')
    old = src[start:src.index('            )),\n', start)+len('            )),\n')]
    src = pair(src,old,old.replace(OLD, NEW).replace('-v1/', '-v2/'))
    for expr in ('self.unit','self.scope.unit'):
        old='} else if '+expr+' == super::'+OLD+' {'
        src=once(src,old,old.replace(' {',' || '+expr+' == super::'+NEW+' {'))
    old='                && (1..SCRATCH_INODES).contains(&self.minimum_free_scratch_inodes),'
    src=once(src,old,'''                && (self.scope.unit != super::EPOCH227_98265248_RETRY_UNIT
                    || (self.maximum_scratch_used_bytes == EPOCH227_98265248_SCRATCH_BYTES - (64 << 20)
                        && self.minimum_free_scratch_inodes == 1024
                        && self.home_run_root.inode != 81835248
                        && self.scope.home_output.inode != 81835252))
'''+old)
    src=once(src,'fn inspect(\n',(HERE/'bind_alias.rs').read_text()+'\nfn inspect(\n')
    src=once(src,'    let producer_root = under(File::open(proc_dir.join("root"))?, relative)?;', '''    let visible = producer_root_path(&scope.unit, root)?;
    let producer_root = under(File::open(proc_dir.join("root"))?, visible.strip_prefix("/")?)?;
    if scope.unit == super::EPOCH227_98265248_RETRY_UNIT {
        let pin = home_root.context("retry requires a pinned HOME backing")?;
        let host = descriptor_pin(&under(File::open("/")?, relative)?)?;
        let private = descriptor_pin(&producer_root)?;
        ensure!(host.backing() == *pin && private.backing() == *pin
            && private.unique_mount_id != host.unique_mount_id
            && host.inode != 81835248 && scope.home_output.inode != 81835252,
            "retry must use its own backing and a private alias");
        let source = alias_source(&mount_table(Path::new("/proc/self/mountinfo"))?, &host)?;
        check_alias(&mount_table(&proc_dir.join("mountinfo"))?, &source, &private, &scope.home_output)?;
    }''')
    src=once(src,'    let host_output = under(File::open("/")?, &relative.join("output"))?.metadata()?;', '''    let output_fd = under(File::open("/")?, &relative.join("output"))?;
    if scope.unit == super::EPOCH227_98265248_RETRY_UNIT {
        ensure!(descriptor_pin(&output_fd)?.backing() == scope.home_output.backing(),
            "retry output identity or birth mismatch");
    }
    let host_output = output_fd.metadata()?;''')
    src=once(src,'    check_mountinfo(\n        &table,\n        root,','    check_mountinfo(\n        &table,\n        visible,')
    test = '    #[cfg(feature = "epoch227-split-periodic-guard")]\n    #[test]\n    fn epoch227_'
    start = src.index(test + '98265248_retained_checkpoint_')
    old = src[start:src.index(test + '98225281_checkpoint_', start)]
    new = old.replace('fn epoch227_98265248_', 'fn epoch227_98265248_retry_').replace(OLD,NEW)
    new = new.replace('98265248-v1','98265248-v2').replace('98265248-retained-production-v1','98265248-retained-production-v2')
    new = new.replace('98265248-retained-startup-fixture-v1','98265248-retained-startup-fixture-v2')
    new = new.replace('98257605','98265248')
    at='            ("/epoch227_split_storage/minimum_free_scratch_inodes", json!(0)),'
    new = pair(new,at,'''
            ("/epoch227_split_storage/minimum_free_scratch_inodes", json!(1023)),
            ("/epoch227_split_storage/home_run_root/inode", json!(81835248)),
            ("/epoch227_split_storage/scope/home_output/inode", json!(81835252)),''')
    new += (HERE/'bind_alias_tests.rs').read_text()+'\n'
    assert all(new.count('fn '+name.split('::')[-1]+'()')==1 for name in NEW_TESTS)
    return pair(src,old,new)


def render(blobs, hashes, originals):
    donor = D['render'](blobs,hashes)
    assert {k:sha(v) for k,v in donor.items()}==originals
    files = donor.copy()
    files[ENTRY] = extend_entry(files[ENTRY].decode()).encode()
    files[SPLIT] = extend_split(files[SPLIT].decode()).encode()
    assert {k for k in files if files[k]!=donor[k]}=={ENTRY,SPLIT}
    assert set(re.findall(r'\#\[path = "([^"]+)"\]',files[ENTRY].decode()))==files.keys()-{ENTRY}
    for k in (ENTRY, SPLIT):
        def functions(body):
            return set(re.findall(rb'^\s*fn (\w+)\(', body, re.M))
        assert functions(donor[k])<=functions(files[k])
    return files
