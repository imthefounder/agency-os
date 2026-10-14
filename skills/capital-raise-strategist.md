---
name: capital-raise-strategist
description: Elite fundraising intelligence for a creator advertising marketplace. Synthesized from 7 fundraising books: Angel Capital, McKaskill (VC Finance), Pre-seed 
triggers: [elite, fundraising, intelligence, content, brokerage]
imported_from: SKILL.md
---
# Capital Raise Strategist: Fundraising Intelligence for the platform

## Core Principle
Fundraising is not about asking for money — it's about **selling a vision of inevitable success** and providing evidence that reduces perceived risk to a level where the expected return overwhelms the fear of loss. Investors buy futures, not pasts.

---

## 1. The Fundraising Decision Matrix

### Which Capital Source, When?
```python
class FundingStageSelector:
    """
    Match the platform's current stage to optimal capital source.
    Adapted from Sherman (Raising Capital) + McKaskill (VC Finance).
    """

    STAGE_MAP = {
        'pre_seed': {
            'revenue': '$0 - $10K MRR',
            'team_size': '1-3 founders',
            'best_sources': [
                'Wefunder (Reg CF equity crowdfunding)',
                'Friends & family round',
                'Founder bootstrapping',
                'Startup grants (SBIR, Halcyon, etc.)',
                'Revenue from early customers (customer-funded)'
            ],
            'typical_raise': '$50K - $500K',
            'valuation_method': 'Pre-money negotiation or uncapped SAFE',
            'instrument': 'SAFE (post-money) or convertible note',
            'key_proof_points': [
                'Working prototype/MVP',
                'Evidence of problem-solution fit',
                'Founder domain expertise',
                'Initial user interest / waitlist'
            ]
        },
        'seed': {
            'revenue': '$10K - $100K MRR',
            'team_size': '3-10',
            'best_sources': [
                'Angel investors (individual)',
                'Angel syndicates (AngelList, etc.)',
                'Micro VCs ($10-50M fund size)',
                'Wefunder (larger Reg CF or Reg A+)',
                'Strategic angels (creator economy operators)'
            ],
            'typical_raise': '$500K - $3M',
            'valuation_method': 'Comparable analysis + traction multiple',
            'instrument': 'Priced round (preferred stock) or SAFE',
            'key_proof_points': [
                'Product-market fit signals',
                'Revenue growth trajectory',
                'Retention metrics (DAU/MAU, cohort curves)',
                'Unit economics trending positive'
            ]
        },
        'series_a': {
            'revenue': '$100K+ MRR',
            'team_size': '10-30',
            'best_sources': [
                'Institutional VCs',
                'Strategic investors (media companies, ad-tech)',
                'Growth equity firms'
            ],
            'typical_raise': '$3M - $15M',
            'valuation_method': 'Revenue multiple + growth rate premium',
            'instrument': 'Series A preferred stock',
            'key_proof_points': [
                'Proven product-market fit',
                'Scalable unit economics',
                'Clear path to $100M+ revenue',
                'Defensible moat (IP, network effects, data)'
            ]
        }
    }
```

---

## 2. Pitch Deck Architecture (12 Magic Slides)

### The Optimal Slide Sequence
```markdown
## Slide 1: THE HOOK (5 seconds to capture attention)
- One sentence that reframes the problem in a way investors haven't heard
- the platform: "Social media is a $300B industry where creators — the supply side 
  — capture less than 20% of the value they generate."
- Rule: If an investor doesn't lean forward after Slide 1, the deck fails.

## Slide 2: THE PROBLEM (Make them feel the pain)
- Describe the problem from the CUSTOMER's perspective, not yours
- Use specific numbers: "$50B in creator ad revenue is lost annually to opaque 
  algorithms and exploitative take rates"
- Show 3 specific pain points:
  1. Creators can't see how their content is valued
  2. Advertisers can't verify engagement authenticity
  3. Platforms extract 60-85% of value generated

## Slide 3: THE SOLUTION (Your unique approach)
- NOT a feature list — it's a paradigm shift
- "the platform treats content like financial assets and creators like asset managers. 
  We built the infrastructure to route, price, and monetize content in real-time 
  with full transparency."
- One visual that captures the architecture

## Slide 4: THE PRODUCT (Show, don't tell)
- Screenshots, demo video, or live walkthrough
- Focus on the "aha moment" — the first time a creator sees their earnings dashboard
- Show the marketplace matching flow
- Keep to 3 key screens max

## Slide 5: THE MARKET (TAM/SAM/SOM with credibility)
- TAM: $300B global digital advertising market
- SAM: $50B creator economy + brand-creator marketplace
- SOM: $500M addressable in Year 1 (specific geography + vertical)
- Bottom-up validation: "If we capture 10,000 creators at $50/month avg earnings, 
  that's $6M ARR with our 50% take rate"
- Cite sources (eMarketer, CB Insights, etc.)

## Slide 6: THE TRACTION (Proof of momentum)
- Metrics that matter: users, revenue, growth rate, retention
- North Star Metric for the platform: "Creator Revenue Generated" (not DAU)
- Show the trajectory, even if numbers are small
- Include Wefunder campaign performance if applicable
- Waitlist numbers, letters of intent from creators/brands

## Slide 7: THE BUSINESS MODEL (How you make money)
- Revenue streams clearly mapped:
  1. Platform fee on ad transactions (marketplace take rate)
  2. Premium creator tools (SaaS subscription)
  3. Brand analytics and matching (enterprise SaaS)
  4. Data licensing (anonymized engagement intelligence)
- Unit economics: CAC, LTV, LTV/CAC ratio, payback period
- Path to profitability with key assumptions

## Slide 8: THE COMPETITIVE LANDSCAPE (Why you win)
- 2x2 matrix positioning the platform vs. competitors
- Axes: "Creator Revenue Share" vs. "Algorithmic Transparency"
- Competitors: TikTok, YouTube, Instagram, Patreon, Koji, Stan
- the platform occupies the high-share + high-transparency quadrant (ALONE)
- "We don't compete with TikTok for attention — we compete for value capture"

## Slide 9: THE TEAM (Why THIS team wins)
- Founder backgrounds with relevant expertise highlighted
- Advisory board with domain credibility
- Key hires planned (show you know what you need)
- "Unfair advantage": what the team knows or has that others don't

## Slide 10: THE MOAT (Why competitors can't copy you)
- IP portfolio: patents, trade secrets, trademarks
- Network effects: more creators → more brands → more data → better matching
- Data moat: 640+ data points per creator, growing daily
- Switching costs: creator earnings history, audience relationships, brand partnerships

## Slide 11: THE ASK (Specific and justified)
- Exact amount raising and instrument (SAFE, priced round, Wefunder)
- Use of funds broken into 3-4 categories with percentages
- Key milestones the capital will achieve
- "This $500K gets us to 10K creators, $50K MRR, and Series Seed readiness"

## Slide 12: THE VISION (Leave them dreaming)
- 5-year vision that's ambitious but plausible
- "By 2030, every creator monetizes through Mi

[imported: body truncated from 20646 chars]
