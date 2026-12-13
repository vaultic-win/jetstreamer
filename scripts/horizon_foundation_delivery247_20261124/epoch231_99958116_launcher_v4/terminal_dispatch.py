"""Validate an original verifier launch as historical dispatch evidence only.

No PID 1, process, archive or network queries. A qualified launch proves the
original dispatcher has passed its one census. Completion and resources remain
independent checks. Always preserve the original unit, registrations and output.
"""
from pathlib import Path
import hashlib
import os
import re
import runpy
import stat

V = Path("/var/lib/jetstreamer")
BOOT = "6d947943ee2d44eaa0b5bf86f46c9f1f"
HELPER = V / "horizon212-91635541-private-verification-v1/dispatch.py"
HELPER_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
READER = "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"
LANES = {'212': {'accounts': 'GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG',
         'admin': 25,
         'archive': '/home/ubuntu/.jetstreamer-private/qualification-212-91685157-retained-v1/output/epoch-212-slots-91635542-91685157.jet',
         'blockhash': '5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS',
         'collect': 'foundation-212-91685157-retained-verification-collect-v1.service',
         'directory': 'horizon212-91685157-retained-private-verification-v1',
         'dispatch': 'foundation-212-91685157-retained-verification-dispatch-v1.service',
         'dispatcher_actor': '344e811072aaff62020cd5877e655691af092a3f649083b44c6f50f544530a5e',
         'first': 91635542,
         'guard': 'horizon-212-91685157-retained-disk-protective-v1',
         'install': '0c5d90bf966ed8b0d49d6284e7bedc3de1dfab20181b514125a3676bca0f5f3b',
         'last': 91685157,
         'original': '0c5d90bf966ed8b0d49d6284e7bedc3de1dfab20181b514125a3676bca0f5f3b',
         'previous': 'horizon212-91685157-retained-private-verification-v1',
         'producer': 'horizon-qualify-212-91685157-retained-disk-v1.service',
         'producer_invocation': '81595794aea3435482d5e644561d7f1f',
         'profile': '489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40',
         'registration': 'b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce',
         'runtime': 'horizon212-91685157-retained-disk-dec12-v1',
         'schema': 'foundation-epoch212-91685157-retained-disk-terminal-v1',
         'scope': 'd8ec55236571bf3a35079d832e41d72caa18959c1103aa6faebf768d1e19d6ae',
         'unit': 'qa-foundation-212-91685157-retained-private-verification-v1.service',
         'verifier_cpus': [20, 21],
         'watch': '7fb1739ab70785a7b398e4e63e8141927f2776770d8326ba70e2751f3342f6a9',
         'watcher': 'epoch212-91685157-retained-disk-terminal-v1.service',
         'watcher_invocation': '310364a7234e4eabb37559d9e3788387',
         'worker': 'd8ec55236571bf3a35079d832e41d72caa18959c1103aa6faebf768d1e19d6ae',
         'worker_actor': '344e811072aaff62020cd5877e655691af092a3f649083b44c6f50f544530a5e'},
 '264': {'accounts': '3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD',
         'admin': 35,
         'archive': '/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v3/output/epoch-264-slots-114128537-114149276.jet',
         'blockhash': 'E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q',
         'collect': 'foundation-264-114149276-retained-verification-collect-v3.service',
         'directory': 'horizon264-114149276-retained-private-verification-v3',
         'dispatch': 'foundation-264-114149276-retained-verification-dispatch-v3.service',
         'dispatcher_actor': '1a4b2c2937f60a9dfd80d8024961ac323a0187c709a95ce82756a60073b306af',
         'first': 114128537,
         'guard': 'horizon-264-114149276-retained-disk-protective-v3',
         'install': '5b8e0fede48fa63b3107d26917321be449d2cf8f640a132a9e7db42444365c8b',
         'last': 114149276,
         'original': 'fa4164a1bdf93c3067a0766ca79ab103057f31cb86aa35c9142a5e426ae68eb5',
         'previous': 'horizon264-114149276-retained-after212-dispatch-v1',
         'producer': 'horizon-qualify-264-114149276-retained-disk-v3.service',
         'producer_invocation': 'b89da0d1590444719e8a5f9fd574f6a4',
         'profile': 'c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8',
         'registration': 'e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e',
         'runtime': 'horizon264-114149276-retained-disk-v3',
         'schema': 'foundation-epoch264-114149276-retained-disk-terminal-v3',
         'scope': '7325da4a1aa643694c7dd2681f869ee5c47b96a1a75e697fc061b9ca255df037',
         'unit': 'qa-foundation-264-114149276-retained-private-verification-v3.service',
         'verified': '7a2a48e9632df95e806579a4172363348eb289b1e28dbf99b949da182e68c63d',
         'verifier_cpus': [28, 29],
         'watch': '70a94033ce6294b192ad238f03fb515a153a990d5a513936c9818a71ab885407',
         'watcher': 'epoch264-114149276-retained-disk-terminal-v3.service',
         'watcher_invocation': '3ed60fd6a26d45868fa73bcfb0dfacec',
         'worker': '8cde570eb7b49883b1cb9c3ab68c2c3ea04c40ae0f63907067020d5c151edd71',
         'worker_actor': '6f01c175e4c013e7d917551ec7c38956b68baf5698232721ef6f98a99ade445b'},
 '266': {'accounts': 'GDpwM5cr8gLtKUbu2RL5ebccKv6772Pf97A2Zc1cohLs',
         'admin': 63,
         'archive': '/home/ubuntu/.jetstreamer-private/qualification-266-115167580-retained-v1/output/epoch-266-slots-115133734-115167580.jet',
         'blockhash': 'DoYByMoXYK8KTxehATCHacbJZzCq5Pjv9k1rRkZzWibQ',
         'collect': 'foundation-266-115167580-retained-verification-collect-v1.service',
         'directory': 'horizon266-115167580-retained-private-verification-v1',
         'dispatch': 'foundation-266-115167580-retained-verification-dispatch-v1.service',
         'dispatcher_actor': '3a07eeeffab97ddbdd4695dd2b26363088139853585b8744fa7075e7f645cc72',
         'first': 115133734,
         'guard': 'horizon-266-115167580-retained-disk-protective-v1',
         'install': '020702ce8165bc056ceb57863b3f1add16e3556250e9a1758c60b1bc4a570f74',
         'last': 115167580,
         'original': '020702ce8165bc056ceb57863b3f1add16e3556250e9a1758c60b1bc4a570f74',
         'previous': 'horizon266-115167580-retained-private-verification-v1',
         'producer': 'horizon-qualify-266-115167580-retained-disk-v1.service',
         'producer_invocation': 'b2a851cce4094015bf98df5d67debdb2',
         'profile': 'b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381',
         'registration': '1d905246e4d3ff5a8b6c70d006aae2d20811ef13dcb0ba78a27e99bb4670673e',
         'runtime': 'horizon266-115167580-retained-disk-dec12-v1',
         'schema': 'foundation-epoch266-115167580-retained-disk-terminal-v1',
         'scope': '161001c245f86ccc02dfb55602ef23e1bfb0b567aaef8b4034778910e5e09f73',
         'unit': 'qa-foundation-266-115167580-retained-private-verification-v1.service',
         'verifier_cpus': [56, 57],
         'watch': 'fd44bebf9b347d844027f394b0f94658d282561022b0f75cf91b788284ce67a5',
         'watcher': 'epoch266-115167580-retained-disk-terminal-v1.service',
         'watcher_invocation': 'e342232fb7784a81a360ae5025121463',
         'worker': '161001c245f86ccc02dfb55602ef23e1bfb0b567aaef8b4034778910e5e09f73',
         'worker_actor': '3a07eeeffab97ddbdd4695dd2b26363088139853585b8744fa7075e7f645cc72'}}


