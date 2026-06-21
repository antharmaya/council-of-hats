# Failure Modes Analysis

> **Source:** DDIA 2nd Edition, Chapter 9 — "Network, Clock, and Byzantine Faults"
> **Author:** Martin Kleppmann / Matt Riccomini

## Purpose

Identify how a system can fail before it fails. Distinguish between:
- **Network faults** — packets dropped, delayed, reordered
- **Clock faults** — time drift, leap seconds, monotonic vs wall clock
- **Process faults** — crashes, OOM, deadlocks
- **Byzantine faults** — malicious or corrupted inputs

## Structured Questions

1. **What's the blast radius?** (open)
   - How many users are affected per failure mode?
   - Is it degraded (slow) or total (down)?

2. **What failure modes are we designing for?** (choice: ["network partition",
   "slow downstream", "clock skew", "process crash", "OOM", "data corruption",
   "malicious input", "none — we trust the infra"])

3. **What's our mitigation strategy?** (choice: ["retry with backoff",
   "circuit breaker", "bulkhead", "leader election", "replication",
   "checksum/validation", "no mitigation"])

4. **What's the worst case we haven't thought of?** (open)
   - Hint: it's usually a combination of two failure modes at once.

5. **Confidence in failure coverage?** (scale: 1-10)

## Anti-Patterns

- **Infinity stones:** "The cloud handles it" — cloud providers have outages too
- **Single point of denial:** One credential, one DNS record, one gateway
- **Testing only happy path:** If you haven't seen it fail, you haven't tested enough
