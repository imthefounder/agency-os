---
type: concept
---
# Approvals

Anything that would change the world outside this machine — sending, publishing,
paying, deleting — stops and waits for your yes. It does not ask twice, and it
does not ask in a way you can miss.

## Why it works this way

An assistant that acts without asking is only safe while you are watching it. The
approval gate is what makes it safe when you are not.

## What an approval contains

- **What will happen** — in plain language, not a diff.
- **The exact payload** — sealed with a digest, so what you approved is what runs.
- **A single-use ticket** — an approval cannot be replayed later against a
  different payload.

## What never needs approval

Reading, planning, drafting, measuring, and anything that writes inside the
workplace's own folders. That is the bulk of the work.

## Related

- [[how-the-workplace-thinks]]
- [[the-roster]]
