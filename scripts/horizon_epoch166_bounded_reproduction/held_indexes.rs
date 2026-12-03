//! Check the projections that the compact-index reader opens under the replay identity.
use std::{
    env, fs,
    io::{self, Read},
    os::unix::fs::MetadataExt,
    path::Path,
    thread,
    time::Duration,
};

#[cfg(epoch169_from_73279774)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73279774-held-index-fixture.service";
#[cfg(epoch169_from_73286733)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73286733-held-index-fixture.service";
#[cfg(epoch169_from_73293577)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73293577-held-index-fixture.service";
#[cfg(epoch169_from_73300335)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73300335-held-index-fixture.service";
#[cfg(epoch169_from_73307237)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73307237-held-index-fixture.service";
#[cfg(epoch169_from_73314141)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73314141-held-index-fixture.service";
#[cfg(epoch169_from_73320933)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73320933-held-index-fixture.service";
#[cfg(epoch169_from_73327837)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73327837-held-index-fixture.service";
#[cfg(epoch169_from_73334571)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73334571-held-index-fixture.service";
#[cfg(epoch169_from_73341365)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73341365-held-index-fixture.service";
#[cfg(epoch169_from_73348190)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73348190-held-index-fixture.service";
#[cfg(epoch169_from_73355110)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73355110-held-index-fixture.service";
#[cfg(all(epoch169_from_73361960, not(epoch169_from_73361960_retry)))]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73361960-held-index-fixture.service";
#[cfg(epoch169_from_73361960_retry)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73361960-retry-held-index-fixture.service";
#[cfg(epoch169_from_73368852)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73368852-held-index-fixture.service";
#[cfg(epoch169_from_73375639)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73375639-held-index-fixture.service";
#[cfg(epoch169_from_73382400)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73382400-held-index-fixture.service";
#[cfg(epoch169_from_73389294)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73389294-held-index-fixture.service";
#[cfg(epoch169_from_73396174)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73396174-held-index-fixture.service";
#[cfg(epoch169_from_73403037)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73403037-held-index-fixture.service";
#[cfg(epoch169_from_73410088)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73410088-held-index-fixture.service";
#[cfg(epoch169_from_73417069)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73417069-held-index-fixture.service";
#[cfg(epoch169_from_73423877)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73423877-held-index-fixture.service";
#[cfg(epoch169_from_73430871)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73430871-held-index-fixture.service";
#[cfg(all(epoch169_from_73272879, not(epoch169_from_73272879_retry)))]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73272879-held-index-fixture.service";
#[cfg(epoch169_from_73272879_retry)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73272879-retry-held-index-fixture.service";
#[cfg(epoch169_signed_final_tail)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-signed-tail-held-index-fixture.service";
#[cfg(epoch169_from_73265924_third)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-third-held-index-fixture.service";
#[cfg(any(epoch169_from_73265924_third, epoch169_from_73272879, epoch169_from_73279774, epoch169_from_73286733, epoch169_from_73293577, epoch169_from_73300335, epoch169_from_73307237, epoch169_from_73314141, epoch169_from_73320933, epoch169_from_73327837, epoch169_from_73334571, epoch169_from_73341365, epoch169_from_73348190, epoch169_from_73355110, epoch169_from_73361960, epoch169_from_73368852, epoch169_from_73375639, epoch169_from_73382400, epoch169_from_73389294, epoch169_from_73396174, epoch169_from_73403037, epoch169_from_73410088, epoch169_from_73417069, epoch169_from_73423877, epoch169_from_73430871, epoch169_signed_final_tail))]
const INDEXES: [(&str, u64); 3] = [
    ("168/epoch-168-bafyreigrdukjoi2647fzy7dbzbxcqygm54vogb6pbhhjhi6lowooruvnxa-mainnet-slot-to-cid.index", 15_210_704),
    ("169/epoch-169-bafyreibnyugrtsptq5qsj6tdweurgpzl55f75t7ku5r7wpxtia6e7gojbm-mainnet-slot-to-cid.index", 15_250_890),
    ("169/epoch-169-bafyreibnyugrtsptq5qsj6tdweurgpzl55f75t7ku5r7wpxtia6e7gojbm-mainnet-cid-to-offset-and-size.index", 4_322_853_290),
];

