"""ShadowFleet app: matched human crash baselines for autonomous trucking.

Run locally from the repo root:
    python3 -m streamlit run app/app.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
sys.path.insert(0, str(ROOT / "src"))
from day4_proof import miles_to_prove, prob_safer, zero_event_miles  # noqa: E402
from target_check import check as target_check  # noqa: E402
import safety_case  # noqa: E402

# palette: neutral ink + one accent, in the spirit of waabi.ai (warm greys, near-black, hot pink)
BLUE, ORANGE = "#2b2827", "#ff2c6b"          # names kept from the first version: BLUE = neutral, ORANGE = accent
INK, INK2, GRID = "#191818", "#6b6663", "#ebe8e4"
MUTED = "#7a7572"
SEQ = ["#f9b6c9", "#f590ad", "#f06690", "#e83e74", "#cc2459", "#a01744", "#6e0d2f"]
FONT = "Overpass, 'Helvetica Neue', Arial, sans-serif"

st.set_page_config(page_title="ShadowFleet", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Overpass:wght@400;500;600;700;800&family=Overpass+Mono:wght@400;600&family=Caveat:wght@600&display=swap');
:root {--paper: #f5f2ea; --ink: #1d1c1a; --ink2: #5f5b55; --line: #d9d3c4; --pink: #ff2c6b; --green: #1e6b41;
       --shield-blue: #1d4f9a; --shield-red: #c8102e; --asphalt: #2c2b29; --lane: #f2b705;}
html, body, [class*="css"], .stMarkdown, .stText, p, li, label, input, button, .sf-note, .sf-callout, .sf-top,
.sf-sign, .hero-sub {font-family: 'Overpass', 'Helvetica Neue', Arial, sans-serif;}
.stApp {background-color: var(--paper);
    background-image: radial-gradient(#d8d1bf 1px, transparent 1.2px); background-size: 22px 22px;}
.block-container {max-width: 1100px; padding-top: 3rem; padding-bottom: 4rem;}
h1, h2, h3 {font-family: 'Overpass', 'Helvetica Neue', Arial, sans-serif !important; font-weight: 800 !important;
    letter-spacing: -0.015em; color: var(--ink);}
h2 {font-size: 1.85rem !important; margin-top: 0 !important; padding-top: .2rem !important;}
h3 {font-size: 1.25rem !important; font-weight: 700 !important;}

/* header */
.sf-top {display: flex; gap: 1.4rem; align-items: flex-start;}
.sf-top svg {flex: 0 0 auto; margin-top: .3rem; filter: drop-shadow(0 2px 0 rgba(0,0,0,.12));}
.sf-name {font-family: 'Overpass Mono', monospace; font-size: .85rem; color: var(--ink2); letter-spacing: .02em;}
.sf-name b {color: var(--ink); font-family: 'Overpass', sans-serif; font-weight: 800; font-size: 1rem; letter-spacing: 0;}
.sf-title {font-size: 2.9rem; line-height: 1.05; font-weight: 800; color: var(--ink); margin: .35rem 0 .7rem; letter-spacing: -0.02em;}
.sf-lede {color: var(--ink2); font-size: 1.12rem; max-width: 44rem; line-height: 1.55;}
.sf-road {height: 22px; background: var(--asphalt); border-radius: 3px; margin: 1.5rem 0 .9rem; position: relative; overflow: hidden;}
.sf-road::after {content: ""; position: absolute; left: 0; right: 0; top: 10px; height: 3px;
    background: repeating-linear-gradient(90deg, var(--lane) 0 34px, transparent 34px 60px);}
.sf-meta {font-family: 'Overpass Mono', monospace; color: var(--ink2); font-size: .82rem;}
.sf-meta b {color: var(--ink); font-weight: 600;}
.sf-namerow {display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: .4rem 1rem;}
.sf-links {font-size: .9rem;}
.sf-dot {margin: 0 .45rem; color: var(--ink2);}
.sf-author {font-family: inherit;}
.sf-by {display: flex; justify-content: space-between; flex-wrap: wrap; gap: .5rem; margin-top: .45rem; font-size: .95rem; color: var(--ink);}
.sf-by b {font-weight: 700;}
.sf-links a {color: var(--ink) !important; font-weight: 600; text-decoration: underline; text-decoration-color: var(--pink);
    text-decoration-thickness: 2px; text-underline-offset: 3px;}
.sf-disc {color: var(--ink2); font-size: .78rem; margin: .35rem 0 1.3rem;}

/* benchmark signs */
.sf-sign {background: #fff; border-radius: 12px; padding: .5rem; margin: .5rem 0 .4rem; box-shadow: 0 2px 0 rgba(0,0,0,.08);}
.sf-sign-in {border: 3px solid var(--ink); border-radius: 8px; padding: .8rem 1rem .9rem; text-align: center; min-height: 9.2rem;}
.sf-sign-label {font-weight: 800; font-size: .95rem; letter-spacing: .04em; text-transform: uppercase; line-height: 1.15;}
.sf-sign-num {font-weight: 800; font-size: 3rem; line-height: 1.05; margin: .2rem 0 .1rem; letter-spacing: -0.02em;}
.sf-sign-unit {font-size: .78rem; color: var(--ink2); line-height: 1.3;}
.sf-sign.waabi .sf-sign-in {border-color: var(--pink);}
.sf-sign.waabi .sf-sign-num, .sf-sign.waabi .sf-sign-label {color: var(--pink);}

.hero {font-weight: 800; font-size: 2.5rem; line-height: 1.05; color: var(--ink); letter-spacing: -0.02em; margin-top: .3rem;}
.hero-sub {color: var(--ink2); font-size: .95rem; margin: .25rem 0 .9rem; line-height: 1.45;}
.hero-sub b {color: var(--ink); font-weight: 700;}
/* mile markers for sections */
.sf-gap {height: 2rem;}
.sf-mile {display: inline-flex; flex-direction: column; align-items: center; background: var(--green); color: #fff;
    border: 2px solid #fff; outline: 2px solid var(--green); border-radius: 5px; padding: .15rem .45rem .2rem; margin-bottom: .5rem;
    line-height: 1;}
.sf-mile span {font-size: .55rem; font-weight: 700; letter-spacing: .12em;}
.sf-mile b {font-size: 1.15rem; font-weight: 800;}

/* tabs: green guide-sign style */
.stTabs [role="tablist"] {flex-wrap: wrap !important; gap: .45rem !important; border-bottom: none !important;
    box-shadow: none !important; background: transparent !important; overflow: visible !important;}
.stTabs [role="tablist"]::after, .stTabs [role="tablist"]::before, .stTabs [role="tab"]::after, .stTabs [role="tab"]::before,
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"], .stTabs .react-aria-SelectionIndicator {display: none !important;}
.stTabs [role="tab"] {background: #fff !important; border-radius: 6px !important; padding: .55rem 1rem !important;
    height: auto !important; border: 2px solid var(--ink) !important; color: var(--ink) !important; box-shadow: 0 2px 0 rgba(0,0,0,.08) !important;
    margin: 0 !important; transition: background .12s ease;}
.stTabs [role="tab"] p {font-size: 1rem !important; font-weight: 700 !important; color: inherit !important;}
.stTabs [role="tab"]:hover {background: #eef5f0 !important;}
.stTabs [role="tab"][aria-selected="true"] {background: var(--green) !important; color: #fff !important; border-color: var(--green) !important;}
.stTabs [role="tabpanel"] {padding-top: .4rem;}

/* section navigation (pills) */
.st-key-nav [data-testid="stButtonGroup"] {flex-wrap: wrap; gap: .45rem;}
.st-key-nav button {background: #fff !important; border: 2px solid var(--ink) !important; border-radius: 6px !important;
    padding: .5rem 1rem !important; min-height: 0 !important; box-shadow: 0 2px 0 rgba(0,0,0,.12) !important;
    transition: transform .1s ease, background .12s ease; color: var(--ink) !important;}
.st-key-nav button p {font-size: 1rem !important; font-weight: 700 !important; color: inherit !important;}
.st-key-nav button:hover {transform: translateY(-2px); background: #eef5f0 !important;}
.st-key-nav button[aria-checked="true"], .st-key-nav button[kind="pillsActive"] {background: var(--green) !important;
    border-color: var(--green) !important; color: #fff !important;}
.sf-try {font-weight: 800; font-size: 1.15rem; margin: 1.6rem 0 .5rem;}
[class*="st-key-jump_"] {background: #fff; border: 2px solid var(--ink); border-radius: 8px; padding: 1rem 1.1rem .9rem;
    box-shadow: 0 3px 0 rgba(0,0,0,.12); transition: transform .12s ease, border-color .12s ease; height: 100%;}
[class*="st-key-jump_"]:hover {transform: translateY(-3px); border-color: var(--pink);}
.sf-jump-t {font-weight: 800; font-size: 1.08rem; line-height: 1.25;}
.sf-jump-b {color: var(--ink2); font-size: .92rem; line-height: 1.4; margin: .35rem 0 .7rem; min-height: 2.6rem;}
[class*="st-key-btn_"] button {background: var(--pink) !important; border: none !important; color: #fff !important; border-radius: 6px !important;}
[class*="st-key-btn_"] button p {font-weight: 700 !important; color: #fff !important;}
[class*="st-key-btn_"] button:hover {background: #e0195a !important;}

/* notes, callouts, cards */
.sf-note {background: #fffdf7; border: 1px solid var(--line); border-radius: 4px; padding: 1.2rem 1.4rem 1rem; margin: 1rem 0 .4rem;
    line-height: 1.6; font-size: 1.02rem; color: var(--ink); box-shadow: 2px 3px 0 rgba(0,0,0,.05);
    background-image: repeating-linear-gradient(transparent 0 calc(1.6em - 1px), #f1ebdc calc(1.6em - 1px) 1.6em);
    background-position: 0 3.1rem;}
.sf-note h4 {font-family: 'Overpass', sans-serif; font-weight: 800; font-size: 1.15rem; margin: 0 0 .5rem; padding: 0;}
.sf-note .sig {font-family: 'Caveat', cursive; color: var(--pink); font-size: 1.9rem; margin-top: .2rem; line-height: 1;}
.sf-callout {background: #fff; border-left: 4px solid var(--pink); border-radius: 3px; padding: .85rem 1.1rem; color: var(--ink);
    margin: .4rem 0 .8rem; font-size: 1rem; line-height: 1.55;}
[class*="st-key-card"] {background: #fff; border: 1px solid var(--line); border-radius: 6px; padding: 1.2rem 1.4rem 1rem;}
[class*="st-key-card"] [data-testid="stAlert"] {margin-bottom: .4rem;}
[data-testid="stPlotlyChart"] {background: #fff; border: 1px solid var(--line); border-radius: 6px; padding: .5rem .3rem;}
[data-testid="stExpander"] details {background: #fff; border-radius: 6px; border: 1px solid var(--line);}
[data-testid="stDataFrame"] {background: #fff; border-radius: 6px;}
div[data-baseweb="select"] > div, [data-testid="stNumberInput"] input {background: #fff;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color: #57534d !important; opacity: 1 !important;}
.stMarkdown a, [data-testid="stMarkdownContainer"] a {color: var(--ink) !important; text-decoration-color: var(--pink) !important;
    text-decoration-thickness: 2px; text-underline-offset: 3px;}
.sf-sig-inline {font-family: 'Caveat', cursive; color: var(--pink); font-size: 1.6rem;}
@media (max-width: 800px) {.sf-title {font-size: 2.2rem;} .sf-top svg {width: 52px; height: 56px;}}
</style>
""", unsafe_allow_html=True)


