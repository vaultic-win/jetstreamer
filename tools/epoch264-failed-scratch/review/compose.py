"""Compose dry-proof inputs using an explicitly reviewed inventory and selected real classifier receipts."""
import argparse
import json
import os
import runpy
from pathlib import Path

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE.parent/'qualification/common.py'))
I=runpy.run_path(str(HERE/'inputs.py'))

def row(pair):
    return dict(zip(('path','sha256'),pair,strict=True))

def small(ref):
    p=Path(ref['path'])
    assert p.suffix=='.json' and p.stat().st_size<=4<<20
    return C['bound'](ref)

def compose(a):
    assert __debug__ and os.geteuid()==0
    build=row(a.build)
    b,_=I['original'](C,build)
    review=row(a.independent_staging)
    r=C['bound'](review)
    summary=I['classification_summary'](C)
    selected=[]
    for path,sha in a.classification:
        ref=row((path,sha));c=C['bound'](ref)
        slot=c['classification']['scope']
        assert slot in [f'accounts-state/{i}' for i in range(4)]
        i=int(slot.split('/')[1])
        assert ref==summary['scopes'][str(i)]['accepted']
        assert c['phase']==f'classify-{i}' and Path(path)==I['BASE']/'control'/c['phase']/'accepted.json'
        assert c['artifact']==b['artifact'] and c['manifest']==b['manifest'] and b['boot_id']==c['boot_id']
        selected.append(dict(shard=i,acceptance=ref))
    selected.sort(key=lambda v:v['shard'])
    assert [i['shard'] for i in selected]==sorted({i['shard'] for i in selected})==r['selected_shards']
    assert r['reviewed_classifications']==selected and r['boot_id']==b['boot_id']
    assert r['schema']=='foundation-264-original-independent-staging-review-v2'
    assert set(r['inventory'])==set(I['CATEGORIES']) and r['publication_authorized'] is r['retirement_authorized'] is False
    for category in I['CATEGORIES']:
        observations=r['inventory'][category]
        assert observations['conclusion']=='no-selected-shard-consumer' and observations['unresolved']==[]
        sources=observations['sources']
        assert isinstance(observations['entries'],list) and sources
        for entry in observations['entries']:
            assert entry['identity'] and entry['basis']
            assert entry['relationship'] in ['disjoint-current-owner','historical-readonly-metadata','inactive-no-trigger','no-candidate-reference']
            assert type(entry['source_index']) is int and 0<=entry['source_index']<len(sources)
        for sr in sources:small(sr)
    assert a.output.is_absolute() and a.output.parent.resolve(strict=True)==a.output.parent
    result=dict(schema='foundation-264-original-review-inputs-v1',classifier_build=build,classifications=selected,independent_staging=review)
    return C['write'](a.output,result)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',required=True,nargs=2)
    ap.add_argument('--classification',required=True,nargs=2,action='append')
    ap.add_argument('--independent-staging',required=True,nargs=2)
    ap.add_argument('--output',required=True,type=Path)
    print(json.dumps(compose(ap.parse_args())))
