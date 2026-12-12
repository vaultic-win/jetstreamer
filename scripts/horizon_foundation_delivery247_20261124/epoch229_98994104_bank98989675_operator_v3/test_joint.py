"""Read-only source and small receipt regressions. No fits, process checks or runtime actions."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
S = SimpleNamespace(**runpy.run_path(str(HERE/"seal_dispatch.py")))
LAUNCH = runpy.run_path(str(ROOT/S.V2/"seal_dispatch.py"))
G = runpy.run_path(str(ROOT/S.JOINT/"source_gate.py"))
EXTRA = json.loads((ROOT/S.JOINT/"prepared/control-selectors.json").read_bytes())
LEDGER = json.loads((ROOT/S.JOINT/"prepared/startup3-relocations.json").read_bytes())
ACTOR = runpy.run_path(str(HERE/"verify_private.py"))
GIT = G["git"]


def receipt(path, digest):
    raw = path.read_bytes()
    assert S.sha(raw) == digest
    return json.loads(raw)


def prior(label):
    name, digest = S.PRIOR[label]
    return receipt(S.V/name/"accepted-build.json", digest)


def synthetic(label):
    donor = prior(label)
    role = S.ROLES[label]
    paths, tests = S.expected(label, donor, EXTRA)
    rows = {}
    for key in paths:
        if key in LEDGER["canonical"]:
            rows[key] = LEDGER["canonical"][key]["sha256"]
        elif key in donor["source_hashes"]:
            rows[key] = donor["source_hashes"][key]
        else:
            rows[key] = S.sha(GIT("show", S.PRIVATE + ":" + key))
    kit = S.V / f"horizon-{S.STEM}-{role}"
    def ref(name):
        return dict(path=str(kit/name), sha256=S.sha(name.encode()))
    build = dict(source_hashes=rows, source_revision=S.PRIVATE,
                 artifact=ref("output/" + Path(donor["artifact"]["path"]).name),
                 additional_exact_tests={k:f"test {k} ... ok\n1 passed; 0 failed; 0 ignored" for k in tests},
                 invocation_id="1"*32, publication_authorized=False, tests_passed=True,
                 pid1_success="synthetic only", launch=ref("launch.json"), native_build=ref("output/build.json"))
    drain = dict(unit=f"qa-foundation-{S.STEM}-{role}.service", physically_drained=True,
                 publication_authorized=False, build=build["native_build"].copy(),
                 launch=build["launch"].copy(), pid1_success=build["pid1_success"], invocation_id=build["invocation_id"])
    return donor, build, drain


class Offline(unittest.TestCase):
    def test_joint_controls_and_prior_sources(self):
        S.check_preserved(G, LEDGER, S.RESTORED, S.RESTORED)
        for label in S.ROLES:
            donor, build, drain = synthetic(label)
            S.check_build(label, build, donor, EXTRA, drain)
            self.assertEqual(G["verify"](label, build, S.RESTORED, S.RESTORED), S.PRIVATE)
            self.assertTrue(set(LAUNCH["REQUIRED_TESTS"][label]) <= build["additional_exact_tests"].keys())
            for key in ("tests_passed", "publication_authorized", "source_revision", "invocation_id", "pid1_success"):
                self.assertRaises(AssertionError, S.check_build, label, dict(build, **{key:None}), donor, EXTRA, drain)
            for key in drain:
                self.assertRaises(AssertionError, S.check_build, label, build, donor, EXTRA, dict(drain, **{key:None}))
            for key in ("source_hashes", "additional_exact_tests"):
                changed = deepcopy(build)
                changed[key].pop(next(iter(changed[key])))
                self.assertRaises(AssertionError, S.check_build, label, changed, donor, EXTRA, drain)
            for test in S.EXTRA if label=="roster" else [next(iter(build["additional_exact_tests"]))]:
                changed = deepcopy(build)
                changed["additional_exact_tests"][test] = "0 passed; 0 failed; 1 ignored"
                self.assertRaises(AssertionError, S.check_build, label, changed, donor, EXTRA, drain)

    def test_stale_controls_and_wrong_264_verifier_are_rejected(self):
        for label in S.ROLES:
            donor, build, drain = synthetic(label)
            for revision in ("02e82fc94e26a3dca68f96b49b91682842c966d3", "a60b311d50bbb26d0991644f135c9c4ddac9983e"):
                stale = dict(build, source_revision=revision)
                self.assertRaises(AssertionError, S.check_build, label, stale, donor, EXTRA, drain)
            for version in ("dec12-v1","dec12-v2"):
                previous = dict(drain, unit=drain["unit"].replace("dec12-v3", version))
                self.assertRaises(AssertionError, S.check_build, label, build, donor, EXTRA, previous)
            if label != "collector":
                for source in (S.ACTOR, S.JOINT+"verify_private.py"):
                    changed = deepcopy(build)
                    changed["source_hashes"][source] = "0"*64
                    self.assertRaises(AssertionError, S.check_build, label, changed, donor, EXTRA, drain)

    def test_all_eight_compiled_and_retained_paths(self):
        for key in LEDGER["canonical"]:
            for field in ("compiled", "canonical_sha256", "previous_sha256", "sha256"):
                changed = deepcopy(LEDGER)
                changed["canonical"][key][field] = "0"*64
                self.assertRaises(AssertionError, S.check_preserved, G, changed, S.RESTORED, S.RESTORED)

    def test_exact_previous_release_and_protected_fields(self):
        def release(digest):
            return receipt(S.STATE/f"dispatch-release-{digest}.json", digest)
        old, previous = release(LAUNCH["OLD"]), release(S.PREVIOUS)
        seal = receipt(S.OPERATOR/"deployment-seal-receipt.json", S.OPERATOR_SEAL)
        fake = {label: label for label in S.ROLES}
        def compare(prev):
            return S.compare(old, prev, LAUNCH["compare_release"], seal, S.RESTORED, fake, fake)
        new = compare(previous)
        self.assertEqual(new["runtime_seal"], old["runtime_seal"])
        self.assertEqual(new["operator_seal"], previous["operator_seal"])
        self.assertEqual(new["sixth229_98994104"], dict(previous["sixth229_98994104"], collector="collector"))
        for key in previous["sixth229_98994104"]:
            changed = deepcopy(previous)
            changed["sixth229_98994104"][key] = None
            self.assertRaises(AssertionError, compare, changed)
        for key in ("publication_authorized", "runtime_seal", "boot_id", "schema", "native_builds", "admission_issued"):
            self.assertRaises(AssertionError, compare, dict(previous, **{key:None}))

    def test_invocation_and_semantic_gates(self):
        builds = {label: synthetic(label)[1] for label in S.ROLES}
        release = dict(native_builds=builds, collector=builds["collector"]["artifact"], roster=builds["roster"]["artifact"])
        refs = {row["artifact"]["path"]:row["artifact"] for row in builds.values()}
        def fake_git(*args):
            if args[0]=="rev-parse":
                return S.RESTORED.encode()
            return GIT(*args)
        fixture = dict(git=fake_git, bound=lambda b:b, ref=refs.__getitem__, verification_release=lambda:release,
                       run=lambda *args:'{"stub":true}')
        roster = ACTOR["verification_roster"]
        semantic = ACTOR["semantic"]
        with patch.dict(roster.__globals__, fixture):
            assert semantic.__globals__ is roster.__globals__
            self.assertEqual(roster(release, {"sha256":S.ACTOR_SHA}), release["roster"])
            self.assertEqual(semantic("synthetic"), {"stub": True})
            self.assertRaises(AssertionError, roster, release, {"sha256":"0"*64})
            for path in [*G["SUPPLEMENTS"].values(), *G["SUPPLEMENTS"]]:
                if not ("verification_handoff" in path or "retained230_next" in path):
                    continue
                def wrong_git(*args):
                    if args == ("show", S.RESTORED+":"+path):
                        return b"foreign"
                    return fake_git(*args)
                with patch.dict(roster.__globals__, git=wrong_git):
                    if "verification_handoff" in path:
                        self.assertRaises(AssertionError, roster, release, {"sha256":S.ACTOR_SHA})
                    else:
                        self.assertRaises(AssertionError, semantic, "synthetic")

    def test_inherited_verifier_lifecycle(self):
        def functions(path):
            return {node.name:ast.dump(node) for node in ast.parse(path.read_text()).body if isinstance(node, ast.FunctionDef)}
        original = functions(ROOT/S.OLD_ACTOR)
        new = functions(HERE/"verify_private.py")
        self.assertEqual(set(original), set(new))
        self.assertEqual({k for k in original if original[k] != new[k]}, {"dispatch", "semantic", "verification_roster"})
        prep = (HERE/"prepare_verification.py").read_text()
        self.assertIn(S.sha((HERE/"seal_dispatch.py").read_bytes()), prep)
        self.assertEqual(S.sha((HERE/"verify_private.py").read_bytes()), S.ACTOR_SHA)


if __name__ == "__main__":
    unittest.main()
