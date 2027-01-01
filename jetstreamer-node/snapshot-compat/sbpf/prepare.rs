//! Isolated E1000 build inputs. Run at the repository root. Does not fetch
//! dependencies, install binaries or modify the shared Cargo tree.
use std::{
    env, fs,
    io::Write,
    os::unix::fs::{DirBuilderExt, MetadataExt},
    path::{Path, PathBuf},
    process::{Command, Stdio},
};
#[path = "../proof/prepare.rs"]
mod proof;
#[path = "../vote/prepare.rs"]
mod vote;
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

const VENDOR: [(&str, &str, &str); 3] = [
    (
        "solana-runtime",
        "solana-runtime-3.1.12",
        "73d43b9fbab0d737d780ce7d7d8dec6688f5084c",
    ),
    (
        "solana-svm",
        "solana-svm",
        "bcea46fdc5ca3721587ba0268372eb90d9545d90",
    ),
    (
        "solana-program-runtime",
        "solana-program-runtime",
        "6b4b0a858e480b9a917f4d1ab6dfd245edfb7980",
    ),
];
const CRATES: [(&str, &str); 6] = [
    (
        "agave-feature-set",
        "6200f3b8cfbe5992fde00d443f60e62a79d2d8f6a658af1ffb7c4f0baa3c7028",
    ),
    (
        "agave-syscalls",
        "5212f0b24fc37d4c844ae25b563d0cf5587d092912820c40f88d4b9b301148f8",
    ),
    (
        "solana-bpf-loader-program",
        "044a6c5327755992853454ea5ec495edd987dab53a6f9029e695bf0d43ab55dc",
    ),
    (
        "solana-loader-v4-program",
        "1e88b98ba6b408fe6fcf180784fc378d07ae63100c7dd413ff97474b6de30c5d",
    ),
    (
        "solana-transaction-context",
        "077ee5d6af12af9747cb14255a92ab79e830c5dabf9baaa8f4196299f476dfa0",
    ),
    (
        "solana-sbpf",
        "b15b079e08471a9dbfe1e48b2c7439c85aa2a055cbd54eddd8bd257b0a7dbb29",
    ),
];
const VM: &str = "733b3657a0fab205102b799dbe17f85d3972cf984232c1b0b108fa6ba438e382";
const BASE: &str = "3ea6eaa2020b2f1962a77ca77eb10f96772f66e5a15923fbda095eb75d9516b0";
const LOCK: &str = "196cb0a8512b09952903b978f362be486d3f68af4dc3a187fe1ac283c50428ad";

fn run(c: &mut Command, input: &[u8]) -> Result<Vec<u8>> {
    let mut child = c.stdin(Stdio::piped()).stdout(Stdio::piped()).spawn()?;
    let written = child.stdin.take().unwrap().write_all(input);
    let output = child.wait_with_output()?;
    written?;
    if !output.status.success() {
        return Err(format!("failed {}", c.get_program().to_string_lossy()).into());
    }
    Ok(output.stdout)
}
fn check(bytes: &[u8], expected: &str) -> Result<()> {
    let hash = run(&mut Command::new("/usr/bin/sha256sum"), bytes)?;
    if hash != format!("{expected}  -\n").as_bytes() {
        return Err("unexpected build input digest".into());
    }
    Ok(())
}

fn lockfile(mut text: String) -> Result<String> {
    check(text.as_bytes(), BASE)?;
    for (name, hash) in CRATES {
        let vm = name == "solana-sbpf";
        let previous = if vm { "0.13.1" } else { "3.1.12" };
        let version = if vm { "0.14.4" } else { previous };
        let before = format!(
            "name = \"{name}\"\nversion = \"{previous}\"\nsource = \"registry+https://github.com/rust-lang/crates.io-index\"\nchecksum = \"{hash}\"\n"
        );
        text = text.replace(
            &before,
            &format!("name = \"{name}\"\nversion = \"{version}\"\n"),
        );
    }
    check(text.as_bytes(), LOCK)?;
    Ok(text)
}

fn edit(p: PathBuf, old: &str, new: &str, count: usize) -> Result<()> {
    let text = fs::read_to_string(&p)?;
    if text.matches(old).count() != count {
        return Err(format!("unexpected edit count for {old}").into());
    }
    fs::write(p, text.replace(old, new))?;
    Ok(())
}

