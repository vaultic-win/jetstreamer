"""Render the prior verifier transition with the E266-specific binding changes.

No modules are imported from the runtime. The operator receives eight independent,
digest-checked files. Each edited statement must match its reviewed donor once.
"""
from pathlib import Path
import ast
import hashlib

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/'epoch212_91677935_delivery_transition'
ORIGINAL={
    'transition.py':'3288c35449cc63b8329c73351c1c612dabf837487f441be6ef952ef3f21fc849',
    'compatibility.py':'826ddac00a4deeab083007079926f03b499c04013fbbddb4db3b931546c9370b',
    'delivery_pair.py':'3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553',
    'pipeline_proof.py':'c7fea446059d54cc203653e242503aebbe777c7e3d077b47b507b698c0e08c8e',
    'prior.json':'f264915dcd1f4f45b648bce61fc8b7312be03d1e30d53175545d080b4ad3daa9',
    'legacy230.py':'3a966f761cf456eb343016c7c254d7804fab749970119a06e7f095d259dd92d6',
}
EXTENSION={
    'controls266.py':'0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723',
    'capacity266.py':'77987bcca721a6e2019354738bfecf834b9081712d181666f936eddfea9b94b4',
}
OLD='delivery256-v1002-dec12-v1'
NEW='controls266-v1004-dec12-v1'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def bound(directory,entries):
    output={}
    for name,digest in entries.items():
        p=directory/name
        assert p.is_file() and p.resolve(strict=True)==p
        raw=p.read_bytes()
        assert sha(raw)==digest,name
        output[name]=raw
    return output


def change(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def dependency(name,variable):
    return (f"assert hashlib.sha256((HERE/'{name}').read_bytes()).hexdigest()=='{EXTENSION[name]}'\n"
            f"{variable}=SimpleNamespace(**runpy.run_path(str(HERE/'{name}')))\n")


def compatibility(text):
    text=change(text,'REPO,V,git=',dependency('controls266.py','N')+'REPO,V,git=')
    text=change(text,OLD,NEW)
    text=change(text,'REV=Q.BUILD','REV=N.BUILD')
    text=change(text,"'--is-ancestor',Q.CURRENT,rev","'--is-ancestor',N.CURRENT,rev")
    text=change(text,"handoff_sha==Q.CHECK['sha256']","handoff_sha==N.ACCEPTED['native']['sha256']")
    text=change(text,'pair=Q.controls(revision)','pair=N.controls(Q,revision)')
    text=change(text,'sha(native.encode())==Q.OVERLAY','sha(native.encode())==N.CHANGED[Q.MODULE]')
    text=change(text,"assert verifier==git('show',BASE+':'+Q.HANDOFF)",
                "N.verify_handoff(git('show',BASE+':'+Q.HANDOFF),verifier)")
    return text


def transition(text,compatibility_sha):
    text=change(text,ORIGINAL['compatibility.py'],compatibility_sha)
    text=change(text,'SYSTEM=Path(',dependency('capacity266.py','CAPACITY')+'SYSTEM=Path(')
    text=change(text,'unused-verifier-to-'+OLD+'/operator','unused-verifier-to-'+NEW+'/operator')
    text=change(text,"SCHEMA='foundation-unused-verifier-to-"+OLD+"'",
                "SCHEMA='foundation-unused-verifier-to-"+NEW+"'")
    text=change(text,"'pipeline_proof.py','transition.py'):",
                "'pipeline_proof.py','transition.py','capacity266.py','controls266.py'):")
    text=change(text,'fitter_model=PIPELINE.prove(C)','fitter_model=CAPACITY.prove(C,PIPELINE)')
    text=change(text,"    return moves,evidence\n",
                """    for item in pair['retained_evidence']:
        if item not in evidence:evidence.append(item)
    # The E266 native acceptance itself is the qualification reference.
    unique=[]
    for item in evidence:
        if item not in unique:unique.append(item)
    assert unique[:4]==evidence[:4]
    return moves,unique
""")
    return text


def render():
    assert __debug__
    files=bound(PREVIOUS,ORIGINAL)|bound(HERE,EXTENSION)
    c='compatibility.py'
    t='transition.py'
    files[c]=compatibility(files[c].decode()).encode()
    files[t]=transition(files[t].decode(),sha(files[c])).encode()
    for name,raw in files.items():
        if name.endswith('.py'):
            ast.parse(raw,filename=name)
    return files


if __name__=='__main__':
    for name,data in sorted(render().items()):
        print(sha(data),name)