def section(num, title):
    st.markdown(f'<div class="sf-gap"></div><div class="sf-mile"><span>MILE</span><b>{num}</b></div>', unsafe_allow_html=True)
    st.header(title, anchor=False)


def shield(number):
    return f"""<svg width="72" height="78" viewBox="0 0 100 108" aria-label="Interstate {number}">
  <defs><clipPath id="sh"><path d="M50 6 C36 12 20 11 9 6 C3 34 8 70 50 102 C92 70 97 34 91 6 C80 11 64 12 50 6Z"/></clipPath></defs>
  <path d="M50 6 C36 12 20 11 9 6 C3 34 8 70 50 102 C92 70 97 34 91 6 C80 11 64 12 50 6Z" fill="#1d4f9a"/>
  <rect x="0" y="0" width="100" height="31" fill="#c8102e" clip-path="url(#sh)"/>
  <rect x="0" y="31" width="100" height="3" fill="#fff" clip-path="url(#sh)"/>
  <text x="50" y="25" text-anchor="middle" fill="#fff" font-family="Overpass, Arial" font-weight="800" font-size="11" letter-spacing="1">INTERSTATE</text>
  <text x="50" y="76" text-anchor="middle" fill="#fff" font-family="Overpass, Arial" font-weight="800" font-size="40">{number}</text>
  <path d="M50 6 C36 12 20 11 9 6 C3 34 8 70 50 102 C92 70 97 34 91 6 C80 11 64 12 50 6Z" fill="none" stroke="#fff" stroke-width="3"/>
</svg>"""


