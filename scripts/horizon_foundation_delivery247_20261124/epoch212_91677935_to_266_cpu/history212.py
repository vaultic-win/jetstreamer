"""Reproduce the installed E266 verifier from its original and intermediate controls.

The original, preceding and candidate packages use different directories. Only
the canonical path ever participates in an actual systemd dispatch.
"""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import runpy
import stat

if not __debug__:
    raise SystemExit("Assertions must be enabled")

ROOT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-controls266-v1004-dec12-v1')
PINS={
  "capacity266.py": "77987bcca721a6e2019354738bfecf834b9081712d181666f936eddfea9b94b4",
  "compatibility.py": "61866f0ca297a7497dbacdb59a54fd6649e34e0a3153e9d51b6d8916e5fd09f6",
  "controls266.py": "0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723",
  "delivery_pair.py": "3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553",
  "legacy230.py": "3a966f761cf456eb343016c7c254d7804fab749970119a06e7f095d259dd92d6",
  "pipeline_proof.py": "c7fea446059d54cc203653e242503aebbe777c7e3d077b47b507b698c0e08c8e",
  "prior.json": "f264915dcd1f4f45b648bce61fc8b7312be03d1e30d53175545d080b4ad3daa9",
  "transition.py": "3edf561503f998c9ebad9fbbe5be959c07649e3bb243914b4104623a8671ef65"
}
FIXED=[
  {
    "ctime_ns": 1797088318573041642,
    "device": 66305,
    "gid": 0,
    "inode": 43473145,
    "mode": 256,
    "mtime_ns": 1797088318573041642,
    "ref": {
      "path": "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-controls266-v1004-dec12-v1/212/installed.json",
      "sha256": "e10cadfdec1648d172b8c0e666afc5ed72ed22856ba54c10cfc68129b327d7bd"
    },
    "size": 33694
  },
  {
    "ctime_ns": 1797088272718129883,
    "device": 66305,
    "gid": 0,
    "inode": 43473144,
    "mode": 256,
    "mtime_ns": 1797088272718001418,
    "ref": {
      "path": "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-controls266-v1004-dec12-v1/212/prepared.json",
      "sha256": "f550bc26371618ac181e9bc95f1b10c450edd4d3e622a381dd40ed8ad3d2799d"
    },
    "size": 49988
  },
  {
    "ctime_ns": 1797088316740865471,
    "device": 66305,
    "gid": 0,
    "inode": 71562035,
    "mode": 256,
    "mtime_ns": 1797088316740865471,
    "ref": {
      "path": "/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1/dispatch-release-79838495b42a57c1eb59773d8f5913117cd4e5273fa9c003462edc302976ca90.json",
      "sha256": "79838495b42a57c1eb59773d8f5913117cd4e5273fa9c003462edc302976ca90"
    },
    "size": 3379
  }
]


def checked():
    for name,digest in PINS.items():
        path=ROOT/'operator'/name
        st=path.lstat()
        assert path.resolve(strict=True)==path and stat.S_ISREG(st.st_mode)
        assert st.st_uid==st.st_gid==0 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o400
        assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    return SimpleNamespace(**runpy.run_path(str(ROOT/'operator/transition.py')))


T=checked()
C=T.C
INSTALLED=FIXED[0]['ref']
SUMMARY_DIGEST=T.L.SUMMARY_DIGEST


def records():
    for row in FIXED:
        assert C.entry(row['ref']['path'])==row
    proof=C.bound(INSTALLED)
    assert proof['prepared']==FIXED[1]['ref'] and proof['release']==FIXED[2]['ref']
    assert proof['pair']['native_release']==C.N.NATIVE
    assert proof['pair']['handoff']==C.N.ACCEPTED['native']
    assert proof['pair']['checked_source']=='de7851c81579b5928e38b3fb3b5a6f9a97b32c65'
    prep=C.bound(proof['prepared'])
    assert prep['pair']==proof['pair']
    return proof,prep


def prior(epoch):
    original,state,runtime,archive,dest,_=C.paths(epoch)
    proof,d=records()
    assert proof['old_directory']==str(archive)
    assert d['original']==original['members']
    assert set(d['staged'])==set(d['original']) and len(d['staged'])==7
    members={}
    for name,item in d['staged'].items():
        assert item['ref']['path']==str(dest/name)
        members[name]=item|dict(ref=C.pin(state/name,item['ref']['sha256']))
    assert members['dispatch-scope.json']['ref']==proof['scope']
    assert members['installation.json']['ref']==proof['installation']
    assert members['deployment-seal-receipt.json']['ref']==proof['new_seal']
    assert len({(item['device'],item['inode']) for item in [*members.values(),*d['original'].values()]})==14
    return original|dict(members=members,protected=original['protected']+FIXED)


