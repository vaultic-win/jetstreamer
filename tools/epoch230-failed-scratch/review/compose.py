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
    selected=[]
    for path,sha in a.classification:
        ref=row((path,sha));c=C['bound'](ref)
        slot=c['classification']['scope']
        assert slot in [f'accounts-state/{i}' for i in range(4)]
        i=int(slot.split('/')[1])
        assert c['phase']==f'classify-{i}' and Path(path)==I['BASE']/'control'/c['phase']/'accepted.json'
        assert c['artifact']==b['artifact'] and c['manifest']==b['manifest'] and b['boot_id']==c['boot_id']
        selected.append(dict(shard=i,acceptance=ref))
    selected.sort(key=lambda v:v['shard'])
    assert [i['shard'] for i in selected]==sorted({i['shard'] for i in selected})==r['selected_shards']
    assert r['reviewed_classifications']==selected and r['boot_id']==b['boot_id']
    assert r['schema']=='foundation-230-original-independent-staging-review-v1'
    assert set(r['inventory'])==set(I['CATEGORIES']) and r['publication_authorized'] is r['retirement_authorized'] is False
    for category in I['CATEGORIES']:
        observations=r['inventory'][category]
        assert observations['conclusion']=='no-selected-shard-consumer' and observations['unresolved']==[]
        assert observations['records'],category
        for ref in observations['records']:
            evidence=small(ref)
            assert evidence['category']==category and evidence['current_report']==r['current_report'] and evidence['boot_id']==r['boot_id']
            assert isinstance(evidence['entries'],list) and evidence['unresolved']==[] and evidence['sources']
            for sr in evidence['sources']:
                small(sr)
    assert a.output.is_absolute() and a.output.parent.resolve(strict=True)==a.output.parent
    result=dict(schema='foundation-230-original-review-inputs-v1',classifier_build=build,classifications=selected,independent_staging=review)
    return C['write'](a.output,result)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',required=True,nargs=2)
    ap.add_argument('--classification',required=True,nargs=2,action='append')
    ap.add_argument('--independent-staging',required=True,nargs=2)
    ap.add_argument('--output',required=True,type=Path)
    print(json.dumps(compose(ap.parse_args())))
