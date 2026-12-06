# Register Radar

Bi-weekly intelligence tracker on POS systems for Quick Service Restaurants and mid-market retailers — vendor landscape, product updates, and AI feature tracking across 15 leading platforms.

**Live URL:** https://partnerawesome-llc.github.io/register-radar/
**On PartnerAwesome.com:** https://partnerawesome.com/the-awesome/register-radar (via embed)

Refreshed every two weeks (alternate Mondays) by an automated Perplexity Computer pipeline.

## Vendors covered
Cegid Retail (Y2), Clover (Fiserv), Epicor Eagle, Heartland Retail, Lightspeed Commerce, NCR Voyix, Oracle MICROS Simphony, PAR Technology (PAR POS), Qu (Qu Beyond), Revel Systems, Shopify POS, SpotOn, Square (Block), Toast, TouchBistro

## How a refresh works

`data.json` is the single source of truth. A refresh only ever changes that file.

1. Research the 15 vendors for news since the last run.
2. Write the findings to a patch file (shape documented at the top of `apply_updates.py`).
3. `python3 apply_updates.py patch.json` — resolves each vendor by slug or name, appends
   only genuinely new records, recomputes the summary and stamps `lastRunAt`.
4. `python3 generate.py && python3 gen_embed.py` — rebuild `index.html`, `embed.html`,
   `embed.js` (the workflow in `.github/workflows/rebuild.yml` also does this on any push
   that touches `data.json`).
5. Commit and push to `main`. GitHub Pages republishes, and partnerawesome.com picks the
   new embed up within the hour because the loader cache-busts hourly.

Anything the pipeline can't do safely — an unknown vendor name, a bad maturity value —
is reported in the script's JSON output as `problems` rather than silently written.

## Files
- `data.json` — structured source data: summary, vendors, updates, AI features
- `apply_updates.py` — merges a research patch into `data.json` (dedupes, recomputes summary)
- `generate.py` — builds `index.html` from `data.json` + `_base_style.css`
- `gen_embed.py` — derives `embed.html` and `embed.js` from `index.html`
- `_base_style.css` — shared dashboard styles
- `index.html` — the standalone dashboard
- `embed.html` / `embed.js` — body-only fragment and loader used by partnerawesome.com

## Embedding elsewhere
```html
<div id="pa-register-radar"></div>
<script src="https://partnerawesome-llc.github.io/register-radar/embed.js" async></script>
```

## Note on the AI chat assistant
The private Register Radar app includes an AI assistant for reporting/reconciliation
questions. That feature needs a live backend and cannot run on a static GitHub Pages
site, so it is intentionally left out of this public embed. The embed instead credits
the dashboard as researched and refreshed every two weeks by a Perplexity Computer agent.

Built by PartnerAwesome with Perplexity Computer.
