"""RAVEN visual theme: a dark, editorial interface.

* Landing: animated 3D star (hover / drag), sample analyses that open full-screen, Menu and Updates overlays (CSS :target).
* App: sticky top bar, floating pill navigation, cards, KPI tiles and status chips that share one palette.
Only the star's drag/tilt/frame counter uses JavaScript.
"""
import html as _h
import inspect

import streamlit as st

BG, INK, ASH, LINE, PLATE = "#0A0A0B", "#F4F4F2", "#8E8E96", "#232328", "#131316"
ACCENT = SHEEN = "#B9B6EA"
OK, PART, MISS = "#5CC795", "#E5A93C", "#F0706A"
STATUS = {"Matched": OK, "Partially Matched": PART, "Missing": MISS}
FONTS = "https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,300;0,6..72,400;1,6..72,300&family=Inter:wght@400;500;600&family=Noto+Sans+KR:wght@400;500;700&family=Noto+Serif+KR:wght@400&display=swap"
EASE = "cubic-bezier(.7,0,.2,1)"

CSS = """<style>
@import url('@@FONTS@@');
:root{--bg:#0A0A0B;--ink:#F4F4F2;--ash:#8E8E96;--line:#232328;--plate:#131316;--acc:#B9B6EA;--acc2:#7C6CF0;--ok:#5CC795;--part:#E5A93C;--miss:#F0706A;
--disp:'Newsreader','Noto Serif KR','Cormorant Garamond',Georgia,serif;--sans:'Inter','Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif;--ease:cubic-bezier(.7,0,.2,1)}
html,body,.stApp,[class*="css"]{font-family:var(--sans);color:var(--ink)}
.stApp{background:var(--bg)}
[data-testid="stMain"]{scroll-behavior:smooth}
#MainMenu,footer,[data-testid="stHeader"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"]{display:none !important}
.block-container,.stMainBlockContainer{max-width:1240px;padding:0 2rem 4rem}
h1,h2,h3,h4,h5{font-family:var(--disp);font-weight:600 !important;letter-spacing:-.02em;color:var(--ink)}
h3{font-size:1.7rem !important}h4{font-size:1.25rem !important}h5{font-size:1.05rem !important}
p,li,label,.stMarkdown,.stCaption{color:var(--ink)}
a{color:var(--acc)}
::selection{background:var(--acc);color:var(--bg)}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}

/* in-app chrome */
.st-key-topbar{position:sticky;top:0;z-index:60;background:rgba(10,10,11,.85);backdrop-filter:blur(14px);margin:0 -2rem;padding:.8rem 2rem;border-bottom:1px solid var(--line)}
.mt-logo{font:400 1.5rem var(--disp);letter-spacing:-.02em;color:var(--ink)}
div[data-testid="stRadio"] [role="radiogroup"]{gap:2px;flex-wrap:wrap}
div[data-testid="stRadio"] label{padding:6px 13px;border-radius:999px;cursor:pointer;transition:background .25s}
div[data-testid="stRadio"] label>div:first-child{display:none}
div[data-testid="stRadio"] label p{font-size:.84rem;font-weight:500;color:var(--ash);transition:color .25s}
div[data-testid="stRadio"] label:hover p{color:var(--ink)}
div[data-testid="stRadio"] label:has(input:checked){background:var(--ink)}
div[data-testid="stRadio"] label:has(input:checked) p{color:var(--bg)}
.page-title{font-family:var(--disp);font-weight:400;font-size:clamp(2.6rem,6vw,5rem);line-height:.98;letter-spacing:-.02em;margin:2.6rem 0 .6rem}
.page-sub{color:var(--ash);margin:0 0 2rem;max-width:62ch;line-height:1.6}
.card,.kpi{background:var(--plate);border:1px solid var(--line);border-radius:20px;padding:20px 22px;margin-bottom:14px}
.card h4{margin:0 0 6px}
.kpi .l{font-size:.75rem;font-weight:500;color:var(--ash)}
.kpi .v{font:400 2.6rem/1.1 var(--disp);letter-spacing:-.02em;margin:.2rem 0}
.kpi .s{color:var(--ash);font-size:.8rem}
.muted{color:var(--ash);font-size:.85rem}
.chip{display:inline-block;padding:3px 11px;border-radius:999px;font-size:.72rem;font-weight:500;margin:0 6px 4px 0;background:#1E1E23;color:var(--ink)}
.chip.m{background:#12301F;color:#7FE0AD}.chip.p{background:#33260C;color:#F2C46A}.chip.x{background:#381716;color:#F59A94}.chip.n{background:#25224A;color:var(--acc)}
.ev{font-size:.88rem;background:var(--plate);border-left:2px solid var(--acc);border-radius:4px 12px 12px 4px;padding:10px 14px}
.steps{display:flex;gap:6px;margin:0 0 1.4rem;flex-wrap:wrap}
.step{flex:1;min-width:120px;padding:9px 14px;border-radius:999px;border:1px solid var(--line);font-size:.78rem;font-weight:500;color:var(--ash);text-align:center}
.step.done{background:#25224A;border-color:#25224A;color:var(--acc)}.step.now{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.rv-three{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
/* buttons: pill with a fill that sweeps across on hover */
button[kind="primary"],button[kind="primaryFormSubmit"],button[data-testid="stBaseButton-primary"],button[data-testid="stBaseButton-primaryFormSubmit"]{
background:#F4F4F2 linear-gradient(#B9B6EA,#B9B6EA) no-repeat left center/0% 100% !important;color:#0A0A0B !important;border:0 !important;border-radius:999px;font-weight:500;
transition:background-size .5s var(--ease),transform .3s var(--ease) !important}
button[kind="primary"]:hover,button[data-testid="stBaseButton-primary"]:hover,button[data-testid="stBaseButton-primaryFormSubmit"]:hover{background-size:100% 100% !important}
button[data-testid="stBaseButton-primary"]:active,button[data-testid="stBaseButton-primaryFormSubmit"]:active{transform:scale(.97)}
button[data-testid="stBaseButton-primary"] p,button[data-testid="stBaseButton-primaryFormSubmit"] p{color:#0A0A0B !important}
button[kind="secondary"],button[data-testid="stBaseButton-secondary"],button[data-testid="stBaseButton-secondaryFormSubmit"]{
background:rgba(255,255,255,.06) linear-gradient(#F4F4F2,#F4F4F2) no-repeat left center/0% 100% !important;color:var(--ink) !important;border:1px solid #34343B !important;border-radius:999px;
transition:background-size .5s var(--ease),color .3s !important}
button[data-testid="stBaseButton-secondary"]:hover,button[data-testid="stBaseButton-secondaryFormSubmit"]:hover{background-size:100% 100% !important;color:#0A0A0B !important}
button[data-testid="stBaseButton-secondary"]:hover p{color:#0A0A0B !important}
[data-baseweb="input"],[data-baseweb="textarea"],[data-baseweb="select"]>div{background:var(--plate) !important;border-color:var(--line) !important;border-radius:14px}
[data-baseweb="tab-highlight"]{background:var(--acc) !important}
[data-baseweb="tab-border"]{background:var(--line) !important}
button[data-baseweb="tab"]{font-weight:500}
div[data-testid="stExpander"] details{background:var(--plate);border-color:var(--line)}
div[data-testid="stExpander"] details,div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:18px}
hr{border-color:var(--line)}
/* typography for app pages (scoped so Streamlit's own markdown rules don't shrink them) */
[data-testid="stMarkdownContainer"] h1.rv-h1,h1.rv-h1{font-family:var(--disp) !important;font-weight:400 !important;font-size:clamp(2.2rem,4.2vw,3.4rem) !important;line-height:1.02 !important;
letter-spacing:-.025em;margin:.9rem 0 .45rem !important;padding:0 !important;color:var(--ink)}
[data-testid="stMarkdownContainer"] h2.rv-h2,h2.rv-h2{font-family:var(--disp) !important;font-weight:400 !important;font-size:1.75rem !important;line-height:1.15 !important;letter-spacing:-.02em;margin:.2rem 0 .4rem !important;padding:0 !important}
[data-testid="stMarkdownContainer"] h3.rv-h3,h3.rv-h3{font-family:var(--sans) !important;font-weight:600 !important;font-size:1.02rem !important;letter-spacing:0;margin:1.6rem 0 .5rem !important;padding:0 !important}
[data-testid="stMarkdownContainer"] p.rv-sub{color:var(--ash);margin:0 0 1.6rem;max-width:70ch;line-height:1.55;font-size:1rem}
[data-testid="stMarkdownContainer"] p.rv-sub.sm{font-size:.86rem;margin:-.2rem 0 .8rem}
[data-testid="stMarkdownContainer"] p.rv-label{font-size:.74rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--ash);margin:.2rem 0 .5rem}
[data-testid="stMarkdownContainer"] p.rv-ct{font-weight:600;font-size:1rem;margin:.55rem 0 .25rem;line-height:1.35}
.rv-dl{color:#F2C46A;font-weight:600}
.rv-jt{font-weight:600;font-size:1.02rem;line-height:1.3;margin-bottom:.15rem}
.rv-meta{margin:.25rem 0 .5rem}
.rv-note{font-size:.78rem !important;margin:.1rem 0 .55rem;line-height:1.4}
.rv-post{font-size:.92rem;line-height:1.6;margin-top:.6rem;border-top:1px solid var(--line);padding-top:.6rem}
.rv-post .rv-ph{margin:1rem 0 .3rem;font-weight:600}.rv-post .rv-pp{margin:.2rem 0 .5rem;color:#D6D6DB}
.rv-ul{margin:.2rem 0 .8rem 1.1rem;padding:0}.rv-ul li{margin:.15rem 0;color:#D6D6DB}
.rv-empty{border:1px dashed #34343B;border-radius:20px;padding:26px 24px;margin:.4rem 0 1rem;background:rgba(255,255,255,.015)}
.rv-empty h4{margin:0 0 .35rem;font-family:var(--sans) !important;font-size:1.02rem !important;font-weight:600 !important}
.rv-empty p{margin:0;color:var(--ash);font-size:.9rem;max-width:62ch}
.rv-ticks{list-style:none;padding:0;margin:1rem 0 0}.rv-ticks li{padding:.55rem 0 .55rem 1.8rem;position:relative;color:#D6D6DB;border-top:1px solid var(--line)}
.rv-ticks li::before{content:"✓";position:absolute;left:0;color:var(--ok);font-weight:700}
.rv-anchor{position:relative;top:-90px}
.rv-tag{font:500 .72rem var(--sans);color:var(--ash);letter-spacing:.04em;margin-left:.5rem;vertical-align:middle}
.rv-user{display:flex;align-items:center;justify-content:flex-end;gap:.6rem;font-size:.88rem;font-weight:500;white-space:nowrap;overflow:hidden}
.rv-av{display:inline-grid;place-items:center;width:32px;height:32px;border-radius:50%;background:#25224A;color:var(--acc);font-size:.75rem;font-weight:700;flex:none}
[data-testid="stMarkdownContainer"] .chip{vertical-align:middle}
.kpi{min-height:128px}
[data-testid="stToast"]{background:#1B1B21 !important;border:1px solid #2C2C33;color:var(--ink)}
[data-testid="stAlert"]{border-radius:14px}
button[data-testid="stBaseButton-tertiary"]{padding:0 !important;min-height:0 !important;color:var(--acc) !important;font-size:.8rem}
button[data-testid="stBaseButton-tertiary"] p{font-size:.8rem !important;color:var(--acc) !important}
button[data-testid="stBaseButton-tertiary"]:hover p{text-decoration:underline}
[data-testid="stDataFrame"]{border-radius:14px;overflow:hidden}
[data-testid="stMarkdownContainer"] a{color:var(--acc) !important;text-decoration:none;border-bottom:1px solid rgba(185,182,234,.35)}
[data-testid="stMarkdownContainer"] a:hover{border-bottom-color:var(--acc)}
.st-key-danger button{border-color:#5A2A28 !important;color:#F59A94 !important}.st-key-danger button p{color:#F59A94 !important}
.st-key-danger button:hover{background:#381716 !important}
[data-testid="stFileUploaderDropzone"]{background:var(--plate);border:1px dashed #34343B;border-radius:16px}

/* ---------- landing ---------- */
.mt a{text-decoration:none;color:inherit}
.mt-bar{position:fixed;inset:0 0 auto 0;z-index:90;display:flex;justify-content:space-between;align-items:center;padding:1.1rem 2rem}
.mt-bar>div{display:flex;gap:.5rem}
.mt-pill{display:inline-flex;gap:.5rem;align-items:center;padding:.6rem 1.15rem;border-radius:999px;font-size:.85rem;font-weight:500;color:var(--ink) !important;
border:1px solid rgba(255,255,255,.2);backdrop-filter:blur(10px);cursor:pointer;
background:rgba(255,255,255,.07) linear-gradient(#F4F4F2,#F4F4F2) no-repeat left center/0% 100%;transition:background-size .5s var(--ease),color .3s,border-color .3s}
.mt-pill:hover{background-size:100% 100%;color:#0A0A0B !important;border-color:#F4F4F2}
.mt-pill.solid{background:#F4F4F2 linear-gradient(#B9B6EA,#B9B6EA) no-repeat left center/0% 100%;color:#0A0A0B !important;border-color:#F4F4F2}
.mt-pill.solid:hover{background-size:100% 100%;border-color:#B9B6EA}
.mt-pill i{font-style:normal;background:var(--acc);color:#0A0A0B;border-radius:999px;font-size:.68rem;padding:1px 7px;font-weight:600}
.mt-hero{position:relative;height:100vh;min-height:640px;overflow:hidden;
background:radial-gradient(1px 1px at 12% 22%,#fff9,transparent),radial-gradient(1px 1px at 78% 14%,#fff7,transparent),radial-gradient(1.5px 1.5px at 64% 70%,#fff8,transparent),
radial-gradient(1px 1px at 30% 80%,#fff6,transparent),radial-gradient(1px 1px at 90% 52%,#fff7,transparent),radial-gradient(1px 1px at 46% 36%,#fff5,transparent),
radial-gradient(ellipse 50% 45% at 50% 42%,#1D1840 0,transparent 70%),var(--bg)}
.mt-stage{position:absolute;inset:0;display:grid;place-items:center;perspective:1200px;cursor:grab;touch-action:none;user-select:none}
.mt-stage.drag{cursor:grabbing}
.mt-glow{position:absolute;left:50%;top:44%;width:min(70vmin,720px);aspect-ratio:1;transform:translate(-50%,-50%);border-radius:50%;
background:radial-gradient(circle,rgba(185,182,234,.28),rgba(124,108,240,.08) 45%,transparent 68%);pointer-events:none;animation:mt-breathe 6s ease-in-out infinite}
@keyframes mt-breathe{50%{transform:translate(-50%,-50%) scale(1.12);opacity:.75}}
.mt-star{position:relative;width:min(44vmin,440px);aspect-ratio:1;margin-top:-6vh;transform-style:preserve-3d;transform:rotateX(var(--rx,12deg)) rotateY(var(--ry,0deg))}
.mt-star i{position:absolute;inset:0;transform:rotateY(calc(var(--k)*22.5deg));clip-path:polygon(50% 0,60% 40%,100% 50%,60% 60%,50% 100%,40% 60%,0 50%,40% 40%);
background:linear-gradient(calc(150deg + var(--k)*12deg),#fff 0,#B9B6EA 42%,#4B3FA8 100%);opacity:.82}
.mt-star.auto{animation:mt-spin 14s linear infinite}
.mt-star.sm{width:100%;margin:0}
@keyframes mt-spin{from{transform:rotateX(14deg) rotateY(0)}to{transform:rotateX(14deg) rotateY(360deg)}}
.mt-intro{animation:mt-in 1.2s var(--ease) both}
.mt-copy{position:absolute;left:2rem;right:2rem;bottom:4.6rem;pointer-events:none}
.mt-copy h1{font-family:var(--disp);font-weight:400;font-size:clamp(3.6rem,13vw,12rem);line-height:.86;letter-spacing:-.02em;margin:0 0 1.3rem;animation:mt-rise 1.1s var(--ease) .15s both}
.mt-copy p{max-width:44ch;font-size:1.05rem;line-height:1.5;margin:0;color:#C9C9CF;animation:mt-rise 1.1s var(--ease) .3s both}
@keyframes mt-rise{from{opacity:0;transform:translateY(40px)}to{opacity:1;transform:none}}
.mt-hint{position:absolute;right:2rem;bottom:4.6rem;display:flex;gap:.5rem;pointer-events:none}
.mt-hint span{padding:.4rem .9rem;border-radius:999px;border:1px solid rgba(255,255,255,.3);font-size:.76rem;font-weight:500}
.mt-count{position:absolute;left:2rem;right:2rem;bottom:1rem;pointer-events:none;font:500 .66rem var(--sans);color:#55555C;letter-spacing:.32em;line-height:1.7}
.mt-count span{transition:color .2s}.mt-count span.on{color:#fff}
.mt-work{padding:8rem 0 4rem}
.mt-work h2{font-family:var(--disp);font-weight:400;font-size:clamp(2rem,4.4vw,3.8rem);line-height:1;letter-spacing:-.02em;max-width:18ch;margin:0 0 3.5rem}
.mt-list .mt-row{position:relative;display:grid;grid-template-columns:4rem 1fr auto;gap:1.5rem;align-items:baseline;padding:1.6rem 0;border-top:1px solid var(--line);
transition:opacity .4s var(--ease),padding .5s var(--ease)}
.mt-list .mt-row:last-child{border-bottom:1px solid var(--line)}
.mt-list:hover .mt-row{opacity:.28}.mt-list .mt-row:hover{opacity:1;padding-left:1.2rem}
.mt-row .n{font:500 .85rem var(--sans);color:var(--ash)}
.mt-row h3{font-family:var(--disp) !important;font-weight:400 !important;font-size:clamp(2.4rem,6.4vw,6rem) !important;line-height:.95 !important;letter-spacing:-.02em;margin:0}
.mt-row .co{font-size:.9rem;color:var(--ash);text-align:right}
.mt-win{position:absolute;right:16%;top:50%;width:320px;height:380px;z-index:5;pointer-events:none;overflow:hidden;padding:1.4rem;display:flex;flex-direction:column;justify-content:space-between;
background:linear-gradient(160deg,#2A2360,#15122E 70%);border:1px solid rgba(185,182,234,.35);color:#fff;
opacity:0;transform:translateY(-50%) scale(.92);clip-path:inset(50% round 999px);transition:clip-path .65s var(--ease),opacity .25s,transform .65s var(--ease)}
.mt-win.w1{border-radius:999px 999px 26px 26px;height:420px;width:290px;text-align:center;align-items:center;padding-top:3rem}
.mt-win.w2{width:360px;height:360px;border-radius:50%;text-align:center;align-items:center;justify-content:center;gap:.6rem}
.mt-row:hover .mt-win{opacity:1;transform:translateY(-50%) scale(1);clip-path:inset(0 round 26px)}
.mt-row:hover .mt-win.w1{clip-path:inset(0 round 999px 999px 26px 26px)}.mt-row:hover .mt-win.w2{clip-path:inset(0 round 50%)}
.mt-win b{font:400 5rem/1 var(--disp);letter-spacing:-.02em}.mt-win b small{font-size:1.6rem;color:var(--acc)}
.mt-win em{font-style:normal;font-size:.85rem;color:#C9C9CF}
.mt-seg{display:flex;gap:3px;width:100%;height:6px;border-radius:6px;overflow:hidden;margin-top:.8rem}.mt-seg i{display:block;height:100%}
.mt-cta{padding:7rem 0 2rem;border-top:1px solid var(--line)}
.mt-cta h2{font-family:var(--disp);font-weight:400;font-size:clamp(3rem,10vw,9rem);line-height:.86;letter-spacing:-.02em;margin:0 0 1.5rem}
.mt-avail{display:inline-flex;align-items:center;gap:.55rem;font-size:.85rem;font-weight:500;margin-bottom:1.6rem}
.mt-avail i{width:9px;height:9px;border-radius:50%;background:var(--ok);box-shadow:0 0 0 4px rgba(92,199,149,.2);animation:mt-pulse 2s infinite}
@keyframes mt-pulse{50%{box-shadow:0 0 0 8px rgba(92,199,149,0)}}
.mt-foot{display:flex;justify-content:space-between;flex-wrap:wrap;gap:1rem;border-top:1px solid var(--line);margin-top:4rem;padding-top:1.2rem;font-size:.8rem;color:var(--ash)}
/* overlays */
.mt-ov{position:fixed;inset:0;z-index:200;display:none;overflow:auto}
.mt-ov:target{display:block;animation:mt-in .55s var(--ease)}
@keyframes mt-in{from{opacity:0;transform:scale(1.04)}to{opacity:1;transform:none}}
.mt-x{position:fixed;top:1.1rem;right:2rem;z-index:210}
.mt-menu{background:radial-gradient(ellipse 70% 60% at 50% 30%,#1D1840 0,var(--bg) 70%)}
.mt-uni{min-height:100vh;display:grid;grid-template-columns:repeat(3,1fr);gap:2rem;align-items:center;padding:6rem 2rem 3rem;max-width:1240px;margin:0 auto}
.mt-uni a{display:block;text-align:left}
.mt-frm{display:block;aspect-ratio:3/4;margin-bottom:1.2rem;overflow:hidden;background:linear-gradient(160deg,#2A2360,#15122E 70%);border:1px solid rgba(185,182,234,.3);
display:grid;place-items:center;perspective:700px;transition:transform .6s var(--ease),border-color .4s;clip-path:inset(0 round 24px)}
.mt-uni a:nth-child(2) .mt-frm{border-radius:999px 999px 24px 24px;clip-path:inset(0 round 999px 999px 24px 24px)}
.mt-uni a:nth-child(3) .mt-frm{aspect-ratio:1;border-radius:50%;clip-path:inset(0 round 50%)}
.mt-uni a:hover .mt-frm{transform:scale(1.04);border-color:var(--acc)}
.mt-frm .mt-star{width:52%}
.mt-uni b{font-family:var(--disp);font-weight:400;font-size:clamp(2.4rem,5vw,4.4rem);line-height:1;letter-spacing:-.02em;display:block}.mt-uni small{color:var(--ash);font-size:.85rem}
.mt-upd{background:rgba(10,10,11,.55);backdrop-filter:blur(8px)}
.mt-panel{position:absolute;right:1.2rem;top:4.6rem;width:min(420px,calc(100vw - 2.4rem));background:#16161A;border:1px solid #2C2C33;border-radius:24px;padding:1.2rem;box-shadow:0 30px 80px rgba(0,0,0,.6)}
.mt-panel h4{margin:.2rem .4rem 1rem}
.mt-panel div{padding:.9rem .5rem;border-top:1px solid var(--line);font-size:.92rem;opacity:0;animation:mt-rise .7s var(--ease) both}
.mt-panel div:nth-of-type(2){animation-delay:.12s}.mt-panel div:nth-of-type(3){animation-delay:.24s}.mt-panel div:nth-of-type(4){animation-delay:.36s}.mt-panel div:nth-of-type(5){animation-delay:.48s}
.mt-panel div small{display:block;color:var(--ash);margin-top:.2rem;font-size:.75rem}
.mt-case{background:var(--bg)}
.mt-case .in{max-width:1240px;margin:0 auto;padding:7rem 2rem 5rem}
.mt-case h2{font-family:var(--disp);font-weight:400;font-size:clamp(3rem,9vw,8rem);line-height:.88;letter-spacing:-.02em;margin:.8rem 0 1rem}
.mt-case .meta{color:var(--ash);margin-bottom:3rem}
.mt-case .cols{display:grid;grid-template-columns:repeat(3,1fr);gap:1.4rem;margin-top:2rem}
.mt-case .col{border-radius:24px;padding:1.5rem;background:var(--plate);border:1px solid var(--line)}
.mt-case .col h4{margin:0 0 1rem;display:flex;justify-content:space-between}
.mt-case .col li{list-style:none;padding:.55rem 0;border-top:1px solid var(--line);font-size:.95rem}.mt-case ul{margin:0;padding:0}
@media (max-width:860px){.mt-uni,.mt-case .cols,.rv-three{grid-template-columns:1fr}.mt-hint{display:none}.mt-row .co{display:none}.mt-list .mt-row{grid-template-columns:2.4rem 1fr}
.block-container,.stMainBlockContainer{padding:0 1.1rem 3rem}.mt-bar{padding:.9rem 1.1rem}.mt-copy{left:1.1rem;right:1.1rem}.mt-x{right:1.1rem}}
@media (hover:none){.mt-win{display:none}.mt-list:hover .mt-row{opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none !important;transition:none !important}[data-testid="stMain"]{scroll-behavior:auto}}

/* ---- side pill navigation (inside the app) ---- */
.st-key-sidenav{position:fixed;left:1.4rem;top:6.6rem;z-index:70;width:max-content;max-width:13rem}
.st-key-sidenav [data-testid="stVerticalBlock"]{gap:.45rem;align-items:flex-start}
.st-key-sidenav [data-testid="stElementContainer"]{width:max-content;animation:mt-side-in .8s var(--ease) both}
@keyframes mt-side-in{from{opacity:0;transform:translateX(-36px)}to{opacity:1;transform:none}}
.st-key-sidenav button{min-height:0;padding:.5rem 1.15rem;backdrop-filter:blur(8px);
background:rgba(255,255,255,.13) linear-gradient(#F4F4F2,#F4F4F2) no-repeat left center/0% 100% !important;color:#fff !important;border:0 !important;
transition:background-size .55s var(--ease),transform .5s var(--ease),opacity .35s !important}
.st-key-sidenav button p{font-size:.95rem;font-weight:500;color:inherit !important}
.st-key-sidenav button:hover{background-size:100% 100% !important;color:#0A0A0B !important;transform:translateX(10px)}
.st-key-sidenav button:hover p{color:#0A0A0B !important}
.st-key-sidenav:hover button:not(:hover){opacity:.45}
.st-key-sidenav button[data-testid="stBaseButton-primary"]{background:#F4F4F2 linear-gradient(#B9B6EA,#B9B6EA) no-repeat left center/0% 100% !important;color:#0A0A0B !important}
.st-key-sidenav button[data-testid="stBaseButton-primary"] p{color:#0A0A0B !important}
.st-key-sidenav button[data-testid="stBaseButton-primary"]::before{content:"";width:6px;height:6px;border-radius:50%;background:#0A0A0B;margin-right:.55rem;flex:none}
.st-key-topbar .mt-pill{cursor:default}
.mt-clock{font-size:.82rem;font-weight:500;color:var(--ink);white-space:nowrap}
.st-key-sidenav [data-testid="stElementContainer"]:nth-child(1){animation-delay:0.32s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(2){animation-delay:0.39s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(3){animation-delay:0.46s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(4){animation-delay:0.53s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(5){animation-delay:0.60s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(6){animation-delay:0.67s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(7){animation-delay:0.74s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(8){animation-delay:0.81s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(9){animation-delay:0.88s}.st-key-sidenav [data-testid="stElementContainer"]:nth-child(10){animation-delay:0.95s}
</style>""".replace("@@FONTS@@", FONTS)


