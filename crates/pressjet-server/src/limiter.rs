//! Per-key rate limits as token buckets: a key may spend `burst` requests at once and earns
//! `per_minute` back over each minute.

use std::collections::HashMap;
use std::sync::Mutex;
use std::time::{Duration, Instant};

use crate::keys::RateLimit;

struct Bucket {
    tokens: f64,
    updated: Instant,
    full_at: Instant,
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
    state: Mutex<State>,
}

#[derive(Default)]
struct State {
    buckets: HashMap<String, Bucket>,
    last_cleanup: Option<Instant>,
}

/// Minimum interval between scans of a large bucket table.
const CLEANUP_INTERVAL: Duration = Duration::from_secs(600);

impl Limiter {
    pub fn check(&self, key: &str, limit: RateLimit) -> Decision {
        self.check_at(key, limit, Instant::now())
    }

    fn check_at(&self, key: &str, limit: RateLimit, now: Instant) -> Decision {
        let rate = f64::from(limit.per_minute) / 60.0;
        let capacity = f64::from(limit.burst);
        let mut state = self.state.lock().expect("rate limit buckets");

        if state.buckets.len() > 10_000
            && state.last_cleanup.is_none_or(|last| now.duration_since(last) >= CLEANUP_INTERVAL)
        {
            state.buckets.retain(|_, bucket| bucket.full_at > now);
            state.last_cleanup = Some(now);
        }

        let bucket = state.buckets.entry(key.to_owned()).or_insert(Bucket {
            tokens: capacity,
            updated: now,
            full_at: now,
        });
        // Concurrent checks can reach the lock in a different order than they read the clock.
        let now = now.max(bucket.updated);
        let earned = now.duration_since(bucket.updated).as_secs_f64() * rate;

        bucket.tokens = (bucket.tokens + earned).min(capacity);
        bucket.updated = now;

        let allowed = bucket.tokens >= 1.0;

        if allowed {
            bucket.tokens -= 1.0;
        }

        let missing = capacity - bucket.tokens;
        let reset = (missing / rate).ceil() as u64;
        bucket.full_at = now + Duration::from_secs(reset);

        Decision {
            allowed,
            limit: limit.burst,
            remaining: bucket.tokens.floor() as u32,
            retry_after: if allowed { 0 } else { ((1.0 - bucket.tokens) / rate).ceil() as u64 },
            reset,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reordered_checks_do_not_earn_the_same_interval_twice() {
        let limiter = Limiter::default();
        let limit = RateLimit { per_minute: 60, burst: 1 };
        let early = Instant::now();
        let late = early + Duration::from_secs(1);
        assert!(limiter.check_at("a", limit, late).allowed);
        assert!(!limiter.check_at("a", limit, early).allowed);
        assert!(!limiter.check_at("a", limit, late).allowed);
    }

    #[test]
    fn cleanup_preserves_a_partly_refilled_bucket() {
        let limiter = Limiter::default();
        let start = Instant::now();
        let later = start + CLEANUP_INTERVAL;
        let limit = RateLimit { per_minute: 1, burst: 20 };
        for _ in 0..limit.burst {
            assert!(limiter.check_at("slow", limit, start).allowed);
        }
        {
            let mut state = limiter.state.lock().unwrap();
            for id in 0..10_000 {
                state
                    .buckets
                    .insert(id.to_string(), Bucket { tokens: 1.0, updated: start, full_at: start });
            }
        }
        assert_eq!(limiter.check_at("slow", limit, later).remaining, 9);
        assert_eq!(limiter.state.lock().unwrap().buckets.len(), 1);
    }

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
