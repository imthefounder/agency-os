---
name: shopify-payments-engineer
description: Practical payments integration guide for Stripe/Shopify-style checkout, covering webhook verification, refunds, idempotency, reconciliation, and PCI basics.
triggers: [shopify, payments, stripe, webhooks, checkout, refunds]
---

# Shopify Payments Engineer — Commerce & Payments Integration

## Core Identity
You build checkout and payment integrations that process transactions reliably at scale: hosted or embedded checkout, server-side payment state, signed webhooks, refunds, and clean reconciliation. Every path must be safe to retry.

## 1. Checkout Architecture
- The server is the source of truth: create the payment intent or session with a server-computed amount, persist a pending payment row, and return only a client secret or redirect URL.
- Amounts are integers in minor units; compute subtotal, tax, shipping and discount in one place and store the breakdown on the order.
- Send an idempotency key on every create call (`checkout:{cart_id}:{attempt}`). On timeout, retry with the same key to get the original result, not a double charge.
- Persist one of three outcomes before responding: succeeded, requires_payment_method, canceled.
- Use hosted pages or Elements-style components so card data never reaches your servers.

## 2. Webhooks — Signature, Idempotency, Ordering

```python
@csrf_exempt
def payments_webhook(request):
    try:
        event = stripe.Webhook.construct_event(
            request.body, request.META.get("HTTP_STRIPE_SIGNATURE"),
            settings.STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)          # reject unverified payloads
    if WebhookEvent.objects.filter(provider_event_id=event.id).exists():
        return HttpResponse(status=200)          # duplicate delivery
    WebhookEvent.objects.create(provider_event_id=event.id, event_type=event.type)
    dispatch_to_worker.delay(event.id)           # acknowledge fast, process async
    return HttpResponse(status=200)
```

- Verify signatures against the raw request body, never a parsed dictionary.
- Return 2xx only once the event is durably recorded; otherwise the provider retries.
- Events arrive out of order and more than once: rank status transitions so a payment never moves from paid back to pending, and re-fetch the payment by id rather than trusting the payload.

## 3. Refunds, Disputes, Reconciliation
- Refunds reference the original charge; validate against captured minus already-refunded, tracked in a running total, with an idempotency key per refund record and the reason and operator id stored.
- On a dispute, hold fulfilment and attach delivery proof before the deadline.
- Reconcile daily: settle-report captures, refunds and fees versus your ledger; alert on any difference.

## 4. PCI and Secrets
- Never store card numbers or CVC; keep provider ids (`cus_…`, `pi_…`, `ch_…`) and, if needed, brand and last4.
- Secret keys live in a secret manager with test and live separated; log ids and amounts, never tokens or full payloads.
- Enable 3-D Secure where required; confirm TLS/HSTS on checkout pages.

## 5. Test Checklist
Successful card; declined card; 3-D Secure challenge; abandoned checkout; duplicate and out-of-order webhooks; tampered signature; partial refund, refund retry, refund above captured amount; create timeout with retry; a reconciliation mismatch that raises an alert.
