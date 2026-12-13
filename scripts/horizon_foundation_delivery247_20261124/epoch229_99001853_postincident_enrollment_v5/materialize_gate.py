"""Embed the four exact gate modules and the actual sealed contract reference."""
from pathlib import Path
import ast
import runpy
HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'joint_qualification.py'))


def render(reference,contract):
    Q['exact'](reference,Q['BASE']/'contract.json')
    assert Q['sha'](Q['encode'](contract))==reference['sha256']
    assert contract['schema']==Q['KIT_SCHEMA'] and contract['preflight']==Q['PREFLIGHT']
    assert contract['production_actor_qualification']==Q['ACTOR']
    for k in ('parent229','preflight229','profile229'):
        assert contract[k]==Q[k.upper()]
    for k in ('base','private','restored'):Q['D']['hex_id'](contract[k],40)
    assert contract['production_admitted'] is contract['publication_authorized'] is False
    P=Q['P']
    modules={name:Path(item['__file__']).read_text() for name,item in (
        ('prior_gate.py',P['D']),('delivery256_gate.py',P['E']),('qualification227.py',P),('joint_qualification.py',Q))}
    hashes={k:Q['sha'](v.encode()) for k,v in modules.items()}
    for code in modules.values():ast.parse(code)
    src='"""Bound E231 and E229 production control chain. Import performs no operations."""\n'
    src+='from pathlib import Path\nfrom hashlib import sha256\n'
    for k,v in (('EXPECTED_CONTRACT',reference),('PRIVATE',contract['private']),('RESTORED',contract['restored']),
                ('MODULES',modules),('HASHES',hashes)):
        src+=k+'='+repr(v)+'\n'
    src+='''
def load(name,**shared):
    data=MODULES[name]
    assert sha256(data.encode()).hexdigest()==HASHES[name]
    namespace=dict(__file__=str(Path(__file__).with_name(name)),__name__='sealed_'+name.replace('.','_'),**shared)
    exec(compile(data,namespace['__file__'],'exec'),namespace)
    return namespace

P=load('qualification227.py',D=load('prior_gate.py'),E=load('delivery256_gate.py'))
Q=load('joint_qualification.py',P=P)
SCHEMA=Q['SCHEMA']
ROLES=Q['ROLES']
BASE=Q['ENTRY']
exact=Q['exact']


def validate_controls(bindings,read,git,tip):
    result=Q['validate_controls'](bindings,read,git,tip,EXPECTED_CONTRACT)
    assert result['contract']['private']==PRIVATE and result['contract']['restored']==RESTORED
    return result


def qualified(reference,read,git,tip):
    doc=read(exact(reference,BASE/'qualified-controls.json'))
    x=doc['scope_bindings']
    assert doc==dict(schema=SCHEMA,private=PRIVATE,restored=RESTORED,scope_bindings=x,
                     admission_issued=False,publication_authorized=False)
    return validate_controls(x,read,git,tip)
'''
    ast.parse(src)
    return src.encode()
