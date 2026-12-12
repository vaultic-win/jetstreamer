//! Invocation-bound mount and resource observations for private epoch replays.
use super::{Unit, active, bound, identity, sample};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::{
    fs::{self, File, OpenOptions},
    io::Read,
    os::{
        fd::AsRawFd,
        unix::fs::{MetadataExt, OpenOptionsExt},
    },
    path::{Component, Path, PathBuf},
};

const SCRATCH_BYTES: u64 = 96 << 30;
const EPOCH229_SCRATCH_BYTES: u64 = 72 << 30;
const EPOCH229_SCRATCH96_UNIT: &str =
    "horizon-qualify-229-hourly-compact-transaction-demotion-98944218-scratch96-v1.service";
const EPOCH229_SCRATCH96_FIXTURE_UNIT: &str =
    "horizon-qualify-229-hourly-compact-transaction-demotion-98944218-scratch96-fixture-v1.service";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH229_SCRATCH96_TRIP_BYTES: u64 = 94 << 30;
const EPOCH227_CHECKPOINT_SCRATCH_BYTES: u64 = 112 << 30;
// Candidate endpoint envelope; admission still requires its separately qualified profile.
const EPOCH227_98249569_SCRATCH_BYTES: u64 = 128 << 30;
const EPOCH230_ADJACENT_SCRATCH_BYTES: u64 = 128 << 30;
const EPOCH264_SCRATCH_BYTES: u64 = 96 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH264_HOME_BYTES: u64 = (12 << 30) + (128 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH264_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon264-114058310-split-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH264_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon264-114058310-split-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH264_RETRY_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon264-114058310-split-v2/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH264_RETRY_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon264-114058310-split-fixture-v2/guard-receipts";
const EPOCH264_LARGER_SCRATCH_BYTES: u64 = 256 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH264_LARGER_HOME_BYTES: u64 = 24 << 30;
const EPOCH264_SCRATCH384_BYTES: u64 = 384 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH264_SCRATCH384_HOME_BYTES: u64 = 20 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH264_ADJACENT_HOME_BYTES: u64 = 10 << 30;
const EPOCH264_RETAINED_SCRATCH_BYTES: u64 = 288 << 30;
const EPOCH264_RETAINED_HOME_BYTES: u64 = 8 << 30;
const EPOCH296_RETAINED_SCRATCH_BYTES: u64 = 128 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_RETAINED_HOME_BYTES: u64 = (12 << 30) + (128 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_RETAINED_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128245311-retained-split-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_RETAINED_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128245311-retained-split-fixture-v1/guard-receipts";
const EPOCH296_128258593_SCRATCH_BYTES: u64 = 192 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128258593_HOME_BYTES: u64 = (18 << 30) + (128 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128258593_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128258593-retained-split-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128258593_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128258593-retained-split-fixture-v1/guard-receipts";
const EPOCH296_128273877_SCRATCH_BYTES: u64 = 144 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128273877_HOME_BYTES: u64 = 10 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128273877_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128273877-direct-split-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128273877_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128273877-direct-split-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128287189_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128287189-direct-split-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128287189_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128287189-direct-split-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128301969_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128301969-direct-split-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128301969_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128301969-direct-split-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128311552_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128311552-direct-split-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128311552_RETRY_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128311552-direct-split-v2/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128311552_RETRY_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128311552-direct-split-fixture-v2/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH296_128311552_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon296-128311552-direct-split-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_ADJACENT_HOME_BYTES: u64 = 8 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_ADJACENT_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99587581-adjacent-runtime-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_ADJACENT_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99587581-adjacent-startup-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99595323_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99595323-adjacent-runtime-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99595323_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99595323-adjacent-startup-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99603083_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99603083-adjacent-runtime-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99603083_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99603083-adjacent-startup-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99610874_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99610874-adjacent-runtime-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99610874_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99610874-adjacent-startup-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99610874_TRACE_HOME_BYTES: u64 = 3 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99610874_SCRATCH_RETRY_V4_HOME_BYTES: u64 = 4 << 30;
const EPOCH230_99610874_SCRATCH_RETRY_V4_SCRATCH_BYTES: u64 = 144 << 30;
const EPOCH230_99618434_RETAINED_SCRATCH_BYTES: u64 = 256 << 30;
const EPOCH230_99625903_RETAINED_SCRATCH_BYTES: u64 = 384 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99625903_RETAINED_HOME_BYTES: u64 = 10 << 30;
const EPOCH230_99625903_RETAINED_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99625903-retained-runtime-v1/guard-receipts";
const EPOCH230_99625903_RETAINED_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99625903-retained-startup-fixture-v1/guard-receipts";
const EPOCH230_99618434_RETAINED_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99618434-retained-runtime-v1/guard-receipts";
const EPOCH230_99618434_RETAINED_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99618434-retained-startup-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99610874_TRACE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99610874-trace-runtime-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH230_99610874_TRACE_FIXTURE_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon230-99610874-trace-startup-fixture-v1/guard-receipts";
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH229_HOME_BYTES: u64 = 4 << 30;
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH227_CHECKPOINT_HOME_BYTES: u64 = (12 << 30) + (80 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH227_98241655_HOME_BYTES: u64 = (10 << 30) + (80 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH227_98249569_HOME_BYTES: u64 = (16 << 30) + (80 << 20);
const EPOCH227_98217355_HOME_BYTES: u64 = (5 << 30) + (80 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH227_NEXT_HOME_BYTES: u64 = (16 << 30) + (80 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH227_FOLLOWING_HOME_BYTES: u64 = (20 << 30) + (80 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH227_98125998_HOME_BYTES: u64 = (24 << 30) + (80 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH227_98133478_HOME_BYTES: u64 = (28 << 30) + (80 << 20);
#[cfg(feature = "epoch227-split-periodic-guard")]
const EPOCH227_ADJACENT_HOME_BYTES: u64 = (6 << 30) + (80 << 20);
const SCRATCH_INODES: u64 = 1_048_576;
const HOME: &str = "/home/ubuntu";
// Linux 6.8 statx UAPI flag, absent from the pinned libc bindings.
const STATX_MNT_ID_UNIQUE: u32 = 0x4000;

#[derive(Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct MountPin {
    device: u64,
    inode: u64,
    mount_id: u64,
    unique_mount_id: u64,
    birth: (i64, u32),
}

// Timer firings can have fresh guard mount namespaces. The HOME backing
// directory survives them; the mount ID seen by each guard need not.
#[derive(Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct HomeBacking {
    device: u64,
    inode: u64,
    birth: (i64, u32),
}

impl MountPin {
    fn backing(&self) -> HomeBacking {
        HomeBacking {
            device: self.device,
            inode: self.inode,
            birth: self.birth,
        }
    }
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Scope {
    schema: String,
    unit: String,
    invocation_id: String,
    main_pid: u32,
    mount_namespace_inode: u64,
    scratch: MountPin,
    home_output: MountPin,
}

#[derive(Debug, Serialize)]
struct Observation {
    scratch_used_bytes: u64,
    scratch_free_inodes: u64,
    home_available_bytes: u64,
}

impl Scope {
    fn compact229(&self) -> bool {
        self.unit.starts_with(super::EPOCH229_COMPACT_PREFIX)
    }

    fn scratch96_229(&self) -> bool {
        matches!(self.unit.as_str(), EPOCH229_SCRATCH96_UNIT | EPOCH229_SCRATCH96_FIXTURE_UNIT)
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    fn scratch_trip(&self, used: u64, limit: u64) -> bool {
        used > limit || (used == limit && self.scratch96_229())
    }

    fn checkpoint227(&self) -> bool {
        super::checkpoint227(&self.unit)
    }

    fn adjacent230(&self) -> bool {
        super::adjacent230(&self.unit)
    }

    fn extended_retained230(&self) -> bool {
        matches!(
            self.unit.as_str(),
            super::EPOCH230_99625903_RETAINED_UNIT | super::EPOCH230_99625903_RETAINED_FIXTURE_UNIT
        )
    }

    fn retained230(&self) -> bool {
        self.extended_retained230()
            || matches!(
                self.unit.as_str(),
                super::EPOCH230_99618434_RETAINED_UNIT | super::EPOCH230_99618434_RETAINED_FIXTURE_UNIT
            )
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    fn guard_receipts(&self) -> Option<(&'static str, &'static str)> {
        match self.unit.as_str() {
            super::EPOCH227_98233224_RETAINED_UNIT => Some((
                "/var/lib/jetstreamer/horizon227-checkpoint-98233224-retained-production-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon227-checkpoint-98233224-retained-startup-fixture-v1/guard-receipts",
            )),
            super::EPOCH227_98241655_RETAINED_UNIT => Some((
                "/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-production-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-startup-fixture-v1/guard-receipts",
            )),
            super::EPOCH227_98249569_RETAINED_UNIT => Some((
                "/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-production-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-startup-fixture-v1/guard-receipts",
            )),
            super::EPOCH227_98257605_RETAINED_UNIT => Some((
                "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-production-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-startup-fixture-v1/guard-receipts",
            )),
            super::EPOCH230_ADJACENT_UNIT => {
                Some((EPOCH230_ADJACENT_RECEIPTS, EPOCH230_ADJACENT_FIXTURE_RECEIPTS))
            }
            super::EPOCH230_99595323_UNIT => {
                Some((EPOCH230_99595323_RECEIPTS, EPOCH230_99595323_FIXTURE_RECEIPTS))
            }
            super::EPOCH230_99603083_UNIT => {
                Some((EPOCH230_99603083_RECEIPTS, EPOCH230_99603083_FIXTURE_RECEIPTS))
            }
            super::EPOCH230_99610874_UNIT => {
                Some((EPOCH230_99610874_RECEIPTS, EPOCH230_99610874_FIXTURE_RECEIPTS))
            }
            super::EPOCH230_99610874_TRACE_UNIT => Some((
                EPOCH230_99610874_TRACE_RECEIPTS,
                EPOCH230_99610874_TRACE_FIXTURE_RECEIPTS,
            )),
            super::EPOCH230_99610874_REPAIR_UNIT => Some((
                "/var/lib/jetstreamer/horizon230-99610874-repair-runtime-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon230-99610874-repair-startup-fixture-v1/guard-receipts",
            )),
            super::EPOCH230_99610874_COLD_CURSOR_RETRY_UNIT => Some((
                "/var/lib/jetstreamer/horizon230-99610874-cold-cursor-retry-runtime-v2/guard-receipts",
                "/var/lib/jetstreamer/horizon230-99610874-cold-cursor-retry-startup-fixture-v2/guard-receipts",
            )),
            super::EPOCH230_99610874_SCRATCH_RETRY_UNIT => Some((
                "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-runtime-v3/guard-receipts",
                "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-startup-fixture-v3/guard-receipts",
            )),
            super::EPOCH230_99610874_SCRATCH_RETRY_V4_UNIT => Some((
                "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-runtime-v4/guard-receipts",
                "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-startup-fixture-v4/guard-receipts",
            )),
            super::EPOCH230_99618434_RETAINED_UNIT => Some((
                EPOCH230_99618434_RETAINED_RECEIPTS,
                EPOCH230_99618434_RETAINED_RECEIPTS,
            )),
            super::EPOCH230_99618434_RETAINED_FIXTURE_UNIT => Some((
                EPOCH230_99618434_RETAINED_FIXTURE_RECEIPTS,
                EPOCH230_99618434_RETAINED_FIXTURE_RECEIPTS,
            )),
            super::EPOCH264_ADJACENT_SPLIT_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114065309-split-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114065309-split-v1/guard-receipts",
            )),
            super::EPOCH264_ADJACENT_SPLIT_FIXTURE_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114065309-split-fixture-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114065309-split-fixture-v1/guard-receipts",
            )),
            super::EPOCH264_RETAINED_SPLIT_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114072666-retained-split-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114072666-retained-split-v1/guard-receipts",
            )),
            super::EPOCH264_RETAINED_SPLIT_FIXTURE_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114072666-retained-split-fixture-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114072666-retained-split-fixture-v1/guard-receipts",
            )),
            super::EPOCH264_114079612_RETAINED_SPLIT_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114079612-retained-split-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114079612-retained-split-v1/guard-receipts",
            )),
            super::EPOCH264_114079612_RETAINED_SPLIT_FIXTURE_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114079612-retained-split-fixture-v1/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114079612-retained-split-fixture-v1/guard-receipts",
            )),
            super::EPOCH264_114079612_OOM_RETRY_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114079612-retained-split-v2/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114079612-retained-split-v2/guard-receipts",
            )),
            super::EPOCH264_114079612_OOM_RETRY_FIXTURE_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114079612-retained-split-fixture-v2/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114079612-retained-split-fixture-v2/guard-receipts",
            )),
            super::EPOCH230_99625903_RETAINED_UNIT => Some((
                EPOCH230_99625903_RETAINED_RECEIPTS,
                EPOCH230_99625903_RETAINED_RECEIPTS,
            )),
            super::EPOCH230_99625903_RETAINED_FIXTURE_UNIT => Some((
                EPOCH230_99625903_RETAINED_FIXTURE_RECEIPTS,
                EPOCH230_99625903_RETAINED_FIXTURE_RECEIPTS,
            )),
            super::EPOCH264_SCRATCH384_SPLIT_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114058310-split-v4/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114058310-split-v4/guard-receipts",
            )),
            super::EPOCH264_SCRATCH384_SPLIT_FIXTURE_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114058310-split-fixture-v4/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114058310-split-fixture-v4/guard-receipts",
            )),
            super::EPOCH264_LARGER_SPLIT_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114058310-split-v3/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114058310-split-v3/guard-receipts",
            )),
            super::EPOCH264_LARGER_SPLIT_FIXTURE_UNIT => Some((
                "/var/lib/jetstreamer/horizon264-114058310-split-fixture-v3/guard-receipts",
                "/var/lib/jetstreamer/horizon264-114058310-split-fixture-v3/guard-receipts",
            )),
            super::EPOCH264_SPLIT_UNIT => Some((EPOCH264_RECEIPTS, EPOCH264_RECEIPTS)),
            super::EPOCH264_RETRY_SPLIT_UNIT => {
                Some((EPOCH264_RETRY_RECEIPTS, EPOCH264_RETRY_RECEIPTS))
            }
            super::EPOCH264_RETRY_SPLIT_FIXTURE_UNIT => {
                Some((EPOCH264_RETRY_FIXTURE_RECEIPTS, EPOCH264_RETRY_FIXTURE_RECEIPTS))
            }
            super::EPOCH264_SPLIT_FIXTURE_UNIT => {
                Some((EPOCH264_FIXTURE_RECEIPTS, EPOCH264_FIXTURE_RECEIPTS))
            }
            super::EPOCH296_RETAINED_SPLIT_UNIT => {
                Some((EPOCH296_RETAINED_RECEIPTS, EPOCH296_RETAINED_RECEIPTS))
            }
            super::EPOCH296_RETAINED_SPLIT_FIXTURE_UNIT => Some((
                EPOCH296_RETAINED_FIXTURE_RECEIPTS,
                EPOCH296_RETAINED_FIXTURE_RECEIPTS,
            )),
            super::EPOCH296_128287189_SPLIT_UNIT => Some((
                EPOCH296_128287189_RECEIPTS,
                EPOCH296_128287189_RECEIPTS,
            )),
            super::EPOCH296_128287189_SPLIT_FIXTURE_UNIT => Some((
                EPOCH296_128287189_FIXTURE_RECEIPTS,
                EPOCH296_128287189_FIXTURE_RECEIPTS,
            )),
            super::EPOCH296_128301969_SPLIT_UNIT => Some((
                EPOCH296_128301969_RECEIPTS,
                EPOCH296_128301969_RECEIPTS,
            )),
            super::EPOCH296_128301969_SPLIT_FIXTURE_UNIT => Some((
                EPOCH296_128301969_FIXTURE_RECEIPTS,
                EPOCH296_128301969_FIXTURE_RECEIPTS,
            )),
            super::EPOCH296_128311552_SPLIT_UNIT => Some((
                EPOCH296_128311552_RECEIPTS,
                EPOCH296_128311552_RECEIPTS,
            )),
            super::EPOCH296_128311552_SPLIT_RETRY_UNIT => Some((
                EPOCH296_128311552_RETRY_RECEIPTS,
                EPOCH296_128311552_RETRY_RECEIPTS,
            )),
            super::EPOCH296_128311552_SPLIT_RETRY_FIXTURE_UNIT => Some((
                EPOCH296_128311552_RETRY_FIXTURE_RECEIPTS,
                EPOCH296_128311552_RETRY_FIXTURE_RECEIPTS,
            )),
            super::EPOCH296_128311552_SPLIT_FIXTURE_UNIT => Some((
                EPOCH296_128311552_FIXTURE_RECEIPTS,
                EPOCH296_128311552_FIXTURE_RECEIPTS,
            )),
            super::EPOCH296_128273877_SPLIT_UNIT => Some((
                EPOCH296_128273877_RECEIPTS,
                EPOCH296_128273877_RECEIPTS,
            )),
            super::EPOCH296_128273877_SPLIT_FIXTURE_UNIT => Some((
                EPOCH296_128273877_FIXTURE_RECEIPTS,
                EPOCH296_128273877_FIXTURE_RECEIPTS,
            )),
            super::EPOCH296_128258593_SPLIT_UNIT => Some((
                EPOCH296_128258593_RECEIPTS,
                EPOCH296_128258593_RECEIPTS,
            )),
            super::EPOCH296_128258593_SPLIT_FIXTURE_UNIT => Some((
                EPOCH296_128258593_FIXTURE_RECEIPTS,
                EPOCH296_128258593_FIXTURE_RECEIPTS,
            )),
            _ => None,
        }
    }

    fn scratch_bytes(&self) -> u64 {
        if matches!(self.unit.as_str(), super::EPOCH264_114079612_OOM_RETRY_UNIT | super::EPOCH264_114079612_OOM_RETRY_FIXTURE_UNIT) {
            320 << 30
        } else if super::checkpoint264_retained_split(&self.unit) {
            EPOCH264_RETAINED_SCRATCH_BYTES
        } else if super::checkpoint264_adjacent_split(&self.unit) || super::checkpoint264_scratch384_split(&self.unit) {
            EPOCH264_SCRATCH384_BYTES
        } else if super::checkpoint264_larger_split(&self.unit) {
            EPOCH264_LARGER_SCRATCH_BYTES
        } else if super::checkpoint264_split(&self.unit) {
            EPOCH264_SCRATCH_BYTES
        } else if matches!(
            self.unit.as_str(),
            super::EPOCH296_128258593_SPLIT_UNIT | super::EPOCH296_128258593_SPLIT_FIXTURE_UNIT
        ) {
            EPOCH296_128258593_SCRATCH_BYTES
        } else if super::direct296_split(&self.unit) {
            EPOCH296_128273877_SCRATCH_BYTES
        } else if super::split296(&self.unit) {
            EPOCH296_RETAINED_SCRATCH_BYTES
        } else if self.unit == super::EPOCH230_ADJACENT_UNIT {
            EPOCH230_ADJACENT_SCRATCH_BYTES
        } else if self.unit == super::EPOCH230_99610874_SCRATCH_RETRY_UNIT {
            112 << 30
        } else if self.unit == super::EPOCH230_99610874_SCRATCH_RETRY_V4_UNIT {
            EPOCH230_99610874_SCRATCH_RETRY_V4_SCRATCH_BYTES
        } else if self.extended_retained230() {
            EPOCH230_99625903_RETAINED_SCRATCH_BYTES
        } else if self.retained230() {
            EPOCH230_99618434_RETAINED_SCRATCH_BYTES
        } else if [super::EPOCH227_98249569_RETAINED_UNIT, super::EPOCH227_98257605_RETAINED_UNIT].contains(&self.unit.as_str()) {
            EPOCH227_98249569_SCRATCH_BYTES
        } else if self.checkpoint227() {
            EPOCH227_CHECKPOINT_SCRATCH_BYTES
        } else if self.compact229() && !self.scratch96_229() {
            EPOCH229_SCRATCH_BYTES
        } else {
            SCRATCH_BYTES
        }
    }

    fn root(&self) -> Result<PathBuf> {
        let (unit_prefix, root_prefix) = if super::checkpoint264_split(&self.unit) {
            ("horizon-qualify-264-", "qualification-264-")
        } else if super::direct296_split(&self.unit) {
            ("horizon-qualify-296-direct-", "qualification-296-direct-")
        } else if super::split296(&self.unit) {
            ("horizon-qualify-296-retained-", "qualification-296-retained-")
        } else if self.retained230() {
            ("horizon-qualify-230-retained-", "qualification-230-retained-")
        } else if self.adjacent230() {
            ("horizon-qualify-230-adjacent-", "qualification-230-adjacent-")
        } else if self.checkpoint227() {
            (
                "horizon-qualify-227-v1625-checkpoint-",
                "qualification-227-v1625-",
            )
        } else if self.compact229() {
            (
                super::EPOCH229_COMPACT_PREFIX,
                "qualification-229-hourly-compact-",
            )
        } else {
            (super::EPOCH227_PREFIX, "bounded-resource-227-v1625-")
        };
        let suffix = self
            .unit
            .strip_prefix(unit_prefix)
            .and_then(|s| s.strip_suffix(".service"))
            .context("wrong split-storage producer unit")?;
        ensure!(
            self.schema == "jetstreamer-epoch227-split-layout-check-v1"
                && self.unit.len() <= 255
                && suffix
                    .as_bytes()
                    .first()
                    .is_some_and(u8::is_ascii_alphanumeric)
                && suffix
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b"-_".contains(&b))
                && identity(&self.invocation_id)
                && (2..=i32::MAX as u32).contains(&self.main_pid)
                && self.mount_namespace_inode != 0
                && self.scratch.inode == 1
                && self.home_output.inode != 0
                && self.scratch.mount_id != 0
                && self.home_output.mount_id != 0
                && self.scratch.mount_id != self.home_output.mount_id
                && self.scratch.unique_mount_id != 0
                && self.home_output.unique_mount_id != 0
                && self.scratch.unique_mount_id != self.home_output.unique_mount_id
                && self.scratch.device != self.home_output.device,
            "invalid producer or split mount bindings"
        );
        let leaf = match self.unit.as_str() {
            "horizon-qualify-229-hourly-compact-transaction-demotion-v1.service" =>
                "qualification-229-hourly-transaction-demotion-v1".into(),
            "horizon-qualify-229-hourly-compact-transaction-demotion-98947808-v1.service" =>
                "qualification-229-hourly-transaction-demotion-98947808-v1".into(),
            "horizon-qualify-229-hourly-compact-transaction-demotion-98947808-v2.service" =>
                "qualification-229-hourly-transaction-demotion-98947808-v2".into(),
            _ => format!("{root_prefix}{suffix}"),
        };
        Ok(Path::new(HOME).join(".jetstreamer-private").join(leaf))
    }

    fn bound_unit(&self, unit: &Unit) -> Result<()> {
        bound(unit, &self.invocation_id)?;
        ensure!(
            active(unit)
                && unit.pid == u64::from(self.main_pid)
                && unit.cgroup == format!("/system.slice/{}", self.unit),
            "wrong epoch 227 process or cgroup"
        );
        Ok(())
    }
}

