"""Seal only a producer control release; no verifier installation or launch."""
from pathlib import Path
import argparse,hashlib,json,os,runpy
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C']
B=runpy.run_path(str(HERE/'controls.py'));I=runpy.run_path(str(HERE/'operator_io.py'));W=B['W']

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('native','fleet','native-release'):p.add_argument('--'+key,nargs=2,required=True,metavar=('PATH','SHA256'))
    p.add_argument('--alias',nargs=2,default=[str(HERE/'width-alias.json'),'017c71de98c32da9333c9a442ccfa88d303be1cb7bb660d35b500b8e7620fe2c'])
    p.add_argument('--revision',required=True);a=p.parse_args()
    assert __debug__ and os.geteuid()==0 and HERE==T['OPERATOR']
    old_controls,old=B['original']();h=old_controls['common']()
    hashes={n:I['ref'](HERE/n)['sha256'] for n in T['OPERATOR_FILES']}
    assert {x.name for x in HERE.iterdir() if x.suffix=='.py'}==set(hashes)
    builds={r:W['ref'](*getattr(a,r)) for r in ('native','fleet')}
    accepted={r:I['read'](p) for r,p in builds.items()}
    value=dict(schema='foundation-231-99958116-width-producer-release-v1',verification_release=W['ORIGINAL_REF'],
        original_collector=W['COLLECTOR'],producer_builds=builds,native_release=W['ref'](*a.native_release),alias=W['ref'](*a.alias),
        roster=accepted['native']['artifact'],fleet=accepted['fleet']['artifact'],source_revision=W['PRIVATE'],
        operator_revision=a.revision,operator_hashes=hashes,boot_id=old['boot_id'],
        preserved_verification_scope=I['ref'](C['VERIFY']/'dispatch-scope.json'),
        preserved_verification_installation=I['ref'](C['VERIFY']/'installation.json'),admission_issued=False,publication_authorized=False)
    raw=C['encode'](value);digest=hashlib.sha256(raw).hexdigest();reference=W['ref'](C['STATE']/('producer-release-'+digest+'.json'),digest)
    B['verify_release'](reference,value)
    assert I['save'](reference['path'],value,0o400)==reference
    print(json.dumps(dict(producer_release=reference,verification_release=W['ORIGINAL_REF'],replay_started=False)))
if __name__=='__main__':main()
