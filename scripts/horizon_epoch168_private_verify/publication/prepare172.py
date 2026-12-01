"""Bind the original epoch 172 scan and serial publisher handoff for a native admission."""
import argparse
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROOT = RT / "epoch172-exact-publication-v1"
DELIVERY = RT / "epoch172-current-delivery-20261121-v1"
SCAN = DELIVERY / "verification-runs/scan-1795904129129590572"
OLD = RT / "epoch167-exact-publication-v1"
ARCHIVE = Path("/home/sol/.jetstreamer-private/epoch172-standard-lane-20261110-v1/full-metered-20261120-v1/ledger/epoch-172.jet")
ARCHIVE_SHA = "277695cb2f889e4345faa671827418d3e8e654a5b711c76c23bd2d47c034c240"
SIDE_SHA = "6649cae12044459032b9ef90c1b0f5b83e96bff90f6c06d72451968d683053f9"
STATIC_SHA = "0493af54eb5d630cdae02f5154cfc029c03343fafbc69850dacb4e3f32d90b90"
FULL_SHA = "192e5ab6ab5522380c4dac4b9a827a7692adb2bb80f7107ba5cff3a7f224a51a"
DISPATCH_SHA = "77f254fa496987038359ef438378307480d7f13bebcb81833db85b4f87ec76b5"
OLD_SEAL = "c68840b4ee986aa70cc6d56998a282f26a87a52ba0d4a3a2484162ff8403fa76"
OLD_EXE = "0524219909f6f39734187379cbbe935077d52ce9c0f8e3145a3e18b3026dfcd0"
READER_ROOT = RT / "epoch167-current-reader-20261130-v1"
READER_COMMIT = "bc853db9d046b8a53fc6036f22266a5e4eb7c664"
READER_FIELDS = ("reader_commit", "qualification", "pipeline", "full_verifier")
IID = "97b0da3fc0e24c5da1cdf4b4375ffacc"
UNIT = "horizon-172-original-private-verification-20261128-v1.service"
OLD_UNIT = "horizon-retained-publish-167-20261129-v1.service"
GOOD = "7ad2d189f7e94e70a38c781354912448"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(path, sha):
    return dict(path=str(path), sha256=sha)


