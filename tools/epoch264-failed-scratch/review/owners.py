"""Print independent input material from an already recorded admission and its bound census."""
import argparse
import json
import runpy
from pathlib import Path

C=runpy.run_path(str(Path(__file__).resolve().parent.parent/'qualification/common.py'))

def identities(census,fit):
    owners={unit:row['systemd']['InvocationID'] for unit,row in census['owners'].items()}
    for unit,row in fit['auxiliary'].items():
        assert owners.get(unit,row['InvocationID'])==row['InvocationID']
        owners[unit]=row['InvocationID']
    projected=fit.get('registered_controller_227')
    if projected:
        owners['qa-227-checkpoint-98257605-retained-controller-v1.service']=projected['owner']['InvocationID']
    return owners

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('admission');ap.add_argument('sha256')
    args=ap.parse_args()
    ref=dict(path=args.admission,sha256=args.sha256)
    admission=C['bound'](ref);census=C['bound'](admission['census'])
    print(json.dumps(dict(owner_invocations=identities(census,admission['fit']),source_admission=ref,source_census=admission['census']),sort_keys=True))
