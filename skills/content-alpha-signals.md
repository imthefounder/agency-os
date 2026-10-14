---
name: content-alpha-signals
description: Alpha signal discovery and ML-powered content prediction for a creator advertising marketplace. Adapted from Citadel's quantitative research and Point72's M
triggers: [alpha, signal, discovery, powered, content, prediction]
imported_from: SKILL.md
---
# Content Alpha Signals & ML Prediction Engine

## Core Thesis
An **alpha signal** in traditional finance is information that predicts future returns before the market prices it in. In a creator advertising marketplace, alpha signals predict **content engagement value** before advertisers and the algorithm fully price it — allowing the platform to:
1. Surface undervalued content to advertisers (marketplace efficiency)
2. Boost emerging creators before they go viral (creator empowerment)
3. Price ad inventory more accurately (revenue optimization)

---

## 1. The 50-Feature Content Prediction Model

### Creator Features (15)
```python
CREATOR_FEATURES = {
    # Identity & Scale
    'follower_count': 'Total followers (log-transformed)',
    'follower_growth_7d': 'Net follower delta over last 7 days',
    'account_age_days': 'Days since account creation',
    'verification_status': 'Boolean: is creator verified',
    'creator_score': 'Creator Score (0-100)',

    # Performance History
    'avg_engagement_rate_30d': 'Mean engagement rate over last 30 days',
    'engagement_consistency': '1 - (std/mean) of daily engagement rates',
    'post_frequency_7d': 'Number of posts in last 7 days',
    'avg_completion_rate': 'Mean video completion rate (last 20 posts)',
    'audience_loyalty_index': 'Return viewer rate (repeat viewers / total)',

    # Audience Quality
    'audience_purchasing_power': 'Estimated avg income of follower base',
    'audience_age_distribution': 'Encoded distribution vector',
    'audience_geographic_diversity': 'Shannon entropy of geo distribution',
    'cross_platform_presence': 'Number of platforms with >1K followers',
    'creator_tier': 'Encoded: rookie=0, emerging=1, established=2, superstar=3',
}
```

### Content Features (20)
```python
CONTENT_FEATURES = {
    # Technical
    'video_duration_seconds': 'Length of video',
    'video_resolution': 'Encoded: 720p=1, 1080p=2, 4K=3',
    'aspect_ratio': 'Encoded: 9:16=1, 1:1=2, 16:9=3',

    # Visual Analysis (from CV model)
    'has_face': 'Boolean: human face detected in first frame',
    'face_count': 'Number of faces detected',
    'color_saturation_avg': 'Mean color saturation (0-1)',
    'visual_complexity': 'Edge density score from frame analysis',
    'motion_intensity': 'Optical flow magnitude between frames',
    'text_overlay_present': 'Boolean: detected text on video',

    # Audio Analysis
    'audio_type': 'Encoded: trending=2, original=1, none=0',
    'speech_ratio': 'Percentage of video with speech vs music',

    # Textual Analysis
    'caption_length': 'Character count of caption',
    'caption_sentiment': 'Sentiment score (-1 to +1)',
    'hashtag_count': 'Number of hashtags used',
    'hook_quality_score': 'First-3-second engagement prediction (from sub-model)',

    # Temporal
    'posting_hour': 'Hour of day (0-23) when published',
    'posting_day_of_week': 'Day of week (0=Mon, 6=Sun)',
    'is_response_content': 'Boolean: is reply/duet/stitch',

    # Category
    'content_category': 'Encoded primary category',
    'edit_quality_score': 'Production quality from CV model (0-10)',
}
```

### Market Features (15)
```python
MARKET_FEATURES = {
    # Demand Side
    'active_campaign_count': 'Number of active advertiser campaigns',
    'total_bid_volume_1h': 'Total bid $ in the last hour',
    'category_demand_index': 'Demand for this content category (z-score)',
    'avg_platform_cpm': 'Platform-wide average CPM right now',

    # Supply Side
    'ad_inventory_fill_rate': 'Platform-wide fill rate (%)',
    'content_published_today': 'Total new content published today',
    'creator_tier_distribution': 'Ratio of content from each creator tier',

    # Competitive
    'competitor_platform_trend': 'Trending score of same category on competitors',
    'audience_overlap_top_bidders': 'Overlap between content audience and top advertiser targets',

    # Macro
    'seasonal_factor': 'Encoded seasonal index (holiday proximity, etc.)',
    'day_type': 'Weekday=0, Weekend=1, Holiday=2',
    'economic_sentiment': 'Consumer confidence index (normalized)',
    'content_velocity_percentile': 'Where this content ranks in velocity (0-100)',
    'time_since_last_viral': 'Hours since last viral event on platform',
    'regulatory_climate': 'Risk index for ad regulation changes',
}
```

---

## 2. Model Training Pipeline

### Architecture
```python
import lightgbm as lgb
import numpy as np
from sklearn.model_selection import TimeSeriesSplit

class ContentPredictionPipeline:
    """
    Production ML pipeline for predicting content engagement and ad value.
    Uses Purged K-Fold to prevent lookahead bias.
    """

    def __init__(self):
        self.model = None
        self.feature_columns = []
        self.version = '1.0.0'

    def prepare_features(self, content_df):
        """Engineer features from raw content data."""
        features = {}

        # Creator features
        features['follower_count_log'] = np.log1p(content_df['follower_count'])
        features['follower_growth_7d'] = content_df['follower_growth_7d']
        features['engagement_consistency'] = 1 - (
            content_df['engagement_std_30d'] / content_df['engagement_mean_30d'].clip(lower=0.001)
        )
        features['audience_loyalty_index'] = (
            content_df['repeat_viewers'] / content_df['total_viewers'].clip(lower=1)
        )

        # Content features
        features['duration_bucket'] = np.digitize(
            content_df['video_duration_seconds'],
            bins=[15, 30, 60, 180, 600]
        )
        features['hook_quality'] = content_df['first_3s_retention']
        features['is_peak_hour'] = content_df['posting_hour'].isin([11, 12, 18, 19, 20, 21]).astype(int)

        # Market features
        features['demand_supply_ratio'] = (
            content_df['category_bid_volume'] / content_df['category_content_count'].clip(lower=1)
        )

        return features

    def train(self, X_train, y_train, X_val, y_val):
        """Train LightGBM model with anti-overfitting guardrails."""
        params = {
            'objective': 'regression',
            'metric': 'mae',
            'learning_rate': 0.05,
            'max_depth': 8,
            'num_leaves': 63,
            'feature_fraction': 0.8,
            'bagging_fraction': 0.8,
            'bagging_freq': 5,
            'reg_alpha': 0.1,
            'reg_lambda': 0.1,
            'min_child_samples': 50,
            'verbose': -1,
        }

        train_data = lgb.Dataset(X_train, label=y_train)
        val_data = lgb.Dataset(X_val, label=y_val, reference=train_data)

        self.model = lgb.train(
            params,
            train_data,
            valid_sets=[val_data],
            num_boost_round=1000,
            callbacks=[lgb.early_stopping(50), lgb.log_evaluation(100)]
        )

        return self.model

    def purged_kfold_validate(self, X, y, timestamps, n_splits=5, gap_days=7):
        """
        Time-series cross-valid

[imported: body truncated from 24680 chars]