fn under(mut parent: File, relative: &Path) -> Result<File> {
    for part in relative.components() {
        let Component::Normal(part) = part else {
            anyhow::bail!("non-relative directory component")
        };
        parent = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(PathBuf::from(format!("/proc/self/fd/{}", parent.as_raw_fd())).join(part))?;
    }
    Ok(parent)
}

fn descriptor_pin(fd: &File) -> Result<MountPin> {
    let st = fd.metadata()?;
    ensure!(
        st.is_dir() && st.uid() == 1000 && st.gid() == 1000 && st.mode() & 0o7777 == 0o700,
        "producer directory custody changed"
    );
    let info = fs::read_to_string(format!("/proc/self/fdinfo/{}", fd.as_raw_fd()))?;
    let mount_id = info
        .lines()
        .find_map(|l| l.strip_prefix("mnt_id:"))
        .context("descriptor mount ID missing")?
        .trim()
        .parse()?;
    // Both the device and the mountinfo ID can be reused immediately on unmount.
    let mask = STATX_MNT_ID_UNIQUE | libc::STATX_BTIME;
    let mut sx = std::mem::MaybeUninit::uninit();
    if unsafe {
        libc::statx(
            fd.as_raw_fd(),
            c"".as_ptr(),
            libc::AT_EMPTY_PATH,
            mask,
            sx.as_mut_ptr(),
        )
    } != 0
    {
        return Err(std::io::Error::last_os_error().into());
    }
    let sx = unsafe { sx.assume_init() };
    ensure!(
        sx.stx_mask & mask == mask && sx.stx_mnt_id != 0,
        "kernel did not return a unique mount ID and directory birth time"
    );
    Ok(MountPin {
        device: st.dev(),
        inode: st.ino(),
        mount_id,
        unique_mount_id: sx.stx_mnt_id,
        birth: (sx.stx_btime.tv_sec, sx.stx_btime.tv_nsec),
    })
}

