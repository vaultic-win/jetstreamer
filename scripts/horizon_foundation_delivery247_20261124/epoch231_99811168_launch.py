"""Adapt the existing guarded startup to Foundation's sealed epoch 231 scope."""

from dataclasses import dataclass, replace
import fcntl
from hashlib import file_digest
import os
import stat
from pathlib import Path
import subprocess
import sys
import tempfile
import time

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PRIOR = BASE / "horizon266-window-115052244-extension-fleet-v1"
sys.path[:0] = [str(Path(__file__).resolve().parent), str(CONTROL), str(PRIOR), str(BASE / "horizon296-meter-launcher-v3")]
from epoch296_loader_focused_launch import Scope, current_fit
from epoch230_checkpoint_continuation_launch import activate_guarded, git, inventory, SOURCE
from epoch288_shrink_debt_comparison import load_existing
import epoch231_99811168_cadence as cadence
import epoch231_99819190_cadence as extension
import epoch231_99819190_retry_cadence as retry

STATE, UNIT, ROOT = cadence.STATE, cadence.UNIT, cadence.ROOT
GUARD = "horizon-231-hourly-99811168-protective-v1.service"
TIMER = GUARD.replace(".service", ".timer")
WATCHER = "epoch231-hourly-99811168-terminal-v1.service"
TERMINAL = {
    "path": str(BASE / "horizon231-hourly-99811168-terminal-assets-v1/horizon266-overlap-compare"),
    "sha256": "db5d77addb000cb9bf72f9be2d31cb228e3127c533b1f6eae5b9a78e8ab48e87",
}
TERMINAL_ACCEPTANCE = {
    "path": str(BASE / "horizon231-hourly-99811168-terminal-assets-v1/acceptance.json"),
    "sha256": "18210f5d6eccc6559c33b2a2ad60f7ce443b7b489286eb71ee6c00d10e33664e",
}
SCOPE = Scope(231, STATE, UNIT, GUARD, "epoch231-private-hourly-checkpoint",
              "foundation-epoch231-hourly-roster-binding-v1", cadence.PROFILE_SHA, cadence.PREFLIGHT_SHA,
              100 << 30, 4 << 30, 256 << 20, "48-54")
FIXTURE = {"path": str(BASE / "horizon231-hourly-99811168-guard-fixture-v2/acceptance.json"),
           "sha256": "28b2d14d39fc93d78367240e1da17fe3e6d04bf90fe7a72a189a2bfd051b9aa3"}
HOOK = {"path": str(BASE / "horizon230-final-tail-tokens-v1/pre-start.sh"),
        "sha256": "14c316bf3fc8ff28800c9b7bb673f42f95995a2a2b1ac0b9654c36c0a83832e0"}
PROJECTION = {
    "path": str(STATE / "projection-namespace-fixture.json"),
    "sha256": "5683442e94b665a6b5e39c49328ff8f75d600d32779b02d9728a0432307fa3e4",
}
SEALER = {"path": str(BASE / "horizon251-published-sealer-20261118-v1/horizon251-sealer"),
          "sha256": "faf7aa8270b3472969bf394d4486cdf94445e30e4f15bc6acd38bed56880877a"}


@dataclass(frozen=True)
class HourlyRoute:
    scope: Scope
    root: Path
    flag: str
    watcher: str
    terminal: dict
    terminal_acceptance: dict
    terminal_command: str
    terminal_tests: int = 56
    precreated_layout: bool = False
    adjacent: bool = False


FIRST = HourlyRoute(SCOPE, ROOT, "--hourly231-99811168-quote", WATCHER,
                    TERMINAL, TERMINAL_ACCEPTANCE, "monitor-hourly231-terminal")
TAIL = HourlyRoute(
    Scope(231, extension.STATE, extension.UNIT, "horizon-231-hourly-99819190-protective-v1.service",
          SCOPE.kind, SCOPE.roster_schema, extension.PROFILE_SHA, extension.PREFLIGHT_SHA,
          100 << 30, 8 << 30, 256 << 20, "48-54"),
    extension.ROOT, "--hourly231-99819190-quote", "epoch231-hourly-99819190-terminal-v1.service",
    {"path": str(BASE / "horizon231-hourly-99819190-terminal-assets-v1/horizon266-overlap-compare"),
     "sha256": "2dfe8f5bce050f994bb0759cf0116e0d41b4b2c4ce2e2614864a775d6f7290f8"},
    {"path": str(BASE / "horizon231-hourly-99819190-terminal-assets-v1/acceptance.json"),
     "sha256": "4efc5d053539f0dbef6db9169c9feb688ce49d671510cffedeea17710d066fd9"},
    "monitor-hourly231-extension-terminal",
)

RETRY = HourlyRoute(
    replace(TAIL.scope, state=retry.STATE, unit=retry.UNIT, guard=retry.GUARD,
            profile_sha=retry.PROFILE_SHA, preflight_sha=retry.PREFLIGHT_SHA, ram=144 << 30),
    retry.ROOT, "--hourly231-99819190-retry-quote", "epoch231-hourly-99819190-terminal-v2.service",
    {"path": str(BASE / "horizon231-99819190-retry-terminal-build-v1/output/horizon266-overlap-compare"),
     "sha256": "3f265273583ab138212b67978d6ec0b2528c253eebccca7915b17f8d049f2195"},
    {"path": str(retry.STATE / "terminal-qualification.json"),
     "sha256": "b6cf2a8af820f60539f4cbad8c3bee58a6d87140ae5d7d307011e06eab81fc36"},
    "monitor-hourly231-extension-retry-terminal", 57,
)


def following_route(adapter):
    return HourlyRoute(
        replace(RETRY.scope, state=adapter.STATE, unit=adapter.UNIT, guard=adapter.GUARD,
                profile_sha=adapter.PROFILE_SHA, preflight_sha=adapter.PREFLIGHT_SHA, cap=12 << 30),
        adapter.ROOT, "--hourly231-99826585-quote", "epoch231-hourly-99826585-terminal-v1.service",
        adapter.TERMINAL, adapter.TERMINAL_ACCEPTANCE, "monitor-hourly231-following-terminal", 63,
    )


def through_99834333_route(adapter):
    return HourlyRoute(
        replace(RETRY.scope, state=adapter.STATE, unit=adapter.UNIT, guard=adapter.GUARD,
                profile_sha=adapter.PROFILE_SHA, preflight_sha=adapter.PREFLIGHT_SHA, cap=16 << 30),
        adapter.ROOT, "--hourly231-99834333-quote", "epoch231-hourly-99834333-terminal-v1.service",
        adapter.TERMINAL, adapter.TERMINAL_ACCEPTANCE, "monitor-hourly231-99834333-terminal", 65,
        precreated_layout=True,
    )


def through_99841973_route(adapter):
    return HourlyRoute(
        replace(RETRY.scope, state=adapter.STATE, unit=adapter.UNIT, guard=adapter.GUARD,
                profile_sha=adapter.PROFILE_SHA, preflight_sha=adapter.PREFLIGHT_SHA, cap=20 << 30),
        adapter.ROOT, "--hourly231-99841973-quote", "epoch231-hourly-99841973-terminal-v1.service",
        adapter.TERMINAL, adapter.TERMINAL_ACCEPTANCE, "monitor-hourly231-99841973-terminal", 66,
        precreated_layout=True,
    )


