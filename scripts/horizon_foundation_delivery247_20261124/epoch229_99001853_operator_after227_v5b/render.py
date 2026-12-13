"""Inert exact-source renderer. Returns bytes only; does not seal or run any operator."""
from pathlib import Path
import ast
import hashlib
import json

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE.with_name('epoch229_99001853_postincident_enrollment_v5')
OPERATOR=Path('/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b')
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5b')
QUALIFIED=AUDIT.with_name(AUDIT.name.removesuffix('b'))/'qualified-controls.json'
NATIVE='horizon229-99001853-joint-controls-after227-dec13-v5b-native'
PINS={'launch.py':'0013c25c4da017e99bb9d1bd2849b0df0f3ea4e461d4b1f214c22d177b6b386f',
      'placement.py':'f42406274504e289ad93e0ff89a0e32f3723ac35dd3eb8f4ebb1fc7ce1fdadb0',
      'strict_prefix.py':'d78ac69c1a6f9cb6d7fd3fd874b56c94ecc018a4e9186af2313e381676c3072f',
      'prepare_verification.py':'7187adcc94c99cded2a7d75571758993e3f7acfacdc4e9ac032f9f84261c6e10'}
STARTUP=[
    ('Path(__file__)==STATE/"launch.py"','Path(__file__)==OPERATOR/"startup.py"'),
    ('peer=runpy.run_path(str(STATE/"placement.py"))','peer=runpy.run_path(str(OPERATOR/"placement.py"))'),
    ('release=json.loads(exact_file(STATE/"release.json",release_ref,0o400))',
     'release=json.loads(exact_file(STATE/"release.json",release_ref,0o400))\n    operator_release(release)'),
]
STRICT=[('release=read(r);section=release[\'retained229_99001853_v5\']',
         'release=read(r);operator_release(release);section=release[\'retained229_99001853_v5\']')]
PLACEMENT=[("CURRENT=BASE/'horizon229-99001853-joint-controls-after227-dec13-v5-native'", "CURRENT=BASE/'"+NATIVE+"'")]
PREPARE=[
    ('assert X["QUALIFIED"]==QUALIFIED and V["ACTOR_SOURCE"]==Q["NAME229"]', 'assert X["QUALIFIED"]==QUALIFIED==Q["ENTRY"]/"qualified-controls.json" and V["ACTOR_SOURCE"]==Q["NAME229"]'),
    ('HERE=Path(__file__).resolve().parent','OPERATOR_SOURCE=Path(__file__).resolve().parent\nHERE=OPERATOR_SOURCE.with_name("epoch229_99001853_postincident_enrollment_v5")\nREPLACEMENT_AUDIT=Path('+repr(str(AUDIT))+')'),
    ('X=runpy.run_path(str(HERE/"placement.py"))','X=runpy.run_path(str(OPERATOR_SOURCE/"placement.py"))'),
    ('QUALIFIED=Q["ENTRY"]/"qualified-controls.json"','QUALIFIED=Path('+repr(str(QUALIFIED))+')'),
    ('ref(Q["BASE"]/"contract.json",Q["encode"](contract))','ref(REPLACEMENT_AUDIT/"contract.json",Q["encode"](contract))'),
    ('ref(Q["BASE"]/"source-policy.json",policy)','ref(REPLACEMENT_AUDIT/"source-policy.json",policy)'),
    ('    D["checked_revision"](revision)','    D["checked_revision"](revision)\n    for member in ("prepare_verification.py","render.py","binding.py","startup.py","strict_prefix.py","placement.py","scope.json"):\n        get(OPERATOR_SOURCE/member)\n    selected_operator=operator_proof()\n    for member,reference in selected_operator["members"].items():\n        assert SHA(get(OPERATOR_SOURCE/member))==reference["sha256"]'),
    ('def material(revision,qualified,scope,gate_result,files,members,runtime_seal,reader,policy):',
     'def material(revision,qualified,scope,gate_result,files,members,runtime_seal,reader,policy,selected_operator):'),
    ('    payload=encoded(released)', '    released["startup_operator"]=operator_authority(selected_operator,revision)\n    payload=encoded(released)'),
    ('    record=dict(schema=PREPARED,revision=revision,private=private,qualified=qualified,release=release,',
     '    record=dict(schema=PREPARED,revision=revision,private=private,qualified=qualified,release=release,startup_operator=released["startup_operator"],'),
    ('material(revision,qualified,x,proof,files,members,runtime,reader,policy)',
     'material(revision,qualified,x,proof,files,members,runtime,reader,policy,selected_operator)'),
    ('        cli.add_argument("--stage",type=Path,required=True)',
     '        cli.add_argument("--stage",type=Path,required=True)\n        cli.add_argument("--operator-seal-sha",required=True)'),
    ('    args=parser.parse_args()', '    args=parser.parse_args()\n    global _OPERATOR_SEAL_SHA\n    _OPERATOR_SEAL_SHA=args.operator_seal_sha'),

]
HELPER="""
# This additive entrypoint retains the original issuer and all startup/strict logic.
# The original runtime seal stays intact. Only the selected placement kit changes.
OPERATOR=Path('/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b')
_OPERATOR_BINDING=None
_OPERATOR_PROOF=None

def operator_release(release):
    assert _OPERATOR_BINDING is not None and _OPERATOR_PROOF is not None
    return _OPERATOR_BINDING['validate_release'](release,_OPERATOR_PROOF)

def operator_main():
    import sys
    global _OPERATOR_BINDING,_OPERATOR_PROOF
    assert __debug__ and os.geteuid()==0 and sys.flags.isolated and sys.dont_write_bytecode
    assert len(sys.argv)==4
    _OPERATOR_BINDING=runpy.run_path(str(OPERATOR/'binding.py'))
    _OPERATOR_PROOF=_OPERATOR_BINDING['check'](sys.argv[3],Path(__file__))
    sys.argv=sys.argv[:3]
    main()

if __name__=='__main__':operator_main()
"""

