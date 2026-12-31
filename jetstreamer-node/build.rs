use std::{env, fs, path::PathBuf, process::Command};

use sha2::{Digest, Sha256};

const SOURCE_PATHS: &[&str] = &[
    "Cargo.toml",
    "Cargo.lock",
    "jetstreamer-firehose",
    "jetstreamer-horizon",
    "jetstreamer-node",
    "historical-runtime",
    "vendor/solana-runtime-3.1.12",
    "vendor/solana-svm",
    "vendor/solana-program-runtime",
];

fn command_output(mut command: Command, what: &str) -> String {
    let output = command
        .output()
        .unwrap_or_else(|err| panic!("failed to run {what}: {err}"));
    assert!(
        output.status.success(),
        "{what} exited unsuccessfully: {}",
        output.status
    );
    String::from_utf8(output.stdout)
        .unwrap_or_else(|err| panic!("{what} returned non-UTF-8 output: {err}"))
        .trim()
        .to_owned()
}

fn try_command_output(mut command: Command) -> Option<String> {
    let output = command.output().ok()?;
    if !output.status.success() {
        return None;
    }
    Some(String::from_utf8(output.stdout).ok()?.trim().to_owned())
}

fn try_command_bytes(mut command: Command) -> Option<Vec<u8>> {
    let output = command.output().ok()?;
    output.status.success().then_some(output.stdout)
}

fn hex_prefix(bytes: &[u8], take: usize) -> String {
    bytes
        .iter()
        .take(take)
        .map(|byte| format!("{byte:02x}"))
        .collect()
}

