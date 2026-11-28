//! Per-key rate limits as token buckets: a key may spend `burst` requests at once and earns
//! `per_minute` back over each minute.

use std::collections::HashMap;
use std::sync::Mutex;
use std::time::{Duration, Instant};

use crate::keys::RateLimit;

struct Bucket {
    tokens: f64,
    updated: Instant,
}

/// What a request learned about its key's limit, for the response headers.
#[derive(Clone, Copy, Debug)]
pub struct Decision {
    pub allowed: bool,
    pub limit: u32,
    pub remaining: u32,
    /// Seconds until a token is available again (0 when one is now).
    pub retry_after: u64,
    /// Seconds until the bucket is full again.
    pub reset: u64,
}

#[derive(Default)]
pub struct Limiter {
    buckets: Mutex<HashMap<String, Bucket>>,
}

/// Buckets idle this long are full again and can be forgotten.
const FORGET_AFTER: Duration = Duration::from_secs(600);

impl Limiter {
    pub fn check(&self, key: &str, limit: RateLimit) -> Decision {
        self.check_at(key, limit, Instant::now())
    }

    fn check_at(&self, key: &str, limit: RateLimit, now: Instant) -> Decision {
        let rate = f64::from(limit.per_minute) / 60.0;
        let capacity = f64::from(limit.burst);
        let mut buckets = self.buckets.lock().expect("rate limit buckets");

        if buckets.len() > 10_000 {
            buckets.retain(|_, bucket| now.duration_since(bucket.updated) < FORGET_AFTER);
        }

        let bucket =
            buckets.entry(key.to_owned()).or_insert(Bucket { tokens: capacity, updated: now });
        let earned = now.duration_since(bucket.updated).as_secs_f64() * rate;

        bucket.tokens = (bucket.tokens + earned).min(capacity);
        bucket.updated = now;

        let allowed = bucket.tokens >= 1.0;

        if allowed {
            bucket.tokens -= 1.0;
        }

        let missing = capacity - bucket.tokens;

        Decision {
            allowed,
            limit: limit.burst,
            remaining: bucket.tokens.floor() as u32,
            retry_after: if allowed { 0 } else { ((1.0 - bucket.tokens) / rate).ceil() as u64 },
            reset: (missing / rate).ceil() as u64,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn spends_the_burst_then_refills_at_the_rate() {
        let limiter = Limiter::default();
        let limit = RateLimit { per_minute: 60, burst: 3 };
        let start = Instant::now();

        for remaining in [2, 1, 0] {
            let decision = limiter.check_at("a", limit, start);

            assert!(decision.allowed);
            assert_eq!(decision.remaining, remaining);
        }

        let refused = limiter.check_at("a", limit, start);

        assert!(!refused.allowed);
        assert_eq!(refused.retry_after, 1);
        assert!(limiter.check_at("b", limit, start).allowed, "keys have separate buckets");
        assert!(limiter.check_at("a", limit, start + Duration::from_secs(1)).allowed);
    }
}
