#!/usr/bin/env python3
"""Generate index.html, embed.html, embed.js, data.json for the Register Radar
embeddable dashboard, following the same pattern as PartnerAwesome-LLC's other
embedded dashboards (erp-partner-scorecard, etc.)."""
import json, re, html as htmlmod
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
TARGET_ID = "pa-register-radar"
LIVE_APP_URL = "https://www.perplexity.ai/computer/a/register-radar-ATYzKM5bTSK4vw2b5IiYZg"

# Single source of truth: data.json. It bundles summary, vendors, updates and
# aiFeatures so the refresh only has to touch one file.
DATA = json.loads((ROOT / "data.json").read_text())
summary = DATA["summary"]
vendors = DATA["vendors"]
updates = DATA["updates"]
ai_features = DATA["aiFeatures"]

vendor_by_id = {v["id"]: v for v in vendors}
base_css = (ROOT / "_base_style.css").read_text()

def esc(s):
    return htmlmod.escape(str(s), quote=True) if s is not None else ""

SEGMENT_LABEL = {"qsr": "QSR", "retail": "Mid-Market Retail", "both": "QSR + Retail"}
MATURITY_LABEL = {"none": "No AI features yet", "basic": "Basic AI", "advanced": "Advanced AI"}
MATURITY_CAT = {"none": "cat-c", "basic": "cat-b", "advanced": "cat-a"}
IMPACT_CAT = {"high": "badge-deprecation", "medium": "badge-change", "low": "badge-new"}

updated_str = datetime.fromisoformat(summary["lastRunAt"].replace("Z", "+00:00")).strftime("%B %-d, %Y")

# ---------- Overview tab ----------
def vendor_card(v):
    provider = f"{v['name']} POS"
    ai_maturity = v.get("aiMaturity", "none")
    cat = MATURITY_CAT.get(ai_maturity, "cat-c")
    segment = SEGMENT_LABEL.get(v.get("segment"), v.get("segment", ""))
    return f'''<div class="model-card {cat}">
<div class="provider">{esc(provider)}</div>
<div class="model-name">{esc(v['name'])}</div>
<div class="release-date">{esc(v.get('parentCompany',''))} &middot; {esc(v.get('hqLocation',''))}</div>
<div class="pill-row"><span class="pill">{esc(segment)}</span><span class="pill">{esc(MATURITY_LABEL.get(ai_maturity, ai_maturity))}</span></div>
<div class="spec-row"><span class="spec-label">Target customers</span><span class="spec-value">{esc(v.get('targetCustomerSize','')[:60])}{'…' if len(v.get('targetCustomerSize') or '') > 60 else ''}</span></div>
<div class="spec-row"><span class="spec-label">Pricing model</span><span class="spec-value">{esc((v.get('pricingModel') or '')[:60])}{'…' if len(v.get('pricingModel') or '') > 60 else ''}</span></div>
<p class="editor-note">{esc((v.get('aiSummary') or '')[:220])}{'…' if len(v.get('aiSummary') or '') > 220 else ''}</p>
<a class="view-link" href="{esc(v.get('website',''))}" target="_blank" rel="noopener">Visit {esc(v['name'])} &rarr;</a>
</div>'''

overview_kpis = f'''<div class="model-grid" style="grid-template-columns: repeat(4,1fr); margin-bottom: var(--space-6);">
<div class="model-card cat-a"><div class="provider">Vendors tracked</div><div class="model-name">{summary['vendorCount']}</div></div>
<div class="model-card cat-b"><div class="provider">Updates logged</div><div class="model-name">{summary['updateCount']}</div></div>
<div class="model-card cat-c"><div class="provider">AI features tracked</div><div class="model-name">{summary['aiFeatureCount']}</div></div>
<div class="model-card cat-a"><div class="provider">High-impact this cycle</div><div class="model-name">{summary['highImpactThisWeek']}</div></div>
</div>'''

