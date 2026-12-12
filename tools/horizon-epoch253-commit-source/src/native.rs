//! Validate a private committed singleton against the receipt written by the
//! admitted node (ea85e6b9, jetstreamer-node/src/cohort_publication.rs).
use super::*;
use std::path::PathBuf;

const ARCHIVE: &str = "epoch-253.jet";
const SIDECAR: &str = "epoch-253.jet.sha256";
const GATE_FIELDS: [&str; 4] = [
    "kind",
    "version",
    "verified_manifest_checkpoints",
    "members",
];
const SUMMARY_FIELDS: [&str; 10] = [
    "slot",
    "bank_hash",
    "accounts_hash",
    "last_blockhash",
    "capitalization",
    "transaction_count",
    "tick_height",
    "slot_complete",
    "write_count",
    "next_write_version",
];

fn keys(doc: &Value, fields: &[&str]) -> Result<()> {
    ensure!(
        doc.as_object().is_some_and(
            |m| m.len() == fields.len() && fields.iter().all(|field| m.contains_key(*field))
        ),
        "unexpected native receipt fields"
    );
    Ok(())
}

fn accounts(s: &str) -> Result<Value> {
    let bytes = bs58::decode(s).into_vec()?;
    ensure!(bytes.len() == 32, "checkpoint hash length");
    Ok(json!(bytes))
}

fn validate_summary(summary: &Value) -> Result<()> {
    keys(summary, &SUMMARY_FIELDS)?;
    for field in ["bank_hash", "accounts_hash", "last_blockhash"] {
        ensure!(
            summary[field]
                .as_array()
                .is_some_and(|bytes| bytes.len() == 32
                    && bytes.iter().all(|b| b.as_u64().is_some_and(|x| x <= 255))),
            "bad {field}"
        );
    }
    for field in [
        "slot",
        "capitalization",
        "transaction_count",
        "tick_height",
        "write_count",
        "next_write_version",
    ] {
        ensure!(summary[field].is_u64(), "bad {field}");
    }
    ensure!(summary["slot_complete"] == true, "incomplete checkpoint");
    Ok(())
}

// The producer's compact context serializes struct fields in declaration order,
// not the alphabetical order of serde_json::Value maps.
fn ordered(fields: &[(&str, String)]) -> String {
    let body = fields
        .iter()
        .map(|(name, value)| format!("\"{name}\":{value}"))
        .collect::<Vec<_>>()
        .join(",");
    format!("{{{body}}}")
}
fn scalar_fields(doc: &Value, names: &[&str]) -> String {
    ordered(
        &names
            .iter()
            .map(|name| (*name, doc[*name].to_string()))
            .collect::<Vec<_>>(),
    )
}

pub(super) fn context(gate: &Value) -> Result<Vec<u8>> {
    keys(gate, &GATE_FIELDS)?;
    let [cp] = gate["verified_manifest_checkpoints"]
        .as_array()
        .context("checkpoint list")?
        .as_slice()
    else {
        bail!("expected singleton verified checkpoint")
    };
    let [member] = gate["members"]
        .as_array()
        .context("gate members")?
        .as_slice()
    else {
        bail!("expected singleton gate")
    };
    keys(cp, &["slot", "accounts_hash"])?;
    keys(member, &["epoch", "bootstrap", "terminal"])?;
    let left = &member["bootstrap"];
    let right = &member["terminal"];
    validate_summary(left)?;
    validate_summary(right)?;
    ensure!(
        gate["kind"] == "sealed-root-checkpoint-cohort"
            && gate["version"] == 1
            && cp["slot"] == CHECKPOINT
            && cp["accounts_hash"] == accounts(CHECKPOINT_HASH)?
            && member["epoch"] == 253
            && left["slot"] == BOOTSTRAP
            && left["accounts_hash"] == accounts(BOOTSTRAP_HASH)?
            && right["slot"]
                .as_u64()
                .is_some_and(|s| (CHECKPOINT..=EPOCH_END).contains(&s)),
        "foreign E253 checkpoint gate"
    );
    let fp = (0..64)
        .step_by(2)
        .map(|i| u8::from_str_radix(&FINGERPRINT[i..i + 2], 16))
        .collect::<Result<Vec<_>, _>>()?;
    let member_bytes = ordered(&[
        ("epoch", "253".to_owned()),
        ("bootstrap", scalar_fields(left, &SUMMARY_FIELDS)),
        ("terminal", scalar_fields(right, &SUMMARY_FIELDS)),
    ]);
    let gate_bytes = ordered(&[
        ("kind", gate["kind"].to_string()),
        ("version", "1".to_owned()),
        (
            "verified_manifest_checkpoints",
            format!("[{}]", scalar_fields(cp, &["slot", "accounts_hash"])),
        ),
        ("members", format!("[{member_bytes}]")),
    ]);
    Ok(ordered(&[
        (
            "schema",
            "\"jetstreamer-root-checkpoint-gate-context-v1\"".to_owned(),
        ),
        ("manifest_fingerprint", serde_json::to_string(&fp)?),
        ("epochs", "[253]".to_owned()),
        ("gate", gate_bytes),
    ])
    .into_bytes())
}

