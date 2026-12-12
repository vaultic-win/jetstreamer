"""Metadata-only tests of the retained namespace and actual closed predecessor."""
import copy
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
fixture = runpy.run_path(str(HERE / "fixture.py"))
prepare = runpy.run_path(str(HERE / "prepare_namespace.py"))
render = runpy.run_path(str(HERE / "render_profile.py"))
V = prepare["V"]
OLD = prepare["OLD"]
read = lambda p: json.loads(Path(p).read_bytes())


class Namespace(unittest.TestCase):
    def test_workerless_fixture_uses_the_released_230_cores(self):
        self.assertEqual((fixture["CPU"], fixture["GUARD_CPU"]), (32, 46))
        for worker, guard in ((20,21), (20,46), (32,21), (46,32)):
            with self.assertRaises(AssertionError):
                fixture["static_scope"]({"worker_cpu":worker,"guard_cpu":guard}, {})

    def test_pinned_kernel_denial(self):
        prior = read(OLD / "stdout")
        log = prior["node_log"]
        trace = (OLD/"consumed-fixture-root/receipts/exec.trace").read_text()
        path = prior["denied_bound_executable"]
        validate = fixture["denied_worker_exec"]
        self.assertEqual(validate(log,trace,Path(path).parents[2]),path)
        for bad in (trace.replace("EACCES","ENOENT"),trace+trace):
            with self.assertRaises((ValueError,AssertionError)):
                validate(log,bad,Path(path).parents[2])

    def test_observed_input_identities(self):
        for row in read(OLD/"namespace-plan.json")["bindings"]:
            fixture["same_identity"](row)
            for key in ("size","inode","device","mode","ctime_ns","uid","gid","mtime_ns"):
                with self.assertRaises(AssertionError):
                    fixture["same_identity"](dict(row,**{key:row[key]+1}))

    def test_source_requires_compiler_and_exact_seam(self):
        plan = read(runpy.run_path(str(HERE/"bind_closure.py"))["PLAN"])
        terminal = read(V/"horizon230-99681184-retained-disk-dec11-v1/terminal.json")
        refs = dict(terminal=prepare["ref"](V/"horizon230-99681184-retained-disk-dec11-v1/terminal.json"))
        b = dict(actual_predecessor_checkpoint=terminal["private_output"]["terminal_checkpoint"],receipts=refs)
        candidate = {k:plan[k] for k in ("full","overlap","new","cold","intermediate")}
        candidate.update(schema="foundation-230-99689371-retained-source-candidate-v1",held_inputs=plan["input_bindings"],closed_predecessor=refs,seam=b["actual_predecessor_checkpoint"],fresh_gcs_metadata=False,replay_admitted=False,publication_authorized=False,raw_write_translation=False)
        build=dict(build_checkout_revision="4ff9d75e4e691486fedec1b594c40f473f41527f",cgroup_drained=True,actual_source_validation_succeeded=True,tests_passed=True,normal_test_count=6,pid1_success="s=fixture")
        prepare["source"](build,candidate,plan,b)
        for k in ("cgroup_drained","tests_passed","actual_source_validation_succeeded"):
            with self.assertRaises(AssertionError):
                prepare["source"](dict(build,**{k:False}),candidate,plan,b)
        for k in ("seam","intermediate","cold"):
            for field in candidate[k]:
                altered=copy.deepcopy(candidate); del altered[k][field]
                with self.assertRaises(AssertionError):
                    prepare["source"](build,altered,plan,b)

    def test_measured_namespace_negative(self):
        drain=read(OLD/"verified-drain.json")
        plan=read(OLD/"namespace-plan.json")
        scope,observed,sample=(prepare["read"](drain[k]) for k in ("scope","stdout","guard"))
        with self.assertRaises(AssertionError):
            render["evidence"](drain,scope,observed,sample,plan)
        d=dict(drain,schema="foundation-230-99689371-retained-namespace-drain-v1")
        render["evidence"](d,scope,observed,sample,plan)
        for k,v in (("kernel_worker_execve_errno","ENOENT"),("bound_worker_noexec",False),("readonly_inputs",3),("worker_started",True)):
            with self.assertRaises(AssertionError):
                render["evidence"](d,scope,dict(observed,**{k:v}),sample,plan)


if __name__ == "__main__":
    unittest.main()
