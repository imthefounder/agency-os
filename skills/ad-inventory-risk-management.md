---
name: ad-inventory-risk-management
description: Risk management frameworks for the platform's ad inventory, adapted from Two Sigma, Bridgewater, and Goldman Sachs compliance methodologies. Covers creator
triggers: [risk, management, frameworks, inventory, adapted]
imported_from: SKILL.md
---
# Ad Inventory Risk Management & Platform Governance

## Core Principle
In the creator marketplace, **risk is bi-directional**: creators risk losing revenue, advertisers risk wasting budget, and the platform risks reputational damage. This skill provides the quantitative frameworks to manage all three simultaneously.

---

## 1. Creator Revenue Protection System

### Revenue Volatility Management
```python
class CreatorRevenueProtector:
    """
    Protect creators from catastrophic revenue drops.
    Adapted from portfolio drawdown management at Two Sigma.
    """

    async def monitor_creator(self, creator_id: str):
        # Rolling revenue metrics
        revenue_7d = await self.get_rolling_revenue(creator_id, days=7)
        revenue_30d = await self.get_rolling_revenue(creator_id, days=30)
        revenue_90d = await self.get_rolling_revenue(creator_id, days=90)

        # Calculate drawdown from peak
        peak_7d = max(revenue_7d)
        current = revenue_7d[-1]
        drawdown = (peak_7d - current) / peak_7d if peak_7d > 0 else 0

        # Revenue-at-Risk (VaR analog)
        daily_revenues = await self.get_daily_revenues(creator_id, days=90)
        var_95 = self.calculate_var(daily_revenues, confidence=0.95)
        var_99 = self.calculate_var(daily_revenues, confidence=0.99)

        return {
            'creator_id': creator_id,
            'current_daily_revenue': current,
            'drawdown_from_7d_peak': round(drawdown * 100, 1),
            'value_at_risk_95': var_95,   # "95% chance you'll earn at least this much tomorrow"
            'value_at_risk_99': var_99,
            'revenue_trend': 'up' if revenue_7d[-1] > revenue_30d[-1] else 'down',
            'stability_score': 1.0 - (self.std(daily_revenues) / self.mean(daily_revenues)),
            'actions': self._determine_actions(drawdown, current, var_95)
        }

    def _determine_actions(self, drawdown, current, var_95):
        actions = []
        if drawdown > 0.40:
            actions.append({
                'type': 'distribution_boost',
                'reason': 'Revenue drawdown exceeds 40%',
                'effect': 'Increase content distribution priority by 25% for 48 hours'
            })
        if current < var_95 * 0.5:
            actions.append({
                'type': 'floor_protection',
                'reason': 'Revenue below VaR floor',
                'effect': 'Enforce minimum floor price on all ad slots'
            })
        return actions

    @staticmethod
    def calculate_var(returns, confidence=0.95):
        """Value at Risk: minimum expected revenue at confidence level."""
        import numpy as np
        sorted_returns = sorted(returns)
        index = int((1 - confidence) * len(sorted_returns))
        return sorted_returns[max(index, 0)]
```

### Revenue Concentration Risk
```python
class ConcentrationRiskMonitor:
    """Prevent over-dependence on any single advertiser."""

    LIMITS = {
        'single_advertiser_max': 0.30,    # No advertiser > 30% of creator revenue
        'top_3_advertisers_max': 0.60,     # Top 3 not > 60%
        'single_category_max': 0.50,       # No ad category > 50%
    }

    async def check_concentration(self, creator_id: str):
        revenue_by_advertiser = await self.get_revenue_breakdown(creator_id)
        total = sum(revenue_by_advertiser.values())

        if total == 0:
            return ConcentrationReport(healthy=True, warnings=[])

        warnings = []
        sorted_advertisers = sorted(revenue_by_advertiser.items(), key=lambda x: x[1], reverse=True)

        # Single advertiser check
        top_share = sorted_advertisers[0][1] / total
        if top_share > self.LIMITS['single_advertiser_max']:
            warnings.append({
                'type': 'single_advertiser_concentration',
                'advertiser': sorted_advertisers[0][0],
                'share': round(top_share * 100, 1),
                'limit': self.LIMITS['single_advertiser_max'] * 100,
                'action': 'Diversify by surfacing to additional advertiser campaigns'
            })

        # Top 3 check
        if len(sorted_advertisers) >= 3:
            top_3_share = sum(a[1] for a in sorted_advertisers[:3]) / total
            if top_3_share > self.LIMITS['top_3_advertisers_max']:
                warnings.append({
                    'type': 'top_3_concentration',
                    'share': round(top_3_share * 100, 1),
                    'action': 'Increase bid solicitation to broader advertiser pool'
                })

        return ConcentrationReport(healthy=len(warnings) == 0, warnings=warnings)
```

---

## 2. Advertiser Budget Risk Management

### Budget Guardrails
```python
class AdvertiserBudgetGuard:
    """Prevent advertisers from accidentally overspending or wasting budget."""

    async def pre_bid_check(self, bid):
        campaign = await self.get_campaign(bid.campaign_id)

        # Daily budget cap
        today_spend = await self.get_today_spend(campaign.id)
        if today_spend + bid.amount > campaign.daily_budget:
            return BidRejection(
                reason='daily_budget_exceeded',
                remaining=campaign.daily_budget - today_spend
            )

        # Lifetime budget cap
        total_spend = await self.get_total_spend(campaign.id)
        if total_spend + bid.amount > campaign.total_budget:
            return BidRejection(
                reason='lifetime_budget_exceeded',
                remaining=campaign.total_budget - total_spend
            )

        # Anomaly detection: sudden 5x spend increase
        avg_hourly_spend = await self.get_avg_hourly_spend(campaign.id)
        current_hourly_spend = await self.get_current_hour_spend(campaign.id)
        if current_hourly_spend > avg_hourly_spend * 5:
            return BidRejection(
                reason='spend_velocity_anomaly',
                message='Hourly spend 5x above average — possible misconfiguration'
            )

        return BidApproval()

    async def roi_monitoring(self, campaign_id: str):
        """Real-time ROI tracking with automatic alerts."""
        campaign = await self.get_campaign(campaign_id)
        metrics = await self.get_campaign_metrics(campaign_id)

        roi = (metrics.attributed_revenue - metrics.total_spend) / metrics.total_spend
        cpa = metrics.total_spend / max(metrics.conversions, 1)

        if roi < campaign.min_acceptable_roi:
            await self.alert_advertiser(campaign_id, {
                'type': 'roi_below_target',
                'current_roi': round(roi * 100, 1),
                'target_roi': campaign.min_acceptable_roi * 100,
                'recommendation': 'Consider pausing low-performing creators'
            })

        if cpa > campaign.max_acceptable_cpa * 1.5:
            await self.auto_pause_campaign(campaign_id, reason='CPA 50% above target')
```

---

## 3. Brand Safety Risk Framework

### Multi-Layer Safety System
```python
class BrandSafety

[imported: body truncated from 17984 chars]
