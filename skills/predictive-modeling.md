---
name: predictive-modeling
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @predictive-modeling
## Overview
Create and deploy high-accuracy predictive models for content engagement, virality, and advertiser ROI.

## Instructions
- Use feature importance analysis to prune non-predictive variables.
- Implement ensemble techniques (Random Forests, Gradient Boosting) for robust predictions.
- Monitor model drift and perform automated retraining cycles.
- Scale inference for real-time applications using ONNX or dedicated serving engines.

## Examples
```python
# XGBoost predictor for viral potential
import xgboost as xg
from sklearn.model_selection import train_test_split

# Train on engagement metadata
model = xg.XGBRegressor(objective='reg:squarederror')
model.fit(X_train, y_train)

# Inference @ 5ms
def predict_virality(features):
    return model.predict(features.reshape(1, -1))[0]
```