pub(super) fn expected_receipt(transaction: &str, dev: u64, ino: u64) -> Result<PathBuf> {
    ensure!(digest(transaction), "invalid native transaction");
    Ok(Path::new(ROOT)
        .join("state")
        .join(format!("destination-{}", sha256(OUTPUT.as_bytes())))
        .join("evidence/archive-batches")
        .join(format!("destination-{dev:016x}-{ino:016x}"))
        .join(format!("batch-{transaction}.json")))
}

pub(super) fn validate(
    batch: &Value,
    transaction: &str,
    dev: u64,
    ino: u64,
    archive: &Value,
    sidecar: &Value,
    line: &[u8],
) -> Result<String> {
    keys(
        batch,
        &[
            "schema",
            "transaction_id",
            "manifest_fingerprint",
            "destination",
            "epochs",
            "root_checkpoint_gate",
            "publication_context_base64",
            "outcome",
        ],
    )?;
    ensure!(
        digest(transaction)
            && batch["schema"] == "jetstreamer-root-cohort-publication-receipt-v2"
            && batch["transaction_id"] == transaction
            && batch["epochs"] == json!([253])
            && batch["manifest_fingerprint"] == format!("sha256:{FINGERPRINT}")
            && batch["destination"]
                == json!({"device":dev,"inode":ino,"path_base64":STANDARD.encode(OUTPUT.as_bytes())})
            && batch["outcome"]["kind"] == "committed",
        "foreign, rolled back or incomplete batch"
    );
    let encoded = text(batch, "publication_context_base64")?;
    let raw = STANDARD.decode(encoded)?;
    ensure!(
        raw == context(&batch["root_checkpoint_gate"])? && STANDARD.encode(&raw) == encoded,
        "gate does not match canonical durable publication context"
    );
    keys(&batch["outcome"], &["kind", "members"])?;
    let [m] = batch["outcome"]["members"]
        .as_array()
        .context("batch members")?
        .as_slice()
    else {
        bail!("expected exactly one committed E253 archive")
    };
    keys(
        m,
        &[
            "epoch",
            "archive_path_base64",
            "manifest_path_base64",
            "checksum_path_base64",
            "archive_sha256",
            "initial_archive",
            "initial_manifest",
            "initial_checksum",
            "committed_archive",
            "committed_manifest",
            "committed_checksum",
        ],
    )?;
    let sha = text(m, "archive_sha256")?;
    ensure!(
        m["epoch"] == 253
            && m["archive_path_base64"] == STANDARD.encode(format!("{OUTPUT}/{ARCHIVE}"))
            && m["checksum_path_base64"] == STANDARD.encode(format!("{OUTPUT}/{SIDECAR}"))
            && m["manifest_path_base64"].is_null()
            && m["committed_manifest"].is_null()
            && m["initial_archive"].is_null()
            && m["initial_manifest"].is_null()
            && m["initial_checksum"].is_null()
            && m["committed_archive"] == *archive
            && m["committed_checksum"] == *sidecar
            && archive["inode"] != sidecar["inode"]
            && digest(sha)
            && line == format!("{sha}  {ARCHIVE}\n").as_bytes()
            && sidecar["length"] == line.len() as u64,
        "changed or unsafe committed pair"
    );
    for id in [archive, sidecar] {
        ensure!(
            id["device"] == dev
                && id["uid"] == 1000
                && id["gid"] == 1000
                && id["mode"] == (libc::S_IFREG | 0o440)
                && id["link_count"] == 1
                && id["length"].as_u64().is_some_and(|n| n > 0),
            "committed file custody"
        );
    }
    Ok(sha.to_owned())
}

