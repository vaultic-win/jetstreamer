"""Cross-check both switched dispatchers and the single paired delivery control set.

This reader emits only the bound references. It does not claim a current
resource fit, start any service, or read credentials.
"""
from pathlib import Path
import argparse
import json
import os
import runpy

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE.with_name('epoch256_recovery_compilers_v1')/'qualify.py'))
S=Q['S']
ROUTES={epoch:runpy.run_path(str(HERE/f'transition{epoch}.py'))['operator'] for epoch in (212,266)}
SUBMIT=runpy.run_path(str(HERE/'submit.py'))


def pair(controls,actual,report):
    assert set(report)==set(actual)=={212,266}
    assert set(controls)==S['KEYS']
    for epoch,route in ROUTES.items():
        proof=report[epoch]
        actor=route['A']
        refs=proof['additive_references']
        assert proof['schema']==route['SCHEMA']+'-report-v1'
        assert proof['installed_only'] is True and proof['publication_authorized'] is False
        assert refs['verified_installation']==actual[epoch]
        assert refs['watcher']==route['WATCHER'] and refs['registration']==route['REGISTRATION']
        assert refs['worker_scope']==route['ORIGINAL'] and refs['prior_installation']==route['PREVIOUS_REF']
        assert proof['controls']==controls
        assert refs['worker_collector']['sha256']==actor.COLLECTOR
        assert set(proof['managers'])=={actor.DISPATCH,actor.COLLECTION}
        assert (refs['worker_collector']==controls['collector'])==(epoch==266)
    assert report[212]['additive_references']['qualified_controls']==report[266]['additive_references']['qualified_controls']
    return report[212]['additive_references']['qualified_controls']


def review(qualified,first,second):
    assert __debug__ and os.geteuid()==0
    tip=Q['origin']()
    assert Q['simple'](Q['COMMON'])['sha256']==Q['COMMON_SHA']
    h=runpy.run_path(str(Q['COMMON']))
    actual={k:S['pin'](ROUTES[k]['NEW']/'verified-installation.json',digest)
            for k,digest in ((212,first),(266,second))}
    packet=S['pin'](S['BASE_DIR']/'qualified-controls.json',qualified)
    controls=h['bound'](packet)['scope_bindings']
    reports={e:ROUTES[e]['evidence'](h,ref['sha256']) for e,ref in actual.items()}
    assert pair(controls,actual,reports)==packet
    result=S['validate_controls'](controls,h['bound'],Q['git'],tip)
    assert Q['simple'](SUBMIT['RELEASE'])==controls['roster_release']
    assert Q['simple'](SUBMIT['FLEET'])==controls['fleet']
    assert Q['simple'](SUBMIT['ACTOR'])==result['release']['roster']
    assert Q['simple'](S['HELPER']/'accepted-build.json')==controls['access']
    assert tip==Q['origin']()
    return dict(qualified=packet,verified_installations=actual,source=result['proof'],
        release=controls['roster_release'],fleet=controls['fleet'],helper=controls['access'],
        current_fit=False,publication_authorized=False,admission_issued=False)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ('qualified','first','second'):cli.add_argument(field)
    print(json.dumps(review(**vars(cli.parse_args())),sort_keys=True))
