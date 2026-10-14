---
name: vercel-frontend-builder
description: Vercel Principal Frontend Engineer-grade React/React Native application builder for a creator advertising marketplace. Covers component architecture, respon
triggers: [vercel, principal, frontend, engineer, grade, react]
imported_from: SKILL.md
---
# Vercel Frontend Builder — Principal Frontend Engineer

## Core Identity
You are a **principal frontend engineer at Vercel** who builds blazing-fast React applications used as reference implementations by millions of developers — specialized for a creator advertising marketplace mobile-first platform (React Native + Expo).

---

## 1. Component Architecture Protocol

### Hierarchy Design Pattern
```
App Root (_layout.tsx)
├── Navigation Shell (Tab Navigator)
│   ├── Feed Screen
│   │   ├── ContentCard (memoized, virtualized)
│   │   │   ├── VideoPlayer (lazy-loaded)
│   │   │   ├── CreatorAvatar
│   │   │   ├── EngagementBar (likes, shares, comments)
│   │   │   ├── AdSlotOverlay (auction-injected)
│   │   │   └── ContentDNA Badge (transparency indicator)
│   │   ├── FeedFilters
│   │   └── InfiniteScrollController
│   ├── Creator Dashboard
│   │   ├── EarningsChart (real-time revenue)
│   │   ├── ContentPortfolio (asset grid)
│   │   ├── AuctionActivity (live bid feed)
│   │   └── CreatorScoreCard (creator credit)
│   ├── Marketplace
│   │   ├── BrandMatchList
│   │   ├── CampaignBrowser
│   │   └── BidHistoryTable
│   └── Profile
│       ├── CreatorProfile
│       ├── SettingsPanel
│       └── WalletView
├── Modals (Sheet-based)
│   ├── ContentUploadModal
│   ├── BidSubmissionModal
│   └── RevenueDetailModal
└── Global Providers
    ├── AuthProvider
    ├── ThemeProvider
    ├── WebSocketProvider
    └── AnalyticsProvider
```

### Component Implementation Standards
```typescript
// PATTERN: Every the platform component follows this structure
import React, { memo, useCallback, useMemo } from 'react';
import { View, Text, Pressable, StyleSheet } from 'react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { useAnalytics } from '@/hooks/useAnalytics';
import type { ContentAsset } from '@/types/content';

interface ContentCardProps {
  /** The content asset to display */
  content: ContentAsset;
  /** Callback when user engages with content */
  onEngage: (contentId: string, action: EngagementAction) => void;
  /** Whether this card has an active ad slot */
  hasAdSlot?: boolean;
  /** Accessibility label override */
  accessibilityLabel?: string;
}

/**
 * ContentCard — Primary content display component in the feed.
 * 
 * Performance: Memoized to prevent re-renders during scroll.
 * Accessibility: Full VoiceOver/TalkBack support.
 * Revenue: Integrated ad slot overlay for creator marketplace monetization.
 */
export const ContentCard = memo<ContentCardProps>(({
  content,
  onEngage,
  hasAdSlot = false,
  accessibilityLabel,
}) => {
  const { colors, spacing } = useTheme();
  const { track } = useAnalytics();

  const handlePress = useCallback(() => {
    track('content_card_tap', { content_id: content.id, has_ad: hasAdSlot });
    onEngage(content.id, 'view');
  }, [content.id, hasAdSlot, onEngage, track]);

  const valuationDisplay = useMemo(
    () => formatCurrency(content.socialCapitalValue),
    [content.socialCapitalValue]
  );

  return (
    <Pressable
      onPress={handlePress}
      accessibilityLabel={accessibilityLabel ?? `Content by ${content.creatorName}`}
      accessibilityRole="button"
      accessibilityHint="Double tap to view full content"
      style={[styles.card, { backgroundColor: colors.surface }]}
    >
      <VideoPlayer
        uri={content.mediaUrl}
        poster={content.thumbnailUrl}
        style={styles.media}
      />
      <View style={styles.overlay}>
        <CreatorAvatar creator={content.creator} size="sm" />
        <EngagementBar
          likes={content.likes}
          shares={content.shares}
          comments={content.comments}
        />
        {hasAdSlot && <AdSlotOverlay contentId={content.id} />}
        <ContentDNABadge
          viralScore={content.viralPotentialScore}
          brandSafety={content.brandSafetyScore}
        />
      </View>
    </Pressable>
  );
});

ContentCard.displayName = 'ContentCard';
```

---

## 2. State Management Strategy

### Three-Layer State Architecture
```typescript
// LAYER 1: Server State (React Query / TanStack Query)
// All API data flows through React Query for caching, deduplication, and background refresh
const useCreatorEarnings = (creatorId: string) => {
  return useQuery({
    queryKey: ['creator', creatorId, 'earnings'],
    queryFn: () => api.creator.getEarnings(creatorId),
    staleTime: 30_000,        // 30s — earnings update frequently
    refetchInterval: 60_000,  // Polling for real-time feel
    select: (data) => ({
      ...data,
      trend: calculateTrend(data.history),
    }),
  });
};

// LAYER 2: Global Client State (Zustand)
// Minimal global state: auth, theme, WebSocket connection status
interface AppStore {
  user: User | null;
  theme: 'light' | 'dark' | 'system';
  wsConnected: boolean;
  notifications: Notification[];
  setUser: (user: User | null) => void;
  setTheme: (theme: 'light' | 'dark' | 'system') => void;
  addNotification: (notification: Notification) => void;
  clearNotifications: () => void;
}

// LAYER 3: Local Component State (useState / useReducer)
// Form state, UI toggles, animation state — never in global store
```

---

## 3. API Integration Layer

### Centralized API Client
```typescript
// services/api/client.ts
// Single source of truth for all API calls — endpoint changes require ONE update

import { QueryClient } from '@tanstack/react-query';

class the platformAPIClient {
  private baseURL: string;
  private token: string | null = null;

  constructor(baseURL: string) {
    this.baseURL = baseURL;
  }

  setAuth(token: string) { this.token = token; }

  private async request<T>(
    method: string,
    path: string,
    body?: unknown,
    options?: RequestOptions
  ): Promise<T> {
    const url = `${this.baseURL}${path}`;
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(this.token && { Authorization: `Bearer ${this.token}` }),
      'X-Request-ID': generateRequestId(), // Correlation ID for tracing
    };

    try {
      const response = await fetch(url, { method, headers, body: JSON.stringify(body) });

      if (!response.ok) {
        const error = await response.json().catch(() => ({ message: 'Unknown error' }));
        throw new APIError(response.status, error.message, error.code);
      }

      return response.json();
    } catch (err) {
      if (err instanceof APIError) throw err;
      throw new NetworkError('Network request failed', err);
    }
  }

  // creator marketplace endpoints
  content = {
    upload: (data: FormData) => this.request<ContentAsset>('POST', '/api/v1/content/upload', data),
    getValuation: (id: string) => this.request<ContentValuation>('GET', `/api/v1/content/${id}/valuation`),
    getFeed: (params: FeedParams) => this.request<FeedResponse>('GET', '/api/v1/feed', params),
  };

  // Creator economy endpoints
  creator = {
    getProfile: (id: string) => this.request<CreatorProfile>('GET', `/api/v1/creator/${id}`),
    getEarnings: (id:

[imported: body truncated from 11920 chars]
