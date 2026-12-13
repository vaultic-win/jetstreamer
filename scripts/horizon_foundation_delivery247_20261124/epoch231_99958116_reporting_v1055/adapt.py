"""Statically adapt the authenticated V1055 sources without importing a role."""
import ast
import hashlib
import json
from pathlib import Path
import re
import runpy

if not __debug__:
    raise RuntimeError('assertions required')
HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name('epoch231_99958116_after227_dec13')
GEN = runpy.run_path(str(PRIOR / 'adapt_joint.py'))
CHECK = runpy.run_path(str(PRIOR / 'inspect_joint_sources.py'))
V1055 = '2857a5d50732e0bbaa51c96508fcc31baf42df176c5b06fcd0cfb1ad833f1e63'
DONOR = '-joint227v7c.py'
V7 = '-joint227v7d.py'
JOINT = '-joint231229b.py'
ANCHOR = """assert set(locations)<={212,264,266} and set(closed_locations)==set(all_locations)-set(locations)
assert set(locations)=={r['epoch'] for r in fleet['active'] if r['epoch'] in (212,264,266)}"""
sha, once = GEN['sha'], GEN['once']


def key(roles, prefix):
    name, = (n for n in roles if n.startswith(prefix))
    return name


def membership(text, joint):
    source = (HERE / 'membership.py').read_text()
    call = ('checked_replays_after227(cut_controls,locations,closed_locations,all_locations,'
            'claims,owners,fleet,ref,_r266.after227v7')
    call += ',_r266.joint_after227)' if joint else ')'
    if ANCHOR in text:
        return once(text, ANCHOR, source + '\n' + call)
    old = call.removesuffix(',_r266.joint_after227)') + ')'
    assert joint and text.count(source + '\n' + old) == 1
    return once(text, old, call)


def rebind(roles, changes, suffix, destination):
    """Change basenames and then regenerate hashes in dependency order."""
    assert suffix != destination and re.fullmatch(r'-[a-z0-9_-]+[.]py', suffix)
    assert changes.keys() <= roles.keys() and len(roles) == 11
    assert all(n == Path(n).name and n.endswith(suffix) for n in roles)
    names = {n: n.removesuffix(suffix) + destination for n in roles}
    assert len(set(names.values())) == len(roles)
    old = {n: sha(s) for n, s in roles.items()}
    assert len(set(old.values())) == len(old)
    complete, stack = {}, set()

    def emit(k):
        if k in complete:
            return complete[k]
        assert k not in stack
        stack.add(k)
        source = changes.get(k, roles[k])
        for n, target in names.items():
            source = source.replace(n, target)
        for n, digest in old.items():
            if digest in source:
                source = source.replace(digest, sha(emit(n)))
        ast.parse(source, names[k])
        stack.remove(k)
        complete[k] = source
        return source
    return {names[n]: emit(n) for n in roles}


def adapt(roles, pins, *, joint=True, expected=V1055, suffix=DONOR):
    assert type(joint) is bool and CHECK['manifest'](roles) == expected
    assert {n: sha(s) for n, s in roles.items()} == pins
    if joint:
        base = GEN['adapt_rolled'](roles, pins, expected, suffix)
        CHECK['validate'](roles, base, expected, suffix)
        original = '-joint231229a.py'
    else:
        base, original = roles, suffix
    publisher = key(base, 'publish-scheduled-v')
    core = key(base, 'reporting-v')
    main = checked_v7(base[core])
    if joint:
        main = adapt_package_evidence(main)
    changed = {publisher: membership(base[publisher], joint), core: main}
    return rebind(base, changed, original, JOINT if joint else V7)