fn no_pending_batch() -> Result<()> {
    for name in [
        ".jetstreamer-archive-batch",
        ".jetstreamer-archive-batch-outcome",
    ] {
        match fs::symlink_metadata(Path::new(OUTPUT).join(name)) {
            Err(e) if e.kind() == ErrorKind::NotFound => {}
            Err(e) => return Err(e.into()),
            Ok(_) => bail!("unacknowledged or foreign archive batch marker"),
        }
    }
    Ok(())
}

fn private_directory(dir: &File) -> Result<Metadata> {
    let m = dir.metadata()?;
    ensure!(
        m.is_dir() && m.uid() == 1000 && m.mode() & 0o7077 == 0,
        "native private directory custody"
    );
    Ok(m)
}

pub(super) struct Destination {
    handle: File,
    original: Value,
}

impl Destination {
    pub(super) fn bind() -> Result<Self> {
        let handle = open_bound(Path::new(OUTPUT), libc::O_RDONLY | libc::O_DIRECTORY)?;
        let original = identity(&private_directory(&handle)?);
        // Use the reader side of the producer's destination-directory flock.
        lock(&handle, libc::LOCK_SH)?;
        restat(Path::new(OUTPUT), &original)?;
        no_pending_batch()?;
        Ok(Self { handle, original })
    }

    pub(super) fn collect(&self, events: &Value) -> Result<Value> {
        let dest = private_directory(&self.handle)?;
        ensure!(
            identity(&dest) == self.original,
            "destination identity changed"
        );
        restat(Path::new(OUTPUT), &self.original)?;
        no_pending_batch()?;
        let tx = text(events, "transaction")?;
        let path = expected_receipt(tx, dest.dev(), dest.ino())?;
        ensure!(
            path.to_str() == Some(text(events, "reported")?),
            "foreign native receipt path"
        );
        let parent = path.parent().context("batch receipt directory")?;
        for dir in [parent, parent.parent().context("batch parent")?] {
            private_directory(&open_bound(dir, libc::O_PATH | libc::O_DIRECTORY)?)?;
        }
        let (body, receipt_id) = read_bound(&path, 4 << 20, 1000, 0o600)?;
        let batch: Value = serde_json::from_slice(&body)?;
        let archive = Path::new(OUTPUT).join(ARCHIVE);
        let sidecar = Path::new(OUTPUT).join(SIDECAR);
        // Metadata only. No payload reader, hashing or publication in this actor.
        let descriptor = open_bound(&archive, libc::O_PATH)?;
        let archive_id = identity(&descriptor.metadata()?);
        let (line, sidecar_id) = read_bound(&sidecar, 256, 1000, 0o440)?;
        let digest = validate(
            &batch,
            tx,
            dest.dev(),
            dest.ino(),
            &archive_id,
            &sidecar_id,
            &line,
        )?;
        restat(&archive, &archive_id)?;
        restat(&sidecar, &sidecar_id)?;
        restat(&path, &receipt_id)?;
        restat(Path::new(OUTPUT), &self.original)?;
        no_pending_batch()?;
        Ok(
            json!({"schema":"foundation-epoch253-committed-cohort-source-v1","epoch":253,
            "state":"local-cohort-committed","unit":PRODUCER,"invocation_id":IID,"main_pid":PID,"boot_id":BOOT,
            "verified_checkpoint":{"slot":CHECKPOINT,"generation":1_638_818_595_616_653u64,"accounts_hash":CHECKPOINT_HASH},
            "terminal_bank":batch["root_checkpoint_gate"]["members"][0]["terminal"],
            "publication_authorized":false,"archive":{"path":archive,"identity":archive_id,"sha256":digest},
            "sidecar":{"path":sidecar,"identity":sidecar_id,"sha256":sha256(&line)},
            "cohort_receipt":{"path":path,"sha256":sha256(&body)},"cohort_receipt_identity":receipt_id,
            "native_journal_cursor":events["native_cursor"],"terminal_journal_cursor":events["terminal_cursor"],
            "journal_evidence":events}),
        )
    }
}