ADJACENT_PRESTART = {
    "path": str(BASE / "horizon231-adjacent-99849803-runtime-v1/adjacent-prestart-qualification.json"),
    "sha256": "3e1542dcf630f203253d1c0bb2e46a574cb457dcb445def34fc4b8066eeb4309",
}
ADJACENT_DRAIN_ROSTER = {
    "path": str(BASE / "horizon296-adjacent-drain-roster-build-v2/qualification.json"),
    "sha256": "a64fffa69e35d5e255f8f56671c70e2decb591f2a8abe8b224bbdfc6046c1155",
}
ADJACENT = HourlyRoute(
    replace(RETRY.scope,
            state=BASE / "horizon231-adjacent-99849803-runtime-v1",
            unit="horizon-qualify-checkpoint-continuation-231-99849803-v1.service",
            guard="horizon-231-adjacent-99849803-protective-v1.service",
            profile_sha="8ead144b3edd311f189427427b69c781c6b977d7bbd1ac7b292787d430738327",
            preflight_sha="ac1b4674c9ec9c69d57fa7457a2dcd4ca1a74d8b25ace2b0e52519d5448e31e7",
            cap=20 << 30),
    Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99849803-v1"),
    "--adjacent231-99849803-quote", "epoch231-adjacent-99849803-terminal-v1.service",
    {"path": str(BASE / "horizon231-99849803-terminal-build-v1/output/horizon266-overlap-compare"),
     "sha256": "398bb2f53adb66e433d0958c6c8439b56e418f78bdd178cea2ca6cac8a55b1c0"},
    {"path": str(BASE / "horizon231-adjacent-99849803-runtime-v1/terminal-qualification.json"),
     "sha256": "b0762f0606ff6aa9fff747eded5be0e2caa0a3b57611327b7c3aa8ec09c8fe27"},
    "monitor-adjacent231-99849803-terminal", 67, precreated_layout=True, adjacent=True,
)


ADJACENT_RETRY_PRESTART = {
    "path": str(BASE / "horizon231-adjacent-99849803-runtime-v2/adjacent-prestart-qualification.json"),
    "sha256": "b0ba9b9bc3db37ee15a5d5b923409fcd60b1e770df68f7f3729d902a719f8bc2",
}
ADJACENT_RETRY = replace(
    ADJACENT,
    scope=replace(ADJACENT.scope,
        state=BASE / "horizon231-adjacent-99849803-runtime-v2",
        unit="horizon-qualify-checkpoint-continuation-231-99849803-v2.service",
        guard="horizon-231-adjacent-99849803-protective-v2.service",
        profile_sha="53f4e4fde6e34981c4f969ec144918c427992f6dd30ce98bff9c023d906ef0ba",
        preflight_sha="45a7a928aab174d242296685447a049ae5ae56c97ad154760d42008edb24f5e1"),
    root=Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99849803-v2"),
    flag="--adjacent231-99849803-retry-quote",
    watcher="epoch231-adjacent-99849803-terminal-v2.service",
    terminal={"path": str(BASE / "horizon231-99849803-terminal-build-v2/output/horizon266-overlap-compare"),
              "sha256": "9fac4f3ecf1490373250537808332bdf52b293d56a8ae9b74ccf952d68847dfd"},
    terminal_acceptance={"path": str(BASE / "horizon231-adjacent-99849803-runtime-v2/terminal-qualification.json"),
                         "sha256": "c17ca1b8f6b5c0f220efd499b51f704b187b96f602bb608c0e03107f949fb5fb"},
    terminal_command="monitor-adjacent231-99849803-retry-terminal",
)

ADJACENT_NEXT_PRESTART = {
    "path": str(BASE / "horizon231-adjacent-99857650-runtime-v1/adjacent-prestart-qualification.json"),
    "sha256": "24faa90783cc59ddb098bd8a358e9469a3e958eb811fbf63ee0869f188051e38",
}
ADJACENT_NEXT = replace(
    ADJACENT_RETRY,
    scope=replace(ADJACENT_RETRY.scope,
        state=BASE / "horizon231-adjacent-99857650-runtime-v1",
        unit="horizon-qualify-checkpoint-continuation-231-99857650-v1.service",
        guard="horizon-231-adjacent-99857650-protective-v1.service",
        profile_sha="4a62dcd013d04c51e32c9d508a892d89469a5b32b3555215491626401f7fd7a1",
        preflight_sha="207b2ea3b2f31c616e3950c0d0367bdca0ab7f7560d3921c304ebb67bc6a5e63"),
    root=Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99857650-v1"),
    flag="--adjacent231-99857650-quote",
    watcher="epoch231-adjacent-99857650-terminal-v1.service",
    terminal={"path": str(BASE / "horizon231-99857650-terminal-build-v1/output/horizon266-overlap-compare"),
              "sha256": "68ad2137d629507ad425def9da6c561bbd06978500f157f763319f7044e92421"},
    terminal_acceptance={"path": str(BASE / "horizon231-99857650-terminal-build-v1/qualification.json"),
                         "sha256": "93f90ab9f7271b4d1439aa848937a2b5017aa4d606eedcfe98902ab0ddd0c12c"},
    terminal_command="monitor-adjacent231-99857650-terminal",
    terminal_tests=68,
)

ADJACENT_99865367_PRESTART = {
    "path": str(BASE / "horizon231-adjacent-99865367-runtime-v1/adjacent-prestart-qualification.json"),
    "sha256": "ce8cfcc069fd25d8e5d99053d4ec3a4b7e02de00a1c063b4e06b7ad435579516",
}
ADJACENT_99865367 = replace(
    ADJACENT_RETRY,
    scope=replace(ADJACENT_RETRY.scope,
        state=BASE / "horizon231-adjacent-99865367-runtime-v1",
        unit="horizon-qualify-checkpoint-continuation-231-99865367-v1.service",
        guard="horizon-231-adjacent-99865367-protective-v1.service",
        profile_sha="ff2a0d554907ed92931f6487919dedf9410a1677d2dd79ef7556136c338368c3",
        preflight_sha="6d7977527e4368c495ab645006a52cf0d281c95185470347d17c3973d085ddd1"),
    root=Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99865367-v1"),
    flag="--adjacent231-99865367-quote",
    watcher="epoch231-adjacent-99865367-terminal-v1.service",
    terminal={"path": str(BASE / "horizon231-99865367-terminal-build-v1/output/horizon266-overlap-compare"),
              "sha256": "e0759a59b4c549620fe5b6d12d8493d320ced656ccca08973992e391204e08e3"},
    terminal_acceptance={"path": str(BASE / "horizon231-99865367-terminal-build-v1/qualification.json"),
                         "sha256": "d11bbdb4a637c80de2688489bb33dd2a226daf7efa9b3dcbbdfea273437aa14d"},
    terminal_command="monitor-adjacent231-99865367-terminal",
    terminal_tests=69,
)


ADJACENT_99873490_PRESTART = {
    "path": str(BASE / "horizon231-adjacent-99873490-runtime-v1/adjacent-prestart-qualification.json"),
    "sha256": "60d72644a0f9b70529eb97ad61e258b38a196131be1d2af9b2d6f37d6a20d0d0",
}
ADJACENT_99873490 = replace(
    ADJACENT_RETRY,
    scope=replace(ADJACENT_RETRY.scope,
        state=BASE / "horizon231-adjacent-99873490-runtime-v1",
        unit="horizon-qualify-checkpoint-continuation-231-99873490-v1.service",
        guard="horizon-231-adjacent-99873490-protective-v1.service",
        profile_sha="88336076e1b06181c884a42d0d3003769c4dc5061e24a9c946b132945dbbd743",
        preflight_sha="9bc591bae0d72e23ab8e5823c0504d0b2ac7166949c73098ea6b031f3a8fc9e6"),
    root=Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99873490-v1"),
    flag="--adjacent231-99873490-quote",
    watcher="epoch231-adjacent-99873490-terminal-v1.service",
    terminal={"path": str(BASE / "horizon231-99873490-terminal-build-v1/output/horizon266-overlap-compare"),
              "sha256": "2f17112423f2d884667d0f7797c008971333b52bdfd71df962646d20c316895f"},
    terminal_acceptance={"path": str(BASE / "horizon231-99873490-terminal-build-v1/runtime-qualification.json"),
                         "sha256": "584eb13201b6a0ad5362458bc6a5071783e7689b8330629a967ce1d7280d7a0d"},
    terminal_command="monitor-adjacent231-99873490-terminal",
    terminal_tests=70,
)

