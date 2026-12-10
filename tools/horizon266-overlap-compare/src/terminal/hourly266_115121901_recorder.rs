//! Check the transaction that stopped the former producer and the adjacent Bank seam.
use super::*;
use jetstreamer_horizon::transactions::{Transaction, VersionedMessage};

const SLOT: u64 = 115_114_667;
const INDEX: u32 = 1_777;
const SIGNATURE: &str =
    "4n1v68ajJr8DyLE9bhCpRYxaaTTuoG4HPZWKp7XcR8qTARrPX6sA4MNTjxxmytgKk5VQJYV6G8Md3vuyxPdVoU4U";
const PACKET: &str = "c45dcfa8d8c40c02018eaea06e0d7f8eac4fca655dc272169625ea77f8ab13a0";
const SIGNED_MESSAGE: &str = "fe2010cd1eb2b277c8c4d95aeb11cb031835d3d107b50075b54b4dea3163b051";
const FIXTURE: &[u8] = include_bytes!(
    "../../../../jetstreamer-node/tests/fixtures/epoch266-slot115114667-transaction.json"
);
const FIXTURE_SHA: &str = "73a34b8aca87ac8abe57b02b66b5c38bbf4c5138c653d246d26b89ddd483b225";
const CONTINUITY: &str =
    "/var/lib/jetstreamer/horizon266-115121901-standalone-preparation-v1/bootstrap-continuity.json";
const CONTINUITY_SHA: &str = "5c965d3fd8d21dffd71517e87edaa0003e5cec41ae1d9791c8896f0174c5c2c6";
const GENERATION: &str =
    "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@6763de72d34a2fbb146401b6cca330d8e19f657a";
const SNAPSHOT: &str = "0c1a7d4ae0a08be170db0017c3caa46d79587e67e663b739d4591ebd0eb7e78a";

fn short_len(wire: &mut Vec<u8>, n: usize) -> Result<()> {
    let mut len = u16::try_from(n)?;
    while len >= 128 {
        wire.push((len as u8 & 0x7f) | 0x80);
        len >>= 7;
    }
    wire.push(len as u8);
    Ok(())
}

// Solana's legacy short-vector wire. Feed the hash from the decoded archive
// fields, so the source fixture cannot supply any missing instructions.
fn signed_wire(tx: &Transaction) -> Result<(Vec<u8>, usize)> {
    let VersionedMessage::Legacy(msg) = &tx.message else {
        bail!("expected legacy message")
    };
    ensure!(
        tx.signatures.len() == 1 && msg.instructions.len() == 200,
        "signed transaction extent"
    );
    let mut wire = Vec::with_capacity(967);
    short_len(&mut wire, tx.signatures.len())?;
    wire.extend_from_slice(tx.signatures[0].as_ref());
    let offset = wire.len();
    wire.extend([
        msg.header.num_required_signatures,
        msg.header.num_readonly_signed_accounts,
        msg.header.num_readonly_unsigned_accounts,
    ]);
    short_len(&mut wire, msg.account_keys.len())?;
    for key in msg.account_keys.iter() {
        wire.extend_from_slice(key.as_ref());
    }
    wire.extend_from_slice(msg.recent_blockhash.as_ref());
    short_len(&mut wire, msg.instructions.len())?;
    for ix in msg.instructions.iter() {
        wire.push(ix.program_id_index);
        short_len(&mut wire, ix.accounts.len())?;
        wire.extend_from_slice(ix.accounts);
        short_len(&mut wire, ix.data.len())?;
        wire.extend_from_slice(ix.data);
    }
    Ok((wire, offset))
}

fn check_tx(tx: &Transaction, original: &Value) -> Result<Value> {
    let (wire, offset) = signed_wire(tx)?;
    ensure!(
        wire.len() == 967
            && digest(&wire) == PACKET
            && digest(&wire[offset..]) == SIGNED_MESSAGE
            && tx.signatures[0].to_string() == SIGNATURE,
        "archived signed wire differs"
    );
    let meta = &original["result"]["meta"];
    let logs = tx
        .log_messages
        .as_ref()
        .context("missing transaction logs")?;
    let original_logs = meta["logMessages"]
        .as_array()
        .context("missing source transaction logs")?;
    ensure!(
        logs.iter().count() == 146
            && original_logs.len() == 146
            && logs
                .iter()
                .zip(original_logs)
                .all(|(a, b)| b.as_str().is_some_and(|s| s.as_bytes() == a))
            && tx.status.is_ok()
            && meta["err"].is_null()
            && meta["status"] == json!({"Ok": null})
            && meta["fee"] == tx.fee
            && meta["preBalances"] == json!(tx.pre_balances.as_slice())
            && meta["postBalances"] == json!(tx.post_balances.as_slice())
            && tx.loaded_readonly_addresses.is_empty()
            && tx.loaded_writable_addresses.is_empty()
            && tx
                .inner_instructions
                .as_ref()
                .is_none_or(|items| items.is_empty())
            && tx
                .pre_token_balances
                .as_ref()
                .is_none_or(|items| items.is_empty())
            && tx
                .post_token_balances
                .as_ref()
                .is_none_or(|items| items.is_empty())
            && tx.rewards.as_ref().is_none_or(|items| items.is_empty())
            && tx.return_data.is_none(),
        "archived status, fee, balances, loaded addresses or logs differ"
    );
    Ok(
        json!({"slot":SLOT,"transaction_index":INDEX,"signature":SIGNATURE,"packet_bytes":wire.len(),
        "packet_sha256":PACKET,"signed_message_sha256":SIGNED_MESSAGE,"instructions":200,"logs":146,
        "status":"success","fee":tx.fee,"pre_balances":tx.pre_balances.as_slice(),
        "post_balances":tx.post_balances.as_slice(),"source_fixture_sha256":FIXTURE_SHA}),
    )
}