fn adapt(dir: &Path) -> Result<()> {
    for name in [
        "solana-program-runtime",
        "solana-svm",
        "agave-syscalls",
        "solana-bpf-loader-program",
        "solana-loader-v4-program",
        "solana-transaction-context",
    ] {
        edit(
            dir.join(name).join("Cargo.toml"),
            "version = \"=0.13.1\"",
            "version = \"=0.14.4\"",
            1,
        )?;
    }
    let features = dir.join("agave-feature-set/src/lib.rs");
    edit(
        features.clone(),
        "BUwGLeF3Lxyfv1J1wY8biFHBB2hrk2QhbNftQf3VV3cC",
        "5cC3foj77CWun58pC51ebHFUWavHWKarWyR5UUik7dnC",
        1,
    )?;
    edit(
        features,
        "SIMD-0178, SIMD-0179 and SIMD-0189",
        "SIMD-0178, SIMD-0189 and SIMD-0377",
        1,
    )?;
    for (path, ty, count) in [
        ("solana-program-runtime/src/cpi.rs", "MemoryMapping<'_>", 9),
        ("agave-syscalls/src/cpi.rs", "MemoryMapping<'_>", 2),
        (
            "solana-bpf-loader-program/src/lib.rs",
            "MemoryMapping<'a>",
            1,
        ),
    ] {
        edit(dir.join(path), ty, "MemoryMapping", count)?;
    }
    edit(
        dir.join("solana-bpf-loader-program/src/lib.rs"),
        "!sbpf_version.dynamic_stack_frames()",
        "sbpf_version.stack_frame_gaps()",
        1,
    )?;
    let syscalls = dir.join("agave-syscalls/src/lib.rs");
    for (mapping, zero) in [
        (
            "!feature_set.stricter_abi_and_runtime_constraints",
            "feature_set.enable_sbpf_v3_deployment_and_execution",
        ),
        ("true", "true"),
    ] {
        let line = format!("aligned_memory_mapping: {mapping},");
        edit(
            syscalls.clone(),
            &line,
            &format!("{line}\n        allow_memory_region_zero: {zero},"),
            1,
        )?;
    }
    // The crates.io dependency was lint-capped. Preserve its original BN254
    // calls when built as a path dependency with the upstream -Dwarnings.
    edit(
        syscalls,
        "#![cfg_attr(",
        "#![allow(deprecated)]\n#![cfg_attr(",
        1,
    )?;
    let runtime = dir.join("solana-runtime");
    run(
        Command::new("/usr/bin/git")
            .current_dir(&runtime)
            .args(["apply", "-"]),
        include_bytes!("../runtime.patch"),
    )?;
    let rooted = runtime.join("src/serde_snapshot/rooted.rs");
    fs::write(&rooted, include_bytes!("../rooted.rs"))?;
    run(
        Command::new("/usr/bin/sha256sum")
            .current_dir(&runtime)
            .arg("--check"),
        include_bytes!("../runtime.sha256"),
    )?;
    fs::OpenOptions::new()
        .append(true)
        .open(rooted)?
        .write_all(include_bytes!("active.rs"))?;
    Ok(())
}