def _ref(path, digest):
    assert re.fullmatch("[0-9a-f]{64}", digest)
    return dict(path=str(path), sha256=digest)


def launch_ref(epoch, digest):
    assert __debug__ and epoch in LANES
    return _ref(V / LANES[epoch]["directory"] / "launch.json", digest)


def _helper():
    m = HELPER.lstat()
    assert HELPER.resolve(strict=True) == HELPER and stat.S_ISREG(m.st_mode)
    assert m.st_uid == 0 and not m.st_mode & 0o222 and 0 < m.st_size < 1 << 20
    assert hashlib.sha256(HELPER.read_bytes()).hexdigest() == HELPER_SHA
    return runpy.run_path(str(HELPER))


def _bound(ref, path):
    assert ref == _ref(path, ref["sha256"])
    before = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode)
    assert before.st_uid == 0 and before.st_nlink == 1 and not before.st_mode & 0o222
    assert 0 < before.st_size <= 4 << 20
    h = _helper()
    doc = h["bound"](ref)
    assert h["reference"](path) == ref
    after = path.lstat()
    assert os.path.samestat(before, after) and before.st_ctime_ns == after.st_ctime_ns
    return doc


def _lineage(epoch):
    lane = LANES[epoch]
    state, runtime = V / lane["directory"], V / lane["runtime"]
    prior = V / lane["previous"]
    scope = _ref(prior / "dispatch-scope.json", lane["scope"])
    worker = _ref(state / "dispatch-scope.json", lane["worker"])
    install = _ref(prior / "installation.json", lane["install"])
    original = _ref(state / "installation.json", lane["original"])
    reg = _ref(runtime / "cadence-registration.json", lane["registration"])
    watch = _ref(runtime / "terminal-watcher.json", lane["watch"])
    refs = dict(scope=scope, installation=install, worker_scope=worker,
                prior_installation=original, registration=reg, watcher=watch)
    if epoch == "264":
        refs["verified_installation"] = _ref(prior / "verified-installation.json", lane["verified"])
    return refs


