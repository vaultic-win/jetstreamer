"""Execute only the admitted offline Rust source-validator commands."""
import json
import os
from pathlib import Path
import runpy
import subprocess

def main():
    c = runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
    kit, unit, ref, bound = (c[k] for k in ('KIT', 'UNIT', 'ref', 'bound'))
    assert __debug__ and os.geteuid() == 0 and Path(__file__).resolve() == kit/'build.py'
    assert os.sched_getaffinity(0) == {30, 31}
    cg = Path('/sys/fs/cgroup/system.slice')/unit
    assert (cg/'memory.max').read_text().strip() == str(1 << 30)
    assert (cg/'memory.swap.max').read_text().strip() == '0'
    b = bound(ref(kit/'sources.json')); recipe = bound(ref(kit/'recipe.json'))
    c['validate_recipe'](recipe)
    admission = bound(ref(kit/'admission.json')); repo = Path(b['repository'])
    assert admission['unit'] == unit and admission['actor'] == ref(Path(__file__))
    assert admission['source'] == ref(kit/'sources.json')
    assert c['git'](repo, 'rev-parse', 'HEAD').decode().strip() == b['revision']
    assert not c['git'](repo, 'status', '--porcelain')
    for name, digest in b['source_hashes'].items(): assert ref(repo/name)['sha256'] == digest
    assert ref(recipe['rustc']['path']) == recipe['rustc']
    for path, digest in recipe['dependencies'].items(): assert ref(path)['sha256'] == digest
    results = []
    for argv in b['commands']:
        subprocess.run(argv, check=True)
        results.append(dict(argv=argv, exit_code=0))
    outputs = {}
    for kind, argv in zip(('normal', 'actual'), recipe['tests'], strict=True):
        result = subprocess.check_output(argv, text=True)
        outputs[kind] = result; print(result, flush=True)
    c['validate_tests'](outputs, recipe)
    executable = kit/'output/epoch231_99941839_retained_source'
    executable.chmod(0o555)
    proposal = kit/'output/source.json'
    subprocess.run([str(executable), str(proposal)], check=True)
    # Rust alone validates the source data and emits the candidate. This records it.
    candidate = bound(ref(proposal))
    assert candidate['schema'] == 'foundation-epoch231-99941839-retained-source-candidate-v1'
    assert (candidate['positions'], candidate['total_recorded_blocks'], candidate['overlap_positions']) == (22465, 20700, 15114)
    for key in ('namespace_verified', 'normalized_history_verified', 'replay_admitted', 'publication_authorized'):
        assert candidate[key] is False
    for name, digest in b['source_hashes'].items(): assert ref(repo/name)['sha256'] == digest
    c['save'](kit/'output/build.json', dict(schema='foundation-231-retained-source-build-v1',
        source_revision=b['revision'], source_hashes=b['source_hashes'], recipe=ref(kit/'recipe.json'),
        rustc=recipe['rustc'], dependencies=recipe['dependencies'], command_results=results,
        test_outputs=outputs, tests_passed=True, artifact=ref(executable), proposal=ref(proposal),
        admission=ref(kit/'admission.json'), invocation_id=os.environ['INVOCATION_ID'],
        payload_bytes_read=0, payload_bytes_transferred=0, replay_admitted=False, publication_authorized=False))

if __name__ == '__main__': main()
