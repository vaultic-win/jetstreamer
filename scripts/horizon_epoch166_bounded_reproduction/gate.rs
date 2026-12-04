//! Hold a bounded replay until its invocation passes the native guard and capacity checks.
use std::{
    env, fs, io,
    os::unix::{fs::MetadataExt, process::CommandExt},
    path::Path,
    process::Command,
    thread,
    time::{Duration, Instant},
};

#[cfg(not(any(
    epoch170_suffix,
    epoch170_continuation,
    epoch140_suffix,
    epoch141_first_hourly,
    epoch141_third_hourly,
    epoch143_first_hourly,
    epoch143_second_hourly,
    epoch143_third_hourly,
    epoch143_fourth_hourly,
    epoch143_fifth_hourly,
    epoch143_sixth_hourly,
    epoch143_seventh_hourly,
    epoch143_eighth_hourly,
    epoch143_ninth_hourly,
    epoch143_tenth_hourly,
    epoch143_eleventh_hourly,
    epoch143_twelfth_hourly,
    epoch143_thirteenth_hourly,
    epoch143_fourteenth_hourly,
    epoch143_fifteenth_hourly,
    epoch143_sixteenth_hourly,
    epoch143_seventeenth_hourly,
    epoch143_eighteenth_hourly,
    epoch143_nineteenth_hourly,
    epoch143_twentieth_hourly,
    epoch143_twentyfirst_hourly,
    epoch162_second_hourly,
    epoch162_third_hourly,
    epoch162_fourth_hourly,
    epoch162_fifth_hourly,
    epoch162_sixth_hourly,
    epoch162_seventh_hourly,
    epoch162_eighth_hourly,
    epoch162_ninth_hourly,
    epoch162_tenth_hourly,
    epoch162_eleventh_hourly,
    epoch162_twelfth_hourly,
    epoch162_thirteenth_hourly,
    epoch162_fourteenth_hourly,
    epoch162_fifteenth_hourly,
    epoch162_sixteenth_hourly,
    epoch162_seventeenth_hourly,
    epoch162_eighteenth_hourly,
    epoch162_nineteenth_hourly,
    epoch162_twentieth_hourly,
    epoch162_twentyfirst_hourly,
    epoch162_twentysecond_hourly,
    epoch162_twentythird_hourly,
    epoch162_twentyfourth_hourly,
    epoch162_twentyfifth_hourly,
    epoch162_twentysixth_hourly,
    epoch162_twentyseventh_hourly,
    epoch162_twentyeighth_hourly,
    epoch162_twentyninth_hourly,
    epoch162_thirtieth_hourly,
    epoch162_thirtyfirst_hourly,
    epoch162_thirtysecond_hourly,
    epoch162_thirtythird_hourly,
    epoch162_thirtyfourth_hourly,
    epoch162_thirtyfifth_hourly,
    epoch162_thirtysixth_hourly,
    epoch162_thirtyseventh_hourly,
    epoch162_thirtyeighth_hourly,
    epoch169_following_hourly
)))]
#[cfg(not(epoch166_capture_repair))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str =
        "horizon-qualify-166-write-version-reproduction-20261124-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-write-version-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-write-version-20261124-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-71998051-6GepGUiRjT1G4UpKJKDbCahrzyTeZLPqgZzw7g9td7jm.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_004_310;
}
#[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-write-capture-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-write-capture-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-write-capture-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-71998051-6GepGUiRjT1G4UpKJKDbCahrzyTeZLPqgZzw7g9td7jm.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_004_310;
}

#[cfg(all(epoch166_next_checkpoint, not(epoch166_capture_repair)))]
compile_error!("the next epoch 166 checkpoint requires the verified capture worker");

#[cfg(all(epoch166_following_checkpoint, not(epoch166_next_checkpoint)))]
compile_error!("the following epoch 166 checkpoint requires the existing private checkpoint route");

#[cfg(all(epoch166_after_72016542, not(epoch166_following_checkpoint)))]
compile_error!("the epoch 166 continuation from 72016542 requires the following checkpoint route");

#[cfg(all(epoch166_after_72022913, not(epoch166_after_72016542)))]
compile_error!("the epoch 166 continuation from 72022913 requires the 72016542 route");

#[cfg(all(epoch166_after_72029823, not(epoch166_after_72022913)))]
compile_error!("the epoch 166 continuation from 72029823 requires the 72022913 route");

#[cfg(all(epoch166_after_72036831, not(epoch166_after_72029823)))]
compile_error!("the epoch 166 continuation from 72036831 requires the 72029823 route");

#[cfg(all(epoch166_after_72043593, not(epoch166_after_72036831)))]
compile_error!("the epoch 166 continuation from 72043593 requires the 72036831 route");

#[cfg(all(epoch166_after_72050466, not(epoch166_after_72043593)))]
compile_error!("the epoch 166 continuation from 72050466 requires the 72043593 route");

#[cfg(all(epoch166_after_72057246, not(epoch166_after_72050466)))]
compile_error!("the epoch 166 continuation from 72057246 requires the 72050466 route");

#[cfg(all(epoch166_after_72064215, not(epoch166_after_72057246)))]
compile_error!("the epoch 166 continuation from 72064215 requires the 72057246 route");

#[cfg(all(epoch166_capture_repair, epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72004310-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72004310-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72004310-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72004310-CSJ8EtuiTMeYbVcQDxvAcwo9Ni3w2i8jfj5x6nyUbW65.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_010_490;
}

#[cfg(all(epoch166_capture_repair, epoch166_following_checkpoint, not(epoch166_after_72016542)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72010490-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72010490-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72010490-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72010490-37rXMaXQX4yCKSPma35kNZouGMkum7p5wXLqBhFZJYF7.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_016_542;
}

#[cfg(all(epoch166_capture_repair, epoch166_after_72016542, not(epoch166_after_72022913)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72016542-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72016542-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72016542-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72016542-5w6dSf2pE7857uDnC6S2j4itqeEnStzYCAAtZyXP3UvX.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_022_913;
}

#[cfg(all(epoch166_capture_repair, epoch166_after_72022913, not(epoch166_after_72029823)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72022913-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72022913-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72022913-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72022913-94DFE8QKBWEYBkbXBRZ3NsJ2Gsoxjbn4TnpyDDAtR3BZ.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_029_823;
}

#[cfg(all(epoch166_capture_repair, epoch166_after_72029823, not(epoch166_after_72036831)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72029823-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72029823-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72029823-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72029823-2TPSu5vDiBzr6q5XC7edJiEpdkNKBN8jznDnLYQ91KHd.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_036_831;
}

#[cfg(all(epoch166_capture_repair, epoch166_after_72036831, not(epoch166_after_72043593)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72036831-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72036831-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72036831-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72036831-eFydCdHVDf8NZtfpndqjXri48jJfMzc3dpVw85YzTpa.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_043_593;
}

#[cfg(all(epoch166_capture_repair, epoch166_after_72043593, not(epoch166_after_72050466)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72043593-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72043593-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72043593-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72043593-sjRcCrWRSpjnP6Q2PBaxt8UvJkBfFWV4VZPEvtgEu2V.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_050_466;
}

#[cfg(all(epoch166_capture_repair, epoch166_after_72050466, not(epoch166_after_72057246)))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72050466-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72050466-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72050466-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72050466-98YtnJmBsY51zZ4ii3UzvqztR88fdiEMJ15jY9kXCZtb.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_057_246;
}

#[cfg(all(epoch166_capture_repair, epoch166_after_72057246))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72057246-20261204-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72057246-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72057246-20261204-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72057246-4WRzdr2iFbcrcp3STC3UmCGYRjYPXRFxjWie6Ygax1oQ.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_064_215;
}
#[cfg(all(epoch166_capture_repair, epoch166_after_72064215))]
mod route {
    pub(super) const EPOCH: u64 = 166;
    pub(super) const UNIT: &str = "horizon-qualify-166-from-72064215-20261204-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-166-from-72064215-v1";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-from-72064215-20261204-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-72064215-7JszP3xMXvkVoEYCdUVB1ddbr8WzECn16QRhcWTsYcyk.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 72_070_826;
}

#[cfg(epoch166_capture_repair)]
mod capture_gate;

#[cfg(any(all(any(epoch162_second_retry,epoch162_second_reserved), not(epoch162_second_hourly)), all(epoch162_second_retry,epoch162_second_reserved)))]
compile_error!("the 162 second-interval retry requires its bounded hourly route");
#[cfg(epoch162_second_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    #[cfg(epoch162_second_reserved)]
    pub(super) const UNIT: &str = "horizon-qualify-162-second-replay-20261128-v3.service";
    #[cfg(epoch162_second_reserved)]
    pub(super) const ALIAS: &str = "/run/horizon-162-second-replay-v3";
    #[cfg(epoch162_second_reserved)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-second-replay-20261128-v3";
    #[cfg(not(any(epoch162_second_retry,epoch162_second_reserved)))]
    pub(super) const UNIT: &str = "horizon-qualify-162-second-replay-20261128-v1.service";
    #[cfg(epoch162_second_retry)]
    pub(super) const UNIT: &str = "horizon-qualify-162-second-replay-20261128-v2.service";
    #[cfg(not(any(epoch162_second_retry,epoch162_second_reserved)))]
    pub(super) const ALIAS: &str = "/run/horizon-162-second-replay-v1";
    #[cfg(epoch162_second_retry)]
    pub(super) const ALIAS: &str = "/run/horizon-162-second-replay-v2";
    #[cfg(not(any(epoch162_second_retry,epoch162_second_reserved)))]
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch162-second-replay-20261128-v1";
    #[cfg(epoch162_second_retry)]
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch162-second-replay-20261128-v2";
    pub(super) const SNAPSHOT: &str =
        "snapshot-69991076-H5hYSmFbbrjDMXyakVgeaDseLNC4t6NEYgsuJ8SYnE8F.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 69_998_119;
}
#[cfg(epoch162_third_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-third-replay-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-third-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-third-replay-20261128-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-69998119-Cmbv2avQ6y6D56iiii81s5Yk7tTBtPnH13G6di6DTCrd.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_004_937;
}
#[cfg(epoch162_fourth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-fourth-replay-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-fourth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-fourth-replay-20261128-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70004937-BVgorPzTqjU93J25eC7AxY4H16eC16mVeUdKPS191vBj.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_011_988;
}
#[cfg(epoch162_sixth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-sixth-replay-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-sixth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-sixth-replay-20261128-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70019040-DY9btXjTYZxTpmgmLZUkBhYXXqoGJzF1Ah1sUjMj44gn.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_025_974;
}
#[cfg(epoch162_seventh_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-seventh-replay-20261129-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-seventh-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-seventh-replay-20261129-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70025974-R1vVQ29yCi9w8Juts8YazzvL37BqXoFLUm34mRbrfZR.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_032_960;
}
#[cfg(epoch162_eighth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-eighth-replay-20261129-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-eighth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-eighth-replay-20261129-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70032960-9Jqxu47TzDTCiZr7viAN7dhzzeSAudpfDVkFYhBuZSau.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_040_023;
}
#[cfg(epoch162_ninth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-ninth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-ninth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-ninth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70040023-9s16AtJvHzB95LdM94hub3JuEv7RPPWB9eRwYEdDLisX.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_046_940;
}
#[cfg(epoch162_tenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-tenth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-tenth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-tenth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70046940-5RpxFj3LQqZh2uNzaVkSkPgrCQPR4eyM1wp81HYHzS7R.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_054_025;
}
#[cfg(epoch162_eleventh_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-eleventh-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-eleventh-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-eleventh-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70054025-3aZyQZyzvEtKDtShmwnQnJZg5dkyotQghpMeMFgSCN7D.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_061_148;
}
#[cfg(epoch162_twelfth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twelfth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twelfth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twelfth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70061148-Bfrz1eoGvkepRJgQCCWfLSCjkXZ1p7MudXXDmHruKUmi.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_068_166;
}
#[cfg(epoch162_thirteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirteenth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirteenth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirteenth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70068166-7spSZAMzUY2A4i1ympdbGebpsW1SrbeH4DP61jDton1e.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_075_056;
}
#[cfg(epoch162_fourteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-fourteenth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-fourteenth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-fourteenth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70075056-5iQvHbegZExWeUrvEdHUnhD6FTMqyWbgk4S6nwcBRFuA.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_082_390;
}
#[cfg(epoch162_fifteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-fifteenth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-fifteenth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-fifteenth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70082390-GbGLZQMWbcjV5wA6aqDTuBNB81cVRK61egp4B4LEvd35.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_089_329;
}
#[cfg(epoch162_sixteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-sixteenth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-sixteenth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-sixteenth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70089329-5ExFFPy6S3JqA7EWfQRHZSWBqh4G7GcEuaWCbjwjWkd8.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_096_377;
}
#[cfg(epoch162_seventeenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-seventeenth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-seventeenth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-seventeenth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70096377-3PxkBbWVHeLcLV1Y4BhvHAkb51r8W6bVujyvbvP2qkvp.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_103_510;
}
#[cfg(epoch162_eighteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-eighteenth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-eighteenth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-eighteenth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70103510-GXLUUGZQCx5vDT6gdvRTDbPtXeHFntcfEi6X6F7tGZZH.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_110_406;
}
#[cfg(epoch162_nineteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-nineteenth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-nineteenth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-nineteenth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70110406-G6Pw1CbjEZVWuvAKE5TxNw8b8HoaNV7U14oNqBTRmrk8.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_117_620;
}
#[cfg(epoch162_twentieth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentieth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentieth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentieth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70117620-GvcDw4xWnHThFB5F9GwoEe4SEkCCR8fS5wu75NktYKap.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_124_613;
}
#[cfg(epoch162_twentyfirst_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentyfirst-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentyfirst-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentyfirst-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70124613-EHrwjRjwzGAcFJb8KXqgrw9Fmcfx2LkHqLPiXZxETLSW.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_131_572;
}
#[cfg(epoch162_twentysecond_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentysecond-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentysecond-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentysecond-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70131572-5Zef9b9FUFafouMjUq3U4Mxx5iJBHQXmAM5taXyMmqwP.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_138_705;
}
#[cfg(epoch162_twentythird_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentythird-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentythird-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentythird-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70138705-91cu9Y5ZKpNN111ziYSco4fAv8MgNqNfFqAxBq4oMNzG.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_145_977;
}
#[cfg(epoch162_twentyfourth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentyfourth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentyfourth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentyfourth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70145977-8MXPnCBMuwToQ4RkPNqFhPoNvR8EKLcevjuQADejXyGW.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_153_012;
}
#[cfg(epoch162_twentyfifth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentyfifth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentyfifth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentyfifth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70153012-7via5tT7ucVh4QEHpmvWRM1Uh5rYWqxLGtGrwkN2Y274.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_160_025;
}
#[cfg(epoch162_twentysixth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentysixth-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentysixth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentysixth-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70160025-3bM5xnMrAE6SmTMZi3YKFdajhCGPvnhiypQ851Z9VfgS.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_167_291;
}
#[cfg(epoch162_twentyseventh_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentyseventh-replay-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentyseventh-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentyseventh-replay-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70167291-2GFUG9YCez1EXSB1FSgdXeYfyaDJZsenjjX52m4JUPBM.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_174_378;
}
#[cfg(epoch162_twentyeighth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentyeighth-replay-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentyeighth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentyeighth-replay-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70174378-CMXB1nX3H2YjNmaKY6uxK8qgN2Zu3pxpQEkafh7ptrEB.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_181_610;
}
#[cfg(epoch162_twentyninth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-twentyninth-replay-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-twentyninth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-twentyninth-replay-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70181610-4s9BHnAotWioaawEAKYJvnv712iXXWqiUjg4DstQE63k.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_188_850;
}

