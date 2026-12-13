"""Render two narrowly changed guard sources alongside the three original modules.

The sealed compiler reads these five files directly. No shared Rust source path changes.
"""
from pathlib import Path
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
KIT = Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v1')
UNIT = 'qa-foundation-227-98265248-retained-guard-build-dec13-v1.service'
PRODUCER = 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v1.service'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1')
RUNTIME = KIT.parent / 'horizon227-checkpoint-98265248-retained-production-v1'
FIXTURE = KIT.parent / 'horizon227-checkpoint-98265248-retained-startup-fixture-v1'
PREFIX = 'horizon_standalone_guard_'
ENTRY = PREFIX + 'bin.rs'
SPLIT = PREFIX + 'split227.rs'
SOURCE = Path('jetstreamer-utils/src')
NEW_TESTS = [
    'split227::tests::epoch227_98265248_retained_checkpoint_uses_its_exact_mount_and_ceiling',
    'split227::tests::epoch227_98265248_rejects_foreign_identity_storage_and_startup_bindings',
]
def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def extend(name, body):
    if name not in (ENTRY, SPLIT):
        return body
    src = body.decode()
    if name == ENTRY:
        const = ('const EPOCH227_98257605_RETAINED_UNIT: &str =\n'
                 '    "horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service";')
        src = once(src, const, const + '\n' + const.replace('98257605', '98265248'))
        old = '            | EPOCH227_98257605_RETAINED_UNIT'
        return once(src, old, old + '\n' + old.replace('98257605', '98265248')).encode()
    old = 'const EPOCH227_98249569_SCRATCH_BYTES: u64 = 128 << 30;'
    src = once(src, old, old + '\nconst EPOCH227_98265248_SCRATCH_BYTES: u64 = 160 << 30;')
    old = 'const EPOCH227_98249569_HOME_BYTES: u64 = (16 << 30) + (80 << 20);'
    src = once(src, old, old + '\n#[cfg(feature = "epoch227-split-periodic-guard")]\n'
               'const EPOCH227_98265248_HOME_BYTES: u64 = (20 << 30) + (80 << 20);')
    start = src.index('            super::EPOCH227_98257605_RETAINED_UNIT => Some((')
    old = src[start:src.index('            )),\n', start)+len('            )),\n')]
    assert old.count('98257605') == 3
    src = once(src, old, old + old.replace('98257605', '98265248'))
    for var, value in [('self.unit', 'EPOCH227_98265248_SCRATCH_BYTES'),
                       ('self.scope.unit', 'Some(EPOCH227_98265248_HOME_BYTES)')]:
        old = ('        } else if [super::EPOCH227_98249569_RETAINED_UNIT, '
               'super::EPOCH227_98257605_RETAINED_UNIT].contains(&'+var+'.as_str()) {')
        src = once(src, old, '        } else if ' + var + ' == super::EPOCH227_98265248_RETAINED_UNIT {\n'
                   '            ' + value + '\n' + old)
    old = '                && (1..SCRATCH_INODES).contains(&self.minimum_free_scratch_inodes),'
    src = once(src, old, '                && (self.scope.unit != super::EPOCH227_98265248_RETAINED_UNIT\n'
               '                    || self.maximum_scratch_used_bytes\n'
               '                        == EPOCH227_98265248_SCRATCH_BYTES - (64 << 20))\n' + old)
    test = '    #[cfg(feature = "epoch227-split-periodic-guard")]\n    #[test]\n    fn epoch227_'
    start = src.index(test + '98257605_retained_checkpoint_')
    old = src[start:src.index(test + '98225281_checkpoint_', start)]
    new = old.replace('98257605', '98265248').replace('98249569', '98265248')
    # Reject the most recent prior scope and its smaller storage caps independently.
    new = new.replace('98241655_HOME_BYTES', '98249569_HOME_BYTES').replace('98241655', '98257605')
    new = once(new, '            ("/epoch227_split_storage/minimum_free_scratch_inodes", json!(0)),',
        '            ("/epoch227_split_storage/maximum_scratch_used_bytes", json!(EPOCH227_98249569_SCRATCH_BYTES - (64 << 20))),\n'
        '            ("/epoch227_split_storage/minimum_free_scratch_inodes", json!(0)),')
    assert all(('fn ' + row.split('::')[-1] + '()') in new for row in NEW_TESTS)
    return once(src, old, old + new).encode()


def render(blobs, source_hashes):
    regular = {str(SOURCE / (PREFIX + name + '.rs')) for name in ('bin','handoff','native227','root','split227')}
    assert set(blobs) == set(source_hashes) == regular
    assert {name: sha(data) for name, data in blobs.items()} == source_hashes
    files = {Path(path).name: extend(Path(path).name, data) for path,data in blobs.items()}
    assert {Path(name).name for name,data in blobs.items() if files[Path(name).name] != data} == {ENTRY,SPLIT}
    assert set(re.findall(r'\#\[path = "([^"]+)"\]',files[ENTRY].decode())) == files.keys()-{ENTRY}
    return files
