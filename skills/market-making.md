---
name: market-making
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @market-making
## Overview
Expertise in calculating spreads and managing inventory risk in the the platform Content Bidding Marketplace.

## Instructions
- Compute bid-ask spreads based on engagement liquidity scores.
- Balance buy/sell volume to maintain market stability.
- Detect adverse selection (toxic flow) in real-time auctions.
- Hedge inventory risk using cross-platform performance correlations.

## Examples
```python
# Spread calculation for content inventory
def calculate_spread(liquidity_score):
    base_spread = 0.05 # 5% base
    # High liquidity reduces spread (e.g., viral videos)
    return max(0.01, base_spread - (liquidity_score * 0.04))
```