#[cfg(epoch170_signed_final_tail)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-170-signed-tail-held-index-fixture.service";
#[cfg(epoch170_signed_final_tail)]
const INDEXES: [(&str, u64); 4] = [
    ("170/epoch-170-bafyreia7an3ku7nhc6mwpqygmsldmq25yli5urrrtf4j75u7k4zwx2psc4-mainnet-cid-to-offset-and-size.index", 4_334_770_962),
    ("170/epoch-170-bafyreia7an3ku7nhc6mwpqygmsldmq25yli5urrrtf4j75u7k4zwx2psc4-mainnet-slot-to-cid.index", 15_077_987),
    ("171/epoch-171-bafyreig27y6ox7mf73r2fl62tsyduil3rtup63bbvytzbja5jkyejhw4b4-mainnet-cid-to-offset-and-size.index", 4_331_613_618),
    ("171/epoch-171-bafyreig27y6ox7mf73r2fl62tsyduil3rtup63bbvytzbja5jkyejhw4b4-mainnet-slot-to-cid.index", 15_007_982),
];

#[cfg(epoch162_fifth_third)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-fifth-third-held-index-fixture.service";
#[cfg(epoch162_sixth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-sixth-held-index-fixture.service";
#[cfg(epoch162_seventh_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-seventh-held-index-fixture.service";
#[cfg(epoch162_eighth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-eighth-held-index-fixture.service";
#[cfg(epoch162_ninth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-ninth-held-index-fixture.service";
#[cfg(epoch162_tenth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-tenth-held-index-fixture.service";
#[cfg(epoch162_eleventh_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-eleventh-held-index-fixture.service";
#[cfg(epoch162_twelfth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twelfth-held-index-fixture.service";
#[cfg(epoch162_thirteenth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirteenth-held-index-fixture.service";
#[cfg(epoch162_fourteenth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-fourteenth-held-index-fixture.service";
#[cfg(epoch162_fifteenth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-fifteenth-held-index-fixture.service";
#[cfg(epoch162_sixteenth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-sixteenth-held-index-fixture.service";
#[cfg(epoch162_seventeenth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-seventeenth-held-index-fixture.service";
#[cfg(epoch162_eighteenth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-eighteenth-held-index-fixture.service";
#[cfg(epoch162_nineteenth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-nineteenth-held-index-fixture.service";
#[cfg(epoch162_twentieth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentieth-held-index-fixture.service";
#[cfg(epoch162_twentyfirst_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentyfirst-held-index-fixture.service";
#[cfg(epoch162_twentysecond_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentysecond-held-index-fixture.service";
#[cfg(epoch162_twentythird_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentythird-held-index-fixture.service";
#[cfg(epoch162_twentyfourth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentyfourth-held-index-fixture.service";
#[cfg(epoch162_twentyfifth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentyfifth-held-index-fixture.service";
#[cfg(epoch162_twentysixth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentysixth-held-index-fixture.service";
#[cfg(epoch162_twentyseventh_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentyseventh-held-index-fixture.service";
#[cfg(epoch162_twentyeighth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentyeighth-held-index-fixture.service";
#[cfg(epoch162_twentyninth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-twentyninth-held-index-fixture.service";
#[cfg(epoch162_thirtieth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtieth-held-index-fixture.service";
#[cfg(epoch162_thirtyfirst_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtyfirst-held-index-fixture.service";
#[cfg(epoch162_thirtysecond_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtysecond-held-index-fixture.service";
#[cfg(epoch162_thirtythird_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtythird-held-index-fixture.service";

#[cfg(epoch162_thirtyfourth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtyfourth-held-index-fixture.service";
#[cfg(epoch162_thirtyfifth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtyfifth-held-index-fixture.service";

#[cfg(epoch162_thirtysixth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtysixth-held-index-fixture.service";