ADJACENT_99881173_PRESTART = {
    "path": str(BASE / "horizon231-adjacent-99881173-runtime-v1/adjacent-prestart-qualification.json"),
    "sha256": "e2e302bf27232369ec73aa72b15749f79d995decde8635b94025adb849226aab",
}
ADJACENT_99881173 = replace(
    ADJACENT_RETRY,
    scope=replace(ADJACENT_RETRY.scope,
        state=BASE / "horizon231-adjacent-99881173-runtime-v1",
        unit="horizon-qualify-checkpoint-continuation-231-99881173-v1.service",
        guard="horizon-231-adjacent-99881173-protective-v1.service",
        profile_sha="b9598953155a979dde26df1037b7ae9109392d4aa7fce72c6a3dd009a500fb19",
        preflight_sha="afeaf4a86d4ffc3fdcc0ac2883da61ad4dfacf8dfa8ac507259d578b08a91a89"),
    root=Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99881173-v1"),
    flag="--adjacent231-99881173-quote",
    watcher="epoch231-adjacent-99881173-terminal-v1.service",
    terminal={"path": str(BASE / "horizon231-99881173-terminal-build-v1/output/horizon266-overlap-compare"),
              "sha256": "6de37374d9f83f41417732a741c8a95aa1349e958e9e4c9d53e04e374ced15dd"},
    terminal_acceptance={"path": str(BASE / "horizon231-99881173-terminal-build-v1/runtime-qualification.json"),
                         "sha256": "b977f3c74d5516f342b76e88c3c9ccd6946690a706f289e87e47bdd7805ff8c8"},
    terminal_command="monitor-adjacent231-99881173-terminal",
    terminal_tests=72,
)


RETAINED_FLAG = "--retained231-99888826-quote"
RETAINED_RETRY_FLAG = "--retained231-99888826-retry-quote"
RETAINED_EXTENSION_FLAG = "--retained231-99896114-quote"
RETAINED_NEXT_FLAG = "--retained231-99904088-quote"
RETAINED_99911642_FLAG = "--retained231-99911642-quote"
RETAINED_99919374_FLAG = "--retained231-99919374-quote"
RETAINED_99919374_REPAIR_FLAG = "--retained231-99919374-repair-quote"
RETAINED_99926737_FLAG = "--retained231-99926737-quote"
RETAINED_EXTENSIONS = (RETAINED_EXTENSION_FLAG, RETAINED_NEXT_FLAG, RETAINED_99911642_FLAG, RETAINED_99919374_FLAG, RETAINED_99919374_REPAIR_FLAG, RETAINED_99926737_FLAG)
RETAINED_FLAGS = (RETAINED_FLAG, RETAINED_RETRY_FLAG, *RETAINED_EXTENSIONS)


def retained_extension_route(adapter, release, *, next_window=False):
    return replace(
        ADJACENT_99881173,
        scope=replace(
            ADJACENT_99881173.scope,
            state=adapter.STATE,
            unit=adapter.UNIT,
            guard=adapter.GUARD,
            profile_sha=release["profile"]["sha256"],
            preflight_sha=release["preflight"]["sha256"],
            cap=12 << 30,
            cpus="0-5 7 9",
        ),
        root=adapter.ROOT,
        flag=RETAINED_NEXT_FLAG if next_window else RETAINED_EXTENSION_FLAG,
        watcher=adapter.WATCHER,
        terminal=release["collector"],
        terminal_acceptance=release["terminal_qualification"],
        terminal_command=("monitor-retained231-99904088-terminal" if next_window
                          else "monitor-retained231-99896114-terminal"),
        terminal_tests=release["terminal_tests"],
    )


def retained_99911642_route(adapter, release):
    previous_layout = retained_extension_route(adapter, release, next_window=True)
    return replace(
        previous_layout,
        scope=replace(previous_layout.scope, cap=16 << 30),
        flag=RETAINED_99911642_FLAG,
        terminal_command="monitor-retained231-99911642-terminal",
    )


def retained_99919374_route(adapter, release, *, repair=False):
    previous_layout = retained_extension_route(adapter, release, next_window=True)
    return replace(
        previous_layout,
        scope=replace(previous_layout.scope, cap=20 << 30),
        flag=RETAINED_99919374_REPAIR_FLAG if repair else RETAINED_99919374_FLAG,
        terminal_command=("monitor-retained231-99919374-repair-terminal" if repair
                          else "monitor-retained231-99919374-terminal"),
    )


def retained_99926737_route(adapter, release):
    previous_layout = retained_99919374_route(adapter, release)
    return replace(
        previous_layout,
        flag=RETAINED_99926737_FLAG,
        terminal_command="monitor-retained231-99926737-terminal",
    )


def retained_route(adapter, release, *, retry=False):
    acceptance = release["terminal_qualification"]
    if retry:
        return replace(
            ADJACENT_99881173,
            scope=replace(ADJACENT_99881173.scope, state=adapter.STATE, unit=adapter.UNIT,
                guard="horizon-231-99888826-retained-retry-protective-v2.service",
                profile_sha=adapter.PROFILE_SHA, preflight_sha=adapter.PREFLIGHT_SHA,
                cap=12 << 30, cpus="48-55"),
            root=adapter.ROOT, flag=RETAINED_RETRY_FLAG,
            watcher="epoch231-99888826-retained-retry-terminal-v2.service", terminal=release["collector"],
            terminal_acceptance=acceptance, terminal_command="monitor-retained231-99888826-retry-terminal",
            terminal_tests=release["terminal_tests"],
        )
    return replace(
        ADJACENT_99881173,
        scope=replace(ADJACENT_99881173.scope, state=adapter.STATE, unit=adapter.UNIT,
            guard="horizon-231-99888826-retained-protective-v1.service",
            profile_sha=adapter.PROFILE_SHA, preflight_sha=adapter.PREFLIGHT_SHA,
            cap=24 << 30, cpus="48-55"),
        root=adapter.ROOT, flag=RETAINED_FLAG,
        watcher="epoch231-99888826-retained-terminal-v1.service", terminal=release["collector"],
        terminal_acceptance=acceptance, terminal_command="monitor-retained231-99888826-terminal",
        terminal_tests=release["terminal_tests"],
    )


def uses_adjacent_verification(route):
    return route.flag in RETAINED_FLAGS or route in (
        ADJACENT_NEXT, ADJACENT_99865367, ADJACENT_99873490, ADJACENT_99881173,
    )


def adjacent_prestart(route):
    if route.flag == RETAINED_99926737_FLAG:
        import epoch231_99926737_cadence
        return epoch231_99926737_cadence.checked_release()["prestart"]
    if route.flag == RETAINED_99911642_FLAG:
        import epoch231_99911642_cadence
        return epoch231_99911642_cadence.checked_release()["prestart"]
    if route.flag == RETAINED_99919374_REPAIR_FLAG:
        import epoch231_99919374_repair_cadence
        return epoch231_99919374_repair_cadence.checked_release()["prestart"]
    if route.flag == RETAINED_99919374_FLAG:
        import epoch231_99919374_cadence
        return epoch231_99919374_cadence.checked_release()["prestart"]
    if route.flag == RETAINED_NEXT_FLAG:
        import epoch231_99904088_cadence
        return epoch231_99904088_cadence.checked_release()["prestart"]
    if route.flag == RETAINED_EXTENSION_FLAG:
        import epoch231_99896114_cadence
        return epoch231_99896114_cadence.checked_release()["prestart"]
    if route.flag == RETAINED_RETRY_FLAG:
        import epoch231_99888826_retry_cadence
        return {
            "path": str(route.scope.state / "adjacent-prestart-qualification.json"),
            "sha256": epoch231_99888826_retry_cadence.PRESTART_SHA,
        }
    if route.flag == RETAINED_FLAG:
        return {
            "path": str(route.scope.state / "adjacent-prestart-qualification.json"),
            "sha256": "213f895d9e6c08cfe025634aec68b5f762a896c22e1ed413881d6b109e7665f5",
        }
    if route is ADJACENT_99881173:
        return ADJACENT_99881173_PRESTART
    if route is ADJACENT_99873490:
        return ADJACENT_99873490_PRESTART
    if route is ADJACENT_99865367:
        return ADJACENT_99865367_PRESTART
    if route is ADJACENT_NEXT:
        return ADJACENT_NEXT_PRESTART
    return ADJACENT_RETRY_PRESTART if route is ADJACENT_RETRY else ADJACENT_PRESTART


