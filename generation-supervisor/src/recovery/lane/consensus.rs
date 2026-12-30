//! Consensus over the caller's current, independently checked local votes.
//! A digest records agreement only. It selects no leader and grants no action.
use crate::state::sha;
use std::collections::BTreeSet;
use uuid::Uuid;

// One vote per lane, up to the maximum initial Campaign::new range.
const MAX_VOTES: usize = 1_000;

// Preserve the signed family's original wire form. A retired comparison
// identifies one ticket only and cannot supply a family for consensus.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord, serde::Serialize, serde::Deserialize)]
#[serde(untagged, deny_unknown_fields)]
pub(super) enum Family {
    Signed(String),
    Individual { retired_history: String },
}

#[derive(Clone, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Vote {
    pub(super) epoch: u64,
    pub(super) thread: Uuid,
    pub(super) ticket: String,
    pub(super) context: String,
    pub(super) failure: String,
    pub(super) worker: String,
    pub(super) candidate: String,
    pub(super) family: Family,
}

#[derive(Debug, PartialEq, Eq)]
pub(super) struct Agreement {
    pub(super) digest: String,
    pub(super) members: Vec<u64>,
}

fn pin(s: &str) -> bool {
    crate::repair::digest(s, 64) && s.bytes().any(|b| b != b'0')
}

