---
name: ad-execution-algorithms
description: Campaign execution, delivery pacing, and portfolio optimization algorithms for a creator advertising marketplace. Adapted from Virtu Financial's execution s
triggers: [campaign, execution, delivery, pacing, portfolio, optimization]
imported_from: SKILL.md
---
# Ad Execution & Campaign Portfolio Optimization

## Core Thesis
In traditional finance, **execution quality** determines whether a great trade idea actually makes money — bad fills, slippage, and poor timing destroy alpha. In a creator advertising marketplace, execution quality determines whether an advertiser's budget translates into real engagement and whether creators receive fair, timely revenue.

**Bad execution = wasted ad spend + underpaid creators + lost platform revenue.**

---

## 1. TWAP / VWAP Campaign Pacing

### Time-Weighted Average Price (TWAP)
Distribute budget evenly across time — prevents front-loading and ensures consistent presence.

```python
class TWAPAdPacer:
    """
    Distribute advertiser budget evenly across campaign duration.
    Prevents the "Monday morning spike" problem where the entire
    budget gets spent in the first hours.
    """

    def __init__(self, total_budget: float, campaign_hours: int, timezone: str = 'UTC'):
        self.total_budget = total_budget
        self.campaign_hours = campaign_hours
        self.hourly_budget = total_budget / campaign_hours
        self.spent = 0.0
        self.hour_spent = {}
        self.timezone = timezone

    def get_hourly_allocation(self, current_hour: int) -> dict:
        """Calculate how much budget to release for this hour."""
        elapsed = current_hour + 1
        expected_spend = self.hourly_budget * elapsed
        actual_spend = self.spent
        deviation = actual_spend - expected_spend

        if deviation > self.hourly_budget * 0.2:
            # Over-pacing: throttle bids
            allocation = self.hourly_budget * 0.5
            action = 'THROTTLE'
        elif deviation < -self.hourly_budget * 0.2:
            # Under-pacing: increase bid aggression
            allocation = self.hourly_budget * 1.5
            action = 'ACCELERATE'
        else:
            allocation = self.hourly_budget
            action = 'STEADY'

        remaining_budget = self.total_budget - self.spent
        remaining_hours = self.campaign_hours - elapsed

        return {
            'hourly_allocation': min(allocation, remaining_budget),
            'action': action,
            'pacing_deviation_pct': round(deviation / max(expected_spend, 1) * 100, 1),
            'budget_remaining': remaining_budget,
            'hours_remaining': remaining_hours,
            'projected_completion': 'ON_TRACK' if abs(deviation) < self.hourly_budget * 0.3 else 'AT_RISK',
        }

    def record_spend(self, hour: int, amount: float):
        self.spent += amount
        self.hour_spent[hour] = self.hour_spent.get(hour, 0) + amount
```

### Volume-Weighted Average Price (VWAP)
Distribute budget proportional to expected engagement volume — spend more during peak hours.

```python
class VWAPAdPacer:
    """
    Distribute budget proportional to EXPECTED engagement volume.
    More budget during peak engagement hours, less during off-peak.
    """

    # Historical engagement volume profile (normalized to sum=1.0)
    DEFAULT_VOLUME_PROFILE = {
        0: 0.015, 1: 0.010, 2: 0.008, 3: 0.007, 4: 0.008, 5: 0.015,
        6: 0.030, 7: 0.045, 8: 0.055, 9: 0.060, 10: 0.065, 11: 0.070,
        12: 0.075, 13: 0.070, 14: 0.060, 15: 0.055, 16: 0.050, 17: 0.055,
        18: 0.065, 19: 0.070, 20: 0.068, 21: 0.055, 22: 0.040, 23: 0.025,
    }

    def __init__(self, total_budget: float, campaign_hours: int,
                 volume_profile: dict = None, content_category: str = None):
        self.total_budget = total_budget
        self.campaign_hours = campaign_hours
        self.volume_profile = volume_profile or self.DEFAULT_VOLUME_PROFILE
        self.spent = 0.0

        # Adjust profile by content category if available
        if content_category:
            self.volume_profile = self._adjust_for_category(content_category)

    def get_hourly_allocation(self, current_hour: int) -> dict:
        """Budget allocation weighted by expected volume."""
        volume_weight = self.volume_profile.get(current_hour % 24, 0.04)

        # Re-normalize for remaining time
        remaining_hours = range(current_hour, current_hour + (self.campaign_hours - current_hour))
        remaining_volume = sum(self.volume_profile.get(h % 24, 0.04) for h in remaining_hours)
        remaining_budget = self.total_budget - self.spent

        allocation = remaining_budget * (volume_weight / max(remaining_volume, 0.01))

        return {
            'hourly_allocation': allocation,
            'volume_weight': volume_weight,
            'expected_engagement_idx': volume_weight / 0.04167,  # vs. uniform distribution
            'budget_remaining': remaining_budget,
        }

    def _adjust_for_category(self, category: str) -> dict:
        """Adjust volume profile based on content category engagement patterns."""
        category_shifts = {
            'fitness': {6: 0.08, 7: 0.07, 17: 0.06, 18: 0.07},    # Morning+evening peaks
            'entertainment': {19: 0.09, 20: 0.10, 21: 0.09},       # Evening heavy
            'education': {9: 0.07, 10: 0.08, 14: 0.07},            # Work hours
            'cooking': {11: 0.08, 17: 0.08, 18: 0.07},             # Meal times
        }
        profile = dict(self.DEFAULT_VOLUME_PROFILE)
        if category in category_shifts:
            for hour, weight in category_shifts[category].items():
                profile[hour] = weight
            total = sum(profile.values())
            profile = {h: w / total for h, w in profile.items()}
        return profile
```

---

## 2. Implementation Shortfall Optimizer

```python
class ImplementationShortfallOptimizer:
    """
    Minimize the gap between INTENDED campaign impact and ACTUAL delivery.

    Implementation Shortfall = (Target engagement) - (Actual engagement delivered)

    Causes:
    - Timing: Ads delivered at wrong time
    - Matching: Ads shown to wrong audience
    - Pricing: Overbid (wasted $) or underbid (lost impressions)
    - Latency: Auction missed due to slow bid response
    """

    def analyze_shortfall(self, campaign):
        """Break down where a campaign lost value."""
        target_impressions = campaign.target_impressions
        actual_impressions = campaign.actual_impressions
        target_engagement = campaign.target_engagement_rate
        actual_engagement = campaign.actual_engagement_rate

        # Decompose shortfall
        delivery_shortfall = 1 - (actual_impressions / max(target_impressions, 1))
        engagement_shortfall = 1 - (actual_engagement / max(target_engagement, 0.001))

        # Attribution
        timing_loss = self._timing_analysis(campaign)
        matching_loss = self._matching_analysis(campaign)
        pricing_loss = self._pricing_analysis(campaign)
        latency_loss = self._latency_analysis(campaign)

        total_loss = timing_loss + matching_loss + pricing_loss + latency_loss

        return {
            'delivery_shortfall_pct': round(delivery_shortfall * 100, 1),
            'engagement_

[imported: body truncated from 26034 chars]
