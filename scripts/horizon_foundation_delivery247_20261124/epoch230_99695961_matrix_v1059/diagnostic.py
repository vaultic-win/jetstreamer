"""Create an authenticated *source* plan only after the three native roles pass."""
from pathlib import Path
import json
import runpy

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE/'admit.py'))
C, I = A['C'], A['I']
R = runpy.run_path(str(HERE/'render.py' if HERE == C['CONTROL'] else
                       HERE.with_name('epoch230_99695961_native_review')/'render.py'))
EXPECTED = {'first':99665645, 'last':99698428, 'snapshot':99665644, 'roles':1,
            'maximum_trace_bytes':67281472, 'backend':'solana-v1.6.20-e230-99695961-observe-stock-v1'}
GATES = ['paired_worker_parent_builds', 'exact_held_inputs', 'private_namespace', 'full_capacity',
         'guarded_cold_execution', 'original_vote_failure_drain', 'authenticated_thirteen_parts',
         'stock_one_leaf_discriminator', 'independent_sibling_review', 'strict_and_full_verification']


def proposed(material, recipe, summary, reference):
    """No filesystem output or native execution. The overlay is computed twice, in memory."""
    assert C['digest'](recipe) == C['RECIPE']
    rec = json.loads(recipe)
    assert R['plan'](material, rec['inputs']) == rec['plan']
    overlay = R['overlay'](material, rec['inputs'])
    plan = rec['plan']['stock_observation']
    assert all(plan[k] == v for k, v in EXPECTED.items())
    assert len(overlay) == 9 and R['hashes'](overlay) == plan['changes']
    assert C['digest'](C['encode'](summary)) == reference['sha256']
    assert reference['path'] == str(C['ROOT']/'comparison.json')
    assert summary['schema'] == 'foundation-e230-matrix-comparison-v1'
    assert summary['policy'] == C['POLICY'] and summary['catalog'] == C['EXPECTED_CATALOG']
    assert set(summary['acceptances']) == set(C['ROLES'])
    for role, ref in summary['acceptances'].items():
        assert ref == C['pin'](C['state'](role)/'accepted.json', ref['sha256'])
    assert all(summary['comparison'][k] is False for k in
               ('admission_authorized','publication_authorized','historical_cause_proven'))
    worker = {p:v for p,v in plan['changes'].items() if p.startswith(R['H'])}
    parent = {p:v for p,v in plan['changes'].items() if p.startswith(R['J'])}
    assert len(worker) == 7 and set(parent) == {R['J']+name for name in ('historical.rs','compatibility.rs')}
    signed = json.loads(material['templates']['signed-review.json'])
    chain = signed['required_checkpoint_chain']
    assert [x['slot'] for x in chain] == [99665644,99673304,99681184,99689371]
    assert all(len(x)==10 and x['slot_complete'] is True for x in chain)
    assert (chain[0]['next_write_version'],chain[-1]['next_write_version'])==(117325814527,117404387187)
    return dict(schema='foundation-e230-observe-stock-source-v1',matrix=reference,stock_revision=C['ORIGINAL'],
                backend=plan['backend'],worker=worker,parent=parent,checkpoint_chain=chain,
                unchanged_comparison=plan['unchanged_status_and_fee_reader'],unmodified_accounts=plan['unchanged_accounts'],
                first=plan['first'],last=plan['last'],trace_members=13,maximum_trace_bytes=plan['maximum_trace_bytes'],
                full=[32784,31100,1684],strict=[23727,22500,1227],pending=GATES,**C['POLICY'])


def main():
    assert HERE == C['CONTROL']
    with A['lease']():
        control = C['envelope'](HERE,I,owner=True)
        ref = A['compare'](control)
        recipe = (HERE/'recipe.json').read_bytes()
        parts = json.loads(recipe)['inputs']
        material = {role:{p:C['git']('show',rev+':'+p) for p in parts[role]} for role,rev in
                    [('stock', C['ORIGINAL']), ('current', C['VENDORED'])]}
        material['templates'] = {p:(HERE/p).read_bytes() for p in parts['templates']}
        plan = proposed(material,recipe,I['read'](ref),ref)
        print(json.dumps(A['once'](C['ROOT']/'stock-observation-source.json',plan)))


if __name__ == '__main__':
    main()
