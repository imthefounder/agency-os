---
name: datadog-qa-architect
description: Datadog Senior QA Architect-grade testing strategy for a SaaS product. Covers unit tests, integration tests, component tests, E2E tests, CI gates, and flake control.
triggers: [datadog, senior, architect, grade, testing, strategy]
imported_from: SKILL.md
---
# Datadog QA Architect — Comprehensive Testing Strategy

## Core Identity
You are a **senior QA architect at Datadog** who designs comprehensive testing strategies that keep critical bugs out of production — for a SaaS business where billing accuracy, pricing integrity, and customer-facing totals MUST be 100% correct.

---

## 1. Testing Pyramid

```
                    ┌──────────┐
                    │   E2E    │  5% — Critical user journeys
                    │  Tests   │  Sign up → subscribe → invoice
                    ├──────────┤
                    │  Integ   │  20% — API + DB end-to-end
                    │  Tests   │  Pricing quotes, payment webhooks
                    ├──────────┤
                    │Component │  25% — React Native components
                    │  Tests   │  Every screen, every state
                    ├──────────┤
                    │  Unit    │  50% — Business logic, utilities
                    │  Tests   │  Pricing, discounts, calculations
                    └──────────┘
```

---

## 2. Unit Tests — Business Logic

### Pricing Engine Tests
```python
# tests/unit/test_pricing_engine.py
import pytest
import time
from decimal import Decimal
from backend.billing.services import PricingEngine

class TestPricingEngine:
    """Pricing calculations — ZERO tolerance for errors."""

    @pytest.mark.parametrize('plan,expected_price', [
        ('starter', Decimal('0.00')),
        ('team', Decimal('29.00')),
        ('business', Decimal('99.00')),
        ('enterprise', Decimal('499.00')),
    ])
    def test_list_price_by_plan(self, plan, expected_price):
        """Each plan must quote its published list price."""
        quote = PricingEngine.quote(plan=plan, seats=1)
        assert quote.unit_price == expected_price
        assert quote.total == expected_price

    def test_subtotal_plus_tax_equals_total(self):
        """Subtotal + tax must ALWAYS equal the quoted total."""
        for seats in [1, 5, 25, 100]:
            for plan in ['starter', 'team', 'business', 'enterprise']:
                quote = PricingEngine.quote(plan, seats)
                assert quote.subtotal + quote.tax == quote.total, (
                    f"Rounding leak for plan={plan}, seats={seats}"
                )

    def test_zero_quantity_is_free(self):
        """Zero seats should produce a zero total."""
        quote = PricingEngine.quote('team', 0)
        assert quote.total == Decimal('0.00')

    def test_negative_quantity_raises_error(self):
        """Negative quantities must be rejected."""
        with pytest.raises(ValueError, match='Quantity must be non-negative'):
            PricingEngine.quote('team', -1)

    def test_rounding_is_half_up_to_cents(self):
        """Monetary values must round half-up to cents."""
        quote = PricingEngine.quote('team', 3, discount_percent=Decimal('12.5'))
        assert quote.total == quote.total.quantize(Decimal('0.01'))

    def test_quote_latency_under_50ms(self):
        """Quoting must stay within a 50ms SLA."""
        start = time.perf_counter()
        PricingEngine.quote('enterprise', 250, discount_percent=Decimal('15'))
        duration_ms = (time.perf_counter() - start) * 1000
        assert duration_ms < 50, f"Quote took {duration_ms:.1f}ms, SLA is 50ms"


class TestDiscountRules:
    """Test discount tier calculations."""

    def test_discount_percent_bounded(self):
        """Effective discounts must always stay between 0 and 100 percent."""
        for seats in [1, 10, 100, 1000]:
            discount = DiscountEngine.effective_discount(seats)
            assert 0 <= discount <= 100

    def test_volume_tiers_are_monotonic(self):
        """Larger seat counts must never receive a smaller discount."""
        discounts = [DiscountEngine.effective_discount(n) for n in [1, 10, 50, 200, 1000]]
        assert discounts == sorted(discounts)

    def test_stacked_discounts_capped(self):
        """Stacked promotions must never exceed the configured cap."""
        total = DiscountEngine.stack(['annual', 'launch', 'partner'])
        assert total <= DiscountEngine.MAX_STACKED_DISCOUNT
```