def apply():
    st.markdown(CSS, unsafe_allow_html=True)


def star(extra=""):
    planes = "".join(f'<i style="--k:{k}"></i>' for k in range(8))
    return f'<div class="mt-star {extra}">{planes}</div>'


def landing(stats, samples):
    """stats: skills/resources/jobs/fields. samples: title, company, location, score, counts, results."""
    nums = lambda a, b: "".join(f'<span data-f="{i}">{i}</span>' for i in range(a, b + 1))
    bar = ('<header class="mt-bar"><a class="mt-pill" href="#top" style="border-color:transparent;background:none;font:400 1.4rem var(--disp);letter-spacing:-.02em;padding-left:0">RAVEN</a><div>'
           '<a class="mt-pill" href="#updates">Updates <i>4</i></a><a class="mt-pill" href="#menu">Menu</a><a class="mt-pill solid" href="#signin">Sign in</a></div></header>')
    hero = ('<section class="mt-hero" id="top"><div class="mt-glow"></div>'
            f'<div class="mt-stage mt-intro" id="mtStage">{star()}</div>'
            '<div class="mt-copy"><h1>We map<br>skill gaps.</h1>'
            '<p>RAVEN compares the evidence in your resume or profile with any job posting — engineering, healthcare, business or tech — '
            'and turns every gap into one clear next step. No guesses, no invented skills.</p></div>'
            '<div class="mt-hint"><span>Hover</span><span>Drag</span></div>'
            f'<div class="mt-count" id="mtCount"><div>{nums(1, 12)}</div><div>{nums(13, 24)}</div></div></section>')
    rows, cases = [], []
    for i, s in enumerate(samples):
        c, tot = s["counts"], max(1, sum(s["counts"].values()))
        seg = "".join(f'<i style="width:{100*c[k]/tot:.0f}%;background:{STATUS[k]}"></i>' for k in STATUS)
        chips = " · ".join(_h.escape(r["skill"]) for r in s["results"][:4])
        win = (f'<span class="mt-win w{i % 3}"><em>{_h.escape(s["company"])}</em><span><b>{s["score"]:.0f}<small>%</small></b>'
               f'<em style="display:block">{c["Matched"]} matched · {c["Partially Matched"]} partial · {c["Missing"]} missing</em></span>'
               f'<span style="width:100%"><span class="mt-seg">{seg}</span><em style="display:block;margin-top:.7rem">{chips}</em></span></span>')
        rows.append(f'<a class="mt-row" href="#case-{i}"><span class="n">{i+1:02d}</span><h3>{_h.escape(s["title"])}</h3>'
                    f'<span class="co">{_h.escape(s["company"])} · {_h.escape(s["location"])}</span>{win}</a>')
        cols = ""
        for k, label in [("Matched", "Matched"), ("Partially Matched", "Partial"), ("Missing", "Missing")]:
            items = "".join(f'<li>{_h.escape(r["skill"])} <span style="color:#8E8E96;font-size:.78rem">· {r["priority"]}</span></li>' for r in s["results"] if r["status"] == k)
            cols += f'<div class="col"><h4><span style="color:{STATUS[k]}">● {label}</span><span>{c[k]}</span></h4><ul>{items or "<li>None</li>"}</ul></div>'
        cases.append(f'<div class="mt-ov mt-case" id="case-{i}"><a class="mt-pill solid mt-x" href="#work">Close</a><div class="in"><span class="mt-pill">Case study {i+1:02d}</span>'
                     f'<h2>{_h.escape(s["title"])}</h2><p class="meta">{_h.escape(s["company"])} · {_h.escape(s["location"])} · sample profile against this posting · {s["score"]:.0f}% match</p>'
                     f'<div class="cols">{cols}</div><p class="meta" style="margin-top:2rem">Missing means no adequate evidence was found in the submitted profile.</p>'
                     '<a class="mt-pill solid" href="#start">Analyze your own profile</a></div></div>')
    work = f'<section class="mt-work" id="work"><h2>A sample of our work, from first profile to closed gap</h2><div class="mt-list">{"".join(rows)}</div></section>'
    cta = ('<section class="mt-cta" id="start"><div class="mt-avail"><i></i>Ready for a new analysis</div><h2>Start with<br>your evidence.</h2>'
           '<p class="muted" style="font-size:1rem;max-width:50ch">Create an account, upload your resume and paste a posting you care about. Your first match takes under a minute.</p>'
           '<a class="mt-pill solid" href="#signin" style="margin-top:1.2rem">Create a free account</a></section>')
    uni = [("#work", "Examples", "Sample analyses"), ("#start", "How it works", "Evidence, requirements, match, plan"), ("#signin", "Sign in", "Open your workspace")]
    menu = ('<div class="mt-ov mt-menu" id="menu"><a class="mt-pill solid mt-x" href="#top">Close</a><div class="mt-uni">'
            + "".join(f'<a href="{h}"><span class="mt-frm">{star("auto")}</span><b>{t}</b><small>{d}</small></a>' for h, t, d in uni) + '</div></div>')
    ups = [(f'{stats["skills"]} skills across {stats["fields"]} fields', "Engineering, healthcare, finance, sales, HR, tech and more — synonyms included."),
           ("Quick Match", "Paste any posting, upload your resume, see your match in seconds."),
           (f'{stats["jobs"]} sample postings to explore', "Ranked by how well they fit your profile."),
           ("Learning that counts", "Mark a gap as learned and your score updates straight away.")]
    upd = ('<div class="mt-ov mt-upd" id="updates"><a class="mt-pill solid mt-x" href="#top">Close</a><div class="mt-panel"><h4>Updates</h4>'
           + "".join(f"<div>{t}<small>{d}</small></div>" for t, d in ups) + '</div></div>')
    return f'<div class="mt">{bar}{hero}{work}{cta}{menu}{upd}{"".join(cases)}</div>'


