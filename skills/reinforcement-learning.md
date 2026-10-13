---
name: reinforcement-learning
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @reinforcement-learning
## Overview
Continuous self-improving agents for bidding, pricing, and content recommendation.

## Instructions
- Use Deep Q-Learning (DQN) for optimal bidding path discovery.
- Design reward functions: total platform revenue, advertiser ROI, creator earnings.
- Implement experience replay buffers to learn from past market cycles.
- Scale training for real-time environments using Proximal Policy Optimization (PPO).

## Examples
```python
# PPO Reward function for bidding
def reward_function(win_status, engagement_realized, cost_paid):
    if not win_status: return -0.1
    # Maximize (Eng / Cost) ROI
    return (engagement_realized / cost_paid) * 10
```
