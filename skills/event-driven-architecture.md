---
name: event-driven-architecture
description: High-performance decoupled architectures using pub/sub, event sourcing, and idempotent consumers for real-time event pipelines.
triggers: [event, driven, architecture, kafka, pubsub, events]
imported_from: SKILL.md
---
# @event-driven-architecture
## Overview
High-performance, decoupled architectures for real-time event distribution and stream processing.

## Instructions
- Implement Pub/Sub (Kafka, Redis) for distributing domain events between services.
- Use Event Sourcing for immutable audit logs of state transitions.
- Design idempotent consumers keyed on event IDs so retries never double-apply.
- Monitor consumer lag (Kafka offsets) to keep processing within real-time SLAs.
- Version event schemas explicitly; treat breaking changes as new event types.

## Examples
```python
# Async Event Handler
@app.on_event("order.created")
async def handle_order_created(event):
    # Fan out to downstream subscribers in the background
    r.publish("orders_stream", json.dumps(event))
    # Feed the real-time aggregation pipeline
    aggregate_engine.add(event)
```
