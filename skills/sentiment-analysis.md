---
name: sentiment-analysis
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @sentiment-analysis
## Overview
Multimodal sentiment extraction from video transcripts, comments, and engagement reactions.

## Instructions
- Use Transformer models (BERT, RoBERTa) for high-accuracy text sentiment.
- Implement tone-of-voice analysis for audio signals in videos.
- Correlate sentiment shifts with engagement velocity (positive/negative momentum).
- Filter out artificial sentiment (bot detection) in comment streams.

## Examples
```python
# Comment sentiment loop
from transformers import pipeline
sentiment_model = pipeline("sentiment-analysis")

def analyze_comments(comments):
    scores = [s['score'] if s['label'] == 'POSITIVE' else -s['score'] for s in sentiment_model(comments)]
    return sum(scores) / len(scores)
```
