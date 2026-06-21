# End-to-End Verification

> **Source:** DDIA 2nd Edition, Chapter 13 — "If You Can't Trust the End-to-End, You Can't Trust Anything"
> **Author:** Martin Kleppmann / Matt Riccomini

## Purpose

Trust-but-verify. No subsystem is perfectly reliable — the only way to ensure
correctness is end-to-end checks at the application layer.

## Structured Questions

1. **What's the data integrity contract?** (open)
   - Exactly-once processing? At-least-once? Best-effort?
   - What checksum/validation happens at each boundary?

2. **Where could silent corruption occur?** (open)
   - Network proxies rewriting responses
   - Database silent data corruption
   - Language-level type coercion

3. **What's our verification mechanism?** (choice: ["application-layer checksums",
   "idempotency keys", "audit log", "reconciliation job", "manual spot-check",
   "none"])

4. **What happens when verification fails?** (choice: ["alert + halt",
   "alert + continue", "auto-retry", "degraded mode", "not defined"])

5. **Confidence in data integrity?** (scale: 1-10)

## Anti-Patterns

- **Trusting the transport:** TLS guarantees delivery, not correctness
- **Single checksum point:** If the checksum calculator is buggy, everything passes
- **No auditing:** Without logs, you can't prove what happened
