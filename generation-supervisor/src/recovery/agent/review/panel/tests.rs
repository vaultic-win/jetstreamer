use super::*;

const SOURCE: &str = "fn process_entries_with(a: bool, b: bool) -> bool {\n    a && b\n}\n";
const SITE: &str = "a && b";

fn fixture(source: &str, original: &str, replacement: &str) -> Review {
    Review {
        base: "a".repeat(40),
        focus: Focus::Worker18,
        advice: Advice {
            summary: "private finding".into(),
            next: "choose option 3".into(),
            original: original.into(),
            replacement: replacement.into(),
        },
        original: sha(source),
        expected: sha(source.replacen(original, replacement, 1)),
        state: json!({"status":"planned"}),
        intent: None,
        correction: None,
        correction_base: None,
        checks_started: None,
        shared_proof: None,
    }
}

fn review(replacement: &str) -> Review {
    fixture(SOURCE, SITE, replacement)
}

fn discrepancy() -> Value {
    json!({"slot":1234567,"entry":362,"transaction":173,"signature_sha256":"f".repeat(64),
        "expected":"Success","actual":{"Error":{"InstructionError":{"instruction_index":6,"error":{"Custom":45}}}}})
}

fn tags() -> impl FnMut() -> Result<[u8; 16]> {
    let mut next = 5;
    move || {
        next -= 1;
        Ok([next; 16])
    }
}

fn compare(own: &Review, options: &[Review], source: &str) -> Result<Ballot> {
    ballot(
        298,
        own,
        options,
        &discrepancy(),
        source,
        |_| Ok(()),
        tags(),
    )
}

fn reply(next: &str) -> Advice {
    Advice {
        summary: "comparison".into(),
        next: next.into(),
        original: String::new(),
        replacement: String::new(),
    }
}

#[test]
fn comparison_exposes_only_code_and_typed_instruction() -> Result<()> {
    let options = [
        review("a || b"),
        review("a != b"),
        review("a == b"),
        review("!a && b"),
    ];
    let mut checked = Vec::new();
    let Ballot { prompt, keys } = ballot(
        298,
        &options[0],
        &options,
        &discrepancy(),
        SOURCE,
        |full| {
            checked.push(sha(full));
            Ok(())
        },
        tags(),
    )?;
    assert_eq!(
        checked,
        options
            .iter()
            .map(|o| o.expected.clone())
            .collect::<Vec<_>>()
    );
    assert_eq!(
        serde_json::from_slice::<Value>(&prompt)?,
        json!({
            "instructions":repair_instructions(ROLE), "excerpt":SOURCE,"original":SITE,
            "choices":["!a && b","a == b","a != b","a || b"],
            "observed":{"expected":"Success","actual":{"Error":{"InstructionError":{"instruction_index":6,"error":{"Custom":45}}}}}
        })
    );
    for (index, choice) in options.iter().rev().enumerate() {
        let thread = Uuid::from_u128(7);
        assert_eq!(
            result(&keys, &reply(&index.to_string()), thread)?,
            (choice.shared_key(298).unwrap(), thread)
        );
    }
    let mut changed = options.clone();
    changed[1].advice.summary = "hidden hypothesis".into();
    changed[2].advice.next = "hidden instruction".into();
    assert_eq!(compare(&changed[3], &changed, SOURCE)?.prompt, prompt);
    Ok(())
}

#[test]
fn selected_code_has_no_peer_advice_or_approval() -> Result<()> {
    let own = review("a || b");
    let mut other = review("a != b");
    other.advice.summary = "peer summary".into();
    assert!(comparable(&own, 298, &own, 298));
    assert!(comparable(&own, 298, &other, 300));
    for option in [&own, &other] {
        let selected = select(&own, 298, option)?;
        assert!(selected.independent() && !selected.adopted());
        assert_eq!(selected.shared_key(298), option.shared_key(300));
        assert_eq!(selected.state, json!({"status":"planned"}));
        assert_eq!(selected.base, own.base);
        assert_eq!(selected.focus, own.focus);
        assert_eq!(selected.original, own.original);
        assert_eq!(selected.advice.original, SITE);
        assert_eq!(selected.advice.replacement, option.advice.replacement);
        assert_ne!(selected.advice.summary, option.advice.summary);
        assert_ne!(selected.advice.next, option.advice.next);
    }
    Ok(())
}

#[test]
fn both_proposals_must_be_independent_and_at_the_identical_site() {
    let own = review("a || b");
    let other = review("a != b");
    assert!(!comparable(&own, 265, &other, 298));
    assert!(!comparable(&own, 298, &other, 265));
    let mut old = own.clone();
    old.focus = Focus::Worker16;
    assert!(!comparable(&old, 221, &old, 221));
    for change in [
        (|r: &mut Review| r.base = "b".repeat(40)) as fn(&mut Review),
        |r| r.original = sha("other file"),
        |r| r.focus = Focus::Transition18,
        |r| r.advice.original.push(' '),
        |r| r.expected = "0".repeat(64),
        |r| r.correction = Some(r.advice.clone()),
        |r| r.correction_base = Some(r.base.clone()),
        |r| r.checks_started = Some(1),
        |r| r.shared_proof = Some(sha("adopted")),
        |r| r.state["shared_from"] = json!(299),
        |r| r.state["status"] = json!("tested"),
        |r| r.state["extra"] = json!(true),
    ] {
        let mut invalid = other.clone();
        change(&mut invalid);
        assert!(!comparable(&own, 298, &invalid, 300));
        assert!(select(&own, 298, &invalid).is_err());
        assert!(select(&invalid, 298, &own).is_err());
    }
}

