---
name: data-strategy-architect
description: Data strategy, analytics architecture, and data monetization for the platform. Synthesized from Creating Value with Data Analytics, Lean Analytics, and dat
triggers: [data, strategy, analytics, architecture, data, monetization]
imported_from: SKILL.md
---
# Data Strategy Architect: Data as the platform's Most Defensible Asset

## Core Principle
Data is not a byproduct — it is the **primary product**. Every creator interaction, brand match, content valuation, and marketplace transaction generates data that compounds into the platform's most defensible moat: **an intelligence advantage that no competitor can replicate without years of similar transactions**.

---

## 1. Data Maturity Model for the platform

### The Five Stages of Data Sophistication
```python
class DataMaturityModel:
    """
    Progress through data maturity deliberately.
    From Creating Value with Data Analytics.
    """

    STAGES = {
        'stage_1_reactive': {
            'description': 'Data exists but is not strategically used',
            'characteristics': [
                'Basic event logging',
                'Manual CSV exports for analysis',
                'Decisions based on intuition + anecdotes',
                'No central data warehouse'
            ],
            'platform_status': 'GRADUATING FROM THIS STAGE',
            'key_action': 'Implement basic event tracking + analytics dashboard'
        },
        'stage_2_descriptive': {
            'description': 'We can describe what happened',
            'characteristics': [
                'Central analytics dashboard (Mixpanel/Amplitude)',
                'Automated reports (daily/weekly KPIs)',
                'Cohort analysis and funnel tracking',
                'SQL access for ad-hoc queries'
            ],
            'platform_target': 'ACHIEVE BY END OF SEED STAGE',
            'key_action': 'Build core metrics dashboard + automated reporting'
        },
        'stage_3_diagnostic': {
            'description': 'We can explain WHY things happened',
            'characteristics': [
                'A/B testing infrastructure',
                'Causal analysis capabilities',
                'User behavior segmentation',
                'Attribution modeling for growth channels'
            ],
            'platform_target': 'ACHIEVE BY SERIES A',
            'key_action': 'Implement A/B testing + cohort analysis + attribution'
        },
        'stage_4_predictive': {
            'description': 'We can predict what WILL happen',
            'characteristics': [
                'ML models for churn prediction, content valuation, matching',
                'Forecasting for revenue, growth, capacity',
                'Recommendation engines',
                'Real-time scoring and classification'
            ],
            'platform_target': 'ACHIEVE BY SERIES B',
            'key_action': 'Deploy ML models for content valuation + creator-brand matching'
        },
        'stage_5_prescriptive': {
            'description': 'We can recommend optimal actions automatically',
            'characteristics': [
                'Automated decision-making (pricing, matching, scheduling)',
                'Optimization engines (yield management, portfolio allocation)',
                'Self-improving AI systems',
                'Data products sold to external customers'
            ],
            'platform_target': 'ACHIEVE BY SERIES C',
            'key_action': 'Fully automated creator marketplace with self-optimizing algorithms'
        }
    }
```

---

## 2. Core Metrics Architecture

### The One Metric That Matters (OMTM) by Stage
```python
class MetricsArchitecture:
    """
    From Lean Analytics: measure what matters at each stage.
    The OMTM changes as the company evolves.
    """

    # North Star Metric (permanent)
    NORTH_STAR = {
        'metric': 'Gross Creator Earnings Distributed',
        'why': 'If creators earn more, everything else follows — retention, brand attraction, growth',
        'formula': 'sum(all_creator_earnings) per month',
        'leading_indicators': [
            'Active creator count',
            'Content uploads per creator',
            'Brand campaign budget deployed',
            'Match success rate'
        ]
    }

    # Stage-Specific OMTM
    STAGE_METRICS = {
        'pre_launch': {
            'omtm': 'Waitlist conversion rate',
            'formula': 'signups / landing_page_visitors',
            'target': '> 15%',
            'supporting': ['Email open rate', 'Referral rate', 'Creator interview count']
        },
        'launch': {
            'omtm': 'Activation rate',
            'formula': 'creators_who_upload_content / creators_who_signup',
            'target': '> 50%',
            'supporting': ['Time to first upload', 'Onboarding completion', 'First brand match']
        },
        'growth': {
            'omtm': 'Weekly active creators (WAC)',
            'formula': 'unique_creators_with_activity_in_7_days',
            'target': '10% week-over-week growth',
            'supporting': ['DAU/MAU', 'Content upload frequency', 'Brand retention']
        },
        'monetization': {
            'omtm': 'Net Revenue Retention (NRR)',
            'formula': '(starting_revenue + expansion - contraction - churn) / starting_revenue',
            'target': '> 110%',
            'supporting': ['ARPC', 'Take rate', 'Brand LTV']
        },
        'scale': {
            'omtm': 'Unit economics ratio (LTV/CAC)',
            'formula': 'creator_lifetime_value / creator_acquisition_cost',
            'target': '> 3:1',
            'supporting': ['Payback period', 'Gross margin', 'Contribution margin']
        }
    }

    # Marketplace-Specific Metrics (Two-Sided)
    MARKETPLACE_HEALTH = {
        'supply_metrics': {
            'active_creators': 'Unique creators with content uploaded in last 30d',
            'content_density': 'Content pieces per active creator',
            'creator_quality': 'Average engagement rate across creator portfolio',
            'supply_concentration': 'HHI of creator earnings (lower = healthier)'
        },
        'demand_metrics': {
            'active_brands': 'Unique brands with active campaigns in last 30d',
            'campaign_budget': 'Total brand budget deployed per month',
            'brand_retention': '% of brands who run 2+ campaigns',
            'demand_concentration': 'HHI of brand spending (lower = healthier)'
        },
        'matching_metrics': {
            'liquidity_rate': '% of content that receives at least 1 bid',
            'match_success': '% of matches that result in a completed transaction',
            'time_to_match': 'Average time from content upload to first brand match',
            'match_quality': 'Post-campaign satisfaction score (1-10)'
        },
        'financial_metrics': {
            'gmv': 'Gross Merchandise Value (total transaction value)',
            'take_rate': 'Platform revenue / GMV',
            'creator_earnings': 'Total distributed to creators',
            'net_revenue': 'GMV × take_rate - platform_costs'
        }
    }
```

---

## 3. Data Pipeline Architecture

### From Collection to Intelligence
```python
class DataPipelineDesign:
    """
    Production-grade 

[imported: body truncated from 17106 chars]