def inspect(roles, transformed, *, joint=True, expected=V1055, suffix=DONOR):
    """Check each dependency, live membership check and historical path independently."""
    assert CHECK['manifest'](roles) == expected and len(roles) == len(transformed) == 11
    packet = JOINT if joint else V7
    names = {k: k.removesuffix(suffix) + packet for k in roles}
    assert set(names.values()) == set(transformed)
    edges = 0
    for old, new in names.items():
        text = transformed[new]
        ast.parse(text, new)
        for original, replacement in names.items():
            assert original not in text and text.count(replacement) == roles[old].count(original)
            prev, current = sha(roles[original]), sha(transformed[replacement])
            assert text.count(current) == roles[old].count(prev)
            if current != prev:
                assert prev not in text
            edges += text.count(current)
        for marker in ('recovery256.dashboard(', 'recovery256.fleet_row(', 'recovery256.prior_staged(',
                       'recovery256.fresh(', 'recovery256.forecast(', 'recovery256.delivery_controls(',
                       'recovery256.gate(', '_upload253.', 'deletion_receipt', '_e253.recheck('):
            assert [s for s in text.splitlines() if marker in s] == [s for s in roles[old].splitlines() if marker in s]
    text = transformed[key(transformed, 'publish-scheduled-v')]
    assert ANCHOR not in text
    assert (HERE / 'membership.py').read_text() in text
    assert text.index('_r266.incident_fleet(') < text.index('checked_replays_after227(cut_controls,') < text.index('for epoch in sorted(locations):')
    assert ('owners,fleet,ref,_r266.after227v7,_r266.joint_after227)' in text) == joint
    assert text.count('checked_replays_after227(cut_controls,') == 1
    engine = transformed[key(transformed, 'reporting-v')]
    assert checked_v7(engine) == engine
    owner = literal(engine, '_after227_source')
    assert owner.count('checked_source_files=assets') == 1
    assert owner.count('once(refs,[sr])') == 1
    assert owner.count((HERE/'operator_evidence.py').read_text()) == 1
    ast.parse(owner)
    if joint:
        core = transformed[key(transformed, 'reporting-v')]
        embedded, = (i for i in ast.parse(core).body if isinstance(i, ast.Assign) and
                    any(getattr(t, 'id', None) == '_after227_inputs' for t in i.targets))
        modules = ast.literal_eval(embedded.value)
        assert len(modules) == 10
        assert modules['report'][1].count((HERE/'evidence.py').read_text()) == 1
        assert modules['report'][1].count('split_checked_sources(') == 3
        for name, (digest, content) in modules.items():
            assert sha(content) == digest
            ast.parse(content, name)
        assert text.index('current_rows(cut_controls,measurements)') < text.index('_r266.measurements231(')
        assert text.index('_r266.after227v7.measurements(') < text.index('restore_rows(cut_controls,measurements')
        assert text.index('restore_rows(cut_controls,measurements') < text.index('_r266.incident_projection(')
    return dict(manifest=CHECK['manifest'](transformed), roles=len(roles), digest_edges=edges,
                hashes={n: sha(text) for n, text in transformed.items()}, joint=joint)


def v7_review(reporter):
    """Keep every source reference authenticated outside Rust's JSON-only gate."""
    metadata = PRIOR.with_name('epoch227_98265248_reporting_v7') / 'report.py'
    original = metadata.read_text()
    assert sha(original) == 'bc5e1e8ea0e8f07b513d0d1fe62bde141599ef8020bf3093c537a51bdb380a89'
    body = once(original, ' claim=None', ' assets=[]\n claim=None')
    body = once(body, "  assert claim['schema']=='foundation-epoch227-checkpoint-98265248-launch-v7'",
                """  assert claim['schema']=='foundation-epoch227-checkpoint-98265248-launch-v7'
  assets.extend(controller_evidence(claim,p['plan'],read,ref))
  once(refs,[CONTROLLER_SEAL])""")
    body = once(body, "   once(refs,[sr,scope['actor']])",
                """   assert scope['actor']['sha256']==V7_WORKER
   once(assets,[scope['actor']])
   once(refs,[sr])""")
    body = once(body, " for r in refs:assert ref(r['path'])==r",
                """ assert all(Path(r['path']).suffix=='.json' for r in refs)
 for r in refs+assets:assert ref(r['path'])==r""")
    body = once(body, 'shared=refs,tip=tip,', 'shared=refs,checked_source_files=assets,tip=tip,')
    body += '\n' + (HERE/'operator_evidence.py').read_text()
    ast.parse(body)
    reporter = once(reporter, '_after227_source='+repr(original), '_after227_source='+repr(body))
    return once(reporter, sha(original), sha(body))


def literal(reporter, field):
    node, = (i for i in ast.parse(reporter).body if isinstance(i, ast.Assign) and
             any(getattr(t, 'id', None) == field for t in i.targets))
    return ast.literal_eval(node.value)


