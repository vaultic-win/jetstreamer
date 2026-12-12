"""Deterministic source-only derivation from the genuine predecessor V2 fixture."""
from pathlib import Path
import ast,hashlib,json
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch266_115161723_namespace_v2')
CONTRACT=json.loads((HERE/'contract.json').read_bytes())
def render(phase):
    raw=(OLD/('fixture_'+phase+'.py')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==CONTRACT['donor_fixtures'][phase]
    s=raw.decode().replace('115161723','115167580').replace('dec12-v2','dec12-v1').replace('retained-v2','retained-v1').replace('namespace-v2','namespace-v1').replace("+'-namespace-drain-v2'","+'-namespace-drain-v1'")
    s=s.replace('snapshot verification: 6 snapshot hash(es)','snapshot verification: 7 snapshot hash(es)').replace('5 post-bootstrap checkpoint(s)','6 post-bootstrap checkpoint(s)')
    s=s.replace("RELEASE=BASE/'horizon212-91677935-controls-retained-v998-dec12-v1-native/native-roster-release.json'","RELEASE=BASE/'horizon253-delivery-controls-v1017-dec12-v1-native/native-roster-release.json'")
    s=s.replace('4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111','fe94056e8fc800869cbe84a0c8fea64aebd1bf8b55066179237f73c094cb43ca').replace('prior_failure','historical_failure')
    old="        quote=fit(*quote_args)"
    assert s.count(old)==1
    s=s.replace(old,old+"\n        check['fresh_controls'](binding,controls,bound(quote_args[0]),quote['held_ram_fit'])")
    ast.parse(s)
    return s.encode()