fn check_mountinfo(
    table: &str,
    root: &Path,
    scratch: &MountPin,
    output: &MountPin,
    periodic: bool,
) -> Result<()> {
    let scratch_path = root.join("scratch");
    let output_path = root.join("output");
    let device = |dev| format!("{}:{}", libc::major(dev), libc::minor(dev));
    let scratch_dev = device(scratch.device);
    let output_dev = device(output.device);
    let (mut saw_scratch, mut saw_output) = (false, false);
    for row in table.lines() {
        let (left, right) = row.split_once(" - ").context("incomplete mountinfo row")?;
        let fields: Vec<_> = left.split_whitespace().collect();
        let fs: Vec<_> = right.split_whitespace().collect();
        ensure!(
            fields.len() >= 6 && fs.len() == 3,
            "incomplete mountinfo fields"
        );
        let mount_id: u64 = fields[0].parse()?;
        let path = Path::new(fields[4]);
        let flag = |wanted| fields[5].split(',').any(|v| v == wanted);
        let super_flag = |wanted| fs[2].split(',').any(|v| v == wanted);
        if periodic
            && path.starts_with(root)
            && path != root
            && path != scratch_path
            && path != output_path
        {
            ensure!(
                flag("ro") && !flag("rw"),
                "unbound writable mount in producer run root"
            );
        }
        if path.starts_with(&scratch_path) || mount_id == scratch.mount_id {
            ensure!(
                !saw_scratch
                    && path == scratch_path
                    && mount_id == scratch.mount_id
                    && fields[3] == "/"
                    && fields[2] == scratch_dev
                    && fs[0] == "tmpfs"
                    && flag("rw")
                    && !flag("ro")
                    && flag("nodev")
                    && flag("nosuid")
                    && !flag("noexec")
                    && super_flag("rw")
                    && super_flag("noswap"),
                "scratch mount identity, root, options or submounts changed"
            );
            saw_scratch = true;
        }
        if path.starts_with(&output_path) || mount_id == output.mount_id {
            ensure!(
                !saw_output
                    && output_path.starts_with(path)
                    && mount_id == output.mount_id
                    && fields[2] == output_dev
                    && !matches!(fs[0], "tmpfs" | "ramfs")
                    && flag("rw")
                    && !flag("ro")
                    && super_flag("rw"),
                "HOME output mount or submounts changed"
            );
            saw_output = true;
        }
    }
    ensure!(saw_scratch && saw_output, "producer mount binding absent");
    Ok(())
}

fn statvfs(fd: &File) -> Result<libc::statvfs> {
    let mut stats = std::mem::MaybeUninit::uninit();
    if unsafe { libc::fstatvfs(fd.as_raw_fd(), stats.as_mut_ptr()) } != 0 {
        return Err(std::io::Error::last_os_error().into());
    }
    Ok(unsafe { stats.assume_init() })
}

fn mount_table(path: &Path) -> Result<String> {
    let mut table = String::new();
    let limit = 4 << 20;
    File::open(path)?
        .take(limit + 1)
        .read_to_string(&mut table)?;
    ensure!(table.len() as u64 <= limit, "mount table too large");
    Ok(table)
}

fn guard_backing(root: &Path) -> Result<MountPin> {
    let host = under(File::open("/")?, root.strip_prefix("/")?)?;
    for row in mount_table(Path::new("/proc/self/mountinfo"))?.lines() {
        let path = Path::new(
            row.split_whitespace()
                .nth(4)
                .context("missing guard mount path")?,
        );
        ensure!(
            path == root || !path.starts_with(root),
            "submount obscures guard HOME census"
        );
    }
    descriptor_pin(&host)
}

fn inspect(
    proc_dir: &Path,
    root: &Path,
    scope: &Scope,
    bytes: u64,
    inodes: u64,
    home_root: Option<&HomeBacking>,
) -> Result<Observation> {
    let namespace = File::open(proc_dir.join("ns/mnt"))?;
    ensure!(
        namespace.metadata()?.ino() == scope.mount_namespace_inode,
        "producer mount namespace changed"
    );
    let relative = root.strip_prefix("/")?;
    let producer_root = under(File::open(proc_dir.join("root"))?, relative)?;
    if let Some(pin) = home_root {
        let host = under(File::open("/")?, relative)?;
        ensure!(
            descriptor_pin(&host)?.backing() == *pin
                && descriptor_pin(&producer_root)?.backing() == *pin,
            "producer run root no longer maps to the pinned HOME backing directory"
        );
    }
    let scratch = under(producer_root.try_clone()?, Path::new("scratch"))?;
    let output = under(producer_root, Path::new("output"))?;
    ensure!(
        descriptor_pin(&scratch)? == scope.scratch && descriptor_pin(&output)? == scope.home_output,
        "producer scratch or HOME output descriptor changed"
    );
    let host_output = under(File::open("/")?, &relative.join("output"))?.metadata()?;
    ensure!(
        host_output.dev() == fs::metadata(HOME)?.dev()
            && (host_output.dev(), host_output.ino())
                == (scope.home_output.device, scope.home_output.inode),
        "producer output does not resolve to the retained HOME directory"
    );
    let table = mount_table(&proc_dir.join("mountinfo"))?;
    check_mountinfo(
        &table,
        root,
        &scope.scratch,
        &scope.home_output,
        home_root.is_some(),
    )?;
    let s = statvfs(&scratch)?;
    ensure!(
        s.f_blocks.checked_mul(s.f_frsize) == Some(bytes)
            && s.f_files == inodes
            && s.f_flag & (libc::ST_RDONLY | libc::ST_NOEXEC) == 0
            && s.f_flag & libc::ST_NOSUID != 0
            && s.f_flag & libc::ST_NODEV != 0
            && s.f_bavail <= s.f_blocks
            && s.f_ffree <= inodes,
        "scratch superblock size or inode limit changed"
    );
    let h = statvfs(&output)?;
    ensure!(
        h.f_flag & libc::ST_RDONLY == 0,
        "HOME output descriptor is read-only"
    );
    let home_free = h
        .f_bavail
        .checked_mul(h.f_frsize)
        .context("HOME free-space overflow")?;
    Ok(Observation {
        scratch_used_bytes: (s.f_blocks - s.f_bavail) * s.f_frsize,
        scratch_free_inodes: s.f_ffree,
        home_available_bytes: home_free,
    })
}

fn observe(scope: &Scope, before: &Unit, home_root: Option<&HomeBacking>) -> Result<Observation> {
    let root = scope.root()?;
    scope.bound_unit(before)?;
    let process = File::open(format!("/proc/{}", scope.main_pid))?;
    let proc_dir = PathBuf::from(format!("/proc/self/fd/{}", process.as_raw_fd()));
    let observe = || -> Result<_> {
        ensure!(
            fs::read_to_string(proc_dir.join("cgroup"))?.trim() == format!("0::{}", before.cgroup),
            "producer escaped bound cgroup"
        );
        inspect(
            &proc_dir,
            &root,
            scope,
            scope.scratch_bytes(),
            SCRATCH_INODES,
            home_root,
        )
    };
    let first = observe()?;
    let second = observe()?;
    Ok(Observation {
        scratch_used_bytes: first.scratch_used_bytes.max(second.scratch_used_bytes),
        scratch_free_inodes: first.scratch_free_inodes.min(second.scratch_free_inodes),
        home_available_bytes: first.home_available_bytes.min(second.home_available_bytes),
    })
}

