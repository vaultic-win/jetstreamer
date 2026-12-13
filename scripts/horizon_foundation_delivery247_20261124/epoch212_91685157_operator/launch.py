"""Launch the stock epoch 212 private successor after standing admission."""
import hashlib
import json
import os
import re
import runpy
import stat
import sys
import time
from pathlib import Path

if not __debug__:
    raise RuntimeError("This launcher requires Python assertions")

BASE = Path("/var/lib/jetstreamer")
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-212-91685157-retained-v1')
STATE = Path('/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1')
UNIT = 'horizon-qualify-212-91685157-retained-disk-v1.service'
GUARD = 'horizon-212-91685157-retained-disk-protective-v1'
TERMINAL = 'epoch212-91685157-retained-disk-terminal-v1.service'
PROFILE = {'path': '/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1/profile.json', 'sha256': '489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40'}
PREFLIGHT = {'path': '/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1/preflight.json', 'sha256': '13de8a6e226fd44e356589c4880050cebc51ea7a0e12f04db371ad659edcb27d'}
STARTUP = {'path': '/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1/assets/disk_startup.py', 'sha256': '1141a90690ecce70da27e06aed3fe98d0b1c7c8bdc76f81c32292df719c600f9'}
VERIFIER = "foundation-212-91685157-retained-verification-dispatch-v1.service"
VERIFIER_INSTALL_PATH = BASE / "horizon212-91685157-retained-private-verification-v1/installation.json"
FIRST_WORKER_TIMEOUT = 240
STARTUP_SCOPE = "foundation212-91685157-retained-disk-startup-v1.scope"

COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"



OPERATOR=STATE.parent/'horizon212-91685157-noexec-issuer-dec12-v2'
ORIGINAL_REVISION='ddefcbe91f9987f8fbe0a0a6ea7aa18786264712'
OPERATOR_SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_operator/'
ORIGINAL_SEALS=('7ad10901c37708813b6c6cdb60b147de44028ecd8937ab65e97f8bbaaa5baaa2',
                'deaf75ea443c475676d4b9de97b86319d409300e1ef3aefb7fd8dc2c147e3c90')

def operator_contract(ops,revision,tip):
    ref,bound,git=ops["reference"],ops["bound"],ops["git"]
    assert re.fullmatch("[0-9a-f]{40}",revision)
    git("merge-base","--is-ancestor",ORIGINAL_REVISION,revision)
    git("merge-base","--is-ancestor",revision,tip)
    refs=[]
    for directory in (STATE,STATE/"assets",OPERATOR):
        receipt=ref(directory/"deployment-seal-receipt.json")
        sealed=bound(receipt)
        assert sealed["schema"]=="jetstreamer-sealed-deployment-receipt-v1"
        assert sealed["destination"]==str(directory)
        assert sealed["sealer_sha256"]=="2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
        assert all(sealed[k] is False for k in ("publication_authorized","replay_launch_authorized","r2_mutations","remote_mutations"))
        refs.append(receipt)
        if directory==OPERATOR:
            assert sorted(m["name"] for m in sealed["members"])==["issue.py","launch.py"]
        for member in sealed["members"]:
            name=member["name"]
            assert name==Path(name).name
            file=directory/name
            assert file.resolve(strict=True)==file and ref(file)["sha256"]==member["sha256"]
            st=file.lstat()
            assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
            if directory==OPERATOR:
                for commit in (revision,tip):
                    assert git("show",f"{commit}:{OPERATOR_SOURCE}{name}")==file.read_bytes(),name
    assert tuple(r["sha256"] for r in refs[:2])==ORIGINAL_SEALS
    assert ref(OPERATOR/"issue.py")["sha256"]=="1d7dcf8b56e588655a840da7bfbaf8191d1e48ab480c8c679fc860acdb456caa"
    return dict(schema="foundation-epoch212-root-noexec-issuer-v2",operator_revision=revision,
       build_revision=ORIGINAL_REVISION,launcher=ref(OPERATOR/"launch.py"),issuer=ref(OPERATOR/"issue.py"),
       runtime_seal=refs[0],assets_seal=refs[1],operator_seal=refs[2],original_launcher=ref(STATE/"launch.py"),
       original_startup=STARTUP,producer_image_unchanged=True,publication_authorized=False)


def common():
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def encoded(body):
    return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()


def reference(path, raw):
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}

FLAG = "--retained212-91685157-disk-quote"
MONITOR = "monitor-hourly212-91685157-retained-disk-terminal"
PHYSICAL = {*range(20, 26), *range(84, 90)}
PREDECESSOR = BASE / "horizon212-hourly-91635541-runtime-v2/terminal.json"
PREDECESSOR_POH = BASE / "horizon212-91635541-private-verification-v1/verified-drain.json"
PREDECESSOR_UNIT = "horizon-qualify-212-hourly-91635541-v2.service"
PREDECESSOR_GUARD = "horizon-212-hourly-91635541-protective-v2"
BANK_UNIT = "horizon-qualify-212-91642648-frozen-bank-dec11-v1.service"

VERIFICATION_SUPPORT = (
    ("qa-foundation-212-91635541-verification-dispatch-v1.service",
     "qa-foundation-212-91635541-private-verification-v1.service",
     BASE / "horizon212-91635541-private-verification-v1"),
    ("checkpoint-foundation-227-98241655-private-verification.service",
     "qa-foundation-227-98241655-private-verification-v1.service",
     BASE / "horizon227-98241655-private-verification-v1"),
    ("qa-foundation-227-98241655-overlap-dispatch-v1.service",
     "qa-foundation-227-98241655-strict-overlap-v1.service",
     BASE / "horizon227-checkpoint-98241655-retained-production-v1/strict-overlap-run-v1"),
    ("qa-foundation-230-99633916-verification-dispatch-v1.service",
     "qa-foundation-230-99633916-private-verification-v1.service",
     BASE / "horizon230-99633916-private-verification-v1"),
    ("qa-foundation-230-99633916-overlap-dispatch-v1.service",
     "qa-foundation-230-99633916-private-overlap-v1.service",
     BASE / "horizon230-99633916-private-overlap-v1"),
    ("qa-foundation-264-114086812-disk-poh-dispatch-v1.service",
     "qa-foundation-264-114086812-disk-poh-v1.service",
     BASE / "horizon264-114086812-retained-disk-poh-v1"),
    ("qa-foundation-266-115114663-verification-dispatch-v1.service",
     "foundation-266-through-115114663-full-poh-v1.service",
     BASE / "horizon266-through-115114663-full-poh-v1"),
)


def wait(check, timeout, reason):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result is not None:
            return result
        time.sleep(0.15)
    raise TimeoutError(reason)


