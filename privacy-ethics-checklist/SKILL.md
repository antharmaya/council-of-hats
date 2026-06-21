---
name: privacy-ethics-checklist
description: Pre-build privacy and ethics gate — mandatory checklist before any feature touching user data
version: 0.1.0
author: antharmaya
hermes-tool: true
trigger_on:
  - "(?:privacy|data.*collect|consent|GDPR|CCPA|user.*data)"
  - "(?:feature.*launch|deploy.*user|release.*public)"
toolset: council
---

# Privacy & Ethics Checklist

> **Gate:** Do not pass Go until this checklist is complete.

## Pre-Build

- [ ] Have we identified all user data this feature touches?
- [ ] Is there a data minimization opportunity? (Can we use less?)
- [ ] What's the consent mechanism? (Opt-in? Opt-out? Implicit?)
- [ ] What's the retention policy? Documented?
- [ ] Is there a data export/delete path for users?

## Pre-Deploy

- [ ] Privacy review completed?
- [ ] Legal review completed (if applicable)?
- [ ] Can we revert the feature without data loss?
- [ ] Are there monitoring alerts for unexpected data access patterns?
- [ ] Have we documented this in the privacy policy?

## Post-Deploy

- [ ] Monitor for unexpected data collection
- [ ] Schedule privacy review cadence (quarterly?)
- [ ] Document any incidents for the audit trail