def custody(policy,location):
    model,state,runtime,archive,dest,_=policy.paths(212)
    assert location in (state,archive,dest)
    first=Path(C.paths(212)[3])
    assert first not in (location,state,archive,dest)
    proof,d=records()
    assert d['original_directory']==T.directory(first,0o555)
    assert d['staged_directory']==T.directory(location,0o555)
    for package,rows in ((first,d['original']),(location,d['staged'])):
        for row in rows.values():
            C.relocated(row,package)
    C.preserved(model)
    return first,proof,d


def history(policy,location):
    first,_,_=custody(policy,location)
    # E230 was installed against the pre-E266 generation. Its own reader
    # revalidates that exact generation at its FIRST archived location.
    return T.L.history(C,first)


def reproduce(policy,location):
    first,proof,d=custody(policy,location)
    pair=proof['pair']
    assert pair==C.accepted_pair(pair['handoff']['sha256'],historical=pair['checked_source'])
    old,middle,raw=T.generation(212,pair,first)
    T.validate_prepared(212,d,pair,old,middle,raw,first,location)
    T.check_history(212,old,proof)
    assert proof['after_reload']==d['actor_precheck']
    assert proof['after_reload']==T.check_actor(runpy.run_path(str(location/'verify-private.py')),
                                               proof['after_reload']['reader_plan'],212,pair,old,middle)
    assert proof['old_installation']==C.ref(first/'installation.json')
    assert proof['old_scope']==C.ref(first/'dispatch-scope.json')
    original={n:row['ref'] for n,row in policy.prior(212)['members'].items()}
    assert proof['new_seal']==original['deployment-seal-receipt.json']
    for key,name in (('scope','dispatch-scope.json'),('installation','installation.json')):
        assert proof[key]==d[key]==original[name]
        assert middle[key]==C.bound(C.ref(location/name))
    assert C.bound(proof['release'])==middle['release']
    assert proof['release']==d['release']==middle['scope']['roster_release']
    assert middle['release']['verification_donor_predecessor']==old['scope']['roster_release']
    assert middle['installation']['producer_release']==old['scope']['roster_release']
    assert middle['scope']['actor']==old['scope']['actor']
    return old|dict(original=original,location=location,installed=middle['installation'],
                    scope=middle['scope'],release=middle['release'])


def previous_moves(policy,location):
    first,proof,d=custody(policy,location)
    moves={}
    for name,row in d['original'].items():
        former=row['ref']
        target=C.relocated(row,first)
        if d['staged'][name]['ref']['sha256']!=former['sha256']:
            moves[tuple(sorted(former.items()))]=target
        else:
            assert C.ref(Path(policy.prior(212)['package'])/name)==former
    assert len(moves)==5
    return moves,proof


def report(policy,moves,rows):
    """Keep the watcher references at offsets 2/3, including both earlier installs."""
    location=policy.paths(212)[3]
    legacy,legacy_rows=history(policy,location)
    earlier,proof=previous_moves(policy,location)
    assert len(legacy)==len(moves)==len(earlier)==5 and len(legacy_rows)==13
    all_moves=legacy|earlier|moves
    assert len(all_moves)==15
    def remap(ref):
        return all_moves.get(tuple(sorted(ref.items())),ref)
    assert remap(proof['installation'])==rows[2] and remap(proof['scope'])==rows[3]
    original=C.bound(proof['release'])['verification_donor_predecessor']
    # Latest installation, preparation, original installation and original scope.
    # Then the intermediate installation and scope, and all three releases.
    result=rows[:2]+[proof['old_installation'],proof['old_scope']]+rows[2:]
    for item in (INSTALLED,proof['prepared'],remap(proof['new_seal']),proof['release'],original):
        if item not in result:result.append(item)
    assert len(result)==len({tuple(sorted(r.items())) for r in result})
    for ref in result+legacy_rows:
        assert C.ref(ref['path'])==ref
    return all_moves,{'230':legacy_rows,'212':result}
