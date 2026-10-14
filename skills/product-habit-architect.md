---
name: product-habit-architect
description: Product engagement and habit-formation architecture for the platform. Synthesized from Hooked (Eyal), INSPIRED (Cagan), and acquisition funnel psychology. 
triggers: [product, engagement, habit, formation, architecture]
imported_from: SKILL.md
---
# Product Habit Architect: Ethical Engagement for the creator marketplace

## Core Principle
Products that change behavior **build habits**, and habits are built through repeated cycles of trigger → action → reward → investment. But the platform builds habits around **economic empowerment**, not dopamine addiction. The hook is: "Your content just earned money" — the most natural, ethical trigger on Earth.

---

## 1. The Hook Model Applied to the platform (Eyal)

### The Four-Phase Engagement Cycle
```python
class HookModel:
    """
    Building habit-forming products ethically.
    From Nir Eyal's Hooked framework.
    CRITICAL: the platform's hooks are economic empowerment, not dopamine manipulation.
    """

    # Creator Hook Cycle
    CREATOR_HOOK = {
        'trigger': {
            'external': [
                'Push notification: "Your content earned $12.50 overnight"',
                'Email digest: "Weekly earnings summary + top performing content"',
                'SMS alert: "Brand X matched with your content for $200 campaign"',
            ],
            'internal': {
                'emotion': 'Curiosity + financial ambition',
                'thought': '"I wonder how my content is performing?"',
                'goal': 'Replace external triggers with internal habit',
                'timeline': '3-6 weeks of consistent external triggers → internal habit'
            }
        },
        'action': {
            'description': 'Open app → check earnings dashboard',
            'fogg_model': {
                'motivation': 'HIGH — direct financial benefit',
                'ability': 'HIGH — one-tap to dashboard',
                'trigger': 'Present — push notification or internal curiosity'
            },
            'design_rule': 'Minimize steps between trigger and reward (< 3 taps)',
            'key_screens': ['Earnings Dashboard', 'Content Performance', 'Brand Matches']
        },
        'variable_reward': {
            'tribe': {
                'description': 'Social validation from creator community',
                'examples': [
                    'Creator leaderboards (opt-in, encourages friendly competition)',
                    'Badge system: "Top 10% earner this month"',
                    'Creator spotlight features'
                ]
            },
            'hunt': {
                'description': 'Pursuit of material rewards',
                'examples': [
                    'New brand match notifications (surprise partnerships)',
                    'Revenue spikes from trending content',
                    'Milestone rewards: "Your content crossed $1,000 total earnings!"'
                ]
            },
            'self': {
                'description': 'Mastery, competence, and self-improvement',
                'examples': [
                    'Content score improvements over time',
                    'Analytics insights: "Your audience engagement improved 30%"',
                    'Suggestions: "Creators like you earn 2x with this content type"'
                ]
            }
        },
        'investment': {
            'description': 'User puts something back in, increasing stored value',
            'examples': [
                'Uploading more content (builds portfolio → more revenue potential)',
                'Completing profile (better brand matching → higher earnings)',
                'Setting earnings goals (increased commitment → retention)',
                'Inviting other creators (social investment → community)',
                'Customizing content categories (data → better recommendations)'
            ],
            'stored_value': 'Every investment makes the NEXT trigger more likely and more rewarding'
        }
    }

    # Advertiser Hook Cycle
    ADVERTISER_HOOK = {
        'trigger': {
            'external': 'Campaign performance report (proves ROI)',
            'internal': '"I need to allocate next quarter\'s creator budget"'
        },
        'action': 'Browse marketplace → discover new creators',
        'variable_reward': {
            'hunt': 'Finding the perfect creator match (discovery dopamine)',
            'self': 'Campaign ROI exceeding expectations'
        },
        'investment': 'Building creator relationship portfolio, setting preferences'
    }
```

---

## 2. INSPIRED Product Discovery (Cagan)

### The Four Risks of Product Development
```python
class ProductDiscovery:
    """
    Before building anything, validate all four product risks.
    From Marty Cagan's INSPIRED.
    """

    FOUR_RISKS = {
        'value_risk': {
            'question': 'Will users choose to use/buy this?',
            'validation': [
                'User interviews (10+ creators with the target problem)',
                'Prototype testing (interactive mockup, not slides)',
                'Concierge MVP (manually perform the service before coding)',
                'Demand test (landing page with signup → measure conversion)'
            ],
            'platform_test': 'Will creators switch from their current platform for better economics?'
        },
        'usability_risk': {
            'question': 'Can users figure out how to use it?',
            'validation': [
                'Usability testing with 5 users (finds 85% of issues)',
                'Task completion rate measurement',
                'Time-on-task benchmarking',
                'Think-aloud protocol'
            ],
            'platform_test': 'Can a creator upload content and see earnings in < 5 minutes?'
        },
        'feasibility_risk': {
            'question': 'Can engineering build this with current resources?',
            'validation': [
                'Technical spike (1-2 day proof of concept)',
                'Architecture review with senior engineers',
                'Third-party dependency evaluation',
                'Performance feasibility (can we hit <100ms at scale?)'
            ],
            'platform_test': 'Can we build real-time content valuation that scales to 1M creators?'
        },
        'business_viability_risk': {
            'question': 'Does this work for our business model?',
            'validation': [
                'Unit economics modeling',
                'Legal/compliance review',
                'Revenue impact projection',
                'Stakeholder alignment check'
            ],
            'platform_test': 'Does this feature increase Profit per Creator?'
        }
    }

    # Product Discovery Cadence
    DISCOVERY_RHYTHM = {
        'continuous': 'Weekly user interviews (minimum 2 per week)',
        'weekly': 'Prototype review with cross-functional team',
        'bi_weekly': 'A/B test results review and new experiment design',
        'monthly': 'Product strategy review with leadership',
        'quarterly': 'Comprehensive metrics review + roadmap adjustment'
    }
```

---

## 3. Bridge of Belief Conversion Architecture

### Turning Skeptics into Believers into Advocates
```python

[imported: body truncated from 13996 chars]