#[cfg(epoch162_thirtieth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtieth-replay-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtieth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtieth-replay-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70188850-3nUL8sRhFbZ5pJWvFPk6dAHofPk5GHgZ444SqNj7hhR7.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_195_790;
}

#[cfg(epoch162_thirtyfirst_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtyfirst-replay-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtyfirst-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtyfirst-replay-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70195790-87sf8eRY3Q1tNb8cBGhPC9DbpVNvSQkRZ7Ay3Yn2v1Md.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_202_955;
}

#[cfg(epoch162_thirtysecond_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtysecond-replay-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtysecond-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtysecond-replay-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70202955-9tKr9LCi2UkLwnX4okzmbG21q3reptnkpv9eSjbKDLok.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_210_048;
}
#[cfg(epoch162_thirtythird_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtythird-replay-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtythird-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtythird-replay-20261202-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70210048-J3uLUAUnmGpSLoNVsZaQM6TA7iDshWu7uSGpQNxJjHYp.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_216_997;
}

#[cfg(epoch162_thirtyfourth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtyfourth-replay-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtyfourth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtyfourth-replay-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70216997-GzXBPJTDT6xBoxAj7aLbkPtNpuKFwbmS7f8mFJeC3J5C.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_224_185;
}

#[cfg(epoch162_thirtyfifth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtyfifth-replay-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtyfifth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtyfifth-replay-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70224185-36pSpr3THfWZA6FiGkqdfRfksKcbMzMEBvy3G2cTZGD6.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_231_234;
}

#[cfg(epoch162_thirtysixth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtysixth-replay-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtysixth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtysixth-replay-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70231234-AACvwiibaYVTEHjgvLpbBYbfoCU1ffZAzVQ5gAArm3nv.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_238_358;
}

#[cfg(epoch162_thirtyseventh_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtyseventh-replay-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtyseventh-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtyseventh-replay-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70238358-9JiufpkJUnkaFSHnMnApTAUKaWtVFWXVYFs4RUsFBF2G.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_245_348;
}
#[cfg(epoch162_thirtyeighth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    pub(super) const UNIT: &str = "horizon-qualify-162-thirtyeighth-replay-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-162-thirtyeighth-replay-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-thirtyeighth-replay-20261203-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70245348-6RjW5BgRngKwRSW46aDgqbBhSQHKCNnreTNYRq1YWFov.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_252_148;
}
#[cfg(all(epoch162_fifth_retry, epoch162_fifth_third))]
compile_error!("select one fifth epoch 162 attempt");
#[cfg(all(any(epoch162_fifth_retry, epoch162_fifth_third), not(epoch162_fifth_hourly)))]
compile_error!("the fifth epoch 162 retry requires its hourly route");
#[cfg(epoch162_fifth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 162;
    #[cfg(not(any(epoch162_fifth_retry, epoch162_fifth_third)))]
    pub(super) const UNIT: &str = "horizon-qualify-162-fifth-replay-20261128-v1.service";
    #[cfg(epoch162_fifth_retry)]
    pub(super) const UNIT: &str = "horizon-qualify-162-fifth-replay-20261128-v2.service";
    #[cfg(epoch162_fifth_third)]
    pub(super) const UNIT: &str = "horizon-qualify-162-fifth-replay-20261128-v3.service";
    #[cfg(not(any(epoch162_fifth_retry, epoch162_fifth_third)))]
    pub(super) const ALIAS: &str = "/run/horizon-162-fifth-replay-v1";
    #[cfg(epoch162_fifth_retry)]
    pub(super) const ALIAS: &str = "/run/horizon-162-fifth-replay-v2";
    #[cfg(epoch162_fifth_third)]
    pub(super) const ALIAS: &str = "/run/horizon-162-fifth-replay-v3";
    #[cfg(not(any(epoch162_fifth_retry, epoch162_fifth_third)))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-fifth-replay-20261128-v1";
    #[cfg(epoch162_fifth_retry)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-fifth-replay-20261128-v2";
    #[cfg(epoch162_fifth_third)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch162-fifth-replay-20261128-v3";
    pub(super) const SNAPSHOT: &str =
        "snapshot-70011988-BC6c3vsSRrxWNRDrrgxHMxaKBKE2RHUqye7b1FcohFXs.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 70_019_040;
}
#[cfg(all(epoch169_following_hourly, not(any(epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088, epoch169_from_73417069, epoch169_from_73423877, epoch169_from_73430871))))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73245218-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73245218-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73245218-20261128-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73245218-5aXCD1ZXBe3fPYtrxvFkDvSvz8x68XiRmWfoEnLVLPif.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_252_243;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73252243))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73252243-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73252243-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73252243-20261128-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73252243-3k1wreU6k4yh6YtwL3FkSrHYEnveNKWqmdjrAcrtdpaR.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_259_077;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73259077))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73259077-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73259077-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73259077-20261128-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73259077-6retkises4FYptyD13aqdizhcoNktxgUU5qkzXy7wZej.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_265_924;
}
#[cfg(all(epoch169_from_73265924_retry, epoch169_from_73265924_third))]
compile_error!("select one epoch 169 checkpoint attempt");
#[cfg(all(any(epoch169_from_73265924_retry, epoch169_from_73265924_third), not(epoch169_from_73265924)))]
compile_error!("the epoch 169 retry from 73265924 requires its checkpoint route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73265924))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    #[cfg(not(any(epoch169_from_73265924_retry, epoch169_from_73265924_third)))]
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73265924-20261128-v1.service";
    #[cfg(epoch169_from_73265924_retry)]
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73265924-20261128-v2.service";
    #[cfg(epoch169_from_73265924_third)]
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73265924-20261128-v3.service";
    #[cfg(not(any(epoch169_from_73265924_retry, epoch169_from_73265924_third)))]
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73265924-v1";
    #[cfg(epoch169_from_73265924_retry)]
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73265924-v2";
    #[cfg(epoch169_from_73265924_third)]
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73265924-v3";
    #[cfg(not(any(epoch169_from_73265924_retry, epoch169_from_73265924_third)))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73265924-20261128-v1";
    #[cfg(epoch169_from_73265924_retry)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73265924-20261128-v2";
    #[cfg(epoch169_from_73265924_third)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73265924-20261128-v3";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73265924-34DwxUh9yrUXQtwoygrh2aBqQR7ZeuuWfuKkjUZgRLeN.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_272_879;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73272879))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    #[cfg(not(epoch169_from_73272879_retry))]
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73272879-20261128-v1.service";
    #[cfg(epoch169_from_73272879_retry)]
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73272879-20261128-v2.service";
    #[cfg(not(epoch169_from_73272879_retry))]
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73272879-v1";
    #[cfg(epoch169_from_73272879_retry)]
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73272879-v2";
    #[cfg(not(epoch169_from_73272879_retry))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73272879-20261128-v1";
    #[cfg(epoch169_from_73272879_retry)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73272879-20261128-v2";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73272879-8Ns759bxbdG6yKeh2MQxeEdQGPzZSzVE9yrK8nh6mEmD.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_279_774;
}
#[cfg(all(
    epoch169_from_73272879,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924)
))]
compile_error!("select the epoch 169 route from 73272879 only with its base hourly route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73279774))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73279774-20261129-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73279774-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73279774-20261129-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73279774-74WD2Zrr5KVacKbUgNW5568EFRUcpq75J8Ho2CUY5Lof.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_286_733;
}
#[cfg(all(
    epoch169_from_73279774,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879)
))]
compile_error!("select the epoch 169 route from 73279774 only with its base hourly route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73286733))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73286733-20261129-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73286733-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73286733-20261129-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73286733-YJ1ZfdorRjtatxaxZT8nMNbEztLYwcUWzjudR9EWmmp.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_293_577;
}
#[cfg(all(
    epoch169_from_73286733,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774)
))]
compile_error!("select the epoch 169 route from 73286733 only with its base hourly route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73293577))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73293577-20261129-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73293577-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73293577-20261129-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73293577-7SokQ2NiuK2WLfcFrfUXgijYLADjKtc1q5QAifgLwFHg.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_300_335;
}
#[cfg(all(
    epoch169_from_73293577,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733)
))]
compile_error!("select the epoch 169 route from 73293577 only with its base hourly route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73300335))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73300335-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73300335-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73300335-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73300335-3rnAfQaKrKKspJnBqEF5ZH4wDobhfntKucB6nYnUhaxG.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_307_237;
}
#[cfg(all(
    epoch169_from_73300335,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577)
))]
compile_error!("select the epoch 169 route from 73300335 only with its base hourly route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73307237))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73307237-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73307237-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73307237-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73307237-DDYBbS9ZYi8CxtkUi4EuFVBtA7isV6K3nZ1ddp4DRrNc.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_314_141;
}
#[cfg(all(
    epoch169_from_73307237,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335)
))]
compile_error!("select the epoch 169 route from 73307237 only with its base hourly route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73314141))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73314141-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73314141-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73314141-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73314141-eCAJLBCwCrbWA88JJTbXeFCnen1FWhYihjA8JuaWeRg.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_320_933;
}
#[cfg(all(
    epoch169_from_73314141,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237)
))]
compile_error!("select the epoch 169 route from 73314141 only with its base hourly route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73320933))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73320933-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73320933-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73320933-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73320933-ET9Dv6G4SKsE7PbtUMwievmPn4nidQYN5RhMeTvz5BWz.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_327_837;
}
#[cfg(all(
    epoch169_from_73320933,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141)
))]
compile_error!("select the epoch 169 route from 73320933 only with its base hourly route");
#[cfg(all(epoch169_following_hourly, epoch169_from_73327837))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73327837-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73327837-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73327837-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73327837-2Fcq7kFzdtDhA7L1fVuCj9zSWqEnx5avhK65NScWHnK3.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_334_571;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73334571))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73334571-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73334571-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73334571-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73334571-ENxwaWbMf2ENwRxqXrG7tmiQP9sF1ZdLRfQcsu2acvEu.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_341_365;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73341365))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73341365-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73341365-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73341365-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73341365-62EwZK7uC6ZbEicooA7GzuwRp2XhRuKm8NNeZ8ZnWMXu.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_348_190;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73348190))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73348190-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73348190-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73348190-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73348190-F8CgBZZ4Pv7kvMHfSAsMcVHXnaeoFATZGqkG5PkcKF3L.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_355_110;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73355110))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73355110-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73355110-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73355110-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73355110-HJAUB9XRC5FUWEMaNNkeWKfPthyiKSgczaDpJAXvQq6Q.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_361_960;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73361960))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    #[cfg(not(epoch169_from_73361960_retry))]
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73361960-20261130-v1.service";
    #[cfg(epoch169_from_73361960_retry)]
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73361960-20261130-v2.service";
    #[cfg(not(epoch169_from_73361960_retry))]
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73361960-v1";
    #[cfg(epoch169_from_73361960_retry)]
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73361960-v2";
    #[cfg(not(epoch169_from_73361960_retry))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73361960-20261130-v1";
    #[cfg(epoch169_from_73361960_retry)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73361960-20261130-v2";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73361960-66Q2NymjP9CuWNNHibUgHTu7zy8pAd3xxkwEMekQTGqy.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_368_852;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73368852))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73368852-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73368852-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73368852-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73368852-4TqmJhb7GdRxKFizf2CZLNHcR8nRXWtRRaQUXsyQNb4t.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_375_639;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73375639))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73375639-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73375639-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73375639-20261130-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73375639-928WiMJWezVigPXurxUMAev6WvU6oVFWzavXu3RfqiSy.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_382_400;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73382400))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73382400-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73382400-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73382400-20261201-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73382400-CZvj7YGskcptJcozhbfSHoDvuGpcDbk7geJQykM5oS78.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_389_294;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73389294))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73389294-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73389294-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73389294-20261201-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73389294-GJrgc1H4LjWH19oequoE4iMXgMFcrj52QghANG9XHLvr.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_396_174;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73396174))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73396174-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73396174-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73396174-20261201-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73396174-SK3EFh16ZjqujAn8K9y8JH2gJxp63U9ZMb8Mq79FkBj.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_403_037;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73403037))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73403037-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73403037-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73403037-20261201-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73403037-8qY7X4h6MvT9GeMHDcsgP1h22XJEkjK5XCustDSnuCzn.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_410_088;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73410088))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73410088-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73410088-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73410088-20261201-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73410088-FYM7ub2hh51muQPfdcJgnyYy9PAdj4vu2c8n9cBXxa4C.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_417_069;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73417069))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73417069-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73417069-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73417069-20261201-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73417069-Dgh3uMfsT9Pr1oFRJhJQFzfboZfFeu1KE8zUS24tKgYT.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_423_877;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73423877))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73423877-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73423877-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73423877-20261201-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73423877-E4M8d6VdopcwDzRCbEr2t9sSLJn1hA22tWHhNGAGxLri.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_430_871;
}
#[cfg(all(epoch169_following_hourly, epoch169_from_73430871))]
mod route {
    pub(super) const EPOCH: u64 = 169;
    pub(super) const UNIT: &str = "horizon-qualify-169-from-73430871-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-169-from-73430871-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-from-73430871-20261201-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73430871-amiRxuT3Zny8g2WZ7J5YRPQyWQoC6jUbDB2X15TWq7b.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 73_437_750;
}
#[cfg(all(
    epoch169_from_73327837,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933)
))]
compile_error!("select the epoch 169 route from 73327837 only with its base hourly route");
#[cfg(all(
    epoch169_from_73334571,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837)
))]
compile_error!("select the epoch 169 route from 73334571 only with its base hourly route");
#[cfg(all(
    epoch169_from_73341365,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571)
))]
compile_error!("select the epoch 169 route from 73341365 only with its base hourly route");
#[cfg(all(
    epoch169_from_73348190,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365)
))]
compile_error!("select the epoch 169 route from 73348190 only with its base hourly route");
#[cfg(all(
    epoch169_from_73355110,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190)
))]
compile_error!("select the epoch 169 route from 73355110 only with its base hourly route");
#[cfg(all(
    epoch169_from_73361960,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110)
))]
compile_error!("select the epoch 169 route from 73361960 only with its base hourly route");
#[cfg(all(epoch169_from_73361960_retry, not(epoch169_from_73361960)))]
compile_error!("the epoch 169 retry from 73361960 requires its checkpoint route");
#[cfg(all(
    epoch169_from_73368852,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960)
))]
compile_error!("select the epoch 169 route from 73368852 only with its base hourly route");
#[cfg(all(
    epoch169_from_73375639,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852)
))]
compile_error!("select the epoch 169 route from 73375639 only with its base hourly route");
#[cfg(all(
    epoch169_from_73382400,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639)
))]
compile_error!("select the epoch 169 route from 73382400 only with its base hourly route");
#[cfg(all(
    epoch169_from_73389294,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400)
))]
compile_error!("select the epoch 169 route from 73389294 only with its base hourly route");
#[cfg(all(
    epoch169_from_73396174,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294)
))]
compile_error!("select the epoch 169 route from 73396174 only with its base hourly route");
#[cfg(all(
    epoch169_from_73403037,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174)
))]
compile_error!("select the epoch 169 route from 73403037 only with its base hourly route");
#[cfg(all(
    epoch169_from_73410088,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037)
))]
compile_error!("select the epoch 169 route from 73410088 only with its base hourly route");
#[cfg(all(
    epoch169_from_73417069,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088)
))]
compile_error!("select the epoch 169 route from 73417069 only with its base hourly route");
#[cfg(all(
    epoch169_from_73423877,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088, epoch169_from_73417069)
))]
compile_error!("select the epoch 169 route from 73423877 only with its base hourly route");
#[cfg(all(
    epoch169_from_73430871,
    any(epoch169_from_73423877, not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088, epoch169_from_73417069)
))]
compile_error!("select the epoch 169 route from 73430871 only with its base hourly route");
#[cfg(all(epoch169_from_73272879_retry, not(epoch169_from_73272879)))]
compile_error!("the epoch 169 retry from 73272879 requires its checkpoint route");
#[cfg(all(epoch169_from_73252243, not(epoch169_following_hourly)))]
compile_error!("the epoch 169 route from 73252243 requires epoch169_following_hourly");
#[cfg(any(all(epoch169_from_73259077, not(epoch169_following_hourly)), all(epoch169_from_73259077, epoch169_from_73252243)))]
compile_error!("select the epoch 169 route from 73259077 only with its base hourly route");
#[cfg(all(
    epoch169_from_73265924,
    any(not(epoch169_following_hourly), epoch169_from_73252243, epoch169_from_73259077)
))]
compile_error!("select the epoch 169 route from 73265924 only with its base hourly route");
#[cfg(epoch170_suffix)]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-checkpoint-suffix-20261127-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-checkpoint-suffix-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/suffix-73706460-73879004-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73706460-3SF9c2ZeGqa8bL3mbVzeNeGNPCBgFBZCe2yj5r9pFUX7.tar.zst";
    #[cfg(not(epoch170_bridge))]
    pub(super) const TERMINAL_SLOT: u64 = 73_879_004;
    #[cfg(epoch170_bridge)]
    pub(super) const TERMINAL_SLOT: u64 = 73_726_716;
}
#[cfg(epoch140_suffix)]
mod route {
    pub(super) const EPOCH: u64 = 140;
    pub(super) const UNIT: &str = "horizon-epoch140-suffix-recording.service";
    pub(super) const ALIAS: &str = "/run/horizon140-suffix-gate";
    #[cfg(not(any(epoch140_suffix_retry, epoch140_suffix_retry2)))]
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-v1";
    #[cfg(epoch140_suffix_retry)]
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-retry1";
    #[cfg(epoch140_suffix_retry2)]
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-retry2";
    pub(super) const TERMINAL_SLOT: u64 = 60_911_999;
}

