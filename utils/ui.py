"""Theme, CSS, SVG artwork and small HTML helpers for the WATCHVALUE UI."""
import base64
import html
import math
from pathlib import Path

import streamlit as st

from config import APP_NAME, LOGO_PATH

# --------------------------------------------------------------------- format
def fmt_inr(value) -> str:
    """Format a number as Indian-grouped rupees, e.g. 1234567 -> ₹12,34,567."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "-"
    neg, n = v < 0, str(int(round(abs(v))))
    if len(n) > 3:
        head, tail, parts = n[:-3], n[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        n = ",".join(parts + [tail])
    return f"{'-' if neg else ''}\u20b9{n}"


def esc(text) -> str:
    return html.escape(str(text if text is not None else ""))


# ------------------------------------------------------------------- artwork
def ensure_logo() -> Path:
    """Create assets/logo.png on first run (navy rounded square + cyan watch ring)."""
    if LOGO_PATH.exists():
        return LOGO_PATH
    from PIL import Image, ImageDraw
    s = 512
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=120, fill=(10, 26, 60, 255))
    d.rounded_rectangle((150, 40, 362, 130), radius=30, fill=(30, 107, 255, 255))
    d.rounded_rectangle((150, 382, 362, 472), radius=30, fill=(30, 107, 255, 255))
    d.ellipse((96, 96, 416, 416), fill=(34, 211, 238, 255))
    d.ellipse((122, 122, 390, 390), fill=(10, 26, 60, 255))
    d.line((256, 256, 256, 160), fill=(255, 255, 255, 255), width=14)
    d.line((256, 256, 330, 290), fill=(34, 211, 238, 255), width=14)
    d.ellipse((240, 240, 272, 272), fill=(255, 255, 255, 255))
    LOGO_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(LOGO_PATH)
    return LOGO_PATH


def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def watch_svg(size: int = 380, animate: bool = True) -> str:
    """Luxury watch illustration (navy dial, cyan accents) as an <img> data-URI."""
    c = 200
    ticks = ""
    for i in range(60):
        a = math.radians(i * 6)
        major = i % 5 == 0
        r1, r2 = (150, 128) if major else (150, 142)
        x1, y1 = c + r1 * math.sin(a), c - r1 * math.cos(a)
        x2, y2 = c + r2 * math.sin(a), c - r2 * math.cos(a)
        ticks += (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                  f'stroke="{"#22D3EE" if major else "#6F8FC9"}" stroke-width="{4 if major else 1.5}" stroke-linecap="round"/>')
    sec = ('<animateTransform attributeName="transform" type="rotate" from="0 200 200" to="360 200 200" '
           'dur="60s" repeatCount="indefinite"/>') if animate else ""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" width="{size}" height="{size}">
<defs>
<linearGradient id="strap" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#16367A"/><stop offset="1" stop-color="#071433"/></linearGradient>
<linearGradient id="bezel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E8F7FF"/><stop offset=".45" stop-color="#22D3EE"/><stop offset="1" stop-color="#1E6BFF"/></linearGradient>
<radialGradient id="dial" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#1B3E86"/><stop offset=".6" stop-color="#0A1A3C"/><stop offset="1" stop-color="#050E26"/></radialGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#22D3EE" stop-opacity=".35"/><stop offset="1" stop-color="#22D3EE" stop-opacity="0"/></radialGradient>
</defs>
<circle cx="200" cy="200" r="195" fill="url(#glow)"/>
<rect x="148" y="0" width="104" height="120" rx="26" fill="url(#strap)"/>
<rect x="148" y="280" width="104" height="120" rx="26" fill="url(#strap)"/>
<g stroke="#22D3EE" stroke-opacity=".5" stroke-width="2"><line x1="160" y1="30" x2="240" y2="30"/><line x1="160" y1="45" x2="240" y2="45"/><line x1="160" y1="355" x2="240" y2="355"/><line x1="160" y1="370" x2="240" y2="370"/></g>
<rect x="352" y="188" width="22" height="24" rx="6" fill="#22D3EE"/>
<circle cx="200" cy="200" r="168" fill="url(#bezel)"/>
<circle cx="200" cy="200" r="158" fill="#0A1A3C"/>
<circle cx="200" cy="200" r="154" fill="url(#dial)"/>
{ticks}
<text x="200" y="118" text-anchor="middle" font-family="Georgia,serif" font-size="15" letter-spacing="4" fill="#CFE6FF">WATCHVALUE</text>
<text x="200" y="262" text-anchor="middle" font-family="Arial,sans-serif" font-size="11" letter-spacing="3" fill="#6F8FC9">AUTOMATIC</text>
<rect x="268" y="190" width="42" height="20" rx="4" fill="#0F2552" stroke="#22D3EE" stroke-opacity=".6"/>
<text x="289" y="205" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" fill="#E8F7FF">13</text>
<polygon points="200,200 191,200 200,92 209,200" fill="#E8F7FF"/>
<polygon points="200,200 192,200 262,226 255,236" fill="#E8F7FF" transform="rotate(-18 200 200)"/>
<g><line x1="200" y1="226" x2="200" y2="70" stroke="#22D3EE" stroke-width="2.5" stroke-linecap="round"/>{sec}</g>
<circle cx="200" cy="200" r="9" fill="#22D3EE"/><circle cx="200" cy="200" r="4" fill="#0A1A3C"/>
<path d="M95 120 A130 130 0 0 1 200 62" stroke="#fff" stroke-opacity=".18" stroke-width="10" fill="none" stroke-linecap="round"/>
</svg>'''
    return f'<img alt="Luxury watch illustration" src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}" style="max-width:100%;height:auto;filter:drop-shadow(0 24px 40px rgba(2,10,30,.45))"/>'


ICONS = {
    "watch": '<circle cx="12" cy="12" r="6"/><path d="M12 9v3l1.5 1.5M9 6l.6-3h4.8L15 6M9 18l.6 3h4.8l.6-3"/>',
    "wallet": '<path d="M3 7a2 2 0 0 1 2-2h13v4"/><path d="M3 7v11a2 2 0 0 0 2 2h14a1 1 0 0 0 1-1v-3"/><path d="M21 9h-5a2 2 0 0 0 0 4h5z"/>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "crown": '<path d="M3 8l4.5 4L12 5l4.5 7L21 8l-2 11H5z"/>',
    "tag": '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.2"/>',
}


def icon(name: str, size: int = 22) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


# ------------------------------------------------------------------ components
def kpi_card(label: str, value: str, sub: str = "", icon_name: str = "watch") -> str:
    return (f'<div class="kpi"><div class="kpi-ic">{icon(icon_name)}</div><div class="kpi-body">'
            f'<div class="kpi-label">{esc(label)}</div><div class="kpi-value">{esc(value)}</div>'
            f'<div class="kpi-sub">{esc(sub)}</div></div></div>')


def page_header(title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="page-head"><h2>{esc(title)}</h2><p>{esc(subtitle)}</p></div>', unsafe_allow_html=True)


def badge(source: str) -> str:
    return "Reference" if source == "REFERENCE" else "Your estimate"


def disclaimer() -> None:
    st.markdown('<div class="disclaimer"><b>Estimated value only.</b> This figure comes from a depreciation formula and is not '
                'a guaranteed market selling price. Actual resale offers depend on demand, platform and buyer.</div>',
                unsafe_allow_html=True)


PALETTE = ["#1E6BFF", "#22D3EE", "#0A1A3C", "#6EA8FF", "#0EA5C6", "#7C9CFF", "#A5D8FF"]


def style_fig(fig, height: int = 340):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=40, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, sans-serif", color="#0B1F44"),
        colorway=PALETTE,
        legend=dict(orientation="h", y=-0.2), hoverlabel=dict(bgcolor="#0A1A3C", font_color="#fff"),
        title=dict(font=dict(family="Sora, sans-serif", size=16), x=0.01),
    )
    fig.update_xaxes(gridcolor="rgba(30,107,255,.10)", zerolinecolor="rgba(30,107,255,.15)")
    fig.update_yaxes(gridcolor="rgba(30,107,255,.10)", zerolinecolor="rgba(30,107,255,.15)")
    return fig


# ------------------------------------------------------------------------ CSS
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@500;600;700&family=DM+Sans:wght@400;500;700&display=swap');
:root{--navy:#0A1A3C;--navy2:#10306B;--blue:#1E6BFF;--cyan:#22D3EE;--ink:#0B1F44;--muted:#5B6B8C;}
html,body,[data-testid="stAppViewContainer"],[data-testid="stMarkdownContainer"],label,input,textarea{font-family:'DM Sans',system-ui,sans-serif;color:var(--ink);}
h1,h2,h3,h4{font-family:'Sora','DM Sans',sans-serif!important;color:var(--ink);letter-spacing:-.015em;}
[data-testid="stAppViewContainer"]{background:radial-gradient(900px 420px at 88% -8%,rgba(34,211,238,.20),transparent 60%),linear-gradient(160deg,#fff 0%,#EAF4FF 52%,#D4E9FF 100%);}
[data-testid="stHeader"]{background:transparent;}
#MainMenu,footer,[data-testid="stAppDeployButton"]{visibility:hidden;display:none;}
.block-container{padding-top:1.2rem;padding-bottom:3rem;max-width:1320px;}

/* sidebar */
[data-testid="stSidebar"]{background:linear-gradient(185deg,#071433 0%,#0A1A3C 55%,#10306B 100%);border-right:1px solid rgba(255,255,255,.06);}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,[data-testid="stSidebar"] label{color:#B8CBEE;}
[data-testid="stSidebar"] .stButton>button,[data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-secondary"]{width:100%;justify-content:flex-start;gap:.7rem;border:0;border-radius:14px;padding:.7rem 1rem;background:transparent;box-shadow:none;transition:background .2s;}
[data-testid="stSidebar"] .stButton>button p{color:#C9D8F5;font-weight:500;font-size:.98rem;}
[data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-secondary"]:hover,[data-testid="stSidebar"] .stButton>button:hover{background:rgba(34,211,238,.10);}
[data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-primary"]{background:linear-gradient(90deg,rgba(34,211,238,.22),rgba(30,107,255,.10));box-shadow:inset 3px 0 0 var(--cyan);}
[data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-primary"] p{color:#fff;font-weight:700;}
[data-testid="stSidebar"] .stButton>button>div{justify-content:flex-start;width:100%;}
[data-testid="stSidebar"] .stButton>button [data-testid="stIconMaterial"]{color:#7FA6E8;}
[data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"]{color:#22D3EE;}
.brand-block{display:flex;align-items:center;gap:.8rem;padding:.4rem .4rem 1.2rem;}
.brand-block img{width:46px;height:46px;border-radius:12px;box-shadow:0 6px 18px rgba(34,211,238,.35);}
.brand-name{font-family:'Sora',sans-serif;font-weight:700;font-size:1.18rem;letter-spacing:.06em;color:#fff;line-height:1.1;}
.brand-sub{font-size:.72rem;color:#7FA6E8;letter-spacing:.04em;}
.side-note{margin-top:1.4rem;padding:.9rem 1rem;border-radius:14px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.08);font-size:.82rem;color:#9DB6E3;}

/* glass surfaces */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]){border-radius:20px;}
div[data-testid="stVerticalBlockBorderWrapper"]{background:rgba(255,255,255,.62);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.85)!important;box-shadow:0 12px 32px rgba(15,37,82,.10);}
[data-testid="stForm"]{background:rgba(255,255,255,.66);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.85);border-radius:22px;box-shadow:0 12px 32px rgba(15,37,82,.10);padding:1.6rem;}
.st-key-hero div[data-testid="stVerticalBlockBorderWrapper"],.st-key-hero{background:none;}
.st-key-hero{background:linear-gradient(120deg,#071433 0%,#0F2A66 55%,#1E6BFF 130%);border-radius:28px;padding:2.2rem 2.6rem;box-shadow:0 22px 50px rgba(10,26,60,.35);overflow:hidden;position:relative;}
.st-key-hero:before{content:"";position:absolute;right:-90px;top:-90px;width:380px;height:380px;border-radius:50%;background:radial-gradient(circle,rgba(34,211,238,.35),transparent 65%);}
.hero-title{font-family:'Sora',sans-serif;font-weight:700;font-size:2.6rem;line-height:1.1;color:#fff;margin:.2rem 0 .8rem;letter-spacing:-.02em;}
.hero-sub{color:#BBD2F7;font-size:1.1rem;max-width:30rem;margin-bottom:1.2rem;}
.hero-chip{display:inline-block;padding:.3rem .8rem;border-radius:999px;background:rgba(34,211,238,.16);color:#7EE8F8;font-size:.8rem;border:1px solid rgba(34,211,238,.35);}
.hero-note{color:#8FAEDF;font-size:.8rem;margin-top:.8rem;}

/* buttons */
.stButton>button[data-testid="stBaseButton-primary"],.stFormSubmitButton>button[data-testid="stBaseButton-primaryFormSubmit"]{background:linear-gradient(90deg,#1E6BFF,#22D3EE);color:#fff;border:0;border-radius:12px;font-weight:700;padding:.6rem 1.4rem;box-shadow:0 8px 22px rgba(30,107,255,.35);}
.stButton>button[data-testid="stBaseButton-primary"] p,.stFormSubmitButton>button p{color:#fff;}
.stButton>button[data-testid="stBaseButton-secondary"]{border-radius:12px;border:1px solid rgba(30,107,255,.25);background:rgba(255,255,255,.7);}
.st-key-hero .stButton>button{padding:.85rem 2rem;font-size:1.05rem;}

/* KPI cards */
.kpi{display:flex;gap:1rem;align-items:center;padding:1.15rem 1.2rem;border-radius:20px;background:rgba(255,255,255,.7);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.9);box-shadow:0 12px 30px rgba(15,37,82,.10);height:100%;min-height:128px;}
.kpi-ic{flex:0 0 auto;width:48px;height:48px;border-radius:14px;display:flex;align-items:center;justify-content:center;color:#fff;background:linear-gradient(135deg,#1E6BFF,#22D3EE);box-shadow:0 8px 18px rgba(30,107,255,.3);}
.kpi-label{font-size:.82rem;color:var(--muted);font-weight:500;}
.kpi-value{font-family:'Sora',sans-serif;font-size:1.55rem;font-weight:700;color:var(--ink);line-height:1.2;}
.kpi-sub{font-size:.78rem;color:#7A8AAB;}
.page-head h2{margin:0;font-size:1.7rem;}
.page-head p{margin:.15rem 0 1.1rem;color:var(--muted);}
.disclaimer{border-left:4px solid var(--cyan);background:rgba(34,211,238,.10);padding:.8rem 1rem;border-radius:10px;font-size:.88rem;color:#16345F;margin:.8rem 0;}
.section-title{font-family:'Sora',sans-serif;font-weight:600;font-size:1.05rem;margin:.2rem 0 .5rem;}
.pill{display:inline-block;padding:.15rem .65rem;border-radius:999px;font-size:.75rem;font-weight:600;}
.pill-ref{background:#E3EEFF;color:#1E56C9;} .pill-user{background:#DDF8FC;color:#0A7C93;}
.detail-row{display:flex;justify-content:space-between;padding:.45rem 0;border-bottom:1px dashed rgba(30,107,255,.18);font-size:.93rem;}
.detail-row span:first-child{color:var(--muted);}
"""


def inject_css() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def sidebar_brand() -> None:
    logo = _b64(ensure_logo())
    st.markdown(f'<div class="brand-block"><img alt="logo" src="data:image/png;base64,{logo}"/>'
                f'<div><div class="brand-name">{APP_NAME}</div><div class="brand-sub">Resale intelligence</div></div></div>',
                unsafe_allow_html=True)
