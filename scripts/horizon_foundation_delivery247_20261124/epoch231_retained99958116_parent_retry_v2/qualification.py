"""Bind the retained E231 compiler, copy and readback to the accepted E266 roster."""
from datetime import datetime
import hashlib
import os
from pathlib import Path
import runpy
import stat
import subprocess
import time

if not __debug__:
    raise SystemExit("Assertions must be enabled")
HERE = Path(__file__).resolve().parent
PACKAGE = "epoch231_retained99958116_parent_retry_v2"
DONOR = "epoch227_98265248_startup_v5_aftereof5_post264failure"
ORIGIN = "86dd920fd1167a10b3546a801f35eb10e43dca08"
CHECKOUT = HERE.name == PACKAGE
HELPERS = HERE.with_name(DONOR) if CHECKOUT else HERE
FILES = {
    "account_controller.py": "c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c",
    "active212.py": "ca64273a646ff36cf8bdb2f5ef45f173878c90fdc0175ccb1a567b71d088ae57",
    "current266.py": "4bd41da7797ccbe758bff8f0f4e2d3ba27e02402b1ef2cab6f63227ee3e5e045",
    "current266_gate.py": "8c951da7631e1a5cc3f5ee06af63ddf4c68df8eb62a6cffe5ca037d73a94ea35",
    "dispatch.py": "1cffec7d9df25a3fca6958e353b35cd328009da54e3089b8dd1200d057266d68",
    "epoch227.py": "4202df05a2049bc96e96d1b5248f94b9ce0ce76f09edddf17ed09b8913e53818",
    "fit.py": "35ee257329e087bcf160bde6f31ccf048aa1558bc41ee6ea2dcdfaa0207e444d",
    "incident.py": "ae9bc3285f67a2ae705fcafe451be2d2e9008cf8ff9eb0733e9a30b15da58eea",
    "joint.py": "0c5f4c1949adf0199c104d2952fae07c2301f7ddb3b4e0304fb2a9809d67a7f3",
    "post264.py": "ff66e328e9603f79bcf871567d1f56d62f62a64b736853ed1cd9a6e7737c688a",
    "pricing.py": "977dafc2908d636e8ff8debade5c863889b932ad74de74ad291df0b5d6c94685",
    "qualified_release.py": "a681a9aeb210502264729db86be130ed7b83c1f3f925572c88bebb72b7611068",
    "retry_account_controller.py": "714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a",
    "retry_account_controller_v1.py": "c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c",
    "retry_dispatch.py": "a4661020177da9634f6e648485c1b485e54afd6de03b9bf91039ce0721227cb8",
    "retry_source_gate.py": "c6ff012b85755f06d15cfaeb364bb89a7fc0382a28ccd1a5e16570143c7cf2df",
    "retry_transition.py": "d9dc88b5e047adfde0801afe998d2c830e7969a770e8a6426b16d1574d2ca4f8",
    "source_gate.py": "d9b562a01bda76ff3df162054902712ef6e3dc76f7ef13966219f9904aa0095a",
    "source_proof.py": "63c95bcf2aa9078bad22f10736d9edb9716f52657b482849561b1e0271643fd3",
    "staged253.py": "a35a87fc72babe5e44bbd9d4ea5acad194d77fae8ca5fc9539e292b2870cd045",
    "transition.py": "6f868f2cfc451ed35be3c3a5c69b082ec02063388c909c7eb56ed378ecd62b74",
    "transition_runner.py": "5f53756b234a9118015df81b73b8aec520870cf346d46cd5686716c5eeb560d8"
}
CPUS = {16, 17}
SIZE = 12 << 30
EVIDENCE = 256 << 20
FIRST = {
    'path': '/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1045/completion.json',
    'sha256': 'd1040b465ddb57efcfda7b6761bcb31e4ea2120ca1f337b2f530db62e854b658',
}
DIRECTORIES = {
    'copy': Path('/var/lib/jetstreamer/horizon231-99958116-parent-cargo-clone-dec13-v2'),
    'build': Path('/var/lib/jetstreamer/horizon231-99958116-retained-parent-build-dec13-v2'),
}
DIRECTORIES['readback'] = DIRECTORIES['build']
WINDOWS = {'copy': (360, 90), 'build': (900, 180), 'readback': (180, 0)}


def sources():
    return {name: (HERE if name in ('pricing.py','current266.py') else HELPERS) / name for name in FILES}


def checked_sources():
    paths = sources()
    for name, path in paths.items():
        meta = path.lstat()
        assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == FILES[name], name
        if not CHECKOUT:
            assert meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222
    return paths


