"""Caldera — style reference, translated to Streamlit.

Warm Pumice canvas, Limestone cards (40px), pill controls (800px), flat surfaces
(no shadows), Ember as the single aggressive accent, Plasma Violet only in the hero
halftone, Sulfur for tags. Display type: PP Neue Corp Compact (substitute: Anton /
Bebas Neue, +0.02em tracking); body: DM Sans Medium (500) only.
"""
import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Anton&family=Bebas+Neue&family=DM+Sans:opsz,wght@9..40,500&display=swap');

:root{
  --ember:#fc5000; --violet:#524ae9; --sulfur:#f5f28e; --limestone:#f7f6f2;
  --pumice:#e2e2df; --obsidian:#070607; --chalk:#ffffff;
  --display:'PP Neue Corp Compact','Anton','Bebas Neue',Impact,'Arial Narrow',sans-serif;
  --body:'DM Sans',ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
}
*{box-shadow:none !important;}
html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--pumice) !important;color:var(--obsidian);}
html,body,.stApp,.stMarkdown,button,input,label,textarea,select,[data-baseweb]{font-family:var(--body) !important;font-weight:500;}
[data-testid="stHeader"]{background:transparent !important;height:0 !important;}
[data-testid="stToolbar"],[data-testid="stDecoration"],#MainMenu,footer{display:none !important;}
.block-container{max-width:1280px !important;padding:24px 28px 96px !important;}
[data-testid="stVerticalBlock"]{gap:16px;}

/* ---------- display type ---------- */
.cg-display,.cg-h,.cg-big,.cg-num{font-family:var(--display);font-weight:400;letter-spacing:.02em;text-transform:uppercase;color:inherit;margin:0;}
.cg-display{font-size:clamp(72px,14.6vw,189px);line-height:.94;}
.cg-display .dot{color:var(--ember);}
.cg-h{font-size:clamp(34px,4.4vw,48px);line-height:1;}
.cg-big{font-size:clamp(34px,4.2vw,56px);line-height:1;}
.cg-num{font-size:clamp(48px,6vw,80px);line-height:1.1;}
.cg-cap{font-family:system-ui,sans-serif;font-weight:400;font-size:12px;line-height:1.2;opacity:.75;}
.cg-p{font-size:16px;line-height:1.55;margin:0;}
.cg-lbl{font-size:14px;line-height:1.2;}

/* ---------- navigation pill ---------- */
.cg-nav{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;
  background:var(--limestone);border-radius:800px;padding:10px 12px 10px 22px;}
.cg-logo{display:flex;align-items:center;gap:10px;font-family:var(--display);font-size:26px;letter-spacing:.02em;text-transform:uppercase;}
.cg-nav-r{display:flex;align-items:center;gap:12px;flex-wrap:wrap;font-size:14px;}
.cg-vdiv{width:0;height:22px;border-left:1.5px dotted var(--obsidian);}

/* ---------- tags / pills ---------- */
.cg-tag{display:inline-block;background:var(--sulfur);color:var(--obsidian);border-radius:800px;padding:4px 10px;font-size:12px;line-height:1.3;font-weight:500;}
.cg-tag.ember{background:var(--ember);color:var(--obsidian);}
.cg-tag.dark{background:var(--obsidian);color:var(--chalk);}
.cg-tag.line{background:transparent;border:1.5px solid var(--obsidian);}

/* ---------- hero ---------- */
.cg-hero{padding:56px 4px 8px;display:flex;flex-direction:column;gap:28px;}
.cg-hero-row{display:flex;gap:32px;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;}
.cg-hero-row .cg-p{max-width:520px;font-size:18px;}

