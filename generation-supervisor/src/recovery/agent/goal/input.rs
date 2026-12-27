//! Trim only the input to a persistent thread. The portable conversation,
//! goal status, disposition question and handback checks remain independent.
use super::*;

pub(super) fn allowed(text: &str) -> bool {
    text.len() <= 240 * 1024 && safe(text)
}

// The optional consultation must never displace the primary evidence.
pub(super) fn fit_advice(prompt: &mut Value) {
    if prompt["replay_evidence"]
        .get("independent_advice")
        .is_some()
        && !allowed(&prompt.to_string())
        && let Some(note) = prompt["replay_evidence"].as_object_mut()
    {
        note.remove("independent_advice");
    }
}

pub(super) struct Injection {
    pub text: String,
    path: PathBuf,
    fingerprint: String,
}

// The chain digest includes the local or imported prefix, sequence and
// complete request. A different thread must receive its own initial history.
fn marker(home: &Path, id: Uuid, entry: &str) -> PathBuf {
    home.join(format!("injected-{}", sha(format!("{id}:{entry}"))))
}

fn acknowledged(path: &Path) -> Option<String> {
    let meta = fs::symlink_metadata(path).ok()?;
    if !meta.is_file() || meta.len() != 64 {
        return None;
    }
    let value = fs::read_to_string(path).ok()?;
    (value.len() == 64 && value.bytes().all(|b| b.is_ascii_hexdigit())).then_some(value)
}

// Keep every message after the last injection acknowledged by this exact
// thread. Only the prompt copy is trimmed, including after a host transfer.
fn trim_history(home: &Path, id: Uuid, history: &mut Value) -> Result<Option<String>> {
    let older = history["older_records"]
        .as_u64()
        .context("missing history size")?;
    let entries = history["messages"]
        .as_array_mut()
        .context("missing conversation")?;
    let last = entries
        .iter()
        .enumerate()
        .rev()
        .find_map(|(index, record)| {
            let message = &record["body"]["message"];
            if message["role"] != "controller" {
                return None;
            }
            let path = marker(home, id, record["digest"].as_str()?);
            acknowledged(&path).map(|digest| (index, digest))
        });
    let Some((index, previous)) = last else {
        return Ok(None);
    };
    entries.drain(..=index);
    history["older_records"] = json!(older + index as u64 + 1);
    Ok(Some(previous))
}

impl Injection {
    pub fn new(
        home: &Path,
        id: Uuid,
        objective: &str,
        current: &Value,
        mut prompt: Value,
        supplement: impl FnOnce(&mut Value),
    ) -> Result<Self> {
        let entry = prompt["evidence"]["entry"].take();
        let path = marker(home, id, entry.as_str().context("missing chat entry")?);
        let previous = trim_history(home, id, &mut prompt["evidence"]["history"])?;
        // Select source against the actual outgoing history first. Optional
        // advice must never crowd out the evidence needed to check it.
        let advice = prompt
            .get_mut("replay_evidence")
            .and_then(Value::as_object_mut)
            .and_then(|note| note.remove("independent_advice"));
        supplement(&mut prompt);
        if let Some(advice) = advice {
            prompt["replay_evidence"]["independent_advice"] = advice;
            fit_advice(&mut prompt);
        }
        // Bind source and evidence, excluding display-only activity,
        // the launch counter and the previous scheduler status.
        let history = prompt["evidence"]["history"].take();
        let mut semantic = prompt.clone();
        semantic["evidence"]["prior_activity"].take();
        let request = &mut semantic["evidence"]["request"];
        request["turn"].take();
        request["previous_status"].take();
        let fingerprint = sha(serde_json::to_vec(&(id, objective, semantic))?);
        // Include everything since the acknowledged request, even an
        // imported exchange, PR feedback or a failed provider attempt.
        if previous.as_ref() == Some(&fingerprint)
            && current["threadId"] == json!(id)
            && current["objective"] == objective
            && prompt["evidence"]["request"]["previous_status"] == "resuming provider"
            && let [entry] = history["messages"]
                .as_array()
                .context("missing conversation")?
                .as_slice()
            && let response = &entry["body"]["message"]
            && response["role"] == "agent"
            && response["coordinator"] == "resuming provider"
            && response["reply"].is_null()
        {
            prompt["source_excerpt"].take();
            prompt["read_only_references"].take();
            prompt["resume"] = json!(
                "Continue this goal using the identical source excerpts already supplied in this thread. Recheck the current evidence and retry basis. Only the coordinator can authorize a retry. If the excerpts are unavailable, use request_more_time with the same focus."
            );
        }
        prompt["evidence"]["history"] = history;
        let text = prompt.to_string();
        ensure!(allowed(&text), "invalid repair input");
        Ok(Self {
            text,
            path,
            fingerprint,
        })
    }