hero_slot = st.empty()
HIGHWAYS = {"I-45 Dallas-Houston": ("I-45", OUT), "I-10 Houston-San Antonio": ("I-10", OUT / "i10")}
ctrl_l, ctrl_r = st.columns([1.3, 1])
hw_name = ctrl_l.segmented_control("Highway", list(HIGHWAYS), default="I-45 Dallas-Houston",
                               help="Same pipeline on both corridors. I-45 is Waabi's Dallas-Houston lane.") \
    or "I-45 Dallas-Houston"
HW, OUT_C = HIGHWAYS[hw_name]
IS_I45 = HW == "I-45"


@st.cache_data
def load(out_dir):
    d = {n: pd.read_csv(out_dir / f"{n}.csv") for n in
         ["bias_finding", "segments", "where_to_prove", "sensitivity", "benchmark_severity",
          "benchmark_unimpaired", "public_miles_check", "condition_rates", "eb_sites", "eb_validation",
          "measured_exposure", "measured_bias_check", "measured_condition_rates", "severity_metrics",
          "severity_calibration", "severity_importance", "scenario_priorities", "miles_to_prove"]}
    return d


D = load(OUT_C)
bias = D["bias_finding"].set_index("metric")
A_KEY, S_KEY = "any crash (per M truck-miles)", "serious or fatal (per 100M)"
BENCH = {
    "any crash": {"unit": 1e6, "label": "per million truck-miles",
                  "naive": bias.loc[A_KEY, "A_naive_all_conditions"],
                  "matched": bias.loc[A_KEY, "B_matched_daylight_rural"],
                  "matched + unimpaired": bias.loc[A_KEY, "B_matched_and_unimpaired"]},
    "serious or fatal": {"unit": 1e8, "label": "per 100 million truck-miles",
                         "naive": bias.loc[S_KEY, "A_naive_all_conditions"],
                         "matched": bias.loc[S_KEY, "B_matched_daylight_rural"],
                         "matched + unimpaired": bias.loc[S_KEY, "B_matched_and_unimpaired"]},
}
BENCH_NAMES = {"naive": "All human truck driving on the corridor",
               "matched": "Humans in the same conditions (daylight, rural)",
               "matched + unimpaired": "Same conditions, unimpaired truck drivers only"}


def fmt_miles(m):
    if not np.isfinite(m):
        return "more than 10 trillion"
    for div, s in [(1e9, " billion"), (1e6, " million"), (1e3, ",000")]:
        if m >= div:
            v = m / div
            return (f"{v:,.1f}{s}" if s != ",000" else f"{v:,.0f}{s}")
    return f"{m:,.0f}"


def style(fig, h=360):
    fig.update_layout(height=h, margin=dict(l=14, r=14, t=14, b=10), plot_bgcolor="white",
                      paper_bgcolor="white", font=dict(color=INK, size=13, family=FONT),
                      legend=dict(orientation="h", y=1.08, x=0, font=dict(color=INK2)),
                      hoverlabel=dict(bgcolor="white", font_color=INK))
    fig.update_xaxes(gridcolor=GRID, linecolor=GRID, tickfont=dict(color=INK2), zeroline=False)
    fig.update_yaxes(gridcolor=GRID, linecolor=GRID, tickfont=dict(color=INK2), zeroline=False)
    return fig


# ---------------------------------------------------------------- header
_sev = D["benchmark_severity"].set_index("group").loc["any crash"]
hero_slot.markdown(f"""
<div class="sf-top">
  {shield(HW.split("-")[1])}
  <div>
    <div class="sf-namerow">
      <div class="sf-name"><b>ShadowFleet</b> · field notes on human truck crash risk · by <b class="sf-author">Lalithya Raavi</b></div>
      <div class="sf-links"><a href="https://github.com/lalithyaraavi/shadowfleet" target="_blank">GitHub</a><span class="sf-dot">·</span><a href="https://linkedin.com/in/lalithyaraavi" target="_blank">LinkedIn</a><span class="sf-dot">·</span><a href="https://lalithya-website.vercel.app" target="_blank">Portfolio</a></div>
    </div>
    <div class="sf-title">How safe is a human truck driver on <span style="white-space:nowrap">{HW}?</span></div>
    <div class="sf-lede">And what would it take for a driverless truck to show it's safer? I wanted an actual number
    for Waabi's safety bar on a real road, so I built one from public Texas crash records and traffic counts.</div>
  </div>
</div>
<div class="sf-road"></div>
<div class="sf-meta"><b>{hw_name}</b> · 2016-2025 · <b>{_sev['truck_miles_millions'] / 1000:.1f} billion</b> truck-miles ·
<b>{int(_sev['crashes']):,}</b> crashes</div>
<div style="height:1.1rem"></div>""", unsafe_allow_html=True)

outcome = ctrl_r.radio("Outcome", ["serious or fatal", "any crash"], horizontal=True,
                       help="Serious or fatal = KABCO K or A. Any crash = every police-reported crash with a commercial vehicle involved.")
B = BENCH[outcome]

c1, c2, c3 = st.columns(3)
SIGN_LABELS = {"naive": "All human driving", "matched": "Same conditions", "matched + unimpaired": "Waabi's bar"}
SIGN_NOTES = {"naive": "everyone on the corridor", "matched": "daylight, rural", "matched + unimpaired": "same conditions, unimpaired drivers"}
for col, key in zip([c1, c2, c3], ["naive", "matched", "matched + unimpaired"]):
    cls = " waabi" if key == "matched + unimpaired" else ""
    col.markdown(f'<div class="sf-sign{cls}"><div class="sf-sign-in"><div class="sf-sign-label">{SIGN_LABELS[key]}</div>'
                 f'<div class="sf-sign-num">{B[key]:.2f}</div><div class="sf-sign-unit">{outcome} {B["label"]}<br>'
                 f'{SIGN_NOTES[key]}</div></div></div>', unsafe_allow_html=True)


keys = ["naive", "matched", "matched + unimpaired"]

# ---------------------------------------------------------------- navigation (shareable: ?section=crash-map)
SECTIONS = ["Overview", "Crash map", "Proving it", "Safety gaps", "Safety case", "Robustness", "Notes"]
SLUG = {sname: sname.lower().replace(" ", "-") for sname in SECTIONS}
if "nav" not in st.session_state:
    _qp = st.query_params.get("section", "overview")
    st.session_state.nav = next((k for k, v in SLUG.items() if v == _qp), "Overview")
