---
name: approval-gate
description: The gate every external-facing draft must pass.
triggers: [send, publish, post, external, announcement, approve, press]
---
Before anything external is marked ready:
1. Every number has a source and a date.
2. No returns, marks, valuations or fundraising figures without explicit
   sign-off.
3. Named people have been told they are being mentioned.
4. No private information presented as public, and no public information
   presented as private knowledge.
5. Tone matches voice.md (no filler, no hype, no AI tell).
6. End the draft with:
   `READY FOR APPROVAL: yes|no`
   `UNVERIFIED: <list or none>`
   `WHO SHOULD SEND: <her|named teammate>`
