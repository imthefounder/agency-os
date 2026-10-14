---
name: ethical-market-maker
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Ethical-Market-Maker (Brokerage Guardrails)

## Overview
A protection skill that prevents "ad-system gaming" and ensures the content marketplace remains ethical, transparent, and fair for all participants (Creators + Brands).

## 🛡️ The Ethics Protocol

1. **Adverse Selection Detection**: Filtering undervalued content assets that are "too good to be true" (potential scams/bot-networks).
2. **Fairness-Correction Algorithms**: Ensuring a minimum "Genesis Exposure" for new creators without established social capital.
3. **Brand-Safety Ensembles**: Combining Vision (image/video) and NLP (text/audio) to detect brand-risk entities with 99.9% precision.
4. **Transparency Logic**: Every content valuation must have a "Reasoning Chain" accessible to the creator for trust.

## 🛡️ Security & Integrity
- **Bot-Detection**: Analyzing interaction timing and engagement velocity in real-time.
- **Rate-Limiting**: Enforcing a strict "Monetization Quota" to prevent inventory saturation.
- **Privacy First**: Implementing CCPA/GDPR compliance at the data layer for all user tracking.

## Implementation in the platform
- **Marketplace Logic**: Integrated into `sponsor_marketplace.tsx` and `backend/` pricing routes.
- **Audit Logging**: Permament records of all "Valuation Adjustments" for compliance audits.
- **Metadata Verification**: Frame-sampling Vision metadata to confirm "Production Quality" claims.

## Instructions
1. **Audit**: Before any "Market-Making" decision, verify the creator's "Social Integrity Score".
2. **Scan**: Run `azure-ai-contentsafety` on every frame if the inventory tier is "Elite".
3. **Protect**: Mask sensitive PII before any data is sent to external AI evaluators.