if st.session_state.get("nav") is None:
    st.session_state.nav = st.session_state.get("_last_nav", "Overview")


def jump_to(section_name):
    st.session_state.nav = section_name


st.markdown('<div style="height:1.2rem"></div>', unsafe_allow_html=True)
nav = st.pills("Sections", SECTIONS, key="nav", label_visibility="collapsed") or "Overview"
st.session_state._last_nav = nav
if st.query_params.get("section") != SLUG[nav]:
    st.query_params["section"] = SLUG[nav]

if nav == "Overview":
    # ---------------------------------------------------------------- why
    st.markdown("""
    <div class="sf-note">
      <h4>Why I built this</h4>
      I applied to Waabi's Safety Methodologies co-op, and one line in their safety self-assessment stuck with me: the
      goal is to be "at least as safe as a licensed and unimpaired human driver." I kept wondering what that means as an
      actual number. Safe compared to which drivers, on which roads, at what time of day? So I pulled ten years of Texas
      crash records for Waabi's Dallas to Houston lane and tried to answer it properly.
      <div class="sig">Lalithya</div>
    </div>""", unsafe_allow_html=True)

    st.markdown('<div class="sf-try">Try it yourself</div>', unsafe_allow_html=True)
    j1, j2, j3 = st.columns(3)
    for col, (target, title, blurb) in zip([j1, j2, j3], [
            ("Proving it", "How many miles to prove it?", "Drag the sliders and see how long a fleet would need to drive."),
            ("Crash map", "Where do truck crashes happen?", f"Every 2-mile stretch of {HW}, coloured by crash rate. Hover any dot."),
            ("Safety case", "What's left to prove?", "The full safety argument, with the gaps only Waabi's own data can fill.")]):
        with col.container(key=f"jump_{SLUG[target]}"):
            st.markdown(f'<div class="sf-jump-t">{title}</div><div class="sf-jump-b">{blurb}</div>', unsafe_allow_html=True)
            st.button(f"Open {target}  →", key=f"btn_{SLUG[target]}", on_click=jump_to, args=(target,), width="stretch")

    # ---------------------------------------------------------------- the trap
    section(1, "Which human benchmark to compare against")
    gap = bias.loc[S_KEY if outcome == "serious or fatal" else A_KEY]
    st.write(
        f"A first driverless deployment usually runs in easy conditions. Comparing it to **all** human driving "
        f"overstates human {outcome} risk by about **{gap['naive_overstates_human_risk_by_pct']:.0f}%** "
        f"(95% interval {gap['gap_ci_low_pct']:.0f}-{gap['gap_ci_high_pct']:.0f}%). "
        f"Waabi's stated bar, *\"at least as safe as a licensed and unimpaired human driver\"* in the same "
        f"operating domain, is the pink sign above.")
    st.caption("Matched benchmark: crashes on rural road segments ÷ truck-miles on those segments, times the daylight share "
               "of rural crash risk. Unimpaired: crashes where the truck driver was impaired (alcohol, drugs, fatigue, "
               "medication, illness) removed.")
    mb = D["measured_bias_check"].set_index("metric").loc[S_KEY if outcome == "serious or fatal" else A_KEY]
    st.markdown(f'<div class="sf-callout">' + f"Checked with measured exposure (sun position x hourly truck counts, instead of estimating daylight miles "
            f"from crash records): the naive benchmark overstates human {outcome} risk by "
            f"<b>{mb['naive_overstates_by_pct_measured']:.0f}%</b>, a bit more than the crash-based estimate, so the main result holds." + "</div>",
            unsafe_allow_html=True)


