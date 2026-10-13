---
name: hft-optimization
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @hft-optimization
## Overview
Expertise in sub-10ms High-Frequency Trading (HFT) and ultra-low-latency bidding loops.

## Instructions
- Minimize memory allocations in tight loops (zero-copy networking).
- Use bitwise operations for performance-critical status checks.
- Optimize CPU cache locality by structuring hot-path data together.
- Leverage GPU acceleration (via CUDA or similar) for massive parallel pricing.

## Examples
```python
# Bitwise bidding flags (HFT)
class BidFlags:
    PRICE_SURCHARGE = 0b0001
    FRAUD_DETECTED = 0b0010
    BUDGET_EXCEEDED = 0b0100

def check_bid_status(status):
    # O(1) status check
    if status & BidFlags.FRAUD_DETECTED: return False
    return True
```
