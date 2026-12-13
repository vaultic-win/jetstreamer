"""Offline reference binding for both observed retries. This never re-enters the fixture or reads a data file."""
from pathlib import Path
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'retry.py'))
M=runpy.run_path(str(R['FIXTURE']/'common.py'))
OLD=R['OLD']
PINS={'profile.json':'7ccac78193418352a88366e050bcd837da1054f904002a1e39d1ea6fefb17bcb',
      'preflight.json':'971a7730557cf87e3ef7664c7b515aaeefb84812983d0f84f8d2aff63702a4b1',
      'recorded-extent.json':'beda539061ad693f738e8af42ead78b645d86648b61b5c6a844d25fc0da6acbc',
      'compiled-source.json':'4f36733026ace5b55bf86825461f8162c7ff957ff3fb84ce6b2303e62d275282',
      'prospective-inputs.json':'ad26536b9517d8be558bf9f728fa5208a9bb899ac97edcebc0cf5becdb4795c6'}
DRAINS=('aa3a418e66aec4b193410757fe977b6ba19aa99a8f67f8950ba387df0ce3410f',
        'c06bf4d4e884089ffc4e08b36bc110d5093e9ff0d5dd6ce302f94aa56046e0b9')
NAMES=('exact_disk_namespace_fixture','copied_worker_fixture','fixture_scope','copied_worker_scope',
       'negative_remount','positive_remount')


def rebind(read=M['bound']):
    documents={k:read(dict(path=str(Path(R['DEPLOYMENT'])/k),sha256=v)) for k,v in PINS.items()}
    for k,doc in documents.items():
        assert R['sha'](R['encode'](doc))==PINS[k]
    profile,preflight=documents['profile.json'],documents['preflight.json']
    assert profile['run_root']==str(M['ROOT']) and profile['unit']==M['UNIT']
    assert profile['worker']==OLD['documents']['profile.json']['worker']
    assert profile['parent_confirmation']==OLD['documents']['profile.json']['parent_confirmation']
    assert profile['guard']==M['GUARD'] and profile['guard_unit'].endswith('-protective-v2')
    assert profile['node']['sha256']==OLD['documents']['profile.json']['node']['sha256']
    assert profile['readonly_bindings']==preflight['fixture_inputs'][:4]==preflight['positive_inputs'][:4]
    assert profile['readonly_bindings']==[dict(row,destination=R['shift'](row['destination'])) for row in OLD['documents']['profile.json']['readonly_bindings']]
    rows=list(OLD['retained_documents'])
    for i,(idx,k) in enumerate(zip((3,4,7,8,9,10),NAMES,strict=True)):
        link=preflight[k]
        assert link['path']==R['shift'](rows[idx]['reference']['path'])
        if i<2:assert link['sha256']==DRAINS[i]
        doc=read(link)
        rows[idx]=dict(reference=link,document=doc)
    assert len(rows)==18
    no,yes=(rows[i]['document'] for i in (3,4))
    assert no['phase']=='workerless' and yes['phase']=='worker-eof'
    assert yes['negative']==preflight['exact_disk_namespace_fixture']
    for i,p in enumerate([no,yes]):
        assert p['scope']==rows[7+i]['reference'] and p['remount_proof']==rows[9+i]['reference']
        assert p['parent_confirmation']==profile['parent_confirmation']
        assert rows[7+i]['document']['profile']['file_bindings']==preflight[('fixture_inputs','positive_inputs')[i]]
    return dict(OLD,documents=documents,metadata_pins=PINS,candidate_source=R['DEPLOYMENT'],
                retained_documents=rows,source_parent=R['SOURCE'],controls_donor=R['DONOR'],
                schema='foundation-212-91692166-production-source-basis-v2')

if __name__=='__main__':
    assert __debug__ and sys.argv[1:]==['print-verified-basis']
    sys.stdout.buffer.write(R['encode'](rebind()))
