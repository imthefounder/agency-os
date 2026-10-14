---
name: MegHA OS
description: Crimson and white working surface for a multi-agent workplace. One accent (Alabama crimson), a houndstooth motif at whisper weight, an editorial serif for names and numbers over a system sans for text.
colors:
 crimson: "#9E1B32"
 crimson-deep: "#7A1226"
 crimson-bright: "#C4253F"
 gold: "#8A6A1F"
 ink: "#14151A"
 muted: "#575D67"
 faint: "#7A808A"
 paper: "#FFFFFF"
 surface: "#F5F5F6"
 surface-2: "#EDEEF0"
 line: "#DDDFE4"
 line-soft: "#EAEBEF"
 ok: "#15612F"
 warn: "#7A4A00"
 bad: "#96201F"
 info: "#1A4E7A"
 sector-legal: "#4A4A55"
 sector-mission: "#6B2E7A"
 sector-ops: "#2E5F6B"
 dark-crimson: "#E4697F"
 dark-crimson-deep: "#C4253F"
 dark-crimson-bright: "#F0869A"
 dark-gold: "#D9B96B"
 dark-ink: "#F1F2F4"
 dark-muted: "#A6ACB7"
 dark-faint: "#8A909B"
 dark-paper: "#0E0F12"
 dark-surface: "#16181D"
 dark-surface-2: "#1D2026"
 dark-line: "#2A2E36"
 dark-line-soft: "#22262D"
 dark-ok: "#6FCF97"
 dark-warn: "#E8B44A"
 dark-bad: "#F0869A"
 dark-info: "#8AB6E8"
typography:
 display: "Iowan Old Style, Palatino Linotype, Palatino, Georgia, Times New Roman, serif"
 text: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Helvetica Neue, sans-serif"
 mono: "Cascadia Mono, Consolas, SF Mono, ui-monospace, Menlo, monospace"
 scale: "12 / 15 / 19 / 24 / 30"
rounded: "panels 10px, controls 6px, pills 99px, hairline separators 0"
spacing: "4 / 8 / 12 / 18 / 24 / 40"
components: "bar (2px crimson rule, sticky, houndstooth ground), rail (text buttons, current page in crimson), panel (1px line, tinted header strip), kpi (surface tile, serif figure), lane (one agent, state by border), feed (mono, 12px), deliverable (mono 15px, scroll, copy/download), drawer (right, 460px), table (dense rows for anything that is a list)"
---
# MegHA OS design system

The dashboard is a working surface, not a landing page. Its job is to answer three
questions in one glance: is the workplace alive, what is it doing right now, and
what is waiting on me.

## Colour

Crimson is the only accent. It marks the current page, the primary action, and the
2px rule under the top bar. Nothing else is coloured: if two things are crimson,
one of them is in the wrong place.

Status has four reserved hues and they are never decorative: `ok` green, `warn`
amber, `bad` red, `info` blue. Every one of these is contrast checked at 4.5:1 or
better on the surface it sits on, in both themes.

The houndstooth is a background texture at 5.5% alpha in light mode and 5% in dark.
It is never used as a border, a divider, or a gradient. At a glance it should read
as paper, not as pattern.

## Type

Two voices. The serif carries names, page titles, and figures: it should feel like
a masthead. The sans carries everything read in sentences. Mono is reserved for
machine text, identifiers, transcripts, and deliverables.

The scale is 12 / 15 / 19 / 24 / 30, each step at least 1.25x the one below it.
Twelve is the floor and is only for labels, tags, and metadata; body text is 15.
There is no 13, no 11, no half steps.

## Surface and depth

Depth is a hairline and a tint, not a shadow. Panels are 1px `line` on `paper` with
a `surface` header strip. Shadows appear only on the drawer, where something
genuinely floats above the page.

Layouts differ by content: tables for lists, a lane grid for parallel work, a KPI
strip for figures, a two column form for settings. Repeating one card shape down a
page is the pattern this system exists to avoid.

## Motion

Only two transitions, both under 200ms: the drawer slides, the scrim fades. There
are no entrance animations and nothing animates on scroll. Reduced motion turns
both off and the interface stays complete.