def adapt_package_evidence(reporter):
    modules = literal(reporter, '_after227_inputs')
    digest, text = modules['report']
    assert digest == sha(text) and text == (PRIOR/'report_joint.py').read_text()
    revised = once(text,
        """    for item in shared+[r for row in claims.values() for r in row['evidence']]:
        assert ref(item['path'])==item""",
        """    shared,package_files=split_checked_sources(shared,package_sources(BRIDGE),ref)
    for e,entry in claims.items():
        only={PEERS[e]['VERIFY']/'verify-private.py'}
        entry['evidence'],entry['checked_source_files']=split_checked_sources(entry['evidence'],only,ref)""")
    revised = once(revised, 'release=x[\'roster_release\'],shared=shared,claims=claims,',
                   'release=x[\'roster_release\'],shared=shared,checked_source_files=package_files,claims=claims,')
    revised = once(revised, '    for e in (212,227,264,266):\n        row=rows[e]',
                   """    for e in (212,227,229,231,264,266):
        if str(e) in checked['claims']:continue
        row=rows[e]""")
    revised += '\n' + (HERE/'evidence.py').read_text()
    ast.parse(revised)
    replacement = dict(modules, report=(sha(revised), revised))
    return once(reporter, '_after227_inputs='+repr(modules), '_after227_inputs='+repr(replacement))


def checked_v7(reporter):
    """Also accept a generation already rolled from the E227-only transform."""
    embedded = literal(reporter, '_after227_source')
    old = (PRIOR.with_name('epoch227_98265248_reporting_v7')/'report.py').read_text()
    if sha(embedded) == SPLIT_227:
        assert reporter.count(SPLIT_227) == 1
        return reporter
    if embedded == old:
        return v7_review(reporter)
    standalone = '_after227_source=' + repr(old) + '\n_digest=' + repr(sha(old))
    expected = literal(v7_review(standalone), '_after227_source')
    assert embedded == expected and reporter.count(sha(expected)) == 1
    return reporter


# A dedicated opt-in keeps the historical V1055 transform reproducible.
V1056_G = '71a43996405da2df09f4b4cd43affff7646136390651f7a716404ca810fb508b'
SPLIT_227 = 'd913f94ec0f427ad55959c709b0b4b2494f4f5b467e3e1782ba94f272560a2b5'
SPLIT_SUFFIX = '-joint227v7g.py'


def check_split(roles):
    """Check the repaired prior-context call and the complete split chain as source only."""
    engine = roles[key(roles, 'reporting-v')]
    embedded = literal(engine, '_after227_source')
    assert sha(embedded) == SPLIT_227 and engine.count(SPLIT_227) == 1
    ast.parse(embedded)
    assert embedded.count('else:assert split_worker_evidence(claim,observed)[\'launch\']==registration') == 1
    prior = GEN['source_function'](engine, '_configure_joint266')
    assert prior.count('    _original_recheck_joint266(c,j,old,ref,bound)') == 1
    assert '    recheck_joint266(c,j,old,ref,bound)' not in prior
    assert engine.count('    after227v7.recorded(c)\n    proof=_original_configure_joint266(after227v7.prior(c),old,j,tip,ref,bound)') == 1
    acceptance = roles[key(roles, 'accept-native-v')]
    publisher = roles[key(roles, 'publish-scheduled-v')]
    for text, markers in [
        (acceptance, (
            "sample227['status']=='unavailable' and any(r['epoch']==227 for r in result['active'])",
            "extra=_r266.after227v7.split_worker_evidence(cut_controls[_r266.after227v7.KEY]['review']['claim'],observed)",
            "supplement=save(NEW/'joined-227.json',extra)",
            'split_worker_evidence=supplement,')),
        (publisher, (
            "split_proof=config_helper['bound'](accepted['split_worker_evidence'])",
            "assert json.loads(json.dumps(_r266.after227v7.split_worker_evidence(claims[epoch],observed)))==split_proof",
            "points=split_proof['points']",
            "assert (f.st_dev,f.st_ino)==(split_proof['device'],split_proof['inode'])",
            "measurements[epoch]['split_worker_evidence']=accepted['split_worker_evidence']")),
    ]:
        assert all(text.count(m) == 1 for m in markers)
        positions = [text.index(m) for m in markers]
        assert positions == sorted(positions)


def adapt_split(roles, pins, *, expected=V1056_G, suffix=SPLIT_SUFFIX):
    """An authenticated future cadence may choose new names but must preserve this evidence."""
    assert CHECK['manifest'](roles) == expected
    assert {n: sha(text) for n, text in roles.items()} == pins
    check_split(roles)
    settings = dict(expected=expected, suffix=suffix, joint=True)
    result = adapt(roles, pins, **settings)
    receipt = inspect(roles, result, **settings)
    check_split(result)
    original = literal(roles[key(roles, 'reporting-v')], '_after227_source')
    assert literal(result[key(result, 'reporting-v')], '_after227_source') == original
    return result, dict(receipt, split_worker_sha256=SPLIT_227,
                        historical_recheck_retained=True, source_only=True)
