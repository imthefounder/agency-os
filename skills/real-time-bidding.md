---
name: real-time-bidding
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @real-time-bidding
## Overview
Expertise in building sub-100ms real-time bidding (RTB) engines for ad inventory marketplaces.

## Instructions
- Optimize database queries with Read/Write separation or in-memory caching (Redis).
- Minimize network round trips (e.g., pipeline-based Redis operations).
- Use efficient data formats (e.g., Protobuf or Msgpack) for internal microservices.
- Ensure 99.99% uptime with circuit breakers and fallback bid behaviors.

## Examples
```python
# Sub-100ms bidding loop snippet
import redis

# Redis DB 2 for valuation signals
r = redis.Redis(host='localhost', port=6379, db=2)

def calculate_surpassed_bid(content_id, base_bid):
    # O(1) fetch of performance signals
    velocity = float(r.get(f"v_{content_id}") or 1.0)
    # Dynamic surcharge calculation
    surcharge = min(base_bid * 0.15, base_bid * (velocity - 1.0))
    return base_bid + surcharge
```