#[cfg(epoch143_first_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-first-hourly-20261127-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-first-hourly";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-first-hourly-20261127-v1";
    pub(super) const SNAPSHOT: &str =
        "bootstrap/snapshot-61775538-65YRW5KRaq6JezqoEc9rUqnmgfp7TjVw3koFbnMtbuun.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_787_631;
    pub(super) const NODE: &str = "/usr/local/lib/jetstreamer/deploy-epochs144-147-upgradeable-loader-20261016-v1/jetstreamer-node";
}

#[cfg(epoch143_second_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    #[cfg(not(epoch143_second_hourly_retry))]
    pub(super) const UNIT: &str = "horizon-qualify-143-second-hourly-20261128-v1.service";
    #[cfg(epoch143_second_hourly_retry)]
    pub(super) const UNIT: &str = "horizon-qualify-143-second-hourly-20261128-v2.service";
    #[cfg(not(epoch143_second_hourly_retry))]
    pub(super) const ALIAS: &str = "/run/horizon143-second-hourly";
    #[cfg(epoch143_second_hourly_retry)]
    pub(super) const ALIAS: &str = "/run/horizon143-second-hourly-v2";
    pub(super) const RUN: &str =
        "/home/sol/.jetstreamer-private/epoch143-second-hourly-20261128-v1";
    pub(super) const SNAPSHOT: &str =
        "input/snapshot-61787631-2y3Q8vdnvB77rU4KHomsesrMWeTPrh9hsp9shn1uEwus.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_794_627;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_350_018_921;
    pub(super) const PLAN_FLAG: &str = "--epoch143-hourly-plan";
}

#[cfg(epoch143_third_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-third-hourly-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-third-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-third-hourly-20261128-v1";
    pub(super) const SNAPSHOT: &str =
        "input/snapshot-61794627-F5gLqfR7HTZm7ntqYzvLuy7NXPnXHLpJSWpeuDfTRqiZ.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_801_662;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_281_234_678;
    pub(super) const PLAN_FLAG: &str = "--epoch143-third-hourly-plan";
}

#[cfg(epoch143_fourth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    #[cfg(not(epoch143_fourth_hourly_retry))]
    pub(super) const UNIT: &str = "horizon-qualify-143-fourth-hourly-20261128-v1.service";
    #[cfg(epoch143_fourth_hourly_retry)]
    pub(super) const UNIT: &str = "horizon-qualify-143-fourth-hourly-20261128-v3.service";
    pub(super) const ALIAS: &str = "/run/horizon143-fourth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-fourth-hourly-20261128-v1";
    // The custody receipt names this one retained inode outside the writable replay tree.
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-fourth-input-20261128-v1/intake/snapshot-61801662-3BhFc2Ga2gPdev2PoPzuErBNUSKPLG1bqgKReUVceMjo.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_808_486;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_500_844_205;
    pub(super) const PLAN_FLAG: &str = "--epoch143-fourth-hourly-plan";
}

#[cfg(epoch143_fifth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-fifth-hourly-20261129-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-fifth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-fifth-hourly-20261129-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-fifth-input-20261129-v1/intake/snapshot-61808486-5qhGfL5MJfRH29J3S5qaKJQCtZ9gdTA3PouBy97gAWoM.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_818_362;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_453_854_177;
    pub(super) const PLAN_FLAG: &str = "--epoch143-fifth-hourly-plan";
}
#[cfg(epoch143_sixth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-sixth-hourly-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-sixth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-sixth-hourly-20261130-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-sixth-input-20261130-v1/intake/snapshot-61818362-8KBaz3kPazQ7DtjFp9ppYQBLoGCST42KaMquSQN9FSnT.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_819_933;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_398_454_039;
    pub(super) const PLAN_FLAG: &str = "--epoch143-sixth-hourly-plan";
}

#[cfg(epoch143_seventh_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-seventh-hourly-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-seventh-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-seventh-hourly-20261130-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-seventh-bootstrap-20261130-v1/intake/snapshot-61819933-GEFRxDwbhUyaUrr8VNnv3doxPkXG6HEEcR7qYSnXPYqY.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_825_621;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_444_393_233;
    pub(super) const PLAN_FLAG: &str = "--epoch143-seventh-hourly-plan";
}

#[cfg(epoch143_eighth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-eighth-hourly-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-eighth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-eighth-hourly-20261130-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-eighth-bootstrap-20261130-v1/intake/snapshot-61825621-8VNYe67ypqhFGh2xqQR2ZTBsLioUeMvkuodDAxAyw6ca.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_827_172;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_576_338_171;
    pub(super) const PLAN_FLAG: &str = "--epoch143-eighth-hourly-plan";
}

#[cfg(epoch143_ninth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-ninth-hourly-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-ninth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-ninth-hourly-20261130-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-ninth-bootstrap-20261130-v1/intake/snapshot-61827172-FEpBYB8fVMcznbJddhJMHLvnQHfZb91Q9Qrdv8rNFPBG.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_832_751;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_195_818_006;
    pub(super) const PLAN_FLAG: &str = "--epoch143-ninth-hourly-plan";
}

#[cfg(epoch143_tenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-tenth-hourly-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-tenth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-tenth-hourly-20261130-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-tenth-bootstrap-20261130-v1/intake/snapshot-61832751-DdAjW4epdx8kDSdS2Pzgg8cJhU5b2Me7ryBBRErfGfz4.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_834_190;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_323_064_437;
    pub(super) const PLAN_FLAG: &str = "--epoch143-tenth-hourly-plan";
}

#[cfg(epoch143_eleventh_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-eleventh-hourly-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-eleventh-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-eleventh-hourly-20261201-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-eleventh-input-20261201-v1/intake/snapshot-61834190-3Eu9uUsdiGBTKNy6AL1qgQLAFNDGuBFkzKeQSgCSfxPH.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_841_193;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_315_228_280;
    pub(super) const PLAN_FLAG: &str = "--epoch143-eleventh-hourly-plan";
}

#[cfg(epoch143_twelfth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-twelfth-hourly-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-twelfth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-twelfth-hourly-20261201-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-twelfth-input-20261201-v1/intake/snapshot-61841193-4LyzhPqfRw1nLdMKh7JQPdCqEWXTJqjJ4SLCNe3aYE7f.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_848_377;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_795_213_789;
    pub(super) const PLAN_FLAG: &str = "--epoch143-twelfth-hourly-plan";
}
#[cfg(epoch143_thirteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-thirteenth-hourly-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-thirteenth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-thirteenth-hourly-20261201-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-thirteenth-input-20261201-v1/intake/snapshot-61848377-AyZrx2cckLaEziiGF56azVNugdvMaW4ZEPFkCKStcWqV.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_855_654;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_675_632_083;
    pub(super) const PLAN_FLAG: &str = "--epoch143-thirteenth-hourly-plan";
}
#[cfg(epoch143_fourteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-fourteenth-hourly-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-fourteenth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-fourteenth-hourly-20261201-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-fourteenth-input-20261201-v1/intake/snapshot-61855654-rwGcUChvCWus8BAd632SSWpLetc8rM4AUD2ATTnoSnH.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_862_719;
    pub(super) const SNAPSHOT_BYTES: u64 = 2_751_360_112;
    pub(super) const PLAN_FLAG: &str = "--epoch143-fourteenth-hourly-plan";
}

#[cfg(epoch143_fifteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-fifteenth-hourly-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-fifteenth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-fifteenth-hourly-20261202-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-fifteenth-input-20261202-v1/intake/snapshot-61862719-VWtZnmGgAS3WpPaW1csAh4aNXZfVfKHsrRfws8rjK4n.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_869_844;
    pub(super) const SNAPSHOT_BYTES: u64 = 3_034_973_666;
    pub(super) const PLAN_FLAG: &str = "--epoch143-fifteenth-hourly-plan";
}

#[cfg(epoch143_sixteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-sixteenth-hourly-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-sixteenth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-sixteenth-hourly-20261202-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-sixteenth-input-20261202-v1/intake/snapshot-61869844-8ghnBweXjzUCnmtt7SdYZeFqodB3pfKkQFCfc8GZMVgw.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_877_090;
    pub(super) const SNAPSHOT_BYTES: u64 = 3_096_848_288;
    pub(super) const PLAN_FLAG: &str = "--epoch143-sixteenth-hourly-plan";
}

#[cfg(epoch143_seventeenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-seventeenth-hourly-20261202-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-seventeenth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-seventeenth-hourly-20261202-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-seventeenth-input-20261202-v1/intake/snapshot-61877090-FRQ347GUgNcvea85t9ZthtPMKTjacHMFtXRhMh2RKWyX.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_884_019;
    pub(super) const SNAPSHOT_BYTES: u64 = 3_129_247_050;
    pub(super) const PLAN_FLAG: &str = "--epoch143-seventeenth-hourly-plan";
}

#[cfg(epoch143_eighteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-eighteenth-hourly-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-eighteenth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-eighteenth-hourly-20261203-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-eighteenth-input-20261203-v1/intake/snapshot-61884019-6it7R87gAQD1Mvh4cTeyXznvzKZ4N4gV4T2yRKkuGbsW.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_891_315;
    pub(super) const SNAPSHOT_BYTES: u64 = 3_401_838_726;
    pub(super) const PLAN_FLAG: &str = "--epoch143-eighteenth-hourly-plan";
}

#[cfg(epoch143_nineteenth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-nineteenth-hourly-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-nineteenth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-nineteenth-hourly-20261203-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-nineteenth-input-20261203-v1/intake/snapshot-61891315-GWyaC5zTJ1CdkBddtg87pEHHzG3gTMErDgdbNx2wfoaR.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_898_774;
    pub(super) const SNAPSHOT_BYTES: u64 = 3_216_406_939;
    pub(super) const PLAN_FLAG: &str = "--epoch143-nineteenth-hourly-plan";
}

#[cfg(epoch143_twentieth_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-twentieth-hourly-20261203-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-twentieth-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-twentieth-hourly-20261203-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-twentieth-input-20261203-v1/intake/snapshot-61898774-3jXL6aoqMtZeG1DuDe6FLCjHrVDhJFmDqwWjZHsL4QCF.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_906_103;
    pub(super) const SNAPSHOT_BYTES: u64 = 3_477_456_358;
    pub(super) const PLAN_FLAG: &str = "--epoch143-twentieth-hourly-plan";
}

#[cfg(epoch143_twentyfirst_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 143;
    pub(super) const UNIT: &str = "horizon-qualify-143-twentyfirst-hourly-20261204-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon143-twentyfirst-hourly-v1";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch143-twentyfirst-hourly-20261204-v1";
    pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch143-twentyfirst-input-20261204-v1/intake/snapshot-61906103-7aBzXSJMi4VT9fEqNS1pgDC72yoJGidnZLFZU8CCaQ4S.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 61_913_346;
    pub(super) const SNAPSHOT_BYTES: u64 = 3_483_932_251;
    pub(super) const PLAN_FLAG: &str = "--epoch143-twentyfirst-hourly-plan";
}

#[cfg(epoch141_first_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 141;
    pub(super) const UNIT: &str = "horizon-qualify-141-first-hourly-20261127-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon141-first-hourly";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch141-first-hourly-20261127-v1";
    pub(super) const SNAPSHOT: &str =
        "bootstrap/snapshot-60911751-GyFbDnPnUWrFStHKfwWC98xJpmBQKjLyJ9sMf2m6MrWR.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 60_921_282;
}

#[cfg(epoch141_third_hourly)]
mod route {
    pub(super) const EPOCH: u64 = 141;
    pub(super) const UNIT: &str = "horizon-qualify-141-third-hourly-20261127-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon141-third-hourly";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch141-third-hourly-20261127-v1";
    pub(super) const SNAPSHOT: &str =
        "bootstrap/snapshot-60928493-7jmzVuomxUeE3WeR1XStbdiH1EDVR61Kz44km6J2jwv2.tar.zst";
    pub(super) const TERMINAL_SLOT: u64 = 60_935_310;
}