def landing_footer():
    return ('<div class="mt"><div class="mt-foot"><span>© 2026 Team RAVEN</span><span>Your data stays in your account · download or delete it any time</span>'
            '<span>Scores support decisions — they are not hiring predictions</span></div></div>')


JS = r"""
(function(){
 var tries=0;
 function init(){
  var st=document.getElementById('mtStage'), star=st&&st.querySelector('.mt-star');
  if(!star){ if(tries++<60) setTimeout(init,100); return; }
  if(st.dataset.on) return; st.dataset.on=1;
  var still=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var rx=12, ry=0, vx=0, vy=0, tx=12, drag=false, lx=0, ly=0, hover=false, last=-1;
  var nums=document.querySelectorAll('#mtCount span');
  st.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;vx=vy=0;st.classList.add('drag');try{st.setPointerCapture(e.pointerId);}catch(_){}});
  st.addEventListener('pointermove',function(e){
    if(drag){vx=(e.clientX-lx)*0.45;vy=(e.clientY-ly)*0.25;lx=e.clientX;ly=e.clientY;ry+=vx;rx=Math.max(-50,Math.min(60,rx-vy));}
    else{var r=st.getBoundingClientRect();tx=12-((e.clientY-r.top)/r.height-.5)*26;}
  });
  function up(){drag=false;st.classList.remove('drag');}
  st.addEventListener('pointerup',up);st.addEventListener('pointercancel',up);
  st.addEventListener('pointerenter',function(){hover=true;});st.addEventListener('pointerleave',function(){hover=false;tx=12;});
  function frame(){
    if(!drag){ ry+=vx; vx*=0.94; if(Math.abs(vx)<0.02) vx=0; rx+=(tx-rx)*0.06; if(!still) ry+= hover?0.12:0.3; }
    star.style.setProperty('--rx',rx.toFixed(2)+'deg'); star.style.setProperty('--ry',ry.toFixed(2)+'deg');
    var f=Math.floor((((ry%360)+360)%360)/15);
    if(f!==last){ if(nums[last])nums[last].classList.remove('on'); if(nums[f])nums[f].classList.add('on'); last=f; }
    requestAnimationFrame(frame);
  }
  frame();
 }
 init();
})();
"""


