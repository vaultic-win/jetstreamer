"""Derive operator bytes from the exact installed v1004 operator source.

Only the configuration, source proof, prior custody and reporting bindings change.
The active checks and exchange procedure are retained from the reviewed donor.
"""
import ast
import hashlib
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/'epoch212_91677935_to_266'
COPY_SHA='639b8c5f4d2103c4d59057c5586bd3050f418a26eb39ef1f9b4dc0f26d3cface'
OLD='controls266-v1004-dec12-v1'
NEW='controls266-cpu-v1005-dec12-v1'
CUSTOM={
    'cpu266.py':'f9cf790ffa189ab74b94d7e4ea92ff37f67a254ee65852374b062335997b2d45',
    'history212.py':'3252d9d0c6db8ff0d71437a5319b75cb99d98ae3be4a12133ef8e79c87cd63cd',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def get(p,digest):
    assert p.resolve(strict=True)==p
    data=p.read_bytes()
    assert sha(data)==digest,p
    return data


def once(s,before,after):
    assert s.count(before)==1,before
    return s.replace(before,after)


def replace_body(text,first,last,body):
    start=text.index('def '+first+'(')
    end=text.index('def '+last+'(',start)
    return text[:start]+body.strip()+'\n\n\n'+text[end:]


def load(name,variable):
    return (f"assert hashlib.sha256((HERE/'{name}').read_bytes()).hexdigest()=='{CUSTOM[name]}'\n"
            f"{variable}=SimpleNamespace(**runpy.run_path(str(HERE/'{name}')))\n")


def compatibility(text):
    text=once(text,OLD,NEW)
    text=once(text,'REPO,V,git=',load('cpu266.py','CPU')+load('history212.py','H')+'REPO,V,git=')
    text=once(text,'REV=N.BUILD','REV=CPU.BUILD')
    text=once(text,"'--is-ancestor',N.CURRENT,rev","'--is-ancestor',CPU.BASE,rev")
    text=once(text,'return json.loads(content)',
              "assert json.loads(content)==H.C.prior(epoch)\n    return H.prior(epoch)")
    text=replace_body(text,'accepted_pair','routes',"""
def accepted_pair(refs,*,historical=None):
    revision=tip() if historical is None else historical
    assert re.fullmatch('[a-f0-9]{40}',revision)
    pair=CPU.controls(Q,N,revision,refs)
    if historical is None:assert tip()==revision
    return pair
""")
    text=once(text,'sha(native.encode())==N.CHANGED[Q.MODULE]','sha(native.encode())==CPU.CHANGED[Q.MODULE]')
    text=replace_body(text,'current_lane','candidate',"""
def current_lane(epoch,pair,location=None):
    model,state,runtime,*_=paths(epoch)
    preserved(model)
    old=H.reproduce(HERE_POLICY,location or state)
    assert old['scope']['verification_roster']==N.ACCEPTED['native']
    assert old['release']['verification_roster_release']==N.NATIVE
    assert old['release']['native_builds']['collector']==Q.ACCEPTED['collector']==pair['controls']['collector']
    assert old['watcher']['artifact']==pair['artifacts']['collector']
    assert old['scope']['reader']==pair['reader']
    actor=old['scope']['actor']
    for role in 'native','fleet':
        receipt=bound(pair['controls'][role])
        assert receipt['source_revision']==REV and receipt['artifact']==pair['artifacts'][role]
        assert receipt['source_hashes'][old['scope']['actor_source']]==actor['sha256']
    for revision in (BASE,N.BUILD,REV,pair['checked_source']):
        assert sha(git('show',revision+':'+old['scope']['actor_source']))==actor['sha256']
        for name in ('launch.py','prepare_verification.py','account_controller.py'):
            assert sha(git('show',revision+':'+Q.STANDALONE+name))==ref(runtime/name)['sha256']
    N.verify_handoff(git('show',BASE+':'+Q.HANDOFF),git('show',REV+':'+Q.HANDOFF))
    extent(old['claim'],old['profile'],old['watcher'])
    return old|dict(routes=routes(pair))
""")
    text=once(text,'producer_release=prev)',"producer_release=old['installed']['producer_release'])")
    text=once(text,"install['producer_release']==previous",
              "install['producer_release']==old['installed']['producer_release']==old['release']['verification_donor_predecessor']")
    return text+"\n\nHERE_POLICY=SimpleNamespace(paths=paths,prior=prior)\n"


def transition(text,previous_sha,new_sha):
    text=once(text,previous_sha,new_sha)
    text=once(text,'unused-verifier-to-'+OLD+'/operator','unused-verifier-to-'+NEW+'/operator')
    text=once(text,"SCHEMA='foundation-unused-verifier-to-"+OLD+"'",
              "SCHEMA='foundation-unused-verifier-to-"+NEW+"'")
    text=once(text,"L=SimpleNamespace(**runpy.run_path(str(HERE/'legacy230.py')))",
              "L=C.H\nassert L.PINS['legacy230.py']==LEGACY_SHA")
    text=once(text,"'capacity266.py','controls266.py'):",
              "'capacity266.py','controls266.py','cpu266.py','history212.py'):")
    text=once(text,"pair=C.accepted_pair(d['pair']['handoff']['sha256'])",
              "pair=C.accepted_pair(C.CPU.bindings(d['pair']))")
    text=once(text,"C.accepted_pair(pair['handoff']['sha256'],historical=pair['checked_source'])",
              "C.accepted_pair(C.CPU.bindings(pair),historical=pair['checked_source'])")
    text=once(text,'    inventory(original,d[\'original\'])',
              "    L.custody(C,original)\n    inventory(original,d['original'])")
    text=replace_body(text,'report','main',"""
def report(installed):
    moves,rows=mapping(212,installed)
    return L.report(C,moves,rows)
""")
    text=once(text,"    args=parser.parse_args()",'''    parser.add_argument('--fleet-sha')
    parser.add_argument('--release-sha')
    args=parser.parse_args()''')
    text=once(text,'result=prepare(args.epoch,operator(),args.sha256)',
              '''refs=C.CPU.arguments(args.sha256,args.fleet_sha or '',args.release_sha or '')
        result=prepare(args.epoch,operator(),refs)''')
    text=once(text,"        if args.action=='install':",
              "        assert args.fleet_sha is args.release_sha is None\n        if args.action=='install':")
    return text


def render():
    assert __debug__
    helper=PRIOR/'copy_operator.py'
    get(helper,COPY_SHA)
    files=runpy.run_path(str(helper))['checked_files']()
    files.update({name:get(HERE/name,digest) for name,digest in CUSTOM.items()})
    original=sha(files['compatibility.py'])
    files['compatibility.py']=compatibility(files['compatibility.py'].decode()).encode()
    files['transition.py']=transition(files['transition.py'].decode(),original,sha(files['compatibility.py'])).encode()
    for name,raw in files.items():
        if name.endswith('.py'):
            ast.parse(raw,filename=name)
    return files


if __name__=='__main__':
    for name,raw in sorted(render().items()):
        print(sha(raw),name)
