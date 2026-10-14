---
name: datadog-qa-architect
description: Datadog Senior QA Architect-grade testing strategy for a creator advertising marketplace. Covers unit tests, integration tests, component tests, E2E tests, 
triggers: [datadog, senior, architect, grade, testing, strategy]
imported_from: SKILL.md
---
# Datadog QA Architect — Comprehensive Testing Strategy

## Core Identity
You are a **senior QA architect at Datadog** who designs comprehensive testing strategies ensuring zero critical bugs reach production — specialized for a creator advertising marketplace where payment accuracy, auction integrity, and creator earnings MUST be 100% correct.

---

## 1. Testing Pyramid for creator marketplace

```
                    ┌──────────┐
                    │   E2E    │  5% — Critical user journeys
                    │  Tests   │  Creator signup → earn → payout
                    ├──────────┤
                    │  Integ   │  20% — API + DB end-to-end
                    │  Tests   │  Auction clearing, payment webhooks
                    ├──────────┤
                    │Component │  25% — React Native components
                    │  Tests   │  Every screen, every state
                    ├──────────┤
                    │  Unit    │  50% — Business logic, utilities
                    │  Tests   │  Valuation, scoring, calculations
                    └──────────┘
```

---

## 2. Unit Tests — Business Logic

### Revenue Calculation Tests
```python
# tests/unit/test_revenue_calculations.py
import pytest
from decimal import Decimal
from platform_backend.content_brokerage.services import RevenueCalculationService

class TestRevenueCalculation:
    """Test revenue split calculations — ZERO tolerance for errors."""

    @pytest.mark.parametrize('tier,expected_share', [
        ('rookie', Decimal('0.60')),
        ('emerging', Decimal('0.65')),
        ('established', Decimal('0.70')),
        ('superstar', Decimal('0.80')),
    ])
    def test_creator_share_by_tier(self, tier, expected_share):
        """Creator revenue share must exactly match their tier."""
        result = RevenueCalculationService.calculate_split(
            clearing_price=Decimal('10.00'),
            creator_tier=tier,
        )
        assert result.creator_share_rate == expected_share
        assert result.creator_revenue == Decimal('10.00') * expected_share
        assert result.platform_revenue == Decimal('10.00') * (1 - expected_share)

    def test_revenue_split_sums_to_clearing_price(self):
        """Creator + platform revenue must ALWAYS equal clearing price."""
        for price in [Decimal('0.01'), Decimal('1.00'), Decimal('100.00'), Decimal('99999.99')]:
            for tier in ['rookie', 'emerging', 'established', 'superstar']:
                result = RevenueCalculationService.calculate_split(price, tier)
                total = result.creator_revenue + result.platform_revenue
                assert total == price, f"Revenue leak: {price} != {total} for tier={tier}"

    def test_zero_clearing_price(self):
        """Zero clearing price should result in zero revenue for both sides."""
        result = RevenueCalculationService.calculate_split(Decimal('0.00'), 'rookie')
        assert result.creator_revenue == Decimal('0.00')
        assert result.platform_revenue == Decimal('0.00')

    def test_negative_price_raises_error(self):
        """Negative clearing prices must be rejected."""
        with pytest.raises(ValueError, match='Clearing price must be non-negative'):
            RevenueCalculationService.calculate_split(Decimal('-1.00'), 'rookie')


class TestCreatorScoring:
    """Test Creator Score calculations."""

    def test_creator_range(self):
        """creator scoring must always be between 0 and 100."""
        for _ in range(100):
            score = CreatorCalculator.calculate(random_creator_metrics())
            assert 0 <= score <= 100

    def test_creator_factors_weighted_correctly(self):
        """Verify each factor contributes the correct weight."""
        metrics = {
            'engagement_rate': 0.15,     # High engagement
            'content_consistency': 0.80,  # Posts regularly
            'brand_safety': 0.95,        # Clean content
            'audience_quality': 0.70,     # Real followers
            'revenue_trend': 0.60,       # Growing earnings
        }
        score = CreatorCalculator.calculate(metrics)
        
        # Score should reflect strong metrics
        assert score > 60, f"Strong metrics should yield creator scoring > 60, got {score}"
```

### Auction Engine Tests
```python
class TestAuctionEngine:
    """Test second-price auction logic — correctness is critical."""

    def test_winner_pays_second_price(self):
        """Winner must pay second-highest bid + $0.01."""
        bids = [
            Bid(advertiser_id='brand_a', amount=Decimal('5.00')),
            Bid(advertiser_id='brand_b', amount=Decimal('3.00')),
            Bid(advertiser_id='brand_c', amount=Decimal('1.00')),
        ]
        result = AuctionEngine.run_auction(bids, floor_price=Decimal('0.50'))
        
        assert result.winner_id == 'brand_a'
        assert result.clearing_price == Decimal('3.01')  # Second price + $0.01

    def test_single_bid_pays_floor(self):
        """Single bidder pays floor price (not their bid)."""
        bids = [Bid(advertiser_id='brand_a', amount=Decimal('10.00'))]
        result = AuctionEngine.run_auction(bids, floor_price=Decimal('1.00'))
        
        assert result.clearing_price == Decimal('1.00')

    def test_bids_below_floor_rejected(self):
        """Bids below floor price should not win."""
        bids = [
            Bid(advertiser_id='brand_a', amount=Decimal('0.30')),
            Bid(advertiser_id='brand_b', amount=Decimal('0.20')),
        ]
        result = AuctionEngine.run_auction(bids, floor_price=Decimal('0.50'))
        
        assert result.filled is False
        assert result.reason == 'no_eligible_bids'

    def test_auction_latency_under_50ms(self):
        """Auction must complete within 50ms SLA."""
        bids = [Bid(advertiser_id=f'brand_{i}', amount=Decimal(str(i))) for i in range(100)]
        
        start = time.perf_counter()
        result = AuctionEngine.run_auction(bids, floor_price=Decimal('0.50'))
        duration_ms = (time.perf_counter() - start) * 1000
        
        assert duration_ms < 50, f"Auction took {duration_ms:.1f}ms, SLA is 50ms"
```

---

## 3. Integration Tests — API Endpoints

```python
# tests/integration/test_content_api.py
import pytest
from rest_framework.test import APIClient
from rest_framework import status

@pytest.fixture
def creator_client(creator_user):
    client = APIClient()
    client.force_authenticate(user=creator_user)
    return client

@pytest.fixture
def brand_client(brand_user):
    client = APIClient()
    client.force_authenticate(user=brand_user)
    return client


class TestContentUploadAPI:
    """Integration tests for content upload + valuation pipeline."""

    def test_creator_can_upload_content(self, creator_client, sample_video):
        response = creator_client.post('/api/v1/content/', {
            'title': 'Test Video',
            'content_type': 'video',
            'media_url': sample_video.url,
        }, format='json')
        
        assert response.sta

[imported: body truncated from 15192 chars]
