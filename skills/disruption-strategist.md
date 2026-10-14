---
name: disruption-strategist
description: Innovation and disruption strategy for a creator advertising marketplace. Synthesized from The Innovator's Dilemma (Christensen), The Innovator's DNA (Dyer/
triggers: [innovation, disruption, strategy, content, brokerage]
imported_from: SKILL.md
---
# Disruption Strategist: Competitive Innovation for the creator marketplace

## Core Principle
Disruptive innovations don't compete on the same dimensions as incumbents — they **redefine what matters**. The platform doesn't need to beat TikTok at engagement; it needs to make engagement-only optimization irrelevant by creating a new axis of competition: **creator economic sovereignty**.

---

## 1. The Innovator's Dilemma Applied to the platform

### Disruption Classification
```python
class DisruptionAnalysis:
    """
    Is the platform a sustaining or disruptive innovation?
    From Christensen's The Innovator's Dilemma.
    """

    INNOVATION_TYPES = {
        'sustaining': {
            'definition': 'Improves existing products along the same performance dimensions',
            'example': 'A social media platform with better video quality',
            'incumbent_response': 'Incumbents usually win — they have resources to match',
            'platform_fit': False  # the platform is NOT just a better social platform
        },
        'low_end_disruption': {
            'definition': 'Serves overserved customers with a simpler/cheaper solution',
            'example': 'A platform with fewer features but fairer economics',
            'incumbent_response': 'Incumbents often ignore — margins too low',
            'platform_fit': 'PARTIAL — creators are overserved on features, underserved on economics'
        },
        'new_market_disruption': {
            'definition': 'Creates a new market by serving non-consumers',
            'example': 'Enabling creators who CANT monetize on existing platforms',
            'incumbent_response': 'Incumbents can\'t see the market — it doesn\'t exist yet',
            'platform_fit': 'YES — creator marketplace is a new market category'
        }
    }

    # the platform's Disruption Thesis
    DISRUPTION_MAP = {
        'incumbent_dimension': 'Engagement (time spent, views, followers)',
        'platform_dimension': 'Creator economic value (revenue/content, transparency, ownership)',
        'why_incumbents_ignore': [
            'TikTok/IG profit from opacity — transparency kills their margins',
            'Engagement metrics justify their ad model — changing metrics = admitting failure',
            'Creator rev share is a cost center, not a product feature, for incumbents',
            'Platform switching costs are perceived as high (audience lock-in)'
        ],
        'why_platform_wins': [
            'New axis of competition — not competing on their terms',
            'Serves underserved segment: creators who care about economics > reach',
            'Once creators experience transparent economics, they can\'t go back',
            'Infrastructure play (rails) vs media play (content) = different economics'
        ]
    }
```

### The Disruption Trajectory
```markdown
## Phase 1: Underperformance on Incumbent Metrics (Normal)
- the platform will initially have LESS reach than TikTok/IG
- Smaller audience, fewer brand partnerships, less content variety
- THIS IS EXPECTED — disruptors always underperform on old dimensions

## Phase 2: Overperformance on New Dimensions
- the platform delivers MORE revenue per view for creators
- MORE transparency on how content is valued
- MORE equitable economics for all participants
- Early adopters are creators who VALUE these dimensions

## Phase 3: New Dimensions Become the Standard
- As creator economy matures, economic transparency becomes table stakes
- Incumbents scramble to match, but their architecture prevents true transparency
- the platform's first-mover advantage in transparent infrastructure compounds
- Creator expectations permanently shift: "Why would I use a platform that doesn't show me how my content is valued?"

## Phase 4: Incumbent Response (Too Late)
- When TikTok/IG finally offer transparent economics, the platform already has:
  - Best matching algorithm (trained on years of transparent data)
  - Deepest creator relationships and trust
  - Patent portfolio protecting key innovations
  - Network effects (brands follow creators, creators attract consumers)
```

---

## 2. The Five Discovery Skills (Innovator's DNA)

### Building an Innovation-First Team
```python
class InnovatorDNA:
    """
    The 5 skills that separate innovators from operators.
    From Dyer, Gregersen & Christensen.
    Every the platform team member should cultivate all five.
    """

    DISCOVERY_SKILLS = {
        'associating': {
            'definition': 'Connecting seemingly unrelated ideas',
            'practice': [
                'Weekly cross-industry reading (finance + social + biotech)',
                '"What if" sessions: "What if we applied stock market rules to content?"',
                'Force connections: pick 2 random industries and find patterns',
                'the platform example: Treating content like financial assets (Wall Street + Social Media)'
            ],
            'team_exercise': 'Monthly "random industry deep dive" — whole team studies one unrelated industry'
        },
        'questioning': {
            'definition': 'Asking provocative questions that challenge status quo',
            'practice': [
                'Kill the "Why not?" killer — every idea deserves a hearing',
                'Ask "Why?" 5 times to reach root causes (Toyota method)',
                'Ask "What if the opposite were true?"',
                'the platform question: "What if engagement was bad and economic value was good?"'
            ],
            'team_exercise': 'Weekly "dumb question" session — no idea too crazy to propose'
        },
        'observing': {
            'definition': 'Carefully watching how people behave (not what they say)',
            'practice': [
                'Shadow 5 creators per month — watch their actual workflow',
                'Track where users get confused, frustrated, or delighted',
                'Study "work-arounds" — manual processes that should be automated',
                'the platform observation: Creators manually calculate platform take rates in spreadsheets'
            ],
            'team_exercise': 'Monthly "creator ride-along" — pair with a creator for 2 hours'
        },
        'networking': {
            'definition': 'Talking to diverse people with different perspectives',
            'practice': [
                'Attend conferences outside your industry',
                'Build an advisory network spanning 5+ industries',
                'Seek out critics and skeptics — they see what fans miss',
                'the platform practice: Advisory board spanning ad-tech, fintech, creator economy, civil rights'
            ],
            'team_exercise': 'Monthly "outsider lunch" — one team meal with someone from a different industry'
        },
        'experimenting': {
            'definition': 'Trying new experiences and testing hypotheses',
            'practice': [
                'Build something every week, even if it\'s wrong',
                'A/B test everything — remove opini

[imported: body truncated from 15913 chars]
