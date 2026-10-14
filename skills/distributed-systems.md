---
name: distributed-systems
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @distributed-systems
## Overview
Scale the platform's bidding and content services horizontally across multiple regions.

## Instructions
- Use Eventual Consistency for non-critical analytics, Strong Consistency for bidding/ledger.
- Implement distributed locking (Redlock) for budget validation checks.
- Build partitioned data shards for high-volume creator metadata.
- Monitor tail-latency (P99) across distributed microservices.

## Examples
```python
# Distributed rate-limit (Redis-based)
def check_rl(user_id, limit=100):
    current = r.incr(f"rl_{user_id}")
    if current == 1: r.expire(f"rl_{user_id}", 60)
    return current <= limit
```
