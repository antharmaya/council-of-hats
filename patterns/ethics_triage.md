# Ethics Triage

> **Source:** DDIA 2nd Edition, Chapter 14 — "Privacy, Data Minimization, and Consent"
> **Author:** Martin Kleppmann / Matt Riccomini

## Purpose

Before building any feature that touches user data, run the ethics triage.
This is a gate — not a suggestion.

## Structured Questions

1. **What user data does this touch?** (choice: ["personally identifiable info",
   "financial data", "health data", "location data", "behavioral data",
   "no user data — internal only"])

2. **Data minimization check:** Do we actually need this data? (scale: 1-10,
   1=we absolutely need it, 10=we could delete it and nobody would notice)

3. **Consent mechanism:** (choice: ["explicit opt-in", "implicit (part of ToS)",
   "opt-out", "no consent collected"])

4. **What's the retention policy?** (open)
   - How long do we keep it?
   - What's the deletion process?
   - Is there a data export path?

5. **Worst-case scenario:** (open)
   - If this data is leaked, what happens? Can it be linked back to individuals?

6. **Confidence in ethical soundness?** (scale: 1-10)

## Anti-Patterns

- **"We'll fix privacy later"** — you won't. It's always harder retroactively.
- **Dark patterns:** Making opt-out harder than opt-in
- **Data hoarding:** Storing everything "just in case"
