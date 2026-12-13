"""Offline source-policy regressions. No control module, fit or provider invocation."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE/"qualified_release.py"))
X = runpy.run_path(str(HERE/"current_controls.py"))
R = json.loads((HERE/"accepted-controls.json").read_bytes())


class Gates(unittest.TestCase):
    def test_exact_controls(self):
        expected = [R[k]['sha256'] for k in Q['KEYS']]
        self.assertEqual(Q['arguments'](*expected),R)
        for n in range(7):
            bad=expected.copy()
            bad[n]='a'*64
            with self.assertRaises(AssertionError):Q['arguments'](*bad)

    def test_current_selection(self):
        p=dict(private="07acf786e60b46e32edc11dde81a2fd270dcbd55",release=R['release'],collector=R['collector'])
        for d,names in ((p,['native','fleet']),(s:={},['collector'])):
            d.update(builds={k:R[k] for k in names},drains={k:R[k+'_drain'] for k in names})
        i=dict(route="upload_controls253",joint_control=dict(sha256=Q["SPEC"]),delivery253=dict(claim=dict(sha256=Q["CLAIM"])),
               reviewed=dict(upload_controls253=p,startup=s),closed229=dict(strict=X["STRICT229"],full=X["FULL229"]))
        r=dict(release=R["release"],compiled_source_count=854,current_controls=i)
        Q["selection_fields"](R,r)
        for path in [("release",),("compiled_source_count",),("current_controls","closed229","strict"),
                     ("current_controls","delivery253","claim","sha256"),("current_controls","reviewed","startup","drains","collector")]:
            b=deepcopy(r)
            d=b
            for k in path[:-1]:d=d[k]
            d[path[-1]]='foreign'
            with self.assertRaises((AssertionError,TypeError)):Q["selection_fields"](R,b)

    def test_after_cut_strict(self):
        launch=dict(owner=dict(Id="u",InvocationID="abc",ControlGroup="c",MainPID="14"))
        row=dict(launch["owner"],ActiveState="active",SubState="running")
        fleet=dict(active=[],unit_census={"u":row},plan_sha256=X["LIVE_CUT"])
        gate=dict(state="blocked-qualification",evidence=[X["FULL229"]])
        plan=dict(gates={"229":gate},tracked_units=["u"])
        def check():X["handoff229"](fleet,plan,launch,[X["FULL229"]])
        check()
        row["MainPID"]="22"
        with self.assertRaises(AssertionError):check()
        fleet["plan_sha256"]="after";row["ActiveState"]="inactive"
        with self.assertRaises(AssertionError):check()
        gate["evidence"].append(X["STRICT229"]);check()
        gate["evidence"].pop(0)
        with self.assertRaises(AssertionError):check()

    def test_active_delivery_charge(self):
        D=dict(UNIT="u")
        r=dict(path="launch",sha256="e")
        docs=dict(completion=None,claim=dict(evidence=["a",r]))
        c=dict(owners={"u":{}},active_delivery_253_launch=r,capacity=dict(active_delivery_253_evidence_bytes=1<<30))
        Q["evidence"](c,D,docs)
        for value in (0,False,1<<29):
            c["capacity"]["active_delivery_253_evidence_bytes"]=value
            with self.assertRaises(AssertionError):Q["evidence"](c,D,docs)
        c=dict(owners={},capacity={})
        with self.assertRaises(AssertionError):Q["evidence"](c,D,docs)
        docs["completion"]={"genuine":"bound separately"}
        Q["evidence"](c,D,docs)

    def test_donor_diff(self):
        text=(HERE/"current_controls.py").read_text()
        restored=text.replace("{0,1},1<<30,128<<20","{18,19},2<<30,512<<20").replace("foundation-229-99001853-source-current-controls-v1","foundation-264-disposition-current-controls-v1")
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(),"fdc9395d4da7996e732a97959bb7d1ec17f58821cfee5992a8c33d011905d8de")
        for n,h in X["SOURCES"].items():self.assertEqual(hashlib.sha256((HERE/n).read_bytes()).hexdigest(),h)


if __name__=="__main__":unittest.main()
