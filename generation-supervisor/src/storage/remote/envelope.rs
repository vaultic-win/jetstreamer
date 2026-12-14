//! The archive bucket has a public reader. Never upload plaintext scratch
//! payloads or manifests. The private state backup includes the encryption key.
use super::*;
use crate::state::{self, State};
use ring::{
    aead,
    rand::{SecureRandom, SystemRandom},
};
use rusqlite::OptionalExtension;

const MAGIC: &[u8] = b"GSS1";
const ZSTD: &[u8] = b"GSZ2";
pub(super) const OVERHEAD: usize = MAGIC.len() + aead::NONCE_LEN + 16;

pub(super) struct Cipher {
    key: aead::LessSafeKey,
    pub(super) fingerprint: String,
    pub(super) grant: String,
    pub(super) expires: i64,
}

fn random<const N: usize>() -> Result<[u8; N]> {
    let mut bytes = [0; N];
    SystemRandom::new()
        .fill(&mut bytes)
        .map_err(|_| anyhow::anyhow!("scratch randomness unavailable"))?;
    Ok(bytes)
}

impl Cipher {
    pub(super) fn load(db: &State, scope: &ScratchScope, expires: i64) -> Result<Self> {
        scope.validate()?;
        ensure!(
            scope.campaign == Some(db.config.id) && scope.node == db.config.node && expires > now(),
            "wrong or expired scratch release"
        );
        db.transaction(|c| {
            // Keep key bytes outside settings, telemetry, events and manifests.
            c.execute_batch("CREATE TABLE IF NOT EXISTS storage_key(
                id INTEGER PRIMARY KEY CHECK(id=1), material BLOB NOT NULL CHECK(length(material)=32))")?;
            let key:Option<Vec<u8>> = c.query_row("SELECT material FROM storage_key WHERE id=1", [], |r| r.get(0)).optional()?;
            let pin:Option<String> = state::get(c, "scratch_key_binding")?;
            match (pin,key) {
                (Some(pin),Some(key)) => {
                    let cipher=Self::new(&key,scope,expires)?;
                    ensure!(cipher.grant==pin,"scratch key or campaign binding changed");
                    Ok(cipher)
                }
                (None,None) => {
                    ensure!(!c.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM storage_nodes WHERE node=? AND scope IS NOT NULL)",[&scope.node],|r|r.get(0))?,
                        "enrolled scratch key missing, restore the original state");
                    let key=random::<32>()?;
                    let cipher=Self::new(&key,scope,expires)?;
                    c.execute("INSERT INTO storage_key VALUES(1,?)", [&key[..]])?;
                    state::put(c,"scratch_key_binding",&cipher.grant)?;
                    Ok(cipher)
                }
                _ => bail!("incomplete scratch key binding, restore the original state"),
            }
        })
    }
    fn new(raw: &[u8], scope: &ScratchScope, expires: i64) -> Result<Self> {
        let key = aead::UnboundKey::new(&aead::AES_256_GCM, raw)
            .map_err(|_| anyhow::anyhow!("invalid scratch key"))?;
        let fingerprint = sha(raw);
        let grant = sha(&serde_json::to_vec(&(
            "scratch-restore-cleanup-v1",
            scope,
            scope.prefix(),
            &fingerprint,
        ))?);
        Ok(Self {
            key: aead::LessSafeKey::new(key),
            fingerprint,
            grant,
            expires,
        })
    }
    fn aad(o: &Object, codec: &str) -> Result<aead::Aad<Vec<u8>>> {
        Ok(aead::Aad::from(serde_json::to_vec(&(
            codec,
            &o.scope,
            o.key(),
            o.length,
        ))?))
    }
    pub(super) fn seal(&self, o: &Object, body: &[u8]) -> Result<Vec<u8>> {
        o.verify(body)?;
        // Avoid recompressing large snapshots and other high-entropy inputs.
        // Compress before encryption and keep it only if it saves space.
        let packed = if (o.blocks.len() > 1 || o.manifest) && body.len() >= 4096 {
            let sample = &body[..body.len().min(128 * 1024)];
            if zstd::bulk::compress(sample, 1)?.len() < sample.len() * 99 / 100 {
                Some(zstd::bulk::compress(body, 1)?).filter(|v| v.len() < body.len())
            } else {
                None
            }
        } else {
            None
        };
        let (magic, codec, body) = match packed.as_deref() {
            Some(data) => (ZSTD, "GSZ2", data),
            None => (MAGIC, "GSS1", body),
        };
        let nonce = random::<{ aead::NONCE_LEN }>()?;
        let mut out = Vec::with_capacity(OVERHEAD + body.len());
        out.extend_from_slice(magic);
        out.extend_from_slice(&nonce);
        let offset = out.len();
        out.extend_from_slice(body);
        let tag = self
            .key
            .seal_in_place_separate_tag(
                aead::Nonce::assume_unique_for_key(nonce),
                Self::aad(o, codec)?,
                &mut out[offset..],
            )
            .map_err(|_| anyhow::anyhow!("scratch encryption failed"))?;
        out.extend_from_slice(tag.as_ref());
        Ok(out)
    }
    pub(super) fn open(&self, o: &Object, mut body: Vec<u8>) -> Result<Vec<u8>> {
        ensure!(
            body.len() >= OVERHEAD && body.len() <= OVERHEAD + o.length,
            "invalid scratch envelope"
        );
        let codec = if body.starts_with(ZSTD) && body.len() < OVERHEAD + o.length {
            "GSZ2"
        } else {
            ensure!(
                body.starts_with(MAGIC) && body.len() == OVERHEAD + o.length,
                "invalid scratch envelope"
            );
            "GSS1"
        };
        let offset = MAGIC.len() + aead::NONCE_LEN;
        let nonce = aead::Nonce::try_assume_unique_for_key(&body[MAGIC.len()..offset])
            .map_err(|_| anyhow::anyhow!("invalid scratch nonce"))?;
        let plaintext = self
            .key
            .open_within(nonce, Self::aad(o, codec)?, &mut body, offset..)
            .map_err(|_| anyhow::anyhow!("scratch authentication failed"))?;
        if codec == "GSZ2" {
            // Authenticate before decoding. The original manifest bounds output.
            let decoded = zstd::bulk::decompress(plaintext, o.length)?;
            o.verify(&decoded)?;
            return Ok(decoded);
        }
        o.verify(plaintext)?;
        body.truncate(o.length);
        Ok(body)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::r2::{BUCKET, Destination, PUBLIC_ORIGIN};
    use crate::state::Campaign;
    use crate::storage::tests::{closed, reserve};
    use std::{cell::RefCell, fs};
    fn scope(campaign: Uuid) -> Result<ScratchScope> {
        ScratchScope::production(
            &Destination {
                account: "a".repeat(32),
                bucket: BUCKET.into(),
                public_origin: PUBLIC_ORIGIN.into(),
            },
            "horizon-vaultic",
            campaign,
        )
    }
    const SAMPLE: &[u8] = b"/private/attempt/foo";
    fn object() -> Result<Object> {
        Ok(Object {
            scope: scope(Uuid::new_v4())?,
            set: Uuid::new_v4(),
            ordinal: 0,
            digest: sha(SAMPLE),
            length: SAMPLE.len(),
            manifest: false,
            blocks: Vec::new(),
        })
    }
    #[test]
    fn scratch_encryption_pins_exact_node_set_key_and_contents() -> Result<()> {
        let mut o = object()?;
        let c = Cipher::new(&[1; 32], &o.scope, now() + 100)?;
        let data = c.seal(&o, SAMPLE)?;
        assert_eq!(data.len(), SAMPLE.len() + OVERHEAD);
        assert!(!data.windows(SAMPLE.len()).any(|x| x == SAMPLE));
        assert_eq!(c.open(&o, data.clone())?, SAMPLE);
        assert_ne!(c.seal(&o, SAMPLE)?, data);
        for i in 0..data.len() {
            let mut tampered = data.clone();
            tampered[i] ^= 1;
            assert!(c.open(&o, tampered).is_err());
        }
        assert!(
            Cipher::new(&[2; 32], &o.scope, now() + 100)?
                .open(&o, data.clone())
                .is_err()
        );
        let orig = o.scope.clone();
        for changed in ["account", "campaign", "node", "ordinal", "manifest", "set"] {
            match changed {
                "account" => o.scope.account = "b".repeat(32),
                "campaign" => o.scope.campaign = Some(Uuid::new_v4()),
                "node" => o.scope.node = "other".into(),
                "ordinal" => o.ordinal += 1,
                "manifest" => o.manifest = true,
                _ => o.set = Uuid::new_v4(),
            }
            assert!(c.open(&o, data.clone()).is_err());
            o.scope = orig.clone();
            o.ordinal = 0;
            o.manifest = false;
        }
        Ok(())
    }
    #[test]
    fn compressed_index_is_authenticated_and_size_bounded() -> Result<()> {
        let mut o = object()?;
        let bytes = b"repeated metadata ".repeat(2000);
        o.manifest = true;
        o.length = bytes.len();
        o.digest = sha(&bytes);
        let c = Cipher::new(&[7; 32], &o.scope, now() + 100)?;
        let data = c.seal(&o, &bytes)?;
        assert!(data.starts_with(ZSTD) && data.len() < 512);
        assert_eq!(c.open(&o, data.clone())?, bytes);
        for i in [0, 4, 16, data.len() - 1] {
            let mut bad = data.clone();
            bad[i] ^= 1;
            assert!(c.open(&o, bad).is_err());
        }
        o.length += 1;
        assert!(c.open(&o, data).is_err());
        Ok(())
    }
    #[test]
    fn production_only_allows_immutable_members_and_conditional_cleanup() -> Result<()> {
        let o = object()?;
        let dir = "generation-supervisor-horizon-vaultic-scratch/";
        assert_eq!(o.scope.bucket, BUCKET);
        assert_eq!(o.scope.prefix(), dir);
        assert!(R2Scratch::new(o.scope.clone(), "id".into(), "fixture".into()).is_err());
        let cipher = Cipher::new(&[2; 32], &o.scope, now() + 100)?;
        let grant = cipher.grant.clone();
        let mut b =
            R2Scratch::connect(o.scope.clone(), "id".into(), "fixture".into(), Some(cipher))?;
        let key = o.key();
        let delete = Some(("if-match", "\"exact\""));
        b.check_request(&Method::GET, &key, None)?;
        b.check_request(&Method::PUT, &key, Some(("if-none-match", "*")))?;
        b.check_request(&Method::DELETE, &key, delete)?;
        assert!(b.check_request(&Method::PUT, &key, delete).is_err());
        let probe = crate::storage::manage::probe_object(
            b.scope(),
            Uuid::new_v4(),
            b.production_grant().unwrap(),
        )?
        .0;
        b.check_request(&Method::PUT, &probe.key(), delete)?;
        let wrong = crate::storage::manage::probe_object(b.scope(), probe.set, "wrong-grant")?.0;
        assert!(b.check_request(&Method::PUT, &wrong.key(), delete).is_err());
        assert!(b.check_request(&Method::DELETE, &key, None).is_err());
        assert!(
            b.check_request(&Method::DELETE, &key, Some(("if-match", "*")))
                .is_err()
        );
        assert!(b.check_request(&Method::PUT, &key, None).is_err());
        assert!(
            b.check_request(&Method::GET, &format!("{dir}owner.json"), None)
                .is_err()
        );
        for bad in [
            "epoch-256.jet",
            "epoch-256.jet.sha256",
            "epoch-256.epoch-status.json",
            dir,
            "foundation_node_01/file",
            &format!("{dir}owner.json"),
            &format!("{dir}../epoch-256.jet"),
            &format!("{dir}{}//manifest-{}", o.set, o.digest),
            &key.replace("horizon-vaultic", "dev-temp06"),
            &key.replace("00000000-", "00-"),
            &key.replace("blob-", "blob%2f"),
            &format!("{key}?uploadId=1"),
        ] {
            assert!(
                b.check_request(&Method::DELETE, bad, delete).is_err(),
                "{bad}"
            );
        }
        assert!(b.cleanup_authority().is_err());
        assert!(b.authorize_probe(&sha(b"different")).is_err());
        b.authorize_probe(&grant)?;
        b.cipher.as_mut().unwrap().expires = now() - 1;
        assert!(b.check_request(&Method::GET, &key, None).is_err());
        assert!(b.authorize_probe(&grant).is_err());
        Ok(())
    }

    // Mock just the object store. Run the real ciphertext, SQLite state,
    // content checks, restore, acceptance and conditional cleanup.
    struct Memory {
        scope: ScratchScope,
        cipher: Cipher,
        objects: RefCell<BTreeMap<String, Vec<u8>>>,
    }
    impl ScratchBackend for Memory {
        fn scope(&self) -> &ScratchScope {
            &self.scope
        }
        fn authenticate_owner(&self) -> Result<()> {
            self.scope.validate()
        }
        fn fetch(&self, o: &Object) -> Result<Option<Download>> {
            self.objects
                .borrow()
                .get(&o.key())
                .map(|wire| {
                    Ok(Download {
                        etag: format!("\"{}\"", sha(wire)),
                        body: self.cipher.open(o, wire.clone())?,
                    })
                })
                .transpose()
        }
        fn put_if_absent(&self, o: &Object, body: &[u8]) -> Result<String> {
            let data = self.cipher.seal(o, body)?;
            let tag = format!("\"{}\"", sha(&data));
            assert!(self.objects.borrow_mut().insert(o.key(), data).is_none());
            Ok(tag)
        }
        fn cleanup_authority(&self) -> Result<String> {
            Ok(self.cipher.grant.clone())
        }
        fn remove_restored(&self, cap: Removal<'_>) -> Result<()> {
            let mut store = self.objects.borrow_mut();
            assert_eq!(
                format!("\"{}\"", sha(&store[&cap.object().key()])),
                cap.etag()
            );
            store.remove(&cap.object().key());
            Ok(())
        }
    }

    #[test]
    fn encrypted_scratch_roundtrip_survives_restart_and_lost_key_is_never_replaced() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let path = temp.path().join("state");
        let campaign = Campaign::new("horizon-vaultic".into(), 229, 229, temp.path().join("data"))?;
        let scope = scope(campaign.id)?;
        let db = State::open(&path, Some(campaign), true)?;
        let mut b = Memory {
            scope: scope.clone(),
            cipher: Cipher::load(&db, &scope, now() + 300)?,
            objects: Default::default(),
        };
        let mut s = Store::open(&db.conn, &scope.node, &db.config.root, db.generation as u64)?;
        s.probe = Some(|_| Ok(()));
        let id = closed(&s, Kind::Cache)?;
        let target = s.path(id)?;
        let set = s.park(
            id,
            Parking {
                consumers: BTreeSet::from(["next".into()]),
                restart_cursor: sha(b"recipe"),
                reservation: reserve(),
            },
            &b,
        )?;
        assert!(!target.exists());
        assert!(b.objects.borrow().len() > 1);
        for (key, data) in b.objects.borrow().iter() {
            assert!(
                key.starts_with(&format!("{}{set}/", scope.prefix())) && data.starts_with(MAGIC)
            );
        }
        let backup = temp.path().join("backup.db");
        db.backup(&backup)?;
        let copy = Connection::open(&backup)?;
        let key: Vec<u8> = copy.query_row("SELECT material FROM storage_key", [], |r| r.get(0))?;
        assert_eq!(sha(&key), b.cipher.fingerprint);
        drop(s);
        drop(db);
        let db = State::open(&path, None, true)?;
        let mut s = Store::open(&db.conn, &scope.node, &db.config.root, db.generation as u64)?;
        s.probe = Some(|_| Ok(()));
        let mut foreign = scope.clone();
        foreign.account = "b".repeat(32);
        assert!(Cipher::load(&db, &foreign, now() + 300).is_err());
        b.cipher = Cipher::load(&db, &scope, now() + 300)?;
        let installed = s.restore(id, set, reserve(), &b)?;
        assert_eq!(fs::read(installed.join("cache/part"))?, b"some data");
        assert!(!b.objects.borrow().is_empty());
        s.accept_restore(id, set, "next", &sha(b"accepted"), &b)?;
        assert!(b.objects.borrow().is_empty());
        db.conn.execute("DELETE FROM storage_key", [])?;
        assert!(Cipher::load(&db, &scope, now() + 300).is_err());
        db.conn
            .execute("DELETE FROM settings WHERE k='scratch_key_binding'", [])?;
        assert!(Cipher::load(&db, &scope, now() + 300).is_err());
        Ok(())
    }
}