def inject_js():
    """Drag/tilt/frame counter for the hero star. st.html's JS support when available, else injected into the parent page."""
    if "unsafe_allow_javascript" in inspect.signature(st.html).parameters:
        st.html(f"<script>{JS}</script>", unsafe_allow_javascript=True)
    else:  # pragma: no cover - older Streamlit
        import json
        import streamlit.components.v1 as components
        components.html("<script>var d=window.parent.document,s=d.createElement('script');s.text=%s;d.head.appendChild(s);</script>" % json.dumps(JS), height=0)


def plot_layout(**kw):
    base = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif", color=INK), margin=dict(l=0, r=0, t=10, b=0))
    base.update(kw)
    return base


APP_CSS = """<style>
.block-container,.stMainBlockContainer{max-width:1480px;padding-left:13rem !important;padding-right:2rem !important}
.st-key-topbar{position:fixed !important;top:0;left:0;right:0;z-index:100;width:100vw !important;margin:0 !important;padding:.65rem 2rem .65rem 1.6rem !important;
background:rgba(10,10,11,.9);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.stMainBlockContainer,.block-container{padding-top:4.6rem !important}
.st-key-topbar .mt-logo{font-size:1.45rem}
.st-key-sidenav{top:6.2rem !important}
@media (max-width:860px){
.block-container,.stMainBlockContainer{padding-left:1.1rem !important;padding-right:1.1rem !important}
.st-key-topbar{position:static !important;width:auto !important;padding:.55rem 1.1rem !important;margin:0 -1.1rem !important}.rv-tag{display:none}
.st-key-topbar [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;gap:.5rem !important}
.st-key-topbar [data-testid="stColumn"]{min-width:0 !important;width:auto !important;flex:1 1 auto !important}
.rv-user span:not(.rv-av):not(.chip){display:none}.stMainBlockContainer,.block-container{padding-top:.4rem !important}
.st-key-sidenav{position:static !important;margin-top:.6rem;flex-direction:row !important;flex-wrap:wrap !important;gap:.35rem !important;max-width:none !important;width:auto !important}
.st-key-sidenav button{padding:.32rem .8rem !important}.st-key-sidenav button p{font-size:.8rem !important}
.st-key-sidenav button:hover{transform:none !important}
.st-key-sidenav{position:static;max-width:none;width:auto;margin-top:.8rem}
.st-key-sidenav [data-testid="stVerticalBlock"]{flex-direction:row;flex-wrap:wrap}}
</style>"""

CLOCK_JS = r"""
(function(){ if(window.__rvClock) return; window.__rvClock=1;
 function t(){ document.querySelectorAll('.mt-clock').forEach(function(el){
  var d=new Date(), z=(d.toLocaleTimeString([], {timeZoneName:'short'}).match(/[A-Z]{2,5}$/)||[''])[0];
  el.textContent=(z?z+' ':'')+d.toLocaleTimeString([], {hour:'numeric',minute:'2-digit'}); }); }
 t(); setInterval(t,1000); })();
"""


def scroll_top():
    """Start each page at the top (Streamlit keeps the previous scroll position otherwise)."""
    js = "(function(){var m=document.querySelector('[data-testid=stMain]');if(m)m.scrollTo({top:0});window.scrollTo(0,0);})();"
    if "unsafe_allow_javascript" in inspect.signature(st.html).parameters:
        st.html(f"<script>{js}</script>", unsafe_allow_javascript=True)


def inject_clock():
    """Local time (optional; not used by the current top bar)."""
    if "unsafe_allow_javascript" in inspect.signature(st.html).parameters:
        st.html(f"<script>{CLOCK_JS}</script>", unsafe_allow_javascript=True)
