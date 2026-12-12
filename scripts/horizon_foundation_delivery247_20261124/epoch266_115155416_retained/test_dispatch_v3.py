"""Offline source, policy and receipt tests. No services, census, or archive access."""
import ast
import copy
import inspect
import json
from pathlib import Path
import runpy
import unittest
import stat
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / "prepare_dispatch_v3.py"))
A = P["A"]
REVIEW = P["AUDIT"]
V2 = runpy.run_path(str(HERE / "repair_dispatch.py"))
REPO = HERE.parents[2]
V1 = runpy.run_path(str(HERE / "verify_private.py"))
V1_BODY = (HERE / "verify_private.py").read_bytes()
V3_BODY = (HERE / "repair_dispatch_v3.py").read_bytes()


def assignment(body, target):
    return next(node.value for node in ast.walk(ast.parse(body))
                if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == target for t in node.targets))


class DispatchLink(unittest.TestCase):
    def test_context_manager_constructs_before_any_census(self):
        # No entry into the real context here. Its body must remain lazy.
        broken = V1["admission_census"](None, None)
        self.assertTrue(inspect.isgenerator(broken))
        self.assertFalse(hasattr(broken, "__enter__"))
        broken.close()
        fixed = A["admission_census"](None, None)
        self.assertTrue(callable(fixed.__enter__) and callable(fixed.__exit__))
        fixed.gen.close()
        body = inspect.getsource(A["admission_census"])
        self.assertLess(body.index("--active-census-ready-226"), body.index('with h["cycle_lock"]():'))
        self.assertIn('with h["cycle_lock"]():\n        yield reply, census', body)

    def test_original_worker_and_collection_are_exact(self):
        self.assertEqual(P["digest"](V1_BODY), A["WORKER"])
        for name in ("STATE", "RUNTIME", "UNIT", "COLLECTION", "EVIDENCE"):
            self.assertEqual(V1[name], A[name])
        self.assertEqual(V1["DISPATCH"], A["OLD"])
        self.assertNotEqual(A["DISPATCH"], A["OLD"])
        self.assertEqual(A["ORIGINAL"], V1["ACTOR_SOURCE"])
        self.assertEqual(set(A["V1"]), {"verify-private.py", "installation.json", "deployment-seal-receipt.json",
                          "dispatch-scope.json", "SHA256SUMS", A["OLD"], A["COLLECTION"], f"dispatch-{A['FAILED']}.json"})
        self.assertNotIn("verify", A)
        self.assertNotIn("collect", A)
        self.assertNotIn("semantic", A)

    def test_worker_envelope_and_fit_are_unchanged(self):
        self.assertEqual(ast.dump(assignment(V1_BODY, "opts")), ast.dump(assignment(V3_BODY, "opts")))
        old = V1_BODY.decode()
        subset = old[old.index('        assert census["verification_handoffs"]'):
                     old.index('        assert h["reference"](RUNTIME/"terminal.json")==')]
        new = V3_BODY.decode()
        self.assertIn(subset, new)
        self.assertIn('old["actor"]["path"],"verify",a["sha256"]', new)
        self.assertIn('actor=old["actor"]', new)
        self.assertIn('scope=scope["worker_scope"]', new)
        self.assertIn('repair_scope=ref(scope_file, scope_sha)', new)
        self.assertIn('projected_controller(census)[1]==controller_identity', new)
        self.assertIn('assert v["drained_inputs"]() == closed', new)
        self.assertLess(new.index("with admission_census"), new.index('STATE / "admission.json"'))
        self.assertLess(new.index('STATE / "admission.json"'), new.index('"systemd-run"'))

    def test_admin_envelope_is_the_installed_unit(self):
        sha = A["V1"]["dispatch-scope.json"]
        original = P["render"](sha).replace(str(A["REPAIR"]).encode(), str(A["STATE"]).encode())
        self.assertEqual(P["digest"](original), A["V1"][A["OLD"]])
        self.assertEqual(P["digest"](P["COPIER"]["render"](sha)[A["COLLECTION"]].encode()),
                         A["V1"][A["COLLECTION"]])
        for bad in ("", "a" * 65, "-IB", "B" * 64):
            with self.assertRaises(AssertionError):
                P["render"](bad)

    def test_no_controller_projection_preserves_capacity(self):
        # The 227 replay/controller have already drained. The separately
        # registered strict comparison can still be present as a normal owner.
        controller = runpy.run_path(str(HERE / "account_controller.py"))
        doc = dict(owners={"qa-foundation-227-98257605-private-overlap-v1.service": {"unchanged": True}},
                   capacity={"required_disk_bytes": 999}, checkpoint_227_controllers=[])
        before = copy.deepcopy(doc)
        result, identity = controller["projected"](doc)
        self.assertIs(result, doc)
        self.assertEqual(result, before)
        self.assertIsNone(identity)
        self.assertEqual(P["digest"]((HERE / "account_controller.py").read_bytes()),
                         "49ea435d569eb2c8fad8e4595eb459b52b734198d1d594117809bf8466c832f5")

    def test_real_selector_and_rejection_policy(self):
        selectors = json.loads((HERE / "repair-selectors-v3.json").read_bytes())
        self.assertEqual(selectors, {"native": [{"selector": V2["SELECTOR"], "ignored": False},
                                                {"selector": A["SELECTOR"], "ignored": False}],
                                    "collector": [], "fleet": []})
        actor = dict(sha256=P["digest"](V3_BODY))
        native = dict(tests_passed=True, publication_authorized=False, pid1_success="s=example",
                      invocation_id="c" * 32, artifact={"path": "/fixture/horizon-native262-foundation-roster"},
                      source_hashes={A["SOURCE"]: actor["sha256"], A["ORIGINAL"]: A["WORKER"]},
                      additional_exact_tests={A["SELECTOR"]: f"test {A['SELECTOR']} ... ok\n"})
        fleet = dict(native, artifact={"path": "/fixture/jetstreamer-r2"})
        for kind, build in (("native", native), ("fleet", fleet)):
            A["accepted"](build, actor, kind)
            for key, value in (("tests_passed", False), ("publication_authorized", True),
                               ("pid1_success", ""), ("invocation_id", "unknown"),
                               ("artifact", {"path": "/fixture/wrong"})):
                with self.subTest(kind=kind, key=key), self.assertRaises(AssertionError):
                    A["accepted"](dict(build, **{key: value}), actor, kind)
            for path in (A["SOURCE"], A["ORIGINAL"]):
                changed = copy.deepcopy(build)
                changed["source_hashes"][path] = "0" * 64
                with self.assertRaises(AssertionError):
                    A["accepted"](changed, actor, kind)
        with self.assertRaises(AssertionError):
            A["accepted"](dict(native, additional_exact_tests={A["SELECTOR"]: "0 tests passed"}), actor, "native")

    def test_seal_cannot_target_existing_worker_or_expand_members(self):
        scope = {"actor": {"path": str(A["REPAIR"] / "verify-private.py"), "sha256": P["digest"](V3_BODY)}}
        rows, data = P["deployment"](scope, V3_BODY, Path("/fixture"))
        self.assertEqual(set(rows), {"verify-private.py", "dispatch-scope.json", A["DISPATCH"]})
        plan = json.loads(data)
        self.assertEqual(plan["destination"], str(A["REPAIR"]))
        self.assertNotEqual(A["REPAIR"], A["STATE"])
        receipt = dict(schema="jetstreamer-sealed-deployment-receipt-v1", plan_sha256=P["digest"](data),
                       destination=plan["destination"], sealer_sha256=P["SEALER"], remote_mutations=False,
                       r2_mutations=False, publication_authorized=False, replay_launch_authorized=False,
                       members=[dict(row, mode=f"{row['mode']:04o}", bytes=len(rows[row["name"]][0]))
                                for row in plan["members"]])
        P["verify_seal"](rows, data, receipt)
        for key, value in (("destination", str(A["STATE"])), ("publication_authorized", True),
                           ("plan_sha256", "0" * 64), ("sealer_sha256", "0" * 64),
                           ("members", receipt["members"] * 2), ("members", receipt["members"][:-1])):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                P["verify_seal"](rows, data, dict(receipt, **{key: value}))
        for key in ("name", "mode", "source", "sha256", "bytes"):
            bad = copy.deepcopy(receipt)
            bad["members"][0][key] = "wrong"
            with self.subTest(key=key), self.assertRaises(AssertionError):
                P["verify_seal"](rows, data, bad)


    def test_reject_wrong_manager_properties_or_exec(self):
        empty = dict(ActiveState="inactive", MainPID="0", ControlPID="0", ControlGroup="", Job="")
        sha = "a" * 64
        props = dict(empty, LoadState="loaded", Type="exec", TasksMax="64", KillMode="control-group",
                     Restart="no", PrivateNetwork="yes", NoNewPrivileges="yes", AllowedCPUs="63",
                     MemoryMax=str(1 << 30), MemorySwapMax="0", RuntimeMaxUSec="3min", UMask="0077",
                     DropInPaths="", User="",
                     ExecStart=f"{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {P['ARTIFACT']} dispatch {sha} ; }}")
        P["validate_properties"](props, sha, empty)
        for key, value in (("User", "1000"), ("RuntimeMaxUSec", "5min"), ("MainPID", "10"),
                           ("ActiveState", "active"), ("PrivateNetwork", "no"), ("TasksMax", "65"),
                           ("AllowedCPUs", "56"), ("MemoryMax", "infinity"), ("MemorySwapMax", "1"),
                           ("DropInPaths", "/tmp/wrong.conf"), ("ExecStart", props["ExecStart"] * 2),
                           ("ExecStart", props["ExecStart"].replace(" -IB ", " -O ")),
                           ("ExecStart", props["ExecStart"].replace(sha, "b" * 64)),
                           ("ExecStart", props["ExecStart"].replace(str(A["REPAIR"]), str(A["STATE"])))):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                P["validate_properties"](dict(props, **{key: value}), sha, empty)

    def test_deadline_and_scope_exclude_partial_success(self):
        verify = inspect.getsource(V1["verify"])
        semantic = inspect.getsource(V1["semantic"])
        collect = inspect.getsource(V1["collect"])
        for text in ("timeout=1420", "positions=21683,blocks=17200,skipped_slots=4483",
                     "strict_overlap_verified=True,overlap_positions=16747",
                     "compare-retained266-115155416-strict-overlap", 'hashlib.file_digest(body,"sha256")'):
            self.assertIn(text, verify)
        self.assertIn('timeout=1800 if args[0]=="compare-retained266-115155416-strict-overlap" else 120', semantic)
        self.assertIn("check-retained266-115155416-full-overlap-completion", collect)
        self.assertIn('h["clean_success"](UNIT,iid,boot)', collect)
        self.assertIn('h["drained"](UNIT)', collect)


    def test_distinct_dispatch_unchanged_v2_actor(self):
        self.assertEqual(P["digest"]((HERE / "repair_dispatch.py").read_bytes()),
                         "7145653d9ddc7743243b502dec7ec7b8e7e634464b7e2ad8d370c4157465373e")
        self.assertEqual(A["V1"], V2["V1"])
        self.assertEqual(A["STATE"], V2["STATE"])
        self.assertEqual(A["FAILED"], V2["FAILED"])
        self.assertEqual(A["TERMINAL"], V2["TERMINAL"])
        self.assertNotEqual(A["DISPATCH"], V2["DISPATCH"])
        self.assertNotEqual(A["REPAIR"], V2["REPAIR"])
        self.assertEqual(P["digest"](V3_BODY), REVIEW["ACTOR_SHA"])
        self.assertEqual(REVIEW["ACTOR"], A["SOURCE"])

    def test_direct_link_requires_exact_identity_and_ownership(self):
        link = Path("/run/systemd/system") / A["COLLECTION"]
        target = A["STATE"] / A["COLLECTION"]
        entry = dict(st_mode=stat.S_IFLNK | 0o777, st_uid=0, st_gid=0, st_nlink=1)
        target_stat = dict(st_mode=stat.S_IFREG | 0o444, st_uid=0, st_gid=0, st_nlink=1,
                           st_dev=66305, st_ino=66015558)
        digest = A["V1"][A["COLLECTION"]]
        args = dict(link=link, target=target, entry=SimpleNamespace(**entry), declared=str(target),
                    resolved=target, meta=SimpleNamespace(**target_stat), fragment_meta=SimpleNamespace(**target_stat),
                    actual=digest, expected=digest)
        validate = A["validate_unit_link"]
        validate(**args)
        for field, wrong in (("link", link.with_name("other.service")), ("link", Path("/tmp") / link.name),
                             ("declared", "/tmp/alias.service"), ("declared", "../" + target.name),
                             ("resolved", Path("/tmp/alias.service")), ("actual", "0" * 64)):
            with self.subTest(field=field), self.assertRaises(AssertionError):
                validate(**dict(args, **{field: wrong}))
        for field, template in (("entry", entry), ("meta", target_stat)):
            for key, value in (("st_uid", 1000), ("st_gid", 1000), ("st_nlink", 2),
                               ("st_mode", stat.S_IFREG | 0o644), ("st_mode", stat.S_IFDIR | 0o444),
                               ("st_mode", stat.S_IFLNK | 0o755)):
                bad = SimpleNamespace(**dict(template, **{key: value}))
                with self.subTest(field=field, key=key), self.assertRaises(AssertionError):
                    validate(**dict(args, **{field: bad}))
        for key in ("st_dev", "st_ino"):
            bad = SimpleNamespace(**dict(target_stat, **{key: target_stat[key]+1}))
            with self.subTest(key=key), self.assertRaises(AssertionError):
                validate(**dict(args, fragment_meta=bad))

    def test_manager_link_and_target_forms_require_original_single_command(self):
        unit = A["COLLECTION"]
        exe = (f"{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {A['STATE']}/verify-private.py collect ; "
               "ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }")
        validate = A["collector_properties"]
        for base in (Path("/run/systemd/system"), A["STATE"]):
            properties = dict(FragmentPath=str(base / unit), DropInPaths="", LoadState="loaded", ExecStart=exe)
            validate(properties)
            for field, bad in (("LoadState", "not-found"), ("DropInPaths", "/tmp/override.conf"),
                               ("FragmentPath", str(base / A["OLD"])), ("FragmentPath", "/tmp/" + unit),
                               ("ExecStart", exe * 2), ("ExecStart", exe.replace("path=/usr/bin/python3", "path=/bin/sh")),
                               ("ExecStart", exe.replace(" -IB ", " -O ")), ("ExecStart", exe.replace(" collect ;", " collect x ;")),
                               ("ExecStart", exe.replace(str(A["STATE"]), str(A["REPAIR"])))):
                with self.subTest(field=field), self.assertRaises(AssertionError):
                    validate(dict(properties, **{field: bad}))

    def test_only_exact_qualified_registry_can_be_relocated(self):
        self.assertEqual(A["MODULE"], REVIEW["MODULE"])
        self.assertEqual(A["PRIVATE_MODULE"], REVIEW["COPY"])
        registry = (REPO / A["PRIVATE_MODULE"]).read_bytes()
        # These tests run on both the private build checkout and the restored tip.
        original = V1["git"]("show", REVIEW["ACTIVE"] + ":" + A["MODULE"])
        self.assertEqual(P["digest"](original), REVIEW["LEGACY_SHA"])
        self.assertEqual(P["digest"](registry), REVIEW["PRIVATE_SHA"])
        proof = A["registry_proof"](registry, registry, original, registry)
        self.assertEqual(proof["published"], A["ref"](REVIEW["COPY"], REVIEW["PRIVATE_SHA"]))
        for index in range(4):
            operands = [registry, registry, original, registry]
            operands[index] += b" "
            with self.subTest(index=index), self.assertRaises(AssertionError):
                A["registry_proof"](*operands)
        with self.assertRaises(AssertionError):
            A["registry_proof"](original, original, original, original)

    def test_no_extra_or_missing_compiled_input_or_changed_depfile(self):
        module = REVIEW["MODULE"]
        old = dict(normal="b"*64, **{module: REVIEW["LEGACY_SHA"]})
        donor = dict(source_hashes=old, per_depfile_source_hashes={"lib.d": old, "exe.d": {"normal": "b"*64}})
        qualified = dict(old, **{module: REVIEW["PRIVATE_SHA"], A["SOURCE"]: P["digest"](V3_BODY)})
        rev = "b" * 40
        result = dict(tests_passed=True, publication_authorized=False, source_revision=rev,
                      source_hashes=qualified, per_depfile_source_hashes={"lib.d": qualified, "exe.d": {"normal": "b"*64}})
        validate = REVIEW["compare_private"]
        self.assertEqual(validate(donor, result, rev), 3)
        for field, change in (("tests_passed", False), ("publication_authorized", True), ("source_revision", "c"*40),
                              ("source_hashes", dict(qualified, extra="d"*64)), ("source_hashes", old),
                              ("source_hashes", dict(qualified, normal="c"*64)),
                              ("per_depfile_source_hashes", donor["per_depfile_source_hashes"]),
                              ("per_depfile_source_hashes", {"lib.d": qualified})):
            with self.subTest(field=field), self.assertRaises(AssertionError):
                validate(donor, dict(result, **{field: change}), rev)


if __name__ == "__main__":
    unittest.main()
