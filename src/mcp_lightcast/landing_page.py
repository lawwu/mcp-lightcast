"""Browser landing page for the HTTP transport: static, credential-free, no upstream calls."""

import base64
import hashlib
from html import escape
from urllib.parse import quote

DOCS_URL = "https://lawwu.github.io/mcp-lightcast/"
REPO_URL = "https://github.com/lawwu/mcp-lightcast"

_MARK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" aria-hidden="true">'
    '<rect width="64" height="64" rx="18" fill="#153d3a"/>'
    '<path d="M18 17v30h28" fill="none" stroke="#e9f0cf" stroke-width="7" '
    'stroke-linecap="round"/><path d="m28 33 9-9 9 9" fill="none" stroke="#f2ae72" '
    'stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)
_FAVICON = "data:image/svg+xml," + quote(_MARK)

# The one script: apply the saved theme before first paint, then fill in this page's
# absolute endpoint URL, the theme toggle and copy buttons. Links stay relative so the
# page works at /, /docs and behind a proxy prefix such as /lightcast/; without the
# script the page still shows the relative path.
_SCRIPT = """(()=>{const r=document.documentElement,k='mcp-lightcast-theme',c='mcp-lightcast-client';
const get=n=>{try{return localStorage.getItem(n)}catch{}},set=(n,v)=>{try{localStorage.setItem(n,v)}catch{}};
const t=get(k);if(t)r.dataset.theme=t;
addEventListener('DOMContentLoaded',()=>{
const url=new URL('mcp',location.href).href;
for(const e of document.querySelectorAll('[data-endpoint]'))e.textContent=url;
const dark=()=>r.dataset.theme?r.dataset.theme==='dark':matchMedia('(prefers-color-scheme: dark)').matches;
const tb=document.getElementById('theme');tb.hidden=false;
tb.onclick=()=>{r.dataset.theme=dark()?'light':'dark';set(k,r.dataset.theme)};
const tabs=[...document.querySelectorAll('[role=tab]')];
const pick=(b,focus)=>{for(const x of tabs){const on=x===b;x.setAttribute('aria-selected',on);
x.tabIndex=on?0:-1;document.getElementById(x.getAttribute('aria-controls')).hidden=!on}
if(focus)b.focus();set(c,b.id)};
if(tabs.length){document.querySelector('[role=tablist]').hidden=false;
for(const p of document.querySelectorAll('[role=tabpanel] .client-name'))p.hidden=true;
pick(tabs.find(x=>x.id===get(c))||tabs[0]);
for(const b of tabs){b.onclick=()=>pick(b);b.onkeydown=e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];
if(d){e.preventDefault();pick(tabs[(tabs.indexOf(b)+d+tabs.length)%tabs.length],true)}}}}
for(const b of document.querySelectorAll('[data-copy]')){b.hidden=false;b.onclick=async()=>{
const src=document.getElementById(b.dataset.copy);
try{await navigator.clipboard.writeText(src.textContent.trim())}
catch{getSelection().selectAllChildren(src);return}
b.textContent='Copied';b.classList.add('done');
setTimeout(()=>{b.textContent='Copy';b.classList.remove('done')},1600)}}})})()"""
_SCRIPT_HASH = base64.b64encode(hashlib.sha256(_SCRIPT.encode()).digest()).decode()

