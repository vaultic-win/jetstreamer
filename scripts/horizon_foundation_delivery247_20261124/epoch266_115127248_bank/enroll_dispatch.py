"""Render the existing guarded worker dispatcher against the expanded native owner census."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

V=Path('/var/lib/jetstreamer')
STATE=V/'horizon266-115127248-frozen-bank-dec10-v1'
BASE=STATE/'probe.py'
NEW=STATE/'run-with-enrolled-banks.py'
SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch266_115127248_bank/enroll_dispatch.py"
RELEASE=V/'horizon-frozen-bank-probe-roster-dec10-v1/native-roster-release.json'
RELEASE_SHA="1042067ec5d3f640c805108a9ac5e8e01a7a789f8985a2fc56cada55d08ce646"
BASE_SHA="030cd4e408e25e0db3610eef4620a0c47a3a071e754e8ef105b0df5803104e54"
PEER="horizon-qualify-230-99649822-stock-frozen-bank-dec10-v1.service"
PEER_STATE=V/'horizon230-99649822-stock-frozen-bank-dec10-v1'
PEER_LAUNCH_SHA="ec02257b8339de1855985490f801b29da0641fcf63314cf105b9098b674420fd"

def image():
    data=BASE.read_bytes()
    assert hashlib.sha256(data).hexdigest()==BASE_SHA
    text=data.decode()
    release={"path":str(RELEASE),"sha256":RELEASE_SHA}
    peer={"path":str(PEER_STATE/"launch.json"),"sha256":PEER_LAUNCH_SHA}
    amendments=[
        ('assert sha(__file__)==scope["actor"]["sha256"]', 'assert ref(scope["actor"]["path"])==scope["actor"] and scope["actor"]["sha256"]=='+repr(BASE_SHA)),
        ('roster = bound(scope["native_release"])["roster"]', 'native_release = '+repr(release)+'\n    roster = bound(native_release)["roster"]'),
        ('fit = fit_candidate(scope, native_ref)', '''fit = fit_candidate(scope, native_ref)
        census = bound(native_ref)
        peer = '''+repr(peer)+'''
        assert ref(peer["path"]) == peer
        if '''+repr(PEER)+''' in census["owners"]:
            assert census["frozen_bank_probes"]['''+repr(PEER)+'''] == peer
            assert census["periodic_guards"]["230"]["producer"]["InvocationID"] == bound(peer)["owner"]["InvocationID"]
        else:
            closure = read('''+repr(str(PEER_STATE/'verified-drain.json'))+''')
            assert closure["launch"] == peer and closure["producer_drained"] and closure["guard_drained"]
        fit.update(native_release=native_release, enrolled_bank_peers=census["frozen_bank_probes"], dispatcher=ref(__file__))'''),
        ('"/usr/bin/python3", "-IB", __file__, "worker", path, digest', '"/usr/bin/python3", "-IB", scope["actor"]["path"], "worker", path, digest'),
    ]
    for old, new in amendments:
        assert text.count(old)==1
        text=text.replace(old,new)
    return text.encode()

def main():
    repo="/home/ubuntu/workspace/jetstreamer"
    args=["git","-c","safe.directory="+repo,"-C",repo]
    assert os.getuid()==0 and __debug__ and len(sys.argv)==2
    rev=sys.argv[1]
    subprocess.run([*args,"merge-base","--is-ancestor",rev,"origin/account-updates"],check=True)
    assert subprocess.check_output([*args,"show",rev+":"+SOURCE]) == Path(__file__).read_bytes()
    assert subprocess.check_output([*args,"show","origin/account-updates:"+SOURCE]) == Path(__file__).read_bytes()
    assert hashlib.sha256(RELEASE.read_bytes()).hexdigest()==RELEASE_SHA
    assert json.loads(RELEASE.read_bytes())["source_revision"] == "1eca7cf50c916aec1b67826680284feeb31aeff7"
    assert NEW.parent.resolve()==STATE and STATE.stat().st_uid==0 and not STATE.stat().st_mode&0o022
    blob=image()
    if NEW.exists():
        assert NEW.resolve()==NEW and NEW.stat().st_uid==0 and not NEW.stat().st_mode&0o222 and NEW.read_bytes()==blob
    else:
        with NamedTemporaryFile(dir=STATE) as out:
            out.write(blob);out.flush();os.fsync(out.fileno());os.fchmod(out.fileno(),0o500)
            os.link(out.name,NEW)
    print(json.dumps({"path":str(NEW),"sha256":hashlib.sha256(blob).hexdigest()}))

if __name__=="__main__":
    main()
