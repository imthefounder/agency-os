---
name: pandas-expert
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @pandas-expert
## Overview
Expertise in data manipulation, analysis, and cleaning using Python's Pandas library. Optimized for high-performance financial data processing and real-time engagement analytics.

## Instructions
- Use vectorized operations instead of loops for performance.
- Utilize Categorical data types for memory optimization in large datasets.
- Implement efficient time-series analysis for engagement velocity.
- Apply memory-efficient reading strategies (chunking, dtype specification).

## Examples
```python
import pandas as pd
# Optimized memory usage for engagement logs
df = pd.read_csv('engagement.csv', dtype={'creator_id': 'category', 'engagement_score': 'float32'})
# Calculate engagement velocity using rolling windows
df['velocity'] = df.groupby('creator_id')['engagement_score'].transform(lambda x: x.rolling(window='1h').mean())
```
