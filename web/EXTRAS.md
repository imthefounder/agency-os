# web/EXTRAS.md — the additive dashboard layer

**Do not remove these two lines from `web/index.html`:**

```html
<link rel="stylesheet" href="/static/dashboard-extras.css">   <!-- line ~241, before </head> -->
<script src="/static/dashboard-extras.js"></script>           <!-- line ~1164, before </body> -->
```

That is the *entire* footprint in `index.html` — two lines. Nothing else in that
file was rewritten, moved, or reformatted. If you re-generate `index.html`, just
re-add these two tags and everything below keeps working.

`/static/<name>` is served from `web/` directly (`kernel/server.py`, the
`path.startswith("/static/")` branch resolves `web_dir / rel`), so the two files
below live flat in `web/`, not in a `web/static/` subfolder.

## Files

| File | What it does |
|---|---|
| `web/dashboard-extras.css` | Light-theme lock + burgundy button system + styling for the panel |
| `web/dashboard-extras.js`  | The Help & Customize panel (troubleshooting / customize / change log) |
| `web/welcome.js`           | The welcome wizard — the `#/welcome` page (`pages.welcome`), four steps |

## What it provides

1. **Light theme only.** `html[data-theme="dark"]` is re-declared to the *light*
   token values, so the page is light even if JavaScript never runs. `pinLight()`
   also forces `data-theme="light"` and watches for anything trying to change it.
2. **Burgundy buttons.** Action buttons use `--crimson-deep` `#7A1226`; hover goes
   to Alabama crimson `#9E1B32`. The app's own `.primary` / `.ghost` class rules
   outrank a bare element selector, so the layer uses `!important` on the defaults
   and re-states the quiet and navigation variants *after* it. Nav tabs are
   explicitly preserved via `aria-current` — the active-tab indicator still works.
3. **Help & Customize panel** — a launcher button (bottom-right) opening three tabs:
   - *Troubleshooting* — the real answers to the real failure modes
   - *Customize* — how to change the workplace by asking, and why it's safe
   - *Change log* — a guided, local (`localStorage`) record with export

## Notes for whoever maintains this

- No network calls, no dependencies, no build step. Plain CSS + vanilla JS.
- The change log key is `megha.customisation.log.v1` in `localStorage` — it is
  per-browser and never leaves the machine.
- Opening the panel sets `openedAt`; backdrop clicks within 300 ms of opening are
  ignored, because a single click can land its mouseup on the backdrop that the same
  gesture just revealed.
- To remove the whole layer: delete the two tag lines. The CSS/JS files become inert.