def protected_floor(quote, profile):
    capacity = quote["capacity"]
    scope = quote["focused_212_quote"]
    assert quote["schema"] == "foundation-epoch212-91685157-retained-disk-roster-v1"
    assert quote["admission_issued"] is False and capacity["fits"] is True
    assert capacity["protected_226_suffix_state"] == "verified-closed"
    assert scope["profile"] == PROFILE and scope["preflight"] == PREFLIGHT
    assert set(scope["exclusive_online_cpus"]) == PHYSICAL
    assert scope["workspace_filesystem"] == "ext4" and scope["kernel_filesystem_quota"] is False
    assert scope["sampled_tree_cap_bytes"] == profile["disk_bytes_whole_tree"]
    assert scope["filesystem_guard_sampling_allowance_bytes"] == profile["filesystem_guard_sampling_allowance_bytes"]
    assert capacity["candidate_disk_bytes"] == profile["placement_home_bytes"]
    assert capacity["candidate_total_memory_bytes"] == (147 << 30) + (512 << 20)
    assert scope["predecessor_terminal"] == profile["predecessor_terminal"]
    assert scope["predecessor_poh_drain"] == profile["predecessor_poh_drain"]
    assert scope["bootstrap_bank_witness"] == profile["bootstrap_bank_witness"]
    minimum = scope["minimum_free_bytes"]
    assert minimum > 0 and minimum == capacity["protected_existing_disk_bytes"] - capacity["guard_floor_bytes"] + (128 << 20)
    return minimum


