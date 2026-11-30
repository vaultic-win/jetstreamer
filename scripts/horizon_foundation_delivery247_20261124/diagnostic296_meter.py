"""Track the private epoch 296 diagnostics and epoch 230 gap replay."""

from pathlib import Path

from ordinary249.delivery248 import V, bound, props, ref


LOADER = "loader-upgrade-focused-v2"
GAP = "short-gap-v1"
HOURLY_230 = "middle-hourly-first-v1"
SECOND_HOURLY_230 = "middle-hourly-second-v1"
FIRST_7871_230 = "first-7871-v1"
V1627_230 = "v1627-window-v1"
ADJACENT_230 = "adjacent-99445304-v1"
NEXT_V1627_230 = "next-v1627-99468089-v1"
NEXT_V1627_230_PROFILE_SHA = "f289cdf8e6c6d85f387a2deac22c2c7ef19fcb1b4b98bc75230162a2cbf71447"
NEXT_V1627_230_PREFLIGHT_SHA = "c54b1b9fc120a920e23d220b3d223565b7e0a5cd92f6206103c426b545431c48"
RETRY_NEXT_V1627_230 = "next-v1627-99468089-v2"
RETRY_NEXT_V1627_230_PROFILE_SHA = "eaaff300d82fe6576331b49876b910e5f296efb61e19a5239505554ac209c95e"
RETRY_NEXT_V1627_230_PREFLIGHT_SHA = "c091acc448841a3051c5954347f478d749d1c9766ce0f8dfca88bea39cbe1cd9"
SUCCESSOR_REPLAY_230 = "successor-99516304-v1"
SUCCESSOR_REPLAY_230_PROFILE_SHA = "5a3fbf5e9cc3289a374a2cf54b6b78f3dfa859bb92d54b75625ea1f3daa204a2"
SUCCESSOR_REPLAY_230_PREFLIGHT_SHA = "a91b6d9623091e5e4e830f9889fc3d4d4f814947b804d5e01d5070845c594d0e"
FOLLOWING_REPLAY_230 = "following-99524336-v1"
FOLLOWING_REPLAY_230_PROFILE_SHA = "a2c08987ff645aefaff152f9e03a7e2f512c23ef2f2c5d3ea46fc6e11a586fe1"
FOLLOWING_REPLAY_230_PREFLIGHT_SHA = "71c1218c2a81e272396f86ca9d91423b40e4ccdd0b122a387e8653d9b81a7c2b"
RESTORE = "native-restore-v1"
RESTORE_260 = "native-restore-260-v1"
OVERLAP_266 = "hourly-overlap-114929697-v1"
PREDECESSOR_266 = "original-predecessor-v1"
PREDECESSOR_266_PROFILE = V / "horizon266-original-predecessor-static-v1/profile.json"
PREDECESSOR_266_PROFILE_SHA = "7ed80c05ae0e1c706a271452d9b0dcb516c651fd0f97a2ec3f1c61a477a30f21"
PREDECESSOR_266_PREFLIGHT_SHA = "de5680f4fc6634529348c9701f639a66cf333c7296f69a7645dc97f1297bc4ae"
PREDECESSOR_266_CUSTODY = V / "horizon266-predecessor-intake-stage-v1/custody.json"
PREDECESSOR_266_CUSTODY_SHA = "afd03e2258229848a2878f1c2ff75b424ebf810b79fec65788c75ac5111a5959"
WINDOW_266 = "window-114936474-v1"
WINDOW_266_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114936474-v1.service"
WINDOW_266_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114936474-v1")
WINDOW_266_PROFILE_SHA = "f7562054a31277bc38747652f9a79e6967b393d8713499e6998841390cb4c5d6"
WINDOW_266_PREFLIGHT_SHA = "9043e168fd2322c6c5e098bee42a40f69507fa9db7afd791ad59577354f3bed1"
SUCCESSOR_266 = "window-114943135-v1"
SUCCESSOR_266_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114943135-v1.service"
SUCCESSOR_266_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114943135-v1")
SUCCESSOR_266_PROFILE_SHA = "eacf3e685a72ad196734b20d7a8a00924176cb6e324aea6ce52f55a983e1fc30"
SUCCESSOR_266_PREFLIGHT_SHA = "90a972850c9dd75ec6939a081f5b117513e563db3813a7b3e7e115c15ad8d476"
FOLLOWING_266 = "window-114949777-v1"
FOLLOWING_266_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114949777-v1.service"
FOLLOWING_266_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114949777-v1")
FOLLOWING_266_PROFILE_SHA = "4709cbc3baf7d27acc46e2ea6d2aec7a658bf4ecc23a70f0f571c27ba61068f6"
FOLLOWING_266_PREFLIGHT_SHA = "4b830983a43c0a90eeb1ade4c90664940d2b56152b93c73fd09df2582d28c700"
FOLLOWING_266_RETRY = "window-114949777-v2"
FOLLOWING_266_RETRY_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114949777-v2.service"
FOLLOWING_266_RETRY_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114949777-v2")
FOLLOWING_266_RETRY_PROFILE_SHA = "b930774d546a33409b81273b413a6833e2220eabc3e9eb8f1b5cfae1dec35cfa"
FOLLOWING_266_RETRY_PREFLIGHT_SHA = "5d44090c466c4ed15251b784b35cbd0aebf34f679cbd77da3c5f693b2e3d5bf7"
NEXT_HOURLY_266 = "window-114955253-v1"
NEXT_HOURLY_266_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114955253-v1.service"
NEXT_HOURLY_266_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114955253-v1")
NEXT_HOURLY_266_PROFILE_SHA = "111c4ced36618dd2258cc73fe4f863ca0f66732b65f1ea49d2b64de444bcdae6"
NEXT_HOURLY_266_PREFLIGHT_SHA = "0bf170a0e7e9edca24929eeacb983d5d3c8297a1b18e2c9b626c8e947989d44e"
WINDOW_114961313 = "window-114961313-v1"
WINDOW_114961313_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114961313-v1.service"
WINDOW_114961313_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114961313-v1")
WINDOW_114961313_PROFILE_SHA = "ced17a9abe3dd5594fd1bdff0580e014440a161e68aa95e596eca79b2b06d0ff"
WINDOW_114961313_PREFLIGHT_SHA = "e4643f6ab3db6da717252ad0c6fd518ac4d50e0e39a7ab575b3d082ea452af0a"
WINDOW_114966869 = "window-114966869-v1"
WINDOW_114966869_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114966869-v1.service"
WINDOW_114966869_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114966869-v1")
WINDOW_114966869_PROFILE_SHA = "a7a8a0a9d8670498853f1348541a22c94b110bf7342c21daba091a5e73bd0ed1"
WINDOW_114966869_PREFLIGHT_SHA = "ce93a1bf2adb588c227f0355648d6754493e1cecd44f70c19bbf68f32512ed7c"
WINDOW_114971743 = "window-114971743-v1"
WINDOW_114971743_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114971743-v1.service"
WINDOW_114971743_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114971743-v1")
WINDOW_114971743_PROFILE_SHA = "afff850b3b63f75d50818fa1c322e4b2344a8009ea8596f6c051901ab9e9cf8e"
WINDOW_114971743_PREFLIGHT_SHA = "16bd3199a6241d33cf675f452a8753fb3b559e5fccac7cd3c42b14fcd5a72eba"
WINDOW_114977106 = "window-114977106-v1"
WINDOW_114977106_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114977106-v1.service"
WINDOW_114977106_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114977106-v1")
WINDOW_114977106_PROFILE_SHA = "653f645f78d7c1e5eb62bf70f120e1fe3878847a59adb6245821506c4edaa266"
WINDOW_114977106_PREFLIGHT_SHA = "71de9f9bbc0a4cfffeb1b5d3d917e703ed7442e6a4776b119aae0b788bd296b2"
WINDOW_114982600 = "window-114982600-v1"
WINDOW_114982600_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114982600-v1.service"
WINDOW_114982600_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114982600-v1")
WINDOW_114982600_PROFILE_SHA = "0e0b64f0a45a274363bda60759d57aefdc34c8976c29a644ac5da7a3e2d12c7b"
WINDOW_114982600_PREFLIGHT_SHA = "d97b057c963168949a8ef28aeb477c1f99a1f6813c88a6eadbe5a2e588998b07"
WINDOW_114988960 = "window-114988960-v1"
WINDOW_114988960_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114988960-v1.service"
WINDOW_114988960_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114988960-v1")
WINDOW_114988960_PROFILE_SHA = "ba906ab47bc4599d1cc74898c8cafaa67fbe253140615c7b6165574b57d56606"
WINDOW_114988960_PREFLIGHT_SHA = "b8ae41d2b9d90e40068e03a08474134bd67c1d477fabcd8b90b00f5b03d210d6"
WINDOW_114995346 = "window-114995346-v1"
WINDOW_114995346_UNIT = "horizon-qualify-checkpoint-continuation-266-window-114995346-v1.service"
WINDOW_114995346_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114995346-v1")
WINDOW_114995346_PROFILE_SHA = "312d503a877e13f248f6cd6e9c731576de3be4f5b013120372080c96ea07a2d0"
WINDOW_114995346_PREFLIGHT_SHA = "57ba8dee33fc0e9e72cf39ba1b3976e60c4bf4791849d2972e6e789c65283ca2"
BRIDGE_115002263 = "window-115002263-bridge-v1"
BRIDGE_115002263_UNIT = "horizon-qualify-checkpoint-continuation-266-window-115002263-bridge-v1.service"
BRIDGE_115002263_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115002263-bridge-v1")
BRIDGE_115002263_PROFILE_SHA = "c7d90301ffb78ba04960e2c80c794e247d33353578b6ccf88599aa6098bc6acd"
BRIDGE_115002263_PREFLIGHT_SHA = "da08f7711b969081302c90b7b5f62e8d1eb54770fafebe4317daa0d0d6dead7a"
WINDOWS_266 = {
    NEXT_HOURLY_266: (NEXT_HOURLY_266_UNIT, NEXT_HOURLY_266_ROOT,
                     NEXT_HOURLY_266_PROFILE_SHA, NEXT_HOURLY_266_PREFLIGHT_SHA),
    WINDOW_114961313: (WINDOW_114961313_UNIT, WINDOW_114961313_ROOT,
                     WINDOW_114961313_PROFILE_SHA, WINDOW_114961313_PREFLIGHT_SHA),
    WINDOW_114966869: (WINDOW_114966869_UNIT, WINDOW_114966869_ROOT,
                     WINDOW_114966869_PROFILE_SHA, WINDOW_114966869_PREFLIGHT_SHA),
    WINDOW_114971743: (WINDOW_114971743_UNIT, WINDOW_114971743_ROOT,
                     WINDOW_114971743_PROFILE_SHA, WINDOW_114971743_PREFLIGHT_SHA),
    WINDOW_114977106: (WINDOW_114977106_UNIT, WINDOW_114977106_ROOT,
                     WINDOW_114977106_PROFILE_SHA, WINDOW_114977106_PREFLIGHT_SHA),
    WINDOW_114982600: (WINDOW_114982600_UNIT, WINDOW_114982600_ROOT,
                     WINDOW_114982600_PROFILE_SHA, WINDOW_114982600_PREFLIGHT_SHA),
    WINDOW_114988960: (WINDOW_114988960_UNIT, WINDOW_114988960_ROOT,
                     WINDOW_114988960_PROFILE_SHA, WINDOW_114988960_PREFLIGHT_SHA),
    WINDOW_114995346: (WINDOW_114995346_UNIT, WINDOW_114995346_ROOT,
                     WINDOW_114995346_PROFILE_SHA, WINDOW_114995346_PREFLIGHT_SHA),
    BRIDGE_115002263: (BRIDGE_115002263_UNIT, BRIDGE_115002263_ROOT,
                     BRIDGE_115002263_PROFILE_SHA, BRIDGE_115002263_PREFLIGHT_SHA),
    WINDOW_266: (WINDOW_266_UNIT, WINDOW_266_ROOT, WINDOW_266_PROFILE_SHA, WINDOW_266_PREFLIGHT_SHA),
    SUCCESSOR_266: (SUCCESSOR_266_UNIT, SUCCESSOR_266_ROOT, SUCCESSOR_266_PROFILE_SHA, SUCCESSOR_266_PREFLIGHT_SHA),
    FOLLOWING_266: (FOLLOWING_266_UNIT, FOLLOWING_266_ROOT, FOLLOWING_266_PROFILE_SHA, FOLLOWING_266_PREFLIGHT_SHA),
    FOLLOWING_266_RETRY: (FOLLOWING_266_RETRY_UNIT, FOLLOWING_266_RETRY_ROOT,
                          FOLLOWING_266_RETRY_PROFILE_SHA, FOLLOWING_266_RETRY_PREFLIGHT_SHA),
}
TRACE = "loader-log-v3"
FEATURE_ACCOUNTS = "feature-account-v4"
FOCUSED = {
    LOADER: (296, "horizon296-loader-upgrade-focused-v2", "epoch296-private-loader-upgrade-diagnostic"),
    GAP: (230, "horizon230-short-gap-runtime-v1", "epoch230-private-short-gap"),
    HOURLY_230: (230, "horizon230-middle-hourly-first-runtime-v1", "epoch230-private-first-hourly-window"),
    SECOND_HOURLY_230: (230, "horizon230-middle-hourly-second-runtime-v1",
                        "epoch230-private-second-hourly-window"),
    FIRST_7871_230: (230, "horizon230-first-7871-runtime-v1", "epoch230-private-first-7871-window"),
    V1627_230: (230, "horizon230-v1627-replay-runtime-v1", "epoch230-private-v1627-window"),
    ADJACENT_230: (230, "horizon230-adjacent-99445304-runtime-v1", "epoch230-private-adjacent-99445304-window"),
    NEXT_V1627_230: (230, "horizon230-next-v1627-window-runtime-v1", "epoch230-private-next-v1627-window"),
    RETRY_NEXT_V1627_230: (230, "horizon230-next-v1627-retry-runtime-v2", "epoch230-private-next-v1627-worker-retry"),
    SUCCESSOR_REPLAY_230: (230, "horizon230-successor-99516304-runtime-v1",
                           "epoch230-private-successor-99516304-window"),
    FOLLOWING_REPLAY_230: (230, "horizon230-following-99524336-runtime-v1",
                           "epoch230-private-following-99524336-window"),
    RESTORE: (258, "horizon258-native-restore-runtime-v1", "epoch258-private-native-restore"),
    RESTORE_260: (260, "horizon260-native-restore-runtime-v1", "epoch260-private-native-restore"),
    OVERLAP_266: (266, "horizon266-hourly-overlap-114929697-runtime-v1", "epoch266-private-hourly-overlap"),
    PREDECESSOR_266: (266, "horizon266-original-predecessor-runtime-v1", "epoch266-private-original-predecessor"),
    WINDOW_266: (266, "horizon266-window-114929698-114936474-runtime-v1", "epoch266-private-hourly-window"),
    SUCCESSOR_266: (266, "horizon266-window-114936475-114943135-runtime-v1", "epoch266-private-hourly-window"),
    FOLLOWING_266: (266, "horizon266-window-114943136-114949777-runtime-v1", "epoch266-private-hourly-window"),
    FOLLOWING_266_RETRY: (266, "horizon266-window-114943136-114949777-runtime-v2", "epoch266-private-hourly-window"),
    NEXT_HOURLY_266: (266, "horizon266-window-114949778-114955253-runtime-v1", "epoch266-private-hourly-window"),
    WINDOW_114961313: (266, "horizon266-window-114955254-114961313-runtime-v1", "epoch266-private-hourly-window"),
    WINDOW_114966869: (266, "horizon266-window-114961314-114966869-runtime-v1", "epoch266-private-hourly-window"),
    WINDOW_114971743: (266, "horizon266-window-114966870-114971743-runtime-v1", "epoch266-private-hourly-window"),
    WINDOW_114977106: (266, "horizon266-window-114971744-114977106-runtime-v1", "epoch266-private-hourly-window"),
    WINDOW_114982600: (266, "horizon266-window-114977107-114982600-runtime-v1", "epoch266-private-hourly-window"),
    WINDOW_114988960: (266, "horizon266-window-114982601-114988960-runtime-v1", "epoch266-private-hourly-window"),
    WINDOW_114995346: (266, "horizon266-window-114988961-114995346-runtime-v1", "epoch266-private-hourly-window"),
    BRIDGE_115002263: (266, "horizon266-window-114988961-115002263-bridge-runtime-v1", "epoch266-private-hourly-window"),
    TRACE: (296, "horizon296-loader-log-v3", "epoch296-private-loader-log-diagnostic"),
    FEATURE_ACCOUNTS: (296, "horizon296-feature-account-v4", "epoch296-private-feature-account-qualification"),
}
ATTEMPTS = ("v2", "v3", *FOCUSED)
FIELDS = ("ActiveState", "SubState", "InvocationID", "MainPID", "NRestarts", "ControlGroup")