    // Called only after thread/inject_items succeeded. A failed write
    // merely causes a future turn to receive redundant context.
    pub fn acknowledge(&self) {
        let _ = publish(&self.path, self.fingerprint.as_bytes());
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::recovery::chat;

    fn prompt(entry: &str, turn: u64, messages: Value) -> Value {
        json!({"focus":"guard","reference_revision":"base","source_excerpt":"example".repeat(3000),
            "read_only_references":{"capture":"fn check() {}"},"evidence":{
                "entry":entry,"history":{"older_records":3,"messages":messages},
                "request":{"turn":turn,"cycle":1,"previous_status":if turn==1 {""} else {"resuming provider"},
                  "incident":{"epoch":290},"nearby":[],"capacity_pressure":false,"retry_basis":null,"pull_request":null}}})
    }

    fn retry() -> Value {
        prompt(
            "second",
            2,
            json!([
                {"digest":"first","body":{"message":{"role":"controller"}}},
                {"digest":"failure","body":{"message":{"role":"agent","coordinator":"resuming provider"}}}
            ]),
        )
    }

    #[test]
    fn review_cannot_displace_source_or_sanitize_unsafe_primary_evidence() -> Result<()> {
        let home = tempfile::tempdir()?;
        let mut p = prompt("first", 1, json!([]));
        p["replay_evidence"] =
            json!({"fact":"checked", "independent_advice":{"summary":"x".repeat(600)}});
        let original = p.clone();
        fit_advice(&mut p);
        assert_eq!(p, original);
        let inject = |p| {
            Injection::new(home.path(), Uuid::new_v4(), "goal", &Value::Null, p, |q| {
                assert!(q["replay_evidence"].get("independent_advice").is_none());
                q["read_only_references"]["replacement_bank"] = json!("");
                let remaining = 240 * 1024 - q.to_string().len();
                q["read_only_references"]["replacement_bank"] = json!("b".repeat(remaining));
            })
        };
        let sent: Value = serde_json::from_str(&inject(p.clone())?.text)?;
        assert_eq!(sent["replay_evidence"], json!({"fact":"checked"}));
        assert!(
            sent["read_only_references"]["replacement_bank"]
                .as_str()
                .unwrap()
                .len()
                > 200 * 1024
        );
        p["evidence"]["request"]["details"] = json!("authorization: denied");
        assert!(inject(p).is_err());
        Ok(())
    }

    #[test]
    fn large_prompt_fits_only_after_this_thread_acknowledges_history() -> Result<()> {
        let home = tempfile::tempdir()?;
        let id = Uuid::new_v4();
        let mut next = retry();
        next["evidence"]["request"]["details"] = json!("r".repeat(125 * 1024));
        next["evidence"]["history"]["messages"][0]["body"]["message"]["details"] =
            json!("h".repeat(95 * 1024));
        assert!(safe(&next.to_string()));
        assert!(!allowed(&next.to_string()));
        let send = |thread, p| Injection::new(home.path(), thread, "goal", &Value::Null, p, |_| {});
        assert!(send(id, next.clone()).is_err());
        send(id, prompt("first", 1, json!([])))?.acknowledge();
        assert!(send(Uuid::new_v4(), next.clone()).is_err());
        let sent = send(id, next.clone())?;
        assert!(allowed(&sent.text));
        let body: Value = serde_json::from_str(&sent.text)?;
        assert_eq!(body["evidence"]["request"], next["evidence"]["request"]);
        assert_eq!(
            body["evidence"]["history"]["messages"]
                .as_array()
                .unwrap()
                .len(),
            1
        );
        next["evidence"]["request"]["details"] = json!("authorization: denied");
        assert!(send(id, next).is_err());
        Ok(())
    }

    #[test]
    fn provider_retry_binds_the_supplement_after_history_trim() -> Result<()> {
        let home = tempfile::tempdir()?;
        let id = Uuid::new_v4();
        let current = json!({"threadId":id,"objective":"goal"});
        let add = |p: &mut Value| {
            p["read_only_references"]["extra"] = json!("new source");
        };
        // The base evidence is identical, but the previous prompt lacked
        // this source. The first retry must actually deliver the excerpt.
        let send = |p| Injection::new(home.path(), id, "goal", &current, p, add);
        Injection::new(
            home.path(),
            id,
            "goal",
            &Value::Null,
            prompt("first", 1, json!([])),
            |_| {},
        )?
        .acknowledge();
        let first = send(retry())?;
        let v: Value = serde_json::from_str(&first.text)?;
        assert_eq!(v["read_only_references"]["extra"], "new source");
        assert!(v.get("resume").is_none());
        first.acknowledge();
        let mut next = retry();
        next["evidence"]["entry"] = json!("third");
        next["evidence"]["history"]["messages"][0]["digest"] = json!("second");
        let v: Value = serde_json::from_str(&send(next)?.text)?;
        assert!(v["resume"].is_string());
        assert!(v["read_only_references"].is_null());
        Ok(())
    }

    #[test]
    fn reuse_requires_an_acknowledged_input_in_the_same_thread() -> Result<()> {
        let home = tempfile::tempdir()?;
        let id = Uuid::new_v4();
        let current = json!({"threadId":id,"objective":"goal"});
        let build = |thread| Injection::new(home.path(), thread, "goal", &current, retry(), |_| {});
        let seed = Injection::new(
            home.path(),
            id,
            "goal",
            &Value::Null,
            prompt("first", 1, json!([])),
            |_| {},
        )?;
        let before = build(id)?.text;
        assert!(before.len() > 21000);
        seed.acknowledge();
        assert_eq!(build(Uuid::new_v4())?.text, before);
        let text = build(id)?.text;
        assert!(text.len() < 1000);
        let v: Value = serde_json::from_str(&text)?;
        assert_eq!(v["evidence"]["history"]["older_records"], 4);
        assert_eq!(v["evidence"]["history"]["messages"][0]["digest"], "failure");
        assert_eq!(v["evidence"]["request"], retry()["evidence"]["request"]);
        assert!(v["resume"].is_string() && v["source_excerpt"].is_null());
        let mut updated = retry();
        updated["evidence"]["prior_activity"] = json!("Waiting for replay");
        let next = Injection::new(home.path(), id, "goal", &current, updated, |_| {})?;
        let sent: Value = serde_json::from_str(&next.text)?;
        assert!(sent["resume"].is_string() && sent["source_excerpt"].is_null());
        assert_eq!(sent["evidence"]["prior_activity"], "Waiting for replay");
        fs::write(&seed.path, b"truncated")?;
        assert_eq!(build(id)?.text, before);
        Ok(())
    }

    #[test]
    fn changed_evidence_or_source_is_always_sent_in_full() -> Result<()> {
        let home = tempfile::tempdir()?;
        let id = Uuid::new_v4();
        let goal = json!({"threadId":id,"objective":"goal"});
        Injection::new(
            home.path(),
            id,
            "goal",
            &Value::Null,
            prompt("first", 1, json!([])),
            |_| {},
        )?
        .acknowledge();
        let check = |current: &Value, p: Value| -> Result<()> {
            let sent = Injection::new(home.path(), id, "goal", current, p.clone(), |_| {})?;
            let body: Value = serde_json::from_str(&sent.text)?;
            assert_eq!(body["source_excerpt"], p["source_excerpt"]);
            assert_eq!(body["read_only_references"], p["read_only_references"]);
            assert_eq!(body["evidence"]["request"], p["evidence"]["request"]);
            Ok(())
        };
        check(&json!({"threadId":id,"objective":"different"}), retry())?;
        for key in [
            "incident",
            "cycle",
            "nearby",
            "retry_basis",
            "capacity_pressure",
            "pull_request",
            "previous_status",
        ] {
            let mut p = retry();
            p["evidence"]["request"][key] = json!("changed");
            check(&goal, p)?;
        }
        for key in [
            "source_excerpt",
            "read_only_references",
            "reference_revision",
            "focus",
        ] {
            let mut p = retry();
            p[key] = json!("changed");
            check(&goal, p)?;
        }
        let mut p = retry();
        p["evidence"]["history"]["messages"][1]["body"]["message"]["reply"] =
            json!({"decision":"new"});
        check(&goal, p)?;
        Ok(())
    }

    #[test]
    fn resumed_input_keeps_new_feedback_and_portable_chat_is_unmodified() -> Result<()> {
        let (home, db, n, _) = crate::engine::review_fixture(None)?;
        let id = Uuid::new_v4();
        let first = db.transaction(|c| {
            chat::append(
                c,
                n,
                json!({"epoch":n,"role":"prior_review","review":"seed"}),
            )?;
            let mut p = prompt("first", 1, json!([]));
            p["evidence"]["history"] = chat::recent(c, n)?;
            p["evidence"]["entry"] = json!(chat::append(
                c,
                n,
                json!({"epoch":n,"role":"controller","turn":1})
            )?);
            Ok(p)
        })?;
        let seed = Injection::new(home.path(), id, "goal", &Value::Null, first, |_| {})?;
        assert!(seed.text.contains("seed"));
        seed.acknowledge();
        db.transaction(|c| {
            chat::append(
                c,
                n,
                json!({"epoch":n,"role":"agent","coordinator":"review pending"}),
            )?;
            chat::append(
                c,
                n,
                json!({"epoch":n,"role":"prior_review","review":"new information"}),
            )?;
            Ok(())
        })?;
        let history = chat::export(&db.conn, n)?;
        let mut input = retry();
        input["evidence"]["history"] = chat::recent(&db.conn, n)?;
        let current = json!({"threadId":id,"objective":"goal"});
        let sent = Injection::new(home.path(), id, "goal", &current, input.clone(), |_| {})?;
        let v: Value = serde_json::from_str(&sent.text)?;
        assert_eq!(v["evidence"]["history"]["messages"], json!(history[2..]));
        assert!(v["source_excerpt"].is_string());
        assert_eq!(chat::export(&db.conn, n)?, history);
        let other = tempfile::tempdir()?;
        let imported = Injection::new(other.path(), id, "goal", &current, input, |_| {})?;
        assert!(imported.text.contains("seed"));
        Ok(())
    }
}
