"""Exercise the epoch 172 preparer using a synthetic terminal report and the retained full pass."""
import copy
import json
from pathlib import Path
import runpy
import tempfile

p = runpy.run_path(str(Path(__file__).with_name("prepare172.py")))


def need_rejection(call):
    try:
        call()
    except (ValueError, KeyError):
        return
    raise AssertionError("accepted altered evidence")


def main():
    static, started, full = p["static_inputs"]()
    baseline, checked, manifest = p["reader_check"](static, full)
    p["current_source"](static, checked, manifest)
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
                          idempotent_local_fixture=True, synthetic_playback=True, publication_started=False)))


if __name__=="__main__":
    main()
