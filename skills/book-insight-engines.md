---
name: book-insight-engines
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# 90-Book Insight Engines — Skill Registry

## Description
Seven production-grade Python engines derived from the synthesis of 90 books across
business strategy, neuroscience, philosophy, design, fundraising, leadership, data, and marketing.
Each engine implements a novel cross-domain innovation unique to a creator advertising marketplace.

## When to Use
- Building or modifying recommendation algorithms → **Hebbian Content Graph**
- Measuring product-market fit or retention → **Retention PMF Engine**
- Planning platform growth phases or tracking flywheel health → **Rockefeller Flywheel Engine**
- Designing engagement loops or ethical hook cycles → **Three-Sided Hook Engine**
- Pricing content leases or setting creator revenue shares → **Distributive Justice Pricing**
- Building or modifying the content feed → **Minimum Specs Feed Engine**
- Any combination of the above — these systems are designed to integrate

## System Inventory

### 1. Hebbian Content Graph
- **File:** `backend/platform_backend/recommendation/hebbian_content_graph.py`
- **Source:** Hebb (1949), Minsky (Society of Mind), Kwik (Brain Power)
- **Innovation:** Content-as-Neurons, Engagement-as-Synapses. Co-engaged content strengthens association weights via dual-trace decay (reverberatory + structural).
- **Singleton:** `hebbian_content_graph`

### 2. Retention IS PMF Engine
- **File:** `backend/platform_backend/analytics/retention_pmf_engine.py`
- **Source:** Alex Schultz (YC), Lean Analytics, How to Start a Startup
- **Innovation:** Three-sided cohort retention tracking (creators, advertisers, consumers independently). Automated curve-flattening PMF detection per user type.
- **Singleton:** `retention_pmf_engine`

### 3-4. Rockefeller Ecosystem + Good-to-Great Flywheel Engine
- **File:** `backend/platform_backend/analytics/rockefeller_flywheel_engine.py`
- **Source:** Rockefeller (Nordang), Collins (Good to Great), Hoffman (Blitzscaling)
- **Innovation:** 4-phase ecosystem strategy (Supply → Demand → Data → Standard) measured by 5-stage flywheel (Creators → Inventory → Advertisers → Earnings → Creators). The flywheel MEASURES the Rockefeller strategy.
- **Singleton:** `rockefeller_flywheel`

### 5. Three-Sided Hook Engine (Hooked × 3)
- **File:** `backend/platform_backend/analytics/three_sided_hook_engine.py`
- **Source:** Nir Eyal (Hooked), Business of Belief (Asacker), Design Thinking Playbook
- **Innovation:** Complete Hook cycles (Trigger→Action→Variable Reward→Investment) for creators, advertisers, AND consumers. Includes Manipulation Matrix enforcement — automated ethical guardrails.
- **Singleton:** `three_sided_hook_engine`

### 6. Aristotle's Distributive Justice Pricing
- **File:** `backend/platform_backend/economy/aristotle_distributive_justice.py`
- **Source:** Aristotle (Nicomachean Ethics V.3), Adam Smith, Rawls, Grant (Give and Take)
- **Innovation:** Quality-weighted dynamic pricing. Revenue share scales with verified QUALITY of contribution (50% → 78%), not raw follower count. Three justice mechanisms: Distributive (merit-based share), Corrective (anti-gaming), Commutative (mutual benefit validation). Golden Mean pricing using φ-ratio.
- **Singleton:** `distributive_justice_engine`
- **Key Classes:** `VirtueTier`, `QualityDimension`, `JustPriceResult`, `CorrectiveAction`, `MutualBenefitScore`

### 7. Minimum Specs Feed Engine — Engagement Maximization
- **File:** `backend/platform_backend/recommendation/minimum_specs_feed.py`
- **Source:** Morgan (Organizations as Brains, Ch.4), Nir Eyal (Hooked), Jim Kwik (Limitless), Design Thinking Playbook
- **Innovation:** Engagement-maximization feed with infinite scroll and 8 operating specs. No session limits, no scroll caps. Infinite feed, intensity optimization (always surface the most engaging content), engagement rewards (XP dopamine milestones), novelty injection (prevent content fatigue to keep scrolling), user personalization (control = investment), smart ad spacing (maintain scroll velocity for max CPM), trust signals (loyalty builder), fresh voices (content pipeline). Maximizes time-on-app and revenue.
- **Singleton:** `minimum_specs_feed`
- **Key Classes:** `FeedSpec`, `EngagementPhase`, `FeedItem`, `SessionState`, `FeedConfig`

## Integration Map

```
HebbianContentGraph ──(candidates)──→ MinimumSpecsFeed ──(feed)──→ User
         │                                    │
         │                                    ├── DistributiveJusticePricing (ad CPL)
         │                                    └── ThreeSidedHookEngine (engagement)
         │
         └── RetentionPMFEngine (measures if the above is working)
                    │
                    └── RockefellerFlywheelEngine (tracks ecosystem phase)
```

## Virtue Tier Revenue Shares (System 6)
| Tier     | Min Score | Revenue Share | Pricing Multiplier |
|----------|-----------|---------------|--------------------|
| Bronze   | 0.00      | 50%           | 1.00x              |
| Silver   | 0.40      | 55%           | 1.15x              |
| Gold     | 0.60      | 62%           | 1.35x              |
| Platinum | 0.80      | 70%           | 1.60x              |
| Paragon  | 0.92      | 78%           | 2.00x              |

## Feed Operating Specs (System 7)
| Spec                     | Design Intent                                         |
|--------------------------|-------------------------------------------------------|
| Infinite Feed            | No scroll limits, no time caps. Feed never ends.       |
| Intensity Optimization   | Always surface the most engaging content per phase (Hook→Flow→Deep Scroll→Marathon) |
| Engagement Rewards       | XP dopamine milestones at 10 min, every 15 min after — up to 20 per session |
| Novelty Injection        | Min 10% discovery content — prevents fatigue, keeps scrolling |
| Trust Signals            | "Why you see this" builds loyalty and daily returns    |
| User Personalization     | More control = more invested = longer sessions          |
| Ad Spacing               | Hard max 20%, default 15%, min 3 organic between ads — scroll velocity + CPM |
| Fresh Voices             | 5% new creators — keeps content supply exciting         |