HEADERS = {
    "Cache-Control": "no-cache",
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; "
        f"script-src 'sha256-{_SCRIPT_HASH}'; img-src data:; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}

# Colours follow the documentation site: deep teal, pale lime ink and a copper accent.
_STYLE = """
:root{color-scheme:light dark;
--bg:light-dark(#faf9f5,#0f1f1d);--fg:light-dark(#18302d,#eef3ea);
--text:light-dark(#2d433f,#d6e1d6);--mute:light-dark(#5b6f6a,#9fb4aa);
--line:light-dark(#dde3da,#263d39);--card:light-dark(#fff,#142825);
--accent:light-dark(#23645b,#a7d7bf);--copper:light-dark(#b9582d,#f2ae72);
--ink:#153d3a;--paper:#eaf0dc;
--sans:ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
--serif:"Iowan Old Style","Palatino Linotype",Georgia,serif;
--mono:"SFMono-Regular",ui-monospace,Menlo,Consolas,monospace;
--ease:cubic-bezier(.2,.8,.2,1)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 var(--sans);
-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none;font-weight:550}
a:hover{text-decoration:underline;text-underline-offset:.2em}
:focus-visible{outline:2px solid var(--copper);outline-offset:3px;border-radius:4px}
code{font:13.5px/1.5 var(--mono)}
.top{position:sticky;top:0;z-index:2;display:flex;align-items:center;gap:1.5rem;
padding:.85rem clamp(1.25rem,4vw,3rem);background:color-mix(in srgb,var(--bg) 85%,transparent);
backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:.6rem;color:var(--fg);font-weight:650;
letter-spacing:-.02em;font-size:1.05rem}.brand:hover{text-decoration:none}
.brand svg{width:28px;height:28px}
.top nav{display:flex;gap:1.25rem;margin-left:auto;font-size:.92rem}
.top nav a{color:var(--mute);font-weight:500}.top nav a:hover{color:var(--fg)}
.icon{background:none;border:1px solid var(--line);color:var(--mute);border-radius:8px;
width:34px;height:34px;display:grid;place-items:center;cursor:pointer;padding:0}
.icon:hover{color:var(--fg);border-color:var(--mute)}
.icon svg{width:17px;height:17px;fill:none;stroke:currentColor;stroke-width:1.8;
stroke-linecap:round;stroke-linejoin:round}
main{max-width:62rem;margin:0 auto;padding:clamp(2.5rem,7vw,5rem) clamp(1.25rem,4vw,3rem) 3rem}
.hero{display:grid;gap:clamp(2rem,4vw,2.75rem)}
.eyebrow{display:flex;align-items:center;gap:.6rem;font:600 .72rem/1 var(--mono);
letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin:0 0 1.4rem}
.live{display:inline-flex;align-items:center;gap:.4rem;color:var(--mute);letter-spacing:.08em}
.live::before{content:"";width:7px;height:7px;border-radius:50%;background:#5fb37a;
box-shadow:0 0 0 3px #5fb37a33}
h1{font-size:clamp(2.4rem,5.2vw,3.6rem);line-height:1.04;letter-spacing:-.045em;
font-weight:650;color:var(--fg);margin:0 0 1.2rem}
h1 em{display:block;font:italic 400 1em/1.1 var(--serif);letter-spacing:-.02em;color:var(--accent)}
.lead{font-size:1.1rem;color:var(--mute);margin:0 0 1.4rem;max-width:36rem}
.facts{display:flex;flex-wrap:wrap;gap:.45rem;margin:0;padding:0;list-style:none}
.facts li{font-size:.8rem;color:var(--mute);border:1px solid var(--line);border-radius:999px;
padding:.2rem .7rem}
.panel{position:relative;overflow:hidden;border-radius:16px;background:light-dark(var(--ink),#173b37);
color:var(--paper);border:1px solid light-dark(transparent,#2f5a54);padding:1.5rem;box-shadow:0 24px 60px -20px #0b2422aa}
.panel::before{content:"";position:absolute;inset:0;pointer-events:none;
background-image:radial-gradient(#dceacf1c 1px,transparent 1px);background-size:18px 18px}
.panel>*{position:relative}
.label{display:flex;justify-content:space-between;align-items:center;
font:500 .68rem/1 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:#b6cbbd;
margin:0 0 .6rem}
.panel .label~.label{margin-top:1.4rem}
.field{display:flex;align-items:center;gap:.75rem;background:#ffffff0a;border:1px solid #d1e6d030;
border-radius:10px;padding:.75rem .75rem .75rem 1rem}
.field code{flex:1;min-width:0;color:var(--paper);overflow-wrap:anywhere}
.field code.cmd::before{content:"$ ";color:#f2ae72}
.field pre{flex:1;min-width:0;margin:0;white-space:pre-wrap}
.field pre code{color:var(--paper)}
.tabs{display:flex;gap:.15rem;margin:0 0 .7rem;overflow-x:auto;scrollbar-width:none}
.tabs button{flex:none;font:500 .78rem/1 var(--sans);color:#b6cbbd;background:none;border:1px solid transparent;
border-radius:7px;padding:.45rem .5rem;cursor:pointer}
.tabs button:hover{color:var(--paper);background:#ffffff0d}
.tabs button[aria-selected=true]{color:var(--paper);background:#ffffff14;border-color:#d1e6d03a}
.client+.client{margin-top:1rem}
.client-name{font:600 .8rem/1 var(--sans);color:var(--paper);margin:0 0 .5rem}
.hint{font-size:.76rem;color:#b6cbbd;margin:.5rem 0 0}
.hint code{font-size:.74rem;color:#d7e5d4}
.copy{flex:none;font:500 .75rem/1 var(--sans);color:#d7e5d4;background:#ffffff10;
border:1px solid #d1e6d03a;border-radius:7px;padding:.45rem .7rem;cursor:pointer;
transition:background .15s,transform .09s var(--ease)}
.copy:hover{background:#ffffff1c}.copy:active{transform:scale(.96)}
.copy.done{color:var(--ink);background:#c5dda1;border-color:#c5dda1}
.note{font-size:.78rem;color:#b6cbbd;margin:1.2rem 0 0;line-height:1.5}
h2{font-size:.78rem;font-family:var(--mono);font-weight:600;letter-spacing:.14em;
text-transform:uppercase;color:var(--mute);margin:clamp(3rem,7vw,4.5rem) 0 1rem}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem}
.card{display:block;background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:1.25rem 1.3rem;color:var(--text);font-weight:400;
transition:border-color .15s,transform .15s var(--ease)}
.card:hover{text-decoration:none;border-color:var(--accent);transform:translateY(-2px)}
.card .n{font:.7rem var(--mono);color:var(--copper);letter-spacing:.08em}
.card strong{display:block;color:var(--fg);font-size:1.02rem;margin:.55rem 0 .35rem;
letter-spacing:-.01em}
.card strong::after{content:" \\2192";color:var(--accent);transition:margin .15s var(--ease)}
.card:hover strong::after{margin-left:.2rem}
.card span{font-size:.88rem;color:var(--mute);line-height:1.5}
footer{max-width:62rem;margin:0 auto;padding:1.5rem clamp(1.25rem,4vw,3rem) 3rem;
display:flex;flex-wrap:wrap;gap:.5rem 1.5rem;justify-content:space-between;
color:var(--mute);font-size:.8rem;border-top:1px solid var(--line)}
footer code{font-size:.78rem}
@media(max-width:820px){.cards{grid-template-columns:1fr}
.top nav a.opt{display:none}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}
.card:hover{transform:none}}
"""

_SUN = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
    '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2'
    'M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
)

