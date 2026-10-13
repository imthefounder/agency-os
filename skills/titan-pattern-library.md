---
name: titan-pattern-library
triggers: [strategic, patterns, from, history, most, successful]
imported_from: SKILL.md
---
# Titan Pattern Library: Billion-Dollar Patterns for the Content Brokerage

## Core Principle

---

## 1. The Day 1 Philosophy (Bezos / Amazon)

### Perpetual Startup Mindset at Any Scale
```python
class DayOnePhilosophy:
    """
    "Day 2 is stasis. Followed by irrelevance. Followed by excruciating, 
    painful decline. Followed by death. And that is why it is always Day 1."
    — Jeff Bezos, 2016 Letter to Shareholders
    """

    ANTI_DAY_2_PROTOCOLS = {
        'customer_obsession': {
            'principle': 'Start with the customer and work backwards',
            'day_1': 'Every decision begins with "How does this help creators earn more?"',
            'day_2_warning': 'Decisions start with "What does our org chart say?"',
                'CEO reads 10 creator feedback messages per day — personally',
                'Every feature spec starts with a creator story, not a tech spec',
                'NPS measured weekly, not quarterly',
                'Creator advisory council meets monthly'
            ]
        },
        'resist_proxies': {
            'principle': 'Don\'t let process become a proxy for results',
            'day_1': 'We use processes to serve outcomes',
            'day_2_warning': 'We serve processes even when outcomes suffer',
                'Any process can be questioned by anyone at any time',
                'Quarterly "process audit" — kill anything that doesn\'t serve the mission',
                '"The process is wrong" is always an acceptable answer'
            ]
        },
        'high_velocity_decisions': {
            'principle': 'Make decisions quickly with 70% of information',
            'types': {
                'type_1': 'Irreversible, consequential → Deliberate, careful (rare)',
                'type_2': 'Reversible, low-risk → Decide fast, course-correct (most decisions)'
            },
                'Classify every decision as Type 1 or Type 2',
                'Type 2 decisions made same day — no meetings needed',
                'Type 1 decisions use Paul-Elder framework, max 1 week'
            ]
        },
        'disagree_and_commit': {
            'principle': 'Once a decision is made, everyone commits fully — even dissenters',
            'day_1': 'Express disagreement before decision; execute wholeheartedly after',
            'day_2_warning': 'Silent agreement followed by passive resistance',
        }
    }
```

---

## 2. Flywheel Economics (Collins + Bezos)

### Designing Self-Reinforcing Growth Loops
```python
class FlywheelDesign:
    """
    "The flywheel effect: each turn builds upon the previous turns, 
    compounding momentum until breakthrough."
    — Jim Collins, Good to Great / Turning the Flywheel
    """

    PRIMARY_FLYWHEEL = [
        {
            'step': 1,
            'action': 'More creators join (attracted by fair economics)',
            'enables': 'Larger, more diverse content inventory'
        },
        {
            'step': 2,
            'action': 'Larger content inventory',
            'enables': 'Better matching for brands (higher match quality)'
        },
        {
            'step': 3,
            'action': 'Better matching for brands',
            'enables': 'More brands spend more money on the platform'
        },
        {
            'step': 4,
            'action': 'More brand spending',
            'enables': 'Higher creator earnings'
        },
        {
            'step': 5,
            'action': 'Higher creator earnings',
            'enables': 'More creators join (word-of-mouth + evidence of earnings)'
        },
        # → LOOP BACK TO STEP 1 (Self-reinforcing)
    ]

    DATA_FLYWHEEL = [
        {'step': 1, 'action': 'More transactions', 'enables': 'More matching data'},
        {'step': 2, 'action': 'More matching data', 'enables': 'Better AI models'},
        {'step': 3, 'action': 'Better AI models', 'enables': 'Higher match quality'},
        {'step': 4, 'action': 'Higher match quality', 'enables': 'More transactions'},
    ]

    FLYWHEEL_PRINCIPLES = {
        'consistency': 'Push the flywheel in ONE direction. Never reverse.',
        'patience': 'Early rotations feel like pushing a boulder. Later rotations feel like gravity.',
        'compounding': 'Each rotation is faster than the last. The gap with competitors WIDENS over time.',
        'doom_loop': '''
            THE DOOM LOOP (anti-pattern):
            Constant direction changes, new strategies every quarter,
            restructuring without completing previous initiatives.
            "Companies that fall into the Doom Loop never build momentum."
            — Jim Collins
        '''
    }

    # The Walmart Flywheel (Sam Walton) — Useful Analog
    WALTON_FLYWHEEL = '''
    Lower prices → More customers → More volume → 
    Lower costs per unit → Lower prices → ...
    
    Better economics for creators → More creators → More content → 
    Better matching → More brands → Better economics for creators → ...
    '''
```

---

## 3. The Hedgehog Concept (Collins)

### Finding the Intersection of Three Circles
```python
class HedgehogConcept:
    """
    "The fox knows many things, but the hedgehog knows one big thing."
    From Good to Great: Find the intersection of three circles.
    Companies that find this intersection become great.
    """

    THREE_CIRCLES = {
        'what_are_we_best_at': {
            'answer': 'Transparent, AI-powered content-to-revenue conversion',
            'evidence': [
                'No existing platform combines transparent economics with AI matching',
                'Technical capability to value content like financial instruments',
                'First-mover in "Content Brokerage" category'
            ],
            'what_we_are_NOT_best_at': [
                'Viral content distribution (TikTok wins)',
                'Long-form video hosting (YouTube wins)',
                'Social networking (Instagram wins)',
                'Short-form messaging (Twitter/X wins)'
            ]
        },
        'what_are_we_passionate_about': {
            'answer': 'Creator economic sovereignty and algorithmic transparency',
            'evidence': [
                'Founder

[imported: body truncated from 17276 chars]