def snapshot(path, *, owner=(0, 0), limit=4 << 20, writable=False):
    """Read bounded evidence, including the original producer's read-only checksum."""
    p = Path(path)
    need(p.resolve(strict=True) == p, "indirect path " + str(p))
    with os.fdopen(os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        s = os.fstat(stream.fileno())
        need(stat.S_ISREG(s.st_mode) and (s.st_uid, s.st_gid) == owner and s.st_nlink == 1
             and s.st_mode & (0o022 if writable else 0o222) == 0 and s.st_size <= limit, "unexpected evidence " + str(p))
        raw = stream.read(limit + 1)
        after = p.lstat()
        need(len(raw) == s.st_size and (s.st_dev, s.st_ino, s.st_ctime_ns) ==
             (after.st_dev, after.st_ino, after.st_ctime_ns), "evidence changed " + str(p))
    return pin(p, hashlib.sha256(raw).hexdigest()), raw


def document(binding, *, writable=False):
    result, raw = snapshot(binding["path"], writable=writable)
    need(result == binding, "changed document " + binding["path"])
    return json.loads(raw)


def archive_stamp():
    with os.fdopen(os.open(ARCHIVE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        s = os.fstat(f.fileno())
        a = ARCHIVE.lstat()
        need(ARCHIVE.resolve(strict=True) == ARCHIVE and (a.st_dev, a.st_ino, a.st_ctime_ns) ==
             (s.st_dev, s.st_ino, s.st_ctime_ns), "archive name changed")
        return dict(device=s.st_dev, inode=s.st_ino, length=s.st_size, uid=s.st_uid, gid=s.st_gid,
                    mode=s.st_mode, link_count=s.st_nlink, modified_seconds=s.st_mtime_ns // 10**9,
                    modified_nanoseconds=s.st_mtime_ns % 10**9, changed_seconds=s.st_ctime_ns // 10**9,
                    changed_nanoseconds=s.st_ctime_ns % 10**9)


def static_inputs():
    static = document(pin(ROOT / "PUBLICATION_STATIC_INPUTS.json", STATIC_SHA))
    started = document(static["verification_started"])
    hashed = document(static["archive_hash_evidence"])
    full_ref = pin(SCAN / "FULL.json", FULL_SHA)
    full = document(full_ref)
    dispatch = document(pin(SCAN / "DISPATCH.json", DISPATCH_SHA))
    p = started["plan"]
    archive = static["archive"]
    terminal = document(p["terminal"])
    event = document(p["event"])
    admission = document(started["admission"])
    template = static["plan_before_fresh_admission"]
    expected = document(template["epoch_expectations"]["172"])
    side, raw = snapshot(str(ARCHIVE) + ".sha256", owner=(1001,1003), limit=80)
    need(archive["path"] == str(ARCHIVE) and archive["sha256"] == ARCHIVE_SHA
         and archive["stamp"] == hashed["stamp"] == archive_stamp()
         and archive["stamp"]["length"] == template["maximum_archive_bytes"] == hashed["bytes"] == 114876760099
         and archive["stamp"]["inode"] == terminal["local_archive"]["inode"] == 115671061
         and terminal["local_archive"]["sha256"] == hashed["sha256"] == ARCHIVE_SHA
         and terminal["manager_terminal"]["MESSAGE_ID"] == GOOD and terminal["epoch"] == 172
         and event["terminal"] == p["terminal"] and event["committed_archive"] == terminal["local_archive"]
         and side == static["local_checksum"] == pin(str(ARCHIVE)+".sha256", SIDE_SHA)
         and raw == (ARCHIVE_SHA+"  epoch-172.jet\n").encode(), "archive, native producer terminal or checksum changed")
    need(static["epoch"] == p["epoch"] == 172 and started["admission"] == dispatch["admission"]
         and admission["fits"] and admission["owner"] == "/root" and admission["unit"] == UNIT
         and admission["deployment"] == dispatch["deployment"] and admission["plan"] == p
         and dispatch["submit_exit"] == 0 and dispatch["unit"] == UNIT
         and dispatch["manager"]["InvocationID"] == dispatch["invocation"] == started["invocation"]
         == full["invocation"] == hashed["invocation"] == IID
         and hashed["started"] == static["verification_started"] and full["hash"] == static["archive_hash_evidence"]
         and full["native"]["program"] == p["full_verifier"] == template["full_verifier"]
         and full["native"]["argv"] == p["full_args"] and full["native"]["exit"] == 0
         and p["archive"] == archive and p["pipeline"] == template["pipeline"] and template["threads"] == 2
         and p["measured_v2_provenance_sha256"] == expected["provenance_sha256"]
         and expected["parent_slot"] == 74303999 and expected["terminal_slot"] == 74735999,
         "different native verifier, admission, expectation or completed full pass")
    for field in ("stdout","stderr"):
        need(snapshot(full["native"][field]["path"])[0] == full["native"][field], "different full output")
    return static, started, full_ref


def validate_playback(local, report, static, started, full_ref):
    plan = started["plan"]
    playback = local["playback"]
    argv = ["172", str(ARCHIVE.parent), "--verify-only", "--threads", "2", "--verification-report", str(SCAN/"plugin.json")]
    p = report["report"]
    need(local["schema"] == "horizon-172-independent-local-verification-v1" and local["epoch"] == 172
         and local["invocation"] == IID and local["archive_sha256"] == ARCHIVE_SHA
         and local["exact_coverage"] == 432000 and not local["canonical_writes"] and not local["canonical_r2_verified"]
         and local["admission"] == started["admission"] and local["event"] == plan["event"]
         and local["hash"] == static["archive_hash_evidence"] and local["full"] == full_ref
         and local["opening_reader"] == plan["reader_branch"]
         and all(local["closing_reader"][key] == plan["reader_branch"][key] for key in
                 ("compiled_from", "compiled_inputs", "reader_comparison"))
         and re.fullmatch("[0-9a-f]{40}", local["closing_reader"]["fetched_commit"])
         and playback["exit"] == 0 and playback["program"] == plan["pipeline"] and playback["argv"] == argv
         and local["plugin"]["path"] == str(SCAN / "plugin.json")
         and report["invocation"] == [plan["pipeline"]["path"], *argv]
         and report["schema"] == "jetstreamer-horizon-plugin-playback-v1" and report["full_epoch_verified"] is True
         and report["source"] == str(ARCHIVE.parent) and report["expected_first_slot"] == p["first_slot"] == 74304000
         and report["expected_last_slot"] == p["last_slot"] == 74735999
         and (p["epoch"], p["worker_count"], p["slots"], p["blocks"], p["skipped"], p["transactions"],
              p["entries"], p["transaction_updates"], p["orphan_updates"]+p["epoch_updates"]) ==
             (172, 2, 432000, 384493, 47507, 220241274, 146041880, 566732553, 64727302)
         and len(p["stream_digest"]) == 32 and all(type(x) is int and 0 <= x <= 255 for x in p["stream_digest"]),
         "local verification receipt does not cover the exact accepted archive and matching full/plugin counters")


def scan_terminal(boot):
    ids = [GOOD, "d9b373ed55a64feb8242e02dbe79a49c", "be02cf6855d2428ba40df7e9d022f03d"]
    raw = subprocess.check_output(["/usr/bin/journalctl","-q","--no-pager","-o","json","_PID=1","_UID=0",
                                  "_BOOT_ID="+boot,"UNIT="+UNIT,"INVOCATION_ID="+IID,*["MESSAGE_ID="+i for i in ids]],
                                 timeout=20)
    rows = [json.loads(row) for row in raw.splitlines()]
    need(len(rows)==1 and rows[0]["MESSAGE_ID"]==GOOD and rows[0]["INVOCATION_ID"]==IID
         and rows[0]["UNIT"]==UNIT and rows[0]["_BOOT_ID"]==boot and rows[0]["__CURSOR"], "missing unique successful verifier exit")
    out = subprocess.run(["/usr/bin/systemctl","show",UNIT,"-p","Id,ActiveState,MainPID,ControlPID,Job,ControlGroup"],
                         capture_output=True,text=True,timeout=15)
    need(out.returncode in (0,4), "verifier manager unavailable")
    state = dict(line.split("=",1) for line in out.stdout.splitlines())
    need(state["Id"]==UNIT and state["ActiveState"]=="inactive" and state["Job"]==""
         and state["MainPID"]==state["ControlPID"]=="0" and not state["ControlGroup"]
         and not (Path("/sys/fs/cgroup/system.slice")/UNIT).exists(), "original verifier has not drained")
    return {key:rows[0][key] for key in ("MESSAGE_ID","INVOCATION_ID","UNIT","_BOOT_ID","_PID","_UID","__CURSOR","__REALTIME_TIMESTAMP")}


def successor_reader(attempt, closed):
    plan = document(attempt["plan"])
    qualification = attempt["successor_reader"]
    path = Path(qualification["path"])
    need(path.parent.parent == READER_ROOT and re.fullmatch(r"qa-[0-9]{19}", path.parent.name)
         and path.name == "acceptance.json" and plan["qualification"] == qualification
         and plan["reader_commit"] == READER_COMMIT, "different admitted replacement reader")
    accepted = document(qualification)
    need(accepted["schema"] == "horizon-current-reader-main-acceptance-v1"
         and accepted["reader_commit"] == READER_COMMIT
         and accepted["minimum_thread_stack_bytes"] == 67108864
         and accepted["source_artifact_correspondence_accepted"] is True
         and accepted["full_and_plugin_capabilities_accepted"] is True, "incomplete replacement reader qualification")
    for field, name in (("pipeline", "horizon_pipeline"), ("full_verifier", "verify_archive")):
        need(accepted[field] == plan[field] and plan[field]["path"] == str(READER_ROOT / "output" / name)
             and re.fullmatch(r"[0-9a-f]{64}", plan[field]["sha256"]), "different admitted reader binary")
    receipt = document(closed["native_receipt"], writable=True)
    playback = document(closed["remote_playback"], writable=True)
    need(receipt["schema"] == "jetstreamer-horizon-r2-receipt-v1" and receipt["epoch"] == 167
         and receipt["remote_sha256_readback"] is True
         and receipt["current_reader_playback"] == closed["remote_playback"]
         and playback["schema"] == "horizon-r2-current-reader-playback-acceptance-v1"
         and playback["epoch"] == 167 and playback["reader_plan"] == attempt["plan"]
         and playback["qualification"] == qualification, "different completed 167 playback")
    return {k: plan[k] for k in READER_FIELDS}


def predecessor(successor_seal=None):
    tools = "admission-tools-v1" if successor_seal is None else "admission-tools-current-reader-v2"
    digest = OLD_SEAL if successor_seal is None else successor_seal
    need(re.fullmatch(r"[0-9a-f]{64}", digest), "expected the sealed publisher SHA-256")
    directory = OLD / tools
    old_seal = pin(directory / "deployment-seal-receipt.json", digest)
    seal = document(old_seal)
    executable = directory / "publication"
    members = [m for m in seal["members"] if m["name"] == "publication"]
    need(seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1" and seal["destination"] == str(directory)
         and len(members) == 1 and members[0]["mode"] == "0555", "different serial publisher deployment")
    binary, raw = snapshot(executable, limit=16<<20)
    need(binary["sha256"] == members[0]["sha256"] and len(raw) == members[0]["bytes"]
         and (successor_seal is not None or binary["sha256"] == OLD_EXE), "different serial publisher binary")
    result = json.loads(subprocess.check_output([str(executable),"inspect-owner"],timeout=30))
    binding = result["owner"].get("closure")
    need(result["operator"]==old_seal and result["epoch"]==167 and result["unit"]==OLD_UNIT
         and result["owner"]["phase"]=="closed" and result["owner"]["credit"]==0 and binding
         and binding["path"]==str(OLD/"admission/CLOSED.json"), "epoch 167 still owns the serial publisher")
    closed = document(binding)
    actor = document(closed["actor"])
    attempt = document(closed["attempt"])
    need(closed["verified_native_ready_pair"] and closed["schema"]=="horizon-167-native-publication-close-v1"
         and closed["event"]["id"]==GOOD and closed["event"]["invocation"]==actor["invocation"]
         and actor["attempt"]==closed["attempt"] and attempt["operator"]==old_seal and closed["unit"]==OLD_UNIT,
         "incomplete serial publisher release")
    need(attempt["schema"] == "horizon-167-native-publication-attempt-v1" and attempt["unit"] == OLD_UNIT
         and actor["plan"] == attempt["plan"] and actor["boot"] == attempt["boot"]
         and ("successor_reader" in attempt) == (successor_seal is not None),
         "different predecessor admission")
    replacement = successor_reader(attempt, closed) if successor_seal is not None else None
    return binding, old_seal, binary, replacement


def write_once(path, data):
    raw = (json.dumps(data, sort_keys=True, indent=2)+"\n").encode()
    return write_bytes_once(path, raw)


def reader_check(static, full_ref):
    binding = pin(ROOT / "ANZA_VERIFIED_FULL_AND_CURRENT_READER_e2ce60c37e453ccdf026259a3c59edf243f55129.json",
                  "9a8453f84c3968fae697b585904d44661982bfa1feef1920596030e62fa17313")
    checked = document(binding)
    template = static["plan_before_fresh_admission"]
    manifest = document(static["compiled_input_manifest"])
    need(checked["epoch"] == 172 and checked["full_check"] == full_ref and checked["hash"] == static["archive_hash_evidence"]
         and checked["static"] == pin(ROOT/"PUBLICATION_STATIC_INPUTS.json",STATIC_SHA)
         and checked["full_verifier"] == template["full_verifier"] and checked["pipeline"] == template["pipeline"]
         and checked["source_manifest"] == static["compiled_input_manifest"] and checked["exact_reader_diff"] == []
         and checked["ordinary_uploader_diff"] == [] and checked["reader_commit"] == template["reader_commit"]
         and len(manifest["compared_paths"]) == checked["compared_paths"] == 187, "different reader equivalence evidence")
    return binding, checked, manifest


def replacement_sources(replacement):
    acceptance = document(replacement["qualification"])
    builds = [item for item in acceptance["source_build_evidence"]
              if item["path"] == str(READER_ROOT / "output/BUILD_EVIDENCE.json")]
    need(len(builds) == 1, "missing replacement reader build manifest")
    built = document(builds[0])
    need(built["schema"] == "horizon-167-local-compiled-reader-evidence-v1"
         and built["commit"] == replacement["reader_commit"]
         and all(built["artifacts"][name]["file"]["sha256"] == replacement[field]["sha256"]
                 for field, name in (("pipeline", "horizon_pipeline"), ("full_verifier", "verify_archive"))),
         "different replacement reader build or binaries")
    paths = built["compiled_inputs"]
    need(paths and all(isinstance(path, str) and path and not Path(path).is_absolute()
                       and ".." not in Path(path).parts and re.fullmatch("[0-9a-f]{40}", blob)
                       for path, blob in paths.items()), "missing compiled source bindings")
    return list(paths)


def current_source(static, checked, manifest, commit=None, replacement=None):
    # The admission owner fetches origin/account-updates in the plan's ordinary reader repository first.
    repo = static["plan_before_fresh_admission"]["repository"]
    def git(*args):
        return subprocess.check_output(["/usr/sbin/runuser","-u","sol","--","/usr/bin/git","-C",repo,*args],
                                       timeout=20,text=True).strip()
    head = git("rev-parse","refs/remotes/origin/account-updates")
    need(re.fullmatch("[0-9a-f]{40}",head) and git("remote","get-url","origin") == static["plan_before_fresh_admission"]["origin_url"],
         "different reader repository or branch")
    revision = commit or head
    need(re.fullmatch("[0-9a-f]{40}",revision), "invalid retained branch revision")
    git("merge-base","--is-ancestor",checked["fetched"],revision)
    git("merge-base","--is-ancestor",revision,head)
    reader_base = replacement["reader_commit"] if replacement else checked["fetched"]
    git("merge-base", "--is-ancestor", reader_base, revision)
    paths = manifest["compared_paths"]
    if replacement:
        compiled = replacement_sources(replacement)
        paths = [*paths, *compiled, "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".cargo", "vendor", "src",
                 "historical-runtime", "jetstreamer-plugin", "jetstreamer-utils", "jetstreamer-firehose",
                 "jetstreamer-horizon"]
    if git("diff", "--name-only", reader_base, head, "--", *paths):
        # The broader scope includes opt-in historical workers and guards.
        # After the locked default graph review, the only reader-scope change
        # was split227, imported by the standalone guard binary under its opt-in feature.
        # All 175 qualified reader inputs and the workspace resolution still match.
        reviewed = "abf145eef1c2ecca12c503f1fccea7c0e45b74a0"
        need(replacement and reader_base == READER_COMMIT
             and not git("diff", "--name-only", reader_base, head, "--", *compiled,
                         "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".cargo"),
             "compiled reader inputs changed since qualification")
        git("merge-base", "--is-ancestor", reviewed, head)
        need(not git("diff", "--name-only", reviewed, head, "--", *paths),
             "reader source scope changed after the locked-graph review")
    uploader_delta = git("diff", "--raw", "--no-abbrev", "--no-renames", checked["fetched"], head,
                         "--", *static["standalone_uploader_reviewed_paths"])
    # Foundation's 125058a9d exports hash_file to its private custody path.
    # These exact blob IDs bind the visibility-only edit in the ordinary uploader.
    qualified_export = (
        ":100644 100644 37dbaa012f9ac7d4c13caa689daae50ef29b6c0f "
        "bf06908e58e607f51b82852209658aee640acfb1 M\tjetstreamer-r2/src/current_reader.rs"
    )
    # The 226 staged command adds a dispatcher alias. Ordinary sync still calls
    # exactly the same plan, build-evidence and executable checks in qualified_reader.
    dispatcher = (
        ":100644 100644 e111a7ad46eee02f6c91f2d7bdefee095b81cf9c "
        "52eea85894145398e346a58e665441aac0842aba M\tjetstreamer-r2/src/main.rs"
    )
    # ab7cf5aff makes the same bound_file check callable from the staged 226 preparer.
    staged226 = {
        f":100644 100644 37dbaa012f9ac7d4c13caa689daae50ef29b6c0f {blob} M\tjetstreamer-r2/src/current_reader.rs\n{dispatcher}"
        for blob in ("b62a53f71ea752eff55c12671612a7807b2aeab9", "cd6ba53e0f230696c782e0a32d3537dbfd55d82c")
    }
    need(uploader_delta in ("", qualified_export) or uploader_delta in staged226,
         "ordinary uploader inputs changed since the qualified comparison")
    need(git("rev-parse","refs/remotes/origin/account-updates")==head,"reader branch moved during comparison")
    return revision


def prepare(install=False, successor_seal=None):
    static, started, full_ref = static_inputs()
    baseline, reviewed, manifest = reader_check(static, full_ref)
    verified, raw = snapshot(static["expected_local_completion"])
    need(verified["path"] == str(SCAN/"VERIFIED_LOCAL.json"), "unexpected acceptance path")
    local = json.loads(raw)
    plugin = document(local["plugin"])
    validate_playback(local,plugin,static,started,full_ref)
    for field in ("stdout","stderr"):
        item = local["playback"][field]
        need(item["path"]==str(SCAN/("playback."+field)) and snapshot(item["path"])[0]==item,
             "native playback output changed")
    boot = document(started["plan"]["terminal"])["manager_terminal"]["_BOOT_ID"]
    terminal = scan_terminal(boot)
    old, operator, executable, replacement = predecessor(successor_seal)
    ws = ROOT / "VERIFIED_INPUTS_FOR_ADMISSION.json"
    prior = json.loads(snapshot(ws)[1]) if ws.exists() else {}
    revision = current_source(static,reviewed,manifest,prior.get("reader_equivalent_through"),replacement)
    result = dict(schema="horizon-172-native-publication-inputs-v1", epoch=172, verified_scan=verified,
                  static=pin(ROOT/"PUBLICATION_STATIC_INPUTS.json", STATIC_SHA), full=full_ref,
                  archive=static["archive"], plugin=local["plugin"], counters=plugin["report"],
                  scan_terminal=terminal, scan_dispatch=pin(SCAN/"DISPATCH.json",DISPATCH_SHA),
                  prior_publication=old, reader_comparison=baseline, reader_equivalent_through=revision,
                  publication_started=False, r2_mutations=False)
    if replacement:
        result["replacement_reader"] = replacement
    raw = (json.dumps(result, sort_keys=True, indent=2)+"\n").encode()
    workspace = pin(ws,hashlib.sha256(raw).hexdigest())
    values = {"WORKSPACE": workspace["sha256"], "RECONCILED": verified["sha256"], "OLD_CLOSURE_SHA": old["sha256"]}
    data = "".join(f'pub(super) const {key}: &str = "{sha}";\n' for key,sha in values.items())
    if replacement:
        data += (f'pub(super) const OLD_SEAL: &str = "{operator["sha256"]}";\n'
                 f'const OLD_EXE: &str = "{executable["sha256"]}";\n')
    if install:
        need(os.geteuid()==0 and ROOT.resolve(strict=True)==ROOT and ROOT.stat().st_uid==0
             and stat.S_IMODE(ROOT.stat().st_mode)==0o700, "unexpected private preparation directory")
        need(write_once(ws,result)==workspace, "prepared workspace differs")
        write_bytes_once(ROOT/"pins172.rs",data.encode())
    return dict(workspace=workspace, native_build_include=str(ROOT/"pins172.rs"),
                native_pins_sha256=hashlib.sha256(data.encode()).hexdigest(), verified_scan=verified,
                predecessor=old, source=revision, published=False,
                rust_cfg=["publication_epoch172", "publication_epoch172_current_reader"] if replacement else ["publication_epoch172"])


def write_bytes_once(path, raw):
    # Link an anonymous, fsynced descriptor exactly once. A crash cannot leave
    # a second name for a published file or expose a partially written receipt.
    dir_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(".", os.O_TMPFILE | os.O_RDWR, 0o400, dir_fd=dir_fd)
        with os.fdopen(fd, "wb") as temp:
            temp.write(raw)
            temp.flush()
            os.fchmod(fd, 0o400)
            os.fsync(fd)
            libc = ctypes.CDLL(None, use_errno=True)
            if libc.linkat(fd, b"", dir_fd, os.fsencode(path.name), 0x1000) != 0:  # AT_EMPTY_PATH
                error = ctypes.get_errno()
                if error != errno.EEXIST:
                    raise OSError(error, os.strerror(error), path)
                need(snapshot(path)[1] == raw, "different existing evidence " + str(path))
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)
    return snapshot(path)[0]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("static", "check", "prepare"))
    parser.add_argument("--successor-seal-sha256", help="verified deployment seal of the resumed epoch 167 publisher")
    args=parser.parse_args()
    if args.action=="static":
        static, started, full = static_inputs()
        baseline, _, _ = reader_check(static, full)
        result=dict(full=full, invocation=started["invocation"], comparison=baseline, static_only=True)
    else:
        result=prepare(args.action=="prepare", args.successor_seal_sha256)
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
