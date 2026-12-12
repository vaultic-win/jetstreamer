"""Exercise the profile comparison using only pinned control metadata and synthetic fixture references."""
import copy
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE/'finish-profile.py'))
K,P,S,R=[F[k] for k in ('KIT','PREP','STATE','ROOT')]
Q=F['Q']


def example():
    packet=json.loads(Path(Q['source_packet']['path']).read_bytes())
    prior=json.loads((HERE/'verified-prefix-example.json').read_text())['profile']
    p=F['M']['bound'](packet['previous_profile'])
    p.update(prior)
    p.update(schema='foundation-epoch212-91677935-retained-disk-runtime-profile-v1',
             state=str(S),run_root=str(R),slots=[91635542,91677935],expected_positions=42394,expected_poh_blocks=37000,
             expected_terminal_accounts_hash='3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe',
             expected_terminal_blockhash=packet['headers']['91677935']['blockhash'],new_positions=6886,new_blocks=6000,new_skips=886,
             node=dict(path=str(K/'node'),sha256=Q['actual_parent_sha256']))
    p['parent_verified_drain']={k:Q['parent_verified_drain'][k] for k in ('path','sha256')}
    p['source']=p['prepared_source']=dict(path=str(P/'source-prospect.json'),sha256=Q['source_packet']['sha256'])
    p['argv']=[s.replace('91671049','91677935') for s in p['argv']]
    p['archive']=p['archive'].replace('91671049','91677935')
    d={'path':'/synthetic/namespace','sha256':'a'*64}
    p['exact_disk_namespace_fixture']=d
    e=dict(exact_disk_namespace_fixture=d,qualified_namespace_stdout='synthetic',fixture_scope='synthetic',
           worker_started=False,production_admitted=False,publication_authorized=False)
    c=dict(stock_node=p['node'],stock_worker=p['worker'],namespace=d,publication_authorized=False)
    extent=dict(source=p['source'],recorded_positions=42394,recorded_poh_blocks=37000,recorded_skips=5394,publication_authorized=False)
    fixture=dict(stdout='synthetic',scope='synthetic',publication_authorized=False)
    plan=copy.deepcopy(p)
    plan.update(read_only_source_bindings=p['readonly_bindings'],parent_source_packet=Q['source_packet'])
    return p,e,extent,c,plan,fixture,d


class Profile(unittest.TestCase):
    def test_comparison_and_interval(self):
        data=example()
        F['fields'](*data)
        for i,k in [(0,'expected_positions'),(0,'checkpoint_obligations'),(0,'exclusive_cpus'),(1,'fixture_scope'),
                    (2,'recorded_skips'),(3,'stock_node'),(4,'argv'),(5,'publication_authorized')]:
            bad=copy.deepcopy(data);bad[i][k]=None
            with self.assertRaises(AssertionError):F['fields'](*bad)

    def test_raw_boundary_cannot_move(self):
        data=example()
        data[0]['strict_overlap_required']['raw_write_start']=92000597123
        data[4]['strict_overlap_required']['raw_write_start']=92000597123
        with self.assertRaises(AssertionError):F['fields'](*data)


if __name__=='__main__':
    unittest.main()