struct Witness {
    source: Value,
    target: Option<Result<Value>>,
    duplicate: bool,
}

impl SlotVisitor for Witness {
    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if (slot, index) == (SLOT, INDEX) {
            if self.target.is_some() {
                self.duplicate = true;
            } else {
                self.target = Some(check_tx(tx, &self.source));
            }
        }
    }
    fn consumption(&self) -> Consumption {
        Consumption::all()
            .without_account_update_data()
            .without_block_account_update_arenas()
    }
}

fn origin() -> Result<Value> {
    ensure!(digest(FIXTURE) == FIXTURE_SHA, "source fixture changed");
    let source: Value = serde_json::from_slice(FIXTURE)?;
    ensure!(
        source["result"]["slot"] == SLOT
            && source["result"]["transactionIndex"] == INDEX
            && source["result"]["version"] == "legacy",
        "source transaction location differs"
    );
    Ok(source)
}

fn check_endpoint(
    manifest: &HistoricalSegmentManifest,
    prior: SegmentCheckpointSummary,
) -> Result<()> {
    ensure!(
        manifest.runtime.generation_profile == GENERATION
            && manifest
                .bootstrap_archive_sha256
                .is_none_or(|hash| sha256_hex_string(&hash) == SNAPSHOT)
            && prior.slot + 1 == manifest.output_slot_start
            && prior.next_write_version == 188_061_772_358
            && prior.write_count == 1_589
            && manifest.bootstrap.next_write_version == 188_099_809_422
            && manifest.bootstrap.write_count == 0,
        "recorder parent, snapshot, or boundary cursor differs"
    );
    verify_direct_296_bootstrap(manifest, prior)
}

pub(super) fn verify(
    manifest: &HistoricalSegmentManifest,
    archive: &Path,
    identity: FileIdentity,
) -> Result<Value> {
    let seam = Reference::new(CONTINUITY, CONTINUITY_SHA);
    let continuity = seam.read()?;
    let prior = &continuity["predecessor"];
    let terminal: Reference = serde_json::from_value(prior["terminal"].clone())?;
    let old = terminal.read()?;
    let native: Reference = serde_json::from_value(prior["native_terminal"].clone())?;
    let historical = native.read()?;
    ensure!(
        old["state"] == "local-segment-committed"
            && old["native_terminal"] == json!(native)
            && historical["terminal_checkpoint"] == continuity["bootstrap_checkpoint"]
            && json!(&manifest.bootstrap) == continuity["worker_restored_checkpoint"],
        "prior and restored checkpoints do not bind their separately qualified cursors"
    );
    check_endpoint(
        manifest,
        serde_json::from_value(historical["terminal_checkpoint"].clone())?,
    )?;
    for phase in ["poh", "strict_overlap"] {
        let proof: Reference = serde_json::from_value(prior[phase].clone())?;
        proof.read()?;
    }
    let (file, opened) = open_source(archive)?;
    ensure!(
        opened == identity,
        "reopened another archive for the signed transaction"
    );
    let mut reader = ArchiveReader::open(BufReader::new(&file))?;
    let mut witness = Witness {
        source: origin()?,
        target: None,
        duplicate: false,
    };
    ensure!(
        reader.read_slots(SLOT, 1, &mut witness)? == 1 && !witness.duplicate,
        "duplicate or missing target slot"
    );
    let signed = witness
        .target
        .context("missing original signed transaction at its index")??;
    unchanged(archive, &file, identity)?;
    Ok(
        json!({"signed_transaction":signed,"continuity":seam,"predecessor":prior,
        "matching_boundary_consensus_fields":8,"common_output_positions":0,
        "predecessor_cursor":188_061_772_358_u64,"restored_cursor":188_099_809_422_u64}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn original_signed_transaction_and_wire_counts_are_bound() {
        let fixture = origin().unwrap();
        assert_eq!(
            fixture["result"]["meta"]["logMessages"]
                .as_array()
                .unwrap()
                .len(),
            146
        );
        let mut count = vec![];
        short_len(&mut count, 200).unwrap();
        assert_eq!(count, [0xc8, 0x01]);
        assert!(short_len(&mut count, 65_536).is_err());
    }

    #[test]
    fn foreign_generation_and_cursor_fail_before_custody() {
        let mut m = super::super::tests::fixture_manifest(&EPOCH266_115121901_RECORDER_DISK);
        m.bootstrap.write_count = 0;
        let mut prior = m.bootstrap.clone();
        prior.next_write_version = 188_061_772_358;
        prior.write_count = 1_589;
        m.bootstrap.next_write_version = 188_099_809_422;
        m.terminal.next_write_version = m.bootstrap.next_write_version + 5;
        m.emitted_raw_write_versions =
            m.bootstrap.next_write_version..m.terminal.next_write_version;
        m.runtime.generation_profile = GENERATION.into();
        check_endpoint(&m, prior.clone()).unwrap();
        m.runtime.generation_profile = "foreign".into();
        assert!(check_endpoint(&m, prior.clone()).is_err());
        m.runtime.generation_profile = GENERATION.into();
        prior.next_write_version += 1;
        assert!(check_endpoint(&m, prior).is_err());
    }
}
