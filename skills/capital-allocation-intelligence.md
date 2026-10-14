---
name: capital-allocation-intelligence
description: Investment analysis and capital allocation frameworks for the platform. Synthesized from The Intelligent Investor (Graham), Berkshire Hathaway Letters (Buf
triggers: [investment, analysis, capital, allocation, frameworks]
imported_from: SKILL.md
---
# Capital Allocation Intelligence: Investment-Grade Financial Thinking for Founders

## Core Principle
Every dollar a startup spends is an **investment decision**. Founders who think like value investors — demanding margin of safety, understanding competitive moats, and allocating capital to highest-return opportunities — build companies that survive downturns and compound value relentlessly.

---

## 1. Margin of Safety Framework (Graham)

### The Investor's Mindset Applied to Startup Decisions
```python
class MarginOfSafety:
    """
    Never pay full price. Always leave room for error.
    From Benjamin Graham's The Intelligent Investor.
    Applied to startup capital allocation decisions.
    """

    PRINCIPLE = '''
    The margin of safety is the difference between intrinsic value and price paid.
    In startup terms: the gap between what you THINK will happen and what you 
    PLAN for. Always plan for worse than your projections.
    '''

    APPLICATIONS = {
        'fundraising': {
            'rule': 'Raise 20-30% more than you think you need',
            'reason': 'Everything takes longer and costs more than projected',
            'example': 'If your model says you need $1.5M for 18 months, raise $2M',
            'margin': '30% buffer on runway calculations'
        },
        'hiring': {
            'rule': 'Only hire when the pain of NOT having the role exceeds the cost',
            'reason': 'Premature hiring is the #1 startup capital destroyer',
            'test': 'If this role disappeared tomorrow, would we materially suffer?',
            'margin': 'Wait until you can afford the hire AND the hire failing'
        },
        'feature_investment': {
            'rule': 'Build only features with proven demand (evidence, not opinions)',
            'reason': 'Every feature costs 3x more to maintain than to build',
            'test': 'Would 5+ paying customers use this? (not "might use" — "will pay for")',
            'margin': '50% buffer on development time estimates'
        },
        'partnership_deals': {
            'rule': 'Structure deals where you win even if the partner underperforms',
            'reason': 'Most partnerships deliver 50% of promised value',
            'test': 'If this partner delivers HALF what they promise, is the deal still good?',
            'margin': 'Plan for 50% of projected partnership revenue'
        },
        'marketing_spend': {
            'rule': 'Start with the cheapest experiment that validates the channel',
            'reason': 'Most marketing channels have diminishing returns at scale',
            'test': '$100 test before $1,000 spend, $1,000 before $10,000',
            'margin': 'Never invest more than 1 month of CAC before proving LTV > 3x CAC'
        }
    }
```

---

## 2. Economic Moat Analysis (Buffett)

### Identifying and Building Defensible Competitive Advantages
```python
class MoatAnalysis:
    """
    "In business, I look for economic castles protected by unbreachable moats."
    — Warren Buffett
    
    From Berkshire Hathaway Letters, applied to the platform.
    """

    MOAT_TYPES = {
        'network_effects': {
            'definition': 'Product gets better as more people use it',
            'strength': 'STRONGEST — extremely hard to replicate',
            'platform_assessment': {
                'score': 9,  # out of 10
                'evidence': [
                    'More creators → better brand matching → more brands → more creators',
                    'More data → better AI valuation → higher creator earnings → more creators',
                    'More content → more consumer choice → more consumers → more brands',
                ],
                'vulnerability': 'Cold start problem (need critical mass on both sides)',
                'defense': 'Subsidize early supply (creators) with guaranteed minimum earnings'
            }
        },
        'switching_costs': {
            'definition': 'It\'s painful for customers to switch to a competitor',
            'strength': 'STRONG — creates retention',
            'platform_assessment': {
                'score': 7,
                'evidence': [
                    'Creator reputation and earnings history stored on platform',
                    'Brand relationship portfolios would be lost',
                    'Content analytics and performance data (non-portable)',
                ],
                'vulnerability': 'If we become villains, creators WILL leave despite costs',
                'defense': 'Build switching costs through VALUE, not lock-in (portable data API)'
            }
        },
        'cost_advantages': {
            'definition': 'Can deliver same product cheaper than competitors',
            'strength': 'MODERATE — can be copied with scale',
            'platform_assessment': {
                'score': 6,
                'evidence': [
                    'AI-driven matching reduces manual sales cost',
                    'Transparent pricing eliminates negotiation overhead',
                    'Automated content valuation replaces manual appraisal',
                ],
                'defense': 'Continuously invest in automation and AI to widen cost advantage'
            }
        },
        'intangible_assets': {
            'definition': 'Brand, patents, regulatory licenses',
            'strength': 'MODERATE — takes time to build',
            'platform_assessment': {
                'score': 8,
                'evidence': [
                    'Patent portfolio on content valuation algorithms',
                    'Trademark on "creator marketplace"',
                    '"The fair platform" brand reputation with creators',
                    'Trade secrets in matching algorithms and pricing models'
                ],
                'defense': 'Continue IP filing cadence (see ip-legal-strategist skill)'
            }
        },
        'efficient_scale': {
            'definition': 'Market only supports limited competitors profitably',
            'strength': 'MODERATE — depends on market structure',
            'platform_assessment': {
                'score': 5,
                'evidence': [
                    'Creator economy may support 2-3 major platforms',
                    'First mover in "transparent creator marketplace" category',
                ],
                'defense': 'Move fast to establish category leadership'
            }
        }
    }

    # the platform Overall Moat Score
    MOAT_SCORECARD = {
        'composite_score': 7.0,  # out of 10
        'strongest_moat': 'Network effects + Intangible assets (patents + brand)',
        'biggest_vulnerability': 'Cold start + competitor with larger user base entering space',
        'strategic_priority': 'Build network effects as FAST as possible while filing IP'
    }
```

---

## 3. Cost Structure Optimization (Bogle's Principles)

### Minimizing Costs to Maximize Creator Value
```python
class CostMinimization:
    """
    "In investi

[imported: body truncated from 15093 chars]