def require_bootstrap_turnover(ops, quote):
    ref, bound, props = (ops[k] for k in ("reference", "bound", "props"))
    scope = dict(quote["focused_212_quote"], predecessor_terminal=ref(PREDECESSOR), predecessor_poh_drain=ref(PREDECESSOR_POH))
    terminal_ref = scope["predecessor_terminal"]
    poh_ref = scope["predecessor_poh_drain"]
    assert terminal_ref == ref(PREDECESSOR) and poh_ref == ref(PREDECESSOR_POH)
    terminal = bound(terminal_ref)
    poh = bound(poh_ref)
    assert terminal["state"] == "checkpoint-verified" and terminal["last_slot"] == 91_635_541
    assert terminal["guard_drained"] and terminal["producer_drained"]
    assert terminal["private_output"]["native_manifest_complete_verified"]
    assert terminal["publication_authorized"] is poh["publication_authorized"] is False
    completion = bound(poh["completion"])
    assert completion["closure"]["terminal"] == terminal_ref and completion["full_poh_verified"] is True
    assert terminal["invocation_id"] == "1c9ce45593334e12b4c276f89346e30e"
    assert completion["closure"]["archive"] == terminal["private_output"]["archive"] and poh["pid1_success"]
    witness = bound(scope["bootstrap_bank_witness"])
    assert witness["producer_drained"] and witness["guard_drained"]
    freeze = witness["result"]
    assert freeze["comparison"]["consensus_match"] and not freeze["comparison"]["differing_consensus_fields"]
    assert freeze["checkpoint"]["slot"] == 91_635_541 and freeze["checkpoint"]["next_write_version"] == 92024232604
    assert freeze["reference"]["next_write_version"] == 92000597123 and freeze["replay_entries_processed"] == 0
    assert freeze["worker_handshake"]["backend_id"] == "solana-v1.6.16"
    assert freeze["reference"] == terminal["private_output"]["terminal_checkpoint"]
    assert freeze["checkpoint"]["write_count"] == 0 and freeze["reference"]["write_count"] == 982
    for stem in (PREDECESSOR_GUARD, BANK_UNIT.removesuffix(".service") + "-guard"):
        assert props(stem + ".timer", "ActiveState,Job") == {"ActiveState":"inactive","Job":""}
    for unit in (PREDECESSOR_UNIT, "epoch212-hourly-91635541-terminal-v2.service", "qa-foundation-212-91635541-private-verification-v1.service", PREDECESSOR_GUARD + ".service", BANK_UNIT, BANK_UNIT.removesuffix(".service") + "-guard.service"):
        owner = props(unit, "ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert owner["ActiveState"] in ("inactive", "failed")
        assert [owner[k] for k in ("MainPID", "ControlPID", "ControlGroup", "Job")] == ["0", "0", "", ""]
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    return terminal_ref, poh_ref


def predecessor_guard(ops, terminal):
    # The original producer and watcher both succeeded. The last guard ran after
    # PID 1 had recorded exit and is retained as an exhausted failed unit.
    guard=terminal["guard"]
    assert terminal["invocation_id"]=="024f341b6d3f4cd8a813d94616f2e1c8"
    assert terminal["producer"]["Result"]=="success" and terminal["producer"]["ExecMainStatus"]=="0"
    assert int(terminal["producer"]["ExecMainExitTimestampMonotonic"]) < int(guard["ExecMainStartTimestampMonotonic"])
    assert guard["Id"]=="horizon-212-91677935-retained-disk-protective-v1.service"
    assert guard["InvocationID"]=="f1aea8ce4bde48d68f0b84d487a3fce6"
    assert guard["ActiveState"]=="failed" and guard["Result"]=="exit-code" and guard["ExecMainStatus"]=="1"
    assert [guard[k] for k in ("MainPID","ControlPID","Job","ControlGroup")]==["0","0","",""]
    ops["drained"](guard["Id"],{k:guard[k] for k in ("ActiveState","MainPID","ControlPID","ControlGroup","Job",
        "InvocationID","Result","ExecMainStatus","ExecMainStartTimestampMonotonic","ExecMainExitTimestampMonotonic")})


def require_turnover(ops, quote):
    require_bootstrap_turnover(ops, quote)
    bound = ops["bound"]
    profile = bound(PROFILE)
    refs = profile["verified_overlap"]
    scope = quote["focused_212_quote"]
    assert scope["predecessor_terminal"] == refs["terminal"] == profile["predecessor_terminal"]
    assert scope["predecessor_poh_drain"] == refs["drain"] == profile["predecessor_poh_drain"]
    terminal, poh, done, drain, strict = [bound(refs[k]) for k in ("terminal", "full_poh", "completion", "drain", "prior_strict_overlap")]
    assert refs["original_unit_succeeded"] and profile["predecessor_original_unit_succeeded"]
    assert terminal["state"] == "checkpoint-verified" and terminal["producer_drained"] and terminal["guard_drained"]
    assert terminal["invocation_id"] == poh["producer_invocation"] == refs["producer_invocation"]
    assert poh["verifier_invocation"] == drain["verifier_invocation"] == refs["full_poh_invocation"] == refs["overlap_invocation"]
    assert done["full_poh"] == refs["full_poh"] and done["strict_overlap"] == refs["prior_strict_overlap"]
    assert drain["completion"] == refs["completion"] and drain["guarded_producer_closed"] and drain["pid1_success_cursor"].startswith("s=")
    assert done["strict_overlap_verified"] and done["full_poh_verified"] and strict["strict_overlap_accepted"]
    assert (poh["positions"],poh["blocks"],poh["skipped_slots"]) == (42394,37000,5394)
    assert (strict["first_slot"],strict["last_slot"],strict["raw_write_start"],strict["raw_write_end_exclusive"]) == (91635542,91671049,92024232604,92103290853)
    for key in ("archive","manifest"):
        row=terminal["private_output"][key];meta=Path(row["path"]).stat()
        assert row==poh[key] and tuple(row["identity"][k] for k in ("device","inode","bytes","mtime_ns","ctime_ns")) == (meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns,meta.st_ctime_ns)
    for unit in (terminal["unit"],"epoch212-91677935-retained-disk-terminal-v1.service","qa-foundation-212-91677935-retained-private-verification-v1.service","foundation-212-91677935-retained-verification-dispatch-v1.service","foundation-212-91677935-retained-verification-collect-v1.service"):
        ops["drained"](unit)
    predecessor_guard(ops, terminal)
    assert ops["props"]("horizon-212-91677935-retained-disk-protective-v1.timer","ActiveState,Job")=={"ActiveState":"inactive","Job":""}
    assert (strict["positions"],strict["blocks"],strict["skipped_slots"])==(35508,31000,4508)
    assert (refs["positions"],refs["blocks"],refs["skips"])==(42394,37000,5394)
    assert refs["checkpoint"]==terminal["private_output"]["terminal_checkpoint"]==profile["checkpoint_obligations"]["91677935"]
    assert refs["raw_write_end_exclusive"]==refs["checkpoint"]["next_write_version"]==92118811955
    return refs["terminal"], refs["drain"]


def installed_sources():
    local = "epoch212_91685157_retained/"
    return {
        local + "launch.py": STATE / "launch.py",
        local + "prepare_verification.py": STATE / "prepare_verification.py",
        local + "account_controller.py": STATE / "account_controller.py",
        local + "disk_startup.py": Path(STARTUP["path"]),
        local + "worker_exec_probe.py": STATE/"assets/worker_exec_probe.py",
        "epoch212_91685157_namespace_joint_v1014/mount_namespace.py": STATE/"assets/mount_namespace.py",
        "epoch230_99633916_disk_runtime/disk_layout.py": STATE / "assets/disk_layout.py",
        "epoch229_98977566_trace/epoch227_split_startup.py": STATE / "assets/epoch227_split_startup.py",
        "epoch229_demotion_startup.py": STATE / "assets/epoch229_demotion_startup.py",
    }


def profile_provenance(ops,profile,preflight):
    bound=ops["bound"]
    assert preflight["schema"]=="foundation-212-91685157-retained-disk-preflight-v1"
    assert preflight["positive_worker_eof_reaped"] and preflight["negative_worker_started"] is False
    assert preflight["protocol_frames_sent"]==0 and preflight["production_admitted"] is False
    compiled=bound(profile["compiled_source"])
    prospective=bound(profile["prospective_inputs"])
    assert compiled["worker"]==profile["worker"] and compiled["source"]==profile["source"]
    assert compiled["parent"]["node"]==profile["recovered_parent"]
    assert compiled["parent"]["worker"]==profile["worker"]
    assert compiled["parent"]["node"]["sha256"]==profile["node"]["sha256"]
    assert compiled["parent"]["confirmation"]==profile["parent_confirmation"]
    assert compiled["parent"]["verified_drain"]==profile["parent_verified_drain"]
    confirmation=bound(profile["parent_confirmation"])
    drain=bound(profile["parent_verified_drain"])
    assert confirmation["verified_drain"]==profile["parent_verified_drain"]
    assert confirmation["parent"]==drain["parent"]==profile["recovered_parent"]
    assert drain["tests_passed"] and drain["cgroup_drained"] and drain["mount_drained"]
    assert drain["test_transcripts"]==compiled["parent"]["test_transcripts"] and len(drain["test_transcripts"])==22
    assert drain["pid1_success_cursor"]==compiled["parent"]["compiler_cursor"]
    assert all(s.startswith("s=") for s in [drain["pid1_success_cursor"],confirmation["copy_pid1_success"],confirmation["readback_pid1_success"]])
    for key in ("argv","environment","worker","node","parent_confirmation","parent_verified_drain","source",
                "verified_overlap","strict_overlap_required","checkpoint_obligations",
                "exact_disk_namespace_fixture","copied_worker_fixture","worker_execution_route"):
        assert prospective[key]==profile[key],key
    assert profile["checkpoint_obligations"]["91677935"]==profile["verified_overlap"]["checkpoint"]
    assert profile["worker_execution_route"]["probe_protocol_frames"]==0
    rows=preflight["fixture_inputs"]
    assert len(rows)==6 and rows[:4]==profile["readonly_bindings"]
    assert rows[:4]==preflight["positive_inputs"][:4] and rows[-1]==preflight["positive_inputs"][-1]
    assert rows[-1]["sha256"]==profile["worker"]["sha256"]
    for phase,key,gate in (("workerless","exact_disk_namespace_fixture","qualified_namespace_stdout"),
                           ("worker-eof","copied_worker_fixture","copied_worker_stdout")):
        assert profile[key]==preflight[key]
        fixture=bound(profile[key])
        assert fixture["phase"]==phase and fixture["stdout"]==preflight[gate]
        assert fixture["parent_confirmation"]==profile["parent_confirmation"]
        assert fixture["producer_drained"] and fixture["guard_drained"] and fixture["scratch_drained"]
        assert fixture["replay_admitted"] is fixture["publication_authorized"] is False
        observed=bound(fixture["stdout"])
        assert observed["invocation"]==fixture["producer"]["InvocationID"]
        assert observed["protocol_frames_sent"]==0 and observed["replay_started"] is False
        assert observed["privileges_dropped"] and observed["readonly_inputs_noexec"] and observed["metadata_readonly_noexec"]
        if phase=="workerless":
            assert observed["kernel_worker_execve_errno"]=="EACCES" and observed["bound_worker_noexec"]
            assert not observed["worker_started"] and fixture["trace"]==preflight["denied_exec_trace"]
        else:
            assert fixture["negative"]==preflight["exact_disk_namespace_fixture"]
            q=observed["worker_exec_proof"]
            assert q["returncode"]==0 and q["child_reaped"] and q["stdin_bytes_sent"]==0
            assert not q["initialize_request_sent"] and not q["replay_requested"]
            assert q["guard_release"]==fixture["guard_copy"]["original"]
            assert q["copy"]["sha256"]==profile["worker"]["sha256"] and q["copy"]["identity"]["inode"]!=q["source_binding"]["inode"]


# The private build uses the canonical module paths. The published descendant
# restores the prior canonical bytes and includes an exact sibling of each new
# source. Check both forms, together with the previous publication aliases.
SOURCE_ALIASES = {'tools/singleton211-launch/src/native262/foundation_roster.rs': {'original_sha256': 'a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead', 'donor_copy': 'tools/singleton211-launch/src/native262/foundation_roster_delivery253.rs', 'donor_sha256': 'ada0ecb93416982c02cf942e5f3ec1697c8539b24375992121af0c9898f3c478', 'compiled_copy': 'tools/singleton211-launch/src/native262/foundation_roster_delivery253_retained212_v1.rs', 'compiled_sha256': '109f3c4ba49bb89aa6080280c8d36f7dde75de6d9fc5525507e11eeb5e8991b3'}, 'tools/singleton211-launch/src/native262/foundation_roster/focused.rs': {'original_sha256': 'fa9bd931395d2895c2a052c65a76f3f3976520f11ffc92c5151548ab15f97a6a', 'donor_copy': 'tools/singleton211-launch/src/native262/foundation_roster/focused_startup264_charges_v1.rs', 'donor_sha256': '909548a5142626088ef1cbfcd5f1034408204bbe9fbf2752e04b67ed2288b6fb', 'compiled_copy': 'tools/singleton211-launch/src/native262/foundation_roster/focused_delivery253_retained212_v1.rs', 'compiled_sha256': 'b4873a0585c781112c8c3f427b9e3a207b5c61c4419ab00e9dfa18e8999d3799'}, 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs': {'original_sha256': '96627cd3225eeaf234d7445fb99da63c5fd1c0edbe88a5551adb5a8c8f166a09', 'donor_copy': 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_joint230_dispatch_v1.rs', 'donor_sha256': '724b1dc098a922b8c3b3bae7d33b30763a55d74599327edef334b59a623f3953', 'compiled_copy': 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_delivery253_retained212_v1.rs', 'compiled_sha256': '466047bd7d25481bc4b79c5ee49ca0d47c49f5a8855eb5be432f879ecd32edb6'}, 'tools/singleton211-launch/src/native262/foundation_roster/disk230.rs': {'original_sha256': 'ef18f2e33596a7b50b2f04412cd8b862ac378574629af8855b67032f5e0a10e2', 'donor_copy': 'tools/singleton211-launch/src/native262/foundation_roster/disk230_startup264_v3.rs', 'donor_sha256': '334ce44f105142cec11de45ef3b22e14108510796884a96a09a43286e03531b5', 'compiled_copy': 'tools/singleton211-launch/src/native262/foundation_roster/disk230_startup264_v3.rs', 'compiled_sha256': '334ce44f105142cec11de45ef3b22e14108510796884a96a09a43286e03531b5'}, 'jetstreamer-r2/src/fleet/focused_foundation.rs': {'original_sha256': '65456930f1b643834cffdad15e7307bc0fd435e5920c69e084dd62343f051eba', 'donor_copy': 'jetstreamer-r2/src/fleet/focused_foundation_startup264_v3.rs', 'donor_sha256': 'be80663782ca7265a55515e8b9fb4b0137e0d5393e999fb2144eb9bff51a9782', 'compiled_copy': 'jetstreamer-r2/src/fleet/focused_foundation_delivery253_retained212_v1.rs', 'compiled_sha256': '9c858522b8b0018bc6789285a2ca1e6de7f04b128523f4f5c9fdcf26025f5437'}, 'tools/horizon266-overlap-compare/src/main_retained230_next.rs': {'original_sha256': '725429c69407c5bf27f9241399ec4c6a4f09686a8c89a5c219570bf9119edf0a', 'donor_copy': 'tools/horizon266-overlap-compare/src/main_retained230_next_startup264_v3.rs', 'donor_sha256': '28f284cdfbf3160fd7422e704e685ec7480edafcb95bffb7cb7ed98d848ebd2e', 'compiled_copy': 'tools/horizon266-overlap-compare/src/main_retained230_next_delivery253_retained212_v1.rs', 'compiled_sha256': 'e10b0f1177ccd268df130e41384ced432e9eb7dcd810d22e73e50fe6eb59e1fa'}, 'tools/horizon266-overlap-compare/src/terminal_retained230_next.rs': {'original_sha256': '9a65e2d205c7de2e775b0439db88d32b18310e06b609645944612acaf7808465', 'donor_copy': 'tools/horizon266-overlap-compare/src/terminal_retained230_next_startup264_v3.rs', 'donor_sha256': '40b2ab2af252e658bbca33d6cf5bf7080119b80bfc13ce2f517c08738ca9137c', 'compiled_copy': 'tools/horizon266-overlap-compare/src/terminal_retained230_next_delivery253_retained212_v1.rs', 'compiled_sha256': 'e865be9f1a90f01f7d8751ce2c89e58af597c9665b59a13a171fa022cfc7a48f'}, 'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs': {'original_sha256': '2cc47d902224864530ea3993253d99d40d10ce4e60aade49bb86f82fc2fb3ef9', 'donor_copy': 'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next_startup264_v3.rs', 'donor_sha256': '8a1aadb405cce6f2aa7f844928d50ccaa47dda5bd7d7ad9f9cbde9c00feb708b', 'compiled_copy': 'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next_delivery253_retained212_v1.rs', 'compiled_sha256': '2f8b7cdd37d73710081f3258f712443c988e89c8614d5f8fa3583c2c42e3dbc6'}}


def check_sources(git,build,tip):
    revision=build["source_revision"]
    refs=build["source_hashes"]
    assert refs and len(revision)==40
    git("merge-base","--is-ancestor",revision,tip)
    def digest(tree,name):
        return hashlib.sha256(git("show",f"{tree}:{name}")).hexdigest()
    for name, expected in refs.items():
        assert digest(revision,name)==expected,name
        if name in SOURCE_ALIASES:
            r=SOURCE_ALIASES[name]
            assert expected==r["compiled_sha256"],name
            assert digest(tip,name)==r["original_sha256"],name
            assert digest(tip,r["donor_copy"])==r["donor_sha256"],name
            name=r["compiled_copy"]
        assert digest(tip,name)==expected,name


def standing(ops, release_digest):
    ref, bound = ops["reference"], ops["bound"]
    assert re.fullmatch(r"[0-9a-f]{64}", release_digest)
    release_ref = {"path": str(STATE / f"dispatch-release-{release_digest}.json"), "sha256": release_digest}
    release = bound(release_ref)
    assert release["schema"] == "foundation-epoch212-91685157-retained-dispatch-release-v1"
    assert release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["admission_issued"] is release["publication_authorized"] is False
    enrolled = release["retained212_91685157"]
    assert enrolled["profile"] == PROFILE and enrolled["preflight"] == PREFLIGHT
    assert enrolled["launcher"] == ref(Path(__file__)) and enrolled["startup"] == STARTUP
    revision = release["operator_revision"]
    assert re.fullmatch(r"[0-9a-f]{40}", revision)
    tip = ops["git"]("rev-parse", "origin/account-updates").decode().strip()
    ops["git"]("merge-base", "--is-ancestor", revision, tip)
    assert revision==ORIGINAL_REVISION
    root_issuer=release["root_issuer"]
    assert root_issuer==operator_contract(ops,root_issuer["operator_revision"],tip)
    ops["git"]("merge-base", "--is-ancestor", "64b6d94f0b15373eed1b1920aa10c31605290aab", revision)
    tree = "scripts/horizon_foundation_delivery247_20261124/"
    installed = installed_sources()
    for source, target in installed.items():
        expected = ref(target)["sha256"]
        for commit in (revision, tip):
            assert hashlib.sha256(ops["git"]("show", f"{commit}:{tree}{source}")).hexdigest() == expected
    for title, artifact in (("collector", enrolled["collector"]), ("roster", release["roster"]), ("fleet", release["fleet"])):
        build = bound(release["native_builds"][title])
        assert build["artifact"] == artifact and build["tests_passed"] is True
        assert build["source_revision"] == revision or ops["git"](
            "merge-base", "--is-ancestor", build["source_revision"], revision) == b""
        check_sources(ops["git"],build,tip)
    assert not (STATE / "assets/__pycache__").exists()
    for artifact in (release["roster"], release["fleet"], enrolled["collector"], STARTUP):
        assert ref(artifact["path"]) == artifact
    assert ref(STATE / "profile.json") == PROFILE and ref(STATE / "preflight.json") == PREFLIGHT
    profile, preflight = bound(PROFILE), bound(PREFLIGHT)
    profile_provenance(ops, profile, preflight)
    assert preflight["native_mount_and_cli_preflight_passed"] and preflight["profile"] == PROFILE
    assert ref(profile["bootstrap_bank_witness"]["path"]) == profile["bootstrap_bank_witness"]
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    install = bound(ref(VERIFIER_INSTALL_PATH))
    scope = bound(install["scope"])
    assert scope["roster_release"] == release_ref and scope["guarded_replay_profile"] == PROFILE
    assert install["actor"] == scope["actor"] == ref(VERIFIER_INSTALL_PATH.parent / "verify-private.py")
    assert scope["handback_unit"] == VERIFIER and not scope["publication_authorized"]
    assert scope["verification_roster"] == release["native_builds"]["roster"]
    assert install["admission_issued"] is False and install["publication_authorized"] is False
    for name in (scope["handback_unit"], scope["collection_unit"]):
        loaded = ops["props"](name, "LoadState,ActiveState,Job,FragmentPath,ExecStart")
        assert loaded["LoadState"] == "loaded" and loaded["ActiveState"] == "inactive" and not loaded["Job"]
        assert Path(loaded["FragmentPath"]).resolve() == VERIFIER_INSTALL_PATH.parent / name
        assert str(scope["actor"]["path"]) in loaded["ExecStart"]
        assert ref(VERIFIER_INSTALL_PATH.parent / name) == install["units"][name]
    assert install["scope"]["sha256"] in ops["props"](VERIFIER,"ExecStart")["ExecStart"]
    trusted_collector(ops, release)
    return release_ref, release, profile


def verification_support(running):
    rows = {}
    for dispatcher, verifier, directory in VERIFICATION_SUPPORT:
        if dispatcher in running:
            invocation = running[dispatcher]["InvocationID"]
            assert re.fullmatch("[0-9a-f]{32}", invocation), dispatcher
            rows[dispatcher] = (directory / f"dispatch-{invocation}.json", "owner", 0)
        rows[verifier] = (directory / "launch.json", "owner", 64 << 20)
    return rows



def projected_controller(census):
    support = STATE / "account_controller.py"
    assert hashlib.sha256(support.read_bytes()).hexdigest() == "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"
    return runpy.run_path(str(support))["projected"](census)


def held_receiver_ram(owners):
    path = Path("/var/lib/jetstreamer/horizon229-98979572-parent-compiler-controls-dec10-v2/price-aux.py")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c"
    mounts = runpy.run_path(str(path))["receivers"]()
    charge = sum(row["application_ram_bytes"] for name, row in mounts.items()
                 if not row["active"] or name not in owners)
    return mounts, charge


def match_live(ops, quote):
    support = ops["support_tools"]()
    running = support["running"]()
    extra = verification_support(running)
    # The focused quote carries the same sealed owner and guard rows as a census.
    # Reuse only the support-accounting shape here. The fit below uses the actual
    # focused capacity, which already includes the full candidate reservation.
    owner_snapshot = quote | {"schema": "foundation-active-capacity-census-v1"}
    owner_snapshot, controller_identity = projected_controller(owner_snapshot)
    owners, guards, supplemental, extra_disk, extra_ram = support["live_scope"](owner_snapshot, extra)
    mounts, mount_ram = held_receiver_ram(owners)
    extra_ram += mount_ram
    for owner in owners.values():
        assert owner["AllowedCPUs"] and not support["cpus"](owner["AllowedCPUs"]) & PHYSICAL, owner["Id"]
    for name in guards:
        assert not support["cpus"](ops["props"](name, "AllowedCPUs")["AllowedCPUs"]) & PHYSICAL, name
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            assert len(affinity) == os.cpu_count() or not affinity & PHYSICAL or not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            continue
    capacity = quote["capacity"]
    storage = os.statvfs(ROOT.parent)
    current_ram = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                       if line.startswith("MemAvailable:"))
    margins = {
        "home": min(storage.f_bavail * storage.f_frsize, capacity["available_disk_bytes"]) -
        capacity["required_disk_bytes"] - extra_disk,
        "hard_ram": capacity["host_total_memory_bytes"] - capacity["required_hard_memory_bytes"] - extra_ram,
        "live_ram": min(current_ram, capacity["available_memory_bytes"]) -
        capacity["required_remaining_memory_bytes"] - extra_ram,
    }
    assert min(margins.values()) >= 0, margins
    assert 0 <= time.time() - quote["recorded_unix_seconds"] <= 90
    support["assert_same_running"](owners, quote)
    assert projected_controller(quote)[1] == controller_identity
    return {"controller227": controller_identity, "ram_custody": mounts, "additional_mount_ram_bytes": mount_ram, "owners": owners, "guard_units": sorted(guards), "support": supplemental, "margins": margins}


def write_plan(path, value):
    raw = encoded(value)
    with path.open("xb") as stream:
        os.fchown(stream.fileno(), 0, 1000)
        os.fchmod(stream.fileno(), 0o440)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return reference(path, raw)

def project(profile):
    assert not ROOT.exists() and ROOT.parent.stat().st_dev == STATE.stat().st_dev == profile["filesystem_device"]
    ROOT.mkdir(mode=0o700)
    os.chown(ROOT, 1000, 1000)
    for name in ("input", "ledger", "output", "receipts", "scratch", "state", "metadata"):
        directory = ROOT / name
        directory.mkdir(mode=0o700)
        os.chown(directory, 1000, 1000)
    for name, mode in (("startup", 0o755), ("tokens", 0o700), ("guard-receipts", 0o700)):
        (STATE / name).mkdir(mode=mode)
        os.chmod(STATE / name, mode)
    proofdir=STATE/"bootstrap-proof"
    proofdir.mkdir(mode=0o2750)
    os.chown(proofdir,0,1000)
    os.chmod(proofdir,0o2750)
    binds=[]
    startup=runpy.run_path(STARTUP["path"])
    rows=startup["execution_profile"](profile)["file_bindings"]
    for i,row in enumerate(rows):
        source,target=Path(row["path"]),Path(row["destination"])
        metadata=source.lstat()
        assert source.resolve()==source and stat.S_ISREG(metadata.st_mode) and metadata.st_nlink==1
        assert (metadata.st_dev,metadata.st_ino,metadata.st_size,metadata.st_ctime_ns,metadata.st_mtime_ns,
                metadata.st_uid,metadata.st_gid,stat.S_IMODE(metadata.st_mode))==tuple(
            row[k] for k in ("device","inode","size","ctime_ns","mtime_ns","uid","gid","mode"))
        if i==5:
            assert source==target==Path(profile["worker"]["path"]) and not source.is_relative_to(ROOT)
        else:
            assert target.is_relative_to(ROOT) and not source.is_relative_to(ROOT)
            target.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
            for directory in target.parents:
                if directory==ROOT: break
                info=directory.lstat()
                assert stat.S_ISDIR(info.st_mode) and info.st_uid in (0,1000)
                if info.st_uid==0: directory.chmod(0o755)
            with target.open("xb") as stream:
                os.fchmod(stream.fileno(),0o444)
        binds.append(f"{source}:{target}")
    assert len(binds)==6 and profile["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_16"]==rows[-1]["destination"]
    return binds

def worker_start_ticks(proc):
    return int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19])

