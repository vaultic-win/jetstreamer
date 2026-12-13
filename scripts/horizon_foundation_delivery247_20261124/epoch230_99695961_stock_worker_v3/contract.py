"""New operator generation. Reuse the exact original catalog, assets and compiler inputs."""
from pathlib import Path
import runpy

if not __debug__:raise RuntimeError('Assertions required')
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
SERIES='230-99695961-stock-worker-v1065-dec13-v3'
ROOT=V/('horizon'+SERIES)
CONTROL=ROOT/'controls'
DEPLOYED=HERE==CONTROL
PREVIOUS=V/'horizon230-99695961-stock-window-v1063-dec13-v2' if DEPLOYED else HERE.with_name('epoch230_99695961_stock_after229_v1063')
ACTIVE=V/'horizon230-99695961-stock-worker-v1062-dec13-v1/controls' if DEPLOYED else HERE.with_name('epoch230_99695961_stock_qualification_v1062')
OLD=runpy.run_path(str(ACTIVE/'contract.py'))
T=runpy.run_path(str(HERE/'trace.py'))
F=runpy.run_path(str(HERE/'failure.py'))
for name in ('fixed','pin','digest','encode','REPO','AUDIT','PHYSICAL','MASK','RAM','DISK','CPUS','SERVICE_RAM','WORK',
             'BACKEND','MAX_WORKER','OLD_WORKER','WORKER','UNIT_TESTS','STDIO','CUSTODY','SEALER','SEALER_HASH','RUST','TC',
             'LOCK','ROLES','REVS','SOURCE','BUILD','BASE','EXPECTED_CATALOG','POLICY','manifest','scope','publication','git','tools'):
    globals()[name]=OLD[name]
PREFIX=SOURCE+'epoch230_99695961_stock_worker_v3/'
LIMIT=1200
CONTROL_NAMES={'trace.py','failure.py','build.py','admit.py','contract.py'}
PREV=V/'horizon230-99695961-stock-window-v1063-dec13-v2'
ORIGINAL=V/'horizon230-99695961-stock-worker-v1062-dec13-v1/controls'


def unit(role):
    assert role=='worker'
    return 'qa-foundation-'+SERIES+'-'+role+'.service'


def state(role):
    assert role=='worker'
    return ROOT/role


def window(deadline,now):
    assert deadline-1800<=now<deadline-LIMIT-CUSTODY


def original(I,*,owner=True):
    return OLD['envelope'](ORIGINAL,I,pin(ORIGINAL/'binding.json',
        '47f3eda8108434f4b43ebea254b2142203d44bdd18fda96b722a2b27fb43d6d0'),owner=owner)


def before(I,*,live=True):
    prev=runpy.run_path(str(PREV/'window.py'))
    e=runpy.run_path(str(ORIGINAL/'evidence.py'))
    clock=prev['verified'](I,OLD,e)
    assert clock['seal']==pin(PREV/'deployment-seal-receipt.json',F['SEAL'])
    assert clock['clock']==pin(PREV/'clock.json',F['CLOCK']) and clock['source']==F['ORIGIN']
    assert (clock['service_seconds'],clock['headroom_seconds'])==(LIMIT,CUSTODY)
    assert T['EXPECTED']==e['SYNT'] and str(T['TRACE'])==e['TRACE_ROOT']
    failure=F['closed'](I) if live else F['check'](F['documents'](I))
    return dict(clock=clock,failure=failure)


def envelope(control,I,owner=True,*,live=True):
    assert control==CONTROL
    b=I['ref'](control/'binding.json')
    s=I['ref'](control/'deployment-seal-receipt.json')
    seal=I['read'](s)
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert seal['destination']==str(control) and seal['sealer_sha256']==SEALER_HASH
    assert all(seal[k] is False for k in ('replay_launch_authorized','publication_authorized','remote_mutations','r2_mutations'))
    binding=I['read'](b)
    assert binding['schema']=='foundation-e230-stock-worker-binding-v3'
    assert set(binding['members'])==CONTROL_NAMES
    names=binding['members']|{'binding.json':b['sha256']}
    assert len(seal['members'])==len(names)==len({r['name'] for r in seal['members']})
    assert {p.name for p in control.iterdir()}==set(names)|{'SHA256SUMS','deployment-seal-receipt.json'}
    for r in seal['members']:
        n=r['name']
        assert r['sha256']==names[n] and r['mode']=='0444'
        st=I['identity'](control/n)
        assert (st['uid'],st['gid'],st['mode'],st['size'])==(0,0,0o444,r['bytes'])
        assert I['ref'](control/n)==pin(control/n,names[n])
        if n!='binding.json':assert names[n]==binding['source_files'][PREFIX+n]
    old,r,z=original(I,owner=owner)
    assert binding['catalog']==old['catalog']==EXPECTED_CATALOG and binding['policy']==old['policy']==POLICY
    assert binding['original']==dict(binding=r,seal=z) and binding['evidence']==old['evidence']
    assert binding['trace_tmpfs']==T['TMPFS'] and binding['test_only'] is True
    if owner:
        assert binding['prerequisites']==before(I,live=live)
        publication(binding['operator_revision'],binding['source_files'])
        git('merge-base','--is-ancestor',F['ORIGIN'],binding['operator_revision'])
    return binding,b,s
