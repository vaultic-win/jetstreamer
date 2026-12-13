"""Inspect authenticated source maps. Never import generated code or invoke a role."""
import ast
import hashlib
import json
from pathlib import Path


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def manifest(roles):
    return sha(json.dumps({k:sha(v) for k,v in roles.items()},sort_keys=True))


def validate(before,after,expected,old_suffix='-joint227v7a.py'):
    """Check all dependency edges plus the embedded modules as inert text."""
    assert manifest(before)==expected and len(before)==len(after)==11
    rename={k:k.removesuffix(old_suffix)+'-joint231229a.py' for k in before}
    assert set(rename.values())==set(after) and len(set(rename.values()))==11
    hashes={n:sha(t) for n,t in after.items()}
    nodes={}
    edges=0
    for name,text in after.items():
        assert name==Path(name).name
        nodes[name]=ast.parse(text,name)
        old,=[k for k,v in rename.items() if v==name]
        for key,raw in before.items():
            assert text.count(rename[key])==before[old].count(key)
            assert key not in text
            digest=sha(raw)
            n=before[old].count(digest)
            assert text.count(hashes[rename[key]])==n,(name,key)
            if hashes[rename[key]]!=digest:assert digest not in text
            edges+=n
    def role(stem,scope=after):
        key,=[n for n in scope if n.startswith(stem)]
        return scope[key]
    core=role('reporting-v',nodes)
    literal,=[a for a in core.body if isinstance(a,ast.Assign)
              and any(getattr(n,'id',None)=='_after227_inputs' for n in a.targets)]
    modules=ast.literal_eval(literal.value)
    assert set(modules)=={'peer231','peer229','bridge','cache','report','admission227',
                          'required231','full229','strict_result229','strict_state229'}
    for name,(digest,source) in modules.items():
        assert sha(source)==digest
        ast.parse(source,name)
    assert 'joint_after227.dispatch227(' in modules['admission227'][1]
    assert 'retained-strict-prefix-plan-v5' in modules['strict_state229'][1]
    assert 'retained-strict-prefix-completion-v5' in modules['strict_result229'][1]
    assert 'retained-independent-private-poh-v5' in modules['full229'][1]
    assert 'retained229_99001853_v5' in modules['strict_state229'][1]
    # Check the order of the current and historical views. Resource ownership
    # remains visible through both observers and all historical actor audits.
    acceptance=role('accept-native-v')
    publishing=role('publish-scheduled-v')
    core_text=role('reporting-v')
    assert acceptance.index('_r266.joint_after227.gate(cut_controls,plan)')<acceptance.index('deduplicate_gate_evidence')
    assert core_text.index('joint_after227.fleet(c,plan,observed,result)')<core_text.index('result=joint_after227.historical(c,result)')
    assert publishing.index('current_rows(cut_controls,measurements)')<publishing.index('_r266.measurements231(')
    assert publishing.index('_r266.after227v7.measurements(')<publishing.index('restore_rows(cut_controls,measurements')
    assert publishing.index('restore_rows(cut_controls,measurements')<publishing.index('_r266.incident_projection(')
    for stem in ('accept-native-v','publish-scheduled-v','reporting-config-v','reporting-v','reporting-phases-v'):
        def retained(text):
            return [line for line in text.splitlines() if any(p in line for p in (
                'recovery256.dashboard(', 'recovery256.fleet_row(', 'recovery256.prior_staged(',
                'recovery256.fresh(', 'recovery256.forecast(', 'recovery256.delivery_controls(',
                'recovery256.gate(', 'shipment_evidence253(', 'staged253(', '_upload253.',
                'deletion_receipt', '_e253.recheck(', 'recovery256.queued('))]
        assert retained(role(stem,before))==retained(role(stem)),stem
    return dict(roles=len(nodes),digest_edges=edges,embedded_modules=len(modules),manifest=manifest(after),hashes=hashes)
