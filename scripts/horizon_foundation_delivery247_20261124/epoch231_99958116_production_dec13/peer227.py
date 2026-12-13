"""Verify both occurrence-specific E227 dispatcher links and original worker scopes."""
from pathlib import Path
import os
import stat
import re

if not __debug__:raise RuntimeError('assertions required')
V=Path('/var/lib/jetstreamer')
SYSTEM=Path('/run/systemd/system')
SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after231_229_dec13/dispatch.py'
ORIGINAL='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/verify_private.py'
ACTOR='4ff7ce5c3d3ea61ba7a4dbc971cbc5833579a03be14b3de8bd83202c1a7f6f1e'
OLD='ae564430ae15c405048e19e0aed04963173f718b1d137e2e5354d3e37af1228b'
NAMES={'poh':'verification','strict':'overlap'}
NEW=lambda stem:V/f'horizon227-98265248-private-{stem}-after231-229-dec13-v1'
PRIOR=lambda stem:V/f'horizon227-98265248-private-{stem}-v7'
INSTALL=NEW('verification')/'installation.json'


def exact(r,path):
    assert r==dict(path=str(path),sha256=r['sha256'])
    assert re.fullmatch('[a-f0-9]{64}',r['sha256']) and int(r['sha256'],16)
    return r


def metadata(reference,doc,read,qualified,controls,native,gate,cache):
    exact(reference,INSTALL)
    assert doc['schema']=='foundation-epoch227-98265248-dispatch-installed-after231-229-dec13-v1'
    assert doc['qualified_controls']==qualified and doc['native_release']==read(qualified)['scope_bindings']['roster_release']
    assert doc['worker_unchanged'] is doc['collector_unchanged'] is True
    assert doc['admission_issued'] is doc['publication_authorized'] is False
    assert native['source_hashes'][SOURCE]==ACTOR and native['source_hashes'][ORIGINAL]==OLD
    activation=controls['activation']
    assert doc['old_installation']==exact(activation['installation'],PRIOR('verification')/'installation.json')
    old=read(doc['old_installation'])
    assert old['automatic_handoff_armed'] is True
    assert set(doc['scopes'])==set(doc['seals'])==set(NAMES)
    intent=read(exact(doc['intent'],NEW('verification')/'switch-intent.json'))
    assert intent['prepared']==doc['prepared'] and intent['publication_authorized'] is False
    for name,stem in NAMES.items():
        current,prior=NEW(stem),PRIOR(stem)
        s=read(exact(doc['scopes'][name],current/'dispatch-scope.json'))
        assert s['schema']=='foundation-epoch227-98265248-dispatch-after231-229-dec13-v1' and s['phase']==name
        assert s['installation']==doc['old_installation'] and s['producer_launch']==activation['registration']
        assert s['qualified_controls']==qualified and s['native_release']==doc['native_release']
        assert s['publication_authorized'] is s['normalization_authorized'] is False
        assert exact(s['actor'],current/'verify-private.py')['sha256']==ACTOR
        assert exact(s['gate'],current/'source_gate.py')['sha256']==gate
        assert exact(s['cache'],current/'source_cache.py')['sha256']==cache
        assert s['worker_scope']==exact(old['scopes'][name],prior/'dispatch-scope.json')
        worker=read(s['worker_scope'])
        assert s['worker_actor']==worker['actor'] and exact(worker['actor'],prior/'verify-private.py')['sha256']==OLD
        assert worker['producer_launch']==s['producer_launch']
        assert (s['handback_unit'],s['collection_unit'],s['worker_unit'])==(
            f'foundation-227-98265248-private-{stem}-dispatch-v7.service',
            f'foundation-227-98265248-private-{stem}-collect-v7.service',
            f'qa-foundation-227-98265248-private-{stem}-v7.service')
        for k in ('handback_unit','collection_unit','worker_unit'):assert s[k]==worker[k]
        dispatch,collect=s['handback_unit'],s['collection_unit']
        assert doc['units'][collect]==exact(old['units'][collect],prior/collect)
        exact(doc['units'][dispatch],current/dispatch)
        exact(doc['seals'][name],current/'deployment-seal-receipt.json')
        links=intent['links'][name]
        assert links['previous']['target']==str(prior/dispatch) and links['replacement']['target']==str(current/dispatch)
        assert links['collector']['target']==str(prior/collect)
        assert links['retained_path']==str(SYSTEM/('.'+dispatch+'.before-after231-229-'+doc['prepared']['sha256']))
    return intent


def checked_link(path,row):
    p=Path(path);s=p.lstat()
    assert stat.S_ISLNK(s.st_mode) and s.st_uid==s.st_gid==0 and s.st_nlink==1
    assert row==dict(target=os.readlink(p),device=s.st_dev,inode=s.st_ino)
    assert p.resolve(strict=True)==Path(row['target']) and p.lstat()==s


def installed(io,qualified,controls,native,gate,cache):
    ref,read=io['ref'],io['read']
    reference=ref(INSTALL);doc=read(reference)
    intent=metadata(reference,doc,read,qualified,controls,native,gate,cache)
    for name,stem in NAMES.items():
        links=intent['links'][name];s=read(doc['scopes'][name])
        checked_link(links['retained_path'],links['previous'])
        for item in [s['actor'],s['gate'],s['cache'],s['worker_actor'],s['worker_scope'],doc['seals'][name],*s['old_members']]:
            assert ref(item['path'])==item
        for key,entry in [('handback_unit','replacement'),('collection_unit','collector')]:
            unit=s[key]
            checked_link(SYSTEM/unit,links[entry])
            assert ref(doc['units'][unit]['path'])==doc['units'][unit]
            row=io['props'](unit,['LoadState','ActiveState','Id','Job','FragmentPath','DropInPaths','NeedDaemonReload','ExecStart'])
            assert row['Id']==unit and row['LoadState']=='loaded' and row['ActiveState']=='inactive' and not row['Job']
            assert row['NeedDaemonReload']=='no' and not row['DropInPaths'] and io['closed'](unit)
            assert Path(row['FragmentPath']).resolve(strict=True)==Path(links[entry]['target'])
            if key=='handback_unit':
                assert s['actor']['path'] in row['ExecStart'] and doc['scopes'][name]['sha256'] in row['ExecStart']
            else:assert s['worker_actor']['path'] in row['ExecStart']
        assert not os.path.lexists(PRIOR(stem)/'admission.json')
    assert ref(INSTALL)==reference
    return reference
