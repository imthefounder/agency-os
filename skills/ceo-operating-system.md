---
name: ceo-operating-system
description: CEO-grade operating system for scaling the platform from MVP to Series A and beyond. Synthesized from Scaling Up (Harnish), Startup CEO (Blumberg), CEO Nex
triggers: [grade, operating, system, scaling, from]
imported_from: SKILL.md
---
# CEO Operating System: Scaling the platform from Founder to Enterprise Leader

## Core Principle
The CEO's job is NOT to do the work — it's to **design and operate the system that does the work**. As Verne Harnish (Scaling Up) identifies: companies stall because of breakdowns in exactly four areas — People, Strategy, Execution, and Cash. Master all four simultaneously or the company dies.

---

## 1. The 4 Decisions Framework (Harnish)

### Decision 1: PEOPLE
```python
class PeopleDecisionFramework:
    """
    Right people in right seats doing right things.
    From Scaling Up + CEO Next Door + Jack Welch.
    """

    HIRING_PRINCIPLES = {
        'topgrading': {
            'description': 'Hire A-players only — B-players hire C-players',
            'method': 'Chronological walk-through interview',
            'key_question': 'What would your previous boss rate you 1-10?',
            'minimum_score': 8,  # Below 8 = no hire
            'welch_rule': 'Top 20% rewarded, bottom 10% managed out annually'
        },
        'core_values_fit': {
            'description': 'Skills can be taught; values cannot',
            'method': 'Behavioral questions mapped to each company value',
            'test': 'Would you enthusiastically rehire this person?'
        },
        'seat_clarity': {
            'description': 'Every role has exactly ONE owner with full accountability',
            'tool': 'Function Accountability Chart (FACe)',
            'rule': 'If two people are accountable, nobody is accountable'
        }
    }

    # the platform Executive Hiring Sequence
    HIRING_ORDER = [
        {'role': 'Co-founder/CTO', 'stage': 'Pre-seed', 'reason': 'Build v1'},
        {'role': 'Head of Product', 'stage': 'Seed', 'reason': 'Own user experience'},
        {'role': 'Head of Growth', 'stage': 'Seed', 'reason': 'Drive creator acquisition'},
        {'role': 'Head of Engineering', 'stage': 'Post-Seed', 'reason': 'Scale technical team'},
        {'role': 'Head of Sales', 'stage': 'Series A', 'reason': 'Enterprise brand deals'},
        {'role': 'Head of Finance', 'stage': 'Series A', 'reason': 'Unit economics + next raise'},
        {'role': 'Head of Legal', 'stage': 'Series A', 'reason': 'IP protection + compliance'},
        {'role': 'VP Marketing', 'stage': 'Series B', 'reason': 'Brand building at scale'},
    ]

    # The "CEO Next Door" 4 Behaviors
    CEO_BEHAVIORS = {
        'decisive': 'Make decisions with speed and conviction, even with incomplete data',
        'reliable': 'Deliver results consistently — no surprises',
        'adaptable': 'Engage for impact, then adapt when conditions change',
        'engaging': 'Lead with resilience and build trust across stakeholders'
    }
```

### Decision 2: STRATEGY
```markdown
## The One-Page Strategic Plan (OPSP)

### Core Values (3-5 non-negotiable)
1. Creator Sovereignty — Creators own their value and data
2. Radical Transparency — Algorithms are explainable, earnings are auditable
3. Ethical Monetization — Revenue models that serve humans, not exploit them
4. Technical Excellence — Build systems that don't break and continuously improve
5. Equitable Economics — 50% creator revenue share as a floor, not a ceiling

### Core Purpose (Why we exist)
"To build the financial infrastructure that gives every creator the power to 
own their value."

### BHAG (Big Hairy Audacious Goal — 10-25 years)
"Become the Visa/Mastercard of the creator economy — the rails through which 
$100B+ in creator revenue flows annually."

### Brand Promises (To each stakeholder)
- Creators: "Your content earns more. Period."
- Advertisers: "Authentic reach, verified engagement, transparent pricing."
- Consumers: "Quality content, rewarding experience, no exploitation."
- Investors: "Infrastructure economics with social media growth rates."

### Profit/X (Key Economic Metric)
"Profit per Creator" — the single metric that drives all strategic decisions.
If Profit/X is growing, the flywheel is working.

### 3-5 Year Targets
1. 1M active creators on the platform
2. $100M in annual creator earnings distributed
3. 10,000 active brand partnerships
4. Positive unit economics at scale
5. 3+ defensible patents granted

### 1-Year Goals (3-5 measurable objectives)
1. Launch marketplace to 10K creators with positive retention
2. Achieve $50K MRR from brand partnerships
3. Close seed round at $X valuation
4. File 2 provisional patents + trademark portfolio
5. Hire 3 key executives

### Quarterly Priorities (Rocks)
- Each quarter: 3-5 company rocks + 3-5 personal rocks per executive
- Owner assigned to each rock with measurable completion criteria
- Reviewed weekly, scored quarterly
```

### Decision 3: EXECUTION
```python
class ExecutionCadence:
    """
    The Meeting Rhythm that drives accountability.
    From Scaling Up + Startup CEO.
    """

    MEETING_RHYTHM = {
        'daily_huddle': {
            'duration': '15 minutes max',
            'participants': 'Entire team (< 15 people)',
            'cadence': 'Every morning, same time',
            'agenda': [
                'What did you accomplish yesterday? (30 sec each)',
                'What are you working on today? (30 sec each)',
                'Where are you stuck? (escalate, don\'t solve)',
            ],
            'rule': 'No problem-solving in huddle — escalate to 1:1'
        },
        'weekly_tactical': {
            'duration': '60-90 minutes',
            'participants': 'Leadership team',
            'cadence': 'Same day/time every week',
            'agenda': [
                'Scorecard review: 5-15 key numbers (5 min)',
                'Rock review: On track / Off track (5 min)',
                'Customer/employee feedback (5 min)',
                'Real-time tactical agenda (remaining time)',
            ],
            'rule': 'Strategic discussions go to monthly meeting'
        },
        'monthly_strategic': {
            'duration': '2-4 hours',
            'participants': 'Leadership team + key stakeholders',
            'cadence': 'First week of each month',
            'agenda': [
                'One strategic topic explored deeply',
                'Learning: What book/framework are we applying?',
                'Decision: One major strategic decision per month',
                'Planning: Preparation for upcoming quarter if needed'
            ]
        },
        'quarterly_planning': {
            'duration': '1-2 days (offsite if possible)',
            'participants': 'Leadership team',
            'cadence': 'Last 2 weeks of each quarter',
            'agenda': [
                'Review prior quarter rocks (scored)',
                'Review annual goals progress',
                'Set next quarter rocks (3-5 company + individual)',
                'Budget review and adjustment',
                'Team health / culture assessment'
            ]
        },
        'annual_planning': {
            'duration': '2-3 days',
            'participants': 'Leadership team + board 

[imported: body truncated from 18530 chars]