_EP = "<span data-endpoint>mcp</span>"

# Verified against each client's official documentation in December 2026.
_CLIENTS = (
    (
        "claude",
        "Claude Code",
        "cmd",
        f"claude mcp add --transport http lightcast {_EP}",
        "Run in a terminal.",
    ),
    (
        "codex",
        "Codex",
        "cmd",
        f"codex mcp add lightcast --url {_EP}",
        "Run in a terminal. The CLI, IDE extension and app share <code>~/.codex/config.toml</code>.",
    ),
    (
        "antigravity",
        "Antigravity",
        "json",
        '{\n  "mcpServers": {\n    "lightcast": {\n      "serverUrl": "'
        + _EP
        + '"\n    }\n  }\n}',
        "Add to <code>~/.gemini/config/mcp_config.json</code>, or "
        "<code>.agents/mcp_config.json</code> in a workspace. In the app, "
        "<b>Customizations</b> → <b>MCP Servers</b> → <b>Copy Config File Path</b> finds the file.",
    ),
    (
        "cursor",
        "Cursor",
        "json",
        '{\n  "mcpServers": {\n    "lightcast": {\n      "url": "'
        + _EP
        + '"\n    }\n  }\n}',
        "Add to <code>~/.cursor/mcp.json</code>, or <code>.cursor/mcp.json</code> in a project.",
    ),
    (
        "vscode",
        "VS Code",
        "cmd",
        """code --add-mcp '{"name":"lightcast","type":"http","url":\""""
        + _EP
        + """"}'""",
        "Run in a terminal, then choose user or workspace scope when VS Code asks.",
    ),
    (
        "pi",
        "Pi",
        "cmd",
        f"pi mcp add lightcast --url {_EP}",
        "Run in a terminal, then <code>pi mcp list</code> to check the connection. "
        "In a running session, use <code>/reload</code>.",
    ),
)


