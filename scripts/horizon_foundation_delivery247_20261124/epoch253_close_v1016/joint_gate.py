"""Bound V3 controls and E212 fitter, with the sole four-core candidate change."""
import hashlib
import json
from pathlib import Path
import runpy
import stat
import time

if not __debug__:
    raise SystemExit("Assertions required")

V = Path("/var/lib/jetstreamer")
CPUS = {20, 21, 22, 23}
PARENT = V / "horizon212-91685157-parent-build-dec12-v1/controls"
SUPPORT = {
    "qualified_release.py": "a1868bae5221b2702226d544c4ca62fed85e25fcebefd66a98969a37560956fa",
    "fit.py": "1cc69866c63d20577758ebef6aafa4abc90c1399bb0ef6525b5c03b859c38a7e",
    "common.py": "b1b8e8ffa304a676d75b30c8b616a8a7a67f628f116f03eb70390e55e056f50e",
    "joint_pair.py": "a186ff447aeeac9480afbc02b65efa934692a12dfd4af2566d8585f62798601f",
}
V3 = (
    "97c6e60b674ea9de8db8637caaa9c914d41696a6a992192a18ed0227ff770e18",
    "1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33",
    "6fd64753846f00f42331ddfbebc27e3d4243bc26d6f3b9e76d59f4549db58cee",
    "849e62dbc868a737d73cfa2c35c1ec774a8d6bc5fd3f1e5543315bbc2a77f387",
    "e4f2a7038040222c93884ad4fdd8974972ffb82e7b0811625675b212dc538458",
    "d8c4addff20c8b5ecaa12d08310fa4a67a34f5ea5c33bde2dbeb1c33371f642c",
    "5c4ef3b377de25474888fc91d5b8d0bb8a57d91a3b8cc6c54e053ed6eb2ed67b",
)
CONTROLLER = "qa-227-checkpoint-98257605-retained-controller-v1.service"


def support():
    for name, expected in SUPPORT.items():
        path = PARENT / name
        m = path.lstat()
        assert path.resolve(strict=True) == path and stat.S_ISREG(m.st_mode)
        assert m.st_uid == 0 and m.st_nlink == 1 and not m.st_mode & 0o222
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, name
    q = runpy.run_path(str(PARENT / "qualified_release.py"))
    m = runpy.run_path(str(PARENT / "common.py"))
    f = runpy.run_path(str(PARENT / "fit.py"))
    assert q["J"].CONTROLLER == CONTROLLER and q["PAIRS"]["joint_pair.py"][1] == SUPPORT["joint_pair.py"]
    return q, m, f


def sources(tree):
    q, m, _ = support()
    refs = q["arguments"](*V3)
    proof = q["current_sources"](tree, refs, m["bound"], m["ref"], m["success"])
    assert q["references"](proof) == refs
    return proof


def window(report, duration):
    q, m, _ = support()
    deadline = q["report"](report, q["arguments"](*V3), m["bound"])
    assert duration == 180 and time.time()+duration+90 < q["timestamp"](deadline)
    return deadline


def live(census, kit, cpus, ram, disk, report):
    q, m, f = support()
    assert cpus == CPUS and ram == 4 << 30 and disk == 512 << 20
    assert kit == V / "horizon253-terminal-build-dec12-v1"
    # The original V3 quote cannot price the corrected E264 watcher.
    assert not census.get("active_hourly_264_registration") and "264" not in census["periodic_guards"]
    q["report"](report, q["arguments"](*V3), m["bound"])
    adapter = f["verified"](f["ACTOR"], "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994")
    fitter = f["verified"](f["FITTER"], "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8")
    fitter["live"].__globals__["KIT"] = f["FITTER"].parent
    snapshot, initial = f["project"](census, adapter)
    result = fitter["live"](snapshot, kit, cpus, ram, disk)
    assert f["project"](census, adapter)[1] == initial
    f["check_controller"](initial)
    fit = dict(result, registered_controller_227=initial)
    return check_fit(census, fit, report, m["bound"], cpus, ram, disk, q["J"].stages, q["J"].mask)


def check_fit(census,fit,report_ref,bound,cpus,ram,disk,stages,mask):
    """Reconcile the already authenticated 2755ff6a projection and e38a73d5 live fit."""
    assert set(cpus) == {20,21,22,23} and ram>0 and disk>0
    c=bound(report_ref)
    assert census['completion']==report_ref and census['observer']==c['observer'] and census['fleet']==c['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations'))
    cap=census['capacity']
    assert cap['fits'] is True and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    stages(census)
    owners=census['owners']
    ctl=census['checkpoint_227_controllers']
    assert not ctl or (len(ctl)==1 and ctl[0]['Id']==CONTROLLER and cap['checkpoint_227_controller_memory_bytes']>0)
    assert CONTROLLER not in owners and (fit['registered_controller_227'] is not None)==bool(ctl)
    assert fit['owners']==sorted(set(owners)|{row['Id'] for row in ctl})
    assert fit['guards']==sorted(row['unit'] for row in census['periodic_guards'].values())
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={name for name,row in held.items() if row['active']}
    assert fit['cpus']==sorted(cpus) and fit['siblings']==sorted(i+64 for i in cpus)
    forbidden=set(cpus)|set(fit['siblings'])
    for row in [*[entry['systemd'] for entry in owners.values()],*ctl,*fit['auxiliary'].values()]:
        assert forbidden.isdisjoint(mask(row['AllowedCPUs']))
    hard=growth=cap['combined_host_and_periodic_memory_reserve_bytes']
    for name,entry in owners.items():
        unit=entry['systemd']
        maximum=int(unit['MemoryMax'])
        current=entry['memory_current_bytes']
        assert 0<=current<=maximum and unit['MemorySwapMax']=='0' and unit['Id']==name
        hard+=maximum
        growth+=maximum-current
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    extras=sum(row['application_ram_bytes'] for name,row in held.items() if not row['active'] or name not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extras>=0
    assert fit['ram_bytes']==ram and fit['persistent_bytes']==disk and fit['extra_266_disk']>=0
    margins=fit['margins']
    assert margins['hard_ram']==cap['host_total_memory_bytes']-hard-ram-extras
    assert 0<=margins['available_ram']<=cap['available_memory_bytes']-growth-ram-extras
    assert 0<=margins['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-disk-fit['extra_266_disk']
    assert min(margins.values())>=0
    return fit
