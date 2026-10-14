---
name: azure-ai-contentsafety
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @azure-ai-contentsafety
## Overview
Expertise in Azure AI Content Safety for the platform's automated brand-safety screening.

## Instructions
- Implement real-time text/image safety checks for all content inventory.
- Define severity thresholds for categories: Hate, Self-harm, Sexual, Violence.
- Scale safety screening for high-volume creator uploads.
- Audit safety decisions with human-in-the-loop (HITL) for edge cases.

## Examples
```python
# Azure AI Content Safety check
from azure.ai.contentsafety import ContentSafetyClient
from azure.core.credentials import AzureKeyCredential

client = ContentSafetyClient(endpoint, AzureKeyCredential(key))

def check_safety(text):
    response = client.analyze_text(text)
    return any(c.severity > 2 for c in response.categories_analysis)
```