overview_cards = "\n".join(vendor_card(v) for v in sorted(vendors, key=lambda v: v["name"]))
overview_html = f'''<h2 class="section-title">POS Vendor Landscape — QSR &amp; Mid-Market Retail</h2>
<p class="dim" style="margin-bottom:var(--space-5);">{summary["vendorCount"]} leading point-of-sale platforms tracked across Quick Service Restaurants and mid-market retail, with AI feature maturity flagged for each.</p>
{overview_kpis}
<div class="model-grid">
{overview_cards}
</div>'''

# ---------- Vendor directory tab (table) ----------
rows = []
for v in sorted(vendors, key=lambda v: v["name"]):
    rows.append(f'''<tr>
<td>{esc(v['name'])}</td>
<td>{esc(SEGMENT_LABEL.get(v.get('segment'), v.get('segment','')))}</td>
<td>{esc(v.get('parentCompany',''))}</td>
<td>{esc(v.get('hqLocation',''))}</td>
<td class="mono">{esc(MATURITY_LABEL.get(v.get('aiMaturity','none'), v.get('aiMaturity','')))}</td>
<td><a class="view-link" href="{esc(v.get('website',''))}" target="_blank" rel="noopener">Website &rarr;</a></td>
</tr>''')
directory_html = f'''<h2 class="section-title">Vendor Directory</h2>
<div class="comparison-wrapper">
<table class="comparison-table">
<thead><tr><th>Vendor</th><th>Segment</th><th>Parent company</th><th>HQ</th><th>AI maturity</th><th>Link</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
</div>'''

# ---------- Weekly updates tab (changelog style) ----------
updates_sorted = sorted(updates, key=lambda u: (u["weekOf"], u["publishedDate"]), reverse=True)
entries = []
for u in updates_sorted:
    v = vendor_by_id.get(u["vendorId"], {})
    impact = u.get("impact", "medium")
    badge_class = IMPACT_CAT.get(impact, "badge-change")
    entries.append(f'''<div class="changelog-entry">
<div class="changelog-date">{esc(u.get('publishedDate',''))}</div>
<div class="changelog-content">
<div class="title">{esc(v.get('name',''))} &mdash; {esc(u['title'])} <span class="pill" style="color:var(--{badge_class});border-color:var(--{badge_class})">{esc(impact)} impact</span></div>
<div class="detail">{esc(u['summary'])} &mdash; <a href="{esc(u.get('sourceUrl',''))}" target="_blank" rel="noopener">{esc(u.get('sourceName','source'))}</a></div>
</div>
</div>''')
updates_html = f'''<h2 class="section-title">Bi-Weekly Updates</h2>
<p class="dim" style="margin-bottom:var(--space-5);">Product launches, partnerships, funding and market moves across all 15 tracked POS vendors — refreshed every two weeks.</p>
<div class="changelog">
{''.join(entries)}
</div>'''

# ---------- AI feature tracker tab ----------
features_sorted = sorted(ai_features, key=lambda f: f["announcedDate"], reverse=True)
feat_entries = []
for f in features_sorted:
    v = vendor_by_id.get(f["vendorId"], {})
    feat_entries.append(f'''<div class="changelog-entry">
<div class="changelog-date">{esc(f.get('announcedDate',''))}</div>
<div class="changelog-content">
<div class="title">{esc(v.get('name',''))} &mdash; {esc(f['featureName'])} <span class="pill">{esc(f.get('category',''))}</span></div>
<div class="detail">{esc(f['description'])} &mdash; <a href="{esc(f.get('sourceUrl',''))}" target="_blank" rel="noopener">source</a></div>
</div>
</div>''')
features_html = f'''<h2 class="section-title">AI Feature Tracker</h2>
<p class="dim" style="margin-bottom:var(--space-5);">Every AI-powered reporting, reconciliation, forecasting and anomaly-detection feature announced by a tracked POS vendor.</p>
<div class="changelog">
{''.join(feat_entries)}
</div>'''

