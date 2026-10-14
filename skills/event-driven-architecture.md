---
name: event-driven-architecture
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @event-driven-architecture
## Overview
High-performance decoupled architectures for the real-time the platform Content Marketplace.

## Instructions
- Implement Pub/Sub (Kafka, Redis) for engagement signal distribution.
- Use Event Sourcing for immutable audit logs of bidding auctions.
- Design idempotent consumers for reliable budget processing.
- Monitor event lag (Kafka offsets) to ensure real-time performance.

## Examples
```python
# Async Event Handler
@app.on_event("impression")
async def handle_impression(event):
    # Update valuation signals in Redis background
    r.publish("valuation_stream", json.dumps(event))
    # Send for real-time aggregation
    aggregate_engine.add(event)
```
