"""Render inert overlays from exact local Git objects, always in memory.

No compiler, staging, network, service, status query or replay. Only the stock
role has a trace overlay. A measured control is needed before any sibling.
"""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
STOCK = "46b4b4ad551b9f7866a8aa6fb8569dc9e9917908"
CURRENT = "f5046001f7cb3edef23b2d27ba643a92702f1a9f"
H = "historical-runtime/v1_6_20/"
Q = H + "vendor/solana-runtime-1.6.20/src/"
E = H + "worker/src/"
J = "jetstreamer-node/src/"
TEST = H + "worker/tests/epoch230_99695961.rs"
TESTS = [
    "signed_parent_dual_role_and_sysvar_flags",
    "mutated_unsigned_shapes_are_not_signed_exceptions",
    "actual_read_lock_conflict_is_activation_gated",
    "unchanged_executable_is_a_physical_write_under_stock_policy",
    "vote_binds_parent_bank_not_poh_or_synthetic_sibling",
]
BACKEND = "solana-v1.6.20-e230-99695961-observe-stock-v1"
COMMON = [
    H + "Cargo.toml", H + "Cargo.lock", H + "worker/Cargo.toml",
    H + "worker/build.rs", E + "runtime.rs", E + "main.rs",
    Q + "accounts.rs", Q + "accounts_db.rs", Q + "accounts_hash.rs",
    Q + "lib.rs", Q + "bank.rs", Q + "message_processor.rs", Q + "rent_collector.rs",
    "historical-runtime/protocol-schema/src/lib.rs",
    J + "historical.rs", J + "historical_replay.rs", J + "compatibility.rs",
]
TEMPLATES = [
    "wire_observe.rs", "epoch230_observe.rs", "bank_observe.rs.inc",
    "epoch230_99695961.rs", "signed-review.json",
]


def require(value, reason):
    if not value:
        raise ValueError(reason)


def hashes(mapping):
    return {k: sha256(v).hexdigest() for k, v in mapping.items()}


def source(rev, path):
    # Both revision and filenames originate in this source file. No working
    # tree or remotes are used as fallbacks.
    return check_output(["git", "-c", "safe.directory=" + str(REPO),
                         "-C", str(REPO), "cat-file", "blob", rev + ":" + path])


def materials():
    inputs = {
        "stock": {k: source(STOCK, k) for k in COMMON},
        "current": {k: source(CURRENT, k) for k in COMMON + [
            H + "vendor/solana-program-1.6.20/src/message.rs",
            H + "vendor/solana-program-1.6.20/Cargo.toml",
            H + "vendor/solana-program-1.6.20/src/epoch229_hourly_demotion.rs",
            E + "epoch230_profile.rs", E + "epoch230_bank.rs",
        ]},
        "templates": {k: (HERE/k).read_bytes() for k in TEMPLATES},
    }
    return inputs