fn main() -> Result<()> {
    let args = env::args().skip(1).collect::<Vec<_>>();
    let [out, cache, vm, rest @ ..] = args.as_slice() else {
        return Err(
            "usage: prepare NEW_ABSOLUTE_DIRECTORY REGISTRY_CACHE SOLANA_SBPF_0_14_4_CRATE [--vote SOLANA_BLS_SIGNATURES_3_3_0_CRATE [--proof SDK_DIRECTORY [--e1002|--e1003|--e1004|--e1005|--e1006|--e1007|--e1008|--e1009]]]".into(),
        );
    };
    // Each successor requires the E1002 loader on the pinned proof overlay.
    let successor = match rest.last().map(String::as_str) {
        Some("--e1002") => Some(1002),
        Some("--e1003") => Some(1003),
        Some("--e1004") => Some(1004),
        Some("--e1005") => Some(1005),
        Some("--e1006") => Some(1006),
        Some("--e1007") => Some(1007),
        Some("--e1008") => Some(1008),
        Some("--e1009") => Some(1009),
        _ => None,
    };
    let rest = if successor.is_some() {
        if rest.len() != 5 {
            return Err("select one successor after both --vote and --proof".into());
        }
        &rest[..4]
    } else {
        rest
    };
    let (bls, proof) = match rest {
        [] => (None, None),
        [flag, path] if flag == "--vote" => (Some(Path::new(path)), None),
        [v, path, p, sdk] if v == "--vote" && p == "--proof" => {
            (Some(Path::new(path)), Some(Path::new(sdk)))
        }
        _ => return Err("expected --vote BLS_CRATE before optional --proof SDK_DIRECTORY".into()),
    };
    let dir = Path::new(out);
    let parent = dir.parent().ok_or("missing parent")?;
    if !dir.is_absolute()
        || !out
            .bytes()
            .all(|c| c.is_ascii_alphanumeric() || b"_/.-".contains(&c))
        || parent.canonicalize()?.as_os_str() != parent.as_os_str()
        || parent.metadata()?.mode() & 0o077 != 0
        || dir.starts_with(env::current_dir()?)
    {
        return Err("need a private canonical parent outside the checkout".into());
    }
    let lock = lockfile(fs::read_to_string("Cargo.lock")?)?;
    fs::DirBuilder::new().mode(0o700).create(dir)?;
    let mut config = format!(
        "[resolver]\nlockfile-path = \"{out}/Cargo.lock\"\n[env]\nJETSTREAMER_ROOTED_SNAPSHOT = \"1\"\nJETSTREAMER_ROOTED_SBPF = \"1\"\n[patch.crates-io]\n"
    );
    for (name, source, expected) in VENDOR {
        let tree = format!("HEAD:vendor/{source}");
        if run(Command::new("/usr/bin/git").args(["rev-parse", &tree]), &[])?
            != format!("{expected}\n").as_bytes()
        {
            return Err("unexpected vendor revision".into());
        }
        let tar = run(
            Command::new("/usr/bin/git").args(["archive", expected]),
            &[],
        )?;
        let path = dir.join(name);
        fs::create_dir(&path)?;
        run(
            Command::new("/usr/bin/tar")
                .current_dir(path)
                .args(["-xf", "-"]),
            &tar,
        )?;
        config += &format!("{name} = {{ path = \"{out}/{name}\" }}\n");
    }
    for (name, original) in CRATES {
        let (file, hash) = if name == "solana-sbpf" {
            (PathBuf::from(vm), VM)
        } else {
            (
                Path::new(cache).join(format!("{name}-3.1.12.crate")),
                original,
            )
        };
        let bytes = fs::read(file)?;
        check(&bytes, hash)?;
        let path = dir.join(name);
        fs::create_dir(&path)?;
        run(
            Command::new("/usr/bin/tar").current_dir(path).args([
                "--strip-components=1",
                "-xzf",
                "-",
            ]),
            &bytes,
        )?;
        config += &format!("{name} = {{ path = \"{out}/{name}\" }}\n");
    }
    adapt(dir)?;
    fs::write(dir.join("Cargo.lock"), lock)?;
    if let Some(bls) = bls {
        vote::extend(dir, Path::new(cache), bls, &mut config)?;
    }
    if let Some(sdk) = proof {
        proof::extend(dir, Path::new(cache), sdk, &mut config)?;
    }
    if let Some(epoch) = successor {
        run(
            Command::new("/usr/bin/git").current_dir(dir).args([
                "apply",
                "--whitespace=error",
                "-",
            ]),
            include_bytes!("../extend/loader.patch"),
        )?;
        if epoch >= 1003 {
            run(
                Command::new("/usr/bin/git").current_dir(dir).args([
                    "apply",
                    "--whitespace=error",
                    "-",
                ]),
                include_bytes!("../commission/commission.patch"),
            )?;
        }
        if epoch >= 1005 {
            // SIMD-0337 already has a registry entry. Use its mainnet key so
            // Bank processes the pending account when it opens the epoch.
            let registry = dir.join("agave-feature-set/src/lib.rs");
            edit(
                registry.clone(),
                "shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU",
                "disCA4efguFL6Wqa4pGdG7jpjC7C5uiKzKnhEBqchBe",
                1,
            )?;
            check(
                &fs::read(registry)?,
                "ca8b0386790f37174629856dda63d05183e66ce7861d278ac4431dd1a48901ed",
            )?;
        }
        if epoch >= 1006 {
            for patch in [
                include_bytes!("../admission/registry.patch").as_slice(),
                include_bytes!("../admission/runtime.patch").as_slice(),
            ] {
                run(
                    Command::new("/usr/bin/git").current_dir(dir).args([
                        "apply",
                        "--whitespace=error",
                        "-",
                    ]),
                    patch,
                )?;
            }
            check(
                &fs::read(dir.join("agave-feature-set/src/lib.rs"))?,
                "f90aad9b0d8ec057a8a5413114a87c7a2437729cb115280ffcace383fce4be82",
            )?;
        }
        if epoch >= 1008 {
            run(
                Command::new("/usr/bin/git").current_dir(dir).args([
                    "apply",
                    "--whitespace=error",
                    "-",
                ]),
                include_bytes!("../ltds/runtime.patch"),
            )?;
            for (file, hash) in [
                (
                    "agave-feature-set/src/lib.rs",
                    "45281bea712a0dedf94ef3a5c97fde178d5b49bfc666078c2ab9ae9b95a47181",
                ),
                (
                    "solana-runtime/src/account_saver.rs",
                    "03ce42581540d6675ca69f5495e445391f8aeb00d001e039e79858d150ca5c8e",
                ),
                (
                    "solana-runtime/src/bank/tests.rs",
                    "6b297de00ff37dcdf391a75168704a399dcea188ba1fda548fa3e5e340a440a1",
                ),
                (
                    "solana-svm/src/account_loader.rs",
                    "bdf8eebe34f717e71cb3ee2439bf838c3614b3634973496b0d054143eed5aefd",
                ),
                (
                    "solana-svm/src/transaction_processing_result.rs",
                    "ffb41a57ee9c40aab96d82eb09757f3f78afc8aae7183aa896a5be6e0e4e16a2",
                ),
                (
                    "solana-svm-feature-set/src/lib.rs",
                    "3b487eab7a0f8180fd1118631cd50c6fd3cf7f190f2b201fec508480b41d8557",
                ),
            ] {
                check(&fs::read(dir.join(file))?, hash)?;
            }
        }
        let selector = format!("JETSTREAMER_ROOTED_E{epoch} = \"1\"\n");
        let env = config
            .find("[env]\n")
            .ok_or("missing overlay environment")?;
        config.insert_str(env + "[env]\n".len(), &selector);
    }
    // Publish the configuration last. Never reuse an incomplete build directory.
    fs::write(dir.join("overlay.toml"), config)?;
    Ok(())
}