#[cfg(all(
    epoch170_continuation,
    not(any(
        epoch170_from_73746882,
        epoch170_from_73760367,
        epoch170_from_73766969,
        epoch170_from_73773645,
        epoch170_from_73780397,
        epoch170_from_73787145,
        epoch170_from_73794079,
        epoch170_from_73800728,
        epoch170_from_73807326,
        epoch170_from_73814094,
        epoch170_from_73820715,
        epoch170_from_73827564,
        epoch170_from_73834369,
        epoch170_from_73841166,
        epoch170_from_73847915,
        epoch170_from_73854775,
        epoch170_from_73861391,
        epoch170_from_73868047
    ))
))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73726716-20261127-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73726716-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73726716-FWdNzr1DnDLqiWmKfNtUbuBqmSz5gqJ3XE55d98LCw3M.tar.zst";
    #[cfg(epoch170_continuation_short)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73726716-to-73746882-v1";
    #[cfg(epoch170_continuation_short)]
    pub(super) const TERMINAL_SLOT: u64 = 73_746_882;
    #[cfg(not(epoch170_continuation_short))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73726716-to-73879004-v1";
    #[cfg(not(epoch170_continuation_short))]
    pub(super) const TERMINAL_SLOT: u64 = 73_879_004;
}

#[cfg(all(epoch170_continuation, epoch170_from_73746882))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73746882-20261127-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73746882-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73746882-UjWmG6TowgFrbT6Ntd1vcH9m4E6LXX9AsaVG8727mW6.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73746882-to-73766969-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_766_969;
}
#[cfg(all(epoch170_continuation, epoch170_from_73760367))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    #[cfg(not(epoch170_gap_ram_retry))]
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73760367-20261128-v1.service";
    #[cfg(all(epoch170_gap_ram_retry, not(any(epoch170_gap_ram_second, epoch170_gap_ram_third))))]
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73760367-ram-20261128-v1.service";
    #[cfg(all(epoch170_gap_ram_retry, epoch170_gap_ram_second))]
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73760367-ram-20261128-v2.service";
    #[cfg(all(epoch170_gap_ram_retry, epoch170_gap_ram_third))]
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73760367-ram-20261128-v3.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73760367-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73760367-7gcF7iqN9FvU2JrCkdqX7DmeV1X1AvZaGYoJjrLkCrsF.tar.zst";
    #[cfg(not(epoch170_gap_ram_retry))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73760367-to-73766969-v1";
    #[cfg(all(epoch170_gap_ram_retry, not(any(epoch170_gap_ram_second, epoch170_gap_ram_third))))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73760367-to-73766969-ram-v1";
    #[cfg(all(epoch170_gap_ram_retry, epoch170_gap_ram_second))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73760367-to-73766969-ram-v2";
    #[cfg(all(epoch170_gap_ram_retry, epoch170_gap_ram_third))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73760367-to-73766969-ram-v3";
    pub(super) const TERMINAL_SLOT: u64 = 73_766_969;
}
#[cfg(all(epoch170_continuation, epoch170_from_73766969))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    #[cfg(not(any(epoch170_after_checkpoint_gap, epoch170_after_floor_hourly)))]
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73766969-20261127-v1.service";
    #[cfg(epoch170_after_checkpoint_gap)]
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73766969-gap-20261128-v1.service";
    #[cfg(epoch170_after_floor_hourly)]
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73766969-ram-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73766969-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73766969-9mYMWeKx1ZWjsBcGLUhmDGbdkY2GMCmdFnE6UxfAeQjW.tar.zst";
    #[cfg(not(epoch170_after_floor_hourly))]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73766969-to-73787145-v1";
    #[cfg(epoch170_after_floor_hourly)]
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73766969-to-73773645-ram-v1";
    #[cfg(not(epoch170_after_floor_hourly))]
    pub(super) const TERMINAL_SLOT: u64 = 73_787_145;
    #[cfg(epoch170_after_floor_hourly)]
    pub(super) const TERMINAL_SLOT: u64 = 73_773_645;
}
#[cfg(all(epoch170_continuation, epoch170_from_73773645))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73773645-ram-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73773645-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73773645-GEvQZbTmrNhrdazo7Ps8NB53WoMujqmsgQtrdCtEEhtG.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73773645-to-73780397-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_780_397;
}
#[cfg(all(epoch170_continuation, epoch170_from_73780397))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73780397-ram-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73780397-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73780397-FoYysVkrEjbJZfUPAV5XRFwauzKYb85NKZ4BsfdsK3YE.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73780397-to-73787145-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_787_145;
}
#[cfg(all(epoch170_continuation, epoch170_from_73787145))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73787145-ram-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73787145-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73787145-7j3rWLfnNNsTXQfh5M3x8DsyCpnYACYnPq9DnQPpkrB9.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73787145-to-73794079-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_794_079;
}
#[cfg(all(epoch170_continuation, epoch170_from_73794079))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73794079-ram-20261128-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73794079-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73794079-5VEKJ2dpdUoKVLHBVBgx1wX5VEyhBRua4JVceJU4Gn28.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73794079-to-73800728-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_800_728;
}
#[cfg(all(epoch170_continuation, epoch170_from_73800728))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73800728-ram-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73800728-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73800728-3ZE8Auw45gLpvvZMUH9yFnpLxPXLtDJYkozyLdus8GjD.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73800728-to-73807326-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_807_326;
}
#[cfg(all(epoch170_continuation, epoch170_from_73807326))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73807326-ram-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73807326-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73807326-PitcJTAC7ZPZUwtqq9VuouBYRLrYKvJUCQuuXQsdVvj.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73807326-to-73814094-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_814_094;
}
#[cfg(all(epoch170_continuation, epoch170_from_73814094))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73814094-ram-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73814094-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73814094-2rqs1jaSR7s9kYF744y3GkFtdBFCuafxsUtzcUJgvDub.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73814094-to-73820715-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_820_715;
}
#[cfg(all(epoch170_continuation, epoch170_from_73820715))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73820715-ram-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73820715-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73820715-HNPMnFdmyAG9ov8Re513od6QBmiA7cFsVzQXKX9LLmWT.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73820715-to-73827564-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_827_564;
}
#[cfg(all(epoch170_continuation, epoch170_from_73827564))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73827564-ram-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73827564-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73827564-271uyZV2YRb8wC62K4sZgrt94JyUAkTf3fivRaKtaDrz.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73827564-to-73834369-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_834_369;
}
#[cfg(all(epoch170_continuation, epoch170_from_73834369))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73834369-ram-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73834369-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73834369-2BNuTFLX6WZgZym97yzS1yQQ2JaASexAhEbKRXBiYgCM.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73834369-to-73841166-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_841_166;
}
#[cfg(all(epoch170_continuation, epoch170_from_73841166))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73841166-ram-20261130-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73841166-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73841166-AtDUUEqGSbAEXtccSwkd5DedegABP98ibC59qsXU5K35.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73841166-to-73847915-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_847_915;
}
#[cfg(all(epoch170_continuation, epoch170_from_73847915))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73847915-ram-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73847915-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73847915-A3Rg2n3UHR1JDk15X9r8Uso57fiCTZDwsEu7JpcEnYyE.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73847915-to-73854775-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_854_775;
}
#[cfg(all(epoch170_continuation, epoch170_from_73854775))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73854775-ram-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73854775-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73854775-HrPpPzvc1N9W5e5MFv5Aey5sCzJdkBjMNhYrEyLg1Bvn.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73854775-to-73861391-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_861_391;
}
#[cfg(all(epoch170_continuation, epoch170_from_73861391))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73861391-ram-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73861391-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73861391-2r8HZxWHTrTFXD7swaackA67KhDytgK5eujyx7tPrCs1.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73861391-to-73868047-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_868_047;
}
#[cfg(all(epoch170_continuation, epoch170_from_73868047))]
mod route {
    pub(super) const EPOCH: u64 = 170;
    pub(super) const UNIT: &str = "horizon-qualify-170-from-73868047-ram-20261201-v1.service";
    pub(super) const ALIAS: &str = "/run/horizon-170-from-73868047-v1";
    pub(super) const SNAPSHOT: &str =
        "snapshot-73868047-FNgx9iZYg9c276JhiLpUwwHrC3s9GEtAd2vp9kykp8MK.tar.zst";
    pub(super) const RUN: &str = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73868047-to-73871796-ram-v1";
    pub(super) const TERMINAL_SLOT: u64 = 73_871_796;
}
#[cfg(all(
    epoch170_after_floor_hourly,
    any(not(all(epoch170_continuation, epoch170_from_73766969)), epoch170_after_checkpoint_gap)
))]
compile_error!("the post-floor epoch 170 hourly run requires its own continuation profile");
#[cfg(all(
    any(
        epoch170_from_73746882,
        epoch170_from_73760367,
        epoch170_from_73766969,
        epoch170_from_73773645,
        epoch170_from_73780397,
        epoch170_from_73787145,
        epoch170_from_73794079,
        epoch170_from_73800728,
        epoch170_from_73807326,
        epoch170_from_73814094,
        epoch170_from_73820715,
        epoch170_from_73827564,
        epoch170_from_73834369,
        epoch170_from_73841166,
        epoch170_from_73847915,
        epoch170_from_73854775,
        epoch170_from_73861391,
        epoch170_from_73868047
    ),
    any(
        not(epoch170_continuation),
        epoch170_continuation_short,
        all(
            epoch170_from_73746882,
            any(epoch170_from_73760367, epoch170_from_73766969)
        ),
        all(epoch170_from_73760367, epoch170_from_73766969),
        all(epoch170_from_73773645, epoch170_from_73780397),
        all(epoch170_from_73787145, any(epoch170_from_73773645, epoch170_from_73780397)),
        all(epoch170_from_73794079, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145)),
        all(epoch170_from_73800728, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079)),
        all(epoch170_from_73807326, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728)),
        all(epoch170_from_73814094, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326)),
        all(epoch170_from_73820715, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094)),
        all(epoch170_from_73827564, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094, epoch170_from_73820715)),
        all(epoch170_from_73834369, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094, epoch170_from_73820715, epoch170_from_73827564)),
        all(epoch170_from_73841166, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094, epoch170_from_73820715, epoch170_from_73827564, epoch170_from_73834369)),
        all(epoch170_from_73847915, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094, epoch170_from_73820715, epoch170_from_73827564, epoch170_from_73834369, epoch170_from_73841166)),
        all(epoch170_from_73854775, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094, epoch170_from_73820715, epoch170_from_73827564, epoch170_from_73834369, epoch170_from_73841166, epoch170_from_73847915)),
        all(epoch170_from_73861391, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094, epoch170_from_73820715, epoch170_from_73827564, epoch170_from_73834369, epoch170_from_73841166, epoch170_from_73847915, epoch170_from_73854775)),
        all(epoch170_from_73868047, any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094, epoch170_from_73820715, epoch170_from_73827564, epoch170_from_73834369, epoch170_from_73841166, epoch170_from_73847915, epoch170_from_73854775, epoch170_from_73861391)),
        all(
            any(epoch170_from_73773645, epoch170_from_73780397, epoch170_from_73787145, epoch170_from_73794079, epoch170_from_73800728, epoch170_from_73807326, epoch170_from_73814094, epoch170_from_73820715, epoch170_from_73827564, epoch170_from_73834369, epoch170_from_73841166, epoch170_from_73847915, epoch170_from_73854775, epoch170_from_73861391, epoch170_from_73868047),
            any(
                epoch170_from_73746882,
                epoch170_from_73760367,
                epoch170_from_73766969,
                epoch170_after_checkpoint_gap,
                epoch170_after_floor_hourly,
                epoch170_bridge
            )
        )
    )
))]
compile_error!("each hourly epoch 170 checkpoint requires its dedicated continuation profile");
use route::*;
#[cfg(not(any(epoch170_suffix, epoch170_continuation, epoch162_second_hourly, epoch162_third_hourly, epoch162_fourth_hourly, epoch162_fifth_hourly, epoch162_sixth_hourly, epoch162_seventh_hourly, epoch162_eighth_hourly, epoch162_ninth_hourly, epoch162_tenth_hourly, epoch162_eleventh_hourly, epoch162_twelfth_hourly, epoch162_thirteenth_hourly, epoch162_fourteenth_hourly, epoch162_fifteenth_hourly, epoch162_sixteenth_hourly, epoch162_seventeenth_hourly, epoch162_eighteenth_hourly, epoch162_nineteenth_hourly, epoch162_twentieth_hourly, epoch162_twentyfirst_hourly, epoch162_twentysecond_hourly, epoch162_twentythird_hourly, epoch162_twentyfourth_hourly, epoch162_twentyfifth_hourly, epoch162_twentysixth_hourly, epoch162_twentyseventh_hourly, epoch162_twentyeighth_hourly, epoch162_twentyninth_hourly, epoch162_thirtieth_hourly, epoch162_thirtyfirst_hourly, epoch162_thirtysecond_hourly, epoch162_thirtythird_hourly, epoch162_thirtyfourth_hourly, epoch162_thirtyfifth_hourly, epoch162_thirtysixth_hourly, epoch162_thirtyseventh_hourly, epoch162_thirtyeighth_hourly, epoch169_following_hourly)))]
const RELEASE_TIMEOUT: Duration = Duration::from_secs(180);
#[cfg(any(epoch170_suffix, epoch170_continuation, epoch162_second_hourly, epoch162_third_hourly, epoch162_fourth_hourly, epoch162_fifth_hourly, epoch162_sixth_hourly, epoch162_seventh_hourly, epoch162_eighth_hourly, epoch162_ninth_hourly, epoch162_tenth_hourly, epoch162_eleventh_hourly, epoch162_twelfth_hourly, epoch162_thirteenth_hourly, epoch162_fourteenth_hourly, epoch162_fifteenth_hourly, epoch162_sixteenth_hourly, epoch162_seventeenth_hourly, epoch162_eighteenth_hourly, epoch162_nineteenth_hourly, epoch162_twentieth_hourly, epoch162_twentyfirst_hourly, epoch162_twentysecond_hourly, epoch162_twentythird_hourly, epoch162_twentyfourth_hourly, epoch162_twentyfifth_hourly, epoch162_twentysixth_hourly, epoch162_twentyseventh_hourly, epoch162_twentyeighth_hourly, epoch162_twentyninth_hourly, epoch162_thirtieth_hourly, epoch162_thirtyfirst_hourly, epoch162_thirtysecond_hourly, epoch162_thirtythird_hourly, epoch162_thirtyfourth_hourly, epoch162_thirtyfifth_hourly, epoch162_thirtysixth_hourly, epoch162_thirtyseventh_hourly, epoch162_thirtyeighth_hourly, epoch169_following_hourly))]
const RELEASE_TIMEOUT: Duration = Duration::from_secs(600);
const HEARTBEAT_INTERVAL: Duration = Duration::from_secs(60);

#[cfg(all(epoch170_bridge, not(epoch170_suffix)))]
compile_error!("the short epoch 170 bridge must use the epoch 170 suffix gate");

#[cfg(all(epoch170_continuation_short, not(epoch170_continuation)))]
compile_error!("the short epoch 170 continuation requires its own gate");