pub(super) fn check(bytes: &[u8], plan_sha: &str, guard_sha: &str) -> Result<()> {
    let scope: Scope = serde_json::from_slice(bytes)?;
    let root = scope.root()?;
    let before = sample(&scope.unit)?;
    let guard_root = if cfg!(feature = "epoch227-split-periodic-guard") {
        Some(guard_backing(&root)?)
    } else {
        None
    };
    let backing = guard_root.as_ref().map(MountPin::backing);
    let observed = observe(&scope, &before, backing.as_ref())?;
    if let Some(guard_root) = &guard_root {
        ensure!(
            guard_backing(&root)? == *guard_root,
            "guard HOME backing changed during split layout check"
        );
    }
    ensure!(
        sample(&scope.unit)? == before,
        "producer changed during split layout check"
    );
    let mut evidence = json!({"schema":"jetstreamer-epoch227-split-layout-observation-v1", "unit":scope.unit,
        "producer_invocation_id":scope.invocation_id,"main_pid":scope.main_pid,"mount_namespace_inode":scope.mount_namespace_inode,
        "plan_sha256":plan_sha,"guard_sha256":guard_sha,"scratch":scope.scratch,"home_output":scope.home_output,
        "scratch_bytes":scope.scratch_bytes(),"scratch_used_bytes":observed.scratch_used_bytes,"scratch_inodes":SCRATCH_INODES,
        "scratch_free_inodes":observed.scratch_free_inodes,"home_available_bytes":observed.home_available_bytes,"producer_signaled":false,"replay_launch_authorized":false});
    if let Some(backing) = backing {
        evidence["home_run_root"] = json!(backing);
    }
    println!("{evidence}");
    Ok(())
}

#[cfg(feature = "epoch227-split-periodic-guard")]
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Binding {
    scope: Scope,
    home_run_root: HomeBacking,
    maximum_scratch_used_bytes: u64,
    minimum_free_scratch_inodes: u64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    startup: Option<Startup>,
}

#[cfg(feature = "epoch227-split-periodic-guard")]
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Startup {
    main_pid_start_ticks: u64,
    exec_main_start_monotonic_usec: u64,
    maximum_seconds: u64,
}

#[cfg(feature = "epoch227-split-periodic-guard")]
impl Startup {
    fn deadline(&self) -> Result<u64> {
        ensure!(
            self.main_pid_start_ticks > 0
                && self.exec_main_start_monotonic_usec > 0
                && (1..=120).contains(&self.maximum_seconds),
            "invalid epoch 227 startup scope"
        );
        self.exec_main_start_monotonic_usec
            .checked_add(self.maximum_seconds * 1_000_000)
            .context("startup deadline overflow")
    }

    fn bind(&self, main_pid: u32, systemd_start: Option<u64>) -> Result<()> {
        ensure!(
            systemd_start == Some(self.exec_main_start_monotonic_usec),
            "epoch 227 systemd main start changed"
        );
        let stat = fs::read_to_string(format!("/proc/{main_pid}/stat"))?;
        let (comm, fields) = stat.rsplit_once(") ").context("malformed producer stat")?;
        let ticks: u64 = fields
            .split_whitespace()
            .nth(19)
            .context("missing producer start ticks")?
            .parse()?;
        ensure!(
            comm.starts_with(&format!("{main_pid} (")) && ticks == self.main_pid_start_ticks,
            "epoch 227 producer start ticks changed"
        );
        Ok(())
    }
}

#[cfg(feature = "epoch227-split-periodic-guard")]
fn monotonic_usec() -> Result<u64> {
    let mut clock = std::mem::MaybeUninit::uninit();
    if unsafe { libc::clock_gettime(libc::CLOCK_MONOTONIC, clock.as_mut_ptr()) } != 0 {
        return Err(std::io::Error::last_os_error().into());
    }
    let clock = unsafe { clock.assume_init() };
    u64::try_from(clock.tv_sec)?
        .checked_mul(1_000_000)
        .and_then(|seconds| seconds.checked_add((clock.tv_nsec / 1000) as u64))
        .context("monotonic timestamp overflow")
}

#[cfg(feature = "epoch227-split-periodic-guard")]
pub(super) fn lock_startup_receipts(path: &Path) -> Result<File> {
    // Serialize the launcher's first sample with a concurrent periodic firing.
    // A worker observation cannot be overtaken by a later startup grant.
    let dir = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(path)?;
    let st = dir.metadata()?;
    ensure!(
        st.uid() == 0 && st.mode() & 0o077 == 0,
        "startup guard requires root-private receipts"
    );
    dir.lock()?;
    Ok(dir)
}

#[cfg(feature = "epoch227-split-periodic-guard")]
impl Binding {
    pub(super) fn has_startup(&self) -> bool {
        self.startup.is_some()
    }

    pub(super) fn validate(&self, plan: &super::Plan) -> Result<()> {
        let root = self.scope.root()?;
        if let Some(startup) = &self.startup {
            startup.deadline()?;
        }
        if let Some((runtime, fixture)) = self.scope.guard_receipts() {
            ensure!(
                (plan.receipt_directory == Path::new(runtime)
                    || plan.receipt_directory == Path::new(fixture))
                    && self.maximum_scratch_used_bytes == self.scope.scratch_bytes() - (64 << 20),
                "split guard receipt path or scratch ceiling changed"
            );
        }
        let home_cap = if super::checkpoint264_retained_split(&self.scope.unit) {
            Some(EPOCH264_RETAINED_HOME_BYTES)
        } else if super::checkpoint264_adjacent_split(&self.scope.unit) {
            Some(EPOCH264_ADJACENT_HOME_BYTES)
        } else if super::checkpoint264_scratch384_split(&self.scope.unit) {
            Some(EPOCH264_SCRATCH384_HOME_BYTES)
        } else if super::checkpoint264_larger_split(&self.scope.unit) {
            Some(EPOCH264_LARGER_HOME_BYTES)
        } else if super::checkpoint264_split(&self.scope.unit) {
            Some(EPOCH264_HOME_BYTES)
        } else if matches!(
            self.scope.unit.as_str(),
            super::EPOCH296_128258593_SPLIT_UNIT | super::EPOCH296_128258593_SPLIT_FIXTURE_UNIT
        ) {
            Some(EPOCH296_128258593_HOME_BYTES)
        } else if super::direct296_split(&self.scope.unit) {
            Some(EPOCH296_128273877_HOME_BYTES)
        } else if super::split296(&self.scope.unit) {
            Some(EPOCH296_RETAINED_HOME_BYTES)
        } else if self.scope.unit == super::EPOCH230_99610874_SCRATCH_RETRY_V4_UNIT {
            Some(EPOCH230_99610874_SCRATCH_RETRY_V4_HOME_BYTES)
        } else if matches!(self.scope.unit.as_str(),
            super::EPOCH230_99610874_TRACE_UNIT
                | super::EPOCH230_99610874_REPAIR_UNIT
                | super::EPOCH230_99610874_COLD_CURSOR_RETRY_UNIT
                | super::EPOCH230_99610874_SCRATCH_RETRY_UNIT
        ) {
            Some(EPOCH230_99610874_TRACE_HOME_BYTES)
        } else if self.scope.extended_retained230() {
            Some(EPOCH230_99625903_RETAINED_HOME_BYTES)
        } else if self.scope.adjacent230() {
            Some(EPOCH230_ADJACENT_HOME_BYTES)
        } else if matches!(
            self.scope.unit.as_str(),
            super::EPOCH227_98148166_UNIT | super::EPOCH227_98155903_UNIT | super::EPOCH227_98163407_UNIT
        ) {
            Some(EPOCH227_ADJACENT_HOME_BYTES)
        } else if self.scope.unit == super::EPOCH227_98133478_UNIT {
            Some(EPOCH227_98133478_HOME_BYTES)
        } else if self.scope.unit == super::EPOCH227_98125998_UNIT {
            Some(EPOCH227_98125998_HOME_BYTES)
        } else if self.scope.unit == super::EPOCH227_FOLLOWING_UNIT {
            Some(EPOCH227_FOLLOWING_HOME_BYTES)
        } else if matches!(
            self.scope.unit.as_str(),
            super::EPOCH227_NEXT_UNIT | super::EPOCH227_98201772_UNIT
        ) {
            Some(EPOCH227_NEXT_HOME_BYTES)
        } else if matches!(
            self.scope.unit.as_str(),
            super::EPOCH227_98217355_UNIT
                | super::EPOCH227_98225281_UNIT
                | super::EPOCH227_98233224_RETAINED_UNIT
        ) {
            Some(EPOCH227_98217355_HOME_BYTES)
        } else if self.scope.unit == super::EPOCH227_98241655_RETAINED_UNIT {
            Some(EPOCH227_98241655_HOME_BYTES)
        } else if [super::EPOCH227_98249569_RETAINED_UNIT, super::EPOCH227_98257605_RETAINED_UNIT].contains(&self.scope.unit.as_str()) {
            Some(EPOCH227_98249569_HOME_BYTES)
        } else if self.scope.checkpoint227() {
            Some(EPOCH227_CHECKPOINT_HOME_BYTES)
        } else if self.scope.compact229() {
            Some(EPOCH229_HOME_BYTES)
        } else {
            None
        };
        let valid_protocol = match home_cap {
            Some(bytes) => {
                plan.bounded_canary.is_none()
                    && plan.maximum_root_physical_bytes == Some(bytes)
                    && self.startup.is_some()
            }
            None => plan
                .bounded_canary
                .as_ref()
                .is_some_and(|c| c.maximum_drainage_seconds == 120),
        };
        ensure!(
            self.scope.unit == plan.unit
                && self.scope.invocation_id == plan.invocation_id
                && plan.worker_root.as_os_str() == root.as_os_str()
                && plan.filesystem.as_os_str() == HOME
                && plan.maximum_root_physical_bytes.is_some_and(|n| n > 0)
                && plan.maximum_worker_vmas == 3_500_000
                && plan.native_main.is_none()
                && plan.bounded_measurement.is_none()
                && valid_protocol
                && self.home_run_root.device == self.scope.home_output.device
                && self.home_run_root.inode != 0
                && self.home_run_root.inode != self.scope.home_output.inode
                && (1..self.scope.scratch_bytes()).contains(&self.maximum_scratch_used_bytes)
                && (!self.scope.scratch96_229()
                    || self.maximum_scratch_used_bytes == EPOCH229_SCRATCH96_TRIP_BYTES)
                && (![super::EPOCH227_98249569_RETAINED_UNIT, super::EPOCH227_98257605_RETAINED_UNIT].contains(&self.scope.unit.as_str())
                    || self.maximum_scratch_used_bytes
                        == EPOCH227_98249569_SCRATCH_BYTES - (64 << 20))
                && (1..SCRATCH_INODES).contains(&self.minimum_free_scratch_inodes),
            "invalid periodic split storage scope or ceilings"
        );
        Ok(())
    }

