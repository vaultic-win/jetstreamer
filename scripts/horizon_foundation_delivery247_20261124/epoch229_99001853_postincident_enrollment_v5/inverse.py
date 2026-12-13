"""Reconstruct every candidate compiler body from the accepted V7 source alone."""
import ast
from hashlib import sha256
from pathlib import Path
import stat

if not __debug__:
    raise RuntimeError("assertions required")

PREVIOUS='cb3261f001a8a0c2b89a606f631b5bde53add1b8b6ccf9e70ea9428a886c723f'
sha=lambda v:sha256(v).hexdigest()


def read_previous(contract,role,P):
    assert sha(P['encode'](contract))==PREVIOUS
    row=contract['roles'][role]
    path=P['Q']['P']['kit'](role)/'build.py'
    assert row['kit']==str(path.parent)
    meta=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(meta.st_mode) and meta.st_nlink==1
    assert meta.st_uid==meta.st_gid==0 and meta.st_mode&0o7777==0o444 and 0<meta.st_size<4<<20
    body=path.read_bytes()
    assert path.lstat()==meta and sha(body)==row['member_hashes']['build.py']
    return body


def edit_plan(P,role,original,contract,row):
    assert sha(P['encode'](contract))==PREVIOUS
    old=contract['roles'][role]
    assert sha(original)==old['member_hashes']['build.py']
    assert row['required_tests'][:len(old['required_tests'])]==old['required_tests']
    assert row['unit']==P['unit'](role) and row['kit']==str(P['kit'](role))
    assert row['source_revision']!=old['source_revision']
    prior=old['source_manifest']
    spec=row['source_manifest']
    src='source_paths' if role=='collector' else 'sources'
    rev='revision' if role=='collector' else 'source_revision'
    assert prior[src].keys()<=spec[src].keys()
    assert len(prior[src])==6189
    old_tree=str(P['P']['TREE'])
    new_tree=str(P['TREE'])
    commands=[[v.replace(old_tree,new_tree) for v in cmd] for cmd in prior['commands']]
    assert [[v.replace(new_tree,old_tree) for v in cmd] for cmd in commands]==prior['commands']
    assert spec==dict(prior,commands=commands,**{src:spec[src],rev:row['source_revision']})
    assert len(commands)==(5 if role=='collector' else 3)
    assert len(spec['dependency_hashes'])==(56 if role=='collector' else 34)
    M=P['K']
    original_expected,=[line for line in original.decode().splitlines() if line.startswith('_expected=')]
    members={p:h for p,h in row['member_hashes'].items() if p.endswith('.py') and p not in ('build.py','admit.py')}
    previous={p:h for p,h in old['member_hashes'].items() if p.endswith('.py') and p not in ('build.py','admit.py')}
    assert ast.literal_eval(original_expected.split('=',1)[1])==previous
    # A sorted plan may serialize member keys in a different order. Compare
    # the mapping itself and preserve the actual emitted bootstrap line.
    selector=M['OLD']['collector_extra' if role=='collector' else 'additional']
    def tests(target):
        return selector([dict(name=n,ignored=ignored) for n,ignored in target['required_tests']])
    paths=(lambda manifest:repr(sorted(manifest))) if role=='collector' else M['coverage']
    edits=[
        (old['kit'],row['kit'],1),
        (old['unit'],row['unit'],1),
        (old_tree,new_tree,1),
        (old['source_revision'],row['source_revision'],1),
        ("_kit/'lifecycle256.py'","_kit/'current227.py'",1),
        (paths(prior[src]),paths(spec[src]),2 if role=='collector' else 1),
        (tests(old),tests(row),1),
        (M['OLD']['dep_line'](role,old['compiled_depfiles']),
         M['OLD']['dep_line'](role,row['compiled_depfiles']),1)]
    return edits,original_expected,members


def reconstruct(P,role,original,contract,row,expected_line=None):
    edits,old,helpers=edit_plan(P,role,original,contract,row)
    if expected_line is None:
        expected_line='_expected='+repr(helpers)
    assert expected_line.startswith('_expected=')
    assert ast.literal_eval(expected_line.split('=',1)[1])==helpers
    edits.append((old,expected_line,1))
    body=original.decode()
    for before,after,count in edits:
        assert before!=after and body.count(before)==count and after not in body
        body=body.replace(before,after)
    inverse=body
    for before,after,count in reversed(edits):
        assert inverse.count(after)==count
        inverse=inverse.replace(after,before)
    assert inverse.encode()==original
    ast.parse(body)
    return body.encode()


def verify(P,role,original,contract,row,generated):
    line,=[l for l in generated.decode().splitlines() if l.startswith('_expected=')]
    assert reconstruct(P,role,original,contract,row,line)==generated
    assert row['member_hashes']['build.py']==sha(generated)
    return dict(previous=sha(original),candidate=sha(generated),inverse_equal=True,
                commands=len(row['source_manifest']['commands']),
                dependencies=len(row['source_manifest']['dependency_hashes']),unit=row['unit'],kit=row['kit'])
