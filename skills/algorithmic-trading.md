---
name: algorithmic-trading
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @algorithmic-inventory-trading
## Overview
Expertise in high-frequency content inventory execution, predictive liquidity matching, and persona-based advertiser portfolio optimization within the the platform creator marketplace Ecosystem.

## Multi-Dimensional Orchestration (Persona-Budget-Brand)
- **Persona Alignment**: Match inventory attributes (tone, niche, engagement depth) with advertiser persona profiles.
- **Budget Pacing (TWAP/VWAP)**: Use Time/Volume Weighted Average Price models to pace ad spend over high-velocity viral events.
- **Brand Integrity Guard**: Real-time correlation between content sentiment and brand-safety thresholds.

## Instructions
- **Identify Alpha Signals**: Engagement momentum (MACD-style), sentiment velocity, and cross-platform arbitrage opportunities.
- **Dynamic Inventory Allocation**: Automatically rotate advertiser budget from low-yield content to high-momentum viral assets.
- **Predictive Slippage Control**: Monitor auction response times and bid-rejection rates to adjust bidding aggressiveness.
- **Stop-Loss Implementation**: Automatically pause spend on assets where engagement ROI falls below the 66% return threshold.

## Examples
```python
# Content Alpha Signal: Engagement-Weighted Velocity
def calculate_inventory_alpha(engagement_history, persona_match_score):
    """
    Computes a 'Trading Signal' for a content asset.
    Combines momentum with advertiser-specific persona compatibility.
    """
    short_ema = engagement_history.ewm(span=12).mean().iloc[-1]
    long_ema = engagement_history.ewm(span=26).mean().iloc[-1]
    momentum = (short_ema - long_ema) / long_ema
    
    # Scale alpha by persona and brand safety
    alpha = (momentum * 0.7) + (persona_match_score * 0.3)
    return alpha

# Advertiser Budget Pacing (TWAP variant)
def get_pacing_bid(allocated_budget, campaign_duration_sec, current_time_sec):
    """
    Ensures budget isn't exhausted by early viral spikes, 
    maintaining liquid presence for the advertiser.
    """
    expected_spend = (current_time_sec / campaign_duration_sec) * allocated_budget
    return expected_spend
```

## When to Use
- Building real-time bidding loops in `hf_bidding.py` or `adaptive_intelligence_core.py`.
- Designing advertiser dashboards that require persona-to-inventory matching logic.
- Optimizing yield for the the platform pricing engine.
