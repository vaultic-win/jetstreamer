"""Insert a dispatcher choice into the final private verification registry only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
MODULE = 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
PREFIX = HERE.relative_to(TREE).as_posix() + '/'
ACTOR = PREFIX + 'dispatch.py'
SELECTORS = PREFIX + 'control-selectors.json'
MANIFEST = PREFIX + 'emitted266.json'
ORIGINAL = PREFIX.replace('_joint/', '_retained/') + 'verify_private.py'
SELECTOR = 'native262::foundation_roster::verification_handoff::tests::retained266_joint_dispatch_preserves_original_worker_and_collect'
SHA = lambda data: hashlib.sha256(data).hexdigest()


def overlay(text):
    assert text.count(ORIGINAL) == 1 and ACTOR not in text and 'RETAINED266_JOINT' not in text
    assert text.count('    pub(super) fn active(') == 1
    module = (HERE / 'joint.rs.in').read_text()
    test = (HERE / 'joint-test.rs.in').read_text()
    head = '    pub(super) fn active('
    signature = text[text.index(head):text.index('        let unit = self.units[stage.index()];', text.index(head))]
    assert signature.endswith(')> {\n') and len(signature) < 260
    replacement = signature + '        self.dispatch_generation(stage)?.active_registered(n, stage)\n    }\n\n'
    replacement += signature.replace(head, '    fn active_registered(')
    tests = 'mod tests {\n    use super::*;\n'
    start = 'impl Scope {\n    fn envelope('
    assert text.count(start) == text.count(tests) == 1
    result = text.replace(start, module + '\n' + start).replace(signature, replacement).replace(tests, tests + test)
    assert result.count(ACTOR) == result.count(ORIGINAL) == result.count(SELECTOR.split('::')[-1]) == 1
    assert result.replace(tests + test, tests).replace(replacement, signature).replace(module + '\n' + start, start) == text
    return result


def manifest(revision, text):
    assert re.fullmatch('[0-9a-f]{40}', revision)
    assert text.count(ACTOR) == text.count(ORIGINAL) == 1
    assert json.loads((TREE / SELECTORS).read_bytes()) == {
        'native':[dict(selector=SELECTOR, ignored=False)], 'fleet':[], 'collector':[]}
    def binding(name):
        return dict(path=name, sha256=SHA((TREE / name).read_bytes()))
    return dict(schema='foundation-266-115161723-joint-dispatch-v1', control_ancestor=revision,
                modified={MODULE: SHA(text.encode())}, generated={}, actor=binding(ACTOR), selectors=binding(SELECTORS))


def encode(doc):
    return (json.dumps(doc, sort_keys=True, indent=2) + '\n').encode()


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', TREE, *args], timeout=45)


def emit():
    assert __debug__ and os.geteuid() == 1000
    assert TREE.parent == Path('/home/ubuntu/.jetstreamer-private') and TREE.resolve(strict=True) == TREE
    assert git('rev-parse', '--abbrev-ref', 'HEAD') == b'HEAD\n'
    assert not git('status', '--porcelain', '--untracked-files=all')
    head = git('rev-parse', 'HEAD').decode().strip()
    for name in ('dispatch.py', 'control-selectors.json', 'overlay.py', 'joint.rs.in', 'joint-test.rs.in'):
        assert git('show', head + ':' + PREFIX + name) == (HERE / name).read_bytes()
    source = TREE / MODULE
    assert source.resolve(strict=True) == source and source.stat().st_nlink == 1
    text = git('show', head + ':' + MODULE).decode()
    assert text == source.read_text()
    assert 'epoch229_98994104_bank98989675/verify_private.py' in text and 'epoch230_99698428_retained_v3/verify_private.py' in text
    result = overlay(text)
    data = manifest(head, result)
    for path, mode, body in ((TREE / MANIFEST, 'xb', encode(data)), (source, 'wb', result.encode())):
        with path.open(mode) as output:
            output.write(body)
            output.flush()
            os.fsync(output.fileno())
        assert path.read_bytes() == body
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('emit',))
    parser.parse_args()
    print(json.dumps(emit(), sort_keys=True))
