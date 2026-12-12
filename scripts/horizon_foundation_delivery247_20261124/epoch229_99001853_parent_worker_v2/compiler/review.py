"""Read small closed controls and review their compiled maps in separate privileges."""
import json
import os
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualification.py'))


def inputs():
    table=Q['records']()
    return {k:{name:v[name] for name in ('source_hashes','source_revision','per_depfile_source_hashes','compiled_depfiles',
            'tests_passed','publication_authorized') if name in v} for k,v in table.items()}


def check(head,tip,table):
    assert __debug__ and os.geteuid()!=0
    p=runpy.run_path(str(HERE/'parent/common.py'))
    p['ensure_checkout'](p['REPO'],Q['SOURCE'])
    p['ensure_checkout'](Q['REPO'],head)
    w=Q['WORK']
    operator=Q['operator_files']()
    for kind in ('worker','parent'):
        rows=json.loads((w/(kind+'-sources.json')).read_bytes())
        if kind=='parent':
            rows=rows['parent_sources']
        assert Q['checkout_proof'](tip,head,operator,rows)==(1014,13)
    assert Q['source_maps'](table,tip)==(871,928)
    return dict(operator_revision=head,tip=tip,operator_paths=len(operator),worker_files=291,
                parent_files=765,unique_files=1014,literal_copies=13,
                operator_map_sha256=Q['sha'](json.dumps(operator,sort_keys=True,separators=(',',':')).encode()),
                current_compiled_inputs=871,current_published_paths=928,prior_published_paths=893,
                deployed_binaries_checked=False,compiler_started=False,remote_checked=False)


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['records']:
        print(json.dumps(inputs()))
    else:
        assert sys.argv[1]=='check' and len(sys.argv)==4
        print(json.dumps(check(sys.argv[2],sys.argv[3],json.load(sys.stdin)),sort_keys=True))
