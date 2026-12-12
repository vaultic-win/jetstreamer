"""Additive v2 placement; preserves the installed v1 and requires a new native build."""
from pathlib import Path
import ast
import hashlib
import runpy

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
R = runpy.run_path(str(HERE.parent/'review/render.py'))
OLD = R['KIT']
KIT = OLD.with_name('horizon264-114149276-original-reference-review-dec12-v2')
PARENT = TREE/'scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_parent'
OLD_BUILD = dict(path=str(OLD/'control/build/accepted.json'), sha256='371ea252351f7ead4bf2b19a83805720c76b5b3d4c2310d3b1c1f22b3ed42762')
OLD_MANIFEST = dict(path=str(OLD/'manifest.json'), sha256='76945500105935b172349fa4a72e1674809dc8ed81b12bb1d506d5667377c3f9')
OBSERVATION_FIXTURE = dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v997/completion.json', sha256='d4cc3bd8e83e82d1fc8375dee8600b976fa3663de0590104587fe785b78da9dc')
NATIVE_RELEASE = dict(path='/var/lib/jetstreamer/horizon229-98989414-controls-fifth-v995-dec12-v2-native/native-roster-release.json', sha256='df8dc070cc9362775031b3649d801dcd6c64d3b3fed6432ac7e48d09fd6a96aa')
UNIT_OLD = 'qa-foundation-264-114149276-original-reference-proof-dec12-v1.service'
UNIT_NEW = 'qa-foundation-264-114149276-original-reference-proof-dec12-v2.service'
EXTRA = ('qualified_release.py', 'fit.py', 'placement.py')
one = R['once']


def original():
    donor = {name:(HERE.parent/('qualification' if name.endswith('.py') else 'src')/name).read_bytes() for name in R['DONOR_HASHES']}
    return R['render'](donor)