def _history(epoch):
    refs = _lineage(epoch)
    lane = LANES[epoch]
    old = {k: _bound(ref, Path(ref["path"])) for k, ref in refs.items()}
    reg, watch = old["registration"], old["watcher"]
    assert reg["unit"] == lane["producer"] and reg["invocation_id"] == lane["producer_invocation"]
    assert reg["target_slot"] == lane["last"]
    assert reg["profile"] == _ref(V / lane["runtime"] / "profile.json", lane["profile"])
    assert watch["registration"] == refs["registration"] and watch["publication_authorized"] is False
    assert watch["unit"] == lane["watcher"] and watch["watcher"]["InvocationID"] == lane["watcher_invocation"]
    assert watch["watcher"]["OnSuccess"] == lane["dispatch"]
    binding = "worker_scope" if epoch == "266" else "prior_installation"
    assert watch["private_verification_installed"] == refs[binding]
    scope, worker = old["scope"], old["worker_scope"]
    for key, receipt in (("scope", "installation"), ("worker_scope", "prior_installation")):
        base = Path(refs[key]["path"]).parent
        digest = lane["dispatcher_actor" if key == "scope" else "worker_actor"]
        data, install = old[key], old[receipt]
        assert install["scope"] == refs[key] and install["actor"] == data["actor"] == _ref(base / "verify-private.py", digest)
        assert data["producer"] == lane["producer"] and data["handback_unit"] == lane["dispatch"]
        assert data["collection_unit"] == lane["collect"] and data["verifier_cpus"] == lane["verifier_cpus"]
        assert data["publication_authorized"] is False and data["guarded_replay_profile"] == reg["profile"]
        assert data["reader"] == worker["reader"] and data["reader"]["sha256"] == READER
        assert install["units"][lane["collect"]] == old["prior_installation"]["units"][lane["collect"]]
    if epoch == "264":
        verified = old["verified_installation"]
        assert verified["installation"] == refs["installation"] and verified["scope"] == refs["scope"]
        assert verified["switched"] is verified["original_files_unchanged"] is verified["original_link_retained"] is True
        assert verified["publication_authorized"] is verified["unit_started_by_operator"] is False
        assert scope["worker_scope"] == refs["worker_scope"] and scope["prior_installation"] == refs["prior_installation"]
        assert scope["roster_release"]["sha256"] == "894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e"
    else:
        assert scope == worker and reg["dispatch_release"] == worker["roster_release"]
    return refs, old


def _owner(owner, unit, cpus, memory):
    iid = owner["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}", iid) and int(iid, 16)
    assert re.fullmatch("[1-9][0-9]+", owner["MainPID"]) and int(owner["MainPID"]) > 1
    assert owner == dict(Id=unit, ActiveState="active", InvocationID=iid, MainPID=owner["MainPID"],
                         ControlGroup="/system.slice/" + unit, AllowedCPUs=cpus,
                         MemoryMax=str(memory), MemorySwapMax="0")
    return iid


