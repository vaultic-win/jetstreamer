"""Static policy checks only. No operational path is invoked."""
from pathlib import Path
import hashlib
import json
import re
import unittest

BASE = Path(__file__).resolve().parent
record = json.loads((BASE/"qualification.json").read_bytes())
sources = {p.name:p.read_text() for p in BASE.glob("*.rs")}

def review(ops, policy):
    for forbidden in (".upload_part(", ".complete_multipart_upload(", ".list_multipart_uploads(",
                      ".put_object(", ".delete_object(", ".get_object(", ".list_objects", "Command::new(",
                      "HORIZON_ACCESS_KEY_ID", "std::env::vars(", ".envs(", "EnvironmentFile=", "println!(\"{:?}"):
        assert forbidden not in ops
    for allowed in (".head_object()", ".create_multipart_upload()", ".abort_multipart_upload()"):
        assert ops.count(allowed)==1
    for token in ("with_max_attempts(1)", "dispatcher(self.gate)?", "closed(&plan)?",
                  "dispatcher(&gate)?", "private-pipe", "lock_line(&info", "actual",
                  "gate.epoch_claim.path==HANDOFF", "NoSuchUpload", "intent.json", "own-upload.json"):
        assert token in ops,token
    for key in ("epoch-253.jet", "epoch-253.jet.sha256", "solana-archive-with-accounts-data",
                "registration_sha256==REGISTRATION_SHA", "preparation_sha256==PREPARATION_SHA"):
        assert key in policy

class Review(unittest.TestCase):
    def test_surface(self):
        review(sources["main.rs"],sources["policy.rs"])
        forbidden=[".complete_multipart_upload(", ".list_multipart_uploads(", ".delete_object(",
                   ".put_object(", ".upload_part(", "Command::new(", "EnvironmentFile="]
        for extra in forbidden:
            with self.assertRaises(AssertionError):
                review(sources["main.rs"]+extra,sources["policy.rs"])
        for token in ("dispatcher(self.gate)?", "with_max_attempts(1)", "closed(&plan)?", "private-pipe"):
            with self.assertRaises(AssertionError):
                review(sources["main.rs"].replace(token,""),sources["policy.rs"])

    def test_tests_pinned(self):
        assert len(record["tests"])==len(set(record["tests"]))==14
        for p, h in record["source_hashes"].items():
            assert hashlib.sha256((BASE/Path(p).name).read_bytes()).hexdigest()==h
        assert not (BASE/"Cargo.toml").exists()
        assert 'ARCHIVE_SHA' not in sources["main.rs"]
        assert 'archive_sha256: plan.archive_sha256.clone()' in sources["main.rs"]
        selectors = set()
        for name, content in sources.items():
            prefix = {"engine.rs":"engine::tests", "policy.rs":"policy::tests",
                      "main.rs":"lock_tests"}[name]
            for fn in re.findall(r"#\[test\]\s*fn (\w+)\(", content):
                selectors.add(f"{prefix}::{fn}")
        assert selectors==set(record["tests"]),selectors^set(record["tests"])

if __name__=="__main__":
    unittest.main()