def render(activation=None):
    old = original(); out = dict(old)
    out['driver.rs'] = one(one(old['driver.rs'], str(OLD), str(KIT)), UNIT_OLD, UNIT_NEW)
    out['scan.rs'] = one(old['scan.rs'], UNIT_OLD, UNIT_NEW)
    co = one(old['common.py'], OLD.name, KIT.name)
    co = one(co, "DONOR = V / 'horizon266-115155416-controls-union-v989-dec12-v1-native'", "DONOR = V / 'horizon229-98989414-controls-fifth-v995-dec12-v2-native'")
    co = one(co, "BASE_RELEASE = '3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab'", "BASE_RELEASE = '"+NATIVE_RELEASE['sha256']+"'")
    co = one(co, "BASE_INPUTS = '23927f1463d7f20d97a8caa7db24f5d36def1b79bcc476a185662bb380814200'", "BASE_INPUTS = 'af3ca3cb6914ae8e84b45ee029ba0e4a75f9bea18d9171efe639317bdde1298d'")
    co = one(co, "BASE_REV = '858a99b973d3084c4d18d2eef6c37423a328cae6'", "BASE_REV = '48e3ba8738abc5c39997f20d71fbb4e1d33263cf'")
    co = one(co, "PROJECT_SHA = '8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab'", "PROJECT_SHA = '2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'")
    co = one(co, 'CPUS = {32,33}', 'CPUS = {20,21}')
    co = one(co, "+'-dec12-v1.service'", "+'-dec12-v2.service'")
    co = one(co, 'CONTROLS = '+repr(R['CONTROLS']), 'CONTROLS = '+repr(R['CONTROLS']+EXTRA))
    a = co.index('def selections('); b = co.index('def compiler_vectors(', a)
    co = one(co, co[a:b], "def selections(release_ref,report_ref):\n    return runpy.run_path(str(KIT/'placement.py'))['selections'](globals(),release_ref,report_ref)\n\n")
    out['common.py'] = co
    admit = old['admit.py']
    admit = one(admit, "    a=ap.parse_args();", "    ap.add_argument('--compiler-release',nargs=2,required=True)\n    a=ap.parse_args();")
    admit = one(admit, "    selection=C['selections']", "    placement=runpy.run_path(str(kit/'placement.py'))\n    compiler_release=placement['turnover'](C,row(a.compiler_release))\n    selection=C['selections']")
    start = admit.index("        fitter=C['read_module']"); end = admit.index('        assert time.time()+duration+90', start)
    admit = one(admit, admit[start:end], """        assert placement['turnover'](C,compiler_release)==compiler_release
        fit=runpy.run_path(str(kit/'fit.py'))['live'](basis,kit,C['CPUS'],C['RAM'],C['DISK'],row(a.release))
        assert fit['registered_controller_227'] is None
        assert fit['cpus']==[20,21] and fit['siblings']==[84,85] and 'held_and_auxiliary_ram_bytes' in fit
""")
    admit = one(admit, "dict(phase=phase,unit=unit,actor=", "dict(compiler_release=compiler_release,phase=phase,unit=unit,actor=")
    admit = admit.replace("'AllowedCPUs=32-33'", "'AllowedCPUs=20-21'").replace("'CPUAffinity=32-33'", "'CPUAffinity=20-21'")
    admit = one(admit, "own['AllowedCPUs']=='32-33'", "own['AllowedCPUs']=='20-21'")
    admit = one(admit, "        C['call']('systemd-run'", "        assert placement['turnover'](C,compiler_release)==compiler_release\n        C['call']('systemd-run'")
    out['admit.py'] = admit
    actor = one(old['actor.py'], "    m=C['config']()", "    assert C['runpy'].run_path(str(kit/'placement.py'))['turnover'](C,ad['compiler_release'])==ad['compiler_release']\n    m=C['config']()")
    out['actor.py'] = one(actor, "evidence=dict(sandbox_role=", "evidence=dict(compiler_release=ad['compiler_release'],sandbox_role=")
    finish = one(old['finish.py'], "    ad=C['bound'](result['admission'])", "    ad=C['bound'](result['admission'])\n    assert result['compiler_release']==ad['compiler_release']")
    out['finish.py'] = one(finish, "accepted=dict(result=", "accepted=dict(compiler_release=result['compiler_release'],result=")
    for name in ('qualified_release.py', 'fit.py'):
        out[name] = (PARENT/name).read_text()
    if activation is not None:
        A=runpy.run_path(str(HERE/'activation.py'))
        A['validate'](activation)
        out['qualified_release.py']=A['qualified_source'](out['qualified_release.py'],activation)
        out['fit.py']=one(out['fit.py'],"ACTOR = Path(RELEASE['path']).parent/'account_controller.py'","ACTOR = Path("+repr(A['PROJECTOR'])+")")
        common=out['common.py']
        common=one(common,"DONOR = V / 'horizon229-98989414-controls-fifth-v995-dec12-v2-native'","DONOR = V / "+repr(activation['union']+'-native'))
        common=one(common,"BASE_RELEASE = '"+NATIVE_RELEASE['sha256']+"'","BASE_RELEASE = "+repr(activation['release']['sha256']))
        common=one(common,"BASE_INPUTS = 'af3ca3cb6914ae8e84b45ee029ba0e4a75f9bea18d9171efe639317bdde1298d'","BASE_INPUTS = "+repr(activation['inputs']['native']))
        common=one(common,"BASE_REV = '48e3ba8738abc5c39997f20d71fbb4e1d33263cf'","BASE_REV = "+repr(A['REVISION']))
        common=one(common,"PROJECT = DONOR / 'account_controller.py'","PROJECT = Path("+repr(A['PROJECTOR'])+")")
        out['common.py']=common
    out['placement.py'] = (HERE/'placement.py').read_text()
    for name, body in out.items():
        if name.endswith('.py'): ast.parse(body, filename=name)
    return out
