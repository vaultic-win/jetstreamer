"""Immutable evidence for the observation-only pair. Import never inspects the host."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import re

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
ROOT=C['V']/'horizon230-99695961-matrix-v1059-dec13-v1'
pin=C['pin']
MATRIX='999422288a529f8b22b7680fb9545eefede0de5f'
MATRIX_CATALOG='91dd8b5d8e21d5b9797b52b38a1a66ab227225e343c8c182736f803e3e65febd'
CLOSED={role:pin(ROOT/role/'accepted.json',h) for role,h in (
    ('original','6619808770699db0b0f60d1f3ada540182f188def4603d315b50b437d64ace4a'),
    ('vendored-control','9192fefbe69257906d9e90cf36808875ac7d32288aac9cf5bd9bfcbe84c95f55'),
    ('existing-rule-test','9015541e419973711ad05a1aa51074fef6f6377cdcc877cd4e07f5aa5d7c4ad1'))}
SUMMARY=pin(ROOT/'comparison.json','507c5d4db384040a4d4927efe2f53c3eaa81e3487392486cdd546a1fee8676b7')
OBS=pin(ROOT/'stock-observation-source.json','c567767b73834fa345eb71d4191bc1e12f797df72658b9a726643b31bac7155b')
SIGNED='36745e521f55260790353a66e5c2393a69e66f33ec28cdada6af46d61198bc5e'
SYNT=['D4Cff8Vc22dM3UNjQRNbZsmokcxFRFWw8efkpb6NcDAi','J4ixBuDPauZvcAfzt3ngbDHb3fGEcWZWGNmAL5UFDeCh',
      '6iLFwS89N9c56PxGMMSrZALYRcfxGw2tzSB8yyCbUtw3']
PENDING=['paired_worker_parent_builds','exact_held_inputs','private_namespace','full_capacity',
         'guarded_cold_execution','original_vote_failure_drain','authenticated_thirteen_parts',
         'stock_one_leaf_discriminator','independent_sibling_review','strict_and_full_verification']
SLOTS=[99665644,99673304,99681184,99689371]
TRACE_ROOT='/home/ubuntu/.jetstreamer-private/qualification-230-99698428-stock-diagnostic-v1047/trace'
TRACE={**{str(slot)+'-checkpoint':4096 for slot in SLOTS},
       **{str(slot)+'-bank':4096 for slot in (99695959,99695960)},
       **{str(slot)+'-leaves':1<<25 for slot in (99695959,99695960)},
       **{str(slot)+'-transaction':4096 for slot in (99695960,99695961)},
       '99695960-wire-hashes':3858*32,'99695961-wire-hashes':384*32,'99695961-slot-hashes':4096}
FIELDS={'slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count',
        'tick_height','slot_complete','write_count','next_write_version'}
CONTEXT=dict(matrix=CLOSED,comparison=SUMMARY,observation=OBS,signed_review=SIGNED,
             old_producer='3f780e3592e74c52b5a00d43f6e3ca02',old_dispatch='79a3d74a4b44417a881ee99261b76138',
             original_vote=[99695961,383,383],original_instruction=0,original_custom=2,
             root=TRACE_ROOT,traces=TRACE,pending=PENDING,**C['POLICY'])


def validate(records,summary,observation,signed,profile,recipe):
    assert tuple(records)==tuple(CLOSED)
    assert sha256(signed).hexdigest()==SIGNED
    signed=json.loads(signed)
    recipe=json.loads(recipe)
    spec=recipe['plan']['stock_observation']
    assert summary['schema']=='foundation-e230-matrix-comparison-v1' and summary['acceptances']==CLOSED
    assert summary['catalog']==MATRIX_CATALOG and summary['policy']==C['POLICY']
    assert summary['comparison']==dict(original_delta=SYNT[0],without_token_delta=SYNT[1],
        nominal_synthetic_token_leaf=SYNT[2],historical_cause_proven=False,
        admission_authorized=False,publication_authorized=False)
    iids=[]
    for occurrence,(role,body) in enumerate(records.items()):
        assert body['schema']=='foundation-e230-native-role-accepted-v1'
        assert body['operator']==MATRIX and body['tests_passed'] is True
        assert body['role']==role and body['policy']==summary['policy']
        expected=recipe['plan']['native_tests'][occurrence]
        assert all(body['role_contract'][k]==v for k,v in expected.items())
        assert expected['role']==role and body['accepted_tests']==expected['tests'] and len(body['accepted_tests'])==5
        assert body['source_revision']==expected['revision']
        assert body['unit']==body['role_contract']['unit']=='qa-foundation-'+ROOT.name[7:]+'-'+role+'.service'
        assert body['drain']==pin(ROOT/role/'verified-drain.json',body['drain']['sha256'])
        assert body['transcript']==pin(ROOT/role/'output.json',body['transcript']['sha256'])
        assert body['synthetic']==(SYNT if occurrence<2 else [SYNT[1],SYNT[0],SYNT[2]])
        iids.append(C['fixed'](body['invocation_id'],32))
    assert len(set(iids))==3
    assert observation['schema']=='foundation-e230-observe-stock-source-v1' and observation['matrix']==SUMMARY
    assert observation['stock_revision']==C['ORIGINAL']==spec['revision']
    assert observation['backend']==C['BACKEND']==spec['backend']
    assert observation['pending']==PENDING and all(observation[k] is False for k in C['POLICY'])
    assert observation['worker']|observation['parent']==spec['changes']
    assert len(observation['worker'])==7 and all(x.startswith(C['CARGO_DIR']+'/') for x in observation['worker'])
    assert set(observation['parent'])=={'jetstreamer-node/src/compatibility.rs','jetstreamer-node/src/historical.rs'}
    assert observation['unmodified_accounts']==spec['unchanged_accounts']
    assert observation['unchanged_comparison']==spec['unchanged_status_and_fee_reader']
    assert [observation['first'],observation['last']]==profile['slots']==[99665645,99698428]
    assert observation['full']==[32784,31100,1684] and observation['strict']==[23727,22500,1227]
    chain=observation['checkpoint_chain']
    assert chain==profile['required_checkpoint_chain']==signed['required_checkpoint_chain']
    assert [q['slot'] for q in chain]==SLOTS and all(set(q)==FIELDS and q['slot_complete'] is True for q in chain)
    assert [q['next_write_version'] for q in chain]==[117325814527,117351168029,117377034019,117404387187]
    assert len(TRACE)==observation['trace_members']==13
    assert sum(TRACE.values())==observation['maximum_trace_bytes']==67281472
    assert signed['causal_leaf_proven'] is False and signed['replay_bank_hash'] is None
    return CONTEXT


def actual(read):
    """Only the five supplied sealed documents and previous closed E230 metadata."""
    base=HERE if HERE==C['CONTROL'] else HERE.with_name('epoch230_99695961_native_review')
    profile=runpy.run_path(str(base/'diagnose.py'))['frozen_failure']()
    return validate({role:read(r) for role,r in CLOSED.items()},read(SUMMARY),read(OBS),
                    (base/'signed-review.json').read_bytes(),profile,(base/'recipe.json').read_bytes())
