---
name: startup-execution-playbook
description: Battle-tested startup execution frameworks for the platform. Synthesized from The Lean Startup (Ries), The Hard Thing About Hard Things (Horowitz), Blitzsc
triggers: [battle, tested, startup, execution, frameworks]
imported_from: SKILL.md
---
# Startup Execution Playbook: From Zero to Product-Market Fit and Beyond

## Core Principle
Startups don't fail because of bad ideas — they fail because they **build the wrong thing, too slowly, without validation**. The cure is a relentless cycle of hypothesis → experiment → evidence → iteration, combined with the courage to make hard decisions fast.

---

## 1. Build-Measure-Learn Engine (Ries)

### The Minimum Viable Experiment Framework
```python
class BuildMeasureLearn:
    """
    Every feature is a hypothesis. Every launch is an experiment.
    From The Lean Startup (Eric Ries).
    """

    EXPERIMENT_TEMPLATE = {
        'hypothesis': '',          # "We believe that [action] will cause [outcome]"
        'leap_of_faith': '',       # The riskiest assumption in the hypothesis
        'minimum_test': '',        # Smallest thing we can build to test it
        'success_metric': '',      # Quantitative measure of success
        'threshold': '',           # Number that means "validated" vs "invalidated"
        'time_box': '',            # Maximum time before we evaluate (1-2 weeks max)
        'decision': ''             # Persevere, Pivot, or Kill
    }

    # the platform-specific experiments
    EXPERIMENT_QUEUE = [
        {
            'hypothesis': 'Creators who see transparent earnings dashboards retain 2x longer',
            'leap_of_faith': 'Transparency drives retention, not just feature novelty',
            'minimum_test': 'A/B test: dashboard with earnings breakdown vs. simple total',
            'success_metric': '30-day retention rate',
            'threshold': '>1.5x improvement',
            'time_box': '2 weeks'
        },
        {
            'hypothesis': 'Brands will pay 20% more for verified engagement metrics',
            'leap_of_faith': 'Brands value verification enough to pay premium',
            'minimum_test': 'Offer verified vs. standard tier to 10 brand prospects',
            'success_metric': 'Conversion rate and willingness-to-pay',
            'threshold': '>30% choose premium tier',
            'time_box': '3 weeks'
        },
        {
            'hypothesis': '50% revenue share attracts creators from lower-share platforms',
            'leap_of_faith': 'Revenue share is the primary switching motivation',
            'minimum_test': 'Landing page A/B: lead with revenue share vs. other benefits',
            'success_metric': 'Sign-up conversion rate',
            'threshold': 'Revenue share messaging converts >2x',
            'time_box': '1 week'
        }
    ]

    PIVOT_TYPES = {
        'zoom_in': 'A single feature becomes the whole product',
        'zoom_out': 'The whole product becomes a single feature of something larger',
        'customer_segment': 'Same product, different target customer',
        'customer_need': 'Same customer, different problem',
        'platform': 'Change from application to platform (or vice versa)',
        'business_architecture': 'Switch from high margin/low volume to low margin/high volume',
        'value_capture': 'Change monetization model',
        'channel': 'Same product, different distribution channel',
        'technology': 'Same product, different technology stack'
    }
```

---

## 2. Product-Market Fit Measurement

### The PMF Evidence Hierarchy
```markdown
## Sean Ellis Test (Gold Standard)
- Survey question: "How would you feel if you could no longer use the platform?"
- Answers: Very disappointed / Somewhat disappointed / Not disappointed / N/A
- PMF threshold: >40% answer "Very disappointed"
- Sample size: Minimum 40 users who have used the product 2+ times

## Retention Cohort Analysis
- Plot % active users by signup cohort at Day 1, 7, 14, 30, 60, 90
- PMF signal: Retention curve flattens (doesn't approach zero)
- the platform target: 30-day retention > 25% for creators, > 40% for consumers

## Revenue Metrics
- Net Revenue Retention (NRR) > 100% = users spending more over time
- Negative churn = expansion revenue > lost revenue
- the platform signal: Average creator earnings growing month-over-month

## Organic Growth
- Viral coefficient (K-factor) > 1.0 = exponential organic growth
- K = invites_per_user × conversion_rate_per_invite
- CAC trending down while growth accelerates

## The "Hair on Fire" Test (Ries)
- Are users desperate for your solution? (Not just "nice to have")
- Are they using workarounds before you exist?
- Creator test: Are they manually tracking earnings in spreadsheets?
- Brand test: Are they manually searching for creators to partner with?
```

---

## 3. Blitzscaling Decision Framework (Hoffman)

### When to Blitzscale vs. When to Stay Lean
```python
class BlitzscaleDecision:
    """
    Blitzscaling = prioritizing speed over efficiency in the face of uncertainty.
    From Reid Hoffman's Blitzscaling.
    ONLY blitzscale when all conditions are met.
    """

    BLITZSCALE_CONDITIONS = {
        'market_size': {
            'requirement': 'TAM > $10B',
            'the platform': True,  # Digital advertising = $300B+
            'risk_if_wrong': 'Burn cash in a small market'
        },
        'distribution_advantage': {
            'requirement': 'Clear path to rapid distribution',
            'the platform': 'Network effects + creator word-of-mouth',
            'risk_if_wrong': 'High CAC kills unit economics'
        },
        'high_gross_margins': {
            'requirement': '> 60% gross margins',
            'the platform': True,  # Software marketplace = 70%+ margins
            'risk_if_wrong': 'Growth accelerates losses'
        },
        'network_effects': {
            'requirement': 'Product gets better with more users',
            'the platform': True,  # More creators = better matching = more brands
            'risk_if_wrong': 'No defensibility, competitors copy'
        },
        'first_mover_advantage': {
            'requirement': 'Being first creates lasting advantage',
            'the platform': 'First transparent creator marketplace',
            'risk_if_wrong': 'Fast follower wins instead'
        }
    }

    BLITZSCALE_STAGES = {
        'family': {'employees': '1-9', 'focus': 'Find PMF'},
        'tribe': {'employees': '10-99', 'focus': 'Scale what works'},
        'village': {'employees': '100-999', 'focus': 'Build the machine'},
        'city': {'employees': '1000-9999', 'focus': 'Sustain the machine'},
        'nation': {'employees': '10000+', 'focus': 'Defend the empire'}
    }

    # Rule: Don't blitzscale before PMF. That's just blitz-dying.
    PREREQUISITE = 'product_market_fit_validated == True'
```

---

## 4. The Wartime Playbook (Horowitz)

### Hard Decisions Framework
```markdown
## Laying People Off
1. Get your head right — take responsibility, no victim mentality
2. Move fast — once decided, execute within 24 hours
3. Be clear about the reason — "We need to cut costs to survive"
4. Be generous — maximum severance, extended benefits, references
5. Address survivors — "This is done. Here's why. Here's the plan forward."
6. Be visible — don't hid

[imported: body truncated from 14183 chars]
