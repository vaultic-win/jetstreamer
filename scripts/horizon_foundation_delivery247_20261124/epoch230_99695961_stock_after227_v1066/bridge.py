"""The sole accepted V1 clone may be written exactly once, by V3 or the new pair."""
from pathlib import Path
import os
import runpy

if not __debug__:
    raise RuntimeError('Assertions required')
V=Path('/var/lib/jetstreamer')
OLD='230-99695961-stock-parent-v1065-dec13-v3'
SERIES='230-99695961-stock-parent-after227-v1066-dec13-v4'
READ=SERIES+'r'
CATALOG={SERIES:'2f1c8c196718a91f0c6af9fb9b975047c60b77964c89bb167ce4120aa5eaca0b',
         READ:'3f8d9d717540a1e1b23790ef41ad0babb0ff39c3d6d2078bfb335db7c77fe072'}
OLD_SOURCE='76f7e0b38e5af62a5cb20c6807bfb01795691ab37a0c46f4d50d3ccfdb03587d'
OLD_MEMBERS='2f0d5b9ba46780d7c9aa0b1ecddb3b68de64b3ce88c3ecdd3a3cb96194444adf'
OLD_ISSUER='eda0183fc725b104e24f7f39b52e3c85f87e328f321691d6ebb0837a0409f811'
CLONE_SHA='98aa3ade6d2bbd224b9f95dad9c9689dd2d103c2d00707e242be890279d5653b'
CLONE_IID='e71ca43588104eaf871b2b1192462a69'
SIDES={s:V/('horizon'+s) for s in (OLD,SERIES,READ)}
OLD_ACCEPTED=SIDES[OLD]/'compiler/accepted.json'


def unit(series,role):
    assert series in SIDES and role in ('compiler','readback')
    return 'qa-foundation-'+series+'-'+role+'.service'


def absent(io,series):
    """Do not displace an issued compiler or start a second reader."""
    assert series in CATALOG
    rivals=[(OLD,'readback')]
    if series==SERIES:
        rivals.extend([(OLD,'compiler'),(READ,'readback')])
    else:
        rivals.extend([(SERIES,'compiler'),(SERIES,'readback')])
    for s,r in rivals:
        assert not os.path.lexists(SIDES[s]/r)
    io['absent_units']([unit(s,r) for s,r in rivals])


def check_clone(io,C,ref):
    assert ref==C['pin'](C['H']['CLONE'],CLONE_SHA)
    assert io['read'](ref)['iid']==CLONE_IID


def binding(C,raw):
    H=C['H']
    assert raw['schema']=='foundation-e230-parent-after-worker-v3'
    assert raw['catalog']==H['NEW_CATALOG'] and raw['policy']==C['POLICY']
    assert H['digest'](raw['source_files'])==OLD_SOURCE and len(raw['source_files'])==71
    assert H['digest'](raw['members'])==OLD_MEMBERS and len(raw['members'])==20
    assert raw['members']['admit.py']==OLD_ISSUER


def original(io,C,reference):
    """The previous admission and historical fit must pass their original issuer."""
    assert C['SERIES']==READ and C['ROLES']==('readback',)
    assert reference==C['pin'](OLD_ACCEPTED,reference['sha256'])==io['ref'](OLD_ACCEPTED)
    folder=SIDES[OLD]/'controls'
    ref=io['ref'](folder/'binding.json')
    old=io['read'](ref)
    binding(C,old)
    C['H']['members'](io,C,folder,old['members'])
    issuer=runpy.run_path(str(folder/'admit.py'))
    former=issuer['control']()
    assert former[:2]==(old,ref)
    assert issuer['C']['SERIES']==OLD and issuer['C']['IMAGE']==C['IMAGE']
    assert issuer['receipt']('compiler',former,finish=False)==reference
    prior=io['read'](reference)
    assert prior['physical_drain'] is True and prior['schema']=='foundation-e230-stock-parent-accepted-v3'
    assert prior['role']=='compiler' and prior['unit']==unit(OLD,'compiler')
    assert prior['policy']==C['POLICY'] and prior['source']==C['BUILD']
    assert prior['binding']==ref and prior['seal']==former[2]
    assert prior['operator']==old['operator_revision'] and prior['catalog']==old['catalog']
    assert prior['parent_qualified'] is False and prior['pid1_success_cursor']
    assert prior['image']['path']==str(C['IMAGE']) and prior['prior_compiler'] is None
    check_clone(io,C,prior['prior_clone'])
    return reference


def previous(io,C,predecessor):
    series=C['SERIES']
    absent(io,series)
    if series==READ:return original(io,C,predecessor)
    assert series==SERIES and predecessor is None
    return None