# ---------- Info block (Perplexity-powered branding, no fragile live links) ----------
cta_html = f'''<div class="deep-section" style="text-align:center;">
<h2 style="margin-bottom:var(--space-2);">Researched and refreshed by AI</h2>
<p class="dim">This dashboard is researched, written and refreshed every two weeks by an autonomous Perplexity Computer agent &mdash; tracking product launches, partnerships and AI feature announcements across every vendor above.</p>
</div>'''

BODY = f'''<div class="dashboard">
<div class="header">
<div class="brand">PartnerAwesome</div>
<div class="header-meta">
<button aria-label="Switch theme" class="theme-toggle" data-theme-toggle="">
<svg fill="none" height="16" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24" width="16"><circle cx="12" cy="12" r="5"></circle><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"></path></svg>
</button>
</div>
</div>
<div class="dashboard-intro">
<h1>Register Radar</h1>
<p class="subtitle">Bi-weekly intelligence on POS systems for Quick Service Restaurants and mid-market retailers — vendor landscape, product updates and AI feature tracking across 15 leading platforms.</p>
<span class="last-updated" id="lastUpdated">Updated: {updated_str}</span>
</div>

<nav class="tab-nav">
<button class="tab-btn active" data-tab="overview">Overview</button>
<button class="tab-btn" data-tab="directory">Vendor Directory</button>
<button class="tab-btn" data-tab="updates">Bi-Weekly Updates</button>
<button class="tab-btn" data-tab="features">AI Feature Tracker</button>
</nav>

<div class="tab-panel active" id="tab-overview">
{overview_html}
</div>

<div class="tab-panel" id="tab-directory">
{directory_html}
</div>

<div class="tab-panel" id="tab-updates">
{updates_html}
</div>

<div class="tab-panel" id="tab-features">
{features_html}
</div>

{cta_html}

<footer>
<a href="https://partnerawesome.com" target="_blank" rel="noopener">Built by PartnerAwesome with Perplexity Computer</a>
</footer>
</div>

<script>
(function() {{
  var toggle = document.querySelector('[data-theme-toggle]');
  if (!toggle) return;
  var htmlEl = document.documentElement.hasAttribute('data-theme') ? document.documentElement : (document.getElementById('{TARGET_ID}') || document.body);
  toggle.addEventListener('click', function() {{
    var cur = htmlEl.getAttribute('data-theme') || 'dark';
    var next = cur === 'dark' ? 'light' : 'dark';
    htmlEl.setAttribute('data-theme', next);
  }});
}})();

document.querySelectorAll('.tab-btn').forEach(function(btn) {{
  btn.addEventListener('click', function() {{
    document.querySelectorAll('.tab-btn').forEach(function(b) {{ b.classList.remove('active'); }});
    document.querySelectorAll('.tab-panel').forEach(function(p) {{ p.classList.remove('active'); }});
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
  }});
}});
</script>'''

# ---------- index.html (standalone) ----------
index_html = f'''<!DOCTYPE html>
<html data-theme="dark" lang="en">
<head>
<meta content="Perplexity Computer" name="generator"/>
<meta content="Perplexity Computer" name="author"/>
<meta content="https://www.perplexity.ai/computer" property="og:see_also"/>
<link href="https://www.perplexity.ai/computer" rel="author"/>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<title>Register Radar — Bi-Weekly POS Intelligence for QSR &amp; Mid-Market Retail | PartnerAwesome</title>
<meta name="description" content="Bi-weekly tracker of POS vendor news, partnerships and AI features across 15 leading Quick Service Restaurant and mid-market retail point-of-sale platforms."/>
<link href="https://fonts.googleapis.com" rel="preconnect"/>
<link crossorigin="" href="https://fonts.gstatic.com" rel="preconnect"/>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;500&amp;display=swap" rel="stylesheet"/>
<style>
{base_css}
</style>
</head>
<body>
<!-- Dashboard: Register Radar. Vendors: {summary['vendorCount']}. Data generated: {DATA.get('generatedAt','')} -->
{BODY}
</body>
</html>'''

(ROOT / "index.html").write_text(index_html)
print("wrote index.html", len(index_html))