def _clients() -> str:
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{key}" aria-controls="client-{key}" '
        f'aria-selected="false">{label}</button>'
        for key, label, *_ in _CLIENTS
    )
    panels = []
    for key, label, kind, body, hint in _CLIENTS:
        if kind == "json":
            snippet = f'<pre id="snip-{key}"><code>{body}</code></pre>'
        else:
            snippet = f'<code class="cmd" id="snip-{key}">{body}</code>'
        panels.append(
            f'<div class="client" role="tabpanel" id="client-{key}" aria-labelledby="tab-{key}">'
            f'<p class="client-name">{label}</p><div class="field">{snippet}'
            f'<button class="copy" type="button" data-copy="snip-{key}" hidden>Copy</button>'
            f'</div><p class="hint">{hint}</p></div>'
        )
    return (
        f'<div class="tabs" role="tablist" aria-label="Coding agent" hidden>{tabs}</div>'
        + "".join(panels)
    )


def render_landing_page(server_name: str, server_version: str) -> str:
    """Render the page; it names no credentials, account details or upstream state."""
    name = escape(server_name)
    ver = escape(server_version)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>MCP Lightcast</title>
<link rel="icon" href="{_FAVICON}">
<style>{_STYLE}</style>
<script>{_SCRIPT}</script>
</head>
<body>
<header class="top">
<a class="brand" href="{DOCS_URL}">{_MARK}MCP Lightcast</a>
<nav aria-label="Site">
<a href="{DOCS_URL}">Docs</a>
<a class="opt" href="{DOCS_URL}reference/tools/">Tools</a>
<a class="opt" href="{REPO_URL}">GitHub</a>
</nav>
<button class="icon" id="theme" type="button" aria-label="Switch light or dark theme" hidden>{_SUN}</button>
</header>

<main>
<section class="hero">
<div>
<p class="eyebrow">MCP server · v{ver} <span class="live">Running</span></p>
<h1>Labor-market data. <em>Within reach.</em></h1>
<p class="lead">This server connects AI assistants to Lightcast data on jobs, skills
and careers. Add it to an MCP client, such as Claude, rather than using it in a browser.</p>
<ul class="facts" aria-label="Server details">
<li>Streamable HTTP</li><li>Read-only tools</li><li>Open source</li>
</ul>
</div>

<div class="panel">
<p class="label" id="endpoint-label">Endpoint</p>
<div class="field">
<code id="endpoint" data-endpoint aria-labelledby="endpoint-label">mcp</code>
<button class="copy" type="button" data-copy="endpoint" hidden>Copy</button>
</div>
<p class="label">Add to your coding agent</p>
{_clients()}
<p class="note">Which tools return data depends on the Lightcast APIs your account can use.
The operator of this server decides how clients authenticate.</p>
</div>
</section>

<h2>Next steps</h2>
<div class="cards">
<a class="card" href="{DOCS_URL}getting-started/"><span class="n">01</span>
<strong>Get connected</strong><span>Set up a client and run your first query.</span></a>
<a class="card" href="{DOCS_URL}tool-guide/"><span class="n">02</span>
<strong>Choose a tool</strong><span>Find the right tool for a question, with examples.</span></a>
<a class="card" href="health"><span class="n">03</span>
<strong>Health check</strong><span>Shows this process is running. It does not contact Lightcast.</span></a>
</div>
</main>

<footer>
<span>Server <code>{name}</code> · v{ver}</span>
<span>Independent open-source integration · Not affiliated with Lightcast</span>
</footer>
</body>
</html>
"""