def adjacent_proof_field(route):
    return "predecessor_verification" if uses_adjacent_verification(route) else "predecessor_overlap"


def adjacent_inputs(ops, profile, preflight, route):
    inputs = profile["node_plan_inputs"]
    layout = ops.bound(preflight["layout"])
    fixture = ops.bound(preflight["namespace"])
    prestart = ops.bound(adjacent_prestart(route))
    assert prestart["layout"] == preflight["layout"] and prestart["token_hook"] == HOOK
    assert prestart["previous_terminal"] == inputs["predecessor_terminal"]
    assert prestart["production_admission"] is prestart["publication_authorized"] is False
    assert prestart["pid1_success_cursor"] and prestart["read_only_namespace"]["uid"] == 1000
    assert prestart["read_only_namespace"]["terminal_readonly"]
    tokens = Path(prestart["token_root"])
    assert tokens == route.scope.state / "tokens"
    assert tokens.resolve() == tokens and tokens.stat().st_uid == 0
    assert {leaf.name for leaf in tokens.iterdir()} == {"qualification"}
    verification = ops.bound(preflight["predecessor_verification"])
    terminal = ops.bound(inputs["predecessor_terminal"])
    assert layout["inputs"] == inputs and layout["run_root"] == profile["run_root"]
    assert layout["namespace"] == preflight["namespace"]
    assert profile["predecessor_verification"] == preflight["predecessor_verification"]
    assert verification["publication_authorized"] is False
    assert terminal["private_output"]["terminal_checkpoint"]["slot"] == profile["first_slot"] - 1
    assert terminal["guard_drained"] is True and terminal["failure"] is None and terminal["publication_authorized"] is False
    assert fixture["uid"] == 1000 and fixture["cpus"] == [profile["guard_cpu"]]
    assert fixture["scratch_no_swap_bytes"] == profile["scratch_tmpfs_bytes"]
    assert fixture["node_sha256"] == profile["node"]["sha256"]
    assert fixture["replay_started"] is fixture["production_admission"] is False
    assert [row["path"] for row in fixture["bound_inputs"]] == [row["target"] for row in profile["readonly_bindings"]]
    terminal_view = Path(layout["predecessor_terminal_projection"]["path"])
    assert ops.ref(terminal_view) == layout["predecessor_terminal_projection"]
    proof = inputs[adjacent_proof_field(route)]
    target = Path(proof["path"])
    if uses_adjacent_verification(route):
        assert prestart["previous_verification"] == proof == preflight["predecessor_verification"]
        assert prestart["read_only_namespace"]["predecessor_verification_readonly"]
        assert verification["schema"] == "foundation-epoch231-adjacent-private-verification-completion-v1"
        positions, blocks = {
            ADJACENT_99865367.scope.unit: (7_847, 7_400),
            ADJACENT_99873490.scope.unit: (7_717, 7_200),
            ADJACENT_99881173.scope.unit: (8_123, 7_700),
            "horizon-qualify-checkpoint-continuation-231-99888826-retained-v1.service": (8_123, 7_700),
            "horizon-qualify-checkpoint-continuation-231-99888826-retained-retry-v2.service": (8_123, 7_700),
            "horizon-qualify-checkpoint-continuation-231-99896114-retained-v1.service": (8_123, 7_700),
            "horizon-qualify-checkpoint-continuation-231-99904088-retained-v1.service": (8_123, 7_700),
            "horizon-qualify-checkpoint-continuation-231-99911642-retained-v1.service": (8_123, 7_700),
            "horizon-qualify-checkpoint-continuation-231-99919374-retained-v1.service": (8_123, 7_700),
            "horizon-qualify-checkpoint-continuation-231-99919374-retained-repair-v1.service": (8_123, 7_700),
            "horizon-qualify-checkpoint-continuation-231-99926737-retained-v1.service": (8_123, 7_700),
        }.get(route.scope.unit, (7_830, 7_300))
        assert verification["positions"] == positions and verification["blocks"] == blocks
        assert verification["epoch"] == 231 and verification["verified"] is True
        assert verification["terminal"] == inputs["predecessor_terminal"]
        assert verification["producer_invocation"] == terminal["invocation_id"]
        assert verification["archive"] == terminal["private_output"]["archive"]
        directory = Path(layout["predecessor_verification_projection"]["path"]).parent
    else:
        assert prestart["previous_overlap"] == proof == verification["result"]
        assert prestart["read_only_namespace"]["overlap_readonly"] and verification["compared_slots"] == 31_244
        assert ops.bound(proof)["successor"] == inputs["predecessor_terminal"]
        directory = terminal_view.parent / "overlap-view"
    assert {path.name for path in directory.iterdir()} == {target.name}
    assert ops.ref(directory / target.name)["sha256"] == proof["sha256"]
    return layout, [f"{terminal_view}:{inputs['predecessor_terminal']['path']}", f"{directory}:{target.parent}"]


def assert_hourly_drained(ops, route):
    scope = route.scope
    timer = scope.guard.removesuffix(".service") + ".timer"
    for unit in (scope.unit, scope.guard, route.watcher, timer):
        status = ops.props(unit, ["ActiveState", "Job", "MainPID", "ControlGroup"])
        assert status["ActiveState"] in ("inactive", "failed") and status["Job"] == "", unit
        if unit != timer:
            assert status["MainPID"] == "0" and status["ControlGroup"] == "", unit