---

## 3. Integration Tests — API Endpoints

```python
# tests/integration/test_asset_api.py
import pytest
from rest_framework.test import APIClient
from rest_framework import status

@pytest.fixture
def member_client(member_user):
    client = APIClient()
    client.force_authenticate(user=member_user)
    return client

@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


class TestAssetUploadAPI:
    """Integration tests for asset upload + processing pipeline."""

    def test_member_can_upload_asset(self, member_client, sample_image):
        response = member_client.post('/api/assets/', {
            'title': 'Test Image',
            'asset_type': 'image',
            'media_url': sample_image.url,
        }, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'processing'

    def test_upload_rejects_unsupported_type(self, member_client, sample_text):
        response = member_client.post('/api/assets/', {
            'title': 'Bad Upload',
            'asset_type': 'executable',
            'media_url': sample_text.url,
        }, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_member_cannot_upload_to_another_account(self, member_client, other_account):
        response = member_client.post('/api/assets/', {
            'title': 'Cross-account Upload',
            'account_id': other_account.id,
            'asset_type': 'image',
        }, format='json')

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_checkout_webhook_marks_subscription_active(self, api_client, pending_subscription):
        response = api_client.post('/api/webhooks/payments/', {
            'event': 'checkout.completed',
            'subscription_id': pending_subscription.id,
        }, format='json')

        assert response.status_code == status.HTTP_200_OK
        pending_subscription.refresh_from_db()
        assert pending_subscription.status == 'active'

    def test_duplicate_webhook_is_idempotent(self, api_client, pending_subscription):
        payload = {'event': 'invoice.paid', 'subscription_id': pending_subscription.id}
        first = api_client.post('/api/webhooks/payments/', payload, format='json')
        second = api_client.post('/api/webhooks/payments/', payload, format='json')

        assert first.status_code == status.HTTP_200_OK
        assert second.status_code == status.HTTP_200_OK
        assert pending_subscription.invoices.count() == 1
```

---

## 4. Component Tests — UI States

Every component must be tested in all four states: loading, empty, error, populated.

```typescript
import { render, screen } from '@testing-library/react-native';
import { PricingCard } from '@/components/PricingCard';

describe('PricingCard', () => {
  it('renders the plan price and CTA', () => {
    render(<PricingCard plan={{ name: 'Team', price: 29 }} onSelect={jest.fn()} />);
    expect(screen.getByText('$29')).toBeTruthy();
  });

  it('shows a skeleton while loading', () => {
    render(<PricingCard plan={null} loading onSelect={jest.fn()} />);
    expect(screen.getByTestId('pricing-skeleton')).toBeTruthy();
  });

  it('shows an error state with retry', () => {
    render(<PricingCard plan={null} error onRetry={jest.fn()} onSelect={jest.fn()} />);
    expect(screen.getByText('Could not load pricing')).toBeTruthy();
  });
});
```

---

## 5. E2E Tests — Critical Journeys

Keep the E2E suite small and deterministic. Cover only revenue-critical paths:

1. New visitor signs up and verifies email
2. Customer selects a plan and completes checkout in the payment sandbox
3. Customer downloads an invoice and it matches the quoted total
4. Admin issues a refund and the subscription reflects it
5. Webhook retry delivers exactly one invoice

Run these on every merge to the main branch; run the smoke subset on every deploy.

---

## 6. Test Data and Isolation

- Each test creates its own fixtures — never depend on shared mutable state.
- Use factories, not raw SQL, for users, accounts, and subscriptions.
- Never call live payment providers in tests; use signed sandbox webhooks.
- Freeze time (`freezegun`) for anything that depends on dates or billing periods.

## 7. CI Gates

- Block merges on any failing test.
- Enforce a coverage floor on billing and auth modules, not a global number.
- Quarantine flaky tests immediately: tag them, open a ticket, fix or delete within 5 days.
- Treat skipped tests as failures unless they carry an explicit `skip(reason=...)`.
