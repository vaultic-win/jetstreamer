"""Select one exact, unused retained dispatch link and leave the original verifier intact."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys
import time

V = Path("/var/lib/jetstreamer")
SOURCE = "scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_264_266_v4/dispatch.py"
GATE = "e8ba527851a7ba972c1656d373ceefeebb0c85ebf93dd49a56a33d37de7d18f4"
PRIOR_BUILD = "6b498d6dec992c7fe0cb22d18623f52b16ede9c9"
PRIOR_RESTORED = "a18a2777f5e8502c8355e842f3967673a6979ab7"
DELIVERY = "07acf786e60b46e32edc11dde81a2fd270dcbd55"
MERGED = "15f3aacc2f1022335a732a1538c0599f41465183"
ENROLLMENT = "1170b252196153ae2a96c48c34351769e29671ef"
PRE_JOINT = "3b044d6a31f3d14f15357da07cee7c3eebdfb1ee"
WORKER_KITS = "0b57b334b903e45ce14735429daad8d3ad85f80c"
PRODUCER_RELEASE_264 = "841bad0824755675d11e23a151fc20a4f07c3c2463802b57d62fba4859aa5467"
PRODUCER_PATH_264 = V / "horizon264-114149276-after212-producer-v1" / ("producer-release-"+PRODUCER_RELEASE_264+".json")
DONOR = "horizon266-115167580-controls-v1020-dec12-v1-"
KIT = "horizon231-99958116-controls-v1023-dec13-v4-"
PRIOR_ACCEPTED = {
    "native": "91df41ffff0ef85aa0fb0db06c8b88d8f9a8588ebbd8dc9714b50580845fd3a8",
    "collector": "1b2c760e426611e3dc043be3e2eaa6c35cc5dff16650e0cdd0d6cb73f5f0b75b",
    "fleet": "4566edd27d3221c53938c8ce63a6fed67e218ea99182ddceea59d2b503ee7f5d",
}
PRIOR_RELEASE = "894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e"
ROOT231 = "scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/"
ROOT_V4 = ROOT231.rstrip("/") + "_v4/"
ALIASES = ROOT_V4 + "aliases.json"
THIRD = "dbb238f61fafd106c26a2395ed9830b4fa351ebc"
THIRD_RESTORED = "e55a01aa8bf8156026dbfeb4bf183fc2530e3fb1"
SECOND = "bd1a8366c2c4bbc78d172bd4662f8e9686ff271b"
SECOND_RESTORED = "8bf64896e887054824df687f3133f0570cce3940"
ATTEMPT = "a3e46e4c435112bcfa716f604a305508a9ce3084"
ATTEMPT_RESTORED = "b20ed5ad6b2bb61cb6864e5e7daa5c99dbfaf9b0"
NATIVE = "tools/singleton211-launch/src/native262/foundation_roster/"
REGISTRY = NATIVE + "verification_handoff.rs"
COHORT = NATIVE + "verification_handoff_retained231_99958116_v4.rs"
CHECKS = ROOT_V4 + "additional-tests.json"
ALIASES_SHA = "e50842dd5cebf20550e380758e975c1c31a2a892efb1ebbb5d5c645c7e7e1411"
CHECKS_SHA = "ef546b7e353450e6728acce7684b5cb5777c23a98b1f464cf5f564fd764c86e3"
SELECTORS = [
    "native262::foundation_roster::verification_handoff::tests::after231_dispatch_preserves_all_three_workers_and_collectors",
    "native262::foundation_roster::verification_handoff::tests::after231_dispatch_rejects_cross_epoch_and_indirect_routes",
]
EVIDENCE = 64 << 20
ADDED = {'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_v4/verify_private.py': 'c005689553157f6c39889cd535bb852a18b5031f1efebd73e833e8e64b3b982d',
 'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/profile-contract.json': '591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313',
 'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/parent-view-fixture.json': '850c859d2996cc6116d5f2c7e6dc51913bb7fe141878648824fb25277c2d7db1',
 'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/terminal-metadata-fixture.json': 'ef8362ca30698df516f5a365e4bbb74601a1d19928a251e522f6a8276f2d97dd',
 'tools/singleton211-launch/src/native262/foundation_roster/retained231_99958116.rs': 'de69561fe840b8d11a2536a6d1a9d81606a477a14ea6a41c553fe1f8b836efcd',
 'tools/horizon266-overlap-compare/src/terminal/hourly231_retained_99958116_poh_v4.rs': '1708f15911ee29150093b51bb66dad18644eb0562e22d53fc88f762aec4ca04b'}
# Every value below comes from a sealed dispatch package or the named replay's
# original registration, release, startup evidence and watcher installation.
LANES = {'212': {'admin': 25,
         'collect': 'foundation-212-91685157-retained-verification-collect-v1.service',
         'collector': '4650db702b13e7ee67781b5d16b03dec1f259e251a39c6a8856f00ff4cb47725',
         'directory': 'horizon212-91685157-retained-private-verification-v1',
         'dispatch': 'foundation-212-91685157-retained-verification-dispatch-v1.service',
         'old_role': 'retained212_91685157',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_retained/verify_private.py',
         'original_files': {'SHA256SUMS': '4662f7b93660d3321cd77f5f9a52dc4ddc19f428a58c7efcca6ba88a6ee80f4c',
                            'deployment-seal-receipt.json': 'a458aec1acc9b621938ea318a83c91b6808367e3761e537563c74a4a5a49a69d',
                            'dispatch-scope.json': 'd8ec55236571bf3a35079d832e41d72caa18959c1103aa6faebf768d1e19d6ae',
                            'foundation-212-91685157-retained-verification-collect-v1.service': 'df40aab4f6af896dcf39246ab66e204a4493696565d031ac01fe9e1997c69c94',
                            'foundation-212-91685157-retained-verification-dispatch-v1.service': '5969a03eca4bb49e988416917eb3fde42e4ef4bbcfec3c754d78aad2803dc7ea',
                            'installation.json': '0c5d90bf966ed8b0d49d6284e7bedc3de1dfab20181b514125a3676bca0f5f3b',
                            'verify-private.py': '344e811072aaff62020cd5877e655691af092a3f649083b44c6f50f544530a5e'},
         'producer': 'horizon-qualify-212-91685157-retained-disk-v1.service',
         'producer_invocation': '81595794aea3435482d5e644561d7f1f',
         'profile': '489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40',
         'registration': 'b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce',
         'release': '7dd0e62d7d77323067ac54619dfad1d1fd95cbe6a37f747c3199723bc3a1889e',
         'runtime': 'horizon212-91685157-retained-disk-dec12-v1',
         'seconds': 8100,
         'startup': 'bf9afcd95ea015e31134e7d56fe416b3db7609fa3689391d3d4ea0e3a0520ab5',
         'verifier_cpus': [20, 21],
         'watch': '7fb1739ab70785a7b398e4e63e8141927f2776770d8326ba70e2751f3342f6a9',
         'watcher_invocation': '310364a7234e4eabb37559d9e3788387'},
 '264': {'admin': 35,
         'collect': 'foundation-264-114149276-retained-verification-collect-v3.service',
         'collector': '1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33',
         'directory': 'horizon264-114149276-retained-private-verification-v3',
         'dispatch': 'foundation-264-114149276-retained-verification-dispatch-v3.service',
         'old_role': 'retained264_114149276_startup3',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3/verify_private.py',
         'original_files': {'SHA256SUMS': '33d51c32b5d65cd93cb9e336a6fd898aaac8454aa3c93356c3a534b9037780d4',
                            'deployment-seal-receipt.json': 'fa45e0357f3474fb4acc2b123df3b5a34c1c70f5a48beae44c082eb0079858cc',
                            'dispatch-scope.json': '8cde570eb7b49883b1cb9c3ab68c2c3ea04c40ae0f63907067020d5c151edd71',
                            'foundation-264-114149276-retained-verification-collect-v3.service': '77b36ca0daec96d1d7e42cb6268ad1c7d27d7438a811af21a3a0bc1d6d9edacb',
                            'foundation-264-114149276-retained-verification-dispatch-v3.service': '2d33e7040d760d6b623fb09f1ef271675d9de8c3496c6f6ff293ce5fb0e993b1',
                            'installation.json': 'fa4164a1bdf93c3067a0766ca79ab103057f31cb86aa35c9142a5e426ae68eb5',
                            'verify-private.py': '6f01c175e4c013e7d917551ec7c38956b68baf5698232721ef6f98a99ade445b'},
         'producer': 'horizon-qualify-264-114149276-retained-disk-v3.service',
         'producer_invocation': 'b89da0d1590444719e8a5f9fd574f6a4',
         'profile': 'c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8',
         'registration': 'e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e',
         'release': '5107fd6a5989a6b72b4e3cfc44161723586b6fc1e456156d17e0304c301dc96e',
         'replacement_files': {'SHA256SUMS': 'd940e8393b84bfbc53e4ecc34cd75205608802199cb7e3107505796355e997b8',
                               'deployment-seal-receipt.json': '624c32291d0572d3d1845946683dc360f6985e9cd76f28aa40563c7903c7f2ed',
                               'dispatch-scope.json': '7325da4a1aa643694c7dd2681f869ee5c47b96a1a75e697fc061b9ca255df037',
                               'foundation-264-114149276-retained-verification-dispatch-v3.service': '46bd758be78b5cfee7c607eb8b5c4ed5567550de63e99bde827191bec289b509',
                               'install.py': '5649a1817428111347223dc90e15c107b203775c744873eb53f010074c15dd06',
                               'installation.json': '5b8e0fede48fa63b3107d26917321be449d2cf8f640a132a9e7db42444365c8b',
                               'verified-installation.json': '7a2a48e9632df95e806579a4172363348eb289b1e28dbf99b949da182e68c63d',
                               'verify-private.py': '1a4b2c2937f60a9dfd80d8024961ac323a0187c709a95ce82756a60073b306af'},
         'runtime': 'horizon264-114149276-retained-disk-v3',
         'seconds': 3600,
         'startup': '0ec0416606ec12ca7651894e0b60bb0bd1b10a71c5fae66a472a72cd409a7d4d',
         'verifier_cpus': [28, 29],
         'watch': '70a94033ce6294b192ad238f03fb515a153a990d5a513936c9818a71ab885407',
         'watcher_invocation': '3ed60fd6a26d45868fa73bcfb0dfacec'},
 '266': {'admin': 63,
         'collect': 'foundation-266-115167580-retained-verification-collect-v1.service',
         'collector': '1b2c760e426611e3dc043be3e2eaa6c35cc5dff16650e0cdd0d6cb73f5f0b75b',
         'directory': 'horizon266-115167580-retained-private-verification-v1',
         'dispatch': 'foundation-266-115167580-retained-verification-dispatch-v1.service',
         'old_role': 'retained266_115167580',
         'origin': 'scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/verify_private.py',
         'original_files': {'SHA256SUMS': '9cc330aacc8a414b517a930f95897c4b2899ca4cd52a86a1df3a727f8cc66e28',
                            'deployment-seal-receipt.json': '7401fac59e1a59c2dfff524ee809d3bf695e4b0d16b41ef5996931ff05f40d1a',
                            'dispatch-scope.json': '161001c245f86ccc02dfb55602ef23e1bfb0b567aaef8b4034778910e5e09f73',
                            'foundation-266-115167580-retained-verification-collect-v1.service': '9d73a2e6f3709a6b19c28b285be3e89068ec38147780317a0d388d3ce7ef5590',
                            'foundation-266-115167580-retained-verification-dispatch-v1.service': '8d75ddeab0536a2a8f99142771a33efd1f693ff1e3d240bf800b95aa0ab87ee2',
                            'installation.json': '020702ce8165bc056ceb57863b3f1add16e3556250e9a1758c60b1bc4a570f74',
                            'verify-private.py': '3a07eeeffab97ddbdd4695dd2b26363088139853585b8744fa7075e7f645cc72'},
         'producer': 'horizon-qualify-266-115167580-retained-disk-v1.service',
         'producer_invocation': 'b2a851cce4094015bf98df5d67debdb2',
         'profile': 'b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381',
         'registration': '1d905246e4d3ff5a8b6c70d006aae2d20811ef13dcb0ba78a27e99bb4670673e',
         'release': '6376cd9fdc4e571117c470614692523e8ddc400693f2eb4e427090536b37fdcc',
         'runtime': 'horizon266-115167580-retained-disk-dec12-v1',
         'seconds': 4800,
         'startup': 'f6a5f289135435f3df864a9f987b3067635b8e293eacf856b2c6937fca57b197',
         'verifier_cpus': [56, 57],
         'watch': 'fd44bebf9b347d844027f394b0f94658d282561022b0f75cf91b788284ce67a5',
         'watcher_invocation': 'e342232fb7784a81a360ae5025121463'}}


def generation(epoch):
    lane = LANES[epoch]
    name = lane["directory"].split("-private-")[0]
    return V / (name + "-after231-dispatch-v4")


def identify(path):
    [epoch] = [e for e in LANES if path == generation(e)/"verify-private.py"]
    return epoch


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Verification must run with Python assertions enabled")
    EPOCH = identify(Path(__file__))
elif "EPOCH" not in globals():
    raise ValueError("Expected an explicit epoch for offline review")
L = LANES[EPOCH]
STATE = V / L["directory"]
NEW = generation(EPOCH)
RUNTIME = V / L["runtime"]
DISPATCH = L["dispatch"]
COLLECTION = L["collect"]
UNIT = STATE.name.replace("horizon", "qa-foundation-") + ".service"
ORIGINAL = L["origin"]
ORIGINAL_FILES = L["original_files"]
PREVIOUS = V / "horizon264-114149276-retained-after212-dispatch-v1" if EPOCH == "264" else STATE
BEFORE = L.get("replacement_files", ORIGINAL_FILES)
PRODUCER_IID = L["producer_invocation"]
WATCHER_IID = L["watcher_invocation"]
REGISTRATION = L["registration"]
WATCH = L["watch"]
RELEASE = L["release"]
CPUS = L["verifier_cpus"]
AFFINITY = f"{CPUS[0]}-{CPUS[1]}"
SIBLINGS = [cpu + 64 for cpu in CPUS]
ADMIN = str(L["admin"])


def ref(path, digest):
    return dict(path=str(path), sha256=digest)


def checked(path, digest):
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    return ref(path, digest)


def original():
    actor = STATE / "verify-private.py"
    checked(actor, ORIGINAL_FILES[actor.name])
    return runpy.run_path(str(actor))



def check_predecessor(h):
    """Preserve both earlier E264 dispatcher generations and their exact producer authority."""
    if EPOCH != "264":
        return
    current = h["bound"](ref(PREVIOUS/"installation.json", BEFORE["installation.json"]))
    scope = ref(PREVIOUS/"dispatch-scope.json", BEFORE["dispatch-scope.json"])
    verified = ref(PREVIOUS/"verified-installation.json", BEFORE["verified-installation.json"])
    evidence = h["bound"](verified)
    assert current["worker_scope"] == ref(STATE/"dispatch-scope.json", ORIGINAL_FILES["dispatch-scope.json"])
    assert current["prior_installation"] == ref(STATE/"installation.json", ORIGINAL_FILES["installation.json"])
    assert current["units"][DISPATCH] == ref(PREVIOUS/DISPATCH, BEFORE[DISPATCH])
    assert current["units"][COLLECTION] == ref(STATE/COLLECTION, ORIGINAL_FILES[COLLECTION])
    assert current["scope"] == evidence["scope"] == scope
    assert current["actor"] == ref(PREVIOUS/"verify-private.py", BEFORE["verify-private.py"])
    assert evidence["installation"] == ref(PREVIOUS/"installation.json", BEFORE["installation.json"])
    assert evidence["switched"] is evidence["original_files_unchanged"] is evidence["original_link_retained"] is True
    assert evidence["publication_authorized"] is evidence["unit_started_by_operator"] is False
    prior = h["bound"](scope)
    assert prior["worker_scope"] == current["worker_scope"] and prior["actor"] == current["actor"]
    assert prior["roster_release"] == ref(V/(DONOR+"native")/"native-roster-release.json", PRIOR_RELEASE)
    release = h["bound"](ref(PRODUCER_PATH_264, PRODUCER_RELEASE_264))
    assert release["dispatcher_scope"] == scope and release["verified_installation"] == verified
    assert release["dispatcher_installation"] == evidence["installation"] and release["dispatcher_actor"] == current["actor"]
    assert release["retained_verifier_installation"] == current["prior_installation"]
    assert release["retained_verifier_release"] == ref(RUNTIME/f"dispatch-release-{RELEASE}.json", RELEASE)
    assert release["publication_authorized"] is False


def unused():
    for base, expected in {STATE: ORIGINAL_FILES, PREVIOUS: BEFORE}.items():
        assert {p.name for p in base.iterdir()} == expected.keys()
        for name, digest in expected.items():
            checked(base / name, digest)


def prior(v, h):
    unused()
    check_predecessor(h)
    scope = checked(STATE / "dispatch-scope.json", ORIGINAL_FILES["dispatch-scope.json"])
    old = h["bound"](scope)
    reg = h["bound"](ref(RUNTIME / "cadence-registration.json", REGISTRATION))
    watcher = h["bound"](ref(RUNTIME / "terminal-watcher.json", WATCH))
    assert old["producer"] == v["PRODUCER"] == reg["unit"]
    assert reg["invocation_id"] == PRODUCER_IID and watcher["watcher"]["InvocationID"] == WATCHER_IID
    assert watcher["watcher"]["OnSuccess"] == old["handback_unit"] == DISPATCH
    assert old["collection_unit"] == COLLECTION and old["verifier_cpus"] == CPUS
    assert watcher["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    install_ref = ref(STATE / "installation.json", ORIGINAL_FILES["installation.json"])
    # E266 records the sealed scope; E212 and E264 record the installation.
    original_binding = scope if EPOCH == "266" else install_ref
    assert watcher["private_verification_installed"] == original_binding
    install = h["bound"](install_ref)
    assert install["scope"] == scope and install["actor"] == old["actor"]
    assert install["units"] == {k: ref(STATE / k, ORIGINAL_FILES[k]) for k in (DISPATCH, COLLECTION)}
    assert install["source_revision"] == old["actor_revision"]
    assert install["admission_issued"] is install["publication_authorized"] is False
    if EPOCH == "264":
        assert "private_verification_installed" not in reg and "dispatch_release" not in reg
    else:
        assert reg["private_verification_installed"] == original_binding and reg["dispatch_release"] == old["roster_release"]
    assert old["actor"] == ref(STATE / "verify-private.py", ORIGINAL_FILES["verify-private.py"])
    assert old["actor_source"] == ORIGINAL and old["publication_authorized"] is False
    assert old["guarded_replay_profile"] == reg["profile"] == h["reference"](RUNTIME / "profile.json")
    assert old["roster_release"] == ref(RUNTIME / f"dispatch-release-{RELEASE}.json", RELEASE)
    release = h["bound"](old["roster_release"])
    assert release["native_builds"]["collector"]["sha256"] == L["collector"]
    assert release[L["old_role"]]["collector"] == watcher["artifact"]
    assert release[L["old_role"]]["profile"] == reg["profile"]
    assert release["boot_id"] and old["schema"] == f"foundation-epoch{EPOCH}-{reg['target_slot']}-private-verification-scope-v1"
    assert old["reader"]["sha256"] == "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"
    assert release["native_builds"]["roster"] == old["verification_roster"]
    assert release["publication_authorized"] is False
    return old, release



def alias_rows(git, private):
    raw = git("show", private+":"+ALIASES)
    assert hashlib.sha256(raw).hexdigest() == ALIASES_SHA
    doc = json.loads(raw)
    assert doc["private_donor"] == PRIOR_BUILD and doc["publication_authorized"] is False
    paths = doc["paths"]
    assert doc["third_attempt"] == THIRD and doc["third_restoration"] == THIRD_RESTORED
    assert doc["second_attempt"] == SECOND and doc["second_restoration"] == SECOND_RESTORED
    assert doc["first_attempt"] == ATTEMPT and doc["retained_restoration"] == ATTEMPT_RESTORED
    assert len(paths) == 13 and paths[REGISTRY]["compiled_copy"] == COHORT
    assert len({r["compiled_copy"] for r in paths.values()}) == 13
    for row in paths.values():
        assert row["retained"][row["donor_copy"]] == row["donor_sha256"]
    return paths


def required_tests(git, private):
    raw = git("show", private+":"+CHECKS)
    assert hashlib.sha256(raw).hexdigest() == CHECKS_SHA
    manifest = json.loads(raw)
    assert manifest["all_prior_selectors_required"] is True
    result = {k: [dict(name=t["selector"], ignored=t["ignored"]) for t in tests]
              for k, tests in manifest["roles"].items()}
    assert {k: len(v) for k,v in result.items()} == dict(native=8, collector=9, fleet=2)
    result["native"].extend(dict(name=selector, ignored=False) for selector in SELECTORS)
    return result


def translated(before, aliases, actor_sha, fixtures=False):
    """Predict the exact new depfile, including the two native test-only fixtures."""
    out = before.copy()
    for name in before.keys() & aliases.keys():
        assert before[name] == aliases[name]["donor_sha256"]
        out[name] = aliases[name]["compiled_sha256"]
    names = set()
    if REGISTRY in before:
        assert SOURCE not in before
        out[SOURCE] = actor_sha
        names.update([NATIVE+"retained231_99958116.rs", ROOT_V4+"verify_private.py"])
        if fixtures:
            names.update([ROOT231+"parent-view-fixture.json", ROOT231+"terminal-metadata-fixture.json"])
    if "tools/horizon266-overlap-compare/src/terminal/hourly231.rs" in before:
        names.add("tools/horizon266-overlap-compare/src/terminal/hourly231_retained_99958116_poh_v4.rs")
    if names or "jetstreamer-r2/src/fleet/focused_foundation.rs" in before:
        names.add(ROOT231+"profile-contract.json")
    assert names.isdisjoint(before)
    out.update({name: ADDED[name] for name in names})
    return out


def check_compiled(kind, build, before, aliases, actor_sha):
    assert kind in PRIOR_ACCEPTED and before["source_revision"] == PRIOR_BUILD
    assert before["tests_passed"] is True and before["publication_authorized"] is False
    rows = build["source_hashes"]
    assert rows == translated(before["source_hashes"], aliases, actor_sha, kind == "native")
    assert len(rows) == dict(native=341, collector=151, fleet=712)[kind]
    field = "compiled_depfiles" if kind == "collector" else "per_depfile_source_hashes"
    expected = {name: translated(values, aliases, actor_sha, name == "roster-tests.d")
                for name, values in before[field].items()}
    assert expected == build[field]
    assert rows == {p: h for group in expected.values() for p,h in group.items()}
    assert all(group.items() <= rows.items() for group in expected.values())
    if kind != "collector":
        assert all(rows[lane["origin"]] == lane["original_files"]["verify-private.py"] for lane in LANES.values())
        assert rows[ROOT_V4+"verify_private.py"] == ADDED[ROOT_V4+"verify_private.py"]
        previous = "scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_after212/dispatch.py"
        assert rows[previous] == LANES["264"]["replacement_files"]["verify-private.py"]


def public_rows(paths, additions):
    result = {p: h for p,h in additions.items() if p not in paths}
    for key,row in paths.items():
        assert additions[key] == row["compiled_sha256"]
        for path, digest in ((key,row["original_sha256"]), (row["compiled_copy"],row["compiled_sha256"]),
                             *row["retained"].items()):
            assert result.setdefault(path, digest) == digest
    result.update({ALIASES: ALIASES_SHA, CHECKS: CHECKS_SHA})
    return result


def validate_sources(gate, builds, previous, private, published, tip, actor_sha):
    git = gate["git"]
    assert all(re.fullmatch("[0-9a-f]{40}", x) for x in (private,published,tip))
    assert git("show","-s","--format=%P", private).decode().strip() == THIRD
    assert git("show","-s","--format=%P", THIRD).decode().strip() == SECOND
    assert git("show","-s","--format=%P", SECOND).decode().strip() == ATTEMPT
    assert git("show","-s","--format=%P", ATTEMPT).decode().strip() == PRIOR_BUILD
    assert git("show","-s","--format=%P", published).decode().strip() == private
    for lower in (PRIOR_RESTORED, DELIVERY, MERGED, PRE_JOINT, WORKER_KITS, ATTEMPT_RESTORED, SECOND_RESTORED, THIRD_RESTORED, published):
        git("merge-base", "--is-ancestor", lower, tip)
    def changed(left, right):
        return set(git("diff","--name-only","--no-renames",left,right).decode().splitlines())
    corrected = {NATIVE+f"retained212_{end}.rs" for end in (91656907,91664048,91671049,91677935)}
    assert changed(ENROLLMENT,ATTEMPT) == {REGISTRY, ROOT231+"aliases.json", SOURCE.replace("_v4/dispatch.py","/dispatch.py")}
    additions = {ALIASES, SOURCE, ROOT_V4+"verify_private.py"}
    assert changed(ATTEMPT,SECOND) == corrected | {REGISTRY} | {n.replace("_v4/","_v2/") for n in additions}
    assert changed(SECOND,THIRD) == {REGISTRY} | {n.replace("_v4/","_v3/") for n in additions | {CHECKS}}
    module = "tools/horizon266-overlap-compare/src/terminal_retained230_next.rs"
    payload = "tools/horizon266-overlap-compare/src/terminal/hourly231_retained_99958116_poh_v4.rs"
    assert changed(THIRD,private) == additions | {REGISTRY, CHECKS, module, payload}
    paths = alias_rows(git,private)
    assert changed(THIRD_RESTORED,published) == additions | {CHECKS, COHORT, payload, paths[module]["compiled_copy"], str(Path(SOURCE).with_name("dispatch-relocations.json"))}
    selectors = required_tests(git,private)
    prior_rows, new_rows = {}, {}
    assert builds.keys() == previous.keys() == PRIOR_ACCEPTED.keys()
    for kind, build in builds.items():
        before = previous[kind]
        assert build["source_revision"] == private
        check_compiled(kind, build, before, paths, actor_sha)
        for dest, entry in ((prior_rows, before), (new_rows, build)):
            for path,digest in entry["source_hashes"].items():
                assert dest.setdefault(path, digest) == digest
        expected = before["additional_exact_tests"].keys() | {t["name"] for t in selectors[kind]}
        assert build["additional_exact_tests"].keys() == expected
        for test, output in build["additional_exact_tests"].items():
            assert "test "+test+" ... ok" in output.splitlines() and "1 passed; 0 failed; 0 ignored" in output
    assert len(prior_rows) == 871 and len(new_rows) == 878
    gate["verify_rows"](prior_rows, PRIOR_BUILD)
    gate["verify_rows"](new_rows, private)
    restored = public_rows(paths, new_rows)
    for revision in {published, tip}:
        gate["verify_rows"](restored, revision)
    return restored


def validate_controls(scope, builds, release, old):
    assert scope["schema"] == f"foundation-epoch{EPOCH}-after231-dispatch-v4"
    assert scope["admission_issued"] is scope["publication_authorized"] is False
    assert scope["handback_unit"] == DISPATCH and scope["collection_unit"] == COLLECTION
    assert scope["worker_scope"] == ref(STATE/"dispatch-scope.json", ORIGINAL_FILES["dispatch-scope.json"])
    assert scope["registration"] == ref(RUNTIME/"cadence-registration.json", REGISTRATION)
    assert scope["watcher"] == ref(RUNTIME/"terminal-watcher.json", WATCH)
    assert scope["prior_installation"] == ref(STATE/"installation.json", ORIGINAL_FILES["installation.json"])
    assert scope["replaced_scope"] == ref(PREVIOUS/"dispatch-scope.json", BEFORE["dispatch-scope.json"])
    assert scope["replaced_installation"] == ref(PREVIOUS/"installation.json", BEFORE["installation.json"])
    assert scope["previous_release"] == ref(V/(DONOR+"native")/"native-roster-release.json", PRIOR_RELEASE)
    assert scope["actor"]["path"] == str(NEW/"verify-private.py")
    assert scope["verifier_unit"] == UNIT and scope["verifier_cpus"] == CPUS
    assert scope["admin_cpu"] == int(ADMIN) and scope["runtime_seconds"] == L["seconds"]
    assert scope["producer"] == L["producer"] and scope["reader"] == old["reader"]
    assert scope["guarded_replay_profile"] == ref(RUNTIME/"profile.json", L["profile"])
    assert release["schema"] == "foundation-private-verification-roster-release-v1"
    assert release["producer_admitted"] is release["publication_authorized"] is False
    assert release["build"] == scope["native"] and release["roster"] == builds["native"]["artifact"]
    assert scope["roster_release"]["path"] == str(V/(KIT+"native")/"native-roster-release.json")
    assert scope["previous"] == {k:ref(V/(DONOR+k)/"accepted-build.json", digest)
                                  for k,digest in PRIOR_ACCEPTED.items()}
    assert builds.keys() == PRIOR_ACCEPTED.keys()
    assert len({build["invocation_id"] for build in builds.values()}) == 3
    for name, build in builds.items():
        assert scope[name]["path"] == str(V/(KIT+name)/"accepted-build.json")
        assert build["source_revision"] == release["source_revision"] == scope["private"]
        assert build["tests_passed"] is True and build["publication_authorized"] is False
        assert re.fullmatch("[a-f0-9]{32}",build["invocation_id"]) and build["pid1_success"].startswith("s=")
    lib = "libhorizon_singleton211_launch.d"
    assert builds["native"]["per_depfile_source_hashes"][lib] == builds["fleet"]["per_depfile_source_hashes"][lib]


def qualify(v, h, scope, gate):
    old, initial_release = prior(v, h)
    assert initial_release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    builds = {k:h["bound"](scope[k]) for k in PRIOR_ACCEPTED}
    release = h["bound"](scope["roster_release"])
    validate_controls(scope, builds, release, old)
    previous = {k:h["bound"](scope["previous"][k]) for k in PRIOR_ACCEPTED}
    original_release = h["bound"](scope["previous_release"])
    assert original_release["source_revision"] == PRIOR_BUILD and original_release["build"] == scope["previous"]["native"]
    tip = v["git"]("rev-parse", "origin/account-updates").decode().strip()
    validate_sources(gate, builds, previous, scope["private"], scope["published"], tip, scope["actor"]["sha256"])
    for build in builds.values():
        assert build["artifact"] == h["reference"](build["artifact"]["path"])
    return release["roster"], old


def checked_unit_link(unit, directory, fragment, expected):
    """Bind both possible PID 1 spellings to one direct root-owned unit link."""
    link = Path("/run/systemd/system") / unit
    target = directory / unit
    assert fragment in (str(link), str(target))
    assert link.parent.resolve(strict=True) == link.parent and directory.resolve(strict=True) == directory
    parent = directory.lstat()
    assert stat.S_ISDIR(parent.st_mode) and stat.S_IMODE(parent.st_mode) == 0o555
    assert (parent.st_uid, parent.st_gid) == (0, 0)
    initial = link.lstat()
    declared = os.readlink(link)
    resolved = link.resolve(strict=True)
    meta = target.lstat()
    validate_unit_link(link, target, initial, declared, resolved, meta, Path(fragment).stat(),
                       hashlib.sha256(target.read_bytes()).hexdigest(), expected)
    final = link.lstat()
    assert os.path.samestat(initial, final) and initial.st_ctime_ns == final.st_ctime_ns
    after = target.lstat()
    assert os.path.samestat(meta, after) and meta.st_ctime_ns == after.st_ctime_ns
    assert os.path.samestat(parent, directory.lstat())
    assert os.path.samestat(meta, link.stat())


def validate_unit_link(link, target, entry, declared, resolved, meta, fragment_meta, actual, expected):
    assert link.parent == Path("/run/systemd/system") and link.name == target.name
    assert stat.S_ISLNK(entry.st_mode) and stat.S_IMODE(entry.st_mode) == 0o777
    assert (entry.st_uid, entry.st_gid, entry.st_nlink) == (0, 0, 1)
    assert declared == str(target) and resolved == target
    assert stat.S_ISREG(meta.st_mode) and stat.S_IMODE(meta.st_mode) == 0o444
    assert (meta.st_uid, meta.st_gid, meta.st_nlink) == (0, 0, 1)
    assert os.path.samestat(meta, fragment_meta) and actual == expected


def projected_controller(v,census):
    rows=census["checkpoint_227_controllers"]
    if rows and rows[0]["Id"]=="qa-227-checkpoint-98257605-retained-controller-v1.service":
        support=Path("/var/lib/jetstreamer/horizon227-98257605-verifier-projection-v1/verification-controller.py")
        checked(support,"9d7e2709f1a5a677e6125cb49383be12e0767b0dd34ee0d21bd599523a71b9ae")
        return runpy.run_path(str(support))["projected"](census)
    return v["projected_controller"](census)


def capacity_policy(census, bound):
    cap=census["capacity"]
    assert cap["fits"] and census["admission_issued"] is False and census["publication_authorized"] is False
    state=cap["protected_226_suffix_state"]
    assert state in ("verified-closed", "outside-quote")
    assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
    if state == "outside-quote":
        assert all(census[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
        fleet=bound(census["fleet"])
        assert (fleet["first_epoch"],fleet["last_epoch"]) == (201,300)
        [pair]=[row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]


def unit_properties(properties, unit, scope_sha=None):
    assert properties["LoadState"] == "loaded" and properties["DropInPaths"] == ""
    assert properties["FragmentPath"] in (str(STATE/unit), str(Path("/run/systemd/system")/unit))
    assert unit in (DISPATCH, COLLECTION)
    args = 'collect' if unit == COLLECTION else 'dispatch '+scope_sha
    command = f"argv[]=/usr/bin/python3 -IB {STATE/'verify-private.py'} {args} ;"
    assert properties["ExecStart"].count("argv[]=") == 1
    assert properties["ExecStart"].startswith("{ path=/usr/bin/python3 ; "+command)


def installed(v, h, scope_ref):
    result = h["bound"](h["reference"](NEW / "installation.json"))
    assert result["schema"] == f"foundation-epoch{EPOCH}-after231-dispatch-installation-v1"
    assert result["actor"] == ref(NEW / "verify-private.py", h["bound"](scope_ref)["actor"]["sha256"])
    assert result["watcher"] == ref(RUNTIME / "terminal-watcher.json", WATCH)
    assert result["admission_issued"] is False
    assert result["replaced_installation"] == ref(PREVIOUS/"installation.json", BEFORE["installation.json"])
    assert result["replaced_scope"] == ref(PREVIOUS/"dispatch-scope.json", BEFORE["dispatch-scope.json"])
    assert result["worker_scope"] == ref(STATE / "dispatch-scope.json", ORIGINAL_FILES["dispatch-scope.json"])
    assert result["prior_installation"] == ref(STATE / "installation.json", ORIGINAL_FILES["installation.json"])
    assert result["units"][COLLECTION] == ref(STATE / COLLECTION, ORIGINAL_FILES[COLLECTION])
    assert result["scope"] == scope_ref and result["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert not result["publication_authorized"] and not result["unit_started_by_operator"]
    for unit, folder in ((DISPATCH, NEW), (COLLECTION, STATE)):
        props = h["props"](unit, "LoadState,FragmentPath,DropInPaths,ExecStart")
        expected = result["units"][unit]
        assert h["reference"](folder / unit) == expected
        checked_unit_link(unit, folder, props["FragmentPath"], expected["sha256"])
        if unit == COLLECTION:
            unit_properties(props, unit)
        else:
            assert props["LoadState"] == "loaded" and not props["DropInPaths"]
            command = f"argv[]=/usr/bin/python3 -IB {NEW / 'verify-private.py'} dispatch {scope_ref['sha256']} ;"
            assert props["ExecStart"].count("argv[]=") == 1
            assert props["ExecStart"].startswith("{ path=/usr/bin/python3 ; " + command)
    return result


def dispatch(digest):
    v = original()
    h = v["helper"]()
    scope_ref = ref(NEW / "dispatch-scope.json", digest)
    scope = h["bound"](scope_ref)
    actor = h["reference"](Path(__file__).resolve())
    assert actor == scope["actor"] and Path(actor["path"]) == NEW / "verify-private.py"
    gate = checked(NEW / "source-gate.py", GATE)
    roster_bin, old = qualify(v, h, scope, runpy.run_path(gate["path"]))
    installation = installed(v, h, scope_ref)
    owner = h["verify_owner"](DISPATCH, ADMIN, 1 << 30)
    closed = v["drained_inputs"]()
    assert closed["registration"] == scope["registration"] and closed["watcher"] == scope["watcher"]
    assert h["bound"](closed["terminal"])["invocation_id"] == PRODUCER_IID
    dispatch_ref = h["publish"](NEW / f"dispatch-{owner['InvocationID']}.json", dict(
        owner=owner, closure=closed, actor=actor, scope=scope_ref, publication_authorized=False))
    s = v["plan"]()
    assert old["reader"] == s["reader"]
    shared = h["support_tools"]()
    held_receiver_ram = v["held_receiver_ram"]
    PRODUCER, WATCHER, GUARD, ARCHIVE = (v[k] for k in ("PRODUCER", "WATCHER", "GUARD", "ARCHIVE"))
    with v["admission_census"](h, roster_bin) as (reply, census):
        assert installed(v, h, scope_ref) == installation
        assert v["drained_inputs"]() == closed
        h["drained"](UNIT)
        h["drained"](COLLECTION)
        unused()
        assert census["verification_handoffs"][DISPATCH] == dispatch_ref
        owner_snapshot,controller_identity=projected_controller(v,census)
        assert owner_snapshot["capacity"] == census["capacity"]
        assert owner_snapshot["periodic_guards"] == census["periodic_guards"]
        owners,guards,extra,disk,ram=shared["live_scope"](owner_snapshot)
        mounts, mount_ram = held_receiver_ram(owners)
        ram += mount_ram
        assert {PRODUCER,WATCHER,UNIT,GUARD+".service"}.isdisjoint(owners)
        cpu=set(CPUS);excluded=cpu | set(SIBLINGS)
        for core in cpu:
            assert shared["cpus"](Path(f"/sys/devices/system/cpu/cpu{core}/topology/thread_siblings_list").read_text())=={core,core+64}
        assert all(excluded.isdisjoint(shared["cpus"](owner["AllowedCPUs"])) for owner in owners.values())
        assert all(excluded.isdisjoint(shared["cpus"](h["props"](g,"AllowedCPUs")["AllowedCPUs"])) for g in guards)
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask=os.sched_getaffinity(int(task.name))
                assert len(mask)==os.cpu_count() or mask.isdisjoint(excluded) or not (task/"cmdline").read_bytes(),task
            except (FileNotFoundError,ProcessLookupError):continue
        capacity_policy(census, h["bound"])
        cap=census["capacity"]
        assert census["filesystem_device"]==STATE.stat().st_dev==ARCHIVE.stat().st_dev
        fs=os.statvfs(STATE);mem=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))*1024
        margins=dict(disk=min(fs.f_frsize*fs.f_bavail,cap["available_disk_bytes"])-cap["required_disk_bytes"]-disk-EVIDENCE,
                     hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-(5<<30),
                     available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-(5<<30))
        assert min(margins.values())>=0,margins
        shared["assert_same_running"](owners,census)
        assert projected_controller(v,census)[1]==controller_identity
        assert h["reference"](RUNTIME / "terminal.json") == closed["terminal"]
        assert h["reference"](NEW / "dispatch-scope.json") == scope_ref
        assert h["reference"](scope["roster_release"]["path"]) == scope["roster_release"]
        assert h["verify_owner"](DISPATCH, ADMIN, 1 << 30) == owner
        assert 0 <= time.time() - census["recorded_unix_seconds"] <= 90
        unused()
        assert h["reference"](STATE / "dispatch-scope.json") == scope["worker_scope"]
        assert h["reference"](RUNTIME / f"dispatch-release-{RELEASE}.json") == old["roster_release"]
        fit = dict(controller227=controller_identity, ram_custody=mounts, additional_mount_ram_bytes=mount_ram,
                   census=reply, roster_release=scope["roster_release"], verification_roster=scope["native"],
                   fleet=scope["fleet"], margins=margins, owners=owners, supplemental=extra, cpus=sorted(cpu),
                   siblings=SIBLINGS, memory_bytes=5<<30, evidence_bytes=EVIDENCE)
        a = h["publish"](STATE / "admission.json", dict(actor=old["actor"], terminal=closed["terminal"],
            closure=closed, verifier=s["reader"], dispatch=dispatch_ref, scope=scope["worker_scope"],
            joint_scope=scope_ref, fit=fit, publication_authorized=False))
        assert v["drained_inputs"]() == closed
        opts=worker_properties()
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",old["actor"]["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)



def worker_properties():
    return (f"AllowedCPUs={AFFINITY}",f"CPUAffinity={AFFINITY}","MemoryMax=5G","MemorySwapMax=0","TasksMax=48",f"RuntimeMaxSec={L['seconds']}",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[0-9a-f]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