def deploy_plan(ops, route, profile, quote, resources, remote, projection_evidence):
    scope = route.scope
    dest = scope.state / "admitted"
    floor = resources["guard_floor_bytes"]
    inputs = profile["node_plan_inputs"]
    with tempfile.TemporaryDirectory(dir=scope.state) as staging:
        temporary = Path(staging)
        adjacent_evidence = {}
        if route.adjacent:
            adjacent_evidence = {name: inputs[name] for name in ("predecessor_terminal", adjacent_proof_field(route))}
            adjacent_evidence["adjacent_prestart_qualification"] = adjacent_prestart(route)
        fit = ops.funds.put(temporary / "admission.json", {
            **adjacent_evidence,
            "schema": ("jetstreamer-epoch231-adjacent-admission-v1" if route.adjacent else
                       "jetstreamer-epoch231-hourly-admission-v1"),
            "epochs": [231], "first_slot": profile["first_slot"],
            "last_slot": profile["last_slot"], "recorded_unix_seconds": int(time.time()), "producer_unit": scope.unit,
            "run_root": str(route.root), "node_sha256": profile["node"]["sha256"], "minimum_free_bytes": floor,
            "hourly_source_sha256": inputs["hourly_source"]["sha256"],
            "scratch_mount_bytes": profile["scratch_tmpfs_bytes"], "snapshot_sha256": inputs["snapshot"]["sha256"],
            "worker_sha256": profile["worker"]["sha256"], "index_projection_sha256": inputs["index_projection"]["sha256"],
            "profile": scope.profile, "preflight": scope.preflight, "roster": quote, "fixture": FIXTURE,
            "index_projection_namespace": projection_evidence,
            "remote_inventory": remote, "admitted": True, "complete_fleet_and_century_floor_bound": True,
            "actual_guard_and_owner_qualified": True, "publication_authorized": False,
        })
        admission = dict(fit, path=str(dest / "admission.json"))
        draft = ops.funds.put(temporary / "node_plan.json", {
            **inputs,
            "schema": ("jetstreamer-private-epoch231-adjacent-plan-v1" if route.adjacent else
                       "jetstreamer-private-epoch231-hourly-plan-v1"),
            "producer_unit": scope.unit,
            "node_sha256": profile["node"]["sha256"], "admission": admission, "run_root": str(route.root),
            "minimum_free_bytes": floor,
        })
        node_plan = dict(draft, path=str(dest / "node_plan.json"))
        deployment = ops.funds.put(temporary / "seal-plan.json", {
            "schema": "jetstreamer-sealed-deployment-plan-v1", "destination": str(dest),
            "members": [{"source": row["path"], "name": Path(row["path"]).name,
                         "sha256": row["sha256"], "mode": 0o444} for row in (fit, draft)],
        })
        subprocess.run([ops.checked_image(SEALER), deployment["path"], "--plan-sha256", deployment["sha256"],
                        "--self-sha256", SEALER["sha256"]], check=True, timeout=20, umask=0o022)
    assert ops.ref(Path(admission["path"])) == admission and ops.ref(Path(node_plan["path"])) == node_plan
    return admission, node_plan