PREPARER_HELPER="""
_OPERATOR_SEAL_SHA=None
_OPERATOR_PATH=Path('/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b')

def operator_proof():
    assert _OPERATOR_SEAL_SHA is not None
    binding=runpy.run_path(str(_OPERATOR_PATH/'binding.py'))
    return binding['check'](_OPERATOR_SEAL_SHA,_OPERATOR_PATH/'startup.py')

def operator_authority(proof,revision):
    binding=runpy.run_path(str(_OPERATOR_PATH/'binding.py'))
    assert binding['check'](_OPERATOR_SEAL_SHA,_OPERATOR_PATH/'startup.py')==proof
    return binding['authority'](proof,revision)


if __name__=="__main__":main()
"""


def change(text,pairs):
    for before,after in pairs:
        assert text.count(before)==1 and before!=after, before
        text=text.replace(before,after)
    return text


def render(originals):
    assert set(originals)==set(PINS)
    for name,raw in originals.items():
        assert hashlib.sha256(raw).hexdigest()==PINS[name],name
        ast.parse(raw)
    start=change(originals['launch.py'].decode(),STARTUP)
    start=change(start,[('if __name__=="__main__":\n    main()\n',HELPER)])
    strict=change(originals['strict_prefix.py'].decode(),STRICT)
    strict=change(strict,[("if __name__=='__main__':main()\n",HELPER)])
    placement=change(originals['placement.py'].decode(),PLACEMENT)
    prep=change(originals['prepare_verification.py'].decode(),PREPARE)
    prep=change(prep,[('if __name__=="__main__":main()\n',PREPARER_HELPER)])
    values={'startup.py':start.encode(),'strict_prefix.py':strict.encode(),
            'placement.py':placement.encode(),'prepare_verification.py':prep.encode()}
    for raw in values.values():ast.parse(raw)
    inverse=change(start,[(HELPER,'if __name__=="__main__":\n    main()\n')])
    inverse=change(inverse,[(b,a) for a,b in reversed(STARTUP)])
    assert inverse.encode()==originals['launch.py']
    inverse=change(strict,[(HELPER,"if __name__=='__main__':main()\n")])
    inverse=change(inverse,[(b,a) for a,b in reversed(STRICT)])
    assert inverse.encode()==originals['strict_prefix.py']
    assert change(placement,[(b,a) for a,b in reversed(PLACEMENT)]).encode()==originals['placement.py']
    inverse=change(prep,[(PREPARER_HELPER,'if __name__=="__main__":main()\n')])
    assert change(inverse,[(b,a) for a,b in reversed(PREPARE)]).encode()==originals['prepare_verification.py']
    return values


def plan(source_root,values):
    root=Path(source_root)
    assert root.is_absolute() and '..' not in root.parts
    assert set(values)=={'startup.py','strict_prefix.py','placement.py','binding.py','scope.json'}
    return dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(OPERATOR),
                members=[dict(name=n,source=str(root/n),sha256=hashlib.sha256(raw).hexdigest(),mode=0o444)
                         for n,raw in sorted(values.items())])