.cg-scene{position:relative;overflow:hidden;border-radius:40px;background:var(--violet);height:clamp(270px,34vw,400px);isolation:isolate;}
.cg-scene::before{content:"";position:absolute;inset:-16px;z-index:0;
  background:
    radial-gradient(circle at center,var(--ember) 0 5px,transparent 5.6px) 0 0/18px 18px,
    radial-gradient(circle at center,var(--ember) 0 2.4px,transparent 3px) 9px 9px/18px 18px;
  -webkit-mask-image:linear-gradient(225deg,#000 0%,rgba(0,0,0,.55) 38%,rgba(0,0,0,0) 78%);
          mask-image:linear-gradient(225deg,#000 0%,rgba(0,0,0,.55) 38%,rgba(0,0,0,0) 78%);
  animation:cg-drift 22s linear infinite;}
.cg-scene::after{content:"";position:absolute;inset:0;z-index:0;
  background:radial-gradient(90% 120% at 100% 0%,var(--ember) 0%,rgba(252,80,0,.85) 22%,rgba(252,80,0,0) 62%);}
.cg-scene-tags{position:absolute;z-index:3;left:28px;top:24px;display:flex;gap:8px;flex-wrap:wrap;}
.cg-scene-tags .cg-tag.line{border-color:var(--chalk);color:var(--chalk);}
.cg-ground{position:absolute;z-index:2;left:0;right:0;bottom:0;height:46px;background:var(--obsidian);}
.cg-ground .rail{position:absolute;left:0;right:0;top:0;height:4px;background:var(--limestone);}
.cg-ground .sleepers{position:absolute;left:0;right:0;top:15px;height:7px;
  background:repeating-linear-gradient(90deg,var(--ember) 0 12px,transparent 12px 44px);animation:cg-ground 1s linear infinite;}
.cg-ground .dots{position:absolute;left:0;right:0;bottom:6px;height:4px;
  background:radial-gradient(circle,var(--limestone) 0 1.5px,transparent 2px) 0 0/12px 4px;opacity:.55;}
.cg-runner{position:absolute;z-index:1;left:0;bottom:46px;width:max(100%,calc(clamp(56px,10.4vw,148px)*9.95));
  animation:cg-pass 17s linear infinite;will-change:transform;}
.cg-train{display:block;height:clamp(56px,10.4vw,148px);width:auto;}
@keyframes cg-pass{from{transform:translateX(-100%);}to{transform:translateX(100%);}}
@keyframes cg-ground{to{background-position-x:-44px;}}
@keyframes cg-drift{to{transform:translate(18px,-18px);}}
@media (prefers-reduced-motion:reduce){.cg-runner,.cg-ground .sleepers,.cg-scene::before{animation:none;}.cg-runner{transform:translateX(0);}}

/* ---------- cards ---------- */
.cg-card{background:var(--limestone);border-radius:40px;padding:32px 36px;height:100%;box-sizing:border-box;}
.cg-card.ember{background:var(--ember);color:var(--chalk);}
.cg-card.dark{background:var(--obsidian);color:var(--chalk);}
.cg-card.violet{background:var(--violet);color:var(--chalk);}
.cg-card .row{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:14px;}
.cg-stack{display:flex;flex-direction:column;gap:10px;}
[class*="st-key-card-"],[class*="st-key-deck"]{background:var(--limestone);border-radius:40px;padding:28px 32px;}
[class*="st-key-deck"]{padding:32px 36px;}
.cg-sec{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:18px 0 0;}

/* ---------- sensor tiles ---------- */
.cg-tiles{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;}
.cg-tile{background:var(--pumice);border-radius:20px;padding:12px 16px;}
.cg-tile .v{font-family:var(--display);font-size:34px;line-height:1.05;letter-spacing:.02em;}
.cg-tile .u{font-size:12px;opacity:.7;margin-left:4px;font-family:var(--body);}
.cg-chart-title{font-size:14px;margin-bottom:4px;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;}

/* ---------- episodes ---------- */
.cg-ep{display:flex;gap:14px;align-items:flex-start;padding:12px 0;border-top:1.5px dotted var(--obsidian);}
.cg-ep:first-child{border-top:none;padding-top:0;}
.cg-ep .t{font-size:15px;line-height:1.3;} .cg-ep .d{font-size:13px;opacity:.75;margin-top:2px;}

/* ---------- Streamlit controls ---------- */
.stButton>button,[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-primary"]{
  border-radius:800px !important;padding:12px 24px !important;font-size:16px !important;font-weight:500 !important;min-height:48px;}
[data-testid="stBaseButton-secondary"]{background:transparent !important;border:1.5px solid var(--obsidian) !important;color:var(--obsidian) !important;}
[data-testid="stBaseButton-primary"]{background:var(--ember) !important;border:1.5px solid var(--ember) !important;color:var(--obsidian) !important;}
.stButton>button:disabled{opacity:.35;}
[data-testid="stBaseButton-secondary"]:hover{background:var(--obsidian) !important;color:var(--chalk) !important;}
[data-testid="stBaseButton-primary"]:hover{background:var(--obsidian) !important;border-color:var(--obsidian) !important;color:var(--ember) !important;}
[data-testid="stButtonGroup"] button{border-radius:800px !important;border:1.5px solid var(--obsidian) !important;background:transparent !important;color:var(--obsidian) !important;}
[data-testid="stButtonGroup"] button[aria-checked="true"],[data-testid="stButtonGroup"] button[aria-pressed="true"],[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"]{background:var(--obsidian) !important;color:var(--chalk) !important;}
[data-baseweb="select"]>div{border-radius:800px !important;background:var(--pumice) !important;border:1.5px solid var(--obsidian) !important;min-height:48px;}
[data-baseweb="input"],[data-baseweb="base-input"]{border-radius:800px !important;}
[data-testid="stFileUploaderDropzone"]{border-radius:40px !important;background:var(--pumice) !important;border:1.5px dotted var(--obsidian) !important;}
[data-testid="stExpander"] details{border-radius:40px !important;background:var(--limestone);border:1.5px dotted var(--obsidian) !important;}
[data-testid="stExpander"] summary{padding:14px 28px;}
[data-testid="stAlert"]{border-radius:20px !important;}
[data-testid="stWidgetLabel"] p,label p{font-size:14px !important;}
[data-testid="stSlider"] [role="slider"]{background:var(--ember) !important;}
.vega-embed{width:100%;} .vega-embed details,.vega-embed summary{display:none;}
[data-testid="stVegaLiteChart"],[data-testid="stArrowVegaLiteChart"]{background:transparent;}
@media (max-width:760px){
  .cg-card{padding:24px 22px;border-radius:28px;}
  [class*="st-key-card-"],[class*="st-key-deck"]{padding:20px 18px;border-radius:28px;}
  .block-container{padding:12px 12px 64px !important;}
  .cg-scene{border-radius:28px;}
}
"""


def inject_theme() -> None:
    st.html(f"<style>{CSS}</style>")