def launch(kit, quote, remote, route=FIRST):
    ops = kit.ops
    scope = route.scope
    state, unit, guard, root = scope.state, scope.unit, scope.guard, route.root
    timer = guard.replace(".service", ".timer")
    profile = ops.bound(scope.profile)
    preflight = ops.bound(scope.preflight)
    test = ops.bound(FIXTURE)
    monitor = ops.checked_image(route.terminal)
    terminal_qualification = ops.bound(route.terminal_acceptance)
    if "binary" in terminal_qualification:
        assert terminal_qualification["binary"] == route.terminal
    else:
        assert terminal_qualification["binary_sha256"] == route.terminal["sha256"]
    assert terminal_qualification["absent_launch_refused"] and terminal_qualification["tests_passed"] == route.terminal_tests
    assert test["guard_drained"] and test["fixture_replay"] is False
    assert preflight["profile"] == scope.profile and preflight["production_admission"] is False
    node = profile["node"]["path"] if route.flag == RETAINED_99919374_REPAIR_FLAG else ops.checked_image(profile["node"])
    worker = ops.checked_image(profile["worker"])
    hook = ops.checked_image(HOOK)
    projection_view = Path(profile["node_plan_inputs"]["index_projection"]["path"])
    projection_sha = profile["node_plan_inputs"]["index_projection"]["sha256"]
    if route.flag in RETAINED_FLAGS:
        projection_evidence = preflight["namespace"]
        projection = ops.bound(projection_evidence)
        assert projection["cgroup_drained"] and projection["uid"] == 1000
        assert ops.ref(projection_view) == profile["node_plan_inputs"]["index_projection"]
        assert projection_view.lstat().st_gid == 1000
        projection_mount, projection_mode = str(projection_view), 0o440
    else:
        projection_evidence = PROJECTION
        projection = ops.bound(PROJECTION)
        assert projection["view"] == str(projection_view) and projection["target"] == str(projection_view.parent)
        assert projection["fixture"]["uid"] == 1000 and projection["fixture"]["readonly"]
        assert projection["fixture"]["sha256"] == projection_sha
        packaged_projection = Path(projection["source"])
        assert ops.ref(packaged_projection / projection_view.name)["sha256"] == projection_sha
        assert ops.ref(packaged_projection / "deployment-seal-receipt.json")["sha256"] == projection["deployment_seal_sha256"]
        projection_mount, projection_mode = f"{packaged_projection}:{projection_view.parent}", 0o444
    ops.checked_image(profile["guard"])
    assert profile["run_root"] == str(root) and profile["unit"] == unit
    if route.flag in RETAINED_EXTENSIONS:
        assert (profile["producer_cpus"], profile["guard_cpu"], profile["watcher_cpu"]) == ("0-5", 7, 9)
    else:
        assert profile["producer_cpus"] == "48-53" and profile["guard_cpu"] == 54
    assert all(ops.props(member, ["ActiveState", "Job"]) == {"ActiveState": "inactive", "Job": ""}
               for member in (unit, guard, timer, route.watcher))
    assert not any((state / leaf).exists() for leaf in ("cadence-registration.json", "guard-plan.json"))
    root_members = {"ledger", "scratch"}
    if route.adjacent:
        adjacent_layout, adjacent_bindings = adjacent_inputs(ops, profile, preflight, route)
    elif route.precreated_layout:
        fixture = ops.bound(preflight["namespace"])
        assert fixture["effective_uid"] == 1000 and fixture["scratch_write_read_unlink_passed"]
        assert fixture["scratch_mount_bytes"] == profile["scratch_tmpfs_bytes"]
        assert fixture["swap_max_bytes"] == 0 and not fixture["replay_started"]
        assert len(fixture["read_only_indices"]) == len(profile["readonly_bindings"])
        tokens = state / "tokens"
        assert tokens.resolve() == tokens and tokens.stat().st_uid == 0
        assert {leaf.name for leaf in tokens.iterdir()} == {"qualification"}
        assert not any((tokens / "qualification").iterdir())
    optional = {"output", "receipts"} if route.precreated_layout else set()
    existing = {leaf.name for leaf in root.iterdir()}
    assert root_members <= existing <= root_members | optional
    for leaf in existing & optional:
        directory = root / leaf
        assert directory.resolve() == directory and not any(directory.iterdir())
    assert {leaf.name for leaf in (root / "ledger").iterdir()} == {"compact-indexes"}
    if route.precreated_layout:
        for directory in (root, root / "ledger"):
            identity = directory.lstat()
            assert directory.resolve() == directory and stat.S_ISDIR(identity.st_mode)
            assert identity.st_uid == 1000 and stat.S_IMODE(identity.st_mode) & 0o077 == 0, directory
        receipts = state / "guard-receipts"
        receipts.mkdir(mode=0o700, exist_ok=True)
        identity = receipts.lstat()
        assert receipts.resolve() == receipts and stat.S_ISDIR(identity.st_mode)
        assert identity.st_uid == 0 and stat.S_IMODE(identity.st_mode) == 0o700, receipts
    proof = ops.bound(quote)
    resources = proof["capacity"]
    assert resources["protected_226_suffix_state"] == "verified-closed"
    current_fit(kit, proof, root, scope)
    for leaf in existing & optional:
        (root / leaf).rmdir()
    dest = state / "admitted"
    if route.precreated_layout and dest.exists():
        assert dest.resolve() == dest and dest.stat().st_uid == 0
        dest.rmdir()
    assert not dest.exists()
    tokens = state / "tokens"
    tokens.mkdir(mode=0o755, exist_ok=route.precreated_layout)
    tokens.chmod(0o755)
    scratch = root / "scratch"
    bindings = [f"{row['source']}:{row['target']}" for row in profile["readonly_bindings"]]
    bindings.append(projection_mount)
    if route.adjacent:
        bindings.extend(adjacent_bindings)
    node_identity = None
    projected_members = ()
    if route.flag in (RETAINED_99919374_FLAG, RETAINED_99919374_REPAIR_FLAG):
        projection = ops.bound(profile["canonical_static_projection"])
        assert profile["canonical_static_projection"] == adjacent_layout["canonical_static_projection"]
        assert projection["canonical_layout"] == preflight["namespace_input"]
        assert projection["layout"] == adjacent_layout["namespace_view"]
        assert projection["layout"]["sha256"] == ops.bound(preflight["namespace"])["sealed_input_sha256"]
        deployed_layout = ops.bound(projection["layout"])
        assert deployed_layout["canonical_layout"] == preflight["namespace_input"]
        mount = projection["mount"]
        assert deployed_layout["canonical_static_mount"] == mount
        assert Path(mount["target"]) == Path(node).parent
        directory = ("horizon231-99919374-distinct-repair-view-v1" if route.flag == RETAINED_99919374_REPAIR_FLAG
                     else "horizon231-99919374-production-view-v1")
        assert mount["source"] == str(BASE / directory)
        projected_members = mount["members"]
        assert {Path(row["canonical"]["path"]).name for row in projected_members} == {
            "epoch-hashes.txt", "retained-source.json", "jetstreamer-node", "jetstreamer-historical-worker-v1-6-20",
        }
        for row in projected_members:
            canonical, deployed = row["canonical"], row["deployed"]
            assert Path(canonical["path"]).parent == Path(mount["target"])
            assert Path(deployed["path"]) == Path(mount["source"]) / Path(canonical["path"]).name
            assert canonical["sha256"] == deployed["sha256"]
            if canonical in (profile["node"], profile["worker"]):
                executable = ops.checked_image(deployed)
                if canonical == profile["node"]:
                    node_identity = executable
            else:
                assert ops.ref(canonical["path"]) == canonical and ops.ref(deployed["path"]) == deployed
        assert node_identity is not None
        bindings.append(f'{mount["source"]}:{mount["target"]}')
    admission, node_plan = deploy_plan(ops, route, profile, quote, resources, remote, projection_evidence)
    properties = {
        "Type": "exec", "User": "ubuntu", "Group": "ubuntu", "UMask": "0077",
        "Restart": "no", "KillMode": "control-group", "Delegate": "no", "TimeoutStartSec": "180",
        "ProtectSystem": "strict", "ProtectHome": "read-only", "LimitCORE": "0", "NoNewPrivileges": "yes",
        "OOMPolicy": "kill", "ReadWritePaths": str(root), "BindReadOnlyPaths": " ".join(bindings),
        "TemporaryFileSystem": f"{scratch}:rw,nosuid,nodev,exec,noswap,size=96G,mode=0700,uid=1000,gid=1000",
        "UnsetEnvironment": "HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL",
        **profile["properties"],
    }
    if route.adjacent:
        properties["ReadOnlyPaths"] = str(tokens)
    environment = {
        "JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION": worker,
        "JETSTREAMER_ALLOW_CANDIDATE_RUNTIME": "1", "TMPDIR": str(scratch),
        "CLOUDSDK_CONFIG": str(scratch / "isolated-empty-gcloud"),
        "RAYON_NUM_THREADS": "6", "TOKIO_WORKER_THREADS": "2", "MALLOC_ARENA_MAX": "2", "RUST_MIN_STACK": "67108864",
    }
    args = [f"--property={key}={value}" for key, value in properties.items()]
    args.extend(f"--setenv={key}={value}" for key, value in environment.items())
    argv = [node, "231", str(root / "ledger"), "--verify", "--checkpoint-continuation-plan=" + node_plan["path"],
            "--checkpoint-continuation-plan-sha256=" + node_plan["sha256"]]
    observed = {}

    def on_held(owner):
        observed["producer_iid"] = owner["InvocationID"]

    def confirm(held, plan, sample, clock, next_tick):
        assert sample["producer_invocation_id"] == held["InvocationID"] and sample["trip_reason"] is None
        assert clock["ActiveState"] == "active" and time.monotonic_ns() // 1000 < next_tick
        assert ops.props(guard, ["AllowedCPUs", "MemoryMax"]) == {
            "AllowedCPUs": str(profile["guard_cpu"]), "MemoryMax": str(1 << 30),
        }
        names = Path("/proc") / held["ControlPID"]
        namespace = names / "root"
        for row in projected_members:
            projected = namespace / Path(row["canonical"]["path"]).relative_to("/")
            assert projected.samefile(row["deployed"]["path"])
            assert os.statvfs(projected).f_flag & os.ST_RDONLY
            with projected.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == row["deployed"]["sha256"]
        for row in profile["readonly_bindings"]:
            target = namespace / Path(row["target"]).relative_to("/")
            identity = target.stat()
            assert os.statvfs(target).f_flag & os.ST_RDONLY
            assert (identity.st_dev, identity.st_ino, identity.st_size) == tuple(
                row["identity"][key] for key in ("device", "inode", "bytes"))
        viewed_projection = namespace / projection_view.relative_to("/")
        assert os.statvfs(viewed_projection).f_flag & os.ST_RDONLY
        with viewed_projection.open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == projection_sha
            assert os.fstat(stream.fileno()).st_mode & 0o777 == projection_mode
        inputs = profile["node_plan_inputs"]
        snapshot = namespace / Path(inputs["snapshot"]["path"]).relative_to("/")
        assert os.statvfs(snapshot).f_flag & os.ST_RDONLY
        if route.adjacent:
            snap = snapshot.stat()
            assert (snap.st_dev, snap.st_ino, snap.st_size, snap.st_mtime_ns, snap.st_ctime_ns) == tuple(
                adjacent_layout["snapshot_identity"][key] for key in ("device", "inode", "length", "mtime_ns", "ctime_ns"))
            for name in ("predecessor_terminal", adjacent_proof_field(route)):
                payload = namespace / Path(inputs[name]["path"]).relative_to("/")
                assert os.statvfs(payload).f_flag & os.ST_RDONLY
                assert ops.ref(payload)["sha256"] == inputs[name]["sha256"]
        else:
            payload = namespace / Path(inputs["prefix_archive"]["path"]).relative_to("/")
            assert os.statvfs(payload).f_flag & os.ST_RDONLY
        view = namespace / scratch.relative_to("/")
        mounted, = (line.split(" - ", 1)[1].split() for line in (names / "mountinfo").read_text().splitlines()
                    if line.split()[4] == str(scratch))
        usage = os.statvfs(view)
        assert mounted[0] == "tmpfs" and "noswap" in mounted[2].split(",")
        assert usage.f_frsize * usage.f_blocks == profile["scratch_tmpfs_bytes"] and not list(view.iterdir())
        assert (view.stat().st_uid, view.stat().st_mode & 0o777) == (1000, 0o700)
        if time.time() - proof["recorded_unix_seconds"] > 90:
            raise RuntimeError("epoch 231 fit expired before guard release")
        confirmation = current_fit(kit, proof, root, scope, held=True)
        observed["guard_release"] = ops.funds.put(state / "guard-release-fit.json", {
            "schema": "foundation-epoch231-hourly-guard-release-fit-v1", "invocation_id": held["InvocationID"],
            "roster": quote, "guard_plan": plan, "node_plan": node_plan, "fit": confirmation,
            "publication_authorized": False,
        })

    template = ops.bound(profile["static_guard_plan"])
    try:
        owner, plan, token, guard_sample = activate_guarded(
            kit, 231, state, tokens, unit, guard, profile["guard"], template, admission, args,
            f"ExecStartPre=/usr/bin/bash {hook} 60 {tokens}", argv, on_held=on_held,
            before_release=confirm, guard_cpuset=str(profile["guard_cpu"]), node_identity_path=node_identity)
        registration = ops.funds.put(state / "cadence-registration.json", {
            "schema": "jetstreamer-historical-performance-launch-receipt-v1",
            "kind": scope.kind, "epoch": 231, "unit": unit, "run_root": str(root), "invocation_id": owner["invocation_id"],
            "main_pid": owner["main_pid"], "node_path": node, "worker": profile["worker"], "profile": scope.profile,
            "admission": admission, "node_plan": node_plan, "guard_plan": plan, "active_guard": guard_sample,
            "launch_token": token, "guard_release_fit": observed["guard_release"], "evidence": {"units": [owner]},
            "launched": True, "diagnostic_only": True, "canonical_epoch_publication_authorized": False,
            "remote_mutations": False, "r2_mutations": False,
        })
    except BaseException:
        iid = observed.get("producer_iid")
        if iid and ops.props(unit, ["InvocationID"])["InvocationID"] == iid:
            subprocess.run(["systemctl", "stop", unit], check=True, timeout=25)
        if iid and (state / "guard-plan.json").is_file():
            for member in (timer, guard):
                if ops.props(member, ["LoadState"])["LoadState"] != "not-found":
                    subprocess.run(["systemctl", "stop", member], check=True, timeout=25)
        raise
    # The watcher retains PID 1's process reference while the producer executes.
    watcher_cpu = (profile["watcher_cpu"] if route.flag in RETAINED_EXTENSIONS
                   else 55 if route.flag in RETAINED_FLAGS else 54)
    subprocess.run([
        "systemd-run", "--quiet", "--service-type=exec", f"--unit={route.watcher}",
        f"--property=AllowedCPUs={watcher_cpu}",
        f"--property=MemoryMax={profile['control_memory_bytes']}",
        "--property=MemorySwapMax=0",
        f"--property=RuntimeMaxSec={int(profile['properties']['RuntimeMaxSec']) + 300}",
        "--property=Restart=on-failure", "--property=RestartSec=15",
        "--property=StartLimitIntervalSec=600", "--property=StartLimitBurst=4",
        "--property=TasksMax=32", "--property=LimitCORE=0", "--property=UMask=0077",
        "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
        "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes",
        f"--property=ReadWritePaths={state}", "--", monitor, route.terminal_command,
        registration["sha256"],
    ], check=True, timeout=15)
    watcher = ops.props(route.watcher, ["ActiveState", "InvocationID", "MainPID"])
    assert watcher["ActiveState"] == "active" and int(watcher["MainPID"]) > 0
    ops.funds.put(state / "terminal-watcher.json", {
        "schema": "foundation-epoch231-hourly-terminal-watcher-v1", "unit": route.watcher,
        "registration": registration, "artifact": route.terminal, "acceptance": route.terminal_acceptance,
        "watcher": watcher, "publication_authorized": False,
    })
    return registration


