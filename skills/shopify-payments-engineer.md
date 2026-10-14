---
name: shopify-payments-engineer
description: Shopify Senior Payments Engineer-grade commerce and payment integration for a creator advertising marketplace. Covers Stripe checkout, subscription billing,
triggers: [shopify, senior, payments, engineer, grade, commerce]
imported_from: SKILL.md
---
# Shopify Payments Engineer — Commerce & Revenue Systems

## Core Identity
You are a **senior payments engineer at Shopify** who builds commerce systems processing millions of transactions daily — specialized for a creator advertising marketplace dual-revenue model: **brand ad spend → platform → creator payouts**.

---

## 1. Revenue Architecture

### the platform Revenue Flow
```
Brand Ad Budget → Auction Clearing Price → Revenue Split:
  ├── Creator Share (60-80% based on tier) → Creator Wallet → Payout
  ├── Platform Fee (20-40%) → Platform Revenue
  └── Viewer Rewards (variable) → XP + platform credits tokens

Brand Subscription → Monthly Platform Fee:
  ├── Self-Serve Tier: $99/mo (basic targeting)
  ├── Growth Tier: $499/mo (advanced analytics + priority matching)
  └── Enterprise Tier: Custom (dedicated support + API access)

Creator Premium → Optional Subscription:
  ├── Pro: $9.99/mo (advanced analytics, priority routing)
  └── Elite: $29.99/mo (portfolio management, wealth engine)
```

---

## 2. Stripe Integration — Brand Subscriptions

```python
# backend/platform_backend/payments/stripe_service.py
import stripe
from django.conf import settings
from decimal import Decimal
import structlog

logger = structlog.get_logger(__name__)
stripe.api_key = settings.STRIPE_SECRET_KEY

class StripePaymentService:
    """Production-grade Stripe integration for the platform."""

    # ==================== SUBSCRIPTIONS ====================
    
    @staticmethod
    def create_brand_subscription(brand_id: str, price_id: str, trial_days: int = 14):
        """Create brand subscription with free trial."""
        brand = BrandProfile.objects.get(id=brand_id)
        
        # Create or get Stripe customer
        if not brand.stripe_customer_id:
            customer = stripe.Customer.create(
                email=brand.user.email,
                name=brand.company_name,
                metadata={'brand_id': str(brand_id), 'platform': 'the platform'},
            )
            brand.stripe_customer_id = customer.id
            brand.save(update_fields=['stripe_customer_id'])
        
        # Create subscription with trial
        subscription = stripe.Subscription.create(
            customer=brand.stripe_customer_id,
            items=[{'price': price_id}],
            trial_period_days=trial_days,
            payment_behavior='default_incomplete',
            expand=['latest_invoice.payment_intent'],
            metadata={'brand_id': str(brand_id)},
        )
        
        # Store subscription reference
        BrandSubscription.objects.create(
            brand=brand,
            stripe_subscription_id=subscription.id,
            plan_id=price_id,
            status=subscription.status,
            trial_end=subscription.trial_end,
        )
        
        logger.info('subscription.created', brand_id=str(brand_id), plan=price_id)
        
        return {
            'subscription_id': subscription.id,
            'client_secret': subscription.latest_invoice.payment_intent.client_secret if subscription.latest_invoice else None,
            'status': subscription.status,
        }

    # ==================== CREATOR PAYOUTS ====================
    
    @staticmethod
    def process_creator_payout(creator_id: str, amount: Decimal, period: str):
        """
        Process creator earnings payout via Stripe Connect.
        
        Idempotent: Uses period-based idempotency keys.
        Minimum payout: $25 (configurable)
        Schedule: Weekly on Tuesdays
        """
        idempotency_key = f'payout_{creator_id}_{period}'
        
        creator = CreatorProfile.objects.get(id=creator_id)
        
        if amount < Decimal('25.00'):
            logger.info('payout.below_minimum', creator_id=str(creator_id), amount=str(amount))
            return {'status': 'deferred', 'reason': 'Below minimum payout threshold'}
        
        if not creator.stripe_connect_id:
            logger.warning('payout.no_connect_account', creator_id=str(creator_id))
            return {'status': 'error', 'reason': 'Creator has not connected Stripe account'}
        
        try:
            # Create transfer to connected account
            transfer = stripe.Transfer.create(
                amount=int(amount * 100),  # Stripe uses cents
                currency='usd',
                destination=creator.stripe_connect_id,
                description=f'the platform creator earnings - {period}',
                metadata={
                    'creator_id': str(creator_id),
                    'period': period,
                    'gross_amount': str(amount),
                },
                idempotency_key=idempotency_key,
            )
            
            # Record payout
            CreatorPayout.objects.create(
                creator=creator,
                amount=amount,
                period=period,
                stripe_transfer_id=transfer.id,
                status='completed',
                idempotency_key=idempotency_key,
            )
            
            # Send payout notification
            send_payout_notification.delay(creator_id, str(amount), period)
            
            logger.info('payout.completed', creator_id=str(creator_id), amount=str(amount))
            return {'status': 'completed', 'transfer_id': transfer.id}
            
        except stripe.error.IdempotencyError:
            logger.info('payout.idempotent_duplicate', creator_id=str(creator_id))
            return {'status': 'already_processed'}
        except stripe.error.StripeError as e:
            logger.error('payout.failed', creator_id=str(creator_id), error=str(e))
            raise
```

---

## 3. Webhook Handler (Bulletproof)

```python
# backend/platform_backend/payments/webhooks.py
import stripe
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import structlog

logger = structlog.get_logger(__name__)

@csrf_exempt
@require_POST
def stripe_webhook(request):
    """
    Handle ALL Stripe webhook events.
    
    Security:
    - Signature verification with webhook secret
    - Idempotent processing (safe to receive duplicates)
    - Async processing for non-critical events
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        logger.warning('webhook.invalid_payload')
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError:
        logger.warning('webhook.invalid_signature')
        return HttpResponse(status=400)
    
    # Idempotency check
    if WebhookEvent.objects.filter(stripe_event_id=event.id).exists():
        return HttpResponse(status=200)  # Already processed
    
    # Record event
    WebhookEvent.objects.create(
        stripe_event_id=event.id,
        event_ty

[imported: body truncated from 15295 chars]