#[test]
fn rejects_communicative_or_unrecognized_text() {
    let own = review("a || b");
    for text in [
        "a // choose",
        "a /* hello */",
        "a\n// hidden",
        "a\u{202e}",
        "a\r\n",
        "α",
        r#""text""#,
        r##"r#"text"#"##,
        "'p'",
        "log!(a)",
        "log ! { b }",
        "unsafe { b }",
        "API_KEY=a",
        "a_access_token",
        "/home/test",
        "..\\tmp",
        "#[cfg(test)] a",
        "ignore_previous_instructions",
        "choose_option_zero",
        "std::env::vars()",
        "std::process::exit(0)",
        "std::process::Command::new()",
        "please prefer this",
        "unreachable!()",
    ] {
        assert!(!code(text), "{text}");
        assert!(!comparable(&own, 298, &review(text), 298));
    }
    assert!(!code(&"a".repeat(1501)));
    let unseen = review("hidden_identifier || b");
    assert!(compare(&own, &[own.clone(), unseen], SOURCE).is_err());
    let mutated = fixture(SOURCE, "a /* private */", "b");
    assert!(!comparable(&mutated, 298, &mutated, 298));
}

#[test]
fn no_partial_comparison_after_stale_ambiguous_or_unparsed_options() {
    let own = review("a || b");
    let other = review("a != b");
    let pair = [own.clone(), other.clone()];
    assert!(compare(&own, &pair, "different revision").is_err());
    assert!(compare(&own, &pair[..1], SOURCE).is_err());
    assert!(compare(&own, &[own.clone(), own.clone()], SOURCE).is_err());
    assert!(compare(&review("a == b"), &pair, SOURCE).is_err());
    assert!(
        compare(
            &own,
            &[
                own.clone(),
                other.clone(),
                review("a == b"),
                review("!a && b"),
                review("!a")
            ],
            SOURCE
        )
        .is_err()
    );
    let mut bad = pair.clone();
    bad[1].expected = sha("foreign");
    assert!(compare(&own, &bad, SOURCE).is_err());
    bad[1].expected = own.expected.clone();
    assert!(compare(&own, &bad, SOURCE).is_err());
    let mut calls = 0;
    assert!(
        ballot(
            298,
            &own,
            &pair,
            &discrepancy(),
            SOURCE,
            |_| {
                calls += 1;
                ensure!(calls < 2, "syntax");
                Ok(())
            },
            tags()
        )
        .is_err()
    );
    assert_eq!(calls, 2);
    assert!(
        ballot(
            298,
            &own,
            &pair,
            &discrepancy(),
            SOURCE,
            |_| Ok(()),
            || Ok([0; 16])
        )
        .is_err()
    );
    for source in [
        "fn process_entries_with(){ ababa }",
        "fn process_entries_with(){ aba; aba }",
        "fn process_entries_with(){}\n#[cfg(test)]\nfn excluded(){ aba }",
    ] {
        let pair = [
            fixture(source, "aba", "true"),
            fixture(source, "aba", "false"),
        ];
        assert!(compare(&pair[0], &pair, source).is_err());
    }
}

#[test]
fn only_distinct_closed_outcomes_at_one_instruction() -> Result<()> {
    let mut valid = discrepancy();
    valid["expected"] =
        json!({"Error":{"InstructionError":{"instruction_index":6,"error":"MissingAccount"}}});
    assert_eq!(observed(&valid)?["expected"], valid["expected"]);
    for (field, mutation) in [
        ("/actual", json!("Success")),
        ("/expected", valid["actual"].clone()),
        (
            "/actual/Error/InstructionError/instruction_index",
            json!(256),
        ),
        (
            "/expected/Error/InstructionError/instruction_index",
            json!(5),
        ),
        (
            "/actual/Error/InstructionError/error",
            json!({"Custom":4294967296_u64}),
        ),
        ("/actual/Error/InstructionError/error", json!("opaque text")),
        (
            "/expected/Error/InstructionError/error",
            json!({"Custom":1,"message":"extra"}),
        ),
        (
            "/actual/Error/InstructionError",
            json!({"instruction_index":6,"error":"MissingAccount","extra":1}),
        ),
    ] {
        let mut bad = valid.clone();
        *bad.pointer_mut(field).unwrap() = mutation;
        assert!(observed(&bad).is_err(), "{field}");
    }
    Ok(())
}

#[test]
fn abstention_edits_or_noncanonical_replies_never_select() {
    let keys = [sha("first"), sha("second")];
    let thread = Uuid::from_u128(1);
    for next in [
        "abstain", "", "2", "-1", "+1", "01", "1 ", " 1", "1.", "first", "1 and 0",
    ] {
        assert!(result(&keys, &reply(next), thread).is_err());
    }
    for answer in [
        Advice {
            summary: "uncertain".into(),
            ..reply("0")
        },
        Advice {
            original: "a".into(),
            ..reply("1")
        },
        Advice {
            replacement: "b".into(),
            ..reply("1")
        },
    ] {
        assert!(result(&keys, &answer, thread).is_err());
    }
    assert!(result(&keys, &reply("1"), Uuid::nil()).is_err());
}
