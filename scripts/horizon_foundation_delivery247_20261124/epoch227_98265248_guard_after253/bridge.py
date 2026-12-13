"""Pin E212's published E264/E253 admission validators without changing their source."""
from pathlib import Path
import hashlib

REVISION='44a0dc8f173233a70d541d87add8e3d6cad8d608'
SOURCE=Path('scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_namespace')
ORIGINAL={
    'epoch227.py':'4202df05a2049bc96e96d1b5248f94b9ce0ce76f09edddf17ed09b8913e53818',
    'staged253.py':'7d07e5eb9a2a105aa18ed6dd74f42c1c72132a86e792b4c24702690a27fec690',
    'fit.py':'35ee257329e087bcf160bde6f31ccf048aa1558bc41ee6ea2dcdfaa0207e444d',
    'reconcile.py':'cdc384ad580b201f4497baca72fd9eef8161db6c499d0481f97419efcc0c09c3',
    'incident.py':'52e4e1295fa12274b39179bed3a5d4e67c0cf428b50bc0c36f9f6431175dd271',
    'qualified_release.py':'c18b6084efe1f9d3aba9cb0ba69b205ca58cd60b89f71c931e4a7fb6bb07a607',
    'source_proof.py':'63c95bcf2aa9078bad22f10736d9edb9716f52657b482849561b1e0271643fd3',
    'account_controller.py':'c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c',
}


def render(raw, cpus):
    assert __debug__ and {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}==ORIGINAL
    assert cpus in ({38,39},{38,39,40,41},{38,44})
    out=raw.copy()
    old=b'CPUS={20,21}'
    new=('CPUS={'+','.join(str(i) for i in sorted(cpus))+'}').encode()
    assert raw['reconcile.py'].count(old)==1
    out['reconcile.py']=out['reconcile.py'].replace(old,new)
    return out


def inputs(git,root,cpus):
    tip=git(root,'rev-parse','origin/account-updates').decode().strip()
    git(root,'merge-base','--is-ancestor',REVISION,tip)
    raw={}
    for name in ORIGINAL:
        rel=str(SOURCE/name)
        raw[name]=git(root,'show',REVISION+':'+rel)
        assert raw[name]==git(root,'show',tip+':'+rel)
    return render(raw,cpus)