#[cfg(not(any(epoch140_suffix, epoch143_second_hourly, epoch143_third_hourly, epoch143_fourth_hourly, epoch143_fifth_hourly, epoch143_sixth_hourly, epoch143_seventh_hourly, epoch143_eighth_hourly, epoch143_ninth_hourly, epoch143_tenth_hourly, epoch143_eleventh_hourly, epoch143_twelfth_hourly, epoch143_thirteenth_hourly, epoch143_fourteenth_hourly, epoch143_fifteenth_hourly, epoch143_sixteenth_hourly, epoch143_seventeenth_hourly, epoch143_eighteenth_hourly, epoch143_nineteenth_hourly, epoch143_twentieth_hourly, epoch143_twentyfirst_hourly)))]
fn replay_args() -> Vec<String> {
    #[cfg(not(any(
        epoch170_bridge,
        epoch141_first_hourly,
        epoch141_third_hourly,
        epoch143_first_hourly
    )))]
    let (hashes, output, scratch) = (
        "canonical-hashes.txt",
        format!("ledger/epoch-{EPOCH}.diagnostic.jet"),
        "scratch",
    );
    #[cfg(epoch143_first_hourly)]
    let (hashes, output, scratch) = (
        "canonical-hashes.txt",
        "epoch-143-first-hourly.jet",
        "scratch",
    );
    #[cfg(epoch141_first_hourly)]
    let (hashes, output, scratch) = ("epoch-hashes.txt", "epoch-141-first-hourly.jet", "scratch");
    #[cfg(epoch141_third_hourly)]
    let (hashes, output, scratch) = ("epoch-hashes.txt", "epoch-141-third-hourly.jet", "scratch");
    #[cfg(epoch170_bridge)]
    let (hashes, output, scratch) = (
        "bridge-hashes.txt",
        format!("ledger/epoch-{EPOCH}.bridge-{TERMINAL_SLOT}.jet"),
        "scratch/bridge-73726716",
    );
    vec![
        EPOCH.to_string(),
        format!("{RUN}/ledger"),
        "--verify".into(),
        format!("--snapshot-archive={ALIAS}/{SNAPSHOT}"),
        format!("--epoch-hashes={ALIAS}/{hashes}"),
        format!("--horizon-output={RUN}/{output}"),
        format!("--replay-scratch={RUN}/{scratch}"),
        format!("--qualification-end-slot={TERMINAL_SLOT}"),
        #[cfg(any(epoch141_first_hourly, epoch141_third_hourly))]
        format!("--epoch141-original-index={ALIAS}/original/index.json"),
        #[cfg(any(epoch141_first_hourly, epoch141_third_hourly))]
        "--epoch141-original-index-sha256=fe38bd4ce018996349c10029720dd7f738340fb0ad30ce6b8577b9651bf87df3".into(),
        #[cfg(any(epoch141_first_hourly, epoch141_third_hourly))]
        format!("--epoch141-original-data={ALIAS}/original/original-entries.data"),
        #[cfg(any(epoch141_first_hourly, epoch141_third_hourly))]
        "--epoch141-original-data-sha256=5605dd1ba08b7e790227b0efc388a74a02cdf665220d2455c3ed39f803feada0".into(),
    ]
}

#[cfg(epoch140_suffix)]
fn recording_command() -> io::Result<(String, Vec<String>)> {
    let args = env::args().skip(1).collect::<Vec<_>>();
    let [digest] = args.as_slice() else {
        return Err(io::Error::other(
            "expected the sealed epoch 140 plan digest",
        ));
    };
    if digest.len() != 64
        || !digest
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        || !digest.bytes().any(|b| b != b'0')
    {
        return Err(io::Error::other("invalid epoch 140 plan digest"));
    }
    Ok((
        "/run/horizon140-suffix-node/jetstreamer-node".into(),
        vec![
            EPOCH.to_string(),
            RUN.into(),
            "--verify".into(),
            "--epoch140-suffix-plan=/run/horizon140-suffix-plan/plan.json".into(),
            format!("--epoch140-suffix-plan-sha256={digest}"),
        ],
    ))
}

fn invocation_id_is_valid(id: &str) -> bool {
    id.len() == 32
        && id
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && id.bytes().any(|b| b != b'0')
}

fn is_released(path: &Path, invocation: &str) -> io::Result<bool> {
    let meta = match fs::symlink_metadata(path) {
        Ok(meta) => meta,
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Ok(false),
        Err(error) => return Err(error),
    };
    if !meta.is_file()
        || meta.uid() != 0
        || meta.nlink() != 1
        || meta.mode() & 0o7777 != 0o444
        || meta.len() != 32
    {
        return Err(io::Error::other(format!(
            "invalid epoch {EPOCH} release file"
        )));
    }
    let file = fs::File::open(path)?;
    let opened = file.metadata()?;
    if (opened.dev(), opened.ino()) != (meta.dev(), meta.ino())
        || io::read_to_string(file)? != invocation
    {
        return Err(io::Error::other(
            "release belongs to a different invocation",
        ));
    }
    Ok(true)
}

#[cfg(epoch143_first_hourly)]
fn check_bootstrap_binding(args: &[String]) -> io::Result<()> {
    let path = args
        .iter()
        .find_map(|argument| argument.strip_prefix("--snapshot-archive="))
        .ok_or_else(|| io::Error::other("missing epoch 143 snapshot argument"))?;
    checked_143_snapshot(path, 3_714_834_246)
}

#[cfg(any(epoch143_first_hourly, epoch143_second_hourly, epoch143_third_hourly, epoch143_fourth_hourly, epoch143_fifth_hourly, epoch143_sixth_hourly, epoch143_seventh_hourly, epoch143_eighth_hourly, epoch143_ninth_hourly, epoch143_tenth_hourly, epoch143_eleventh_hourly, epoch143_twelfth_hourly, epoch143_thirteenth_hourly, epoch143_fourteenth_hourly, epoch143_fifteenth_hourly, epoch143_sixteenth_hourly, epoch143_seventeenth_hourly, epoch143_eighteenth_hourly, epoch143_nineteenth_hourly, epoch143_twentieth_hourly, epoch143_twentyfirst_hourly))]
fn checked_143_snapshot(path: &str, bytes: u64) -> io::Result<()> {
    let mut snapshot = fs::File::open(path)
        .map_err(|error| io::Error::new(error.kind(), format!("{path}: {error}")))?;
    let metadata = snapshot.metadata()?;
    let mut header = [0; 4];
    io::Read::read_exact(&mut snapshot, &mut header)?;
    if !metadata.is_file() || metadata.len() != bytes || header != [0x28, 0xb5, 0x2f, 0xfd] {
        return Err(io::Error::other(format!(
            "different epoch 143 snapshot at {path}"
        )));
    }
    eprintln!(
        "epoch 143 bootstrap binding {path} device={} inode={} bytes={}",
        metadata.dev(),
        metadata.ino(),
        metadata.len()
    );
    Ok(())
}

#[cfg(any(epoch143_second_hourly, epoch143_third_hourly, epoch143_fourth_hourly, epoch143_fifth_hourly, epoch143_sixth_hourly, epoch143_seventh_hourly, epoch143_eighth_hourly, epoch143_ninth_hourly, epoch143_tenth_hourly, epoch143_eleventh_hourly, epoch143_twelfth_hourly, epoch143_thirteenth_hourly, epoch143_fourteenth_hourly, epoch143_fifteenth_hourly, epoch143_sixteenth_hourly, epoch143_seventeenth_hourly, epoch143_eighteenth_hourly, epoch143_nineteenth_hourly, epoch143_twentieth_hourly, epoch143_twentyfirst_hourly))]
fn hourly143_args(digest: &str) -> io::Result<Vec<String>> {
    if digest.len() != 64
        || !digest
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        || !digest.bytes().any(|b| b != b'0')
    {
        return Err(io::Error::other("invalid epoch 143 hourly plan digest"));
    }
    Ok(vec![
        EPOCH.to_string(),
        RUN.into(),
        "--verify".into(),
        format!("{PLAN_FLAG}={ALIAS}/plan.json"),
        format!("{PLAN_FLAG}-sha256={digest}"),
    ])
}

#[cfg(any(epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088, epoch169_from_73417069, epoch169_from_73423877, epoch169_from_73430871, epoch169_from_73368852, epoch169_from_73361960, epoch169_from_73355110, epoch169_from_73348190, epoch169_from_73341365, epoch169_from_73334571, epoch169_from_73327837, epoch169_from_73320933, epoch169_from_73314141, epoch169_from_73307237, epoch169_from_73300335, epoch169_from_73293577, epoch169_from_73286733, epoch169_from_73279774, epoch169_from_73272879, epoch169_from_73265924_third, epoch162_fifth_third, epoch162_sixth_hourly, epoch162_seventh_hourly, epoch162_eighth_hourly, epoch162_ninth_hourly, epoch162_tenth_hourly, epoch162_eleventh_hourly, epoch162_twelfth_hourly, epoch162_thirteenth_hourly, epoch162_fourteenth_hourly, epoch162_fifteenth_hourly, epoch162_sixteenth_hourly, epoch162_seventeenth_hourly, epoch162_eighteenth_hourly, epoch162_nineteenth_hourly, epoch162_twentieth_hourly, epoch162_twentyfirst_hourly, epoch162_twentysecond_hourly, epoch162_twentythird_hourly, epoch162_twentyfourth_hourly, epoch162_twentyfifth_hourly, epoch162_twentysixth_hourly, epoch162_twentyseventh_hourly, epoch162_twentyeighth_hourly, epoch162_twentyninth_hourly, epoch162_thirtieth_hourly, epoch162_thirtyfirst_hourly, epoch162_thirtysecond_hourly, epoch162_thirtythird_hourly, epoch162_thirtyfourth_hourly, epoch162_thirtyfifth_hourly, epoch162_thirtysixth_hourly, epoch162_thirtyseventh_hourly, epoch162_thirtyeighth_hourly))]
mod held_indexes;

