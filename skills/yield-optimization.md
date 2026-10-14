---
name: yield-optimization
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @yield-optimization
## Overview
Maximum revenue generation per impression for the the platform creator marketplace Marketplace.

## Instructions
- Implement dynamic pricing surcharges based on "Scarcity Multipliers."
- Optimize advertiser-creator matching using multimodal AI scores.
- Balance inventory fill-rates with premium floor-pricing.
- Use multi-armed bandit (MAB) algorithms for continuous pricing experimentation.

## Examples
```python
# Multi-armed bandit (Epsilon-greedy) pricing
def explore_vs_exploit(epsilon=0.1):
    if np.random.random() < epsilon:
        # Explore: try random price tier
        return get_random_tier()
    # Exploit: return top-performing tier
    return get_best_tier()
```