if nav == "Crash map":
    # ---------------------------------------------------------------- map
    section(2, "Crash rates along the road")
    view = st.radio("Show", ["Empirical Bayes estimate", "raw crash rate"], horizontal=True,
                    help="Empirical Bayes blends each stretch's own history with what's typical for similar roads, "
                         "so a few unlucky years don't make a stretch look dangerous.")
    seg = D["eb_sites"].dropna(subset=["lat", "lon"]).copy()
    yk = "ka" if outcome == "serious or fatal" else "crashes"
    mcol = f"{yk}_eb_rate" if view.startswith("Empirical") else f"{yk}_raw_rate"
    seg = seg[seg["truck_miles_m"] > 5]
    fig = go.Figure(go.Scattermap(
        lat=seg["lat"], lon=seg["lon"], mode="markers",
        marker=dict(size=np.clip(np.sqrt(seg["truck_miles_m"]) * 1.6, 8, 22), color=seg[mcol],
                    colorscale=[[i / (len(SEQ) - 1), c] for i, c in enumerate(SEQ)],
                    colorbar=dict(title=dict(text=B["label"].replace(" truck-miles", ""), side="right"), thickness=10)),
        customdata=np.stack([seg["county"], seg["c_sec"], seg["bmp"].round(1), seg["emp"].round(1),
                             seg["crashes"].astype(int), seg["ka"].astype(int), seg["truck_miles_m"].round(0),
                             seg[mcol].round(2), seg["area"]], axis=1),
        hovertemplate="<b>%{customdata[0]} County</b> · section %{customdata[1]}, mile %{customdata[2]}-%{customdata[3]}<br>"
                      "%{customdata[8]}<br>%{customdata[4]} crashes, %{customdata[5]} serious/fatal<br>"
                      "%{customdata[6]}M truck-miles<br><b>%{customdata[7]}</b> " + B["label"] + "<extra></extra>"))
    fig.update_layout(map=dict(style="carto-positron", center=dict(lat=float(seg["lat"].mean()), lon=float(seg["lon"].mean())),
                               zoom=5.6 if IS_I45 else 6.2),
                      height=520, margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(fig, width="stretch")
    v = D["eb_validation"]
    vk = v[v["outcome"] == ("ka" if outcome == "serious or fatal" else "crashes")].set_index("method")
    raw_e = vk.loc["raw rate (early years)", "mean_abs_error_predicting_later_counts"]
    eb_e = vk.loc["Empirical Bayes (early years)", "mean_abs_error_predicting_later_counts"]
    _sg = D["segments"].assign(r=D["segments"]["area"].eq("rural")).groupby("r")[["crashes", "ka", "truck_miles_m"]].sum()
    _ratio = (_sg.loc[False, "crashes"] / _sg.loc[False, "truck_miles_m"]) / (_sg.loc[True, "crashes"] / _sg.loc[True, "truck_miles_m"])
    _rural_sev = _sg.loc[True, "ka"] / _sg.loc[True, "crashes"] > _sg.loc[False, "ka"] / _sg.loc[False, "crashes"]
    st.caption(f"Each dot is a ~2-mile stretch of {HW} main lanes (dot size = truck-miles). Urban stretches crash about "
               f"{_ratio:.0f}x as often per truck-mile as rural ones"
               f"{', but rural crashes are more often serious' if _rural_sev else ''}. "
               f"Out-of-time check: ranking stretches on 2016-2020 and predicting 2021-2025 {outcome} counts, Empirical Bayes "
               f"cut the average error from {raw_e:.2f} to {eb_e:.2f} crashes per stretch ({(1 - eb_e / raw_e):.0%} lower).")


if nav == "Proving it":
    # ---------------------------------------------------------------- proving it
    section(3, "Miles needed to prove it")
    l, r = st.columns([1, 2], gap="large")
    r = r.container(key="card_proof")
    with l:
        bench_key = st.selectbox("Compare against", keys, index=2, format_func=lambda k: BENCH_NAMES[k])
        better = st.slider("How much safer the AV truly is", 5, 60, 20, step=5, format="%d%%") / 100
        fleet = st.slider("Driverless trucks", 10, 2000, 100, step=10)
        per_truck = st.slider("Miles per truck per year", 50_000, 200_000, 100_000, step=10_000, format="%d")
    rate = B[bench_key] / B["unit"]
    m_needed = miles_to_prove(rate, better)
    zero_m = zero_event_miles(rate)
    per_year = fleet * per_truck
    with r:
        st.markdown(f'<div class="hero">{fmt_miles(m_needed)} miles</div>'
                    f'<div class="hero-sub">to show the AV is {better:.0%} safer than this benchmark on {outcome} '
                    f'(80% chance, one-sided 5% test)</div>', unsafe_allow_html=True)
        yrs = m_needed / per_year
        st.markdown(f'<div class="hero" style="margin-top:1rem">{yrs:,.1f} years</div>'
                    f'<div class="hero-sub">for {fleet:,} trucks driving {per_truck:,} miles a year '
                    f'({fmt_miles(per_year)} miles a year)</div>', unsafe_allow_html=True)
        st.write(f"Even with **zero** {outcome} events, the fleet needs **{fmt_miles(zero_m)} miles** before "
                 f"\"no safer than humans\" can be ruled out ({zero_m / per_year:,.1f} years at this pace).")

    st.subheader("What happens with the wrong benchmark")
    truth = st.radio("Suppose the AV is truly…", ["as safe as matched humans", "20% safer than matched humans"],
                     horizontal=True)
    av_rate = BENCH[outcome]["matched"] / B["unit"] * (1.0 if truth.startswith("as") else 0.8)
    miles = np.geomspace(1e4, 1e10, 241)
    fig = go.Figure()
    for k, colr, name in [("naive", BLUE, "Judged against all human driving"),
                          ("matched", ORANGE, "Judged against matched humans")]:
        fig.add_scatter(x=miles, y=prob_safer(av_rate, BENCH[outcome][k] / B["unit"], miles), mode="lines",
                        line=dict(color=colr, width=2), name=name,
                        hovertemplate="%{x:,.0f} miles<br>%{y:.0%} confident the AV is safer<extra>" + name + "</extra>")
    fig.add_hline(y=0.95, line=dict(color=INK2, width=1, dash="dot"),
                  annotation_text="95% confident", annotation_font_color=INK2, annotation_position="top left")
    fig.update_xaxes(type="log", title="driverless miles", title_font=dict(color=INK2))
    fig.update_yaxes(range=[0, 1.02], tickformat=".0%", title="confidence AV is safer", title_font=dict(color=INK2))
    fig.update_layout(hovermode="x unified")
    st.plotly_chart(style(fig, 380), width="stretch")
    st.caption("Bayesian: AV rate ~ Gamma(0.5 + events, miles), with events at their expected count. An AV that is only "
               "as safe as the humans it replaces looks almost certainly safer if it is compared to all human driving.")

    # ---------------------------------------------------------------- target checker
    section(4, "Checking an AV fleet's record")
    st.write("Enter a fleet's driverless miles and crash count. The check uses an exact one-sided Poisson test: it passes "
             "only if the 95% upper bound on the AV's crash rate sits below the target.")
    l, r = st.columns([1, 2], gap="large")
    r = r.container(key="card_check")
    with l:
        t_out = st.radio("Crash level", ["serious or fatal", "any crash"], horizontal=True, key="t_out")
        t_bench = st.selectbox("Human benchmark", keys, index=2, format_func=lambda k: BENCH_NAMES[k], key="t_bench")
        t_better = st.slider("Target: AV safer by", 0, 50, 0, step=5, format="%d%%", key="t_better",
                             help="0% = at least as safe as the benchmark, which is Waabi's stated bar.") / 100
        t_miles = st.number_input("Driverless miles", min_value=1_000.0, value=50_000_000.0, step=1_000_000.0,
                                  format="%.0f")
        t_events = st.number_input(f"{t_out.capitalize()} crashes in those miles", min_value=0, value=0, step=1)
    TB = BENCH[t_out]
    res = target_check(t_miles, int(t_events), TB[t_bench] / TB["unit"], t_better)
    with r:
        good = res.verdict.startswith("meets")
        bad = res.verdict.startswith("worse")
        (st.success if good else st.error if bad else st.warning)(f"**{res.verdict.capitalize()}**")
        u = TB["unit"]
        st.markdown(
            f"- Target: **{res.target_rate * u:.2f}** {TB['label']}\n"
            f"- AV so far: **{res.av_rate * u:.2f}** (95% upper bound **{res.av_rate_high * u:.2f}**)\n"
            f"- A fleet exactly at the target would have **{res.expected_at_target:.2f}** {t_out} crashes in "
            f"{fmt_miles(t_miles)} miles; p = **{res.p_value:.3f}**\n"
            f"- Probability the AV's true rate is below the target: **{res.prob_below_target:.0%}**")
        if not good:
            st.write(f"With no more {t_out} crashes, it needs **{fmt_miles(res.more_miles_if_no_events)}** more miles "
                     f"to meet the target.")
    st.caption("Benchmark treated as known (its own uncertainty is in the Robustness tab). Jeffreys prior for the probability.")

    # ---------------------------------------------------------------- where first
    section(5, "Where evidence builds fastest")
    w = D["where_to_prove"]
    w = w[w["outcome"] == outcome].copy()
    w["cell"] = w["area"].str.capitalize() + ", " + w["light"]
    w = w.sort_values("miles_to_prove_20pct")
    fig = go.Figure(go.Bar(
        y=w["cell"], x=w["miles_to_prove_20pct"] / 1e6, orientation="h", marker_color=BLUE, marker_line_width=0,
        width=0.5, text=[fmt_miles(v) for v in w["miles_to_prove_20pct"]], textposition="outside",
        textfont=dict(color=INK), customdata=np.stack([w["human_rate"].round(2), w["share_of_truck_miles"]], axis=1),
        hovertemplate="%{y}<br>human rate %{customdata[0]} " + B["label"] +
                      "<br>%{customdata[1]:.0%} of truck-miles<br>%{x:,.0f}M miles to prove 20% safer<extra></extra>"))
    fig.update_xaxes(title="million miles to prove 20% safer", title_font=dict(color=INK2),
                     range=[0, w["miles_to_prove_20pct"].max() / 1e6 * 1.18])
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(style(fig, 280), width="stretch")
    fastest, slowest = w.iloc[0], w.iloc[-1]
    st.write(f"Where humans crash more, an improvement shows up in fewer miles. Proving a 20% improvement on {outcome} "
             f"takes **{fmt_miles(fastest['miles_to_prove_20pct'])}** miles in **{fastest['cell'].lower()}** driving vs "
             f"**{fmt_miles(slowest['miles_to_prove_20pct'])}** in **{slowest['cell'].lower()}**: "
             f"{slowest['miles_to_prove_20pct'] / fastest['miles_to_prove_20pct']:.1f}x. The easiest conditions to "
             f"operate in are the slowest place to build statistical evidence.")

    # ---------------------------------------------------------------- public numbers
    section(6, "What Waabi's early miles can show")
    if not IS_I45:
        st.caption("Waabi's reported trips and NHTSA reports are on its Dallas-Houston lane, so the numbers below use I-10 "
                   "human rates only as a comparison.")
    p = D["public_miles_check"]
    pm = p[(p["benchmark"] == "matched + unimpaired") & (p["outcome"] == outcome)].iloc[0]
    st.write(
        f"Waabi has publicly reported *nearly 200 trips in 2026 with zero safety incidents* for one retail customer. "
        f"At roughly 240 miles a trip that is about **48,000 miles** (an estimate, not a Waabi figure). Over 48,000 "
        f"miles of matched human driving, you'd expect **{pm['expected_human_events_in_those_miles']:.3f}** {outcome} "
        f"events, so a human fleet would *also* have zero **{pm['prob_humans_also_have_zero']:.1%}** of the time. "
        f"That's **{pm['share_of_needed_miles_done']:.2%}** of the zero-event miles needed for a statistical claim.")
    st.write("So real-world miles alone can't carry a safety claim yet, which is where simulation comes in. NHTSA's crash-reporting data lists 2 Waabi reports from August 2026 on this corridor; "
             "in both, the other vehicle was changing position. NHTSA doesn't assign fault, and neither does this analysis.")


if nav == "Safety gaps":
    # ---------------------------------------------------------------- severity model
    section(7, "What makes a crash serious")
    sm = D["severity_metrics"].set_index("model")
    st.write(f"A logistic regression and a gradient-boosted model, trained on 2016-2022 crashes and tested on 2023-2025. "
             f"Both rank crashes well (AUC **{sm.loc['logistic regression', 'roc_auc']:.2f}** and "
             f"**{sm.loc['gradient boosting', 'roc_auc']:.2f}**), and the simpler model is slightly better, so it's the one "
             f"to trust. Serious crashes are {sm.loc['base rate only', 'test_serious_share']:.1%} of the test set; the "
             f"model's top-ranked crashes are about {sm.loc['logistic regression', 'average_precision'] / sm.loc['base rate only', 'average_precision']:.0f}x as likely to be serious.")
    l, r = st.columns(2)
    imp = D["severity_importance"]
    imp = imp[imp["model"] == "logistic regression"].sort_values("auc_drop")
    imp = imp[imp["auc_drop"] > 0.001]
    nice = {"collision": "crash type", "time_of_day": "time of day", "speed_limit": "speed limit", "surface": "wet or dry road",
            "light": "light", "weekend": "weekend", "lanes": "number of lanes", "area": "rural or urban",
            "work_zone": "work zone", "weather": "weather"}
    fig = go.Figure(go.Bar(y=imp["feature"].map(nice), x=imp["auc_drop"], orientation="h", marker_color=BLUE,
                           marker_line_width=0, width=0.5, hovertemplate="%{y}: AUC drops %{x:.3f} when shuffled<extra></extra>"))
    fig.update_xaxes(title="drop in AUC when the feature is shuffled", title_font=dict(color=INK2))
    l.plotly_chart(style(fig, 300), width="stretch")
    cal = D["severity_calibration"]
    fig = go.Figure()
    fig.add_scatter(x=[0, 0.16], y=[0, 0.16], mode="lines", line=dict(color=INK2, width=1, dash="dot"), name="perfect",
                    hoverinfo="skip")
    for name, colr in [("logistic regression", BLUE), ("gradient boosting", ORANGE)]:
        cc = cal[cal["model"] == name]
        fig.add_scatter(x=cc["mean_predicted"], y=cc["observed_rate"], mode="lines+markers", name=name,
                        line=dict(color=colr, width=2), marker=dict(size=8),
                        hovertemplate="predicted %{x:.1%}<br>actual %{y:.1%}<extra>" + name + "</extra>")
    fig.update_xaxes(title="predicted chance of serious/fatal", tickformat=".0%", title_font=dict(color=INK2))
    fig.update_yaxes(title="actual share serious/fatal", tickformat=".0%", title_font=dict(color=INK2))
    r.plotly_chart(style(fig, 300), width="stretch")
    st.caption("Crash type matters most (sideswipes are rarely serious; rear-ends and single-vehicle crashes often are), "
               "then time of day. The calibration line follows the diagonal: when the model says 10%, about 10% were serious.")

    # ---------------------------------------------------------------- scenarios
    section(8, "Scenarios to simulate first")
    sc = D["scenario_priorities"].copy()
    top = sc.iloc[0]
    first = sc[sc["tier"] == "test first"]
    st.write(
        f"Every crash sorted by type x light x road surface. The rate is serious/fatal crashes per 100M truck-miles "
        f"driven **in that condition** (truck-miles split with the measured day/night and wet/dry shares). "
        f"**{top['scenario'].capitalize()}** comes first: {top['serious_per_100M']:.1f} per 100M, and "
        f"{top['share_of_all_serious']:.0%} of all serious crashes. The {len(first)} \"test first\" scenarios cover "
        f"{first['share_of_all_serious'].sum():.0%} of serious crashes.")
    sc = sc[sc["serious"] > 0].head(12).iloc[::-1]
    colors = {"test first": ORANGE, "test next": BLUE, "background": MUTED}
    fig = go.Figure()
    for tier in ["test first", "test next", "background"]:
        t = sc[sc["tier"] == tier]
        if t.empty:
            continue
        fig.add_bar(y=t["scenario"], x=t["serious_per_100M"], orientation="h", marker_color=colors[tier],
                    marker_line_width=0, width=0.55, name=tier,
                    error_x=dict(type="data", symmetric=False, array=t["serious_per_100M_high"] - t["serious_per_100M"],
                                 arrayminus=t["serious_per_100M"] - t["serious_per_100M_low"], color=INK2, thickness=1),
                    customdata=np.stack([t["crashes"], t["serious"], t["serious_share_shrunk"],
                                         t["share_of_all_serious"]], axis=1),
                    hovertemplate="%{y}<br>%{x:.2f} serious per 100M truck-miles in this condition<br>"
                                  "%{customdata[0]} crashes, %{customdata[1]} serious (%{customdata[2]:.0%} after shrinkage)"
                                  "<br>%{customdata[3]:.0%} of all serious crashes<extra></extra>")
    fig.update_xaxes(title="serious/fatal crashes per 100M truck-miles in that condition", title_font=dict(color=INK2))
    fig.update_yaxes(categoryorder="array", categoryarray=list(sc["scenario"]))
    st.plotly_chart(style(fig, 420), width="stretch")
    st.caption("Lines show exact 95% intervals; small cells (wet nights) are uncertain. Light and surface treated as "
               "independent when splitting truck-miles. A simulation test plan would weight scenarios by this rate.")


if nav == "Safety case":
    # ---------------------------------------------------------------- safety case
    section(9, "How this plugs into a readiness decision")
    st.write("Safety teams argue that a system is ready with a tree of claims backed by evidence. This uses Goal "
             "Structuring Notation (GSN), the format UL 4600 safety cases are often written in, with the claim from "
             "Waabi's safety self-assessment at the top, broken into three parts: the benchmark, the AV's evidence against it, and scenario coverage. Solid boxes are backed by evidence from ShadowFleet; pink "
             "dashed boxes need data only Waabi has: its fleet's driverless miles and its simulation results.")
    _sc = safety_case.evidence(OUT_C, hw_name)
    st.graphviz_chart(safety_case.dot(_sc), width="stretch")
    st.caption("Boxes = claims · green ovals = evidence from this project · "
               "rounded = context and assumptions · dashed = not fully supported yet. Numbers update with the highway switch.")
    st.write("What I take from it: the benchmark side (G2) is in good shape, and the test for G3 can be fixed before any "
             "fleet data comes in, so the bar can't move after the results. The open pieces are the ones that matter most "
             "and need real AV data, which is why the target checker and scenario ranking are built to take it.")

if nav == "Robustness":
    # ---------------------------------------------------------------- sensitivity
    section(10, "Sensitivity to assumptions")
    s = D["sensitivity"]
    s = s[s["outcome"] == outcome].copy()
    s["span"] = s["high"] - s["low"]
    s = s.sort_values("span")
    base = s["base"].iloc[0]
    fig = go.Figure()
    fig.add_bar(y=s["assumption"], x=s["high"] - base, base=base, orientation="h", marker_color=ORANGE,
                marker_line_width=0, width=0.5, name="higher benchmark",
                hovertemplate="%{y}<br>up to %{x:.2f} above base<extra></extra>")
    fig.add_bar(y=s["assumption"], x=s["low"] - base, base=base, orientation="h", marker_color=BLUE,
                marker_line_width=0, width=0.5, name="lower benchmark",
                hovertemplate="%{y}<br>down to %{x:.2f} from base<extra></extra>")
    fig.add_vline(x=base, line=dict(color=INK2, width=1))
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title=f"matched benchmark, {outcome} {B['label']}", title_font=dict(color=INK2))
    st.plotly_chart(style(fig, 320), width="stretch")
    _naive = B["naive"]
    _same_basis = s[~s["assumption"].str.contains("unreported")]
    _holds = _same_basis["high"].max() < _naive
    _big = s.iloc[-1]["assumption"]
    st.caption(f"Biggest swing: {_big}. "
               + (f"Every other case stays below the naive benchmark ({_naive:.2f}), so the bias finding holds."
                  if _holds else f"At the high end it reaches the naive benchmark ({_naive:.2f}).")
               + (" Correcting for unreported crashes raises the naive benchmark by the same factor, so it doesn't "
                  "change the comparison." if s["assumption"].str.contains("unreported").any() else ""))

    # ---------------------------------------------------------------- second corridor
    cmp_path = OUT / "corridor_comparison.csv"
    if cmp_path.exists():
        section(11, "Same analysis on I-10")
        cmp = pd.read_csv(cmp_path).set_index("metric")
        rows = {
            "truck-involved crashes (2016-2025)": ("truck-involved crashes, main lanes (2016-2025)", "{:,.0f}"),
            "truck-miles": ("truck-miles (billions)", "{:.1f}B"),
            "naive serious/fatal rate per 100M": ("naive benchmark, serious/fatal per 100M", "{:.2f}"),
            "matched (daylight, rural) per 100M": ("matched (daylight, rural), serious/fatal per 100M", "{:.2f}"),
            "naive overstates serious/fatal risk by": ("naive overstates serious/fatal risk by (%)", "{:.0f}%"),
            "same, with measured exposure": ("naive overstates serious/fatal, measured exposure (%)", "{:.0f}%"),
            "daylight share: measured vs QIE": None,
            "night vs day serious/fatal rate": ("night vs day serious/fatal rate (x)", "{:.1f}x"),
            "miles to prove 20% safer (Waabi's bar)": ("miles to prove 20% safer, serious/fatal, matched + unimpaired (billions)", "{:.1f}B"),
            "severity model AUC": ("severity model AUC (logistic, tested on 2023-2025)", "{:.2f}"),
        }
        tbl = {}
        for label, spec in rows.items():
            if spec is None:
                tbl[label] = {c: f"{cmp.loc['daylight share of truck-miles, measured', c]:.0%} vs "
                                 f"{cmp.loc['daylight share of truck-miles, QIE', c]:.0%}" for c in cmp.columns}
            else:
                tbl[label] = {c: spec[1].format(cmp.loc[spec[0], c]) for c in cmp.columns}
        st.markdown("The whole pipeline rerun on I-10 between Houston and San Antonio. Same data sources and code; "
                    "only the highway, counties and weather stations change.")
        st.dataframe(pd.DataFrame(tbl).T, width="stretch")
        st.caption("The matched serious/fatal benchmark comes out almost the same on both corridors, and the naive "
                   "benchmark overstates human risk on both. The night effect is smaller on I-10 (2.1x vs 3.0x).")