def checked_worker_identity(proc, expected_sha, parent):
    # Guard workers are (PID, VMA count). Bind PID reuse independently using
    # stable process start ticks around the cgroup and executable observation.
    before = worker_start_ticks(proc)
    assert before > 0
    executable = proc / "exe"
    target=executable.readlink()
    assert target.name=="historical-worker" and target.parent.name=="bound-worker"
    assert target.is_relative_to(ROOT/"scratch") and not target.is_relative_to(ROOT/"scratch/worker-execution-proof")
    assert int((proc/"stat").read_text().rsplit(") ",1)[1].split()[1])==parent
    assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    with executable.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == expected_sha
    assert worker_start_ticks(proc) == before
    assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    return before

def exact_worker(ops, plan, profile, pid, invocation):
    for path in sorted((STATE / "guard-receipts").glob("sample-*.json")):
        sample = json.loads(path.read_bytes())
        if sample["producer_invocation_id"] != invocation or sample["workers"] == []:
            continue
        assert sample["plan_sha256"] == plan["sha256"] and sample["producer"]["pid"] == pid
        assert sample["guard_sha256"] == profile["guard"]["sha256"]
        assert sample["producer_stop_enabled"] and sample["trip_reason"] is None
        assert len(sample["workers"]) == 1
        proc = Path("/proc") / str(sample["workers"][0][0])
        try:
            checked_worker_identity(proc, profile["worker"]["sha256"],pid)
        except (FileNotFoundError, ProcessLookupError):
            continue
        if not runpy.run_path(STARTUP["path"])["native"].completed_sample(
            GUARD + ".service", sample["guard_invocation_id"]
        ):
            continue
        os.chmod(path, 0o400)
        return ops["reference"](path)
    return None