    pub(super) fn bind_lifecycle(&self, unit: &Unit, systemd_start: Option<u64>) -> Result<()> {
        if unit.pid == 0 && matches!(unit.active.as_str(), "inactive" | "failed") {
            let group = Path::new("/sys/fs/cgroup/system.slice").join(&self.scope.unit);
            match fs::read_to_string(group.join("cgroup.events")) {
                Ok(values) => ensure!(
                    values.lines().any(|row| row == "populated 0"),
                    "epoch 227 producer cgroup has not drained"
                ),
                Err(e) if e.kind() == std::io::ErrorKind::NotFound && !group.try_exists()? => {}
                Err(e) => return Err(e.into()),
            }
            Ok(())
        } else {
            self.scope.bound_unit(unit)?;
            if let Some(startup) = &self.startup {
                startup.bind(self.scope.main_pid, systemd_start)?;
            }
            Ok(())
        }
    }

    pub(super) fn startup_sample(
        &self,
        plan: &super::Plan,
        plan_sha: &str,
        unit: &Unit,
        reason: Option<&str>,
        worker_or_target_seen: bool,
    ) -> Result<Option<serde_json::Value>> {
        let Some(startup) = &self.startup else {
            return Ok(None);
        };
        if !active(unit) || !matches!(reason, None | Some("zero-workers-before-target")) {
            return Ok(None);
        }
        let deadline = startup.deadline()?;
        let now = monotonic_usec()?;
        if !(startup.exec_main_start_monotonic_usec..deadline).contains(&now) {
            return Ok(None);
        }
        // The first observed worker or valid target permanently closes this
        // invocation's workerless startup, even before the fixed deadline.
        let closed = plan.receipt_directory.join("epoch227-startup-closed.json");
        let expected = json!({"schema":"jetstreamer-epoch227-startup-closed-v1","plan_sha256":plan_sha,"producer_invocation_id":plan.invocation_id});
        match fs::symlink_metadata(&closed) {
            Ok(_) => {
                ensure!(
                    serde_json::from_slice::<serde_json::Value>(&super::read_private(&closed)?)?
                        == expected,
                    "foreign epoch 227 startup close receipt"
                );
                return Ok(None);
            }
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
            Err(e) => return Err(e.into()),
        }
        if worker_or_target_seen {
            super::persist(&closed, &expected)?;
            return Ok(None);
        }
        let expected_reason = if self.scope.compact229()
            || self.scope.checkpoint227()
            || self.scope.adjacent230()
            || super::split296(&self.scope.unit)
            || super::checkpoint264_split(&self.scope.unit)
        {
            None
        } else {
            Some("zero-workers-before-target")
        };
        if reason != expected_reason || unit.active != "active" || unit.sub != "running" {
            return Ok(None);
        }
        let proc_dir = File::open(format!("/proc/{}", self.scope.main_pid))?;
        let proc_dir_path = PathBuf::from(format!("/proc/self/fd/{}", proc_dir.as_raw_fd()));
        ensure!(
            fs::metadata(proc_dir_path.join("ns/mnt"))?.ino() == self.scope.mount_namespace_inode
                && fs::read_to_string(proc_dir_path.join("cgroup"))?.trim()
                    == format!("0::{}", unit.cgroup),
            "producer namespace or cgroup changed before startup release"
        );
        let now = monotonic_usec()?;
        if !(startup.exec_main_start_monotonic_usec..deadline).contains(&now) {
            return Ok(None);
        }
        Ok(Some(
            json!({"schema":"jetstreamer-epoch227-guarded-startup-v1",
            "unit":self.scope.unit,"producer_invocation_id":self.scope.invocation_id,
            "main_pid":self.scope.main_pid,"main_pid_start_ticks":startup.main_pid_start_ticks,"mount_namespace_inode":self.scope.mount_namespace_inode,
            "exec_main_start_monotonic_usec":startup.exec_main_start_monotonic_usec,
            "observed_monotonic_usec":now,"deadline_monotonic_usec":deadline}),
        ))
    }

    pub(super) fn home_usage(
        &self,
        root: &Path,
        maximum: u64,
    ) -> Result<super::root_budget::Observation> {
        // Same-device bind mounts can hide retained blocks from a directory walk.
        // The guard must see the unprojected backing tree throughout the census.
        let initial = guard_backing(root)?;
        ensure!(
            initial.backing() == self.home_run_root,
            "guard HOME backing directory changed"
        );
        let pin = (self.home_run_root.device, self.home_run_root.inode);
        let usage = super::root_budget::observe_pinned(root, maximum, Some(pin))?;
        ensure!(
            guard_backing(root)? == initial,
            "guard HOME backing changed during census"
        );
        Ok(usage)
    }

