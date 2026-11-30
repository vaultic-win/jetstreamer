"""Load the sealed 170 launch functions with the verified amended price ancestry."""
from hashlib import sha256
from pathlib import Path
from types import ModuleType

from derive_ram170_writer import once
from following_prepare import need

ROOT = Path('/var/lib/jetstreamer/horizon_runtime_data')
OP = ROOT/'epoch170-from-73794079-ram-20261128-v1/operator-v1'
PRICES = ROOT/'epoch162-first-hourly-completion-20261127-v2'
SHAS = {
    63:'3dd26ec9e0420e3e862e7e5e57687587de536bdf7946a9516c5f54df39f4e1a4',
    64:'b5ebaaee1fc5025538c33ca869604336ac30f6d32155c0595ce6fbfb64fb44ab',
    65:'0ade6732711d527ce7e0be0ee9f0f8370f3b35bedf932160ad8cdbb6c9c5572d',
    66:'2b0c402beaf0dee728f9ff53343ca1e46b927ea2064c6b2ae08267a8cb7c1b2e',
    67:'3231866815d19c4706df4914bb21c165d47b75d124b114752ec42e3fa6be14d4',
    68:'f0349196ca87cd1d5bf234d9c263cb41907ca5b5c7cb42857c57690513badf6b',
}
# These immutable successor packages carry forward the common base's SOURCE
# parent when they amend the preceding package. Every actual seal is still read.
AMENDED = {65:63,67:65,68:65}
PACKAGE_SOURCE = {
    'bounded_successor.py':'f835b48bf4533febdfebcda8f7362444750c25bc04f7d852df17d91b9014665f',
    'hourly170_from_73794079_issuer.py':'249693244223d449822a9da25b8cfec5582284543ba46650b599a1dc0f344fd4',
}


def price_pin(version):
    return dict(path=str(PRICES/f'issued-price-v{version}/deployment-seal-receipt.json'),sha256=SHAS[version])


def valid_parent(version, pin, before, declared):
    if version in AMENDED:
        return pin == price_pin(version) and before == price_pin(version-1) and declared == price_pin(AMENDED[version])
    return declared == before


def member(name):
    path = OP/name
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == PACKAGE_SOURCE[name], 'altered bound launcher '+name)
    return path, raw.decode()


def launch_api(provider):
    path,code = member('hourly170_from_73794079_issuer.py')
    code = once(code,'else source["prior_shared_price"]==anchor',
                'else valid_parent(n,pin,anchor,source["prior_shared_price"])')
    issuer = ModuleType('hourly170_retry_issuer')
    issuer.__file__ = str(path)
    issuer.valid_parent = valid_parent
    exec(compile(code,str(path),'exec'),issuer.__dict__)
    need(issuer.ACTUAL_PROVIDER == provider,'retry launcher loaded another capacity provider')
    path,code = member('bounded_successor.py')
    code = once(code,'q = load("hourly170_from_73794079_issuer")','q = issuer')
    env = dict(__file__=str(path),__name__='bounded_replay170',issuer=issuer)
    exec(compile(code,str(path),'exec'),env)
    return env


def read_receiver(directory):
    import runpy
    core = runpy.run_path(str(directory/'continuation_price.py'))['prior']
    runpy.run_path(str(directory/'after_floor170_price.py'))['receiver'](core,directory)
    for name in ('next_hourly170_roster','adjacent_hourly170_roster','hourly170_from_73787145_roster'):
        runpy.run_path(str(directory/(name+'.py')))['receiver'](core)
    return runpy.run_path(str(directory/'hourly170_from_73794079_roster.py'))['retry_receiver'](core)