def overlay(inputs, pinned):
    require({name: hashes(data) for name, data in inputs.items()} == pinned, "source drift")
    stock, now, templates = (inputs[k] for k in ("stock","current","templates"))
    for path in (Q+"accounts.rs", Q+"accounts_hash.rs", Q+"rent_collector.rs"):
        require(stock[path] == now[path], "changed storage predicate or Merkle implementation")
    lock = stock[H+"Cargo.lock"]
    require(b'name = "solana-program"\nversion = "1.6.20"\nsource = "git+https://github.com/solana-labs/solana.git?rev=77bdb45d4af61fc687161ec06cc0178ff79726d5#77bdb45d4af61fc687161ec06cc0178ff79726d5"' in lock, "stock origin")
    require(b"demotion" not in stock[H+"worker/Cargo.toml"], "foreign stock policy")
    profile = stock[J+"historical_replay.rs"]
    require(b"if actual.error != expected_error" in profile and
            b"if actual.fee != scheduled.status_meta.fee" in profile, "lost strict comparison")
    out = {}
    def edit(path, old, new, n=1):
        text = out.get(path, stock[path]).decode()
        require(text.count(old) == n, "ambiguous stock anchor " + path)
        out[path] = text.replace(old,new).encode()
    # Paired private identities. A production parent will reject this worker,
    # and this diagnostic parent will reject the original worker.
    for path,n in ((E+"main.rs",2), (J+"historical.rs",1), (J+"compatibility.rs",1)):
        edit(path, '"solana-v1.6.20"', '"'+BACKEND+'"', n)
    edit(E+"main.rs", "mod runtime;", "mod runtime;\nmod wire_observe;")
    edit(Q+"lib.rs", "pub mod accounts;", "pub mod epoch230_observe;\npub mod accounts;")
    out[E+"wire_observe.rs"] = templates["wire_observe.rs"]
    out[Q+"epoch230_observe.rs"] = templates["epoch230_observe.rs"]
    pre = "        let ret = AccountsHash::accumulate_account_hashes(hashes);"
    edit(Q+"accounts_db.rs",pre,"        crate::epoch230_observe::leaves(slot, &hashes);\n"+pre)
    pre = '        info!(\n            "bank frozen: {} hash: {} accounts_delta:'
    edit(Q+"bank.rs",pre, templates["bank_observe.rs.inc"].decode()+pre)
    path = E+"runtime.rs"
    pre = "    execution_wave_metrics: ExecutionWaveMetrics,"
    edit(path,pre,pre+"\n    observer_230: crate::wire_observe::Observer,")
    for width, suffix in ((16, ""), (12, "false),")):
        pad = " " * width
        pre = "\n"+pad+"execution_wave_metrics: ExecutionWaveMetrics::new("+suffix
        edit(path,pre,"\n"+pad+"observer_230: Default::default(),"+pre)
    pre = "                validate_candidate_snapshot_slot(archive_slot)?;"
    edit(path,pre,pre+'\n                if archive_slot != 99_665_644 { return Err("wrong diagnostic snapshot".into()); }')
    pre = "                validate_candidate_snapshot_slot(loaded.bank.slot())?;"
    edit(path,pre,pre+'''
                if loaded.bank.slot() != 99_665_644 || !stable_cluster ||
                    loaded.expected_accounts_hash.to_string() != "2RzhQHYnDqtmBU96L9AZWXyqQvueaKanehcNhYZNGJTZ" {
                    return Err("wrong diagnostic source".into());
                }''')
    pre = "                validate_candidate_entry_slot(request.slot)?;"
    edit(path,pre,pre+'''
                if request.slot < 99_665_645 || request.slot > 99_698_428 {
                    return Err("outside diagnostic profile".into());
                }''')
    pre = "        self.next_entry_index = self\n            .next_entry_index"
    edit(path,pre,'''        if request.slot == 99_695_960 || request.slot == 99_695_961 {
            self.observer_230.entry(&request, &transactions, &outcomes, &writes, &self.bank);
        }
'''+pre)
    pre = '        self.execution_wave_metrics.report("checkpoint");'
    edit(path,pre,pre+'''
        crate::wire_observe::checkpoint(&self.bank, &accounts_hash, writes.len(), self.write_cursor);''')
    # Inserts only, no changed fees, statuses, locks, waves, protocol or data.
    for key in (path,Q+"lib.rs",Q+"bank.rs",Q+"accounts_db.rs"):
        original = iter(out[key].splitlines())
        require(all(row in original for row in stock[key].splitlines()), "removed stock source "+key)
    return out


def plan(inputs, pinned):
    out = overlay(inputs, pinned)
    test = inputs["templates"]["epoch230_99695961.rs"]
    require(test.count(b"#[test]") == len(TESTS) and
            all(test.count(("fn " + k + "()").encode()) == 1 for k in TESTS), "test selectors")
    argv = ["/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo",
            "test","--locked","--offline","--release","--no-default-features","--jobs","2",
            "-p","jetstreamer-historical-worker-v1-6-20","--test","epoch230_99695961"]
    matrix = []
    for role,rev,features in (("original", STOCK, []), ("vendored-control", CURRENT, []),
            ("existing-rule-test", CURRENT, ["--features","epoch230-called-program-demotion"])):
        matrix.append(dict(role=role, revision=rev, overlay=hashes({TEST:test}),
                           cwd=H, argv=argv+features+["--","--test-threads=1","--show-output"],
                           tests=TESTS, expected_synthetic_writes=9 if features else 10))
    return dict(schema="foundation-e230-signed-native-diagnostic-plan-v1",
                proposed_serial_test_limits=dict(cpus=2, swap_bytes=0, ram_bytes=24<<30,
                    temporary_bytes_within_ram=20<<30,evidence_bytes=128<<20,
                    maximum_seconds_per_role=1200, reservations=False),
                native_tests=matrix, rustc="1.51.0 (2fd73fabe 2021-03-23)",
                stock_observation=dict(revision=STOCK, backend=BACKEND, changes=hashes(out),
                    unchanged_status_and_fee_reader=pinned["stock"][J+"historical_replay.rs"],
                    unchanged_accounts=pinned["stock"][Q+"accounts.rs"],
                    first=99665645,last=99698428,snapshot=99665644,
                    roles=1, maximum_trace_bytes=2*(1<<25)+(3858+384)*32+9*4096),
                stock_control_measured=False, native_executed=False, repair_approved=False,
                publication_authorized=False, diagnostic_admitted=False)


def verify():
    record = json.loads((HERE/"recipe.json").read_bytes())
    result = plan(materials(),record["inputs"])
    require(result == record["plan"], "changed render")
    return result


if __name__ == "__main__":
    print(json.dumps(verify(),indent=2,sort_keys=True))
