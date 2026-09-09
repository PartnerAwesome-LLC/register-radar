#!/usr/bin/env python3
"""Generate embed.html (scoped fragment) + embed.js (loader) from index.html,
mirroring PartnerAwesome-LLC/erp-partner-scorecard's pattern exactly."""
import re
from pathlib import Path

ROOT = Path(__file__).parent
TARGET_ID = "pa-register-radar"
WRAPPER_CLASS = "pa-register-radar-embed"
PAGES_URL = "https://partnerawesome-llc.github.io/register-radar/"

html = (ROOT / "index.html").read_text()

style_match = re.search(r"<style>(.*?)</style>", html, re.S)
style = style_match.group(1)

body_match = re.search(r"<body>(.*?)</body>", html, re.S)
body = body_match.group(1)

# Scope every top-level CSS selector under the wrapper class, same approach
# as the existing PartnerAwesome embeds (prefix each selector group).
def scope_css(css, wrapper):
    out = []
    # split on rule boundaries but keep @media blocks intact by a simple pass:
    # walk char by char tracking brace depth, scoping only depth-0 selectors.
    i = 0
    n = len(css)
    buf = []
    depth = 0
    selector_buf = []
    result = []
    while i < n:
        c = css[i]
        if c == '{':
            if depth == 0:
                sel = ''.join(selector_buf).strip()
                if sel.startswith('@'):
                    result.append(sel + '{')
                    selector_buf = []
                    depth += 1
                    i += 1
                    continue
                # scope each comma-separated selector
                parts = [s.strip() for s in sel.split(',') if s.strip()]
                scoped_parts = []
                for p in parts:
                    if p.startswith('*'):
                        scoped_parts.append(f".{wrapper} {p}")
                    elif p in ('html', 'body', ':root'):
                        scoped_parts.append(f".{wrapper}")
                    else:
                        scoped_parts.append(f".{wrapper} {p}, .{wrapper}{p}")
                result.append(', '.join(scoped_parts) + '{')
                selector_buf = []
                depth += 1
            else:
                result.append('{')
                depth += 1
            i += 1
        elif c == '}':
            depth -= 1
            result.append('}')
            i += 1
        else:
            if depth == 0:
                selector_buf.append(c)
            else:
                result.append(c)
            i += 1
    return ''.join(result)

scoped_css = scope_css(style, WRAPPER_CLASS)

# Wrap body content in the scoped wrapper div (replacing the outer .dashboard div's
# container semantics — keep .dashboard as inner content, wrapper carries theme vars).
embed_html = f'''<style>
{scoped_css}
</style>
<div class="{WRAPPER_CLASS}" data-theme="dark">
{body}
</div>'''

(ROOT / "embed.html").write_text(embed_html)
print("wrote embed.html", len(embed_html))

embed_js = f'''/**
 * PartnerAwesome Dashboard — Embed Loader for {TARGET_ID}
 *
 * Usage:
 *   <div id="{TARGET_ID}"></div>
 *   <script src="{PAGES_URL}embed.js" async></script>
 */
(function () {{
  var TARGET_ID = '{TARGET_ID}';
  var LOADER_TAG = document.currentScript;

  var base = '';
  if (LOADER_TAG && LOADER_TAG.src) {{
    base = LOADER_TAG.src.replace(/[^/]+$/, '');
  }} else {{
    base = '{PAGES_URL}';
  }}

  function inject(html) {{
    var target = document.getElementById(TARGET_ID);
    if (!target) {{
      console.warn('[' + TARGET_ID + '] Target element not found; creating one.');
      target = document.createElement('div');
      target.id = TARGET_ID;
      LOADER_TAG.parentNode.insertBefore(target, LOADER_TAG);
    }}
    target.innerHTML = html;
    var scripts = target.querySelectorAll('script');
    scripts.forEach(function (oldScript) {{
      var newScript = document.createElement('script');
      for (var i = 0; i < oldScript.attributes.length; i++) {{
        var attr = oldScript.attributes[i];
        newScript.setAttribute(attr.name, attr.value);
      }}
      newScript.textContent = oldScript.textContent;
      oldScript.parentNode.replaceChild(newScript, oldScript);
    }});
  }}

  function showError(msg) {{
    var target = document.getElementById(TARGET_ID);
    if (!target) return;
    target.innerHTML = '<div style="padding:24px;font-family:system-ui,sans-serif;color:#666;text-align:center;border:1px solid #ddd;border-radius:8px;">' +
      '<div style="font-size:14px;margin-bottom:8px;">Dashboard temporarily unavailable</div>' +
      '<div style="font-size:12px;">' + msg + '</div>' +
      '<div style="font-size:12px;margin-top:8px;"><a href="' + base + '" target="_blank" rel="noopener">Open dashboard directly \\u2192</a></div>' +
      '</div>';
  }}

  var cacheBuster = Math.floor(Date.now() / (60 * 60 * 1000));
  var url = base + 'embed.html?v=' + cacheBuster;

  fetch(url, {{ credentials: 'omit', mode: 'cors' }})
    .then(function (r) {{
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.text();
    }})
    .then(inject)
    .catch(function (err) {{
      console.error('[' + TARGET_ID + '] Load failed:', err);
      showError('Loader could not fetch dashboard content.');
    }});
}})();
'''
(ROOT / "embed.js").write_text(embed_js)
print("wrote embed.js", len(embed_js))
