"""Bounded metadata orchestrator; both terminal acceptance gates execute in Rust."""
from pathlib import Path
import json
import os
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main(digest):
    m = runpy.run_path(str(HERE/'recover.py'))
    p = m['load_plan'](digest)
    assert os.sched_getaffinity(0) == {25}
    iid = os.environ['INVOCATION_ID']
    assert re.fullmatch('[0-9a-f]{32}', iid)
    group = Path('/sys/fs/cgroup/system.slice')/m['UNIT']
    assert (group/'memory.max').read_text().strip() == str(2 << 30)
    assert (group/'memory.swap.max').read_text().strip() == '0'
    admission = m['ref'](HERE/'output/admission.json')
    a = m['bound'](admission)
    assert a['plan'] == m['ref'](HERE/'plan.json') and a['collector'] == p['collector']
    m['unchanged'](p, retained=True)
    assert not m['FAILED'].exists()
    outputs = []
    for command in ([p['collector']['path'], m['MONITOR'], m['REGISTRATION']],):
        result = subprocess.run(command, capture_output=True, text=True, timeout=160)
        output = m['publish'](HERE/'output/monitor-command.json', dict(argv=command, invocation_id=iid,
            returncode=result.returncode, stdout=result.stdout, stderr=result.stderr))
        outputs.append(output)
        result.check_returncode()
        emitted = json.loads(result.stdout)
        assert emitted['terminal'] == m['ref'](m['FAILED'])
    terminal = m['ref'](m['FAILED'])
    command = [p['collector']['path'], m['CHECK'], terminal['sha256']]
    result = subprocess.run(command, capture_output=True, text=True, timeout=20)
    output = m['publish'](HERE/'output/semantic-command.json', dict(argv=command, invocation_id=iid,
        returncode=result.returncode, stdout=result.stdout, stderr=result.stderr))
    outputs.append(output)
    result.check_returncode()
    accepted = json.loads(result.stdout)
    # The qualified Rust policy performs all semantic checks; Python only
    # checks that its returned document is the exact canonical artifact.
    assert accepted == m['bound'](terminal)
    semantic = m['publish'](HERE/'output/semantic-check.json', accepted)
    m['unchanged'](p, retained=True)
    assert m['ref'](m['FAILED']) == terminal
    m['publish'](HERE/'output/result.json', dict(invocation_id=iid, admission=admission,
        terminal=terminal, semantic_check=semantic, commands=outputs, publication_authorized=False))


if __name__ == '__main__':
    assert len(sys.argv) == 2
    main(sys.argv[1])