if nav == "Notes":
    # ---------------------------------------------------------------- notes
    section(12, "Notes from building it")
    st.markdown("""
**What went wrong along the way**
- My first day/night split came from crash data alone, and it flattened the rural vs urban gap (0.76 vs 0.84 crashes
  per million truck-miles, when road traffic counts said 0.39 vs about 1.1). Now location comes from road counts, and the
  crash-based method is only used for day vs night within each.
- TxDOT's crash export has eleven lines of disclaimer above the header row, and some latitudes just say "No Data".
  That broke my first parse.
- Three small airports along I-10 only file a rain value when it actually rains, so they can't give a share of wet
  hours. Those counties use the nearest airport that reports every hour.
- Hourly truck counts for Texas weren't downloadable in bulk, so the hourly pattern comes from Pennsylvania
  interstates, with a flat 24-hour version as a check.

**What I'd do next**
- Carry the benchmark's own uncertainty into the target checker instead of treating it as known.
- Swap the Pennsylvania truck profile for Texas counts.
- Match on more of the ODD: weather, traffic density, work zones.
- Add near-misses. Police reports only see crashes, while Waabi's critical events include conflicts that never
  became one.

**Version history**
- v1: I-45 crash benchmark, matched and unimpaired versions, miles to prove
- v2: measured exposure check, Empirical Bayes hotspots, severity model, tests
- v3: same pipeline on I-10 Houston-San Antonio
- v4: scenario ranking, target checker, SQL versions, related work
""")

    # ---------------------------------------------------------------- related work
    with st.expander("Related work: how this builds on published AV safety research", expanded=False):
        st.markdown("""
    - **Waabi's VSSA (2023)** sets the bar: *at least as safe as a licensed and unimpaired human driver* in the same ODD.
      ShadowFleet turns that into a number for a Texas corridor.
    - **RAND, *Driving to Safety* (Kalra and Paddock, 2016)**: the statistics of proving AV safety by driving. Same kind of
      calculation here, with a matched truck benchmark and 80% power.
    - **Waymo's benchmark papers (Scanlon et al., 2024; Kusano et al., 2024)**: human benchmarks from public police
      reports, with underreporting correction. Same steps here, for heavy trucks on a freight corridor, plus measured exposure.
    - **Waymo's freeway benchmarks (Scanlon et al., 2025, preprint)**: crash rates vary a lot by location, and the crash-type
      mix shifts with severity. Both show up here: a corridor-specific benchmark, and serious crashes analysed on their own.
    - **UL 4600 and ISO 21448**: safety cases and scenario coverage. The benchmark is safety-case evidence; the scenario
      ranking feeds scenario selection.
    - **Highway Safety Manual / Hauer (Empirical Bayes)** and **quasi-induced exposure (Stamatiadis and Deacon, 1997)**.

    Full write-up with what's borrowed and what's new: `RELATED_WORK.md` in the repo.
    """)

    # ---------------------------------------------------------------- methods
    with st.expander("Methods, data and limitations", expanded=False):
        st.markdown("""
    **Data**
    - Crashes: TxDOT Crash Records Information System (CRIS) public query, I-45, 2016-2025, commercial motor vehicle
      involved. 13,059 crashes; 9,774 on Dallas-Houston main lanes (9 counties, Galveston excluded).
    - Truck-miles: TxDOT Roadway Inventory, main-lane segments (roadbed KG), traffic counts by year (2016-2020 partly
      imputed) x truck share. 12.2 billion truck-miles.
    - Underreporting factors: NHTSA, Blincoe et al. 2023 (DOT HS 813 403), Table 1-3.

    **Methods**
    - Rates with exact Poisson intervals. Location from road segments (~2-mile sites).
    - Day/night and wet/dry exposure from quasi-induced exposure: where not-at-fault trucks were in two-vehicle,
      one-at-fault crashes (Stamatiadis and Deacon, 1997). Used only within area type.
    - Miles to prove: one-sided exact Poisson test, alpha 0.05, 80% power, benchmark treated as known.
    - Confidence curves: Gamma posterior with a Jeffreys prior.
    - Measured exposure check: sun position for every 10 minutes of 2016-2025 x an interstate hourly truck profile
      (PennDOT continuous classifiers, used as a proxy), and NOAA hourly rain at 5 airports along I-45.
    - Second corridor: the same pipeline on I-10 Houston-San Antonio (`CORRIDOR=i10 python3 run_all.py`).
    - Hotspots: negative binomial safety performance function + Empirical Bayes (Highway Safety Manual method),
      validated out of time.
    - Severity: logistic regression vs gradient boosting, time split, calibration and permutation importance.
    - Scenario ranking: serious crashes per truck-mile in each crash type x light x surface condition, with a beta prior
      on small cells.
    - Target checker: exact one-sided Poisson test of a fleet's record against the matched benchmark.
    - SQL versions of the core numbers (`sql/`, run with DuckDB) are checked against the Python results in the tests.

    **Limitations**
    - Truck share held at the current year for all 10 years.
    - "Commercial motor vehicle" includes buses and some light trucks (bus-only crashes: 3%).
    - Underreporting correction uses national, all-vehicle factors (upper bound for trucks).
    - The daylight, rural domain is illustrative, not Waabi's actual operating domain.
    - Police-reported crashes are not the same as Waabi's "critical events", which also include conflicts without a collision.

    Code and data: github.com/lalithyaraavi/shadowfleet
    """)

st.markdown('<div style="margin-top:2.4rem"></div>', unsafe_allow_html=True)
st.markdown("Questions, corrections or ideas are welcome: "
            "[LinkedIn](https://linkedin.com/in/lalithyaraavi) or [GitHub](https://github.com/lalithyaraavi/shadowfleet).")
st.caption("Independent analysis using public data. Not affiliated with Waabi or TxDOT. Any conclusions are my own and "
           "not those of the State of Texas or TxDOT.")
