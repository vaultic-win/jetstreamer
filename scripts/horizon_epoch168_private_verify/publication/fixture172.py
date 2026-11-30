"""Exercise the epoch 172 preparer using a synthetic terminal report and the retained full pass."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
from unittest.mock import patch

p = runpy.run_path(str(Path(__file__).with_name("prepare172.py")))


def need_rejection(call):
    try:
        call()
    except (ValueError, KeyError):
        return
    raise AssertionError("accepted altered evidence")


def check_replacement():
    root = p["READER_ROOT"]
    qa = dict(path=str(root/"qa-1234567890123456789/acceptance.json"), sha256="a"*64)
    fields = dict(reader_commit=p["READER_COMMIT"], qualification=qa,
                  pipeline=dict(path=str(root/"output/horizon_pipeline"), sha256="b"*64),
                  full_verifier=dict(path=str(root/"output/verify_archive"), sha256="c"*64))
    attempt = dict(successor_reader=qa, plan={"path":"plan", "sha256":"d"*64})
    closed = dict(native_receipt={"path":"native"}, remote_playback={"path":"playback"})
    docs = {"plan": {**fields, "threads":42, "epoch_expectations":{"167": "only for 167"}},
            qa["path"]: {**fields, "schema":"horizon-current-reader-main-acceptance-v1",
                         "minimum_thread_stack_bytes":67108864, "source_artifact_correspondence_accepted":True,
                         "full_and_plugin_capabilities_accepted":True},
            "native": {"schema":"jetstreamer-horizon-r2-receipt-v1", "epoch":167, "remote_sha256_readback":True,
                       "current_reader_playback":closed["remote_playback"]},
            "playback": {"schema":"horizon-r2-current-reader-playback-acceptance-v1", "epoch":167,
                         "reader_plan":attempt["plan"], "qualification":qa}}
    read = p["successor_reader"]
    def check(documents):
        def document(binding, **kwargs):
            return documents[binding["path"]]
        with patch.dict(read.__globals__, document=document):
            return read(attempt, closed)
    assert check(docs) == fields
    for name, field, changed in (("plan","reader_commit","0"*40), ("playback","reader_plan",{}),
                                 ("native","remote_sha256_readback",False), (qa["path"],"pipeline",{}),
                                 (qa["path"],"minimum_thread_stack_bytes",1)):
        other = copy.deepcopy(docs)
        other[name][field] = changed
        need_rejection(lambda:check(other))
    return fields


def main():
    static, started, full = p["static_inputs"]()
    baseline, checked, manifest = p["reader_check"](static, full)
    replacement = check_replacement()
    # Compare against the fetched fixture worktree while the live publisher owns its repository.
    fixture = copy.deepcopy(static)
    repo = subprocess.check_output(["/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/git", "-C", str(Path(__file__).parent),
                                    "rev-parse", "--show-toplevel"], text=True).strip()
    fixture["plan_before_fresh_admission"]["repository"] = repo
    build_path = str(p["READER_ROOT"] / "output/BUILD_EVIDENCE.json")
    build_pin = dict(path=build_path, sha256="d"*64)
    build = dict(schema="horizon-167-local-compiled-reader-evidence-v1", commit=replacement["reader_commit"],
                 compiled_inputs={"jetstreamer-horizon/src/lib.rs":"e"*40},
                 artifacts={name:{"file":replacement[field]} for field,name in
                            (("pipeline","horizon_pipeline"), ("full_verifier","verify_archive"))})
    sources = {replacement["qualification"]["path"]:{"source_build_evidence":[build_pin]}, build_path:build}
    with patch.dict(p["current_source"].__globals__, document=lambda ref:sources[ref["path"]]):
        p["current_source"](fixture, checked, manifest, replacement=replacement)
        build["artifacts"]["verify_archive"] = {"file": {"sha256":"0"*64}}
        need_rejection(lambda:p["replacement_sources"](replacement))
    plan = started["plan"]
    local = dict(schema="horizon-172-independent-local-verification-v1", epoch=172, invocation=p["IID"],
                 admission=started["admission"], event=plan["event"], hash=static["archive_hash_evidence"],
                 full=full, archive_sha256=p["ARCHIVE_SHA"], exact_coverage=432000, canonical_writes=False,
                 canonical_r2_verified=False, opening_reader=plan["reader_branch"], closing_reader=plan["reader_branch"],
                 plugin=dict(path=str(p["SCAN"]/"plugin.json")))
    args = ["172", str(p["ARCHIVE"].parent), "--verify-only", "--threads","2",
            "--verification-report", local["plugin"]["path"]]
    local["playback"] = dict(exit=0, program=plan["pipeline"], argv=args)
    plugin = dict(schema="jetstreamer-horizon-plugin-playback-v1", source=str(p["ARCHIVE"].parent),
                  invocation=[plan["pipeline"]["path"],*args], full_epoch_verified=True,
                  expected_first_slot=74304000, expected_last_slot=74735999,
                  report=dict(epoch=172, worker_count=2, first_slot=74304000, last_slot=74735999, slots=432000,
                              blocks=384493, skipped=47507, transactions=220241274, entries=146041880,
                              transaction_updates=566732553, orphan_updates=64727301, epoch_updates=1,
                              stream_digest=list(range(32))))
    def validate(a,b):
        p["validate_playback"](a,b,static,started,full)
    validate(local,plugin)
    bads = [("local",("invocation",),"other"),("local",("full","sha256"),p["STATIC_SHA"]),
            ("local",("playback","exit"),127),("local",("exact_coverage",),431999),
            ("local",("closing_reader","compiled_inputs"),1),("plugin",("full_epoch_verified",),False),
            ("plugin",("report","transaction_updates"),0),("plugin",("report","stream_digest"),[1,2]),
            ("plugin",("report","first_slot"),74304001)]
    for kind, keys, value in bads:
        a,b = copy.deepcopy((local,plugin))
        item = a if kind=="local" else b
        for key in keys[:-1]:
            item=item[key]
        item[keys[-1]]=value
        need_rejection(lambda:validate(a,b))
    with tempfile.TemporaryDirectory(dir="/dev/shm") as temp:
        f=Path(temp)/"fixture"
        first=p["write_bytes_once"](f,b"pinned fixture")
        assert first==p["write_bytes_once"](f,b"pinned fixture") and f.lstat().st_nlink==1
        need_rejection(lambda:p["write_bytes_once"](f,b"different"))
    print(json.dumps(dict(retained_full=full, source_review=baseline, altered_reports_refused=len(bads),
                          idempotent_local_fixture=True, synthetic_playback=True, synthetic_reader_handoff=True,
                          publication_started=False)))


if __name__=="__main__":
    main()
