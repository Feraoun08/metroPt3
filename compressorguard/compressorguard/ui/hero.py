"""Hero section: nav pill, display headline and the halftone scene with the bullet train."""
from __future__ import annotations

W, H = 1410, 142  # train viewBox
BODY_TOP, BODY_BOT = 36, 116
CAR_W, GAP = 262, 8
EMBER, OBS, CHALK, PUMICE, LIME, SULFUR = "#fc5000", "#070607", "#ffffff", "#e2e2df", "#f7f6f2", "#f5f28e"


def _windows(x0: float, n: int) -> str:
    return "".join(
        f'<rect x="{x0 + 26 + i * 29:.0f}" y="52" width="18" height="21" rx="9" fill="{OBS}"/>' for i in range(n)
    )


def _bogies(x0: float, w: float) -> str:
    out = ""
    for cx in (x0 + 42, x0 + 74, x0 + w - 74, x0 + w - 42):
        out += (f'<circle cx="{cx:.0f}" cy="128" r="11" fill="{OBS}"/>'
                f'<circle cx="{cx:.0f}" cy="128" r="4.2" fill="{PUMICE}"/>')
    return out


def _car(x0: float) -> str:
    """One passenger car: chalk body, pumice roof band (depth), ember stripe, pill windows."""
    return (
        f'<rect x="{x0}" y="{BODY_TOP}" width="{CAR_W}" height="{BODY_BOT - BODY_TOP}" rx="12" fill="{CHALK}"/>'
        f'<rect x="{x0}" y="{BODY_TOP}" width="{CAR_W}" height="13" rx="6.5" fill="{PUMICE}"/>'
        f'<rect x="{x0}" y="98" width="{CAR_W}" height="18" fill="{LIME}"/>'
        f'<rect x="{x0}" y="84" width="{CAR_W}" height="10" fill="{EMBER}"/>'
        f'<line x1="{x0 + 8}" y1="79" x2="{x0 + CAR_W - 8}" y2="79" stroke="{OBS}" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="0.1 6.5"/>'
        f'<rect x="{x0}" y="112" width="{CAR_W}" height="10" fill="{OBS}"/>'
        + _windows(x0, 8) + _bogies(x0, CAR_W)
    )


def train_svg() -> str:
    """Stylised bullet train (shinkansen-like), facing right, built from flat shapes only."""
    # halftone speed trail behind the tail car: dots grow towards the train
    trail = ""
    for row, y in enumerate(range(44, 122, 13)):
        for i in range(0, 15):
            x = 8 + i * 15 + (7 if row % 2 else 0)
            r = 0.5 + (i / 14) * 3.2
            op = 0.25 + 0.75 * (i / 14)
            trail += f'<circle cx="{x}" cy="{y}" r="{r:.2f}" fill="{LIME}" opacity="{op:.2f}"/>'

    xs = [248 + k * (CAR_W + GAP) for k in range(3)]   # three passenger cars
    head_x = xs[-1] + CAR_W + GAP                       # head car with the long nose
    cars = "".join(_car(x) for x in xs)
    # gangways between cars
    gang = "".join(
        f'<rect x="{x + CAR_W - 1}" y="56" width="{GAP + 2}" height="50" fill="{OBS}"/>' for x in xs + [xs[-1]]
    )
    nose = (f"M{head_x},{BODY_TOP} H{head_x + 150} C{head_x + 232},{BODY_TOP} {head_x + 300},{BODY_TOP + 26} "
            f"{head_x + 338},{BODY_BOT - 14} L{head_x + 341},{BODY_BOT} H{head_x} Z")
    hx = head_x
    head = (
        f'<clipPath id="cg-nose"><path d="{nose}"/></clipPath>'
        f'<path d="{nose}" fill="{CHALK}"/>'
        f'<g clip-path="url(#cg-nose)">'
        f'<rect x="{hx}" y="{BODY_TOP}" width="360" height="13" fill="{PUMICE}"/>'
        f'<rect x="{hx}" y="98" width="360" height="18" fill="{LIME}"/>'
        f'<rect x="{hx}" y="84" width="360" height="10" fill="{EMBER}"/>'
        f'<rect x="{hx}" y="112" width="360" height="10" fill="{OBS}"/>'
        f'</g>'
        f'<path d="M{hx + 156},48 C{hx + 222},48 {hx + 276},66 {hx + 306},84 L{hx + 156},84 Z" fill="{OBS}"/>'
        f'<circle cx="{hx + 328}" cy="97" r="4.2" fill="{SULFUR}"/>'
        + _bogies(hx, 250)
    )
    # windows of the head car (4 pills, before the cab glass)
    head += "".join(f'<rect x="{hx + 26 + i * 25:.0f}" y="52" width="16" height="21" rx="8" fill="{OBS}"/>' for i in range(5))
    # pantograph on the middle car roof
    px = xs[1] + 90
    panto = (f'<path d="M{px},{BODY_TOP} L{px + 26},17 L{px + 66},17 L{px + 92},{BODY_TOP}" fill="none" stroke="{OBS}" stroke-width="3" stroke-linejoin="round"/>'
             f'<line x1="{px + 20}" y1="13" x2="{px + 72}" y2="13" stroke="{OBS}" stroke-width="3" stroke-linecap="round"/>')
    return (
        f'<svg class="cg-train" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" '
        f'aria-label="Animated bullet train">{trail}{cars}{gang}{panto}{head}</svg>'
    )


def mountain_icon() -> str:
    return (f'<svg width="30" height="24" viewBox="0 0 30 24" aria-hidden="true">'
            f'<path d="M0 24 L11 4 L17 13 L21 8 L30 24 Z" fill="{OBS}"/><circle cx="23" cy="5" r="3.2" fill="{EMBER}"/></svg>')


def hero_html() -> str:
    return f"""
<nav class="cg-nav">
  <div class="cg-logo">{mountain_icon()} CompressorGuard</div>
  <div class="cg-nav-r">
    <span>MetroPT-3 air production unit</span><span class="cg-vdiv"></span>
    <span class="cg-tag">Isolation Forest · 57 features</span>
    <span class="cg-tag dark">Runs locally</span>
  </div>
</nav>
<header class="cg-hero">
  <div class="cg-hero-row">
    <h1 class="cg-display">Compressor<br>Guard<span class="dot">.</span></h1>
    <p class="cg-p">Watch a railway air compressor breathe. Simulate its operation, replay real MetroPT-3 data or drop in your own
    observations, and let the trained Isolation Forest flag operating windows that look unusual.</p>
  </div>
  <div class="cg-scene" aria-label="Bullet train crossing a halftone landscape">
    <div class="cg-scene-tags"><span class="cg-tag">1 Hz sensors</span><span class="cg-tag line">5-minute windows</span></div>
    <div class="cg-runner">{train_svg()}</div>
    <div class="cg-ground"><div class="rail"></div><div class="sleepers"></div><div class="dots"></div></div>
  </div>
</header>
"""
