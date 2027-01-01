//! Recreate the node's V1 fields from trusted inputs. Only the wire format
//! comes from Horizon. No node code, archive, or producer receipt is an input.
use jetstreamer_horizon::archive::{
    ArchiveProvenance, ArchiveProvenanceV1, BootstrapStateKind, RuntimeAdmission,
    TransactionMetadataPolicy, encode_archive_provenance,
};
use serde::Deserialize;
use sha2::{Digest, Sha256};
use solana_hash::Hash;
use std::io::Read;

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

const MAINNET: &str = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d";
const SLOTS: u64 = 432_000;
const AGAVE_START: u64 = 406_080_000;
const MAX_INPUT: u64 = 8192;
const ROOTED_SLOT: u64 = 431_981_560;
const ROOTED_ACCOUNTS_HASH: &str = "CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Approval {
    schema: String,
    epoch: u64,
    node_version: String,
    build_revision: String,
    build_rustc: String,
    build_target: String,
    genesis_hash: String,
    origin: Origin,
}

#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "kebab-case", deny_unknown_fields)]
enum Origin {
    Car {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedSbpf {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedSbpfVote {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedSbpfVoteProof {
        slot: u64,
        snapshot_hash: String,
    },
    CarRooted {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1001 {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1002 {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1003 {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1004 {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1005 {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1006 {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1007 {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1008 {
        slot: u64,
        snapshot_hash: String,
    },
    CarRootedE1009 {
        slot: u64,
        snapshot_hash: String,
    },
    // Same labeled binary as E1000, ordinary loader on a later Bank.
    CarRootedBuild {
        slot: u64,
        snapshot_hash: String,
    },
    LiveSnapshot {
        first_epoch: u64,
        slot: u64,
        snapshot_hash: String,
    },
    LiveCarried {
        first_epoch: u64,
        parent_slot: u64,
        parent_snapshot_hash: String,
    },
}

fn hex(s: &str, len: usize) -> bool {
    s.len() == len
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && s.bytes().any(|b| b != b'0')
}

// jetstreamer-node/build.rs binds the actual build, which may differ from
// this checkout, the tool's compiler and even the compiler's host triple.
fn check_build(a: &Approval) -> Result<()> {
    let token = |s: &str| {
        !s.is_empty()
            && s.bytes()
                .all(|b| b.is_ascii_alphanumeric() || b".-_+".contains(&b))
    };
    if !token(&a.node_version)
        || !a.node_version.starts_with(|c: char| c.is_ascii_digit())
        || !token(&a.build_target)
    {
        return Err("invalid node version or Cargo target".into());
    }
    let revision = match a.build_revision.rsplit_once("-dirty-") {
        Some((revision, suffix)) if hex(suffix, 24) => revision,
        _ => &a.build_revision,
    };
    if !(hex(revision, 40)
        || hex(revision, 64)
        || revision == format!("package-{}", a.node_version))
    {
        return Err("invalid JETSTREAMER_BUILD_REVISION".into());
    }
    let Some((compiler, commit, host)) = a
        .build_rustc
        .strip_prefix("rustc ")
        .and_then(|s| s.split_once("; commit-hash: "))
        .and_then(|(c, tail)| tail.split_once("; host: ").map(|(h, t)| (c, h, t)))
    else {
        return Err("expected exact JETSTREAMER_BUILD_RUSTC".into());
    };
    if compiler.is_empty()
        || compiler.trim() != compiler
        || compiler.contains(';')
        || compiler.chars().any(char::is_control)
        || !(hex(commit, 40) || hex(commit, 64) || commit == "unknown")
        || !token(host)
    {
        return Err("invalid JETSTREAMER_BUILD_RUSTC".into());
    }
    Ok(())
}

impl Approval {
    fn provenance(self) -> Result<ArchiveProvenance> {
        if self.schema != "tip-provenance-v1"
            || !(1_000..=1_000_000).contains(&self.epoch)
            || self.genesis_hash != MAINNET
        {
            return Err(
                "expected tip-provenance-v1, a modern tip epoch and mainnet genesis".into(),
            );
        }
        check_build(&self)?;
        let start = self.epoch * SLOTS;
        let predecessor = start - SLOTS..start;
        // An ordinary singleton always restores from N-1. The first live
        // snapshot can be older. Later live epochs carry the last produced
        // Bank, which may precede the nominal last slot when the tail skips.
        let (route, kind, slot, hash) = match self.origin {
            Origin::Car {
                slot,
                snapshot_hash,
            } if predecessor.contains(&slot) => (
                "old-faithful-to-horizon-v2",
                BootstrapStateKind::SnapshotArchive,
                slot,
                snapshot_hash,
            ),
            // Only the separately reviewed historical E1000 build uses this
            // profile. The restore handback binds an exact clean Git revision.
            Origin::CarRooted {
                slot: ROOTED_SLOT,
                snapshot_hash,
            } if self.epoch == 1000
                && snapshot_hash == ROOTED_ACCOUNTS_HASH
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1",
                    BootstrapStateKind::SnapshotArchive,
                    ROOTED_SLOT,
                    snapshot_hash,
                )
            }
            Origin::CarRootedSbpf {
                slot: ROOTED_SLOT,
                snapshot_hash,
            } if self.epoch == 1000
                && snapshot_hash == ROOTED_ACCOUNTS_HASH
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3",
                    BootstrapStateKind::SnapshotArchive,
                    ROOTED_SLOT,
                    snapshot_hash,
                )
            }
            Origin::CarRootedSbpfVote {
                slot: ROOTED_SLOT,
                snapshot_hash,
            } if self.epoch == 1000
                && snapshot_hash == ROOTED_ACCOUNTS_HASH
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1",
                    BootstrapStateKind::SnapshotArchive,
                    ROOTED_SLOT,
                    snapshot_hash,
                )
            }
            Origin::CarRootedSbpfVoteProof {
                slot: ROOTED_SLOT,
                snapshot_hash,
            } if self.epoch == 1000
                && snapshot_hash == ROOTED_ACCOUNTS_HASH
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1",
                    BootstrapStateKind::SnapshotArchive,
                    ROOTED_SLOT,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1001 {
                slot: 432_431_795,
                snapshot_hash,
            } if self.epoch == 1001
                && snapshot_hash == "4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1001",
                    BootstrapStateKind::SnapshotArchive,
                    432_431_795,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1002 {
                slot: 432_832_020,
                snapshot_hash,
            } if self.epoch == 1002
                && snapshot_hash == "8zoT6PUrvg9siJ6jqmS4nXLL4Nd5pYb9K5qLuDiwVmui"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1002",
                    BootstrapStateKind::SnapshotArchive,
                    432_832_020,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1003 {
                slot: 433_284_232,
                snapshot_hash,
            } if self.epoch == 1003
                && snapshot_hash == "N63s7D2MsJPEc3s8uPwDGBLEjRBZ1yor9yZs3jDhBYb"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1003",
                    BootstrapStateKind::SnapshotArchive,
                    433_284_232,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1004 {
                slot: 433_688_166,
                snapshot_hash,
            } if self.epoch == 1004
                && snapshot_hash == "2YatncGhiVfcAAVCit2z1svuVNwtMg3Uidv2Ghs3bxsS"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1004",
                    BootstrapStateKind::SnapshotArchive,
                    433_688_166,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1005 {
                slot: 434_139_094,
                snapshot_hash,
            } if self.epoch == 1005
                && snapshot_hash == "2wzAaD5PwdPLyF3tkyL9nuXtYzLViieuKVKhQ88qcUr8"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1005",
                    BootstrapStateKind::SnapshotArchive,
                    434_139_094,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1006 {
                slot: 434_589_727,
                snapshot_hash,
            } if self.epoch == 1006
                && snapshot_hash == "2CPgW8WVvh1ERHgaJ6QcJBVgwWGu2LbdH8RrGHCkqPov"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1006",
                    BootstrapStateKind::SnapshotArchive,
                    434_589_727,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1007 {
                slot: 434_990_666,
                snapshot_hash,
            } if self.epoch == 1007
                && snapshot_hash == "GfUXitjjD1Mm8C4s6r2b59f1etRZyTbLqKfjzEw8wjmh"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1007",
                    BootstrapStateKind::SnapshotArchive,
                    434_990_666,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1008 {
                slot: 435_441_013,
                snapshot_hash,
            } if self.epoch == 1008
                && snapshot_hash == "6Tcrey6oFxDpH16v8w9GCH9kAbqwC8erKPpPv3XzMwku"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1008",
                    BootstrapStateKind::SnapshotArchive,
                    435_441_013,
                    snapshot_hash,
                )
            }
            Origin::CarRootedE1009 {
                slot: 435_841_528,
                snapshot_hash,
            } if self.epoch == 1009
                && snapshot_hash == "HzQEGE39ndnbfD9vqrd6vnXn9GoSPpHdnWM8eHmRmiNr"
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1009",
                    BootstrapStateKind::SnapshotArchive,
                    435_841_528,
                    snapshot_hash,
                )
            }
            // archive_generation_profile is selected at compile time, even
            // when historical_restore returns false outside the E1000 pin.
            // This origin does not authorize a retired-field conversion.
            Origin::CarRootedBuild {
                slot,
                snapshot_hash,
            } if (1001..1035).contains(&self.epoch)
                && predecessor.contains(&slot)
                && hex(&self.build_revision, 40) =>
            {
                (
                    "old-faithful-to-horizon-v2-rooted-snapshot-v1",
                    BootstrapStateKind::SnapshotArchive,
                    slot,
                    snapshot_hash,
                )
            }
            Origin::LiveSnapshot {
                first_epoch,
                slot,
                snapshot_hash,
            } if first_epoch == self.epoch && (AGAVE_START..start).contains(&slot) => (
                "rooted-blockstore-v1",
                BootstrapStateKind::SnapshotArchive,
                slot,
                snapshot_hash,
            ),
            Origin::LiveCarried {
                first_epoch,
                parent_slot,
                parent_snapshot_hash,
            } if (1_000..self.epoch).contains(&first_epoch)
                && predecessor.contains(&parent_slot) =>
            {
                (
                    "rooted-blockstore-v1",
                    BootstrapStateKind::CarriedBank,
                    parent_slot,
                    parent_snapshot_hash,
                )
            }
            _ => return Err("bootstrap does not match epoch and producer".into()),
        };
        let bootstrap_state_hash = hash.parse::<Hash>()?;
        if bootstrap_state_hash == Hash::default() || bootstrap_state_hash.to_string() != hash {
            return Err("expected nonzero canonical base58 Bank snapshot hash".into());
        }
        let value = ArchiveProvenance::V1(ArchiveProvenanceV1 {
            generation_profile: format!(
                "jetstreamer-node/{}/{route}@{}",
                self.node_version, self.build_revision
            ),
            runtime_profile: "agave-v3".into(),
            runtime_admission: RuntimeAdmission::Verified,
            runtime_revision: self.build_revision,
            runtime_toolchain: format!("{}; target={}", self.build_rustc, self.build_target),
            genesis_hash: self.genesis_hash.parse()?,
            bootstrap_state_kind: kind,
            bootstrap_slot: slot,
            bootstrap_state_hash,
            requested_slot_start: start,
            requested_slot_count: SLOTS,
            transaction_metadata: TransactionMetadataPolicy::observed(),
        });
        value.validate_for_archive(start, SLOTS)?;
        Ok(value)
    }
}

pub fn digest(input: impl Read, expected: &str) -> Result<String> {
    let mut raw = Vec::new();
    input.take(MAX_INPUT + 1).read_to_end(&mut raw)?;
    if raw.len() as u64 > MAX_INPUT
        || !hex(expected, 64)
        || format!("{:x}", Sha256::digest(&raw)) != expected
    {
        return Err("oversized approval or approval SHA-256 mismatch".into());
    }
    if raw.iter().find(|b| !b.is_ascii_whitespace()) != Some(&b'{') {
        return Err("expected a JSON object".into());
    }
    let approval: Approval = serde_json::from_slice(&raw)?;
    let envelope = encode_archive_provenance(&approval.provenance()?)?;
    Ok(format!("{:x}", Sha256::digest(envelope)))
}