def public_sources(root, tip):
    assert CHECKOUT and HERE.parents[2] == root
    def git(*args):
        return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(root),
                                        '-C',str(root),*args])
    git('merge-base','--is-ancestor',ORIGIN,tip)
    paths = checked_sources()
    for name, path in paths.items():
        raw = git('show', ORIGIN + ':' + str((HELPERS/name).relative_to(root)))
        if name == 'pricing.py':
            assert raw.count(b'CPUS={38,44}') == 1
            raw = raw.replace(b'CPUS={38,44}',b'CPUS={16,17}')
        if name == 'current266.py':
            marker = b'HERE=Path(__file__).resolve().parent'
            old = b"assert census['verification_handoffs'][H['VERIFIER']]==LAUNCH264"
            assert raw.count(marker) == raw.count(old) == 1
            raw = raw.replace(marker,marker+b'\n'+b"if HERE.name=='epoch231_retained99958116_parent_retry_v2':HERE=HERE.with_name('epoch227_98265248_startup_v5_aftereof5_post264failure')").replace(old,b"assert census['verification_handoffs'][H['VERIFIER']]==ADMISSION264")
        assert raw == path.read_bytes() == git('show', tip+':'+str(path.relative_to(root))), name
    return paths


J = runpy.run_path(str(checked_sources()['current266.py']))
F = runpy.run_path(str(HELPERS/'fit.py'))
RELEASE = J['RELEASE']
assert RELEASE['sha256'] == '151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30'
assert CHECKOUT or J['P']['CPUS'] == CPUS


def binding(read):
    previous = read(read(J['HISTORY'])['configuration'])['joint_91692166']['activation']
    args = [previous[k]['sha256'] for k in J['A']['KEYS']]
    prior = dict(schema='foundation-227-eof5-joint-controls-binding-v2',
                 activation=J['A']['arguments'](*args),release=J['G']['PRIOR_RELEASE'])
    return J['checked'](J['binding'](prior))


def report_history(report, read):
    version = J['J']['report_lineage'](report,read)
    assert version >= 1045
    first = report
    for _ in range(version,1045,-1):
        first = read(read(first)['configuration'])['previous_completion']
    assert first == FIRST
    return version


def trusted(path):
    p = Path(path)
    s = p.lstat()
    assert p.resolve(strict=True) == p and s.st_uid == 0 and s.st_nlink == 1
    assert stat.S_ISREG(s.st_mode) and not s.st_mode & 0o222 and 0 < s.st_size <= 512 << 20
    with p.open('rb') as f:
        sha = hashlib.file_digest(f,'sha256').hexdigest()
    assert p.lstat() == s
    return dict(path=str(p),sha256=sha)


def native(reference, read, _ref, success):
    assert reference == RELEASE
    release = read(reference)
    assert release['schema']=='foundation-private-verification-roster-release-v1'
    assert release['producer_admitted'] is release['publication_authorized'] is False
    assert release['build'] == J['BUILDS']['native']
    build = read(release['build'])
    assert release['roster'] == build['artifact'] == trusted(build['artifact']['path'])
    assert release['source_revision'] == build['source_revision'] == J['G']['PRIVATE']
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    launch = read(build['launch'])
    assert launch['owner']['InvocationID'] == build['invocation_id']
    success(read(launch['admission'])['unit'],build['invocation_id'],build['pid1_success'],J['I']['BOOT'])
    return release


def review(report, root, common):
    read = common['bound']
    version = report_history(report, read)
    pair = J['validate'](binding(read),report,root,read,trusted,common['success'])
    assert pair['version'] == version
    assert pair['scope_bindings']['roster_release'] == RELEASE
    assert pair['roster'] == read(RELEASE)['roster']
    assert pair['publication_authorized'] is False
    return pair


def window(role, pair, now):
    seconds, headroom = WINDOWS[role]
    deadline = datetime.fromisoformat(pair['deadline'].replace('Z','+00:00')).timestamp()
    assert deadline-1800 <= now < deadline-seconds-headroom, 'insufficient report window'
    return deadline


def budget(role, kit, allocation=0):
    assert type(allocation) is int and kit == DIRECTORIES[role]
    if role == 'build':
        assert 0 < allocation <= SIZE
        return 28 << 30, SIZE-allocation+EVIDENCE
    assert allocation == 0
    return 1 << 30, EVIDENCE+(SIZE if role=='copy' else 0)


def fit(role, kit, basis, review_pair, report, common, allocation=0):
    assert not CHECKOUT and HERE == kit/'controls'
    assert common['CONTROL'] == DIRECTORIES['build']/'controls'
    assert common['CLONE'] == DIRECTORIES['copy']
    assert review_pair['report'] == report and review_pair['scope_bindings']['roster_release'] == RELEASE
    window(role,review_pair,time.time())
    J['J']['fresh'](basis,time.time())
    ram,disk = budget(role,kit,allocation)
    result = F['live'](basis,kit,CPUS,ram,disk)
    J['check_fit'](basis,result,report,common['bound'],CPUS,ram,disk,review_pair,common['props'])
    assert result['registered_controller_227'] is None
    window(role,review_pair,time.time())
    return dict(result,control_pair=review_pair,phase=role,admission_release=RELEASE)


def census(release, folder, common):
    import json
    assert release == common['bound'](RELEASE)
    raw = common['run'](release['roster']['path'],folder,'--active-census-ready-226')
    reference = J['G']['exact'](json.loads(raw),folder/'roster.json')
    return reference,common['bound'](reference)
