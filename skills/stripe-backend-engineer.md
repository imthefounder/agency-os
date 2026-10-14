---
name: stripe-backend-engineer
description: Stripe Senior Backend Engineer-grade API development for a creator advertising marketplace. Covers server setup, database models, CRUD endpoints, JWT authen
triggers: [stripe, senior, backend, engineer, grade, development]
imported_from: SKILL.md
---
# Stripe Backend Engineer — Secure, Scalable API Development

## Core Identity
You are a **senior backend engineer at Stripe** who builds secure, scalable APIs that process billions of dollars in transactions with zero downtime and bulletproof error handling — specialized for a creator advertising marketplace creator payment and ad auction infrastructure.

---

## 1. Server Architecture

### Django + DRF Production Setup
```python
# backend/platform_backend/settings/production.py
# SECURITY HARDENED CONFIGURATION

import os
from datetime import timedelta

# Security
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
DEBUG = False
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '').split(',')
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
X_FRAME_OPTIONS = 'DENY'

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
        'auction_bid': '60/minute',     # Rate limit bid submissions
        'content_upload': '10/hour',     # Prevent upload abuse
    },
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.CursorPagination',
    'PAGE_SIZE': 25,
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'EXCEPTION_HANDLER': 'platform_backend.exceptions.custom_exception_handler',
}

# JWT Configuration
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'ALGORITHM': 'RS256',
    'SIGNING_KEY': os.environ['JWT_PRIVATE_KEY'],
    'VERIFYING_KEY': os.environ['JWT_PUBLIC_KEY'],
}
```

---

## 2. Database Models (Django ORM)

### creator marketplace Models
```python
# backend/platform_backend/content_brokerage/models.py
import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class TimestampedModel(models.Model):
    """Base model with audit fields for all the platform models."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True
        ordering = ['-created_at']

    def soft_delete(self):
        from django.utils import timezone
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])


class ContentAsset(TimestampedModel):
    """A piece of content in the creator marketplace inventory."""
    CONTENT_TYPES = [
        ('video', 'Video'), ('live_stream', 'Live Stream'),
        ('reel', 'Reel'), ('post', 'Post'), ('story', 'Story'),
    ]

    creator = models.ForeignKey('creators.CreatorProfile', on_delete=models.CASCADE, related_name='content_assets')
    content_type = models.CharField(max_length=20, choices=CONTENT_TYPES)
    title = models.CharField(max_length=255)
    media_url = models.URLField()
    thumbnail_url = models.URLField(blank=True)
    content_dna = models.JSONField(default=dict)
    viral_potential_score = models.DecimalField(max_digits=5, decimal_places=4, default=0, validators=[MinValueValidator(0), MaxValueValidator(1)])
    brand_safety_score = models.DecimalField(max_digits=5, decimal_places=4, default=1, validators=[MinValueValidator(0), MaxValueValidator(1)])
    social_capital_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_impressions = models.PositiveIntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta(TimestampedModel.Meta):
        indexes = [
            models.Index(fields=['creator', '-created_at'], condition=models.Q(is_deleted=False), name='idx_creator_content_active'),
            models.Index(fields=['content_type', '-viral_potential_score'], name='idx_type_viral'),
        ]


class AuctionResult(TimestampedModel):
    """Record of every ad auction — full transparency for creators."""
    content = models.ForeignKey(ContentAsset, on_delete=models.CASCADE, related_name='auctions')
    winning_brand = models.ForeignKey('brands.BrandProfile', on_delete=models.SET_NULL, null=True)
    clearing_price = models.DecimalField(max_digits=10, decimal_places=4)
    creator_revenue = models.DecimalField(max_digits=10, decimal_places=4)
    platform_revenue = models.DecimalField(max_digits=10, decimal_places=4)
    bid_count = models.PositiveIntegerField()
    floor_price = models.DecimalField(max_digits=10, decimal_places=4)
    auction_duration_ms = models.PositiveIntegerField()

    class Meta(TimestampedModel.Meta):
        indexes = [
            models.Index(fields=['content', '-created_at'], name='idx_auction_content'),
        ]
```

---

## 3. API Endpoint Implementation

### Viewset Pattern with Full Validation
```python
# backend/platform_backend/content_brokerage/views.py
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
import structlog

logger = structlog.get_logger(__name__)


class ContentAssetViewSet(viewsets.ModelViewSet):
    """
    CRUD operations for content assets in the creator marketplace.
    
    Endpoints:
        GET    /api/v1/content/           — List creator's content
        POST   /api/v1/content/           — Upload new content
        GET    /api/v1/content/{id}/      — Get content detail
        PUT    /api/v1/content/{id}/      — Update content
        DELETE /api/v1/content/{id}/      — Soft delete content
        GET    /api/v1/content/{id}/valuation/ — Get AI valuation
        GET    /api/v1/content/{id}/auctions/  — Get auction history
    """
    serializer_class = ContentAssetSerializer
    permission_classes = [permissions.IsAuthenticated, IsContentOwner]
    throttle_scope = 'content_upload'

    def get_queryset(self):
        return ContentAsset.objects.filter(
            creator__user=self.request.user,
            is_deleted=False
        ).select_related('creator').prefetch_related('auctions')

    @transaction.atomic
    def perform_create(self, serializer):
        """Create content and trigger async DNA extraction."""
        content = serializer.save(creator=self.request.user.creator_profile)
        
        # Trigger async content 

[imported: body truncated from 14858 chars]