    pub(super) fn sample(&self, unit: &Unit) -> super::StorageSample {
        let result = observe(&self.scope, unit, Some(&self.home_run_root));
        let reason = match &result {
            Err(_) => Some("split-layout-observation-failed"),
            Ok(s) if self.scope.scratch_trip(s.scratch_used_bytes, self.maximum_scratch_used_bytes) => {
                Some("scratch-physical-budget")
            }
            Ok(s) if s.scratch_free_inodes < self.minimum_free_scratch_inodes => {
                Some("scratch-inode-floor")
            }
            _ => None,
        };
        let available = result.as_ref().ok().map(|s| s.home_available_bytes);
        let error = result.as_ref().err().map(|e| format!("{e:#}"));
        super::StorageSample {
            available,
            reason,
            split_evidence: Some(json!({"binding":self, "observation":result.ok(), "error":error})),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{BufRead, BufReader, Write};
    use std::process::{Command, Stdio};

    fn scope() -> Scope {
        Scope {
            schema: "jetstreamer-epoch227-split-layout-check-v1".into(),
            unit: "horizon-qualify-227-v1625-bounded-resource-fixture.service".into(),
            invocation_id: "a".repeat(32),
            main_pid: 123,
            mount_namespace_inode: 21,
            scratch: MountPin {
                device: libc::makedev(0, 88),
                inode: 1,
                mount_id: 82,
                unique_mount_id: 10082,
                birth: (1, 0),
            },
            home_output: MountPin {
                device: libc::makedev(259, 1),
                inode: 111,
                mount_id: 23,
                unique_mount_id: 10023,
                birth: (2, 0),
            },
        }
    }

    #[test]
    fn only_the_bound_producer_and_its_private_paths_match() {
        let mut s = scope();
        assert_eq!(
            s.root().unwrap(),
            Path::new(HOME).join(".jetstreamer-private/bounded-resource-227-v1625-fixture")
        );
        let mut u = Unit {
            load_state: "loaded".into(),
            invocation_id: s.invocation_id.clone(),
            active: "active".into(),
            sub: "running".into(),
            result: "success".into(),
            restarts: 0,
            restart_policy: "no".into(),
            kill_mode: "control-group".into(),
            delegated: false,
            cgroup: format!("/system.slice/{}", s.unit),
            pid: u64::from(s.main_pid),
        };
        s.bound_unit(&u).unwrap();
        u.pid += 1;
        assert!(s.bound_unit(&u).is_err());
        u.pid -= 1;
        u.invocation_id = "b".repeat(32);
        assert!(s.bound_unit(&u).is_err());
        u.invocation_id = s.invocation_id.clone();
        u.cgroup = "/system.slice/foreign.service".into();
        assert!(s.bound_unit(&u).is_err());
        s.unit = s.unit.replace("fixture", "../fixture");
        assert!(s.root().is_err());
        let mut s = scope();
        s.scratch.device = s.home_output.device;
        assert!(s.root().is_err());
    }

    #[test]
    fn scratch_and_home_use_distinct_bound_mounts() {
        let s = scope();
        let root = s.root().unwrap();
        let table = format!(
            "23 1 259:1 / {} rw - ext4 /dev/root rw\n82 23 0:88 / {}/scratch rw,nosuid,nodev - tmpfs fixture rw,noswap",
            root.display(),
            root.display()
        );
        let check = |v: &str| check_mountinfo(v, &root, &s.scratch, &s.home_output, false);
        check(&table).unwrap();
        for bad in [
            table.replace("rw,nosuid,nodev", "rw,nosuid,nodev,noexec"),
            table.replace("rw,nosuid", "ro,nosuid"),
            table.replace(",nodev", ""),
            table.replace(",nosuid", ""),
            table.replace(",noswap", ""),
            table.replace("0:88 /", "0:88 /slice"),
            table.replace("0:88", "0:89"),
            table.replace("82 23", "83 23"),
            table.replace("23 1 259:1", "24 1 259:1"),
            table.replace("rw - ext4", "ro - ext4"),
            table.replace("ext4 /dev/root", "tmpfs tmpfs"),
            format!(
                "{table}\n26 23 259:1 / {}/output/archive.jet rw - ext4 /dev/root rw",
                root.display()
            ),
            format!(
                "{table}\n26 82 0:88 / {}/scratch/overmount rw - tmpfs fixture rw,noswap",
                root.display()
            ),
            format!("{table}\n{table}"),
        ] {
            assert!(check(&bad).is_err(), "accepted {bad}");
        }
        let input = format!(
            "{table}\n25 23 259:1 /pkg {}/immutable ro - ext4 /dev/root rw",
            root.display()
        );
        let periodic = |v: &str| check_mountinfo(v, &root, &s.scratch, &s.home_output, true);
        periodic(&input).unwrap();
        assert!(periodic(&input.replace("immutable ro", "immutable rw")).is_err());
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn periodic_plan_requires_both_storage_budgets_the_exact_canary_and_one_owner() {
        let s = scope();
        let root = s.root().unwrap();
        let mut host = serde_json::to_value(s.home_output.backing()).unwrap();
        host["inode"] = json!(222);
        let p = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":s.unit,"invocation_id":s.invocation_id,
            "filesystem":HOME,"minimum_free_bytes":1,"worker_root":root,"maximum_worker_vmas":3_500_000,"maximum_root_physical_bytes":8192,
            "receipt_directory":"/private/receipts","bounded_canary":{"expected_uid":1000,"target_stop_intent":root.join("receipts/target-stop.json"),"maximum_drainage_seconds":120},
            "epoch227_split_storage":{"scope":s,"home_run_root":host,"maximum_scratch_used_bytes":8192,"minimum_free_scratch_inodes":100}});
        let validate = |v| super::super::validate_plan(&serde_json::from_value(v)?);
        validate(p.clone()).unwrap();
        for (field, invalid) in [
            (
                "/unit",
                json!("horizon-qualify-225-bounded-resource-fixture.service"),
            ),
            ("/epoch227_split_storage", json!(null)),
            (
                "/epoch227_split_storage/scope/unit",
                json!("horizon-qualify-227-v1625-bounded-resource-other.service"),
            ),
            (
                "/epoch227_split_storage/scope/invocation_id",
                json!("b".repeat(32)),
            ),
            ("/epoch227_split_storage/home_run_root/device", json!(0)),
            (
                "/epoch227_split_storage/home_run_root/inode",
                json!(s.home_output.inode),
            ),
            (
                "/epoch227_split_storage/maximum_scratch_used_bytes",
                json!(SCRATCH_BYTES),
            ),
            (
                "/epoch227_split_storage/minimum_free_scratch_inodes",
                json!(0),
            ),
            ("/maximum_root_physical_bytes", json!(null)),
            (
                "/worker_root",
                json!("/home/ubuntu/.jetstreamer-private/other"),
            ),
            ("/filesystem", json!("/")),
            ("/bounded_canary", json!(null)),
            ("/bounded_canary/expected_uid", json!(0)),
            ("/bounded_canary/maximum_drainage_seconds", json!(180)),
        ] {
            let mut mutated = p.clone();
            *mutated.pointer_mut(field).unwrap() = invalid;
            assert!(validate(mutated).is_err(), "accepted {field}");
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    fn check_natural_split_budget(unit: &str, root_leaf: &str, scratch: u64, trip: u64, home: u64) {
        let mut s = scope();
        s.unit = unit.into();
        let root = s.root().unwrap();
        assert_eq!(s.scratch_bytes(), scratch);
        assert!(!s.scratch_trip(trip - 1, trip));
        assert_eq!(s.scratch_trip(trip, trip), s.scratch96_229());
        assert!(s.scratch_trip(trip + 1, trip));
        assert_eq!(root, Path::new(HOME).join(".jetstreamer-private").join(root_leaf));
        let body = json!({
            "schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":s.unit,
            "invocation_id":s.invocation_id,"filesystem":HOME,"minimum_free_bytes":1,
            "worker_root":root,"maximum_worker_vmas":3_500_000,"maximum_root_physical_bytes":home,
            "receipt_directory":s.guard_receipts().map_or("/var/lib/jetstreamer/epoch229-compact-fixture", |(runtime, _)| runtime),
            "epoch227_split_storage":{
                "scope":s,"home_run_root":{"device":s.home_output.device,"inode":456,"birth":[1,2]},
                "maximum_scratch_used_bytes":trip,
                "minimum_free_scratch_inodes":1024,
                "startup":{"main_pid_start_ticks":12,"exec_main_start_monotonic_usec":1000,"maximum_seconds":120}
            }
        });
        let validate = |value: serde_json::Value| {
            let plan = serde_json::from_value(value).unwrap();
            super::super::validate_plan(&plan)
        };
        assert!(validate(body.clone()).is_ok());
        if trip == EPOCH229_SCRATCH96_TRIP_BYTES {
            for wrong in [72 << 30, trip - 1, trip + 1, scratch - (64 << 20)] {
                let mut changed = body.clone();
                changed["epoch227_split_storage"]["maximum_scratch_used_bytes"] = json!(wrong);
                assert!(validate(changed).is_err());
            }
        }
        if let Some((_, fixture_receipts)) = s.guard_receipts() {
            let mut fixture = body.clone();
            fixture["receipt_directory"] = json!(fixture_receipts);
            assert!(validate(fixture).is_ok());
            for (pointer, wrong) in [
                ("/receipt_directory", json!("/var/lib/jetstreamer/other-guard")),
                ("/epoch227_split_storage/maximum_scratch_used_bytes", json!(trip + 1)),
            ] {
                let mut changed = body.clone();
                *changed.pointer_mut(pointer).unwrap() = wrong;
                assert!(validate(changed).is_err(), "{pointer}");
            }
        }
        for (pointer, changed) in [
            ("/epoch227_split_storage", json!(null)),
            ("/epoch227_split_storage/startup", json!(null)),
            (
                "/epoch227_split_storage/maximum_scratch_used_bytes",
                json!(scratch),
            ),
            (
                "/maximum_root_physical_bytes",
                json!(home + 1),
            ),
        ] {
            let mut rejected = body.clone();
            *rejected.pointer_mut(pointer).unwrap() = changed;
            assert!(validate(rejected).is_err(), "{pointer}");
        }
        let mut canary = body;
        canary["bounded_canary"] = json!({
            "expected_uid":1000,"maximum_drainage_seconds":120,
            "target_stop_intent":root.join("receipts/target-stop.json"),
        });
        assert!(validate(canary).is_err());
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch264_split_requires_both_caps_and_the_exact_receipt_directory() {
        for (unit, root) in [
            (super::super::EPOCH264_SPLIT_UNIT, "qualification-264-114058310-split-v1"),
            (super::super::EPOCH264_SPLIT_FIXTURE_UNIT, "qualification-264-114058310-split-fixture-v1"),
            (super::super::EPOCH264_RETRY_SPLIT_UNIT, "qualification-264-114058310-split-v2"),
            (super::super::EPOCH264_RETRY_SPLIT_FIXTURE_UNIT, "qualification-264-114058310-split-fixture-v2"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH264_SCRATCH_BYTES,
                EPOCH264_SCRATCH_BYTES - (64 << 20),
                EPOCH264_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch264_larger_split_requires_both_caps_and_exact_receipt_directory() {
        for (unit, root) in [
            (super::super::EPOCH264_LARGER_SPLIT_UNIT, "qualification-264-114058310-split-v3"),
            (super::super::EPOCH264_LARGER_SPLIT_FIXTURE_UNIT, "qualification-264-114058310-split-fixture-v3"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH264_LARGER_SCRATCH_BYTES,
                EPOCH264_LARGER_SCRATCH_BYTES - (64 << 20),
                EPOCH264_LARGER_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch264_scratch384_split_requires_both_caps_and_exact_receipt_directory() {
        for (unit, root) in [
            (super::super::EPOCH264_SCRATCH384_SPLIT_UNIT, "qualification-264-114058310-split-v4"),
            (super::super::EPOCH264_SCRATCH384_SPLIT_FIXTURE_UNIT, "qualification-264-114058310-split-fixture-v4"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH264_SCRATCH384_BYTES,
                EPOCH264_SCRATCH384_BYTES - (64 << 20),
                EPOCH264_SCRATCH384_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch264_adjacent_split_requires_both_caps_and_exact_receipt_directory() {
        for (unit, root) in [
            (super::super::EPOCH264_ADJACENT_SPLIT_UNIT, "qualification-264-114065309-split-v1"),
            (super::super::EPOCH264_ADJACENT_SPLIT_FIXTURE_UNIT, "qualification-264-114065309-split-fixture-v1"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH264_SCRATCH384_BYTES,
                EPOCH264_SCRATCH384_BYTES - (64 << 20),
                EPOCH264_ADJACENT_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch264_oom_retry_requires_320_gib_and_the_exact_receipt_directory() {
        for (unit, root) in [
            (super::super::EPOCH264_114079612_OOM_RETRY_UNIT, "qualification-264-114079612-retained-split-v2"),
            (super::super::EPOCH264_114079612_OOM_RETRY_FIXTURE_UNIT, "qualification-264-114079612-retained-split-fixture-v2"),
        ] {
            check_natural_split_budget(unit, root, 320 << 30, (320 << 30) - (64 << 20), EPOCH264_RETAINED_HOME_BYTES);
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch264_retained_split_requires_both_caps_and_exact_receipt_directory() {
        for (unit, root) in [
            (super::super::EPOCH264_RETAINED_SPLIT_UNIT, "qualification-264-114072666-retained-split-v1"),
            (super::super::EPOCH264_RETAINED_SPLIT_FIXTURE_UNIT, "qualification-264-114072666-retained-split-fixture-v1"),
            (super::super::EPOCH264_114079612_RETAINED_SPLIT_UNIT, "qualification-264-114079612-retained-split-v1"),
            (super::super::EPOCH264_114079612_RETAINED_SPLIT_FIXTURE_UNIT, "qualification-264-114079612-retained-split-fixture-v1"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH264_RETAINED_SCRATCH_BYTES,
                EPOCH264_RETAINED_SCRATCH_BYTES - (64 << 20),
                EPOCH264_RETAINED_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch296_retained_split_requires_the_exact_unit_and_both_caps() {
        for (unit, root) in [
            (super::super::EPOCH296_RETAINED_SPLIT_UNIT, "qualification-296-retained-128245311-split-v1"),
            (super::super::EPOCH296_RETAINED_SPLIT_FIXTURE_UNIT, "qualification-296-retained-128245311-split-fixture-v1"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH296_RETAINED_SCRATCH_BYTES,
                EPOCH296_RETAINED_SCRATCH_BYTES - (64 << 20),
                EPOCH296_RETAINED_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn direct_epoch296_split_requires_both_caps_and_exact_receipts() {
        for (unit, root) in [
            (
                super::super::EPOCH296_128273877_SPLIT_UNIT,
                "qualification-296-direct-128273877-split-v1",
            ),
            (
                super::super::EPOCH296_128273877_SPLIT_FIXTURE_UNIT,
                "qualification-296-direct-128273877-split-fixture-v1",
            ),
            (
                super::super::EPOCH296_128287189_SPLIT_UNIT,
                "qualification-296-direct-128287189-split-v1",
            ),
            (
                super::super::EPOCH296_128287189_SPLIT_FIXTURE_UNIT,
                "qualification-296-direct-128287189-split-fixture-v1",
            ),
            (
                super::super::EPOCH296_128301969_SPLIT_UNIT,
                "qualification-296-direct-128301969-split-v1",
            ),
            (
                super::super::EPOCH296_128301969_SPLIT_FIXTURE_UNIT,
                "qualification-296-direct-128301969-split-fixture-v1",
            ),
            (
                super::super::EPOCH296_128311552_SPLIT_UNIT,
                "qualification-296-direct-128311552-split-v1",
            ),
            (
                super::super::EPOCH296_128311552_SPLIT_RETRY_UNIT,
                "qualification-296-direct-128311552-split-v2",
            ),
            (
                super::super::EPOCH296_128311552_SPLIT_RETRY_FIXTURE_UNIT,
                "qualification-296-direct-128311552-split-fixture-v2",
            ),
            (
                super::super::EPOCH296_128311552_SPLIT_FIXTURE_UNIT,
                "qualification-296-direct-128311552-split-fixture-v1",
            ),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH296_128273877_SCRATCH_BYTES,
                EPOCH296_128273877_SCRATCH_BYTES - (64 << 20),
                EPOCH296_128273877_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch296_128258593_requires_the_larger_exact_caps() {
        for (unit, root) in [
            (super::super::EPOCH296_128258593_SPLIT_UNIT, "qualification-296-retained-128258593-split-v1"),
            (super::super::EPOCH296_128258593_SPLIT_FIXTURE_UNIT, "qualification-296-retained-128258593-split-fixture-v1"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH296_128258593_SCRATCH_BYTES,
                EPOCH296_128258593_SCRATCH_BYTES - (64 << 20),
                EPOCH296_128258593_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch229_requires_its_smaller_mount_and_natural_completion() {
        check_natural_split_budget(
            "horizon-qualify-229-hourly-compact-fixture.service",
            "qualification-229-hourly-compact-fixture",
            EPOCH229_SCRATCH_BYTES,
            EPOCH229_SCRATCH_BYTES - (64 << 20),
            EPOCH229_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch229_scratch96_requires_its_own_root_and_exact_94_gib_trip() {
        for (unit, root) in [
            (EPOCH229_SCRATCH96_UNIT, "qualification-229-hourly-compact-transaction-demotion-98944218-scratch96-v1"),
            (EPOCH229_SCRATCH96_FIXTURE_UNIT, "qualification-229-hourly-compact-transaction-demotion-98944218-scratch96-fixture-v1"),
        ] {
            check_natural_split_budget(unit, root, 96 << 30, 94 << 30, EPOCH229_HOME_BYTES);
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_checkpoint_requires_its_exact_mount_and_natural_completion() {
        for (unit, root) in [
            (super::super::EPOCH227_CHECKPOINT_UNIT, "qualification-227-v1625-98095759-v1"),
            (super::super::EPOCH227_EXTENSION_UNIT, "qualification-227-v1625-98103492-v1"),
            (super::super::EPOCH227_EXTENSION_REPAIR_UNIT, "qualification-227-v1625-98103492-repair-v1"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH227_CHECKPOINT_SCRATCH_BYTES,
                EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
                EPOCH227_CHECKPOINT_HOME_BYTES,
            );
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_next_checkpoint_requires_its_separately_sized_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_NEXT_UNIT,
            "qualification-227-v1625-98111185-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_NEXT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_following_checkpoint_keeps_its_own_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_FOLLOWING_UNIT,
            "qualification-227-v1625-98118328-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_FOLLOWING_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98125998_checkpoint_keeps_its_own_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98125998_UNIT,
            "qualification-227-v1625-98125998-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_98125998_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98133478_checkpoint_keeps_its_own_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98133478_UNIT,
            "qualification-227-v1625-98133478-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_98133478_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98148166_checkpoint_uses_the_adjacent_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98148166_UNIT,
            "qualification-227-v1625-98148166-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_ADJACENT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98155903_checkpoint_uses_the_adjacent_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98155903_UNIT,
            "qualification-227-v1625-98155903-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_ADJACENT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98163407_checkpoint_uses_the_adjacent_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98163407_UNIT,
            "qualification-227-v1625-98163407-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_ADJACENT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98170549_checkpoint_uses_the_retained_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98170549_UNIT,
            "qualification-227-v1625-98170549-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_CHECKPOINT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98178132_checkpoint_uses_the_retained_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98178132_UNIT,
            "qualification-227-v1625-98178132-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_CHECKPOINT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98186081_checkpoint_uses_the_retained_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98186081_UNIT,
            "qualification-227-v1625-98186081-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_CHECKPOINT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98193743_checkpoint_uses_the_retained_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98193743_UNIT,
            "qualification-227-v1625-98193743-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_CHECKPOINT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98217355_checkpoint_uses_the_adjacent_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98217355_UNIT,
            "qualification-227-v1625-98217355-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_98217355_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98233224_retained_checkpoint_uses_its_exact_mount_and_ceiling() {
        check_natural_split_budget(
            super::super::EPOCH227_98233224_RETAINED_UNIT,
            "qualification-227-v1625-retained-98233224-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_98217355_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98241655_retained_checkpoint_uses_its_exact_mount_and_ceiling() {
        check_natural_split_budget(
            super::super::EPOCH227_98241655_RETAINED_UNIT,
            "qualification-227-v1625-retained-98241655-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_98241655_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98249569_retained_checkpoint_uses_its_exact_mount_and_ceiling() {
        check_natural_split_budget(
            super::super::EPOCH227_98249569_RETAINED_UNIT,
            "qualification-227-v1625-retained-98249569-v1",
            EPOCH227_98249569_SCRATCH_BYTES,
            EPOCH227_98249569_SCRATCH_BYTES - (64 << 20),
            EPOCH227_98249569_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98249569_rejects_foreign_identity_storage_and_startup_bindings() {
        let mut s = scope();
        s.unit = super::super::EPOCH227_98249569_RETAINED_UNIT.into();
        let root = s.root().unwrap();
        let (receipts, fixture) = s.guard_receipts().unwrap();
        assert_eq!(receipts, "/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-production-v1/guard-receipts");
        assert_eq!(fixture, "/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-startup-fixture-v1/guard-receipts");
        let body = json!({
            "schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":s.unit,
            "invocation_id":s.invocation_id,"filesystem":HOME,"minimum_free_bytes":1,
            "worker_root":root,"maximum_worker_vmas":3_500_000,
            "maximum_root_physical_bytes":EPOCH227_98249569_HOME_BYTES,
            "receipt_directory":receipts,
            "epoch227_split_storage":{
                "scope":s,"home_run_root":{"device":s.home_output.device,"inode":456,"birth":[1,2]},
                "maximum_scratch_used_bytes":EPOCH227_98249569_SCRATCH_BYTES - (64 << 20),
                "minimum_free_scratch_inodes":1024,
                "startup":{"main_pid_start_ticks":12,"exec_main_start_monotonic_usec":1000,"maximum_seconds":120}
            }
        });
        let validate = |value: serde_json::Value| {
            let plan = serde_json::from_value(value).unwrap();
            super::super::validate_plan(&plan)
        };
        validate(body.clone()).unwrap();
        let mut fixture_body = body.clone();
        fixture_body["receipt_directory"] = json!(fixture);
        validate(fixture_body).unwrap();
        for (pointer, bad) in [
            ("/unit", json!(super::super::EPOCH227_98241655_RETAINED_UNIT)),
            ("/worker_root", json!("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1")),
            ("/receipt_directory", json!("/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-production-v1/guard-receipts")),
            ("/invocation_id", json!("b".repeat(32))),
            ("/filesystem", json!("/")),
            ("/maximum_root_physical_bytes", json!(EPOCH227_98241655_HOME_BYTES)),
            ("/maximum_root_physical_bytes", json!(EPOCH227_98249569_HOME_BYTES + 1)),
            ("/maximum_worker_vmas", json!(3_500_001)),
            ("/epoch227_split_storage/scope/unit", json!(super::super::EPOCH227_98241655_RETAINED_UNIT)),
            ("/epoch227_split_storage/scope/main_pid", json!(0)),
            ("/epoch227_split_storage/scope/mount_namespace_inode", json!(0)),
            ("/epoch227_split_storage/scope/invocation_id", json!("b".repeat(32))),
            ("/epoch227_split_storage/home_run_root/device", json!(0)),
            ("/epoch227_split_storage/home_run_root/inode", json!(s.home_output.inode)),
            ("/epoch227_split_storage/maximum_scratch_used_bytes", json!(EPOCH227_98249569_SCRATCH_BYTES)),
            ("/epoch227_split_storage/maximum_scratch_used_bytes", json!(EPOCH227_98249569_SCRATCH_BYTES - (64 << 20) - 1)),
            ("/epoch227_split_storage/minimum_free_scratch_inodes", json!(0)),
            ("/epoch227_split_storage/startup", json!(null)),
            ("/epoch227_split_storage/startup/main_pid_start_ticks", json!(0)),
            ("/epoch227_split_storage/startup/exec_main_start_monotonic_usec", json!(0)),
            ("/epoch227_split_storage/startup/maximum_seconds", json!(121)),
        ] {
            let mut altered = body.clone();
            *altered.pointer_mut(pointer).unwrap() = bad;
            assert!(validate(altered).is_err(), "accepted {pointer}");
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98257605_retained_checkpoint_uses_its_exact_mount_and_ceiling() {
        check_natural_split_budget(
            super::super::EPOCH227_98257605_RETAINED_UNIT,
            "qualification-227-v1625-retained-98257605-v1",
            EPOCH227_98249569_SCRATCH_BYTES,
            EPOCH227_98249569_SCRATCH_BYTES - (64 << 20),
            EPOCH227_98249569_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98257605_rejects_foreign_identity_storage_and_startup_bindings() {
        let mut s = scope();
        s.unit = super::super::EPOCH227_98257605_RETAINED_UNIT.into();
        let root = s.root().unwrap();
        let (receipts, fixture) = s.guard_receipts().unwrap();
        assert_eq!(receipts, "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-production-v1/guard-receipts");
        assert_eq!(fixture, "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-startup-fixture-v1/guard-receipts");
        let body = json!({
            "schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":s.unit,
            "invocation_id":s.invocation_id,"filesystem":HOME,"minimum_free_bytes":1,
            "worker_root":root,"maximum_worker_vmas":3_500_000,
            "maximum_root_physical_bytes":EPOCH227_98249569_HOME_BYTES,
            "receipt_directory":receipts,
            "epoch227_split_storage":{
                "scope":s,"home_run_root":{"device":s.home_output.device,"inode":456,"birth":[1,2]},
                "maximum_scratch_used_bytes":EPOCH227_98249569_SCRATCH_BYTES - (64 << 20),
                "minimum_free_scratch_inodes":1024,
                "startup":{"main_pid_start_ticks":12,"exec_main_start_monotonic_usec":1000,"maximum_seconds":120}
            }
        });
        let validate = |value: serde_json::Value| {
            let plan = serde_json::from_value(value).unwrap();
            super::super::validate_plan(&plan)
        };
        validate(body.clone()).unwrap();
        let mut fixture_body = body.clone();
        fixture_body["receipt_directory"] = json!(fixture);
        validate(fixture_body).unwrap();
        for (pointer, bad) in [
            ("/unit", json!(super::super::EPOCH227_98241655_RETAINED_UNIT)),
            ("/worker_root", json!("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1")),
            ("/receipt_directory", json!("/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-production-v1/guard-receipts")),
            ("/invocation_id", json!("b".repeat(32))),
            ("/filesystem", json!("/")),
            ("/maximum_root_physical_bytes", json!(EPOCH227_98241655_HOME_BYTES)),
            ("/maximum_root_physical_bytes", json!(EPOCH227_98249569_HOME_BYTES + 1)),
            ("/maximum_worker_vmas", json!(3_500_001)),
            ("/epoch227_split_storage/scope/unit", json!(super::super::EPOCH227_98241655_RETAINED_UNIT)),
            ("/epoch227_split_storage/scope/main_pid", json!(0)),
            ("/epoch227_split_storage/scope/mount_namespace_inode", json!(0)),
            ("/epoch227_split_storage/scope/invocation_id", json!("b".repeat(32))),
            ("/epoch227_split_storage/home_run_root/device", json!(0)),
            ("/epoch227_split_storage/home_run_root/inode", json!(s.home_output.inode)),
            ("/epoch227_split_storage/maximum_scratch_used_bytes", json!(EPOCH227_98249569_SCRATCH_BYTES)),
            ("/epoch227_split_storage/maximum_scratch_used_bytes", json!(EPOCH227_98249569_SCRATCH_BYTES - (64 << 20) - 1)),
            ("/epoch227_split_storage/minimum_free_scratch_inodes", json!(0)),
            ("/epoch227_split_storage/startup", json!(null)),
            ("/epoch227_split_storage/startup/main_pid_start_ticks", json!(0)),
            ("/epoch227_split_storage/startup/exec_main_start_monotonic_usec", json!(0)),
            ("/epoch227_split_storage/startup/maximum_seconds", json!(121)),
        ] {
            let mut altered = body.clone();
            *altered.pointer_mut(pointer).unwrap() = bad;
            assert!(validate(altered).is_err(), "accepted {pointer}");
        }
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98225281_checkpoint_uses_the_adjacent_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98225281_UNIT,
            "qualification-227-v1625-98225281-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_98217355_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98201772_checkpoint_uses_the_retained_archive_budget() {
        check_natural_split_budget(
            super::super::EPOCH227_98201772_UNIT,
            "qualification-227-v1625-98201772-v1",
            EPOCH227_CHECKPOINT_SCRATCH_BYTES,
            EPOCH227_CHECKPOINT_SCRATCH_BYTES - (64 << 20),
            EPOCH227_NEXT_HOME_BYTES,
        );
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch230_adjacent_checkpoint_uses_the_exact_split_budget() {
        check_natural_split_budget(
            super::super::EPOCH230_ADJACENT_UNIT,
            "qualification-230-adjacent-99587581-split-v1",
            EPOCH230_ADJACENT_SCRATCH_BYTES,
            EPOCH230_ADJACENT_SCRATCH_BYTES - (64 << 20),
            EPOCH230_ADJACENT_HOME_BYTES,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99595323_UNIT,
            "qualification-230-adjacent-99595323-split-v1",
            SCRATCH_BYTES,
            SCRATCH_BYTES - (64 << 20),
            EPOCH230_ADJACENT_HOME_BYTES,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99603083_UNIT,
            "qualification-230-adjacent-99603083-split-v1",
            SCRATCH_BYTES,
            SCRATCH_BYTES - (64 << 20),
            EPOCH230_ADJACENT_HOME_BYTES,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99610874_UNIT,
            "qualification-230-adjacent-99610874-split-v1",
            SCRATCH_BYTES,
            SCRATCH_BYTES - (64 << 20),
            EPOCH230_ADJACENT_HOME_BYTES,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99610874_TRACE_UNIT,
            "qualification-230-adjacent-99610874-trace-split-v1",
            SCRATCH_BYTES,
            SCRATCH_BYTES - (64 << 20),
            EPOCH230_99610874_TRACE_HOME_BYTES,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99610874_REPAIR_UNIT,
            "qualification-230-adjacent-99610874-repair-split-v1",
            SCRATCH_BYTES,
            SCRATCH_BYTES - (64 << 20),
            EPOCH230_99610874_TRACE_HOME_BYTES,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99610874_COLD_CURSOR_RETRY_UNIT,
            "qualification-230-adjacent-99610874-cold-cursor-retry-split-v2",
            SCRATCH_BYTES,
            SCRATCH_BYTES - (64 << 20),
            EPOCH230_99610874_TRACE_HOME_BYTES,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99610874_SCRATCH_RETRY_UNIT,
            "qualification-230-adjacent-99610874-scratch-retry-split-v3",
            112 << 30,
            (112 << 30) - (64 << 20),
            EPOCH230_99610874_TRACE_HOME_BYTES,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99610874_SCRATCH_RETRY_V4_UNIT,
            "qualification-230-adjacent-99610874-scratch-retry-split-v4",
            154_618_822_656,
            154_551_713_792,
            4_294_967_296,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99618434_RETAINED_UNIT,
            "qualification-230-retained-99618434-split-v1",
            256 << 30,
            (256 << 30) - (64 << 20),
            8 << 30,
        );
        check_natural_split_budget(
            super::super::EPOCH230_99618434_RETAINED_FIXTURE_UNIT,
            "qualification-230-retained-99618434-split-fixture-v1",
            256 << 30,
            (256 << 30) - (64 << 20),
            8 << 30,
        );
        for (unit, root) in [
            (super::super::EPOCH230_99625903_RETAINED_UNIT, "qualification-230-retained-99625903-split-v1"),
            (super::super::EPOCH230_99625903_RETAINED_FIXTURE_UNIT, "qualification-230-retained-99625903-split-fixture-v1"),
        ] {
            check_natural_split_budget(
                unit,
                root,
                EPOCH230_99625903_RETAINED_SCRATCH_BYTES,
                EPOCH230_99625903_RETAINED_SCRATCH_BYTES - (64 << 20),
                EPOCH230_99625903_RETAINED_HOME_BYTES,
            );
        }
    }

    #[test]
    fn transaction_demotion_has_one_exact_guarded_root() {
        let mut s = scope();
        s.unit = "horizon-qualify-229-hourly-compact-transaction-demotion-v1.service".into();
        assert_eq!(s.root().unwrap(), Path::new(HOME)
            .join(".jetstreamer-private/qualification-229-hourly-transaction-demotion-v1"));
        assert_eq!(s.scratch_bytes(), 72 << 30);
        s.unit = "horizon-qualify-229-hourly-compact-transaction-demotion-98947808-v1.service".into();
        assert_eq!(s.root().unwrap(), Path::new(HOME)
            .join(".jetstreamer-private/qualification-229-hourly-transaction-demotion-98947808-v1"));
        assert_eq!(s.scratch_bytes(), 72 << 30);
        s.unit = "horizon-qualify-229-hourly-compact-transaction-demotion-98947808-v2.service".into();
        assert_eq!(s.root().unwrap(), Path::new(HOME)
            .join(".jetstreamer-private/qualification-229-hourly-transaction-demotion-98947808-v2"));
        assert_eq!(s.scratch_bytes(), 72 << 30);
        s.unit = "horizon-qualify-229-hourly-compact-transaction-demotion-v2.service".into();
        assert_eq!(s.root().unwrap(), Path::new(HOME)
            .join(".jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-v2"));
    }

    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn startup_deadline_is_fixed_to_the_systemd_main_start() {
        let mut start = Startup {
            main_pid_start_ticks: 123,
            exec_main_start_monotonic_usec: 17_000_000,
            maximum_seconds: 1,
        };
        assert_eq!(start.deadline().unwrap(), 18_000_000);
        start.maximum_seconds = 120;
        assert_eq!(start.deadline().unwrap(), 137_000_000);
        for duration in [0, 121, u64::MAX] {
            start.maximum_seconds = duration;
            assert!(start.deadline().is_err());
        }
        start.maximum_seconds = 120;
        start.exec_main_start_monotonic_usec = u64::MAX;
        assert!(start.deadline().is_err());
        start.exec_main_start_monotonic_usec = 0;
        assert!(start.deadline().is_err());
        start.exec_main_start_monotonic_usec = 1;
        start.main_pid_start_ticks = 0;
        assert!(start.deadline().is_err());
    }

    #[test]
    #[ignore = "creates a 1 MiB tmpfs inside a short-lived private mount namespace; requires root"]
    fn producer_namespace_descriptor_and_replacement_fixture() -> Result<()> {
        let temp = tempfile::Builder::new()
            .prefix("epoch227-mount-fixture-")
            .tempdir_in(Path::new(HOME).join(".jetstreamer-private"))?;
        let root = temp.path();
        let scratch = root.join("scratch");
        let output = root.join("output");
        fs::create_dir(&scratch)?;
        fs::create_dir(&output)?;
        std::os::unix::fs::chown(&output, Some(1000), Some(1000))?;
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(&output, fs::Permissions::from_mode(0o700))?;
        let script = r#"
            mount_scratch() {
                mount -t tmpfs -o size=1M,nr_inodes=128,uid=1000,gid=1000,mode=0700,exec,noswap,nodev,nosuid tmpfs "$1"
            }
            mount_scratch "$1"
            echo ready
            read -r command || exit 0
            test "$command" = replace
            umount "$1"
            mount_scratch "$1"
            echo replaced
            read -r command || exit 0
        "#;
        let mut child = Command::new("unshare")
            .args([
                "--mount",
                "--propagation",
                "private",
                "--",
                "timeout",
                "15s",
                "sh",
                "-ceu",
                script,
                "fixture",
            ])
            .arg(&scratch)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?;
        let mut ready = BufReader::new(child.stdout.take().context("fixture stdout")?).lines();
        ensure!(
            ready.next().transpose()?.as_deref() == Some("ready"),
            "fixture mount failed"
        );
        let process = File::open(format!("/proc/{}", child.id()))?;
        let proc_dir = PathBuf::from(format!("/proc/self/fd/{}", process.as_raw_fd()));
        let ns = fs::metadata(proc_dir.join("ns/mnt"))?.ino();
        ensure!(
            ns != fs::metadata("/proc/self/ns/mnt")?.ino(),
            "fixture did not isolate its mount namespace"
        );
        let producer = under(File::open(proc_dir.join("root"))?, root.strip_prefix("/")?)?;
        let mut s = scope();
        s.scratch = descriptor_pin(&under(producer.try_clone()?, Path::new("scratch"))?)?;
        s.home_output = descriptor_pin(&under(producer, Path::new("output"))?)?;
        s.mount_namespace_inode = ns;
        ensure!(
            fs::metadata(&scratch)?.dev() == s.home_output.device,
            "fixture mount escaped to the host"
        );
        let sample = inspect(&proc_dir, root, &s, 1 << 20, 128, None)?;
        assert!(
            sample.scratch_used_bytes <= 4096
                && (1..=128).contains(&sample.scratch_free_inodes)
                && sample.home_available_bytes > 0
        );
        assert!(inspect(&proc_dir, root, &s, SCRATCH_BYTES, SCRATCH_INODES, None).is_err());
        assert!(inspect(&proc_dir, root, &s, 1 << 20, 127, None).is_err());
        s.home_output.inode += 1;
        assert!(inspect(&proc_dir, root, &s, 1 << 20, 128, None).is_err());
        s.home_output.inode -= 1;
        s.mount_namespace_inode += 1;
        assert!(inspect(&proc_dir, root, &s, 1 << 20, 128, None).is_err());
        s.mount_namespace_inode = ns;
        writeln!(child.stdin.as_mut().context("fixture stdin")?, "replace")?;
        ensure!(
            ready.next().transpose()?.as_deref() == Some("replaced"),
            "fixture replacement failed"
        );
        let after = descriptor_pin(&under(
            File::open(proc_dir.join("root"))?,
            scratch.strip_prefix("/")?,
        )?)?;
        assert_ne!(after.unique_mount_id, s.scratch.unique_mount_id);
        eprintln!(
            "private fixture scratch mount before={:?} after={:?}",
            s.scratch, after
        );
        let error = inspect(&proc_dir, root, &s, 1 << 20, 128, None).unwrap_err();
        assert!(error.to_string().contains("descriptor changed"));
        drop(child.stdin.take());
        ensure!(child.wait()?.success(), "fixture process failed");
        Ok(())
    }
}
