"""In-memory adapter for the next report generation. This file cannot publish or sample."""
import ast
import hashlib
from pathlib import Path
import re

ROOT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
OP=ROOT/'unused-verifier-to-controls266-v1004-dec12-v1/operator/transition.py'
OP_SHA='3edf561503f998c9ebad9fbbe5be959c07649e3bb243914b4104623a8671ef65'
CUSTODY='bcde3ffa26ed7dd323be34e8cdc1b1bcb3267d55547aa07948bbd60e61de5611'
REGISTRATION='59069e235162f889ebfd4c89349137520ea6dcd5f16bd80f6ec7b0fe03c8d3b6'
EXAMPLES={
    1004:('run-v1004-current-phases-v18.py',
          'a868285670164fb31ffd2005039a876af70f07c6b0936c967f19f430b6545548',
          'b114a60f253eeff1c77d39c3f9d49d6a8279fd0c3f9f22fd944c7b6930dc031e',
          'cf28417a21c0e909e629b3ed5337d330215652ebc3b6411cfb0f666afe4d668f',
          '81f73fc3915044e95a91e573ead65154eb5c182b7d0b8205734943a1fce38177'),
    1002:('run-v1002-current-phases-v15.py','6df7f879cd91473007abcac36a454330c411b0218907dafc20e9a8084f8c0e0e',
          'd24057db5d2f495fe0e3d4ffb5100f16bafacc959a142262b8107e97fd13631a',
          '767124d96a725f642022a6b6d7b86ec3fcdec41a1aa4d271835c0e804ec41767',
          '7952f068973c139894a6da00a9a5dc151b99566a415d8afa2a340154b3096f84'),
    1003:('run-v1003-current-phases-v14.py','34d435f4e8319b5a83880b64940e3f6c9b7e0dda992a6f0885de61b8b4c1b94e',
          'b3b76f98799a5174066b55758fbe102fc80188cc1a003d6a8df751dae4ccf4d9',
          'ec871c0eec171e9adbfe76a45d63176b2991957c5c2498423925925a4a953118',
          '8c08c0f799d1b61c3d2abb6c9550752fd1d9c180d5c1ba49f09c8ca639777c53'),
}


def once(body,old,new):
    assert body.count(old)==1,old
    return body.replace(old,new)


def render(custody,phases,config,accept,review,*,installed_sha,old_name,new_name):
    """Return five source strings. The caller owns new paths, source review and execution.

    Preserve all prior evidence including the earlier E212 91671049 installation.
    Its historical role in mapping() is distinct from the newly migrated 91677935.
    """
    assert __debug__ and re.fullmatch('[0-9a-f]{64}',installed_sha) and int(installed_sha,16)>0
    assert re.fullmatch('v[0-9]+-custody-root-v3[.]py',old_name)
    assert old_name!=new_name and re.fullmatch('[a-zA-Z0-9_-]+[.]py',new_name)
    assert hashlib.sha256(custody.encode()).hexdigest()==CUSTODY
    begin=custody.index('def retained212_changes():')
    end=custody.index('def mapping(',begin)
    helper=f'''def retained212_changes():
    # The old E230 adapter was bound to E212's original verifier at its old
    # location. The new helper checks that original archived inode, SHA and
    # complete old proof, then checks the new actor and exact E212 installation.
    import hashlib,runpy
    p=Path({str(OP)!r})
    st=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
    assert hashlib.sha256(p.read_bytes()).hexdigest()=={OP_SHA!r}
    receipt=dict(path=str(p.parent.parent/'212/installed.json'),sha256={installed_sha!r})
    moves,updates=runpy.run_path(str(p))['report'](receipt)
    assert set(updates)=={{'230','212'}} and updates['212'][0]==receipt
    return moves,updates

'''
    custody=custody[:begin]+helper+custody[end:]
    custody=once(custody,'    i.update({e:items[0] for e,items in evidence.items()})',
                 """    assert registrations['212']['sha256']=="""+repr(REGISTRATION)+"""
    # Keep the old 91671049 installation in i. The new one is additive.
    assert i['212']['sha256']=='5c9300fa84e8fff4db021ecfee200faf2c81c61d86dffec2de99fd543c800e11'
    i.update({e:items[0] for e,items in evidence.items() if e!='212'})""")
    # E212 is populated by the original 91671049 path well after the old
    # E230 row. Preserve that ordering so the prior installation stays included.
    phases=once(phases,'        x["evidence_additions"][key].extend(refs)',
                '        if key!="212":x["evidence_additions"][key].extend(refs)')
    mark="    for key,items in x.get('evidence_additions',{}).items():"
    phases=once(phases,mark,"""    assert bound(extra_refs['212'][0])['registration']==reg212
    assert extra_custody['remap'](bound(t212)['private_verification_installed'],extra_moves)==extra_refs['212'][2]
    assert extra_custody['remap'](bound(h212)['scope'],extra_moves)==extra_refs['212'][3]
    x['evidence_additions']['212']=custody['remap'](x['evidence_additions']['212'],moves)
    x['evidence_additions']['212'].extend(extra_refs['212'])
"""+mark)
    # This also covers a configuration loaded without phase overrides.
    mark="        if field in config:config[field]=archive['remap'](config[field],records)"
    config=once(config,mark,mark+"""
    changed,delivery_evidence=archive['retained212_changes']()
    assert all(records[key]==value for key,value in changed.items())
    row=config.setdefault('evidence_additions',{}).setdefault('212',[])
    for item in delivery_evidence['212']:
        if item not in row:row.append(item)""")
    result=[custody]
    for source,count in ((phases,2),(config,1),(accept,1),(review,1)):
        assert source.count(old_name)==count and new_name not in source
        result.append(source.replace(old_name,new_name))
    for item in result:ast.parse(item)
    return tuple(result)


def fixture(version):
    """Read the specified control programs as data. Never run a report."""
    config_id,accept_id,review_id={1002:(2,10,12),1003:(2,9,12),1004:(3,11,15)}[version]
    phases,ps,cs,ns,rs=EXAMPLES[version]
    def original(name,digest):
        p=ROOT/name
        data=p.read_bytes()
        assert p.resolve()==p and hashlib.sha256(data).hexdigest()==digest
        return data.decode()
    name=f'v{version}-custody-root-v3.py'
    return (original(name,CUSTODY),original(phases,ps),original(f'reporting-config-v{version}-v{config_id}.py',cs),
            original(f'accept-native-v{version}-v{accept_id}.py',ns),
            original(f'v{version}-review-v{review_id}.py',rs))


if __name__=='__main__':
    for version in EXAMPLES:
        render(*fixture(version),installed_sha='f'*64,old_name=f'v{version}-custody-root-v3.py',
               new_name='synthetic-custody-root-after-delivery.py')
    print('Three in-memory reporting adaptations parsed. No control file was written or executed.')
