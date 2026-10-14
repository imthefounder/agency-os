---
name: risk-management
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @risk-management
## Overview
Comprehensive risk assessment and mitigation framework for the platform's ad inventory and creator ecosystems.

## Instructions
- Identify risk factors: advertiser budget depletion, creator fraud, brand non-safety, market liquidity.
- Implement automated stress tests for extreme market volatility (engagement spikes).
- Define "Panic Loops" to pause or limit high-frequency activity in case of anomalies.
- Continuously monitor for adverse selection in bidding auctions.

## Examples
```python
# Bidding risk filter
def validate_bid_risk(bid_amount, advertiser_balance, content_safety_score):
    # Rule 1: Bid can't exceed 10% of remaining daily budget
    if bid_amount > (advertiser_balance * 0.1): return False
    # Rule 2: Content safety score must be > 0.8
    if content_safety_score < 0.8: return False
    return True
```