def running_owners():
    listed = subprocess.check_output([
        "systemctl", "list-units", "--type=service", "--state=running,activating", "--plain", "--no-legend", "--no-pager",
    ], text=True, timeout=15)
    return {line.split()[0] for line in listed.splitlines()
            if line.startswith(("horizon-", "foundation-", "archive-", "jetstreamer-", "qa-", "epoch"))}


if __name__ == "__main__":
    routes = {"--run": FIRST, "--run-extension": TAIL, "--run-retry": RETRY, "--run-adjacent-99849803": ADJACENT, "--run-adjacent-99849803-retry": ADJACENT_RETRY,
              "--run-adjacent-99857650": ADJACENT_NEXT, "--run-adjacent-99865367": ADJACENT_99865367,
              "--run-adjacent-99873490": ADJACENT_99873490,
              "--run-adjacent-99881173": ADJACENT_99881173}
    assert __debug__ and os.geteuid() == 0 and len(sys.argv) == 2
    if sys.argv[1] == "--run-following":
        import epoch231_99826585_cadence as following
        routes["--run-following"] = following_route(following)
    elif sys.argv[1] == "--run-through-99834333":
        import epoch231_99834333_cadence as through
        routes["--run-through-99834333"] = through_99834333_route(through)
    elif sys.argv[1] == "--run-through-99841973":
        sys.path.insert(0, str(CONTROL))
        import epoch231_99841973_cadence as next231
        routes["--run-through-99841973"] = through_99841973_route(next231)
    if sys.argv[1] == "--run-retained-99888826":
        import epoch231_99888826_cadence as retained
        installed = retained.checked_release()
        routes[sys.argv[1]] = retained_route(retained, installed)
    elif sys.argv[1] == "--run-retained-99911642":
        import epoch231_99911642_cadence as retained
        installed = retained.checked_release()
        routes[sys.argv[1]] = retained_99911642_route(retained, installed)
    elif sys.argv[1] == "--run-retained-99919374-repair":
        import epoch231_99919374_cadence as failed
        import epoch231_99919374_repair_cadence as retained
        installed = retained.checked_release()
        routes[sys.argv[1]] = retained_99919374_route(retained, installed, repair=True)
    elif sys.argv[1] == "--run-retained-99919374":
        import epoch231_99919374_cadence as retained
        installed = retained.checked_release()
        routes[sys.argv[1]] = retained_99919374_route(retained, installed)
    elif sys.argv[1] == "--run-retained-99926737":
        import epoch231_99926737_cadence as retained
        installed = retained.checked_release()
        routes[sys.argv[1]] = retained_99926737_route(retained, installed)
    elif sys.argv[1] == "--run-retained-99904088":
        import epoch231_99904088_cadence as next_retained
        installed = next_retained.checked_release()
        routes[sys.argv[1]] = retained_extension_route(next_retained, installed, next_window=True)
    elif sys.argv[1] == "--run-retained-99896114":
        import epoch231_99896114_cadence as extension_retained
        installed = extension_retained.checked_release()
        routes[sys.argv[1]] = retained_extension_route(extension_retained, installed)
    elif sys.argv[1] == "--run-retained-99888826-retry":
        import epoch231_99888826_retry_cadence as retry_retained
        installed = retry_retained.checked_release()
        routes[sys.argv[1]] = retained_route(retry_retained, installed, retry=True)
    route = routes[sys.argv[1]]
    os.umask(0o077)
    kit = load_existing()
    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    for source in (Path(__file__), Path(current_fit.__code__.co_filename), Path(activate_guarded.__code__.co_filename)):
        assert source.read_bytes() == git("show", f"origin/account-updates:{SOURCE / source.name}")
    if route.flag in RETAINED_FLAGS:
        assert installed["preflight"] == route.scope.preflight
        assert_hourly_drained(kit.ops, ADJACENT_99873490)
        assert_hourly_drained(kit.ops, ADJACENT_99881173)
        if route.flag in RETAINED_EXTENSIONS:
            if route.flag == RETAINED_99926737_FLAG:
                import epoch231_99919374_repair_cadence as predecessor
                assert_hourly_drained(kit.ops, retained_99919374_route(
                    predecessor, predecessor.checked_release(), repair=True,
                ))
                prior_slot = 99_919_374
            elif route.flag in (RETAINED_99919374_FLAG, RETAINED_99919374_REPAIR_FLAG):
                if route.flag == RETAINED_99919374_REPAIR_FLAG:
                    assert_hourly_drained(kit.ops, retained_99919374_route(failed, failed.checked_release()))
                    failed_ref = installed["failed_start"]
                    assert failed_ref["sha256"] == "0b5c96a2da51b62363d0c17bff3212e63e9513336ff84426e9e37f0a197c857d"
                    refusal = kit.ops.bound(failed_ref)
                    assert refusal["producer_drained"] and refusal["guard_drained"]
                    assert refusal["historical_worker_started"] is False
                import epoch231_99911642_cadence as predecessor
                assert_hourly_drained(kit.ops, retained_99911642_route(predecessor, predecessor.checked_release()))
                prior_slot = 99_911_642
            elif route.flag == RETAINED_99911642_FLAG:
                import epoch231_99904088_cadence as predecessor
                assert_hourly_drained(
                    kit.ops, retained_extension_route(predecessor, predecessor.checked_release(), next_window=True),
                )
                prior_slot = 99_904_088
            elif route.flag == RETAINED_NEXT_FLAG:
                import epoch231_99896114_cadence as predecessor
                assert_hourly_drained(kit.ops, retained_extension_route(predecessor, predecessor.checked_release()))
                prior_slot = 99_896_114
            else:
                import epoch231_99888826_retry_cadence as prior_retained
                assert_hourly_drained(kit.ops, retained_route(prior_retained, prior_retained.checked_release(), retry=True))
                prior_slot = 99_888_826
            prior = kit.ops.bound(installed["prior_terminal"])
            assert prior["schema"] == "foundation-epoch231-hourly-terminal-v1"
            assert prior["guard_drained"] is True and prior["failure"] is None
            pid1 = kit.ops.bound(prior["pid1_exit"])
            assert pid1["schema"] == "foundation-epoch231-hourly-pid1-exit-v1"
            assert pid1["launch"] == prior["launch"] and pid1["producer_invocation"] == prior["invocation_id"]
            assert pid1["properties"] == prior["producer"]
            assert pid1["properties"]["Result"] == "success" and pid1["properties"]["ExecMainStatus"] == "0"
            assert pid1["properties"]["MainPID"] == "0" and pid1["properties"]["ControlGroup"] == ""
            assert prior["private_output"]["terminal_checkpoint"]["slot"] == prior_slot
        elif route.flag == RETAINED_RETRY_FLAG:
            old = "horizon-qualify-checkpoint-continuation-231-99888826-retained-v1.service"
            fields = ["ActiveState", "Job", "MainPID", "ControlGroup"]
            manager = kit.ops.props(old, fields)
            assert manager["ActiveState"] in ("inactive", "failed")
            assert manager["Job"] == "" and manager["MainPID"] == "0" and manager["ControlGroup"] == ""
            assert not (Path("/sys/fs/cgroup/system.slice") / old).exists()
            assert kit.ops.bound(installed["failed_terminal"])["guard_drained"] is True
    elif route is ADJACENT_99881173:
        import epoch231_99881173_cadence
        installed = epoch231_99881173_cadence.checked_release()
        assert installed["preflight"] == route.scope.preflight
        assert_hourly_drained(kit.ops, ADJACENT_99873490)
    elif route is ADJACENT_99873490:
        import epoch231_99873490_cadence
        installed = epoch231_99873490_cadence.checked_release()
        assert installed["preflight"] == route.scope.preflight
        assert_hourly_drained(kit.ops, ADJACENT_99865367)
    elif route is ADJACENT_99865367:
        import epoch231_99865367_cadence
        installed = epoch231_99865367_cadence.checked_release()
        assert installed["preflight"] == route.scope.preflight
        assert_hourly_drained(kit.ops, ADJACENT_NEXT)
    elif route is ADJACENT_NEXT:
        import epoch231_99857650_cadence
        installed = epoch231_99857650_cadence.checked_release()
        assert installed["preflight"] == route.scope.preflight
        assert_hourly_drained(kit.ops, ADJACENT_RETRY)
    elif route.adjacent:
        if route is ADJACENT_RETRY:
            import epoch231_adjacent_retry_cadence
            installed = epoch231_adjacent_retry_cadence.checked_release()
            assert installed["preflight"] == route.scope.preflight
            assert_hourly_drained(kit.ops, ADJACENT)
            failed = kit.ops.bound({
                "path": str(ADJACENT.scope.state / "terminal.json"),
                "sha256": "703076ebcafef9faf9dbdc0b416e399ab70d2ebbfc666742e9fb8af014ed5bbe",
            })
            assert failed["failure"] and failed["guard_drained"]
        else:
            import epoch231_296_adjacent_cadence
            installed = epoch231_296_adjacent_cadence.checked_release()
            assert installed["preflights"]["adjacent-99849803-v1"] == route.scope.preflight
        import epoch231_99841973_cadence as predecessor
        assert_hourly_drained(kit.ops, through_99841973_route(predecessor))
        assert kit.ops.props("foundation-231-99841973-private-overlap-v1.service",
                             ["ActiveState", "Job", "MainPID", "ControlGroup"]) == {
            "ActiveState": "inactive", "Job": "", "MainPID": "0", "ControlGroup": "",
        }
    elif route is RETRY:
        installed = retry.checked_release()
        assert_hourly_drained(kit.ops, TAIL)
    elif sys.argv[1] == "--run-following":
        assert Path(following.__file__).read_bytes() == git("show", f"origin/account-updates:{SOURCE / Path(following.__file__).name}")
        installed = following.checked_release()
        assert_hourly_drained(kit.ops, RETRY)
    elif sys.argv[1] == "--run-through-99834333":
        import epoch231_99826585_cadence as prior
        assert Path(through.__file__).read_bytes() == git("show", f"origin/account-updates:{SOURCE / Path(through.__file__).name}")
        installed = through.checked_release()
        assert_hourly_drained(kit.ops, following_route(prior))
        assert kit.ops.props(through.COMPARATOR, ["ActiveState", "Job", "MainPID", "ControlGroup"]) == {
            "ActiveState": "inactive", "Job": "", "MainPID": "0", "ControlGroup": "",
        }
    elif sys.argv[1] == "--run-through-99841973":
        import epoch231_99834333_cadence as predecessor
        assert Path(next231.__file__).read_bytes() == git("show", f"origin/account-updates:{SOURCE / Path(next231.__file__).name}")
        installed = next231.checked_release()
        assert_hourly_drained(kit.ops, through_99834333_route(predecessor))
        assert kit.ops.props("foundation-231-99834333-private-overlap-v1.service",
                             ["ActiveState", "Job", "MainPID", "ControlGroup"]) == {
            "ActiveState": "inactive", "Job": "", "MainPID": "0", "ControlGroup": "",
        }
    elif route is TAIL:
        installed = extension.checked_release()
    else:
        installed = cadence.checked_release()
    if route is ADJACENT_99881173 or route.flag in RETAINED_FLAGS:
        cycle = installed["binding"]
    else:
        cycle = installed["successor_cycle" if route is FIRST else "cycle"]
    assert f"argv[]=/usr/bin/python3 -B {cycle['path']} run ;" in kit.ops.props(
        "foundation-publication-cadence-v222.service", ["ExecStart"])["ExecStart"]
    with kit.partition.take():
        last = kit.ops.bound(route.scope.profile)["last_slot"]
        remote = inventory(kit, epoch=231, unit=f"foundation-231-hourly-{last}-inventory-v1")
        roster = installed["roster"]
        if route is ADJACENT:
            qualification = kit.ops.bound(ADJACENT_DRAIN_ROSTER)
            assert qualification["schema"] == "foundation-epoch296-adjacent-drain-roster-qualification-v1"
            assert qualification["pid1_success_cursor"]
            assert qualification["admission_issued"] is qualification["publication_authorized"] is False
            roster = qualification["image"]
        roster_image = kit.ops.checked_image(roster)
        quote_dir = BASE / f"horizon262-foundation-roster-231-{last}-admission-{time.time_ns()}"
        before = running_owners()
        # The native tool owns the cadence lock during measurement.
        subprocess.run([roster_image, quote_dir, route.flag], check=True, timeout=25)
        quote = kit.ops.ref(quote_dir / "roster.json")
        measured = kit.ops.bound(quote)
        guards = {row["unit"] for row in measured["periodic_guards"].values()}
        with (CONTROL / "cycle.lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            assert kit.ops.props("foundation-publication-cadence-v222.service", ["ActiveState", "Job"]) == {
                "ActiveState": "inactive", "Job": ""}
            assert running_owners() - guards == before - guards, "active roster changed after the epoch 231 quote"
            print(launch(kit, quote, remote, route))
