---
name: content-market-making
description: Ad inventory market-making theory — spread, floors, risk and pacing — as applied to any two-sided auction marketplace.
triggers: [inventory, market, making, algorithms, adapted, from]
imported_from: SKILL.md
---
# Content Market Making & Ad Execution Algorithms

## Core Principle
A two-sided auction marketplace with a market maker in the middle provides **liquidity in the attention economy** — always ready to match demand with supply at a fair clearing price. The theory below is standard market-making theory; how any particular platform applies it is its own business.

---

## 1. Clearing-Price Auction (Vickrey)

*A textbook mechanism — named here because the theory is public, not because it describes any particular system.*

### Why clearing-price?
- Winner pays the **second-highest bid + $0.01** → honest bidding is the optimal strategy
- Prevents bid manipulation and strategic underbidding
- A widely used mechanism, including by Google Ads

### Implementation
```python
class ContentAuctionEngine:
    """Real-time clearing-price auction for ad slot placement."""

    def __init__(self, floor_price_engine, brand_safety_checker):
        self.floor_engine = floor_price_engine
        self.safety = brand_safety_checker

    async def run_auction(self, content_id: str, slot_type: str) -> AuctionResult:
        """Execute a single ad slot auction in <50ms."""
        # 1. Calculate floor price
        floor = await self.floor_engine.get_floor(content_id, slot_type)

        # 2. Collect eligible bids (pre-filtered by brand safety + creator preferences)
        bids = await self.collect_eligible_bids(content_id, slot_type, floor)

        if not bids:
            return AuctionResult(filled=False, reason='no_eligible_bids')

        # 3. Sort by bid amount
        sorted_bids = sorted(bids, key=lambda b: b.amount, reverse=True)

        # 4. Winner pays second price (or floor if only one bid)
        winner = sorted_bids[0]
        clearing_price = max(
            sorted_bids[1].amount + 0.01 if len(sorted_bids) > 1 else floor,
            floor
        )

        # 5. Validate budget
        if not await self.validate_budget(winner.advertiser_id, clearing_price):
            sorted_bids.pop(0)
            return await self.run_auction(content_id, slot_type)  # Recurse to next bidder

        # 6. Log for transparency (creator sees this)
        await self.log_auction_result(content_id, winner, clearing_price, sorted_bids)

        return AuctionResult(
            filled=True,
            winner_id=winner.advertiser_id,
            clearing_price=clearing_price,
            creator_revenue=clearing_price * self.creator_share_rate(content_id),
            platform_revenue=clearing_price * self.platform_take_rate(),
            bid_count=len(sorted_bids),
            competition_score=len(sorted_bids) / max(1, self.avg_bids_per_slot)
        )

    def creator_share_rate(self, content_id: str) -> float:
        """Creator revenue share based on tier."""
        tier = self.get_creator_tier(content_id)
        return {
            'rookie': 0.60,
            'emerging': 0.65,
            'established': 0.70,
            'superstar': 0.80
        }.get(tier, 0.60)
```

---

## 2. Dynamic Floor Price Engine

### Adaptive Floor Pricing
```python
class DynamicFloorPriceEngine:
    """
    Adjusts minimum ad prices based on real-time supply/demand.
    Adapted from market-making spread models.
    """

    def __init__(self, redis_cache, ml_model):
        self.cache = redis_cache
        self.model = ml_model

    async def get_floor(self, content_id: str, slot_type: str) -> float:
        # Check cache first (5-minute TTL)
        cached = await self.cache.get(f'floor:{content_id}:{slot_type}')
        if cached:
            return float(cached)

        content = await self.get_content_features(content_id)

        # Base floor by creator tier
        base_floor = {
            'rookie': 0.50,      # Guaranteed minimum
            'emerging': 1.00,
            'established': 2.50,
            'superstar': 5.00
        }[content.creator_tier]

        # Demand multiplier
        active_bids = await self.get_active_bid_count(content_id)
        avg_bids = await self.get_platform_avg_bids()
        demand_ratio = active_bids / max(avg_bids, 1)
        demand_multiplier = 1.0 + max(0, (demand_ratio - 1.0) * 0.5)  # +50% per 2x demand

        # Engagement premium
        engagement_percentile = content.engagement_percentile
        engagement_premium = 1.0 + (engagement_percentile / 100) * 0.5  # Up to +50%

        # Time decay (content loses ad value over time)
        hours_old = content.hours_since_publish
        time_decay = max(0.3, 1.0 - (hours_old / 168))  # Decays to 30% over 1 week

        # Composite floor
        floor = base_floor * demand_multiplier * engagement_premium * time_decay

        # Never below absolute minimum
        floor = max(floor, 0.25)

        # Cache for 5 minutes
        await self.cache.setex(f'floor:{content_id}:{slot_type}', 300, str(round(floor, 2)))

        return round(floor, 2)
```

---

## 3. Inventory Risk Management

### Unsold Inventory Tracking
```python
class InventoryRiskManager:
    """
    Monitors unsold ad slots and adjusts pricing to maintain fill rate.
    Analogous to a market maker managing inventory position.
    """

    # Target fill rate by tier
    FILL_TARGETS = {
        'rookie': 0.40,       # 40% fill for new creators (realistic)
        'emerging': 0.55,
        'established': 0.70,
        'superstar': 0.85
    }

    async def monitor_and_adjust(self):
        """Run every 15 minutes."""
        for tier in self.FILL_TARGETS:
            current_fill = await self.get_tier_fill_rate(tier)
            target = self.FILL_TARGETS[tier]

            if current_fill < target * 0.8:  # >20% below target
                # Reduce floors to stimulate demand
                await self.adjust_tier_floors(tier, multiplier=0.90)
                await self.notify_ops(f'{tier} fill rate low: {current_fill:.1%} vs {target:.1%}')

            elif current_fill > target * 1.2:  # >20% above target
                # Increase floors to capture more revenue per slot
                await self.adjust_tier_floors(tier, multiplier=1.10)

    async def detect_adverse_selection(self, content_id: str):
        """
        Detect when sophisticated advertisers are 'picking off' underpriced content.
        If a piece of content consistently clears above floor by >3x,
        we're pricing it too low.
        """
        recent_auctions = await self.get_recent_auctions(content_id, limit=10)
        avg_clearing = sum(a.clearing_price for a in recent_auctions) / len(recent_auctions)
        current_floor = await self.floor_engine.get_floor(content_id, 'standard')

        if avg_clearing > current_floor * 3.0:
            # We're being adversely selected — raise the floor
            new_floor = avg_clearing * 0.6  # Set floor at 60% of average clearing
            await self.floor_engine.override_floor(content_id, new_floor, reason='adverse_selection')
            return True
        return False
```

---

## 4. Ad Delivery Algorithms

### TWAP (Time-Weighted Average Pacing)
```python
class TWAPAdPacer:
    """
    Deliver campaign impressions evenly across the campaign window.
    

[imported: body truncated from 13530 chars]