#[cfg(epoch162_thirtyseventh_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtyseventh-held-index-fixture.service";
#[cfg(epoch162_thirtyeighth_hourly)]
const FIXTURE_GROUP: &str = "0::/system.slice/horizon-162-thirtyeighth-held-index-fixture.service";
#[cfg(any(epoch162_fifth_third, epoch162_sixth_hourly, epoch162_seventh_hourly, epoch162_eighth_hourly, epoch162_ninth_hourly, epoch162_tenth_hourly, epoch162_eleventh_hourly, epoch162_twelfth_hourly, epoch162_thirteenth_hourly, epoch162_fourteenth_hourly, epoch162_fifteenth_hourly, epoch162_sixteenth_hourly, epoch162_seventeenth_hourly, epoch162_eighteenth_hourly, epoch162_nineteenth_hourly, epoch162_twentieth_hourly, epoch162_twentyfirst_hourly, epoch162_twentysecond_hourly, epoch162_twentythird_hourly, epoch162_twentyfourth_hourly, epoch162_twentyfifth_hourly, epoch162_twentysixth_hourly, epoch162_twentyseventh_hourly, epoch162_twentyeighth_hourly, epoch162_twentyninth_hourly, epoch162_thirtieth_hourly, epoch162_thirtyfirst_hourly, epoch162_thirtysecond_hourly, epoch162_thirtythird_hourly, epoch162_thirtyfourth_hourly, epoch162_thirtyfifth_hourly, epoch162_thirtysixth_hourly, epoch162_thirtyseventh_hourly, epoch162_thirtyeighth_hourly))]
const INDEXES: [(&str, u64); 3] = [
    ("161/epoch-161-bafyreiahbucwspkphdlfzj2o5ve62b6drypmpyhnqbz4cy3yoayfa5ibie-mainnet-slot-to-cid.index", 15_679_750),
    ("162/epoch-162-bafyreih2fczglc4fk7nrdwvtb2wce5hjvtvpd4yhzb6ispjid45p7lrhiy-mainnet-cid-to-offset-and-size.index", 4_279_953_722),
    ("162/epoch-162-bafyreih2fczglc4fk7nrdwvtb2wce5hjvtvpd4yhzb6ispjid45p7lrhiy-mainnet-slot-to-cid.index", 15_375_300),
];

fn open_one(path: &Path, length: u64) -> io::Result<fs::File> {
    let named = path.symlink_metadata()?;
    let mut fd = fs::File::open(path)?;
    let actual = fd.metadata()?;
    let mut magic = [0; 8];
    fd.read_exact(&mut magic)?;
    if !named.is_file() || (named.dev(), named.ino()) != (actual.dev(), actual.ino())
        || actual.len() != length || &magic != b"compiszd"
    {
        return Err(io::Error::new(io::ErrorKind::InvalidData, format!("different compact index {}", path.display())));
    }
    Ok(fd)
}

pub(super) fn open(directory: &Path) -> io::Result<Vec<fs::File>> {
    let ledger = directory.join("ledger/compact-indexes");
    INDEXES.iter().map(|(name, bytes)| open_one(&ledger.join(name), *bytes)).collect()
}

// This entry point can only inspect a disposable unit. It exits without reading a release marker.
pub(super) fn fixture(directory: &Path) -> io::Result<()> {
    let me = fs::metadata("/proc/self")?;
    let invocation = env::var("INVOCATION_ID").map_err(io::Error::other)?;
    if fs::read_to_string("/proc/self/cgroup")?.trim() != FIXTURE_GROUP
        || (me.uid(), me.gid()) != (1001, 1003) || !super::invocation_id_is_valid(&invocation)
    {
        return Err(io::Error::other(format!("unexpected epoch {} index fixture identity", super::EPOCH)));
    }
    let descriptors = open(directory)?;
    eprintln!("epoch {} index fixture {invocation} holding {} read-only projections", super::EPOCH, descriptors.len());
    thread::sleep(Duration::from_secs(12));
    drop(descriptors);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn opened_index_requires_its_header_and_length() {
        let path = std::env::temp_dir().join(format!("held-index-{}", std::process::id()));
        fs::write(&path, b"compiszdv").unwrap();
        assert!(open_one(&path, 9).is_ok());
        assert!(open_one(&path, 8).is_err());
        fs::write(&path, b"foreign!!").unwrap();
        assert!(open_one(&path, 9).is_err());
        fs::remove_file(path).unwrap();
    }
}
