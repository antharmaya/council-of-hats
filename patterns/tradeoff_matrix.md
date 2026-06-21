# Trade-Off Matrix

> **Source:** DDIA 2nd Edition, Chapter 1 — "The Only Thing That Matters Is the Trade-Off"
> **Author:** Martin Kleppmann / Matt Riccomini

## Purpose

Every architecture decision is a trade-off. There is no perfect system — only
the one whose imperfections you can best tolerate.

## Structured Questions

1. **What are we comparing?** (choice: ["cloud vs self-host", "monolith vs microservices",
   "SQL vs NoSQL", "sync vs async", "push vs pull", "custom vs off-the-shelf"])

2. **What's the most important constraint?** (scale: 1=development speed,
   5=operational simplicity, 10=performance at scale)

3. **What happens when this choice is wrong?** (open)
   - How hard is it to undo?
   - What's the migration cost?
   - Can we run both in parallel?

4. **What are we implicitly deprioritizing?** (open)
   - Every "yes" to one option is a "no" to something else.

5. **Confidence in this decision?** (scale: 1-10)

## Anti-Patterns

- **False dichotomy:** Presenting only two options when others exist
- **Over-weighting the present:** Choosing what's easy now over what's right long-term
- **Argument from authority:** "Google uses it" is not a trade-off analysis

## Example

| Criterion | Cloudflare Workers | Vercel Edge | Self-hosted |
|-----------|-------------------|-------------|-------------|
| Cold start | ~5ms | ~50ms | N/A |
| Data locality | 300+ locations | 100+ locations | 1 location |
| Cost at scale | $0.15/1M req | $0.60/1M req | $50/mo VPS |
| Vendor lock-in | Medium | Medium | None |
| Dev velocity | Fast | Fastest | Slow |