fn main() {
    const EPOCH227: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_CHECKPOINT_98095759";
    const EPOCH227_ADJACENT: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_ADJACENT_98155903";
    const EPOCH227_ADJACENT_NEXT: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_ADJACENT_98163407";
    const EPOCH227_RETAINED: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_RETAINED_98170549";
    const EPOCH227_RETAINED_NEXT: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_RETAINED_98178132";
    const EPOCH227_RETAINED_98186081: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_RETAINED_98186081";
    const EPOCH227_RETAINED_98233224: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_RETAINED_98233224";
    const EPOCH227_RETAINED_98241655: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_RETAINED_98241655";
    const EPOCH227_RETAINED_98249569: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_RETAINED_98249569";
    const EPOCH227_RETAINED_98257605: &str = "CARGO_FEATURE_EPOCH227_V1_6_25_RETAINED_98257605";
    const EPOCH227_WINDOWS: [&str; 9] = [
        EPOCH227_ADJACENT,
        EPOCH227_ADJACENT_NEXT,
        EPOCH227_RETAINED,
        EPOCH227_RETAINED_NEXT,
        EPOCH227_RETAINED_98186081,
        EPOCH227_RETAINED_98233224,
        EPOCH227_RETAINED_98241655,
        EPOCH227_RETAINED_98249569,
        EPOCH227_RETAINED_98257605,
    ];
    assert!(
        EPOCH227_WINDOWS
            .iter()
            .filter(|feature| env::var_os(feature).is_some())
            .count()
            <= 1,
        "select only one adjacent or retained epoch 227 checkpoint"
    );
    const EPOCH229: &str = "CARGO_FEATURE_EPOCH229_CHECKPOINT_CONTINUATION_DIAGNOSTIC";
    const EPOCH231: &str = "CARGO_FEATURE_EPOCH231_CHECKPOINT_CONTINUATION_DIAGNOSTIC";
    const EPOCH231_HOURLY: &str = "CARGO_FEATURE_EPOCH231_HOURLY_CHECKPOINT_DIAGNOSTIC";
    const EPOCH231_HOURLY_EXTENSION: &str = "CARGO_FEATURE_EPOCH231_HOURLY_EXTENSION_DIAGNOSTIC";
    const EPOCH231_HOURLY_RETRY: &str = "CARGO_FEATURE_EPOCH231_HOURLY_EXTENSION_RETRY";
    const EPOCH231_HOURLY_FOLLOWING: &str = "CARGO_FEATURE_EPOCH231_HOURLY_FOLLOWING_DIAGNOSTIC";
    const EPOCH231_HOURLY_99834333: &str = "CARGO_FEATURE_EPOCH231_HOURLY_99834333_DIAGNOSTIC";
    const EPOCH231_HOURLY_99841973: &str = "CARGO_FEATURE_EPOCH231_HOURLY_99841973_DIAGNOSTIC";
    const EPOCH231_ADJACENT: &str = "CARGO_FEATURE_EPOCH231_ADJACENT_99849803_DIAGNOSTIC";
    const EPOCH231_ADJACENT_FOLLOWING: &str = "CARGO_FEATURE_EPOCH231_ADJACENT_99857650_DIAGNOSTIC";
    const EPOCH231_ADJACENT_99865367: &str = "CARGO_FEATURE_EPOCH231_ADJACENT_99865367_DIAGNOSTIC";
    const EPOCH231_ADJACENT_99873490: &str = "CARGO_FEATURE_EPOCH231_ADJACENT_99873490_DIAGNOSTIC";
    const EPOCH231_ADJACENT_99881173: &str = "CARGO_FEATURE_EPOCH231_ADJACENT_99881173_DIAGNOSTIC";
    const EPOCH231_RETAINED_99888826: &str = "CARGO_FEATURE_EPOCH231_RETAINED_99888826_DIAGNOSTIC";
    const EPOCH231_RETAINED_99896114: &str = "CARGO_FEATURE_EPOCH231_RETAINED_99896114_DIAGNOSTIC";
    const EPOCH231_RETAINED_99904088: &str = "CARGO_FEATURE_EPOCH231_RETAINED_99904088_DIAGNOSTIC";
    const EPOCH231_RETAINED_99919374: &str = "CARGO_FEATURE_EPOCH231_RETAINED_99919374_DIAGNOSTIC";
    const EPOCH231_RETAINED_99934488: &str = "CARGO_FEATURE_EPOCH231_RETAINED_99934488_DIAGNOSTIC";
    const EPOCH231_RETAINED_99941839: &str = "CARGO_FEATURE_EPOCH231_RETAINED_99941839_DIAGNOSTIC";
    const EPOCH231_RETAINED_99950049: &str = "CARGO_FEATURE_EPOCH231_RETAINED_99950049_DIAGNOSTIC";
    assert!(
        [
            EPOCH231_RETAINED_99888826,
            EPOCH231_RETAINED_99896114,
            EPOCH231_RETAINED_99904088,
            EPOCH231_RETAINED_99919374,
            EPOCH231_RETAINED_99934488,
            EPOCH231_RETAINED_99941839,
            EPOCH231_RETAINED_99950049,
        ]
        .into_iter()
        .filter(|key| env::var_os(key).is_some())
        .count() <= 1,
        "select only one retained epoch 231 checkpoint"
    );
    const EPOCH229_HOURLY: &str = "CARGO_FEATURE_EPOCH229_HOURLY_TRANSACTION_DEMOTION_QUALIFICATION";
    const EPOCH229_HOURLY_98979572: &str =
        "CARGO_FEATURE_EPOCH229_HOURLY_WINDOW_98986209_BANK98979572_QUALIFICATION";
    const EPOCH230_VOTE_BOUNDARY: &str =
        "CARGO_FEATURE_EPOCH230_VOTE_BOUNDARY_DEMOTION_QUALIFICATION";
    const EPOCH230_HOURLY: &str = "CARGO_FEATURE_EPOCH230_HOURLY_TRANSACTION_DEMOTION_QUALIFICATION";
    const EPOCH230_HOURLY_99641735: &str = "CARGO_FEATURE_EPOCH230_HOURLY_99641735_QUALIFICATION";
    for (feature, scope) in [
        (
            "CARGO_FEATURE_EPOCH141_HOURLY_ORIGINAL_QUALIFICATION",
            "epoch 141 hourly original entries",
        ),
        (EPOCH229, "epoch 229 continuation"),
        (EPOCH229_HOURLY, "epoch 229 hourly transaction demotion"),
        (EPOCH231, "epoch 231–232 continuation"),
        (EPOCH230_VOTE_BOUNDARY, "epoch 230 vote boundary"),
        (EPOCH230_HOURLY, "epoch 230 hourly transaction demotion"),
        (EPOCH227, "epoch 227 hourly checkpoint"),
    ] {
        if env::var_os(feature).is_some() {
            if feature == EPOCH231 && env::var_os(EPOCH231_ADJACENT).is_some() {
                assert!(
                    env::vars_os().all(|(key, _)| {
                        let key = key.to_string_lossy();
                        !key.starts_with("CARGO_FEATURE_")
                            || [
                                EPOCH231,
                                EPOCH231_HOURLY,
                                EPOCH231_ADJACENT,
                                EPOCH231_ADJACENT_FOLLOWING,
                                EPOCH231_ADJACENT_99865367,
                                EPOCH231_ADJACENT_99873490,
                                EPOCH231_ADJACENT_99881173,
                                EPOCH231_RETAINED_99888826,
                                EPOCH231_RETAINED_99896114,
                                EPOCH231_RETAINED_99904088,
                                EPOCH231_RETAINED_99919374,
                                EPOCH231_RETAINED_99934488,
                                EPOCH231_RETAINED_99941839,
                                EPOCH231_RETAINED_99950049,
                                "CARGO_FEATURE_DEFAULT",
                            ]
                            .contains(&key.as_ref())
                    }),
                    "epoch 231 adjacent continuation requires an exclusive build"
                );
                continue;
            }
            assert!(
                env::vars_os().all(|(key, _)| {
                    let key = key.to_string_lossy();
                    !key.starts_with("CARGO_FEATURE_")
                        || key == feature
                        || key == "CARGO_FEATURE_DEFAULT"
                        || (feature == EPOCH229_HOURLY && (key == EPOCH229_HOURLY_98979572
                            || key == "CARGO_FEATURE_EPOCH229_HOURLY_WINDOW_98986209_BANK98981869_QUALIFICATION"
                            || key == "CARGO_FEATURE_EPOCH229_HOURLY_WINDOW_98986209_BANK98984299_QUALIFICATION"
                            || key == "CARGO_FEATURE_EPOCH229_HOURLY_WINDOW_98986209_BANK98985338_QUALIFICATION"
                            || key == "CARGO_FEATURE_EPOCH229_HOURLY_WINDOW_98994104_RETAINED_QUALIFICATION"
                            || key == "CARGO_FEATURE_EPOCH229_HOURLY_WINDOW_98994104_BANK98989414_QUALIFICATION"))
                        || (feature == EPOCH230_HOURLY && key == EPOCH230_HOURLY_99641735)
                        || (feature == EPOCH227 && EPOCH227_WINDOWS.contains(&key.as_ref()))
                        || (feature == EPOCH231 && key == EPOCH231_HOURLY)
                        || (feature == EPOCH231
                            && key == EPOCH231_HOURLY_EXTENSION
                            && env::var_os(EPOCH231_HOURLY).is_some())
                        || (feature == EPOCH231
                            && key == EPOCH231_HOURLY_RETRY
                            && env::var_os(EPOCH231_HOURLY).is_some()
                            && env::var_os(EPOCH231_HOURLY_EXTENSION).is_some())
                        || (feature == EPOCH231
                            && key == EPOCH231_HOURLY_FOLLOWING
                            && env::var_os(EPOCH231_HOURLY).is_some()
                            && env::var_os(EPOCH231_HOURLY_EXTENSION).is_some()
                            && env::var_os(EPOCH231_HOURLY_RETRY).is_some())
                        || (feature == EPOCH231
                            && key == EPOCH231_HOURLY_99834333
                            && env::var_os(EPOCH231_HOURLY).is_some()
                            && env::var_os(EPOCH231_HOURLY_EXTENSION).is_some()
                            && env::var_os(EPOCH231_HOURLY_RETRY).is_some()
                            && env::var_os(EPOCH231_HOURLY_FOLLOWING).is_some())
                        || (feature == EPOCH231
                            && key == EPOCH231_HOURLY_99841973
                            && env::var_os(EPOCH231_HOURLY_99834333).is_some()
                            && env::var_os(EPOCH231_HOURLY_FOLLOWING).is_some()
                            && env::var_os(EPOCH231_HOURLY_RETRY).is_some()
                            && env::var_os(EPOCH231_HOURLY_EXTENSION).is_some()
                            && env::var_os(EPOCH231_HOURLY).is_some())
                }),
                "{scope} requires an exclusive build"
            );
        }
    }
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH229_98979572_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH229_98981869_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH229_98984299_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH229_98985338_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH229_98989414_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH229_98994104_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH230_99605380_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH230_99635808_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99849803_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99857650_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99865367_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99873490_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99881173_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99896114_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99904088_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99904088_SOURCE_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99919374_WORKER_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99919374_SOURCE_SHA256");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_EPOCH231_99934488_WORKER_SHA256");
    for (feature, key) in [
        (EPOCH231_RETAINED_99941839, "JETSTREAMER_EPOCH231_99941839_WORKER_SHA256"),
        (EPOCH231_RETAINED_99941839, "JETSTREAMER_EPOCH231_99941839_SOURCE_SHA256"),
        (EPOCH231_RETAINED_99950049, "JETSTREAMER_EPOCH231_99950049_WORKER_SHA256"),
        (EPOCH231_RETAINED_99950049, "JETSTREAMER_EPOCH231_99950049_SOURCE_SHA256"),
    ] {
        println!("cargo:rerun-if-env-changed={key}");
        if env::var_os(feature).is_some() {
            let digest = env::var(key).unwrap_or_default();
            assert!(
                digest.len() == 64
                    && digest.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                    && digest != "0".repeat(64),
                "retained epoch 231 successor requires nonzero {key}"
            );
        }
    }

    let standalone_entries = env::var_os("CARGO_FEATURE_EPOCH140_SUFFIX_RECORDING").is_some()
        || env::var_os("CARGO_FEATURE_EPOCH141_HOURLY_ORIGINAL_QUALIFICATION").is_some();
    println!("cargo:rustc-check-cfg=cfg(standalone_original_entries)");
    if standalone_entries {
        println!("cargo:rustc-cfg=standalone_original_entries");
    }
    println!("cargo:rustc-check-cfg=cfg(original_entry_replay)");
    println!("cargo:rustc-check-cfg=cfg(called_program_demotion_replay)");
    if env::var_os("CARGO_FEATURE_EPOCH229_CALLED_PROGRAM_DEMOTION_QUALIFICATION").is_some()
        || env::var_os("CARGO_FEATURE_EPOCH230_CALLED_PROGRAM_DEMOTION_QUALIFICATION").is_some()
        || env::var_os("CARGO_FEATURE_EPOCH231_CALLED_PROGRAM_DEMOTION_QUALIFICATION").is_some()
        || env::var_os(EPOCH229_HOURLY).is_some()
        || env::var_os(EPOCH230_VOTE_BOUNDARY).is_some()
        || env::var_os(EPOCH230_HOURLY).is_some()
    {
        println!("cargo:rustc-cfg=called_program_demotion_replay");
    }
    if standalone_entries
        || env::var_os("CARGO_FEATURE_EPOCH141_ORIGINAL_ENTRY_QUALIFICATION").is_some()
    {
        println!("cargo:rustc-cfg=original_entry_replay");
    }
    let mut source_paths = SOURCE_PATHS.to_vec();
    if standalone_entries {
        source_paths.extend([
            "jetstreamer-utils/src/horizon_legacy_bundle.rs",
            "jetstreamer-utils/src/horizon_legacy_entry.rs",
            "jetstreamer-utils/src/horizon_legacy_poh.rs",
            "jetstreamer-utils/src/horizon_legacy_shred.rs",
            "jetstreamer-utils/src/horizon_legacy_source.rs",
        ]);
    }
    let rustc = env::var_os("RUSTC").expect("Cargo did not provide RUSTC");
    let mut rustc_command = Command::new(rustc);
    rustc_command.arg("--version").arg("--verbose");
    let rustc_version = command_output(rustc_command, "rustc --version --verbose")
        .lines()
        .filter(|line| {
            line.starts_with("rustc ")
                || line.starts_with("commit-hash:")
                || line.starts_with("host:")
        })
        .collect::<Vec<_>>()
        .join("; ");
    println!("cargo:rustc-env=JETSTREAMER_BUILD_RUSTC={rustc_version}");
    println!(
        "cargo:rustc-env=JETSTREAMER_BUILD_TARGET={}",
        env::var("TARGET").expect("Cargo did not provide TARGET")
    );

    let manifest_dir = PathBuf::from(env::var_os("CARGO_MANIFEST_DIR").unwrap());
    let repository = manifest_dir.parent().unwrap_or(&manifest_dir);
    let mut revision_command = Command::new("git");
    revision_command
        .arg("rev-parse")
        .arg("HEAD")
        .current_dir(repository);
    let revision = try_command_output(revision_command)
        .filter(|revision| !revision.is_empty())
        .unwrap_or_else(|| format!("package-{}", env!("CARGO_PKG_VERSION")));

    let mut diff_command = Command::new("git");
    diff_command
        .arg("diff")
        .arg("--binary")
        .arg("HEAD")
        .arg("--")
        .args(&source_paths)
        .current_dir(repository);
    let tracked_diff = try_command_bytes(diff_command).unwrap_or_default();

    let mut untracked_command = Command::new("git");
    untracked_command
        .arg("ls-files")
        .arg("--others")
        .arg("--exclude-standard")
        .arg("-z")
        .arg("--")
        .args(&source_paths)
        .current_dir(repository);
    let untracked = try_command_bytes(untracked_command).unwrap_or_default();
    let mut untracked_paths = untracked
        .split(|byte| *byte == 0)
        .filter(|path| !path.is_empty())
        .map(|path| String::from_utf8(path.to_vec()).expect("source path is not UTF-8"))
        .collect::<Vec<_>>();
    untracked_paths.sort_unstable();

    let dirty = !tracked_diff.is_empty() || !untracked_paths.is_empty();
    let dirty_suffix = if dirty {
        let mut hash = Sha256::new();
        hash.update(b"tracked-diff\0");
        hash.update(&tracked_diff);
        for relative in untracked_paths {
            hash.update(b"untracked\0");
            hash.update(relative.as_bytes());
            hash.update(b"\0");
            let contents = fs::read(repository.join(&relative))
                .unwrap_or_else(|err| panic!("failed to read untracked source {relative}: {err}"));
            hash.update(contents);
        }
        format!("-dirty-{}", hex_prefix(&hash.finalize(), 12))
    } else {
        String::new()
    };
    println!("cargo:rustc-env=JETSTREAMER_BUILD_REVISION={revision}{dirty_suffix}",);

    println!("cargo:rustc-check-cfg=cfg(rooted_snapshot)");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_ROOTED_SNAPSHOT");
    println!("cargo:rerun-if-changed=snapshot-compat");
    if let Some(mode) = env::var_os("JETSTREAMER_ROOTED_SNAPSHOT") {
        assert_eq!(mode, "1", "unexpected snapshot compatibility build mode");
        println!("cargo:rustc-cfg=rooted_snapshot");
    }
    println!("cargo:rustc-check-cfg=cfg(rooted_sbpf)");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_ROOTED_SBPF");
    if let Some(mode) = env::var_os("JETSTREAMER_ROOTED_SBPF") {
        assert_eq!(mode, "1", "unexpected sBPF compatibility build mode");
        assert!(env::var_os("JETSTREAMER_ROOTED_SNAPSHOT").is_some());
        assert!(
            env::vars_os().all(|(name, _)| {
                let name = name.to_string_lossy();
                !name.starts_with("CARGO_FEATURE_") || name == "CARGO_FEATURE_DEFAULT"
            }),
            "the E1000 VM requires an isolated build"
        );
        println!("cargo:rustc-cfg=rooted_sbpf");
    }
    println!("cargo:rustc-check-cfg=cfg(rooted_vote)");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_ROOTED_VOTE");
    if let Some(mode) = env::var_os("JETSTREAMER_ROOTED_VOTE") {
        assert_eq!(mode, "1", "unexpected vote compatibility build mode");
        assert!(env::var_os("JETSTREAMER_ROOTED_SBPF").is_some());
        println!("cargo:rustc-cfg=rooted_vote");
    }
    println!("cargo:rustc-check-cfg=cfg(rooted_proof)");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_ROOTED_PROOF");
    if let Some(mode) = env::var_os("JETSTREAMER_ROOTED_PROOF") {
        assert_eq!(mode, "1", "unexpected proof compatibility build mode");
        assert!(env::var_os("JETSTREAMER_ROOTED_VOTE").is_some());
        println!("cargo:rustc-cfg=rooted_proof");
    }
    println!("cargo:rustc-check-cfg=cfg(rooted_successor)");
    println!("cargo:rustc-check-cfg=cfg(rooted_e1003)");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_ROOTED_E1003");
    if let Some(mode) = env::var_os("JETSTREAMER_ROOTED_E1003") {
        assert_eq!(mode, "1", "unexpected E1003 compatibility build mode");
        assert!(env::var_os("JETSTREAMER_ROOTED_PROOF").is_some());
        assert!(
            env::var_os("JETSTREAMER_ROOTED_E1001").is_none()
                && env::var_os("JETSTREAMER_ROOTED_E1002").is_none(),
            "select only one historical producer"
        );
        println!("cargo:rustc-cfg=rooted_e1003");
        println!("cargo:rustc-cfg=rooted_successor");
    }
    println!("cargo:rustc-check-cfg=cfg(rooted_e1002)");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_ROOTED_E1002");
    if let Some(mode) = env::var_os("JETSTREAMER_ROOTED_E1002") {
        assert_eq!(mode, "1", "unexpected E1002 compatibility build mode");
        assert!(env::var_os("JETSTREAMER_ROOTED_PROOF").is_some());
        assert!(
            env::var_os("JETSTREAMER_ROOTED_E1001").is_none(),
            "select only one historical producer"
        );
        println!("cargo:rustc-cfg=rooted_e1002");
        println!("cargo:rustc-cfg=rooted_successor");
    }
    println!("cargo:rustc-check-cfg=cfg(rooted_e1001)");
    println!("cargo:rerun-if-env-changed=JETSTREAMER_ROOTED_E1001");
    if let Some(mode) = env::var_os("JETSTREAMER_ROOTED_E1001") {
        assert_eq!(mode, "1", "unexpected E1001 compatibility build mode");
        assert!(env::var_os("JETSTREAMER_ROOTED_PROOF").is_some());
        println!("cargo:rustc-cfg=rooted_e1001");
        println!("cargo:rustc-cfg=rooted_successor");
    }
    println!("cargo:rerun-if-env-changed=RUSTC");
    println!("cargo:rerun-if-changed=src");
    println!("cargo:rerun-if-changed=../Cargo.lock");
    println!("cargo:rerun-if-changed=../vendor/solana-runtime-3.1.12");
    println!("cargo:rerun-if-changed=../historical-runtime");
    println!("cargo:rerun-if-changed=../.git/HEAD");
    println!("cargo:rerun-if-changed=../.git/index");
}
