"""Offline tests for the delivery and two independent verification lineages."""
from pathlib import Path
import hashlib
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"render.py"))
PEERS=json.loads((HERE/"peer-bindings.json").read_bytes())
def digest(data):
    return hashlib.sha256(data).hexdigest()


class Peers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values,cls.overlay=R["render"]()
        cls.delivery=cls.values[R["SOURCE"]]
        cls.module=cls.values[R["VMODULE"]]

    def test_retained_modules(self):
        self.assertEqual(len(self.values),19)
        self.assertIn(digest(self.module.encode()),self.delivery)
        self.assertEqual(self.overlay["changed"],[R["MODULE"],R["VMODULE"]])
        self.assertEqual(self.overlay["added"],[R["SOURCE"],*R["ACTORS"].values()])
        for old,alias,private,canonical in json.loads((HERE/"donor-overlay.json").read_bytes())["aliases"]:
            self.assertEqual(self.delivery.count('("'+old+'","'+alias+'","'+private+'","'+canonical+'")'),1)
            compiled=digest(self.values[old].encode())
            self.assertEqual(old in self.overlay["changed"],compiled!=private)

    def test_dispatch_only(self):
        for epoch,source in R["ACTORS"].items():
            actor=runpy.run_path(str(R["REPO"]/source))
            pins=PEERS[str(epoch)]
            self.assertEqual(actor["EPOCH"],epoch)
            self.assertEqual(actor["NEW"].name,pins["destination"])
            self.assertEqual(actor["STATE"].name,pins["state"])
            self.assertEqual(actor["V1"],pins["original"])
            self.assertEqual(actor["PRIOR"],pins["prior"])
            self.assertEqual(actor["PRIOR_RECEIPT"],pins["previous_receipt"])
            self.assertEqual(actor["WATCH_LEAF"],pins["watch_leaf"])
            self.assertEqual(actor["REGISTRATION"],pins["registration"])
            self.assertEqual(actor["WATCH"],pins["watcher"])
            self.assertEqual(actor["COLLECTOR"],pins["worker_collector"])
            self.assertEqual(digest((R["REPO"]/actor["ORIGINAL"]).read_bytes()),actor["V1"]["verify-private.py"])
            self.assertEqual(self.module.count(source),1)
            self.assertIn(actor["NEW"].name,self.module)
            self.assertIn(actor["SELECTOR"],self.delivery)
            self.assertIn(digest((R["REPO"]/source).read_bytes()),self.delivery)
            for key in ("DISPATCH","COLLECTION","UNIT"):
                self.assertIn(actor[key],self.module)
            for key in ("account_controller.py","account_controller_v1.py"):
                self.assertEqual(digest((HERE/key).read_bytes()),
                    actor["PROJECTOR_SHA" if key=="account_controller.py" else "ORIGINAL_PROJECTOR_SHA"])
            self.assertEqual(actor["NEW"]==actor["STATE"],False)
            self.assertEqual(actor["PREVIOUS"]==actor["STATE"],epoch==266)
            self.assertEqual(actor["COLLECTOR"].startswith("727c1fc1"),epoch==266)

    def test_cross_generation_scope(self):
        from copy import deepcopy
        for epoch,source in R["ACTORS"].items():
            a=runpy.run_path(str(R["REPO"]/source))
            pick=lambda k:a["ref"](a["NEW"]/k,digest(k.encode()))
            actor=pick("verify-private.py")
            actor["sha256"]=digest((R["REPO"]/source).read_bytes())
            scope=dict(epoch=epoch,schema=f"foundation-epoch{epoch}-{91692166 if epoch==212 else 115174703}-after256-dispatch-v1",
                publication_authorized=False,admission_issued=False,
                previous_dispatch=a["ref"](a["PREVIOUS"]/a["PRIOR_RECEIPT"],a["PRIOR"][a["PRIOR_RECEIPT"]]),
                controller_projection=a["ref"](a["NEW"]/"account_controller.py",a["PROJECTOR_SHA"]),
                handback_unit=a["DISPATCH"],collection_unit=a["COLLECTION"],verifier_unit=a["UNIT"],
                worker_scope=a["ref"](a["STATE"]/"dispatch-scope.json",a["V1"]["dispatch-scope.json"]),
                registration=a["ref"](a["RUNTIME"]/"cadence-registration.json",a["REGISTRATION"]),
                watcher=a["ref"](a["RUNTIME"]/"terminal-watcher.json",a["WATCH"]),
                actor=actor,verifier_cpus=[20,21] if epoch==212 else [56,57],private="a"*40,
                worker_actor=a["ref"](a["STATE"]/"verify-private.py",a["V1"]["verify-private.py"]),
                collector=dict(path="/var/lib/jetstreamer/horizon266-115174703-joint-controls-dec13-v2-collector/accepted-build.json",
                    sha256=PEERS["266"]["worker_collector"]),native=pick("native"))
            release=dict(schema="foundation-private-verification-roster-release-v1",producer_admitted=False,
                publication_authorized=False,build=scope["native"],roster=pick("roster"),source_revision=scope["private"])
            builds={role:dict(artifact=release["roster"],source_revision=scope["private"],tests_passed=True,
                publication_authorized=False,source_hashes={source:actor["sha256"],a["ORIGINAL"]:a["V1"]["verify-private.py"]},
                invocation_id="b"*32,pid1_success="s=synthetic",per_depfile_source_hashes={"libhorizon_singleton211_launch.d":{}},
                additional_exact_tests={a["SELECTOR"]:"test "+a["SELECTOR"]+" ... ok\n1 passed; 0 failed; 0 ignored"})
                for role in ("native","collector","fleet")}
            a["validate_pair"](scope,builds,release)
            for key in ("worker_actor","previous_dispatch","controller_projection","registration","watcher","collector"):
                bad=deepcopy(scope)
                bad[key]["sha256"]="c"*64
                with self.assertRaises(AssertionError,msg=key):
                    a["validate_pair"](bad,builds,release)

    def test_no_legacy_claim_overlap(self):
        module=self.values[R["MODULE"]]
        self.assertLess(module.index("publication256_recovery_v1::reconcile_fleet"),
                        module.index("publication256::reconcile_fleet"))
        self.assertIn("active_publication_256_recovery.as_ref().map_or",module)
        self.assertIn("!matches!(&quote, Some(Quote::FullReplay(full)) if full.epoch == 256)",module)
        self.assertIn("publication256_recovery_v1::active(n)",module)
        self.assertIn("publication256_recovery_v1::action(&root)",module)
        self.assertIn("publication256_recovery_v1::EVIDENCE",module)

if __name__=="__main__":
    unittest.main()
