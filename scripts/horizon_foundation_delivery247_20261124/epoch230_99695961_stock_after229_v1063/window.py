"""One shorter admission for the unmodified stock worker and its full verifier."""
from pathlib import Path
import hashlib,runpy,os
if not __debug__:raise RuntimeError('Assertions required')
LOCAL=Path(__file__).resolve().parent
DEST=Path('/var/lib/jetstreamer/horizon230-99695961-stock-window-v1063-dec13-v2')
WORKER=DEST.parent/'horizon230-99695961-stock-worker-v1062-dec13-v1/controls'
PREFIX='scripts/horizon_foundation_delivery247_20261124/epoch230_99695961_stock_after229_v1063/'
OLD='epoch230_99695961_stock_qualification_v1062'
OP='042614417c28fd9979acc6520c6b51a0973686a4'
LIMIT=1200
CUSTODY=180
CONTROL_FILES={
 'admit.py':'b3f36bee6682ef46123a25b877f92d3843b7bd6defe48d23290bcda9a4c531f4',
 'contract.py':'1b8a379996100ea1177f590045ac7868cd6ffa7f0a02f63eac6f65f2f83e105e',
 'pricing.py':'c16e4869dbb9b80fe3d685ad82bca2e04717b7804df80b773683d3a818b10e62',
 'evidence.py':'bd70e40c41b69909f5c91ea105449d2c93af5690fb2b11794414fea4e561f8b3',
 'build.py':'6f671fdfa233451f88fc4bce66090a4f49d5a22d17dd3dba4cf4665bca54c018',
 'operator_io.py':'471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61'}
BINDING='47f3eda8108434f4b43ebea254b2142203d44bdd18fda96b722a2b27fb43d6d0'
SEAL='3480a26895c1cd327916297a9a8e50d27abb941a9d4883d4ead8fecb0fd6bec8'
PLAN='27503e9539c7c30be7f3947bb408c7b5a7d0b0df85c4232393228b92a99ebca7'


def window(deadline,now):
    assert deadline-1800<=now<deadline-LIMIT-CUSTODY,'Need more than 1,380s to the next accepted cut'


def worker_source(*,sealed=False):
    loc=WORKER if LOCAL==DEST or sealed else LOCAL.with_name(OLD)
    for name,h in CONTROL_FILES.items():
        f=loc/name if name!='operator_io.py' or loc==WORKER else loc.with_name('epoch231_99958116_launcher_v4')/name
        assert f.resolve(strict=True)==f and hashlib.sha256(f.read_bytes()).hexdigest()==h
    return loc


def original(I,C):
    pin=C['pin']
    assert worker_source(sealed=True)==WORKER==C['CONTROL']
    b,r,s=C['envelope'](WORKER,I,pin(WORKER/'binding.json',BINDING),owner=True)
    assert s==pin(WORKER/'deployment-seal-receipt.json',SEAL)
    assert I['read'](s)['plan_sha256']==PLAN
    assert b['operator_revision']==b['published_tip']==OP
    assert all(b['members'][k]==v for k,v in CONTROL_FILES.items())
    cat=C['manifest'](lambda path:I['read'](I['ref'](path)))
    assert cat['maximum_seconds']==1440>LIMIT and C['CUSTODY']==CUSTODY
    assert len(cat['roles']['worker']['tests'])==19 and len(cat['roles']['worker']['argv'])==16
    return b,r,s


def evidence(read,sources):
    """Recheck timings from the three separate empty-target matrix command transcripts."""
    timing={}
    for role,r in sources.items():
        a=read(r)
        assert a['role']==role and a['tests_passed'] is True and len(a['accepted_tests'])==5
        state=Path(r['path']).parent
        assert a['transcript']['path']==str(state/'output.json') and a['drain']['path']==str(state/'verified-drain.json')
        t=read(a['transcript'])
        d=read(a['drain'])
        assert t['role']==role and t['role_contract']==a['role_contract']
        assert d['unit']==t['unit']==a['unit'] and d['invocation_id']==t['invocation_id']==a['invocation_id']
        assert d['physical_drain'] is d['private_tmpfs_inside_dead_unit'] is True and d['pid1_success_cursor']
        assert t['exit_code']==0 and type(t['elapsed_ns']) is int and 0<t['elapsed_ns']<LIMIT*10**9
        timing[role]=dict(accepted=r,transcript=a['transcript'],drain=a['drain'],elapsed_ns=t['elapsed_ns'])
    assert len(timing)==3
    return timing


def verified(I,C,E):
    b,ref,sealed=original(I,C)
    read=I['read']
    s=I['ref'](DEST/'deployment-seal-receipt.json')
    seal=read(s)
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert seal['destination']==str(DEST) and seal['sealer_sha256']==C['SEALER_HASH']
    assert all(seal[k] is False for k in ('replay_launch_authorized','publication_authorized','remote_mutations','r2_mutations'))
    r=I['ref'](DEST/'clock.json')
    m=read(r)
    assert m['schema']=='foundation-e230-worker-clock-v2'
    assert m['e229']==runpy.run_path(str(DEST/'role229.py'))['REFS']
    assert m['timings']==evidence(read,E['CLOSED'])
    assert m['worker_binding']==ref and m['worker_seal']==sealed and m['policy']==C['POLICY']
    assert (m['catalog_maximum_seconds'],m['runtime_max_seconds'],m['custody_seconds'])==(1440,LIMIT,CUSTODY)
    names={'window.py','timed.py','clock.json','fit.py','role229.py','peer229.py','contract.py'}
    assert len(seal['members'])==len(names) and {x['name'] for x in seal['members']}==names
    assert {p.name for p in DEST.iterdir()}==names|{'deployment-seal-receipt.json','SHA256SUMS'}
    for row in seal['members']:
        name=row['name']
        p=DEST/name
        st=I['identity'](p)
        assert (st['uid'],st['gid'],st['mode'],st['size'])==(0,0,0o444,row['bytes']) and row['mode']=='0444'
        assert row['sha256']==I['ref'](p)['sha256']==(r['sha256'] if name=='clock.json' else m['sources'][PREFIX+name])
    assert (DEST/'fit.py').read_bytes()==runpy.run_path(str(DEST/'role229.py'))['derivative']((WORKER/'pricing.py').read_bytes())
    assert (DEST/'peer229.py').read_bytes()==(WORKER/'peer229.py').read_bytes()
    C['publication'](m['source_revision'],m['sources'])
    C['git']('merge-base','--is-ancestor',OP,m['published_tip'])
    C['git']('merge-base','--is-ancestor',m['source_revision'],m['published_tip'])
    return dict(seal=s,clock=r,source=m['source_revision'],service_seconds=LIMIT,headroom_seconds=CUSTODY)


def runtime(unit,run):
    """Get the exact unsigned microsecond value, independent of localized time text."""
    assert unit=='qa-foundation-230-99695961-stock-worker-v1062-dec13-v1-worker.service'
    escaped=''.join(c if c.isalnum() else '_'+format(ord(c),'02x') for c in unit)
    row=run('/usr/bin/busctl','--system','get-property','org.freedesktop.systemd1',
        '/org/freedesktop/systemd1/unit/'+escaped,'org.freedesktop.systemd1.Service','RuntimeMaxUSec')
    assert row=='t '+str(LIMIT*1_000_000)
    return LIMIT*1_000_000
