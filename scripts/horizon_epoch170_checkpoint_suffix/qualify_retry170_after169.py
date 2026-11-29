"""Qualify the P75/V106 retry packages against the closed 169 checkpoint and the current 162 owner."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import closed169_retry_peers as peers

PACKET=Path('/home/sol/.jetstreamer-private/epoch170-73794079-retry-20261129.gIuJbMkD')
FIXTURE=PACKET/'qualify_p75_v106.py'
CONTROL=PACKET/'control_retry170.py'
TIMER_BUNDLE=dict(path=str(PACKET/'CANDIDATE_P75_V106_POST169_TIMER.json'),
                  sha256='86fe19a0d78ca54d85d12d121c8d8ef3465b2852ff60c968f2de27c0657de78c')
OUTPUT=PACKET/'QUALIFIED_P75_V106_POST169.json'


def replace(source,before,after):
    if source.count(before)!=1:raise ValueError('different reviewed adapter: '+before[:95])
    return source.replace(before,after)


def instrument(fixture):
    path=FIXTURE if fixture else CONTROL
    expected=('fca627328224c8d1fa77d73cf550e5ba82de0cb0eae90987b237ba25133791ca' if fixture else
              '6174d5f8a0dab07f0d084dc96653d7691c2918002a2ef2ae89463eb99837b613')
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:raise ValueError('different original '+str(path))
    old_bundle = 'BUNDLE = dict(path=str(CONTROL/"ROOT_CANDIDATE_PACKAGES_P74_V105.json"),\n              sha256="153e868a8afe327a10c631b2411a50b96fd2d30044c97316aa59e05798363c0e")'
    text=replace(raw.decode(),old_bundle,'BUNDLE = '+repr(TIMER_BUNDLE))
    if fixture:
        begin=text.index('def peer_identity(');end=text.index('def book_workerless_fixture',begin)
        text=text[:begin]+"peer_identity = peers.peer_identity\n\n\n"+text[end:]
        text=replace(text,'peer169 = peer_identity(whole)','peer169 = peer_identity(whole)\n        need(peer169 == booking["peer169"], "native 162 or 169 ownership changed during qualification")')
        text=replace(text,'and ready["protected_private_assignments"][U169]["iid"] == I169','and peers.check_ready(ready,head,peer169)')
        text=replace(text,'horizon-170-retry-p75-v106-private-qualification-v1','horizon-170-retry-p75-v106-private-qualification-post169-v1')
    else:
        text=replace(text,'import retry_plan as plan',"""import retry_plan as plan
_original_screen = plan.screen
def checked_screen(whole,evidence,**kwargs):
    peers.peer_identity(whole)
    return _original_screen(whole,evidence,**kwargs)
plan.screen = checked_screen""")
        text=replace(text,'cut = proof["native_cutover"]','''cut = proof["native_cutover"]
    NEED(proof['schema']=='horizon-170-retry-p75-v106-private-qualification-post169-v1' and
         proof['epoch169']==proof['booking']['peer169'] and
         proof['epoch169']['terminal']==peers.closed169()['terminal'] and
         peers.check_ready(ready,ready['fleet'],proof['epoch169']), 'different qualified peer set')''')
        text=replace(text,'NEED(ready["fleet"] == fleet and ready["protected_private_assignments"][PEER]["iid"] == PEER_IID',
                     '''roster = runpy.run_path(str(P75/'capacity.py'))['complete_roster'](False,active143_for_retry=True)
    NEED(roster['fleet']==fleet and ready["fleet"] == fleet and peers.check_ready(ready,fleet,peers.peer_identity(roster))''')
        begin=text.index('def peer():');end=text.index('def clear_terminal',begin)
        text=text[:begin]+"def peer():\n    return peers.closed169()\n\n\n"+text[end:]
        text=text.replace('peer169=peer()["InvocationID"]','peer169=peer()["iid"],peer169_phase="terminal"')
        text=replace(text,'peer169=PEER_IID,phase="released"','peer169=peer()["iid"],peer169_phase="terminal",phase="released"')
    return compile(text,str(path),'exec'),path


def main():
    step=sys.argv[1]
    if step=='prepare':
        for f in (True,False):instrument(f)
        print(json.dumps(peers.closed169(),sort_keys=True))
        return
    if step=='fixture':
        output=Path(sys.argv[2]) if len(sys.argv)>2 else OUTPUT
        if output.parent!=PACKET:raise ValueError('qualification output must be in the reviewed packet')
        cmd=['systemd-run','--wait','--pipe','--collect','--service-type=exec','--unit=horizon-170-p75-v106-post169-private',
             '--property=MemoryMax=384M','--property=MemorySwapMax=0','--property=CPUQuota=100%',
             '--property=CPUQuotaPeriodSec=100ms','--property=TasksMax=96','--property=RuntimeMaxSec=240s','--',
             '/usr/bin/unshare','--mount','--propagation','private','/bin/bash','-euc',
             '/usr/bin/mount -t tmpfs -o size=96M,noswap,exec,nodev,nosuid,mode=1777 tmpfs /tmp\numask 022\nexec /usr/bin/python3 -IB "$1" fixture-worker "$2"',
             '--',str(Path(__file__).resolve()),str(output)]
        subprocess.run(cmd,check=True)
        return
    fixture=step=='fixture-worker'
    if not fixture and step not in ('check','issue','activate','start','arm','release','advance','progress'):
        raise ValueError('unknown action')
    code,path=instrument(fixture)
    sys.argv=[str(path),*sys.argv[2:]] if fixture else [str(path),*sys.argv[1:]]
    sys.path.insert(0,str(PACKET))
    exec(code,{'__name__':'__main__','__file__':str(path),'peers':peers})


if __name__=='__main__':
    main()
