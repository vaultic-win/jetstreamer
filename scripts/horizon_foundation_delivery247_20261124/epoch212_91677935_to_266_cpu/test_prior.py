"""Run the unchanged two older suites against their exact archived first generation."""
from pathlib import Path
from types import SimpleNamespace
import runpy
import unittest


HERE=Path(__file__).resolve().parent
B=SimpleNamespace(**runpy.run_path(str(HERE.parent/'epoch212_91677935_to_266/test_transition.py')))
H=SimpleNamespace(**runpy.run_path(str(HERE/'history212.py')))


def main():
    proof,d=H.records()
    archive=Path(proof['old_directory'])
    current=Path(H.C.prior(212)['package'])
    docs={}
    identity={current:archive.lstat()}
    for name,record in d['original'].items():
        H.C.relocated(record,archive)
        docs[current/name]=(archive/name).read_bytes()
        identity[current/name]=(archive/name).lstat()
    with B.in_memory(docs,dirs={current},attributes=identity):
        suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(t)
                                 for t in (B.DONOR.Metadata,B.Direct))
        result=unittest.TextTestRunner(verbosity=2).run(suite)
    if result.testsRun!=34 or not result.wasSuccessful():
        raise SystemExit(1)


if __name__=='__main__':main()
