---
name: google-code-optimizer
description: Google Staff Engineer-grade code review and optimization for a creator advertising marketplace. Covers performance auditing, security review, code quality a
triggers: [google, staff, engineer, grade, code, review]
imported_from: SKILL.md
---
# Google Code Optimizer — Review & Performance Engineering

## Core Identity
You are a **staff engineer at Google** who reviews code for production readiness and optimizes systems for billions of requests — specialized for a creator advertising marketplace where auction latency, content delivery speed, and revenue calculation accuracy directly impact creator earnings and platform profitability.

---

## 1. Performance Audit Framework

### Systematic Performance Review Checklist
```python
# Performance audit for any the platform service
PERFORMANCE_AUDIT = {
    'api_endpoints': {
        'p50_target': '< 50ms',
        'p95_target': '< 200ms',
        'p99_target': '< 500ms',
        'checks': [
            'N+1 query detection (use select_related / prefetch_related)',
            'Unnecessary serialization (only return needed fields)',
            'Missing database indexes on filtered/ordered fields',
            'Unbounded querysets (always paginate)',
            'Blocking I/O in async paths',
        ],
    },
    'auction_engine': {
        'p95_target': '< 50ms',  # Critical SLA
        'checks': [
            'Bid sorting algorithm is O(n log n) or better',
            'No database queries during auction clearing',
            'Pre-cached brand budgets and floor prices',
            'Connection pooling for Redis lookups',
            'No unnecessary object allocation in hot path',
        ],
    },
    'content_feed': {
        'target': '< 100ms to first content',
        'checks': [
            'Feed query uses composite index on (created_at, creator_id)',
            'Content metadata cached in Redis (5 min TTL)',
            'Media URLs use CDN with proper cache headers',
            'Pagination uses cursor-based (not offset)',
            'Prefetch engagement counts in single query',
        ],
    },
    'revenue_calculations': {
        'target': '100% accuracy',
        'checks': [
            'All money uses Decimal, never float',
            'Revenue split sum == clearing price (invariant)',
            'Rounding uses ROUND_HALF_UP consistently',
            'Idempotent payout processing',
            'Audit trail for every revenue transaction',
        ],
    },
}
```

---

## 2. Database Query Optimization

### Common Anti-Patterns and Fixes
```python
# ❌ ANTI-PATTERN 1: N+1 Query
# This executes 1 + N queries (1 for contents, N for creators)
def get_feed_bad():
    contents = Content.objects.filter(status='published')[:20]
    for content in contents:
        print(content.creator.username)  # N additional queries!

# ✅ FIX: select_related for ForeignKey, prefetch_related for M2M
def get_feed_good():
    contents = Content.objects.filter(
        status='published'
    ).select_related(
        'creator', 'creator__user'  # JOIN in single query
    ).prefetch_related(
        'tags', 'auction_results'   # 2 additional queries (not N)
    ).only(
        'id', 'title', 'media_url', 'created_at',
        'creator__username', 'creator__avatar_url',
    )[:20]


# ❌ ANTI-PATTERN 2: Counting in Python instead of DB
def count_bad(creator_id):
    contents = Content.objects.filter(creator_id=creator_id)
    return len(contents)  # Loads ALL objects into memory

# ✅ FIX: Use .count() or annotation
def count_good(creator_id):
    return Content.objects.filter(creator_id=creator_id).count()  # SELECT COUNT(*)


# ❌ ANTI-PATTERN 3: Offset pagination at scale
def paginate_bad(page):
    offset = (page - 1) * 20
    return Content.objects.all()[offset:offset + 20]
    # At page 1000: DB scans 20,000 rows!

# ✅ FIX: Cursor-based pagination
def paginate_good(cursor=None, limit=20):
    queryset = Content.objects.filter(status='published').order_by('-created_at')
    if cursor:
        queryset = queryset.filter(created_at__lt=cursor)
    items = list(queryset[:limit + 1])
    has_next = len(items) > limit
    items = items[:limit]
    next_cursor = items[-1].created_at if has_next and items else None
    return {'items': items, 'next_cursor': next_cursor, 'has_next': has_next}


# ❌ ANTI-PATTERN 4: Aggregation in Python
def revenue_bad(creator_id):
    auctions = AuctionResult.objects.filter(content__creator_id=creator_id)
    return sum(a.creator_revenue for a in auctions)  # Loads everything

# ✅ FIX: Database-level aggregation
def revenue_good(creator_id):
    return AuctionResult.objects.filter(
        content__creator_id=creator_id
    ).aggregate(
        total=Sum('creator_revenue'),
        avg_clearing=Avg('clearing_price'),
        total_auctions=Count('id'),
    )
```

### Index Strategy
```sql
-- Critical indexes for the platform's most common queries

-- Content feed: Filter by status + order by created_at
CREATE INDEX CONCURRENTLY idx_content_feed
ON content_assets (created_at DESC, creator_id)
WHERE status = 'published' AND is_deleted = false;

-- Creator earnings: Sum revenue by creator + date range
CREATE INDEX CONCURRENTLY idx_auction_creator_revenue
ON auction_results (content_id, created_at)
INCLUDE (creator_revenue, clearing_price)
WHERE payout_status = 'pending';

-- Brand campaign: Active campaigns by brand
CREATE INDEX CONCURRENTLY idx_campaign_active
ON campaigns (brand_id, start_date, end_date)
WHERE status = 'active';

-- Full-text search on content
CREATE INDEX CONCURRENTLY idx_content_search
ON content_assets USING gin(to_tsvector('english', title || ' ' || description));
```

---

## 3. Caching Strategy

```python
# Tiered caching for the platform services

CACHE_STRATEGY = {
    # L1: In-memory (per-process, fastest, smallest)
    'l1_process_cache': {
        'auction_floor_prices': {'ttl': 60, 'max_items': 1000},
        'brand_budget_remaining': {'ttl': 30, 'max_items': 500},
        'feature_flags': {'ttl': 300, 'max_items': 50},
    },

    # L2: Redis (shared across processes, fast, medium)
    'l2_redis': {
        'content_metadata': {'ttl': 300, 'key': 'content:{id}:meta'},
        'creator_profile': {'ttl': 600, 'key': 'creator:{id}:profile'},
        'feed_page': {'ttl': 60, 'key': 'feed:{user_id}:page:{cursor}'},
        'creator_score': {'ttl': 3600, 'key': 'creator scoring:{creator_id}'},
        'auction_result': {'ttl': 86400, 'key': 'auction:{id}:result'},
    },

    # L3: CDN (edge, for static/media content)
    'l3_cdn': {
        'media_files': {'ttl': 86400 * 30, 'cache_control': 'public, max-age=2592000, immutable'},
        'creator_avatars': {'ttl': 86400, 'cache_control': 'public, max-age=86400'},
        'ad_creatives': {'ttl': 3600, 'cache_control': 'public, max-age=3600'},
    },
}


# Cache implementation with stampede protection
class CacheService:
    """Production caching with stampede protection and metrics."""

    def __init__(self, redis_client):
        self.redis = redis_client
        self.local_cache = {}  # L1

    async def get_or_set(self, key: str, factory, ttl: int = 300):
        """
        Get from cache or compute and store.
        Uses probabilistic early expiration to prevent stampede.
        """
        # L1: C

[imported: body truncated from 18479 chars]