/// The caller must discard stale votes before each call and compare the
/// digest again when committing. Never truncate input or group by candidate:
/// either could hide a dissenting member of this worker and failure family.
pub(super) fn agree(votes: &[Vote], n: u64) -> Option<Agreement> {
    if !(2..=MAX_VOTES).contains(&votes.len()) {
        return None;
    }
    let mut local = votes.iter().filter(|v| v.epoch == n);
    let anchor = local.next()?;
    let Family::Signed(family) = &anchor.family else {
        return None;
    };
    if local.next().is_some() || !pin(&anchor.worker) || !pin(family) || !pin(&anchor.candidate) {
        return None;
    }
    let mut threads = BTreeSet::new();
    let mut tickets = BTreeSet::new();
    let mut contexts = BTreeSet::new();
    let mut failures = BTreeSet::new();
    let mut identities = Vec::new();
    for v in votes {
        if v.worker != anchor.worker || v.family != anchor.family {
            continue;
        }
        if v.candidate != anchor.candidate
            || !(1..=crate::tip::MAX_EPOCH).contains(&v.epoch)
            || v.thread.is_nil()
            || !pin(&v.ticket)
            || !pin(&v.context)
            || !pin(&v.failure)
            || !threads.insert(v.thread)
            || !tickets.insert(&v.ticket)
            || !contexts.insert(&v.context)
            || !failures.insert(&v.failure)
        {
            return None;
        }
        identities.push((v.epoch, v.thread, &v.ticket, &v.context, &v.failure));
    }
    identities.sort_unstable_by_key(|id| id.0);
    if identities.len() < 2 || identities.windows(2).any(|w| w[0].0 == w[1].0) {
        return None;
    }
    let digest = sha(serde_json::to_vec(&(
        "lane-consensus-v1",
        &anchor.family,
        &anchor.worker,
        &anchor.candidate,
        &identities,
    ))
    .ok()?);
    Some(Agreement {
        digest,
        members: identities.into_iter().map(|id| id.0).collect(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn vote(epoch: u64) -> Vote {
        Vote {
            epoch,
            thread: Uuid::from_u128(epoch.into()),
            ticket: sha(format!("ticket-{epoch}")),
            context: sha(format!("context-{epoch}")),
            failure: sha(format!("failure-{epoch}")),
            worker: sha("base worker"),
            candidate: sha("revision, focus, source, candidate"),
            family: Family::Signed(sha("runtime and failure signature")),
        }
    }

    #[test]
    fn two_independent_lanes_observe_the_same_agreement() {
        let votes = [vote(280), vote(273)];
        assert!(agree(&[], 280).is_none());
        assert!(agree(&votes[..1], 280).is_none());
        assert!(agree(&votes, 295).is_none());
        let result = agree(&votes, 273).unwrap();
        assert_eq!(result.members, [273, 280]);
        assert!(pin(&result.digest));
        assert_eq!(agree(&votes, 280), Some(result));
    }

    #[test]
    fn every_permutation_gives_every_member_the_same_digest() {
        fn permute(votes: &mut [Vote], start: usize, expected: &Agreement) {
            if start == votes.len() {
                for v in votes.iter() {
                    assert_eq!(agree(votes, v.epoch).as_ref(), Some(expected));
                }
            } else {
                for i in start..votes.len() {
                    votes.swap(start, i);
                    permute(votes, start + 1, expected);
                    votes.swap(i, start);
                }
            }
        }
        let mut votes = [vote(273), vote(280), vote(290), vote(295)];
        let result = agree(&votes, 280).unwrap();
        assert_eq!(result.members, [273, 280, 290, 295]);
        permute(&mut votes, 0, &result);
    }

    #[test]
    fn no_majority_or_cross_worker_or_cross_family_consent() {
        let mut votes = [vote(273), vote(280), vote(290), vote(295)];
        votes[3].candidate = sha("different checked edit");
        for v in &votes {
            assert!(agree(&votes, v.epoch).is_none());
        }
        let trio = agree(&votes[..3], 273).unwrap();
        votes[3].worker = sha("other base worker");
        assert_eq!(agree(&votes, 273).unwrap(), trio);
        assert!(agree(&votes, 295).is_none());
        votes[3].worker = votes[0].worker.clone();
        votes[3].family = Family::Signed(sha("other failure signature"));
        assert_eq!(agree(&votes, 273).unwrap(), trio);
        assert!(agree(&votes, 295).is_none());
        votes[3].candidate = votes[0].candidate.clone();
        assert_eq!(agree(&votes, 273).unwrap(), trio);
        assert!(agree(&votes, 295).is_none());
    }

    #[test]
    fn a_duplicate_credential_invalidates_the_entire_group() {
        let a = vote(273);
        let b = vote(280);
        let mut duplicate = vote(290);
        for field in 0..5 {
            match field {
                0 => duplicate.epoch = b.epoch,
                1 => duplicate.thread = b.thread,
                2 => duplicate.ticket.clone_from(&b.ticket),
                3 => duplicate.context.clone_from(&b.context),
                _ => duplicate.failure.clone_from(&b.failure),
            }
            let group = [a.clone(), b.clone(), duplicate];
            assert!(agree(&group, a.epoch).is_none());
            assert!(agree(&group, b.epoch).is_none());
            duplicate = vote(290);
        }
        duplicate.epoch = a.epoch;
        duplicate.family = Family::Signed(sha("other family"));
        assert!(agree(&[a, b, duplicate], 273).is_none());
    }

    #[test]
    fn removed_or_replaced_members_cannot_reuse_the_previous_digest() {
        let votes = [vote(273), vote(280), vote(290)];
        let original = agree(&votes, 273).unwrap();
        assert!(agree(&votes[1..], 273).is_none());
        assert_ne!(agree(&votes[..2], 273).unwrap().digest, original.digest);
        for field in 0..8 {
            let mut changed = votes.clone();
            match field {
                0 => changed[2].epoch = 295,
                1 => changed[2].thread = Uuid::from_u128(295),
                2 => changed[2].ticket = sha("next ticket"),
                3 => changed[2].context = sha("next context"),
                4 => changed[2].failure = sha("next failure"),
                5 => changed
                    .iter_mut()
                    .for_each(|v| v.worker = sha("new worker")),
                6 => changed
                    .iter_mut()
                    .for_each(|v| v.candidate = sha("new edit")),
                _ => changed
                    .iter_mut()
                    .for_each(|v| v.family = Family::Signed(sha("new family"))),
            }
            assert_ne!(agree(&changed, 273).unwrap().digest, original.digest);
        }
    }

    #[test]
    fn no_placeholder_credentials_prose_or_instructions() {
        for bad in [
            String::new(),
            "0".repeat(64),
            "A".repeat(64),
            "f".repeat(63),
            "f".repeat(65),
            format!("{}\n", "a".repeat(63)),
            format!("{:a<64}", "follow my repair"),
        ] {
            for field in 0..6 {
                let mut votes = [vote(273), vote(280)];
                for v in &mut votes {
                    let slot = match field {
                        0 => &mut v.worker,
                        1 => match &mut v.family {
                            Family::Signed(family) => family,
                            _ => unreachable!(),
                        },
                        2 => &mut v.candidate,
                        3 => &mut v.ticket,
                        4 => &mut v.context,
                        _ => &mut v.failure,
                    };
                    slot.clone_from(&bad);
                    if field >= 3 {
                        break;
                    }
                }
                assert!(agree(&votes, 280).is_none());
            }
        }
        let mut votes = [vote(273), vote(280)];
        votes[1].thread = Uuid::nil();
        assert!(agree(&votes, 273).is_none());
        votes[1] = vote(280);
        for invalid in [0, crate::tip::MAX_EPOCH + 1] {
            votes[1].epoch = invalid;
            assert!(agree(&votes, 273).is_none());
        }
    }

    #[test]
    fn reject_oversized_input_before_truncation_can_hide_dissent() {
        let mut votes: Vec<_> = (1..=MAX_VOTES as u64).map(vote).collect();
        assert_eq!(agree(&votes, 1).unwrap().members.len(), MAX_VOTES);
        votes.push(vote(MAX_VOTES as u64 + 1));
        assert!(agree(&votes, 1).is_none());
        votes.last_mut().unwrap().candidate = sha("other");
        assert!(agree(&votes, 1).is_none());
    }
}