def _terminal(epoch, refs, t, exit_data):
    lane = LANES[epoch]
    assert t["epoch"] == int(epoch) and t["schema"] == lane["schema"]
    assert t["state"] == "checkpoint-verified" and t["failure"] is None
    assert t["producer_drained"] is t["guard_drained"] is True and t["publication_authorized"] is False
    assert t["unit"] == lane["producer"] and t["invocation_id"] == lane["producer_invocation"]
    assert t["launch"] == refs["registration"] and t["boot_id"] == exit_data["boot_id"] == BOOT
    assert t["producer"] == exit_data["properties"] and t["producer_pid"] == exit_data["producer_pid"] > 1
    assert t["producer"]["Id"] == t["unit"] and t["producer"]["InvocationID"] == t["invocation_id"]
    assert t["producer"]["ExecMainStatus"] == "0" and t["producer"]["Result"] == "success"
    assert t["guard"]["Id"] == lane["guard"] + ".service" and t["guard"]["ActiveState"] in ("inactive", "failed")
    assert t["timer"]["Id"] == lane["guard"] + ".timer" and t["timer"]["ActiveState"] == "inactive"
    assert t["timer"]["InvocationID"] == t["timer"]["Job"] == ""
    assert t["first_recorded_slot"] == lane["first"] == t["bootstrap_slot"] + 1
    assert t["last_slot"] == lane["last"] and t["recorded_positions"] == lane["last"] - lane["first"] + 1
    output = t["private_output"]
    assert output["native_manifest_complete_verified"] is True
    assert output["archive"]["path"] == lane["archive"]
    assert output["manifest"]["path"] == lane["archive"] + ".segment.json"
    end = output["terminal_checkpoint"]
    assert end["slot_complete"] is True and end["slot"] == lane["last"]
    assert end["last_blockhash"] == lane["blockhash"] and end["accounts_hash"] == lane["accounts"]


def _verify(epoch, refs, old, launch, admission, dispatch):
    lane = LANES[epoch]
    cpus = lane["verifier_cpus"]
    worker, prior = old["worker_scope"], old["scope"]
    assert set(launch) == {"owner", "admission", "terminal"}
    assert launch["admission"] == refs["admission"] and launch["terminal"] == refs["terminal"] == admission["terminal"]
    iid = _owner(launch["owner"], lane["unit"], f"{cpus[0]}-{cpus[1]}", 5 << 30)
    did = _owner(dispatch["owner"], lane["dispatch"], str(lane["admin"]), 1 << 30)
    assert len({iid, did, lane["producer_invocation"], lane["watcher_invocation"]}) == 4
    assert admission["dispatch"] == _ref(V / lane["previous"] / f"dispatch-{did}.json", admission["dispatch"]["sha256"])
    assert admission["scope"] == refs["worker_scope"] and admission["actor"] == worker["actor"]
    assert dispatch["scope"] == refs["scope"] and dispatch["actor"] == prior["actor"]
    assert admission["publication_authorized"] is dispatch["publication_authorized"] is False
    assert admission["verifier"] == worker["reader"] and admission["closure"] == dispatch["closure"]
    closure = admission["closure"]
    assert all(closure[k] == refs[k] for k in ("terminal", "registration", "watcher"))
    records = closure["pid1_success"]
    assert set(records) == {lane["producer"], lane["watcher"]}
    assert all(type(v) is str and v and "b=" + BOOT in v for v in records.values())
    fit = admission["fit"]
    assert fit["cpus"] == cpus and fit["siblings"] == [c + 64 for c in cpus]
    assert fit["memory_bytes"] == 5 << 30 and fit["evidence_bytes"] == 64 << 20
    margins = fit["margins"]
    assert set(margins) == {"disk", "hard_ram", "available_ram"}
    assert all(type(v) is int and v >= 0 for v in margins.values())
    assert fit["roster_release"] == prior["roster_release"]
    if epoch == "264":
        assert admission["joint_scope"] == refs["scope"]
        assert fit["verification_roster"] == prior["native"] and fit["fleet"] == prior["fleet"]
    else:
        assert "joint_scope" not in admission and fit["verification_roster"] == worker["verification_roster"]


def evidence(epoch, ref):
    """Resolve the immutable admission chain with a caller-supplied original launch digest."""
    assert __debug__ and ref == launch_ref(epoch, ref["sha256"])
    lane = LANES[epoch]
    state, runtime = V / lane["directory"], V / lane["runtime"]
    refs, old = _history(epoch)
    launch = _bound(ref, state / "launch.json")
    refs.update(launch=ref, terminal=launch["terminal"], admission=launch["admission"])
    admission = _bound(refs["admission"], state / "admission.json")
    terminal = _bound(refs["terminal"], runtime / "terminal.json")
    exit_data = _bound(terminal["pid1_exit"], runtime / "exit/pid1-exit.json")
    _terminal(epoch, refs, terminal, exit_data)
    name = Path(admission["dispatch"]["path"]).name
    assert re.fullmatch("dispatch-[0-9a-f]{32}[.]json", name)
    dispatch = _bound(admission["dispatch"], V / lane["previous"] / name)
    _verify(epoch, refs, old, launch, admission, dispatch)
    return refs


def check(epoch, ref):
    refs = evidence(epoch, ref)
    return dict(scope=refs["scope"], installation=refs["installation"], terminal=refs["launch"])