def attempt_paths(version):
    assert version in ATTEMPTS
    if version in FOCUSED:
        epoch, directory, _ = FOCUSED[version]
        if version in WINDOWS_266:
            unit, root, _, _ = WINDOWS_266[version]
            return unit, V / directory, root
        suffix = RESTORE if version == RESTORE_260 else version
        return (f"horizon-qualify-{epoch}-{suffix}.service", V / directory,
                Path(f"/home/ubuntu/.jetstreamer-private/qualification-{epoch}-{suffix}"))
    unit = f"horizon-perf-epoch296-meter-bounded@{version}.service"
    state = V / f"horizon296-meter-bounded-{version}"
    root = Path(f"/home/ubuntu/.jetstreamer-private/qualification-296-meter-bounded-{version}")
    return unit, state, root


def profile_path(state, version):
    if version == PREDECESSOR_266:
        return PREDECESSOR_266_PROFILE
    return state / ("profile.json" if version in FOCUSED else "generic-unit-profile.json")


def sealed(path):
    info = path.lstat()
    assert path.resolve() == path and path.is_file()
    assert info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222
    return ref(path)


def registration(version):
    unit, state, root = attempt_paths(version)
    path = state / "cadence-registration.json"
    if not path.is_file():
        return None
    source = sealed(path)
    row = bound(source)
    assert row["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
    epoch, _, kind = FOCUSED.get(version, (296, None, "epoch296-private-meter-diagnostic"))
    assert (row["kind"], row["epoch"], row["unit"], row["run_root"]) == (
        kind, epoch, unit, str(root))
    assert row["launched"] and not row["remote_mutations"] and not row["r2_mutations"]
    assert row["canonical_epoch_publication_authorized"] is False
    if version == OVERLAP_266:
        assert row["predecessor_native_tuple_qualified"] is False
        assert row["cursor_normalization_qualified"] is False
    profile_ref = sealed(profile_path(state, version))
    profile = bound(profile_ref)
    assert row["profile"] == profile_ref and row["worker"] == profile["worker"]
    admission = bound(row["admission"])
    assert admission["profile"] == row["profile"] and admission["admitted"]
    guard = bound(row["active_guard"])
    assert guard["producer_invocation_id"] == row["invocation_id"]
    assert guard["plan_sha256"] == row["guard_plan"]["sha256"] and guard["trip_reason"] is None
    assert guard["producer_stop_enabled"] and guard["producer"]["pid"] == row["main_pid"]
    if version in (OVERLAP_266, PREDECESSOR_266):
        release = bound(row["guard_release_fit"])
        assert release["invocation_id"] == row["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == row["guard_plan"]
        if version == OVERLAP_266:
            assert row["lossless_restore"] == profile["restore_receipt"]
        else:
            assert profile_ref["sha256"] == PREDECESSOR_266_PROFILE_SHA
            assert profile["diagnostic_only"] and row["diagnostic_only"]
            assert row["predecessor_native_tuple_qualified"] is False
            assert row["cursor_normalization_qualified"] is False
            assert admission["preflight"] == {"path": str(state / "preflight.json"),
                                              "sha256": PREDECESSOR_266_PREFLIGHT_SHA}
            assert release["schema"] == "foundation-epoch266-original-predecessor-guard-release-fit-v1"
            assert release["publication_authorized"] is False
            custody = sealed(PREDECESSOR_266_CUSTODY)
            assert row["bootstrap_custody"] == custody
            assert custody["sha256"] == PREDECESSOR_266_CUSTODY_SHA
            evidence = bound(custody)
            assert evidence["profile"] == profile_ref and evidence["actual_readonly_projection_verified"]
    if version in (NEXT_V1627_230, RETRY_NEXT_V1627_230):
        profile_sha, preflight_sha = (
            (NEXT_V1627_230_PROFILE_SHA, NEXT_V1627_230_PREFLIGHT_SHA) if version == NEXT_V1627_230 else
            (RETRY_NEXT_V1627_230_PROFILE_SHA, RETRY_NEXT_V1627_230_PREFLIGHT_SHA)
        )
        assert profile_ref["sha256"] == profile_sha
        assert admission["preflight"] == {"path": str(state / "preflight.json"), "sha256": preflight_sha}
        assert admission["schema"] == "foundation-epoch230-focused-admission-v1"
    if version == SUCCESSOR_REPLAY_230:
        assert profile_ref["sha256"] == SUCCESSOR_REPLAY_230_PROFILE_SHA
        assert admission["preflight"] == {
            "path": str(state / "preflight.json"), "sha256": SUCCESSOR_REPLAY_230_PREFLIGHT_SHA}
        assert admission["schema"] == "foundation-epoch230-focused-admission-v1"
    if version == FOLLOWING_REPLAY_230:
        assert profile_ref["sha256"] == FOLLOWING_REPLAY_230_PROFILE_SHA
        assert admission["preflight"] == {
            "path": str(state / "preflight.json"), "sha256": FOLLOWING_REPLAY_230_PREFLIGHT_SHA}
        assert admission["schema"] == "foundation-epoch230-focused-admission-v1"
        assert row["bootstrap_custody"] == profile["bootstrap_custody"]
        release = bound(row["guard_release_fit"])
        assert release["schema"] == "foundation-epoch230-following-guard-release-fit-v1"
        assert release["invocation_id"] == row["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == row["guard_plan"]
        assert release["publication_authorized"] is False
    if version in WINDOWS_266:
        release = bound(row["guard_release_fit"])
        plan = bound(row["node_plan"])
        _, _, profile_sha, preflight_sha = WINDOWS_266[version]
        assert profile_ref["sha256"] == profile_sha and profile["private"]
        assert row["bootstrap_custody"] == profile["bootstrap_custody"]
        assert admission["preflight"] == {"path": str(state / "preflight.json"),
                                          "sha256": preflight_sha}
        assert admission["schema"] == "foundation-epoch266-private-window-admission-v1"
        assert plan == dict(profile["node_plan_inputs"], admission=row["admission"],
                            minimum_free_bytes=admission["minimum_free_bytes"])
        assert release["schema"] == "foundation-epoch266-private-window-guard-release-fit-v1"
        assert release["invocation_id"] == row["invocation_id"] and release["node_plan"] == row["node_plan"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == row["guard_plan"]
        assert release["publication_authorized"] is False
    return source, row


def active_configuration(version):
    unit, _, root = attempt_paths(version)
    registered = registration(version)
    if registered is None:
        return []
    _, row = registered
    live = props(unit, FIELDS)
    if live["ActiveState"] in ("inactive", "failed"):
        assert live["MainPID"] == "0" and not live["ControlGroup"]
        return []
    assert (live["ActiveState"], live["SubState"], live["NRestarts"]) == ("active", "running", "0")
    assert live["InvocationID"] == row["invocation_id"] and int(live["MainPID"]) == row["main_pid"]
    assert live["ControlGroup"] == "/system.slice/" + unit
    assert (Path("/proc") / live["MainPID"] / "exe").samefile(row["node_path"])
    epoch = row["epoch"]
    return [dict(range=f"{epoch}-{epoch}", controller_unit=unit, producer_unit=unit,
                 expected_controller_invocation_id=row["invocation_id"],
                 expected_producer_invocation_id=row["invocation_id"],
                 scratch_path=str(root), worker_executable_basename="historical-worker")]


def configuration():
    active = [item for version in ATTEMPTS for item in active_configuration(version)]
    assert len({item["range"] for item in active}) == len(active)
    return active


def register_attempt(plan, version, ordinary_replay, include_focused):
    unit, state, root = attempt_paths(version)
    profile = profile_path(state, version)
    if not profile.is_file():
        return
    epoch = FOCUSED.get(version, (296,))[0]
    gate = plan["gates"][str(epoch)]
    registered = registration(version)
    evidence = [sealed(profile)]
    if registered is not None:
        source, row = registered
        if unit not in plan["tracked_units"]:
            plan["tracked_units"].append(unit)
        evidence.extend((source, row["admission"], row["active_guard"]))
        terminal_path = state / "terminal.json"
        if terminal_path.is_file():
            terminal = sealed(terminal_path)
            closed = bound(terminal)
            assert closed["launch"] == source and closed["guard_drained"]
            evidence.append(terminal)
            disposition_digests = {
                SECOND_HOURLY_230: "209c2d85e896a9e11dd61709ff403c7da82e3920c3b4997bbc0096cb82299b2a",
                FIRST_7871_230: "3e5ad33b99b32a39ebae808a7c4b9c4854e1cfd53d5ee73ec0257019fbd53828",
            }
            if version in disposition_digests:
                disposition = sealed(state / "terminal-cadence.json")
                assert disposition["sha256"] == disposition_digests[version]
                closed = bound(disposition)
                assert closed["terminal_receipt"] == terminal and closed["launch"] == source
                evidence.append(disposition)
            if not ordinary_replay:
                gate["next_action"] = closed["next_action"]
        elif not ordinary_replay:
            gate["next_action"] = (
                "Verify the restored accounts root and drain its guard."
                if version in (RESTORE, RESTORE_260) else
                "Collect the bounded replay result and drain its guard."
                if version in FOCUSED else
                "Collect the private meter trace and drain guards after its terminal result.")
        claim = dict(epoch=epoch, unit=unit, invocation_id=row["invocation_id"],
                     scratch_path=str(root), launch_receipt=source)
        existing = [item for item in plan["diagnostics"] if item["unit"] == unit]
        assert not existing or existing == [claim]
        if ordinary_replay:
            assert terminal_path.is_file() and not active_configuration(version)
            if existing:
                plan["diagnostics"].remove(claim)
        elif not existing and (version not in FOCUSED or include_focused):
            plan["diagnostics"].append(claim)
    elif not ordinary_replay:
        gate["next_action"] = (
            "Admit the no-replay snapshot restore against the complete live fleet."
            if version in (RESTORE, RESTORE_260) else
            "Admit the checkpoint-bounded replay against the complete live fleet."
            if version in FOCUSED else
            "Admit the bounded meter diagnostic against the complete live fleet.")
    for item in evidence:
        if item not in gate["evidence"]:
            gate["evidence"].append(item)


def register(plan, ordinary_replay=False, include_focused=True):
    sample = bound(plan["observer"])
    ordinary_singletons = {
        epoch for epoch in (258, 260)
        if any(row["range"] == f"{epoch}-{epoch}"
               and row["invocation_binding_stable"]
               and row["producer_after"]["unit"] == f"horizon-qualify-{epoch}-singleton-v1.service"
               for row in sample["replays"])
    }
    for version in ATTEMPTS:
        if version in WINDOWS_266 or version in (
            PREDECESSOR_266, ADJACENT_230, NEXT_V1627_230, RETRY_NEXT_V1627_230,
            SUCCESSOR_REPLAY_230, FOLLOWING_REPLAY_230,
        ):
            continue
        epoch = FOCUSED.get(version, (296,))[0]
        ordinary = (epoch == 296 and ordinary_replay) or epoch in ordinary_singletons
        register_attempt(plan, version, ordinary, include_focused)


def register_predecessor_266(plan):
    # The caller binds the matching native fleet image before adding the claim.
    register_attempt(plan, PREDECESSOR_266, ordinary_replay=False, include_focused=True)


def register_adjacent_230(plan):
    register_attempt(plan, ADJACENT_230, ordinary_replay=False, include_focused=True)


def register_window_266(plan):
    register_attempt(plan, WINDOW_266, ordinary_replay=False, include_focused=True)


def register_successor_266(plan):
    register_attempt(plan, SUCCESSOR_266, ordinary_replay=False, include_focused=True)


def register_following_266(plan):
    register_attempt(plan, FOLLOWING_266, ordinary_replay=False, include_focused=True)


def register_following_266_retry(plan):
    register_attempt(plan, FOLLOWING_266_RETRY, ordinary_replay=False, include_focused=True)


def register_next_v1627_230(plan):
    register_attempt(plan, NEXT_V1627_230, ordinary_replay=False, include_focused=True)


def register_retry_next_v1627_230(plan):
    register_attempt(plan, RETRY_NEXT_V1627_230, ordinary_replay=False, include_focused=True)


def register_successor_230(plan):
    register_attempt(plan, SUCCESSOR_REPLAY_230, ordinary_replay=False, include_focused=True)


def register_following_230(plan):
    register_attempt(plan, FOLLOWING_REPLAY_230, ordinary_replay=False, include_focused=True)


def register_next_hourly_266(plan):
    register_attempt(plan, NEXT_HOURLY_266, ordinary_replay=False, include_focused=True)


def register_window_114961313(plan):
    register_attempt(plan, WINDOW_114961313, ordinary_replay=False, include_focused=True)


def register_window_114966869(plan):
    register_attempt(plan, WINDOW_114966869, ordinary_replay=False, include_focused=True)


def register_window_114971743(plan):
    register_attempt(plan, WINDOW_114971743, ordinary_replay=False, include_focused=True)


def register_window_114977106(plan):
    register_attempt(plan, WINDOW_114977106, ordinary_replay=False, include_focused=True)


def register_window_114982600(plan):
    register_attempt(plan, WINDOW_114982600, ordinary_replay=False, include_focused=True)


def register_window_114988960(plan):
    register_attempt(plan, WINDOW_114988960, ordinary_replay=False, include_focused=True)

def register_window_114995346(plan):
    register_attempt(plan, WINDOW_114995346, ordinary_replay=False, include_focused=True)


def owns(row):
    owner = row.get("producer", {}).get("Id")
    for version in ATTEMPTS:
        unit, _, root = attempt_paths(version)
        if owner == unit:
            break
    else:
        return False
    _, launch = registration(version)
    assert row["epoch"] == launch["epoch"] and row["phase"] == "diagnostic-qualification"
    assert row["producer"]["InvocationID"] == launch["invocation_id"]
    assert row["scratch_path"] == str(root) and row["ordinary_replay_claim"] is False
    return True