fn main() -> io::Result<()> {
    #[cfg(any(epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088, epoch169_from_73417069, epoch169_from_73423877, epoch169_from_73430871, epoch169_from_73368852, epoch169_from_73361960, epoch169_from_73355110, epoch169_from_73348190, epoch169_from_73341365, epoch169_from_73334571, epoch169_from_73327837, epoch169_from_73320933, epoch169_from_73314141, epoch169_from_73307237, epoch169_from_73300335, epoch169_from_73293577, epoch169_from_73286733, epoch169_from_73279774, epoch169_from_73272879, epoch169_from_73265924_third, epoch162_fifth_third, epoch162_sixth_hourly, epoch162_seventh_hourly, epoch162_eighth_hourly, epoch162_ninth_hourly, epoch162_tenth_hourly, epoch162_eleventh_hourly, epoch162_twelfth_hourly, epoch162_thirteenth_hourly, epoch162_fourteenth_hourly, epoch162_fifteenth_hourly, epoch162_sixteenth_hourly, epoch162_seventeenth_hourly, epoch162_eighteenth_hourly, epoch162_nineteenth_hourly, epoch162_twentieth_hourly, epoch162_twentyfirst_hourly, epoch162_twentysecond_hourly, epoch162_twentythird_hourly, epoch162_twentyfourth_hourly, epoch162_twentyfifth_hourly, epoch162_twentysixth_hourly, epoch162_twentyseventh_hourly, epoch162_twentyeighth_hourly, epoch162_twentyninth_hourly, epoch162_thirtieth_hourly, epoch162_thirtyfirst_hourly, epoch162_thirtysecond_hourly, epoch162_thirtythird_hourly, epoch162_thirtyfourth_hourly, epoch162_thirtyfifth_hourly, epoch162_thirtysixth_hourly, epoch162_thirtyseventh_hourly, epoch162_thirtyeighth_hourly))]
    if env::args_os().len() == 2 && env::args_os().nth(1).as_deref() == Some(std::ffi::OsStr::new("--qualify-held-indexes")) {
        return held_indexes::fixture(Path::new(RUN));
    }
    #[cfg(epoch140_suffix)]
    let (executable, args) = recording_command()?;
    #[cfg(not(any(epoch140_suffix, epoch143_first_hourly, epoch143_second_hourly, epoch143_third_hourly, epoch143_fourth_hourly, epoch143_fifth_hourly, epoch143_sixth_hourly, epoch143_seventh_hourly, epoch143_eighth_hourly, epoch143_ninth_hourly, epoch143_tenth_hourly, epoch143_eleventh_hourly, epoch143_twelfth_hourly, epoch143_thirteenth_hourly, epoch143_fourteenth_hourly, epoch143_fifteenth_hourly, epoch143_sixteenth_hourly, epoch143_seventeenth_hourly, epoch143_eighteenth_hourly, epoch143_nineteenth_hourly, epoch143_twentieth_hourly, epoch143_twentyfirst_hourly)))]
    let (executable, args) = (format!("{ALIAS}/jetstreamer-node"), replay_args());
    #[cfg(epoch143_first_hourly)]
    let (executable, args) = (NODE, replay_args());
    #[cfg(epoch143_first_hourly)]
    if env::args_os().nth(1).as_deref() == Some(std::ffi::OsStr::new("--check-bootstrap-binding"))
        && env::args_os().len() == 2
    {
        return check_bootstrap_binding(&args);
    }
    #[cfg(any(epoch143_second_hourly, epoch143_third_hourly, epoch143_fourth_hourly, epoch143_fifth_hourly, epoch143_sixth_hourly, epoch143_seventh_hourly, epoch143_eighth_hourly, epoch143_ninth_hourly, epoch143_tenth_hourly, epoch143_eleventh_hourly, epoch143_twelfth_hourly, epoch143_thirteenth_hourly, epoch143_fourteenth_hourly, epoch143_fifteenth_hourly, epoch143_sixteenth_hourly, epoch143_seventeenth_hourly, epoch143_eighteenth_hourly, epoch143_nineteenth_hourly, epoch143_twentieth_hourly, epoch143_twentyfirst_hourly))]
    let (executable, args) = {
        let arguments = env::args().skip(1).collect::<Vec<_>>();
        let [argument] = arguments.as_slice() else {
            return Err(io::Error::other(
                "expected the epoch 143 hourly plan digest",
            ));
        };
        let snapshot = Path::new(RUN).join(SNAPSHOT);
        let snapshot = snapshot.to_str().expect("static epoch 143 bootstrap path");
        if argument == "--check-bootstrap-binding" {
            return checked_143_snapshot(snapshot, SNAPSHOT_BYTES);
        }
        let args = hourly143_args(argument)?;
        checked_143_snapshot(snapshot, SNAPSHOT_BYTES)?;
        (format!("{ALIAS}/jetstreamer-node"), args)
    };
    #[cfg(not(any(epoch140_suffix, epoch143_second_hourly, epoch143_third_hourly, epoch143_fourth_hourly, epoch143_fifth_hourly, epoch143_sixth_hourly, epoch143_seventh_hourly, epoch143_eighth_hourly, epoch143_ninth_hourly, epoch143_tenth_hourly, epoch143_eleventh_hourly, epoch143_twelfth_hourly, epoch143_thirteenth_hourly, epoch143_fourteenth_hourly, epoch143_fifteenth_hourly, epoch143_sixteenth_hourly, epoch143_seventeenth_hourly, epoch143_eighteenth_hourly, epoch143_nineteenth_hourly, epoch143_twentieth_hourly, epoch143_twentyfirst_hourly)))]
    if env::args_os().len() != 1 {
        return Err(io::Error::other(format!(
            "unexpected epoch {EPOCH} gate arguments"
        )));
    }
    let invocation = env::var("INVOCATION_ID").map_err(io::Error::other)?;
    let process = fs::metadata("/proc/self")?;
    if !invocation_id_is_valid(&invocation)
        || fs::read_to_string("/proc/self/cgroup")?.trim() != format!("0::/system.slice/{UNIT}")
        || (process.uid(), process.gid()) != (1001, 1003)
    {
        return Err(io::Error::other(format!(
            "unexpected epoch {EPOCH} gate identity"
        )));
    }
    #[cfg(epoch143_first_hourly)]
    check_bootstrap_binding(&args)?;
    // Keep the real producer's descriptors available to the independent guard-side check until exec.
    #[cfg(any(epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088, epoch169_from_73417069, epoch169_from_73423877, epoch169_from_73430871, epoch169_from_73368852, epoch169_from_73361960, epoch169_from_73355110, epoch169_from_73348190, epoch169_from_73341365, epoch169_from_73334571, epoch169_from_73327837, epoch169_from_73320933, epoch169_from_73314141, epoch169_from_73307237, epoch169_from_73300335, epoch169_from_73293577, epoch169_from_73286733, epoch169_from_73279774, epoch169_from_73272879, epoch169_from_73265924_third, epoch162_fifth_third, epoch162_sixth_hourly, epoch162_seventh_hourly, epoch162_eighth_hourly, epoch162_ninth_hourly, epoch162_tenth_hourly, epoch162_eleventh_hourly, epoch162_twelfth_hourly, epoch162_thirteenth_hourly, epoch162_fourteenth_hourly, epoch162_fifteenth_hourly, epoch162_sixteenth_hourly, epoch162_seventeenth_hourly, epoch162_eighteenth_hourly, epoch162_nineteenth_hourly, epoch162_twentieth_hourly, epoch162_twentyfirst_hourly, epoch162_twentysecond_hourly, epoch162_twentythird_hourly, epoch162_twentyfourth_hourly, epoch162_twentyfifth_hourly, epoch162_twentysixth_hourly, epoch162_twentyseventh_hourly, epoch162_twentyeighth_hourly, epoch162_twentyninth_hourly, epoch162_thirtieth_hourly, epoch162_thirtyfirst_hourly, epoch162_thirtysecond_hourly, epoch162_thirtythird_hourly, epoch162_thirtyfourth_hourly, epoch162_thirtyfifth_hourly, epoch162_thirtysixth_hourly, epoch162_thirtyseventh_hourly, epoch162_thirtyeighth_hourly))]
    let _indexes = held_indexes::open(Path::new(RUN))?;
    #[cfg(epoch166_capture_repair)]
    capture_gate::verify_worker()?;
    let release = Path::new(ALIAS).join("barrier/allow");
    let started = Instant::now();
    let mut next_heartbeat = started + HEARTBEAT_INTERVAL;
    eprintln!(
        "epoch {EPOCH}: invocation {invocation} waiting at most {} seconds for guard and capacity release",
        RELEASE_TIMEOUT.as_secs()
    );
    while started.elapsed() < RELEASE_TIMEOUT {
        if is_released(&release, &invocation)? {
            eprintln!(
                "epoch {EPOCH}: invocation {invocation} released after {} seconds through slot {TERMINAL_SLOT}",
                started.elapsed().as_secs()
            );
            #[cfg(epoch166_capture_repair)]
            capture_gate::verify_worker()?;
            return Err(Command::new(executable).args(args).exec());
        }
        if Instant::now() >= next_heartbeat {
            eprintln!(
                "epoch {EPOCH}: invocation {invocation} still waiting for guard and capacity release, {} seconds remaining",
                RELEASE_TIMEOUT.saturating_sub(started.elapsed()).as_secs()
            );
            next_heartbeat += HEARTBEAT_INTERVAL;
        }
        thread::sleep(Duration::from_millis(200));
    }
    Err(io::Error::other(format!(
        "epoch {EPOCH} guard and capacity release expired"
    )))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn invocation_identity() {
        assert!(invocation_id_is_valid("0123456789abcdef0123456789abcdef"));
        for id in [
            "",
            "00000000000000000000000000000000",
            "0123456789abcdef0123456789abcdeG",
        ] {
            assert!(!invocation_id_is_valid(id));
        }
    }

    #[test]
    #[cfg(any(epoch143_second_hourly, epoch143_third_hourly, epoch143_fourth_hourly, epoch143_fifth_hourly, epoch143_sixth_hourly, epoch143_seventh_hourly, epoch143_eighth_hourly, epoch143_ninth_hourly, epoch143_tenth_hourly, epoch143_eleventh_hourly, epoch143_twelfth_hourly, epoch143_thirteenth_hourly, epoch143_fourteenth_hourly, epoch143_fifteenth_hourly, epoch143_sixteenth_hourly, epoch143_seventeenth_hourly, epoch143_eighteenth_hourly, epoch143_nineteenth_hourly, epoch143_twentieth_hourly, epoch143_twentyfirst_hourly))]
    fn hourly_143_uses_exact_plan_and_private_run() {
        let digest = "b".repeat(64);
        let args = hourly143_args(&digest).unwrap();
        assert_eq!(&args[..3], ["143", RUN, "--verify"]);
        assert_eq!(
            args[3],
            format!("{PLAN_FLAG}={ALIAS}/plan.json")
        );
        assert_eq!(args[4], format!("{PLAN_FLAG}-sha256={digest}"));
        assert!(hourly143_args(&"0".repeat(64)).is_err());
        #[cfg(epoch143_fourth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-fourth-hourly-plan=/run/horizon143-fourth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_808_486);
            assert_eq!(SNAPSHOT_BYTES, 2_500_844_205);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61801662-3BhFc2Ga2gPdev2PoPzuErBNUSKPLG1bqgKReUVceMjo.tar.zst"));
        }
        #[cfg(epoch143_fifth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-fifth-hourly-plan=/run/horizon143-fifth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_818_362);
            assert_eq!(SNAPSHOT_BYTES, 2_453_854_177);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61808486-5qhGfL5MJfRH29J3S5qaKJQCtZ9gdTA3PouBy97gAWoM.tar.zst"));
        }
        #[cfg(epoch143_sixth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-sixth-hourly-plan=/run/horizon143-sixth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_819_933);
            assert_eq!(SNAPSHOT_BYTES, 2_398_454_039);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61818362-8KBaz3kPazQ7DtjFp9ppYQBLoGCST42KaMquSQN9FSnT.tar.zst"));
        }
        #[cfg(epoch143_seventh_hourly)]
        {
            assert_eq!(args[3], "--epoch143-seventh-hourly-plan=/run/horizon143-seventh-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_825_621);
            assert_eq!(SNAPSHOT_BYTES, 2_444_393_233);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61819933-GEFRxDwbhUyaUrr8VNnv3doxPkXG6HEEcR7qYSnXPYqY.tar.zst"));
        }
        #[cfg(epoch143_eighth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-eighth-hourly-plan=/run/horizon143-eighth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_827_172);
            assert_eq!(SNAPSHOT_BYTES, 2_576_338_171);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61825621-8VNYe67ypqhFGh2xqQR2ZTBsLioUeMvkuodDAxAyw6ca.tar.zst"));
        }
        #[cfg(epoch143_ninth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-ninth-hourly-plan=/run/horizon143-ninth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_832_751);
            assert_eq!(SNAPSHOT_BYTES, 2_195_818_006);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61827172-FEpBYB8fVMcznbJddhJMHLvnQHfZb91Q9Qrdv8rNFPBG.tar.zst"));
        }
        #[cfg(epoch143_tenth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-tenth-hourly-plan=/run/horizon143-tenth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_834_190);
            assert_eq!(SNAPSHOT_BYTES, 2_323_064_437);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61832751-DdAjW4epdx8kDSdS2Pzgg8cJhU5b2Me7ryBBRErfGfz4.tar.zst"));
        }
        #[cfg(epoch143_eleventh_hourly)]
        {
            assert_eq!(args[3], "--epoch143-eleventh-hourly-plan=/run/horizon143-eleventh-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_841_193);
            assert_eq!(SNAPSHOT_BYTES, 2_315_228_280);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61834190-3Eu9uUsdiGBTKNy6AL1qgQLAFNDGuBFkzKeQSgCSfxPH.tar.zst"));
        }

        #[cfg(epoch143_twelfth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-twelfth-hourly-plan=/run/horizon143-twelfth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_848_377);
            assert_eq!(SNAPSHOT_BYTES, 2_795_213_789);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61841193-4LyzhPqfRw1nLdMKh7JQPdCqEWXTJqjJ4SLCNe3aYE7f.tar.zst"));
        }
        #[cfg(epoch143_thirteenth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-thirteenth-hourly-plan=/run/horizon143-thirteenth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_855_654);
            assert_eq!(SNAPSHOT_BYTES, 2_675_632_083);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61848377-AyZrx2cckLaEziiGF56azVNugdvMaW4ZEPFkCKStcWqV.tar.zst"));
        }
        #[cfg(epoch143_fourteenth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-fourteenth-hourly-plan=/run/horizon143-fourteenth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_862_719);
            assert_eq!(SNAPSHOT_BYTES, 2_751_360_112);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61855654-rwGcUChvCWus8BAd632SSWpLetc8rM4AUD2ATTnoSnH.tar.zst"));
        }

        #[cfg(epoch143_fifteenth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-fifteenth-hourly-plan=/run/horizon143-fifteenth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_869_844);
            assert_eq!(SNAPSHOT_BYTES, 3_034_973_666);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61862719-VWtZnmGgAS3WpPaW1csAh4aNXZfVfKHsrRfws8rjK4n.tar.zst"));
        }

        #[cfg(epoch143_sixteenth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-sixteenth-hourly-plan=/run/horizon143-sixteenth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_877_090);
            assert_eq!(SNAPSHOT_BYTES, 3_096_848_288);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61869844-8ghnBweXjzUCnmtt7SdYZeFqodB3pfKkQFCfc8GZMVgw.tar.zst"));
        }

        #[cfg(epoch143_seventeenth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-seventeenth-hourly-plan=/run/horizon143-seventeenth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_884_019);
            assert_eq!(SNAPSHOT_BYTES, 3_129_247_050);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61877090-FRQ347GUgNcvea85t9ZthtPMKTjacHMFtXRhMh2RKWyX.tar.zst"));
        }

        #[cfg(epoch143_eighteenth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-eighteenth-hourly-plan=/run/horizon143-eighteenth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_891_315);
            assert_eq!(SNAPSHOT_BYTES, 3_401_838_726);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61884019-6it7R87gAQD1Mvh4cTeyXznvzKZ4N4gV4T2yRKkuGbsW.tar.zst"));
        }
        #[cfg(epoch143_nineteenth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-nineteenth-hourly-plan=/run/horizon143-nineteenth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_898_774);
            assert_eq!(SNAPSHOT_BYTES, 3_216_406_939);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61891315-GWyaC5zTJ1CdkBddtg87pEHHzG3gTMErDgdbNx2wfoaR.tar.zst"));
        }
        #[cfg(epoch143_twentieth_hourly)]
        {
            assert_eq!(args[3], "--epoch143-twentieth-hourly-plan=/run/horizon143-twentieth-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_906_103);
            assert_eq!(SNAPSHOT_BYTES, 3_477_456_358);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61898774-3jXL6aoqMtZeG1DuDe6FLCjHrVDhJFmDqwWjZHsL4QCF.tar.zst"));
        }

        #[cfg(epoch143_twentyfirst_hourly)]
        {
            assert_eq!(args[3], "--epoch143-twentyfirst-hourly-plan=/run/horizon143-twentyfirst-hourly-v1/plan.json");
            assert_eq!(TERMINAL_SLOT, 61_913_346);
            assert_eq!(SNAPSHOT_BYTES, 3_483_932_251);
            assert!(Path::new(SNAPSHOT).is_absolute());
            assert!(SNAPSHOT.ends_with("/intake/snapshot-61906103-7aBzXSJMi4VT9fEqNS1pgDC72yoJGidnZLFZU8CCaQ4S.tar.zst"));
        }
    }

    #[test]
    #[cfg(not(any(epoch140_suffix, epoch143_second_hourly, epoch143_third_hourly, epoch143_fourth_hourly, epoch143_fifth_hourly, epoch143_sixth_hourly, epoch143_seventh_hourly, epoch143_eighth_hourly, epoch143_ninth_hourly, epoch143_tenth_hourly, epoch143_eleventh_hourly, epoch143_twelfth_hourly, epoch143_thirteenth_hourly, epoch143_fourteenth_hourly, epoch143_fifteenth_hourly, epoch143_sixteenth_hourly, epoch143_seventeenth_hourly, epoch143_eighteenth_hourly, epoch143_nineteenth_hourly, epoch143_twentieth_hourly, epoch143_twentyfirst_hourly)))]
    fn replay_uses_the_pinned_snapshot_and_private_bounded_output() {
        let args = replay_args();
        assert_eq!(args[0], EPOCH.to_string());
        assert_eq!(args[2], "--verify");
        assert_eq!(args[3], format!("--snapshot-archive={ALIAS}/{SNAPSHOT}"));
        #[cfg(epoch162_third_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70004937");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-third-replay-v1/snapshot-69998119-Cmbv2avQ6y6D56iiii81s5Yk7tTBtPnH13G6di6DTCrd.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_sixth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70025974");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-sixth-replay-v1/snapshot-70019040-DY9btXjTYZxTpmgmLZUkBhYXXqoGJzF1Ah1sUjMj44gn.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_seventh_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70032960");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-seventh-replay-v1/snapshot-70025974-R1vVQ29yCi9w8Juts8YazzvL37BqXoFLUm34mRbrfZR.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_eighth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70040023");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-eighth-replay-v1/snapshot-70032960-9Jqxu47TzDTCiZr7viAN7dhzzeSAudpfDVkFYhBuZSau.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_ninth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70046940");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-ninth-replay-v1/snapshot-70040023-9s16AtJvHzB95LdM94hub3JuEv7RPPWB9eRwYEdDLisX.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_tenth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70054025");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-tenth-replay-v1/snapshot-70046940-5RpxFj3LQqZh2uNzaVkSkPgrCQPR4eyM1wp81HYHzS7R.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_eleventh_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70061148");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-eleventh-replay-v1/snapshot-70054025-3aZyQZyzvEtKDtShmwnQnJZg5dkyotQghpMeMFgSCN7D.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twelfth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70068166");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twelfth-replay-v1/snapshot-70061148-Bfrz1eoGvkepRJgQCCWfLSCjkXZ1p7MudXXDmHruKUmi.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_thirteenth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70075056");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirteenth-replay-v1/snapshot-70068166-7spSZAMzUY2A4i1ympdbGebpsW1SrbeH4DP61jDton1e.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_fourteenth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70082390");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-fourteenth-replay-v1/snapshot-70075056-5iQvHbegZExWeUrvEdHUnhD6FTMqyWbgk4S6nwcBRFuA.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_fifteenth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70089329");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-fifteenth-replay-v1/snapshot-70082390-GbGLZQMWbcjV5wA6aqDTuBNB81cVRK61egp4B4LEvd35.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_sixteenth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70096377");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-sixteenth-replay-v1/snapshot-70089329-5ExFFPy6S3JqA7EWfQRHZSWBqh4G7GcEuaWCbjwjWkd8.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_seventeenth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70103510");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-seventeenth-replay-v1/snapshot-70096377-3PxkBbWVHeLcLV1Y4BhvHAkb51r8W6bVujyvbvP2qkvp.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_eighteenth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70110406");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-eighteenth-replay-v1/snapshot-70103510-GXLUUGZQCx5vDT6gdvRTDbPtXeHFntcfEi6X6F7tGZZH.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_nineteenth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70117620");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-nineteenth-replay-v1/snapshot-70110406-G6Pw1CbjEZVWuvAKE5TxNw8b8HoaNV7U14oNqBTRmrk8.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentieth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70124613");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentieth-replay-v1/snapshot-70117620-GvcDw4xWnHThFB5F9GwoEe4SEkCCR8fS5wu75NktYKap.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentyfirst_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70131572");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentyfirst-replay-v1/snapshot-70124613-EHrwjRjwzGAcFJb8KXqgrw9Fmcfx2LkHqLPiXZxETLSW.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentysecond_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70138705");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentysecond-replay-v1/snapshot-70131572-5Zef9b9FUFafouMjUq3U4Mxx5iJBHQXmAM5taXyMmqwP.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentythird_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70145977");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentythird-replay-v1/snapshot-70138705-91cu9Y5ZKpNN111ziYSco4fAv8MgNqNfFqAxBq4oMNzG.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentyfourth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70153012");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentyfourth-replay-v1/snapshot-70145977-8MXPnCBMuwToQ4RkPNqFhPoNvR8EKLcevjuQADejXyGW.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentyfifth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70160025");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentyfifth-replay-v1/snapshot-70153012-7via5tT7ucVh4QEHpmvWRM1Uh5rYWqxLGtGrwkN2Y274.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentysixth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70167291");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentysixth-replay-v1/snapshot-70160025-3bM5xnMrAE6SmTMZi3YKFdajhCGPvnhiypQ851Z9VfgS.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentyseventh_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70174378");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentyseventh-replay-v1/snapshot-70167291-2GFUG9YCez1EXSB1FSgdXeYfyaDJZsenjjX52m4JUPBM.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentyeighth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70181610");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentyeighth-replay-v1/snapshot-70174378-CMXB1nX3H2YjNmaKY6uxK8qgN2Zu3pxpQEkafh7ptrEB.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_twentyninth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70188850");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-twentyninth-replay-v1/snapshot-70181610-4s9BHnAotWioaawEAKYJvnv712iXXWqiUjg4DstQE63k.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }

        #[cfg(epoch162_thirtieth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70195790");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtieth-replay-v1/snapshot-70188850-3nUL8sRhFbZ5pJWvFPk6dAHofPk5GHgZ444SqNj7hhR7.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }

        #[cfg(epoch162_thirtyfirst_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70202955");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtyfirst-replay-v1/snapshot-70195790-87sf8eRY3Q1tNb8cBGhPC9DbpVNvSQkRZ7Ay3Yn2v1Md.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }

        #[cfg(epoch162_thirtysecond_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70210048");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtysecond-replay-v1/snapshot-70202955-9tKr9LCi2UkLwnX4okzmbG21q3reptnkpv9eSjbKDLok.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_thirtythird_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70216997");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtythird-replay-v1/snapshot-70210048-J3uLUAUnmGpSLoNVsZaQM6TA7iDshWu7uSGpQNxJjHYp.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }

        #[cfg(epoch162_thirtyfourth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70224185");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtyfourth-replay-v1/snapshot-70216997-GzXBPJTDT6xBoxAj7aLbkPtNpuKFwbmS7f8mFJeC3J5C.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }

        #[cfg(epoch162_thirtyfifth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70231234");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtyfifth-replay-v1/snapshot-70224185-36pSpr3THfWZA6FiGkqdfRfksKcbMzMEBvy3G2cTZGD6.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }

        #[cfg(epoch162_thirtysixth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70238358");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtysixth-replay-v1/snapshot-70231234-AACvwiibaYVTEHjgvLpbBYbfoCU1ffZAzVQ5gAArm3nv.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }

        #[cfg(epoch162_thirtyseventh_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70245348");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtyseventh-replay-v1/snapshot-70238358-9JiufpkJUnkaFSHnMnApTAUKaWtVFWXVYFs4RUsFBF2G.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_thirtyeighth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70252148");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-thirtyeighth-replay-v1/snapshot-70245348-6RjW5BgRngKwRSW46aDgqbBhSQHKCNnreTNYRq1YWFov.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_fourth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70011988");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-fourth-replay-v1/snapshot-70004937-BVgorPzTqjU93J25eC7AxY4H16eC16mVeUdKPS191vBj.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_fifth_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(args[7], "--qualification-end-slot=70019040");
            #[cfg(not(any(epoch162_fifth_retry, epoch162_fifth_third)))]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-fifth-replay-v1/snapshot-70011988-BC6c3vsSRrxWNRDrrgxHMxaKBKE2RHUqye7b1FcohFXs.tar.zst");
            #[cfg(epoch162_fifth_retry)]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-fifth-replay-v2/snapshot-70011988-BC6c3vsSRrxWNRDrrgxHMxaKBKE2RHUqye7b1FcohFXs.tar.zst");
            #[cfg(epoch162_fifth_third)]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-162-fifth-replay-v3/snapshot-70011988-BC6c3vsSRrxWNRDrrgxHMxaKBKE2RHUqye7b1FcohFXs.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, not(any(epoch169_from_73252243, epoch169_from_73259077, epoch169_from_73265924, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088, epoch169_from_73417069, epoch169_from_73423877, epoch169_from_73430871))))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73252243");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73245218-v1/snapshot-73245218-5aXCD1ZXBe3fPYtrxvFkDvSvz8x68XiRmWfoEnLVLPif.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73252243))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73259077");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73252243-v1/snapshot-73252243-3k1wreU6k4yh6YtwL3FkSrHYEnveNKWqmdjrAcrtdpaR.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73259077))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73265924");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73259077-v1/snapshot-73259077-6retkises4FYptyD13aqdizhcoNktxgUU5qkzXy7wZej.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73279774))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73286733");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73279774-v1/snapshot-73279774-74WD2Zrr5KVacKbUgNW5568EFRUcpq75J8Ho2CUY5Lof.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73286733))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73293577");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73286733-v1/snapshot-73286733-YJ1ZfdorRjtatxaxZT8nMNbEztLYwcUWzjudR9EWmmp.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73293577))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73300335");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73293577-v1/snapshot-73293577-7SokQ2NiuK2WLfcFrfUXgijYLADjKtc1q5QAifgLwFHg.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73300335))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73307237");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73300335-v1/snapshot-73300335-3rnAfQaKrKKspJnBqEF5ZH4wDobhfntKucB6nYnUhaxG.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73307237))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73314141");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73307237-v1/snapshot-73307237-DDYBbS9ZYi8CxtkUi4EuFVBtA7isV6K3nZ1ddp4DRrNc.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73314141))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73320933");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73314141-v1/snapshot-73314141-eCAJLBCwCrbWA88JJTbXeFCnen1FWhYihjA8JuaWeRg.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73320933))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73327837");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73320933-v1/snapshot-73320933-ET9Dv6G4SKsE7PbtUMwievmPn4nidQYN5RhMeTvz5BWz.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73327837))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73334571");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73327837-v1/snapshot-73327837-2Fcq7kFzdtDhA7L1fVuCj9zSWqEnx5avhK65NScWHnK3.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73334571))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73341365");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73334571-v1/snapshot-73334571-ENxwaWbMf2ENwRxqXrG7tmiQP9sF1ZdLRfQcsu2acvEu.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73341365))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73348190");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73341365-v1/snapshot-73341365-62EwZK7uC6ZbEicooA7GzuwRp2XhRuKm8NNeZ8ZnWMXu.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73348190))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73355110");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73348190-v1/snapshot-73348190-F8CgBZZ4Pv7kvMHfSAsMcVHXnaeoFATZGqkG5PkcKF3L.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73355110))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73361960");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73355110-v1/snapshot-73355110-HJAUB9XRC5FUWEMaNNkeWKfPthyiKSgczaDpJAXvQq6Q.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73361960))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73368852");
            #[cfg(not(epoch169_from_73361960_retry))]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73361960-v1/snapshot-73361960-66Q2NymjP9CuWNNHibUgHTu7zy8pAd3xxkwEMekQTGqy.tar.zst");
            #[cfg(epoch169_from_73361960_retry)]
            {
                assert_eq!(UNIT, "horizon-qualify-169-from-73361960-20261130-v2.service");
                assert_eq!(RUN, "/home/sol/.jetstreamer-private/epoch169-from-73361960-20261130-v2");
                assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73361960-v2/snapshot-73361960-66Q2NymjP9CuWNNHibUgHTu7zy8pAd3xxkwEMekQTGqy.tar.zst");
            }
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73368852))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73375639");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73368852-v1/snapshot-73368852-4TqmJhb7GdRxKFizf2CZLNHcR8nRXWtRRaQUXsyQNb4t.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73375639))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73382400");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73375639-v1/snapshot-73375639-928WiMJWezVigPXurxUMAev6WvU6oVFWzavXu3RfqiSy.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73382400))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73389294");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73382400-v1/snapshot-73382400-CZvj7YGskcptJcozhbfSHoDvuGpcDbk7geJQykM5oS78.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73389294))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73396174");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73389294-v1/snapshot-73389294-GJrgc1H4LjWH19oequoE4iMXgMFcrj52QghANG9XHLvr.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73396174))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73403037");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73396174-v1/snapshot-73396174-SK3EFh16ZjqujAn8K9y8JH2gJxp63U9ZMb8Mq79FkBj.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73403037))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73410088");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73403037-v1/snapshot-73403037-8qY7X4h6MvT9GeMHDcsgP1h22XJEkjK5XCustDSnuCzn.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73410088))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73417069");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73410088-v1/snapshot-73410088-FYM7ub2hh51muQPfdcJgnyYy9PAdj4vu2c8n9cBXxa4C.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73417069))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73423877");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73417069-v1/snapshot-73417069-Dgh3uMfsT9Pr1oFRJhJQFzfboZfFeu1KE8zUS24tKgYT.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73423877))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73430871");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73423877-v1/snapshot-73423877-E4M8d6VdopcwDzRCbEr2t9sSLJn1hA22tWHhNGAGxLri.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73430871))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73437750");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73430871-v1/snapshot-73430871-amiRxuT3Zny8g2WZ7J5YRPQyWQoC6jUbDB2X15TWq7b.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73272879))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73279774");
            #[cfg(not(epoch169_from_73272879_retry))]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73272879-v1/snapshot-73272879-8Ns759bxbdG6yKeh2MQxeEdQGPzZSzVE9yrK8nh6mEmD.tar.zst");
            #[cfg(epoch169_from_73272879_retry)]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73272879-v2/snapshot-73272879-8Ns759bxbdG6yKeh2MQxeEdQGPzZSzVE9yrK8nh6mEmD.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(all(epoch169_following_hourly, epoch169_from_73265924))]
        {
            assert_eq!(args[0], "169");
            assert_eq!(args[7], "--qualification-end-slot=73272879");
            #[cfg(not(any(epoch169_from_73265924_retry, epoch169_from_73265924_third)))]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73265924-v1/snapshot-73265924-34DwxUh9yrUXQtwoygrh2aBqQR7ZeuuWfuKkjUZgRLeN.tar.zst");
            #[cfg(epoch169_from_73265924_retry)]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73265924-v2/snapshot-73265924-34DwxUh9yrUXQtwoygrh2aBqQR7ZeuuWfuKkjUZgRLeN.tar.zst");
            #[cfg(epoch169_from_73265924_third)]
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-169-from-73265924-v3/snapshot-73265924-34DwxUh9yrUXQtwoygrh2aBqQR7ZeuuWfuKkjUZgRLeN.tar.zst");
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/canonical-hashes.txt"));
        }
        #[cfg(epoch162_second_hourly)]
        {
            assert_eq!(args[0], "162");
            assert_eq!(
                args[4],
                format!("--epoch-hashes={ALIAS}/canonical-hashes.txt")
            );
            assert_eq!(args[7], "--qualification-end-slot=69998119");
            assert!(args[3].contains("snapshot-69991076-"));
        }
        #[cfg(not(any(
            epoch170_bridge,
            epoch141_first_hourly,
            epoch141_third_hourly,
            epoch143_first_hourly
        )))]
        assert_eq!(
            args[5],
            format!("--horizon-output={RUN}/ledger/epoch-{EPOCH}.diagnostic.jet")
        );
        #[cfg(epoch143_first_hourly)]
        {
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon143-first-hourly/bootstrap/snapshot-61775538-65YRW5KRaq6JezqoEc9rUqnmgfp7TjVw3koFbnMtbuun.tar.zst"
            );
            assert_eq!(
                args[4],
                format!("--epoch-hashes={ALIAS}/canonical-hashes.txt")
            );
            assert_eq!(
                args[5],
                format!("--horizon-output={RUN}/epoch-143-first-hourly.jet")
            );
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(
                (EPOCH, args[7].as_str()),
                (143, "--qualification-end-slot=61787631")
            );
        }
        #[cfg(epoch141_first_hourly)]
        assert_eq!(
            args,
            [
                "141",
                "/home/sol/.jetstreamer-private/epoch141-first-hourly-20261127-v1/ledger",
                "--verify",
                "--snapshot-archive=/run/horizon141-first-hourly/bootstrap/snapshot-60911751-GyFbDnPnUWrFStHKfwWC98xJpmBQKjLyJ9sMf2m6MrWR.tar.zst",
                "--epoch-hashes=/run/horizon141-first-hourly/epoch-hashes.txt",
                "--horizon-output=/home/sol/.jetstreamer-private/epoch141-first-hourly-20261127-v1/epoch-141-first-hourly.jet",
                "--replay-scratch=/home/sol/.jetstreamer-private/epoch141-first-hourly-20261127-v1/scratch",
                "--qualification-end-slot=60921282",
                "--epoch141-original-index=/run/horizon141-first-hourly/original/index.json",
                "--epoch141-original-index-sha256=fe38bd4ce018996349c10029720dd7f738340fb0ad30ce6b8577b9651bf87df3",
                "--epoch141-original-data=/run/horizon141-first-hourly/original/original-entries.data",
                "--epoch141-original-data-sha256=5605dd1ba08b7e790227b0efc388a74a02cdf665220d2455c3ed39f803feada0",
            ]
        );
        #[cfg(epoch141_third_hourly)]
        assert_eq!(
            args,
            [
                "141",
                "/home/sol/.jetstreamer-private/epoch141-third-hourly-20261127-v1/ledger",
                "--verify",
                "--snapshot-archive=/run/horizon141-third-hourly/bootstrap/snapshot-60928493-7jmzVuomxUeE3WeR1XStbdiH1EDVR61Kz44km6J2jwv2.tar.zst",
                "--epoch-hashes=/run/horizon141-third-hourly/epoch-hashes.txt",
                "--horizon-output=/home/sol/.jetstreamer-private/epoch141-third-hourly-20261127-v1/epoch-141-third-hourly.jet",
                "--replay-scratch=/home/sol/.jetstreamer-private/epoch141-third-hourly-20261127-v1/scratch",
                "--qualification-end-slot=60935310",
                "--epoch141-original-index=/run/horizon141-third-hourly/original/index.json",
                "--epoch141-original-index-sha256=fe38bd4ce018996349c10029720dd7f738340fb0ad30ce6b8577b9651bf87df3",
                "--epoch141-original-data=/run/horizon141-third-hourly/original/original-entries.data",
                "--epoch141-original-data-sha256=5605dd1ba08b7e790227b0efc388a74a02cdf665220d2455c3ed39f803feada0",
            ]
        );
        #[cfg(epoch170_bridge)]
        {
            assert_eq!(args[4], format!("--epoch-hashes={ALIAS}/bridge-hashes.txt"));
            assert_eq!(
                args[5],
                format!("--horizon-output={RUN}/ledger/epoch-170.bridge-73726716.jet")
            );
            assert_eq!(
                args[6],
                format!("--replay-scratch={RUN}/scratch/bridge-73726716")
            );
            assert_eq!(
                (EPOCH, args[7].as_str()),
                (170, "--qualification-end-slot=73726716")
            );
        }
        #[cfg(not(any(
            epoch170_suffix,
            epoch170_continuation,
            epoch141_first_hourly,
            epoch141_third_hourly,
            epoch143_first_hourly,
            epoch162_second_hourly,
            epoch162_third_hourly,
            epoch162_fourth_hourly,
            epoch162_fifth_hourly,
            epoch162_sixth_hourly,
            epoch162_seventh_hourly,
            epoch162_eighth_hourly,
            epoch162_ninth_hourly,
            epoch162_tenth_hourly,
            epoch162_eleventh_hourly,
            epoch162_twelfth_hourly,
            epoch162_thirteenth_hourly,
            epoch162_fourteenth_hourly,
            epoch162_fifteenth_hourly,
            epoch162_sixteenth_hourly,
            epoch162_seventeenth_hourly,
            epoch162_eighteenth_hourly,
            epoch162_nineteenth_hourly,
            epoch162_twentieth_hourly,
            epoch162_twentyfirst_hourly,
            epoch162_twentysecond_hourly,
            epoch162_twentythird_hourly,
            epoch162_twentyfourth_hourly,
            epoch162_twentyfifth_hourly,
            epoch162_twentysixth_hourly,
            epoch162_twentyseventh_hourly,
            epoch162_twentyeighth_hourly,
            epoch162_twentyninth_hourly,
            epoch162_thirtieth_hourly,
            epoch162_thirtyfirst_hourly,
            epoch162_thirtysecond_hourly,
            epoch162_thirtythird_hourly,
            epoch162_thirtyfourth_hourly,
            epoch162_thirtyfifth_hourly,
            epoch162_thirtysixth_hourly,
            epoch162_thirtyseventh_hourly,
            epoch162_thirtyeighth_hourly,
            epoch169_following_hourly,
            epoch166_next_checkpoint
        )))]
        assert_eq!(
            (EPOCH, args[7].as_str()),
            (166, "--qualification-end-slot=72004310")
        );
        #[cfg(all(epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72004310-20261202-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72004310-v1/snapshot-72004310-CSJ8EtuiTMeYbVcQDxvAcwo9Ni3w2i8jfj5x6nyUbW65.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72004310-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72010490");
        }
        #[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72010490-20261202-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72010490-v1/snapshot-72010490-37rXMaXQX4yCKSPma35kNZouGMkum7p5wXLqBhFZJYF7.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72010490-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72016542");
        }
        #[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72016542-20261203-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72016542-v1/snapshot-72016542-5w6dSf2pE7857uDnC6S2j4itqeEnStzYCAAtZyXP3UvX.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72016542-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72022913");
        }
        #[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72022913-20261203-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72022913-v1/snapshot-72022913-94DFE8QKBWEYBkbXBRZ3NsJ2Gsoxjbn4TnpyDDAtR3BZ.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72022913-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72029823");
        }
        #[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72029823-20261203-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72029823-v1/snapshot-72029823-2TPSu5vDiBzr6q5XC7edJiEpdkNKBN8jznDnLYQ91KHd.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72029823-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72036831");
        }
        #[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72036831-20261203-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72036831-v1/snapshot-72036831-eFydCdHVDf8NZtfpndqjXri48jJfMzc3dpVw85YzTpa.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72036831-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72043593");
        }
        #[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72043593-20261203-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72043593-v1/snapshot-72043593-sjRcCrWRSpjnP6Q2PBaxt8UvJkBfFWV4VZPEvtgEu2V.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72043593-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72050466");
        }
        #[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72050466-20261203-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72050466-v1/snapshot-72050466-98YtnJmBsY51zZ4ii3UzvqztR88fdiEMJ15jY9kXCZtb.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72050466-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72057246");
        }
        #[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72057246-20261204-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72057246-v1/snapshot-72057246-4WRzdr2iFbcrcp3STC3UmCGYRjYPXRFxjWie6Ygax1oQ.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72057246-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72064215");
        }
        #[cfg(epoch166_after_72064215)]
        {
            assert_eq!(EPOCH, 166);
            assert_eq!(UNIT, "horizon-qualify-166-from-72064215-20261204-v1.service");
            assert_eq!(
                args[3],
                "--snapshot-archive=/run/horizon-166-from-72064215-v1/snapshot-72064215-7JszP3xMXvkVoEYCdUVB1ddbr8WzECn16QRhcWTsYcyk.tar.zst"
            );
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-166-from-72064215-v1/canonical-hashes.txt");
            assert_eq!(args[7], "--qualification-end-slot=72070826");
        }
        #[cfg(all(epoch170_suffix, not(epoch170_bridge)))]
        assert_eq!(
            (EPOCH, args[7].as_str()),
            (170, "--qualification-end-slot=73879004")
        );
        #[cfg(epoch170_from_73746882)]
        {
            assert_eq!(EPOCH, 170);
            assert!(args[3].starts_with(
                "--snapshot-archive=/run/horizon-170-from-73746882-v1/snapshot-73746882-"
            ));
            assert_eq!(
                args[4],
                "--epoch-hashes=/run/horizon-170-from-73746882-v1/canonical-hashes.txt"
            );
            assert!(
                args[5].ends_with("/from-73746882-to-73766969-v1/ledger/epoch-170.diagnostic.jet")
            );
            assert_eq!(args[7], "--qualification-end-slot=73766969");
        }
        #[cfg(epoch170_from_73760367)]
        {
            assert_eq!(EPOCH, 170);
            assert!(args[3].starts_with(
                "--snapshot-archive=/run/horizon-170-from-73760367-v1/snapshot-73760367-"
            ));
            assert_eq!(
                args[4],
                "--epoch-hashes=/run/horizon-170-from-73760367-v1/canonical-hashes.txt"
            );
            #[cfg(not(epoch170_gap_ram_retry))]
            assert!(
                args[5].ends_with("/from-73760367-to-73766969-v1/ledger/epoch-170.diagnostic.jet")
            );
            #[cfg(all(
                epoch170_gap_ram_retry,
                not(any(epoch170_gap_ram_second, epoch170_gap_ram_third))
            ))]
            assert!(
                UNIT.contains("-73760367-ram-")
                    && args[5].ends_with(
                        "/from-73760367-to-73766969-ram-v1/ledger/epoch-170.diagnostic.jet"
                    )
            );
            #[cfg(all(epoch170_gap_ram_retry, epoch170_gap_ram_second))]
            assert!(
                UNIT.ends_with("-73760367-ram-20261128-v2.service")
                    && args[5].ends_with(
                        "/from-73760367-to-73766969-ram-v2/ledger/epoch-170.diagnostic.jet"
                    )
            );
            #[cfg(all(epoch170_gap_ram_retry, epoch170_gap_ram_third))]
            assert!(
                UNIT.ends_with("-73760367-ram-20261128-v3.service")
                    && args[5].ends_with(
                        "/from-73760367-to-73766969-ram-v3/ledger/epoch-170.diagnostic.jet"
                    )
            );
            assert_eq!(args[7], "--qualification-end-slot=73766969");
        }
        #[cfg(epoch170_from_73766969)]
        {
            assert_eq!(EPOCH, 170);
            #[cfg(epoch170_after_checkpoint_gap)]
            assert_eq!(
                UNIT,
                "horizon-qualify-170-from-73766969-gap-20261128-v1.service"
            );
            #[cfg(not(any(epoch170_after_checkpoint_gap, epoch170_after_floor_hourly)))]
            assert_eq!(
                UNIT,
                "horizon-qualify-170-from-73766969-20261127-v1.service"
            );
            assert!(args[3].starts_with(
                "--snapshot-archive=/run/horizon-170-from-73766969-v1/snapshot-73766969-"
            ));
            assert_eq!(
                args[4],
                "--epoch-hashes=/run/horizon-170-from-73766969-v1/canonical-hashes.txt"
            );
            #[cfg(not(epoch170_after_floor_hourly))]
            {
                assert!(args[5].ends_with("/from-73766969-to-73787145-v1/ledger/epoch-170.diagnostic.jet"));
                assert_eq!(args[7], "--qualification-end-slot=73787145");
            }
            #[cfg(epoch170_after_floor_hourly)]
            {
                assert_eq!(UNIT, "horizon-qualify-170-from-73766969-ram-20261128-v1.service");
                assert!(args[5].ends_with("/from-73766969-to-73773645-ram-v1/ledger/epoch-170.diagnostic.jet"));
                assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
                assert_eq!(args[7], "--qualification-end-slot=73773645");
            }
        }
        #[cfg(epoch170_from_73773645)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73773645-ram-20261128-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73773645-v1/snapshot-73773645-GEvQZbTmrNhrdazo7Ps8NB53WoMujqmsgQtrdCtEEhtG.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73773645-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73780397");
        }
        #[cfg(epoch170_from_73780397)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73780397-ram-20261128-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73780397-v1/snapshot-73780397-FoYysVkrEjbJZfUPAV5XRFwauzKYb85NKZ4BsfdsK3YE.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73780397-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73787145");
        }
        #[cfg(epoch170_from_73787145)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73787145-ram-20261128-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73787145-v1/snapshot-73787145-7j3rWLfnNNsTXQfh5M3x8DsyCpnYACYnPq9DnQPpkrB9.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73787145-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73794079");
        }
        #[cfg(epoch170_from_73794079)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73794079-ram-20261128-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73794079-v1/snapshot-73794079-5VEKJ2dpdUoKVLHBVBgx1wX5VEyhBRua4JVceJU4Gn28.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73794079-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73800728");
        }
        #[cfg(epoch170_from_73800728)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73800728-ram-20261130-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73800728-v1/snapshot-73800728-3ZE8Auw45gLpvvZMUH9yFnpLxPXLtDJYkozyLdus8GjD.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73800728-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73807326");
        }
        #[cfg(epoch170_from_73807326)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73807326-ram-20261130-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73807326-v1/snapshot-73807326-PitcJTAC7ZPZUwtqq9VuouBYRLrYKvJUCQuuXQsdVvj.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73807326-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73814094");
        }
        #[cfg(epoch170_from_73814094)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73814094-ram-20261130-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73814094-v1/snapshot-73814094-2rqs1jaSR7s9kYF744y3GkFtdBFCuafxsUtzcUJgvDub.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73814094-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73820715");
        }
        #[cfg(epoch170_from_73820715)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73820715-ram-20261130-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73820715-v1/snapshot-73820715-HNPMnFdmyAG9ov8Re513od6QBmiA7cFsVzQXKX9LLmWT.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73820715-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73827564");
        }
        #[cfg(epoch170_from_73827564)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73827564-ram-20261130-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73827564-v1/snapshot-73827564-271uyZV2YRb8wC62K4sZgrt94JyUAkTf3fivRaKtaDrz.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73827564-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73834369");
        }
        #[cfg(epoch170_from_73834369)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73834369-ram-20261130-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73834369-v1/snapshot-73834369-2BNuTFLX6WZgZym97yzS1yQQ2JaASexAhEbKRXBiYgCM.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73834369-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73841166");
        }
        #[cfg(epoch170_from_73841166)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73841166-ram-20261130-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73841166-v1/snapshot-73841166-AtDUUEqGSbAEXtccSwkd5DedegABP98ibC59qsXU5K35.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73841166-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73847915");
        }
        #[cfg(epoch170_from_73847915)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73847915-ram-20261201-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73847915-v1/snapshot-73847915-A3Rg2n3UHR1JDk15X9r8Uso57fiCTZDwsEu7JpcEnYyE.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73847915-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73854775");
        }
        #[cfg(epoch170_from_73854775)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73854775-ram-20261201-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73854775-v1/snapshot-73854775-HrPpPzvc1N9W5e5MFv5Aey5sCzJdkBjMNhYrEyLg1Bvn.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73854775-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73861391");
        }
        #[cfg(epoch170_from_73861391)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73861391-ram-20261201-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73861391-v1/snapshot-73861391-2r8HZxWHTrTFXD7swaackA67KhDytgK5eujyx7tPrCs1.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73861391-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73868047");
        }
        #[cfg(epoch170_from_73868047)]
        {
            assert_eq!(UNIT, "horizon-qualify-170-from-73868047-ram-20261201-v1.service");
            assert_eq!(args[0], "170");
            assert_eq!(args[3], "--snapshot-archive=/run/horizon-170-from-73868047-v1/snapshot-73868047-FNgx9iZYg9c276JhiLpUwwHrC3s9GEtAd2vp9kykp8MK.tar.zst");
            assert_eq!(args[4], "--epoch-hashes=/run/horizon-170-from-73868047-v1/canonical-hashes.txt");
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            assert_eq!(args[7], "--qualification-end-slot=73871796");
        }
        #[cfg(all(
            epoch170_continuation,
            not(any(
                epoch170_from_73746882,
                epoch170_from_73760367,
                epoch170_from_73766969,
                epoch170_from_73773645,
                epoch170_from_73780397,
                epoch170_from_73787145,
                epoch170_from_73794079,
                epoch170_from_73800728,
                epoch170_from_73807326,
                epoch170_from_73814094,
                epoch170_from_73820715,
                epoch170_from_73827564,
                epoch170_from_73834369,
                epoch170_from_73841166,
                epoch170_from_73847915,
                epoch170_from_73854775,
                epoch170_from_73861391,
                epoch170_from_73868047
            ))
        ))]
        {
            assert_eq!(EPOCH, 170);
            assert!(SNAPSHOT.starts_with("snapshot-73726716-"));
            assert_eq!(
                args[4],
                "--epoch-hashes=/run/horizon-170-from-73726716-v1/canonical-hashes.txt"
            );
            assert_eq!(args[6], format!("--replay-scratch={RUN}/scratch"));
            #[cfg(epoch170_continuation_short)]
            let (directory, end) = (
                "from-73726716-to-73746882-v1",
                "--qualification-end-slot=73746882",
            );
            #[cfg(not(epoch170_continuation_short))]
            let (directory, end) = (
                "from-73726716-to-73879004-v1",
                "--qualification-end-slot=73879004",
            );
            assert_eq!(Path::new(RUN).file_name().unwrap(), directory);
            assert_eq!(args[7], end);
        }
    }
}
