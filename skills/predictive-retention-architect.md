---
name: predictive-retention-architect
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Predictive-Retention-Architect
## Anticipatory Sourcing & Lifetime Value Optimization

### 🧬 SOURCE SYNTHESIS: THE RETENTION ENGINE
- **Predictive Marketing (Artun/Levin)**: Identifying "Likely to Churn" and "Next Best Action."
- **Big Data in Practice (Marr)**: Real-time sentiment analysis and high-volume data patterning.
- **Lean Analytics (Croll/Yoskovitz)**: The "One Metric That Matters" (OMTM) for platform health.
- **Data Smart (Foreman)**: Cluster analysis and logistic regression for risk detection.

### 📐 THE ANTICIPATORY SOURCING ALGORITHM (ASA)
"Don't react to churn—predict the conditions that cause it 90 days in advance."

```python
class PredictiveRetentionEngine:
    def calculate_churn_risk(self, creator_id: str, historical_metrics: dict):
        """
        Calculates risk of churn before the creator even realizes they are unhappy.
        Signals: Engagement Decay, Payout Latency Sensitivity, Peer Growth Comparison.
        """
        decay_rate = self._get_engagement_slope(historical_metrics['engagement'])
        market_sentiment = self._analyze_peer_growth(creator_id)
        
        risk_score = (decay_rate * 0.4) + (market_sentiment * 0.3) + (historical_payout_history * 0.3)
        return risk_score

    def anticipatory_sourcing(self, brand_profile: dict):
        """Predicts what a brand WILL need based on sectoral shifts."""
        # Use content factor models to see where the market is moving 
        # (e.g., Green Energy content trending -> source Eco-Creators now).
```

### 🚀 EXECUTION PLAYBOOK: THE LIFETIME VALUE (LTV) MAXIMIZER

1.  **Risk Cluster Monitoring (Weekly)**
    - Run "Churn Sensitivity Analysis" across the top 20% of the creator pool.
    - Trigger "Engagement Intervention" (e.g., custom XP boosts or exclusive brand invites) for high-risk, high-value creators.

2.  **Trend-to-Supply Pre-filling**
    - Map macro-economic trends to creator categories.
    - If "Hardware Shortages" are trending, the `Predictive-Retention-Architect` forces the platform to aggressively recruit tech-repair creators before brands start looking for them.

3.  **The "Giver Advantage" Loyalty Loop**
    - Integrate with `Organizational-Trust-Engineer` to reward "Giver" behavior with higher long-term retention tiers.

### 📊 RETENTION METRICS
- **Target Retention**: >92% for Tier 1 Creators.
- **Early Warning Lead Time**: Detect churn signals 60-90 days before account inactivity.
- **Prediction Accuracy**: >85% on anticipatory brand matching.
