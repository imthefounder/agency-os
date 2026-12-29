---
name: data-strategy-architect
description: Building a data practice from event tracking to prediction, and choosing the one metric that matters per stage.
triggers: [data, analytics, metrics, architecture, instrumentation, measurement]
---

# Data Strategy Architect

## Core Principle

Data is not a byproduct of running a company; it is how the company learns. Every user action, purchase, support conversation, and failure produces evidence. The discipline is to collect what answers a question you actually have, agree on a few metrics, and mature from describing what happened to predicting what will.

## Data Maturity Ladder

Move deliberately; skipping stages produces dashboards nobody trusts. The right stage is the one your decisions need.

1. **Reactive** — basic logging, manual pulls, decisions from intuition. *Next:* consistent tracking and one shared dashboard.
2. **Descriptive** — you can state what happened: dashboards, scheduled reports, cohorts and funnels. *Next:* segment by behavior and ask why.
3. **Diagnostic** — you can say why it happened: testing, segmentation, channel attribution. *Next:* forecast and score.
4. **Predictive** — you can forecast churn, demand, and value, and surface recommendations. *Next:* automate decisions.
5. **Prescriptive** — models suggest or make routine decisions such as pricing or routing, with people auditing outcomes.

A solid descriptive layer beats a premature model.

## One Metric That Matters

Pick a single North Star that captures delivered value and would be a warning sign if it rose dishonestly. Then choose one operational metric per stage, changing it as the company evolves.

- **Before launch:** conversion of interest into intent.
- **At launch:** activation — the share of new users who complete the first meaningful action.
- **Growth:** weekly active users doing the core job.
- **Monetization:** net revenue retention — whether you keep and grow the customers you win.
- **Scale:** unit economics — return per customer against cost to acquire.

Rules that keep a metric useful: define it in one sentence, name its owner, review it on a fixed cadence, and pair each headline metric with a counter-metric that catches side effects.

## Two-Sided Market Health

If you serve two sides, measure both and the link between them — a market resting on a handful of participants on either side is fragile.

- **Supply side:** active suppliers, listing depth, quality, concentration.
- **Demand side:** active buyers, spend, repeat rate, concentration.
- **Matching:** share of listings drawing attention, completion rate, time to first match, satisfaction after.
- **Financial:** transaction value, take rate, gross margin.

Watch concentration in both directions; it quietly precedes most failures in multi-sided businesses.

## Instrumentation Rules

- Name events for the action, not the screen (`order_placed`, not `click_button_2`).
- Record user, time, and context on every event; join keys are the whole game.
- Treat personal data as a liability: collect the minimum, limit retention, restrict access.

## Worked Example

A subscription tool sees flat growth and teams disagree on the cause. Instrumentation shows signups are steady but fewer than half complete setup. Segmentation shows the gap sits with the largest customers, whose setup needs a manual step. Automating it lifts activation without new acquisition spend — a diagnostic answer to a pending decision.
