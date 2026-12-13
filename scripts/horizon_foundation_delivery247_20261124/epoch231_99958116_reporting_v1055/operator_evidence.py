"""Validate the supplemental E227 controller independently of the original launch plan."""
from pathlib import Path

CONTROLLER_DIR = Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-controller-owner-v1')
CONTROLLER_SEAL = dict(path=str(CONTROLLER_DIR/'deployment-seal-receipt.json'),
                       sha256='f312003f9a4eb3ea69aefdadbbf88c682d757964777d36aaa51b5b3b27345a64')
CONTROLLER_HASHES = {
    'account_controller.py': '3775dac894a0d9ff3c35685697d125afa9aa454db7b907e31ac06a7694f8ce3e',
    'account_controller_previous.py': '714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a',
    'account_controller_v1.py': 'c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c',
    'launch.py': 'f22d72934be228246edcd4b36a36c6c55ccee64bdaae05fc0e13c98262c10440',
}
V7_WORKER = 'ae564430ae15c405048e19e0aed04963173f718b1d137e2e5354d3e37af1228b'


def controller_evidence(claim, plan, read, ref):
    controller = read(claim['controller_launch'])
    assert controller['plan'] == plan == claim['launch_plan']
    assert plan['sha256'] == 'c104bda3b3226351f7d5a387ef5d759ec4194e79134be42ca5e63eeee1f4cd63'
    assert controller['operator_seal'] == CONTROLLER_SEAL
    receipt = read(CONTROLLER_SEAL)
    assert receipt['schema'] == 'jetstreamer-sealed-deployment-receipt-v1'
    assert receipt['destination'] == str(CONTROLLER_DIR)
    assert receipt['sealer_sha256'] == '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    for field in ('publication_authorized', 'replay_launch_authorized', 'remote_mutations', 'r2_mutations'):
        assert receipt[field] is False
    assert [m['name'] for m in receipt['members']] == list(CONTROLLER_HASHES)
    refs = {}
    for member in receipt['members']:
        name = member['name']
        assert member['mode'] == '0444' and member['sha256'] == CONTROLLER_HASHES[name]
        refs[name] = ref(CONTROLLER_DIR/name)
        assert refs[name] == dict(path=str(CONTROLLER_DIR/name), sha256=member['sha256'])
    assert controller['operator'] == refs['launch.py']
    assert controller['projector'] == refs['account_controller.py']
    return list(refs.values())