def trusted_collector(ops, release):
    COLLECTOR = Path(release["retained212_91685157"]["collector"]["path"])
    image = ops["reference"](COLLECTOR)
    assert image["sha256"] == release["retained212_91685157"]["collector"]["sha256"]
    assert COLLECTOR.lstat().st_nlink == 1
    for directory in COLLECTOR.parents:
        metadata = directory.lstat()
        assert stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o022
    return image

def runner_plan(profile, floor):
    return {
        "schema": "foundation-epoch212-91685157-retained-disk-startup-v1", "unit": UNIT, "profile": PROFILE,
        "run_root": str(ROOT), "guard": profile["guard"],
        "maximum_root_physical_bytes": profile["disk_bytes_whole_tree"],
        "node_sha256": profile["node"]["sha256"], "argv": profile["argv"],
        "guard_plan_path": str(STATE / "guard-plan.json"), "minimum_free_bytes": floor,
        "release_root": str(STATE / "startup"), "disk_layout_sha256": profile["ext4_layout_helper"]["sha256"],
    }


def start(ops, release, profile, quote_ref, quote, fit):
    ref, bound, publish, props, run = (ops[key] for key in ("reference", "bound", "publish", "props", "run"))
    floor = protected_floor(quote, profile)
    collector = trusted_collector(ops, release)
    turnover, _ = require_turnover(ops, quote)
    for name in (UNIT, GUARD + ".service", GUARD + ".timer", TERMINAL):
        assert props(name, "LoadState,ActiveState,Job") == {
            "LoadState": "not-found", "ActiveState": "inactive", "Job": "",
        }
    dispatch_release = ref(STATE / ("dispatch-release-"+hashlib.sha256(encoded(release)).hexdigest()+".json"))
    assert bound(dispatch_release)==release
    binds = project(profile)
    admission = publish(STATE / "admission.json", {
        "dispatch_release":dispatch_release,"private_verification_installed":ref(VERIFIER_INSTALL_PATH),
        "schema": "foundation-epoch212-focused-admission-v1", "epoch": 212, "profile": PROFILE,
        "preflight": PREFLIGHT, "bootstrap_custody": profile["bootstrap_custody"], "roster": quote_ref,
        "first_slot": 91_635_542, "first_recorded_slot": 91_635_542, "last_slot": 91_685_157,
        "minimum_free_bytes": floor, "bootstrap_bank_witness": profile["bootstrap_bank_witness"], "predecessor_terminal": turnover, "fit": fit,
        "admitted": True, "publication_authorized": False,
    })
    plan_body=runner_plan(profile,floor)
    host_ns=Path('/proc/1/ns/mnt').stat();self_ns=Path('/proc/self/ns/mnt').stat()
    assert (host_ns.st_dev,host_ns.st_ino)==(self_ns.st_dev,self_ns.st_ino)
    plan_body.update(host_mount_namespace=dict(device=host_ns.st_dev,inode=host_ns.st_ino),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    plan = write_plan(STATE / "runner-plan.json", plan_body)
    startup = runpy.run_path(STARTUP["path"])
    startup["scope"](bound(plan))
    properties = dict(profile["properties"], CPUAffinity="20-23", MemoryMax=str(profile["producer_ram_bytes"]),
                      NoNewPrivileges="yes", RuntimeMaxSec=str(profile["runtime_maximum_seconds"]))
    settings = tuple(f"{k}={v}" for k, v in properties.items()) + (
        "User=0", "Group=0", "PrivateMounts=yes", "CapabilityBoundingSet="+startup["mount_namespace"].CAPABILITY_NAMES, "AmbientCapabilities="+startup["mount_namespace"].CAPABILITY_NAMES, "Type=exec", "KillMode=control-group", "Restart=no",
        "OOMPolicy=kill", "TimeoutStopSec=15", "UMask=0077", f"ReadWritePaths={ROOT} {STATE}/bootstrap-proof",
        "NoExecPaths="+" ".join([item.split(":")[-1] for item in binds]
            +["/tmp","/var/tmp"]+[str(ROOT/x) for x in ("ledger","input","output","metadata","state")]),
        f"ReadOnlyPaths=/tmp /var/tmp {ROOT / 'ledger/compact-indexes'}",
        f"BindReadOnlyPaths={' '.join(binds)}", "StandardOutput=journal", "StandardError=inherit",
    )
    try:
        run("systemd-run", "--quiet", f"--unit={UNIT}", *(f"--property={item}" for item in settings),
            *(f"--setenv={key}={value}" for key, value in profile["environment"].items()),
            "/usr/bin/python3", "-IB", STARTUP["path"], "--bootstrap", plan["path"], plan["sha256"], timeout=15)
        ready = ROOT / "receipts/startup-ready.json"
        wait(lambda: ready if ready.is_file() else None, 15, "epoch 212 inert startup produced no readiness")
        identity = startup["native"].producer_identity(UNIT)
        invocation, pid = identity["producer_invocation_id"], identity["main_pid"]
        guard = publish(STATE / "guard-plan.json", {
            "schema": "jetstreamer-horizon-standalone-guard-plan-v1", "unit": UNIT,
            "invocation_id": invocation, "filesystem": "/home/ubuntu", "worker_root": str(ROOT),
            "minimum_free_bytes": floor, "maximum_root_physical_bytes": profile["disk_bytes_whole_tree"],
            "maximum_worker_vmas": 3_500_000, "receipt_directory": str(STATE / "guard-receipts"),
        })
        image = profile["guard"]
        assert ref(image["path"]) == image
        guard_args = (image["path"], guard["path"], "--plan-sha256", guard["sha256"], "--self-sha256", image["sha256"])
        run(*guard_args, "--validate-plan-only", timeout=10)
        run("systemd-run", "--quiet", f"--unit={GUARD}", "--on-active=150ms", "--on-unit-inactive=5s",
            "--timer-property=AccuracySec=100ms", "--property=Type=oneshot", "--property=AllowedCPUs=24",
            "--property=CPUAffinity=24", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
            "--property=TimeoutStartSec=20", "--property=StartLimitIntervalSec=0", *guard_args, timeout=15)
        startup_root = STATE / "startup" / invocation
        startup_root.mkdir(mode=0o755)
        startup_root.chmod(0o755)
        token_root = STATE / "tokens" / invocation
        token_root.mkdir(mode=0o700)
        issuer=release["root_issuer"]["issuer"]
        assert issuer==ref(OPERATOR/"issue.py")
        held = runpy.run_path(issuer['path'])["issue"](Path(plan["path"]), plan["sha256"])
        held['root_issuer']=release['root_issuer']
        held['verified_ready']=publish(STATE/'startup-ready-attested.json',held.pop('ready_document'))
        held['verified_remount']=publish(STATE/'startup-remount-attested.json',held.pop('remount_document'))
        execution_path=ROOT/'receipts/worker-execution-proof.json'
        wait(lambda: execution_path if execution_path.is_file() else None,15,'guarded worker copy/exec proof did not complete')
        execution_ref,execution,_=startup['native'].read_document(execution_path,1000)
        startup['worker_exec_probe'].validate_receipt(execution,startup['execution_profile'](profile),plan['sha256'],invocation,pid)
        assert execution['guard_release']==held['published_sample']
        scratch_proof=startup["worker_exec_probe"].verify_copy(ROOT,execution)
        assert scratch_proof["identity"]==execution["copy"]["identity"]
        assert execution["producer_mount_namespace"]==bound(held["verified_remount"])["private_mount_namespace"]
        assert execution["copy_mount"]==bound(held["verified_remount"])["exec_child"]
        assert startup["native"].producer_identity(UNIT)==identity
        held['worker_execution_source']=execution_ref
        held['worker_execution_proof']=publish(STATE/'worker-execution-proof.json',execution)
        approval=dict(schema='foundation-212-worker-execution-approval-v1',unit=UNIT,producer_invocation=invocation,runner_plan_sha256=plan['sha256'],source_proof=execution_ref,approved=True)
        held['worker_execution_approval']=startup['native'].publish_sample(startup_root/'worker-execution-approved.json',encoded(approval))
        startup_ref = publish(STATE / "startup-release.json", held)
        token = publish(token_root / "guard-admission.json", {
            "unit": UNIT, "invocation_id": invocation, "guard_plan": guard, "admission": admission,
            "guard_timer_invocation": held["timer"]["InvocationID"],
        })
        accepted = publish(STATE / "guard-release-fit.json", {
            "schema": "foundation-epoch212-91685157-disk-guard-release-fit-v1", "roster": quote_ref,
            "guard_plan": guard, "startup_release": startup_ref, "invocation_id": invocation,
            "publication_authorized": False,
        })
        sample = wait(lambda: exact_worker(ops, guard, profile, pid, invocation), FIRST_WORKER_TIMEOUT,
                      "invocation-bound guard did not observe the historical worker")
        runner = props(UNIT, "ActiveState,SubState,InvocationID,MainPID,NRestarts,LoadState,Result")
        assert runner == {
            "ActiveState": "active", "SubState": "running", "InvocationID": invocation,
            "MainPID": str(pid), "NRestarts": "0", "LoadState": "loaded", "Result": "success",
        }
        registration = publish(STATE / "cadence-registration.json", {
            "dispatch_release":dispatch_release,"private_verification_installed":ref(VERIFIER_INSTALL_PATH),
            "schema": "jetstreamer-historical-performance-launch-receipt-v1",
            "kind": "epoch212-private-91685157-retained-disk-window", "epoch": 212, "unit": UNIT,
            "run_root": str(ROOT), "invocation_id": invocation, "main_pid": pid,
            "process_start_ticks": identity["main_pid_start_ticks"], "bootstrap_slot": 91_635_541,
            "first_replay_slot": 91_635_542, "target_slot": 91_685_157, "terminal_slot": 91_685_157,
            "launched": True, "entry_replay_requested": True, "canonical_epoch_publication_authorized": False,
            "node_path": profile["node"]["path"], "worker": profile["worker"], "profile": PROFILE,
            "bootstrap_custody": profile["bootstrap_custody"], "admission": admission, "runner_plan": plan,
            "launch_token": token, "guard_plan": guard, "active_guard": sample, "guard_release_fit": accepted,
            "evidence": {"units": [{"unit": UNIT, "invocation_id": invocation, "main_pid": pid,
                                     "load_state": runner["LoadState"], "active_state": runner["ActiveState"],
                                     "sub_state": runner["SubState"], "restarts": int(runner["NRestarts"]), "result": runner["Result"]}]},
            "remote_mutations": False, "r2_mutations": False,
        })
        run("systemd-run", "--quiet", f"--unit={TERMINAL}", "--property=Type=exec", f"--property=OnSuccess={VERIFIER}",
            "--property=AllowedCPUs=25", "--property=CPUAffinity=25", "--property=MemoryMax=2G",
            "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=36240", "--property=NoNewPrivileges=yes",
            "--property=KillMode=control-group", "--property=TimeoutStopSec=10", "--property=Restart=no",
            "--property=UMask=0077", collector["path"], MONITOR, registration["sha256"], timeout=15)
        owner = props(TERMINAL, "ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,OnSuccess")
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "25" and owner["OnSuccess"] == VERIFIER
        watcher = publish(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch212-hourly-terminal-watcher-v1", "unit": TERMINAL,
            "registration": registration, "artifact": collector, "watcher": owner,
            "private_verification_installed": ref(VERIFIER_INSTALL_PATH), "publication_authorized": False,
        })
        return {"launch": registration, "first_live_guard": sample, "watcher": watcher}
    except Exception as error:
        # PID 1 must drain the exact producer before the protection timer is disarmed.
        if props(UNIT, "LoadState")["LoadState"] != "not-found":
            run("systemctl", "stop", UNIT, timeout=30)
        producer = props(UNIT, "ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert producer["ActiveState"] in ("inactive", "failed")
        assert (producer["MainPID"], producer["ControlPID"], producer["ControlGroup"], producer["Job"]) == (
            "0", "0", "", "",
        )
        assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
        for name in (GUARD + ".timer", GUARD + ".service", TERMINAL):
            if props(name, "ActiveState")["ActiveState"] in ("active", "activating", "deactivating"):
                run("systemctl", "stop", name, timeout=20)
        registration_path = STATE / "cadence-registration.json"
        if registration_path.is_file():
            registration_path.rename(STATE / "failed-cadence-registration.json")
        publish(STATE / "failed-startup.json", {"reason": repr(error), "publication_authorized": False})
        raise

def check_scope(ops, profile):
    startup = runpy.run_path(STARTUP["path"])
    plan = runner_plan(profile, 1)
    startup["scope"](plan)
    rejected = []
    for key, value in (("unit", PREDECESSOR_UNIT), ("profile", PREFLIGHT), ("minimum_free_bytes", 0),
                       ("maximum_root_physical_bytes", 1), ("node_sha256", "0" * 64),
                       ("argv", [profile["node"]["path"]])):
        try:
            startup["scope"](plan | {key: value})
        except AssertionError:
            rejected.append(key)
        else:
            raise ValueError(f"startup accepted a foreign {key}")
    startup["execution_profile"](profile)
    terminal, poh = require_turnover(ops, {"focused_212_quote": profile})
    return {"startup_scope_verified": True, "rejected_changed_inputs": rejected,
            "predecessor_terminal": terminal, "predecessor_poh": poh, "frozen_bank": profile["bootstrap_bank_witness"],
            "mounts": 6, "held_inputs":len(profile["readonly_bindings"]), "worker_started": False, "admission_issued": False}


def require_startup_scope():
    group = f"/system.slice/{STARTUP_SCOPE}"
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::{group}"
    controls = Path("/sys/fs/cgroup") / group.lstrip("/")
    assert (controls / "memory.max").read_text().strip() == str(512 << 20)
    assert (controls / "memory.swap.max").read_text().strip() == "0"

def main():
    assert __debug__ and os.geteuid() == 0 and len(sys.argv) == 3 and sys.argv[1] in ("check", "quote", "launch")
    os.umask(0o077)
    if sys.argv[1] == "launch":
        require_startup_scope()
    ops = common()
    release_ref, release, profile = standing(ops, sys.argv[2])
    if sys.argv[1] == "check":
        assert not ROOT.exists() and not (STATE / "admission.json").exists()
        print(json.dumps(check_scope(ops, profile), sort_keys=True))
        return
    folder = BASE / f"horizon262-foundation-roster-212-91685157-ext4-{time.time_ns()}"
    quote_ref = json.loads(ops["run"](release["roster"]["path"], str(folder), FLAG, timeout=70))
    assert quote_ref == ops["reference"](folder / "roster.json")
    quote = ops["bound"](quote_ref)
    protected_floor(quote, profile)
    turnover, predecessor_poh = require_turnover(ops, quote)
    if sys.argv[1] == "quote":
        fit = match_live(ops, quote)
        print(json.dumps({"quote": quote_ref, "release": release_ref, "predecessor_terminal": turnover, "predecessor_poh_drain": predecessor_poh,
                          "fit": fit, "production_admitted": False}, sort_keys=True))
        return
    with ops["cycle_lock"]():
        assert standing(ops, sys.argv[2])[0] == release_ref
        fit = match_live(ops, quote)
        # Before this point the bounded operator must not hide a pin on the
        # candidate's CPUs from the disjoint-placement check.
        os.sched_setaffinity(0, {24})
        print(json.dumps(start(ops, release, profile, quote_ref, quote, fit), sort_keys=True))


if __name__ == "__main__":
    main()
