"""Print exact parent-owned check/launch/collect vectors; never execute them."""
from pathlib import Path
import argparse,json,re,runpy
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/'submit.py'))
HANDOFF='0fc9f0ca4fc7d500f276950d5133053977de9733ea632a3fa820588de984e040'
def digest(value):
 if not re.fullmatch('[0-9a-f]{64}',value) or value=='0'*64:raise ValueError('expected actual SHA256')
 return value
def vectors(release,fleet,launch=None):
 release=digest(release);fleet=digest(fleet)
 check=['/usr/bin/sudo','-n','--preserve-env=SSH_AUTH_SOCK','--',str(S['ACTOR']),
  '--delivery253-staged-check',str(S['RELEASE']),release,str(S['FLEET']),fleet,S['PREPARATION']]
 result=dict(schema='foundation-253-staged-operator-vectors-v2',
  check=check,
  launch=['/usr/bin/python3','-IB',str(HERE/'submit.py'),'launch',release,fleet,HANDOFF],
  direct_credential_pipe_argv=S['command']('launch',release,fleet,HANDOFF),
  collect=None if launch is None else ['/usr/bin/sudo','-n','--',str(S['ACTOR']),
   '--delivery253-staged-collect',digest(launch)],
  required_before_launch=['publish restored descendant','qualify native and fleet pair and registry',
   'native check succeeds','coordinator admits fresh complete roster','trusted operator supplies private stdin credentials'],
  executed=False,qualified=False,publication_authorized=False)
 return result
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--release-sha',required=True);parser.add_argument('--fleet-sha',required=True)
 parser.add_argument('--launch-sha');a=parser.parse_args()
 print(json.dumps(vectors(a.release_sha,a.fleet_sha,a.launch_sha),sort_keys=True,indent=2))
