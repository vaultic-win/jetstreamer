//! Match the Gent goal babysitter's provider-error boundary. Only a failed
//! turn or a rejected RPC is input here. Never classify assistant content,
//! tool output, an interrupted turn or a notification about an internal retry.
use super::*;

fn transient(error: &Value) -> bool {
    if !error.is_object() || !error["misalignment"].is_null() {
        return false;
    }
    let info = &error["codexErrorInfo"];
    let code = match info {
        Value::String(s) => s.as_str(),
        Value::Object(m) if m.len() == 1 => m.keys().next().unwrap().as_str(),
        Value::Null => "",
        _ => return false,
    };
    let http = info[code]["httpStatusCode"].as_u64();
    if http.is_some_and(|s| matches!(s, 401 | 403)) {
        return false;
    }
    match code {
        "serverOverloaded"
        | "flexUnavailable"
        | "overloaded"
        | "overloaded_error"
        | "rateLimitExceeded"
        | "usageLimitExceeded"
        | "rate_limit"
        | "rate_limit_error"
        | "responseStreamDisconnected"
        | "responseStreamConnectionFailed"
        | "network_error"
        | "internalServerError"
        | "server_error" => true,
        ""
        | "other"
        | "badRequest"
        | "api_error"
        | "unknown"
        | "invalid_request_error"
        | "httpConnectionFailed"
        | "responseTooManyFailedAttempts" => {
            if matches!(http, Some(408 | 429 | 500 | 502 | 503 | 504)) {
                return true;
            }
            ["message", "additionalDetails"]
                .iter()
                .filter_map(|k| error[*k].as_str())
                .any(|s| {
                    let text = s.to_ascii_lowercase();
                    [
                        "at capacity",
                        "model is overloaded",
                        "model is currently overloaded",
                        "currently experiencing high demand, which may cause temporary errors",
                        "incomplete response returned, reason: max_output_tokens",
                        "rate limited",
                        "rate limit exceeded",
                        "rate limit reached",
                        "too many requests",
                        "rate_limit_exceeded",
                        "stream disconnected",
                        "stream interrupted",
                        "connection reset",
                        "stream closed before",
                        "disconnected before completion",
                        "connection was closed",
                        "connection timed out",
                    ]
                    .iter()
                    .any(|p| text.contains(p))
                })
        }
        // In particular, do not confuse policyCapacityUnavailable, spend
        // restrictions, invalid credentials or safety refusals with demand.
        _ => false,
    }
}

pub(super) fn rpc(error: &Value) -> Failure {
    let detail = if error["data"].is_object() {
        &error["data"]
    } else {
        error
    };
    if transient(detail) {
        Failure::Transient
    } else {
        Failure::Protocol
    }
}

pub(super) fn completed(turn: &Value, expected: Option<&str>) -> Call<()> {
    if expected.is_none() || turn["id"].as_str() != expected {
        return Err(Failure::Turn);
    }
    match turn["status"].as_str() {
        Some("completed") if turn["error"].is_null() => Ok(()),
        Some("failed") if transient(&turn["error"]) => Err(Failure::Transient),
        _ => Err(Failure::Turn),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_matching_terminal_provider_errors_resume() {
        for e in [
            json!({"codexErrorInfo":"serverOverloaded"}),
            json!({"codexErrorInfo":"rateLimitExceeded"}),
            json!({"codexErrorInfo":{"httpConnectionFailed":{"httpStatusCode":503}}}),
            json!({"codexErrorInfo":{"responseStreamDisconnected":{"httpStatusCode":null}}}),
            json!({"message":"Model is at capacity"}),
            json!({"additionalDetails":"Connection reset by peer"}),
        ] {
            let mut turn = json!({"id":"a","status":"failed","error":e});
            assert!(matches!(
                completed(&turn, Some("a")),
                Err(Failure::Transient)
            ));
            assert!(matches!(completed(&turn, Some("b")), Err(Failure::Turn)));
            turn["status"] = json!("interrupted");
            assert!(matches!(completed(&turn, Some("a")), Err(Failure::Turn)));
            assert!(matches!(rpc(&json!({"data":e})), Failure::Transient));
        }
        for code in [
            "policyCapacityUnavailable",
            "cyberPolicy",
            "unauthorized",
            "organizationSpendLimitExceeded",
            "modelNotFound",
        ] {
            assert!(!transient(
                &json!({"codexErrorInfo":code,"message":"Model is at capacity"})
            ));
        }
        assert!(!transient(
            &json!({"misalignment":{},"codexErrorInfo":"serverOverloaded"})
        ));
        assert!(!transient(&json!({"message":"unknown"})));
    }
}
