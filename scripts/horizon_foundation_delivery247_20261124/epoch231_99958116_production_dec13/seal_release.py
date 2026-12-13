"""Bind actual controls and held input custody without starting any unit."""
from pathlib import Path
import argparse
import json
import os
import runpy
HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/'controls.py'))
O,I,C,STATE=(B[k] for k in ('O','I','C','STATE'))


def seal(revision,qualified):
    assert __debug__ and not os.geteuid() and HERE==O['OPERATOR']
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==C['BOOT']
    for name in ('cadence-registration.json','admitted','control-source-policy.json','qualified-controls-handoff.json'):
        assert not os.path.lexists(STATE/name)
    assert not os.path.lexists(O['VERIFY'])
    release,source,proof=B['current_controls'](qualified,revision)
    path=Path(source['path'])
    data=path.read_bytes()
    assert C['sha'](data)==source['sha256'] and json.loads(data)==I['read'](source)
    assert I['save'](STATE/'control-source-policy.json',data,0o400,0)==release['source_policy']
    digest=C['sha'](C['encode'](release))
    target=STATE/f'dispatch-release-{digest}.json'
    assert proof['checked_tip']==B['CACHE']['tip']()
    reference=I['save'](target,release,0o400,0)
    assert reference==C['ref'](target,digest)
    return reference


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--revision',required=True)
    p.add_argument('--qualified',nargs=2,required=True,metavar=('PATH','SHA256'))
    args=p.parse_args()
    print(json.dumps(seal(args.revision,C['ref'](*args.qualified))))
