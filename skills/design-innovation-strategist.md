---
name: design-innovation-strategist
description: Design thinking and innovation frameworks for the platform's product development. Synthesized from Innovation by Design (Lockwood/Papke), FIRO-Theory (inte
triggers: [design, thinking, innovation, frameworks, product]
imported_from: SKILL.md
---
# Design Innovation Strategist: Design Thinking at Every Level

## Core Principle
Design is not decoration — it's **problem-solving at every scale**. From the pixel on the screen (First Order) to the organizational culture itself (Fifth Order), design thinking drives innovation. The platform doesn't just design products; it designs an **entire economic system** for creators — which requires mastery of all five orders of design.

---

## 1. Buchanan's Five Orders of Design

### From Symbols to Systems to Culture
```python
class FiveOrdersOfDesign:
    """
    Richard Buchanan's orders of design, extended to Fifth Order
    (organizational design) by Lockwood & Papke.
    Every the platform product decision maps to one or more orders.
    """

    ORDERS = {
        'first_order': {
            'name': 'Symbolic & Visual Communication',
            'scope': 'Graphics, typography, icons, visual language',
            'platform_application': [
                'Brand identity system (logo, colors, typography)',
                'Dashboard data visualizations',
                'Content valuation visual language (how do we show $?)',
                'Notification designs and iconography'
            ],
            'design_question': 'How does this LOOK?',
            'practitioner': 'Visual/Graphic designer'
        },
        'second_order': {
            'name': 'Material Objects & Artifacts',
            'scope': 'Physical and digital products as objects',
            'platform_application': [
                'Mobile app as artifact (how does it feel in hand?)',
                'Dashboard as workspace (is it a tool or a toy?)',
                'API as developer product (is it intuitive?)',
                'Creator tools as professional instruments'
            ],
            'design_question': 'How does this WORK?',
            'practitioner': 'Product/Industrial designer'
        },
        'third_order': {
            'name': 'Activities & Organized Services',
            'scope': 'Processes, interactions, service experiences',
            'platform_application': [
                'Creator onboarding journey (signup → first earnings)',
                'Brand campaign creation flow',
                'Content upload and valuation process',
                'Dispute resolution process',
                'Creator support experience'
            ],
            'design_question': 'How does this FLOW?',
            'practitioner': 'Service/UX designer'
        },
        'fourth_order': {
            'name': 'Complex Systems & Environments',
            'scope': 'Ecosystems, platforms, multi-stakeholder systems',
            'platform_application': [
                'The entire marketplace as an ecosystem (creators + brands + consumers)',
                'Economic incentive design (how do we align all parties?)',
                'Platform governance (rules, moderation, dispute resolution)',
                'Data flow architecture (how does intelligence move through the system?)'
            ],
            'design_question': 'How does this CONNECT?',
            'practitioner': 'Systems designer / Architect'
        },
        'fifth_order': {
            'name': 'Organizational Culture & Transformation',
            'scope': 'Culture, values, organizational DNA',
            'platform_application': [
                'Company culture design (see ceo-operating-system skill)',
                'Creator community culture (norms, values, behaviors)',
                'Brand partner relationship culture',
                'Innovation culture within the team',
                'How the organization makes decisions under uncertainty'
            ],
            'design_question': 'How does this BECOME?',
            'practitioner': 'CEO / Culture architect'
        }
    }

    # Every feature should be evaluated across all five orders
    def evaluate_feature(self, feature_name: str) -> dict:
        return {
            'visual': f'How will {feature_name} look and communicate visually?',
            'product': f'How will {feature_name} function as an artifact people use?',
            'service': f'How will {feature_name} integrate into the user\'s workflow?',
            'system': f'How will {feature_name} affect the broader marketplace ecosystem?',
            'culture': f'How will {feature_name} shape creator culture and expectations?'
        }
```

---

## 2. Empathy Mapping & User Research

### Understanding Stakeholders Deeply
```markdown
## Empathy Map Template (Apply to each persona)

### CREATOR EMPATHY MAP
| Quadrant | Content |
|----------|---------|
| **THINKS** | "Am I building a real career or wasting time?" / "Am I getting paid fairly?" / "Can I trust this platform?" |
| **FEELS** | Anxious about income stability / Excited about creative work / Frustrated by platform opacity / Hopeful about audience growth |
| **SAYS** | "I need more brand deals" / "I don't understand the algorithm" / "When do I get paid?" / "How can I grow?" |
| **DOES** | Posts content daily / Checks analytics obsessively / Compares platforms / Networks with other creators |
| **PAINS** | Unpredictable income / Opaque algorithms / Low revenue share / No negotiating power with brands |
| **GAINS** | Financial independence / Creative freedom / Building an audience / Professional credibility |

### ADVERTISER EMPATHY MAP
| Quadrant | Content |
|----------|---------|
| **THINKS** | "Is influencer marketing actually effective?" / "How do I measure ROI?" / "Am I reaching the right audience?" |
| **FEELS** | Skeptical about engagement authenticity / Pressured to justify spend / Excited about authentic reach |
| **SAYS** | "Show me the data" / "What's the ROI?" / "Is this brand-safe?" / "How does pricing work?" |
| **DOES** | Compares platforms / Runs small test campaigns / Asks for case studies / Negotiates aggressively |
| **PAINS** | Fake engagement / Unclear pricing / Brand safety risks / Manual discovery process |
| **GAINS** | Verified engagement / Clear ROI / Authentic brand alignment / Efficient discovery |
```

---

## 3. Jobs-to-Be-Done Canvas

### From Observation to Innovation
```python
class JTBDCanvas:
    """
    Structured JTBD analysis for feature development.
    Combines Christensen's JTBD with design thinking methods.
    """

    CANVAS_TEMPLATE = {
        'job_statement': {
            'format': 'When [situation], I want to [motivation], so I can [outcome]',
            'example': 'When I upload content, I want to see its market value instantly, so I can optimize my content strategy for maximum earnings'
        },
        'job_map': {
            'define': 'What are they trying to achieve?',
            'locate': 'What inputs and information do they need?',
            'prepare': 'How do they set up to do the job?',
            'confirm': 'How do they verify readiness?',
            'execute': 'What do they actually do?',
            'monitor': 'How do they track progress?',
            'modify': 'What cha

[imported: body truncated from 16703 chars]
