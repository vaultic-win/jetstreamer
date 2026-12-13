"""Original strict-recovery semantic checks; no operational code."""
import re

def pin(path,digest):
    assert re.fullmatch("[0-9a-f]{64}",digest) and int(digest,16)
    return dict(path=str(path),sha256=digest)

def predecessor(p, prior, old, full, full_drain, strict, strict_drain, result, close):
    previous = p["previous_recovery"]
    assert prior["full_drain"]["sha256"] == previous["full_drain"]
    assert prior["strict_drain"]["sha256"] == previous["strict_recovery_drain"]
    assert prior["manifest"]["sha256"] == p["predecessor_manifest"]["sha256"]
    assert prior["terminal_raw_next_write_version"] == 112232703399
    assert prior["original_unit_succeeded"] is strict["original_unit_succeeded"] is strict_drain["original_unit_succeeded"] is False
    assert strict_drain["failure"] == strict["failure"] == prior["original_failure"]
    assert full["producer_invocation"] == strict["producer_invocation"] == prior["producer_invocation"]
    assert full["verified"] is full["full_poh_verified"] is strict["verified"] is strict["strict_overlap_verified"] is True
    assert (full["positions"],full["blocks"],full["skipped_slots"]) == (40250,37800,2450)
    for doc,drain,kind in [(full,full_drain,"full"), (strict,strict_drain,"strict")]:
        assert drain["guarded_producer_closed"] is drain["verifier_drained"] is True
        assert doc["verifier_invocation"] == drain["verifier_invocation"] and re.fullmatch("[0-9a-f]{32}",doc["verifier_invocation"])
        assert doc["publication_authorized"] is drain["publication_authorized"] is False
        assert doc["terminal"] == prior["terminal"] and drain["completion"] == prior[kind] and drain["pid1_success_cursor"]
    assert strict["verifier_invocation"] == close["worker_invocation"] != strict["failed_invocation"]
    assert result["strict_overlap_accepted"] is True and result["normalization_authorized"] is strict["normalization_authorized"] is False
    assert (result["positions"],result["blocks"],result["skips"]) == (32214,30300,1914)
    assert result["successor_drain"] == prior["full_drain"] and result["successor_verification"] == prior["full"]
    assert result["successor_terminal"] == prior["terminal"] and result["successor_archive"] == prior["archive"]
    assert result["successor_invocation"] == prior["producer_invocation"]
    assert result["plan"] == prior["comparison_plan"] == strict["comparison_plan"]
    assert strict["strict_overlap"] == strict_drain["strict_overlap"] == close["strict"] == prior["strict_result"]
    assert close["verification"] == prior["strict_drain"] and close["terminal"] == prior["terminal"]
    boot = old["bootstrap"]
    assert all(boot[k]==p["bootstrap"][k] for k in ("path","sha256","device","inode","mtime_ns","ctime_ns"))
    assert boot["bytes"] == p["bootstrap"]["size"] and old["bootstrap_stamp"] == p["inputs"][1]["stamp"]
    assert old["genesis"] == pin(p["bindings"][0]["path"],p["bindings"][0]["sha256"])
