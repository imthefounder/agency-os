---
name: quant-finance
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @quant-finance
## Overview
Quantitative modeling for content-as-asset valuation, correlation analysis, and risk-return optimization.

## Instructions
- Compute Sharpe Ratios for creator portfolios (engagement-volatility vs base-return).
- Factor Analysis: identify content metadata factors driving outsized returns (Alpha).
- Monte Carlo simulations for campaign ROI projections.
- Apply Black-Litterman models to incorporate user-views in inventory allocation.

## Examples
```python
# Content Sharpe Ratio
def sharpe_ratio(returns, risk_free=0.0):
    excess_returns = returns - risk_free
    return excess_returns.mean() / excess_returns.std()
```
