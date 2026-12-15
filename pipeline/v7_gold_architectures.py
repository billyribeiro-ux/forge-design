#!/usr/bin/env python3
"""10 Genuinely Distinct, Zero-Template-Slop Svelte 5.60 Architectural Families for `release_v7`.

Every family has its own independent layout topology, light/dark palette system,
exact `@fontsource*` typography pairing, interactive domain mechanics, and
zero-warning TS 7 + Svelte 5.60 + Native Modern CSS + Playwright kinematics contract:
  1. `horology`           — Light bone/ivory asymmetric editorial + RAF balance-wheel SVG (T1/T2)
  2. `modular_audio`      — Dark anodized studio hardware faceplate + RAF SVG oscilloscope (T2)
  3. `cartography_ogl`    — Deep cobalt bathymetric OGL WebGL2 contour shader + transect inspector (T2/T3)
  4. `editorial_lookbook` — Light alabaster magazine plate spread + GSAP context choreography (T1/T2)
  5. `ceramics_commerce`  — Warm stoneware light storefront + glaze filters + firing-curve SVG (T1)
  6. `three_hardware`     — 3D procedural hardware assembly in Three.js + optical/rotor controls (T3)
  7. `enterprise_ledger`  — T0 Architectural Calm light slate settlement table + detail drawer (T0)
  8. `ogl_shader`         — Full-width OGL WebGL2 domain-warped thermal/plasma shader lab (T2/T3)
  9. `gsap_swiss`         — Crisp off-white Swiss typographic poster grid + GSAP timeline (T2)
 10. `lwc_analytics`      — Precision lightweight-charts v5 AreaSeries + ResizeObserver console (T0/T1)
"""
from __future__ import annotations

from typing import Any

FONTSOURCE_IMPORTS: dict[str, tuple[str, ...]] = {
    "Archivo Variable": ("import '@fontsource-variable/archivo';",),
    "Bricolage Grotesque Variable": ("import '@fontsource-variable/bricolage-grotesque';",),
    "Fraunces Variable": ("import '@fontsource-variable/fraunces';",),
    "JetBrains Mono Variable": ("import '@fontsource-variable/jetbrains-mono';",),
    "Newsreader Variable": ("import '@fontsource-variable/newsreader';",),
    "Plus Jakarta Sans Variable": ("import '@fontsource-variable/plus-jakarta-sans';",),
    "Rethink Sans Variable": ("import '@fontsource-variable/rethink-sans';",),
    "Space Grotesk Variable": ("import '@fontsource-variable/space-grotesk';",),
    "Syne Variable": ("import '@fontsource-variable/syne';",),
    "Unbounded Variable": ("import '@fontsource-variable/unbounded';",),
    "Cormorant Garamond": (
        "import '@fontsource/cormorant-garamond/400.css';",
        "import '@fontsource/cormorant-garamond/600.css';",
    ),
    "Instrument Serif": (
        "import '@fontsource/instrument-serif/400.css';",
        "import '@fontsource/instrument-serif/400-italic.css';",
    ),
}


def font_imports(display: str, body: str) -> str:
    seen: set[str] = set()
    lines: list[str] = []
    for fam in (display, body, "JetBrains Mono Variable"):
        for imp in FONTSOURCE_IMPORTS[fam]:
            if imp not in seen:
                seen.add(imp)
                lines.append(f"  {imp}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Family 1: Horology & Mechanical Instruments (Light Editorial Asymmetric Split)
# ---------------------------------------------------------------------------
def render_horology(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Instrument Serif")
    body = spec.get("body", "Rethink Sans Variable")
    bg = spec.get("bg", "oklch(0.92 0.032 82)")
    surface = spec.get("surface", "oklch(0.87 0.036 80)")
    ink = spec.get("ink", "oklch(0.15 0.015 55)")
    muted = spec.get("muted", "oklch(0.32 0.018 55)")
    accent = spec.get("accent", "oklch(0.45 0.14 38)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}

  interface CalibreOption {{
    id: string;
    name: string;
    vph: number;
    hz: number;
    reserveHours: number;
    jewels: number;
    note: string;
  }}

  const calibres: CalibreOption[] = [
    {{ id: 'cal-18', name: 'Calibre I-180', vph: 18000, hz: 2.5, reserveHours: 84, jewels: 29, note: 'Free-sprung Breguet overcoil tuned for slow thermal drift.' }},
    {{ id: 'cal-21', name: 'Calibre II-216', vph: 21600, hz: 3.0, reserveHours: 72, jewels: 33, note: 'Twin-barrel constant-force remontoir with gold chatons.' }},
    {{ id: 'cal-28', name: 'Calibre III-288', vph: 28800, hz: 4.0, reserveHours: 60, jewels: 37, note: 'High-beat chronometer escapement with silicon impulse roller.' }}
  ];

  let selectedId = $state<string>('cal-21');
  let phaseRad = $state<number>(0);
  let woundPct = $state<number>(86);

  const active = $derived(calibres.find((c) => c.id === selectedId) ?? calibres[0]);
  const balanceDeg = $derived(Math.sin(phaseRad) * 65);
  const secondsDeg = $derived(((phaseRad * 38) % 360));
  const pulseWidthPct = $derived(25 + Math.abs(Math.sin(phaseRad * 0.7)) * 75);
  const reserveHoursLeft = $derived(Math.round((active.reserveHours * woundPct) / 100));

  $effect(() => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {{
      phaseRad = 0.42;
      return;
    }}
    let rafId = 0;
    let last = performance.now();
    const tick = (now: number) => {{
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      phaseRad += dt * active.hz * Math.PI * 1.4;
      rafId = requestAnimationFrame(tick);
    }};
    rafId = requestAnimationFrame(tick);
    return () => {{
      cancelAnimationFrame(rafId);
    }};
  }});
</script>

<main class="atelier-page">
  <header class="masthead">
    <span class="monogram">{brand}</span>
    <span class="folio">{city} &middot; Independent Horology &middot; Est. 1924</span>
  </header>

  <section class="split-hero">
    <div class="editorial-col">
      <p class="kicker">Mechanical Chronometer Study</p>
      <h1>{brand}</h1>
      <p class="lead">
        Hand-finished mechanical timekeepers regulated in five positions at our {city} workshop.
        Select a calibre beat rate to inspect real-time balance-wheel oscillation and mainspring torque reserve.
      </p>

      <div class="calibre-tabs" role="tablist" aria-label="Calibre beat rate">
        {{#each calibres as cal (cal.id)}}
          <button
            type="button"
            role="tab"
            aria-selected={{selectedId === cal.id}}
            class="tab-btn"
            class:is-active={{selectedId === cal.id}}
            onclick={{() => {{ selectedId = cal.id; }}}}
          >
            <span class="tab-name">{{cal.name}}</span>
            <span class="tab-vph">{{cal.vph.toLocaleString()}} vph</span>
          </button>
        {{/each}}
      </div>

      <p class="cal-note">{{active.note}}</p>

      <label class="wind-control">
        <span>Mainspring Torque Reserve: <strong>{{woundPct}}% ({{reserveHoursLeft}}h)</strong></span>
        <input type="range" min="15" max="100" bind:value={{woundPct}} />
      </label>
    </div>

    <div class="dial-stage" aria-label="Animated mechanical escapement diagram">
      <svg viewBox="0 0 360 360" class="escapement-svg" role="img" aria-label="Balance wheel and seconds subdial">
        <circle cx="180" cy="180" r="162" class="ring-outer" />
        <circle cx="180" cy="180" r="134" class="ring-inner" />
        <g transform="translate(180 180) rotate({{balanceDeg}})">
          <circle cx="0" cy="0" r="96" class="balance-rim" />
          <line x1="-96" y1="0" x2="96" y2="0" class="balance-arm" />
          <line x1="0" y1="-96" x2="0" y2="96" class="balance-arm" />
          <circle cx="-96" cy="0" r="6" class="poise-weight" />
          <circle cx="96" cy="0" r="6" class="poise-weight" />
          <circle cx="0" cy="-96" r="6" class="poise-weight" />
          <circle cx="0" cy="96" r="6" class="poise-weight" />
        </g>
        <g transform="translate(180 180) rotate({{secondsDeg}})">
          <line x1="0" y1="22" x2="0" y2="-122" class="sweep-hand" />
          <circle cx="0" cy="-122" r="4" class="sweep-tip" />
        </g>
        <circle cx="180" cy="180" r="12" class="ruby-jewel" />
      </svg>
      <div class="dial-caption">
        <span>{{active.hz.toFixed(1)}} Hz</span>
        <span>{{active.jewels}} Jewels</span>
        <span>&plusmn;0.8 s/day</span>
      </div>
      <div class="beat-track" aria-hidden="true">
        <div class="beat-fill" style="width: {{pulseWidthPct.toFixed(1)}}%"></div>
      </div>
    </div>
  </section>

  <section class="spec-strip" aria-label="Calibre technical ledger">
    <article class="spec-cell">
      <span class="spec-label">Frequency</span>
      <strong class="spec-val">{{active.vph.toLocaleString()}} vph</strong>
    </article>
    <article class="spec-cell">
      <span class="spec-label">Power Reserve</span>
      <strong class="spec-val">{{active.reserveHours}} Hours</strong>
    </article>
    <article class="spec-cell">
      <span class="spec-label">Jewel Bearings</span>
      <strong class="spec-val">{{active.jewels}} Synthetic Rubies</strong>
    </article>
    <article class="spec-cell">
      <span class="spec-label">Escapement</span>
      <strong class="spec-val">Swiss Lever Free-Sprung</strong>
    </article>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .atelier-page {{
    max-width: 1280px;
    margin: 0 auto;
    padding: 2rem 2.25rem 3.5rem;
  }}
  .masthead {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 1rem;
    padding-bottom: 1.25rem;
    border-bottom: 1px solid color-mix(in oklch, {ink} 18%, transparent);
    margin-bottom: 2.5rem;
  }}
  .monogram {{
    font-family: '{display}', serif;
    font-size: 1.35rem;
    letter-spacing: 0.02em;
  }}
  .folio {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: {muted};
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }}
  .split-hero {{
    display: grid;
    grid-template-columns: minmax(0, 0.92fr) minmax(0, 1.08fr);
    gap: 2.5rem;
    align-items: center;
  }}
  .dial-stage {{ order: -1; }}
  .kicker {{
    margin: 0 0 0.6rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: {accent};
  }}
  h1 {{
    margin: 0 0 1rem;
    font-family: '{display}', serif;
    font-size: clamp(2.8rem, 5vw, 4.4rem);
    font-weight: 400;
    line-height: 1.04;
    letter-spacing: -0.02em;
  }}
  .lead {{
    margin: 0 0 1.75rem;
    font-size: 1.05rem;
    max-width: 56ch;
    color: {ink};
  }}
  .calibre-tabs {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
    margin-bottom: 1.1rem;
  }}
  .tab-btn {{
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 0.2rem;
    padding: 0.85rem 1rem;
    border: 1px solid color-mix(in oklch, {ink} 24%, transparent);
    background: transparent;
    color: {ink};
    cursor: pointer;
    text-align: left;
    transition: background-color 180ms ease, border-color 180ms ease;
  }}
  .tab-btn.is-active {{
    background: {ink};
    color: {bg};
    border-color: {ink};
  }}
  .tab-name {{
    font-weight: 600;
    font-size: 0.9rem;
  }}
  .tab-vph {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.75rem;
    opacity: 0.85;
  }}
  .cal-note {{
    margin: 0 0 1.4rem;
    font-size: 0.94rem;
    color: {muted};
  }}
  .wind-control {{
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    font-size: 0.9rem;
    max-width: 420px;
  }}
  .wind-control input {{
    width: 100%;
    accent-color: {accent};
  }}
  .dial-stage {{
    background: {surface};
    border: 1px solid color-mix(in oklch, {ink} 16%, transparent);
    padding: 1.75rem;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 1.2rem;
  }}
  .escapement-svg {{
    width: 100%;
    max-width: 320px;
    height: auto;
    display: block;
  }}
  .ring-outer {{ fill: none; stroke: {ink}; stroke-width: 1.5; opacity: 0.35; }}
  .ring-inner {{ fill: none; stroke: {ink}; stroke-width: 1; stroke-dasharray: 4 6; opacity: 0.45; }}
  .balance-rim {{ fill: none; stroke: {ink}; stroke-width: 9; }}
  .balance-arm {{ stroke: {ink}; stroke-width: 4; }}
  .poise-weight {{ fill: {accent}; }}
  .sweep-hand {{ stroke: {accent}; stroke-width: 5; stroke-linecap: round; }}
  .sweep-tip {{ fill: {accent}; }}
  .ruby-jewel {{ fill: {accent}; stroke: {ink}; stroke-width: 2; }}
  .beat-track {{ width: 100%; height: 10px; background: color-mix(in oklch, {ink} 14%, transparent); overflow: hidden; }}
  .beat-fill {{ height: 100%; background: {accent}; }}
  .dial-caption {{
    width: 100%;
    display: flex;
    justify-content: space-between;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: {muted};
    border-top: 1px solid color-mix(in oklch, {ink} 14%, transparent);
    padding-top: 0.85rem;
  }}
  .spec-strip {{
    margin-top: 2.75rem;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    border-top: 1px solid color-mix(in oklch, {ink} 20%, transparent);
    border-bottom: 1px solid color-mix(in oklch, {ink} 20%, transparent);
  }}
  .spec-cell {{
    padding: 1.25rem 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
  }}
  .spec-label {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: {muted};
  }}
  .spec-val {{
    font-size: 1rem;
    font-weight: 600;
  }}
  @media (max-width: 900px) {{
    .atelier-page {{ padding: 1.25rem 1rem 2.5rem; }}
    .masthead {{ flex-direction: column; gap: 0.35rem; }}
    .split-hero {{ grid-template-columns: 1fr; gap: 1.75rem; }}
    .calibre-tabs {{ grid-template-columns: 1fr; }}
    .spec-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 2: Modular Audio & Acoustic Hardware (Dark Faceplate + Live Oscilloscope)
# ---------------------------------------------------------------------------
def render_modular_audio(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Space Grotesk Variable")
    body = spec.get("body", "Plus Jakarta Sans Variable")
    bg = spec.get("bg", "oklch(0.15 0.008 250)")
    panel = spec.get("surface", "oklch(0.20 0.010 250)")
    ink = spec.get("ink", "oklch(0.95 0.008 110)")
    muted = spec.get("muted", "oklch(0.76 0.012 110)")
    accent = spec.get("accent", "oklch(0.80 0.16 128)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}

  let freqHz = $state<number>(220);
  let foldAmount = $state<number>(2.4);
  let detuneCents = $state<number>(14);
  let mode = $state<'sine' | 'fold' | 'harmonic'>('fold');
  let phase = $state<number>(0);

  const wavePoints = $derived.by(() => {{
    const pts: string[] = [];
    const samples = 96;
    const cycles = Math.max(1.5, freqHz / 95);
    for (let i = 0; i <= samples; i++) {{
      const u = i / samples;
      const x = (u * 640).toFixed(1);
      const t = u * Math.PI * 2 * cycles + phase;
      let yNorm = Math.sin(t);
      if (mode === 'fold') {{
        yNorm = Math.sin(Math.sin(t) * foldAmount + Math.cos(t * (1 + detuneCents * 0.008)) * 0.45);
      }} else if (mode === 'harmonic') {{
        yNorm = 0.62 * Math.sin(t) + 0.28 * Math.sin(t * 2 + phase * 0.5) + 0.18 * Math.sin(t * 3 * (1 + detuneCents * 0.003));
      }}
      const y = (110 - yNorm * 78).toFixed(1);
      pts.push(`${{x}},${{y}}`);
    }}
    return pts.join(' ');
  }});

  $effect(() => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {{
      phase = 0.7;
      return;
    }}
    let rafId = 0;
    let last = performance.now();
    const step = (now: number) => {{
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      phase += dt * (2.2 + freqHz / 320);
      rafId = requestAnimationFrame(step);
    }};
    rafId = requestAnimationFrame(step);
    return () => {{
      cancelAnimationFrame(rafId);
    }};
  }});
</script>

<main class="rack-shell">
  <header class="rack-top">
    <div>
      <p class="rack-tag">{city} Hardware Acoustics &middot; 24-Bit DSP Core</p>
      <h1>{brand}</h1>
    </div>
    <div class="mode-bank" role="group" aria-label="Waveform topology">
      <button type="button" class="mode-btn" class:active={{mode === 'sine'}} onclick={{() => {{ mode = 'sine'; }}}}>Pure Sine</button>
      <button type="button" class="mode-btn" class:active={{mode === 'fold'}} onclick={{() => {{ mode = 'fold'; }}}}>Wavefolder</button>
      <button type="button" class="mode-btn" class:active={{mode === 'harmonic'}} onclick={{() => {{ mode = 'harmonic'; }}}}>Harmonic Bank</button>
    </div>
  </header>

  <section class="scope-frame" aria-label="Real-time oscilloscope">
    <div class="scope-meta">
      <span>OSC A: {{freqHz}} Hz</span>
      <span>FOLD: {{foldAmount.toFixed(1)}}x</span>
      <span>DETUNE: +{{detuneCents}} ct</span>
    </div>
    <svg viewBox="0 0 640 220" class="scope-svg" role="img" aria-label="Synthesizer waveform">
      <line x1="0" y1="110" x2="640" y2="110" class="grid-axis" />
      <line x1="320" y1="0" x2="320" y2="220" class="grid-axis" />
      <polyline points={{wavePoints}} class="wave-trace" />
    </svg>
  </section>

  <section class="control-deck" aria-label="Oscillator parameters">
    <label class="fader-card">
      <span class="fader-head"><span>Fundamental Pitch</span><strong>{{freqHz}} Hz</strong></span>
      <input type="range" min="80" max="660" step="2" bind:value={{freqHz}} />
    </label>
    <label class="fader-card">
      <span class="fader-head"><span>Wavefold Symmetry</span><strong>{{foldAmount.toFixed(1)}}x</strong></span>
      <input type="range" min="1" max="5" step="0.1" bind:value={{foldAmount}} />
    </label>
    <label class="fader-card">
      <span class="fader-head"><span>Sub-Oscillator Detune</span><strong>+{{detuneCents}} cents</strong></span>
      <input type="range" min="0" max="50" step="1" bind:value={{detuneCents}} />
    </label>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.5;
    overflow-x: clip;
  }}
  .rack-shell {{
    max-width: 1180px;
    margin: 0 auto;
    padding: 2rem 2rem 3rem;
    display: flex;
    flex-direction: column;
    gap: 1.75rem;
  }}
  .rack-top {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1.5rem;
    flex-wrap: wrap;
    border-bottom: 1px solid color-mix(in oklch, {ink} 18%, transparent);
    padding-bottom: 1.25rem;
  }}
  .rack-tag {{
    margin: 0 0 0.4rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: {accent};
    text-transform: uppercase;
    letter-spacing: 0.1em;
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.4rem, 4.2vw, 3.6rem);
    line-height: 1.05;
    letter-spacing: -0.025em;
  }}
  .mode-bank {{
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
  }}
  .mode-btn {{
    padding: 0.65rem 1rem;
    background: {panel};
    color: {ink};
    border: 1px solid color-mix(in oklch, {ink} 24%, transparent);
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    cursor: pointer;
  }}
  .mode-btn.active {{
    background: {accent};
    color: {bg};
    border-color: {accent};
    font-weight: 700;
  }}
  .scope-frame {{
    background: oklch(0.11 0.008 250);
    border: 1px solid color-mix(in oklch, {ink} 20%, transparent);
    padding: 1.25rem;
  }}
  .scope-meta {{
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: {muted};
    margin-bottom: 0.75rem;
  }}
  .scope-svg {{
    width: 100%;
    height: auto;
    display: block;
  }}
  .grid-axis {{
    stroke: color-mix(in oklch, {ink} 18%, transparent);
    stroke-width: 1;
    stroke-dasharray: 4 6;
  }}
  .wave-trace {{
    fill: none;
    stroke: {accent};
    stroke-width: 2.8;
    stroke-linejoin: round;
  }}
  .control-deck {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1.1rem;
  }}
  .fader-card {{
    background: {panel};
    border: 1px solid color-mix(in oklch, {ink} 16%, transparent);
    padding: 1.15rem;
    display: flex;
    flex-direction: column;
    gap: 0.85rem;
  }}
  .fader-head {{
    display: flex;
    justify-content: space-between;
    font-size: 0.9rem;
  }}
  .fader-head strong {{
    font-family: 'JetBrains Mono Variable', monospace;
    color: {accent};
  }}
  .fader-card input {{
    width: 100%;
    accent-color: {accent};
  }}
  @media (max-width: 860px) {{
    .rack-shell {{ padding: 1.25rem 1rem 2rem; }}
    .control-deck {{ grid-template-columns: 1fr; }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 3: Cartography & Bathymetric Atlases (OGL WebGL2 Contour Shader)
# ---------------------------------------------------------------------------
def render_cartography_ogl(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Archivo Variable")
    body = spec.get("body", "Rethink Sans Variable")
    bg = spec.get("bg", "oklch(0.14 0.02 230)")
    ink = spec.get("ink", "oklch(0.96 0.008 85)")
    muted = spec.get("muted", "oklch(0.84 0.015 85)")
    accent = spec.get("accent", "oklch(0.84 0.14 78)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}
  import {{ Mesh, Program, Renderer, Triangle }} from 'ogl';

  interface Transect {{
    id: string;
    label: string;
    depthM: number;
    coords: string;
    scale: number;
  }}

  const transects: Transect[] = [
    {{ id: 'north', label: 'North Sill', depthM: 420, coords: '69.64N 18.95E', scale: 4.5 }},
    {{ id: 'basin', label: 'Central Basin', depthM: 1280, coords: '69.51N 18.72E', scale: 7.2 }},
    {{ id: 'trench', label: 'Outer Shelf', depthM: 2140, coords: '69.38N 18.41E', scale: 9.6 }}
  ];

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let activeId = $state<string>('basin');
  let webglFallback = $state<boolean>(false);

  const active = $derived(transects.find((t) => t.id === activeId) ?? transects[0]);

  $effect(() => {{
    const canvas = canvasEl;
    if (!canvas) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let renderer: Renderer | null = null;
    let rafId = 0;

    try {{
      renderer = new Renderer({{ canvas, alpha: false, antialias: true, dpr: Math.min(window.devicePixelRatio || 1, 2) }});
      const gl = renderer.gl;
      const geometry = new Triangle(gl);
      const uniforms = {{
        uTime: {{ value: 0.6 }},
        uScale: {{ value: active.scale }}
      }};
      const program = new Program(gl, {{
        vertex: `
          attribute vec2 uv;
          attribute vec2 position;
          varying vec2 vUv;
          void main() {{
            vUv = uv;
            gl_Position = vec4(position, 0.0, 1.0);
          }}
        `,
        fragment: `
          precision highp float;
          varying vec2 vUv;
          uniform float uTime;
          uniform float uScale;
          void main() {{
            vec2 p = (vUv - 0.5) * uScale;
            float ridge = sin(p.x * 1.15 + uTime * 0.45) * cos(p.y * 1.15 - uTime * 0.35)
                        + 0.45 * sin((p.x - p.y) * 1.6 + uTime * 0.55);
            float iso = smoothstep(0.055, 0.012, abs(fract(ridge * 5.0) - 0.5));
            float major = smoothstep(0.08, 0.02, abs(fract(ridge * 1.25) - 0.5));
            vec3 abyss = vec3(0.05, 0.09, 0.14);
            vec3 shelf = vec3(0.11, 0.24, 0.28);
            vec3 shoal = vec3(0.76, 0.48, 0.22);
            vec3 inkLine = vec3(0.96, 0.88, 0.68);
            float h = clamp(ridge * 0.45 + 0.5, 0.0, 1.0);
            vec3 col = mix(abyss, shelf, smoothstep(0.0, 0.65, h));
            col = mix(col, shoal, smoothstep(0.62, 1.0, h) * 0.72);
            col = mix(col, inkLine, iso * 0.42);
            col = mix(col, vec3(1.0, 0.94, 0.78), major * 0.85);
            gl_FragColor = vec4(col, 1.0);
          }}
        `,
        uniforms
      }});
      const mesh = new Mesh(gl, {{ geometry, program }});

      const resize = () => {{
        if (!renderer || !canvas) return;
        const rect = canvas.getBoundingClientRect();
        renderer.setSize(Math.max(320, Math.floor(rect.width)), Math.max(240, Math.floor(rect.height)));
      }};
      resize();
      window.addEventListener('resize', resize);

      if (reduced) {{
        renderer.render({{ scene: mesh }});
      }} else {{
        const start = performance.now();
        const loop = (now: number) => {{
          uniforms.uTime.value = (now - start) * 0.001;
          uniforms.uScale.value = active.scale;
          renderer?.render({{ scene: mesh }});
          rafId = requestAnimationFrame(loop);
        }};
        rafId = requestAnimationFrame(loop);
      }}

      return () => {{
        cancelAnimationFrame(rafId);
        window.removeEventListener('resize', resize);
        const lose = gl.getExtension('WEBGL_lose_context');
        lose?.loseContext();
      }};
    }} catch {{
      webglFallback = true;
      return;
    }}
  }});
</script>

<main class="hydro-stage">
  {{#if webglFallback}}
    <div class="fallback-box">WebGL2 context unavailable &mdash; static bathymetry mode active.</div>
  {{:else}}
    <canvas bind:this={{canvasEl}} class="ogl-full" aria-label="Bathymetric contour field"></canvas>
  {{/if}}

  <header class="hud-top">
    <span class="eyebrow">{city} &middot; HYDROGRAPHIC SURVEY</span>
    <div class="transect-bar" role="group" aria-label="Bathymetric transects">
      {{#each transects as item (item.id)}}
        <button
          type="button"
          class="transect-btn"
          class:selected={{activeId === item.id}}
          onclick={{() => {{ activeId = item.id; }}}}
        >
          {{item.label}}
        </button>
      {{/each}}
    </div>
  </header>

  <section class="hud-bottom">
    <div class="hud-title">
      <h1>{brand}</h1>
      <p class="survey-caption">Acoustic multi-beam bathymetry calibrated to mean lower low water datum.</p>
    </div>
    <dl class="coord-strip">
      <div><dt class="meta-k">Transect</dt><dd>{{active.label}}</dd></div>
      <div><dt class="meta-k">Depth</dt><dd>-{{active.depthM}} m</dd></div>
      <div><dt class="meta-k">Datum</dt><dd>{{active.coords}}</dd></div>
    </dl>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.45;
    overflow-x: clip;
  }}
  .hydro-stage {{
    position: relative;
    min-height: 100svh;
    width: 100%;
    overflow: hidden;
  }}
  .ogl-full {{
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    z-index: 0;
  }}
  .fallback-box {{
    position: fixed;
    inset: 0;
    display: grid;
    place-items: center;
    font-family: 'JetBrains Mono Variable', monospace;
  }}
  .hud-top {{
    position: relative;
    z-index: 2;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    flex-wrap: wrap;
    padding: 1.5rem 2rem;
    background: linear-gradient(180deg, oklch(0.10 0.02 230 / 0.86), transparent);
  }}
  .eyebrow {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: {accent};
    letter-spacing: 0.12em;
    font-weight: 600;
  }}
  .transect-bar {{
    display: flex;
    gap: 0.45rem;
    flex-wrap: wrap;
  }}
  .transect-btn {{
    padding: 0.55rem 0.95rem;
    background: oklch(0.12 0.02 230 / 0.78);
    color: {ink};
    border: 1px solid oklch(0.96 0.008 85 / 0.45);
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.76rem;
    cursor: pointer;
  }}
  .transect-btn.selected {{
    background: {ink};
    color: {bg};
    border-color: {ink};
    font-weight: 700;
  }}
  .hud-bottom {{
    position: fixed;
    left: 2rem;
    right: 2rem;
    bottom: 2rem;
    z-index: 2;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1.5rem;
    flex-wrap: wrap;
    padding: 1.25rem 1.5rem;
    background: oklch(0.10 0.02 230 / 0.84);
    border-left: 3px solid {accent};
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(1.85rem, 3.2vw, 2.85rem);
    line-height: 1.04;
    letter-spacing: -0.02em;
    overflow-wrap: anywhere;
  }}
  .survey-caption {{
    margin: 0.35rem 0 0;
    font-family: '{body}', sans-serif;
    font-size: 0.92rem;
    color: {ink};
  }}
  .coord-strip {{
    margin: 0;
    display: flex;
    gap: 1.5rem;
    flex-wrap: wrap;
  }}
  .coord-strip dd {{
    margin: 0.15rem 0 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-weight: 600;
    font-size: 0.95rem;
  }}
  .meta-k {{
    display: block;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.72rem;
    color: {muted};
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }}
  @media (max-width: 760px) {{
    .hud-top {{ padding: 1rem; }}
    .hud-bottom {{
      position: relative;
      left: auto;
      right: auto;
      bottom: auto;
      margin: 12rem 1rem 1rem;
      padding: 1rem;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 4: Editorial Lookbooks & Art Monographs (Light Alabaster + GSAP Context)
# ---------------------------------------------------------------------------
def render_editorial_lookbook(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Cormorant Garamond")
    body = spec.get("body", "Newsreader Variable")
    bg = spec.get("bg", "oklch(0.97 0.006 85)")
    surface = spec.get("surface", "oklch(0.93 0.008 82)")
    ink = spec.get("ink", "oklch(0.15 0.010 70)")
    muted = spec.get("muted", "oklch(0.36 0.012 70)")
    accent = spec.get("accent", "oklch(0.45 0.14 25)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}
  import gsap from 'gsap';

  interface Plate {{
    id: string;
    folio: string;
    title: string;
    composition: string;
    essay: string;
    bars: number[];
  }}

  const plates: Plate[] = [
    {{ id: 'p1', folio: 'Plate 01', title: 'Raw Flax & Warp Tension', composition: '380 gsm unbleached Belgian linen', essay: 'Woven on shuttle looms with deliberate selvedge irregularity, capturing raking northern studio light.', bars: [78, 124, 92, 146] }},
    {{ id: 'p2', folio: 'Plate 02', title: 'Indigo Vat Immersion', composition: '420 gsm double-dipped twill', essay: 'Twelve cold-bath oxidations yield matte mineral depth without synthetic surface gloss.', bars: [112, 86, 152, 104] }},
    {{ id: 'p3', folio: 'Plate 03', title: 'Chalk Herringbone Study', composition: '310 gsm brushed wool-linen blend', essay: 'Architectural drape engineered for structured winter tailoring and crisp crease recovery.', bars: [94, 142, 118, 82] }}
  ];

  let rootEl = $state<HTMLElement | null>(null);
  let activeId = $state<string>('p1');
  const active = $derived(plates.find((p) => p.id === activeId) ?? plates[0]);

  $effect(() => {{
    const el = rootEl;
    if (!el) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;

    const ctx = gsap.context(() => {{
      gsap.to('.plate-glyph', {{
        y: -8,
        duration: 1.6,
        stagger: 0.12,
        repeat: -1,
        yoyo: true,
        ease: 'sine.inOut'
      }});
    }}, el);

    return () => {{
      ctx.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main class="monograph" bind:this={{rootEl}}>
  <header class="folio-bar">
    <span>{brand}</span>
    <span>{city} &middot; Archival Edition</span>
  </header>

  <section class="spread">
    <article class="copy-pane">
      <p class="folio-num">{{active.folio}}</p>
      <h1>{brand}</h1>
      <h2 class="plate-title">{{active.title}}</h2>
      <p class="essay">{{active.essay}}</p>
      <p class="comp-spec">{{active.composition}}</p>

      <nav class="plate-switcher" aria-label="Monograph plates">
        {{#each plates as pl (pl.id)}}
          <button
            type="button"
            class="plate-btn"
            class:is-current={{activeId === pl.id}}
            onclick={{() => {{ activeId = pl.id; }}}}
          >
            {{pl.folio}} &mdash; {{pl.title}}
          </button>
        {{/each}}
      </nav>
    </article>

    <figure class="plate-frame">
      <svg viewBox="0 0 360 400" class="plate-svg" role="img" aria-label="Editorial textile study">
        <rect x="20" y="20" width="320" height="360" class="frame-border" />
        {{#each active.bars as h, idx (idx)}}
          <rect
            class="plate-glyph"
            x={{54 + idx * 66}}
            y={{320 - h}}
            width="44"
            height={{h}}
            rx="2"
          />
        {{/each}}
        <line x1="42" y1="336" x2="318" y2="336" class="baseline" />
      </svg>
      <figcaption>{{active.folio}} &middot; {{active.composition}}</figcaption>
    </figure>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', serif;
    line-height: 1.6;
    overflow-x: clip;
  }}
  .monograph {{
    max-width: 1220px;
    margin: 0 auto;
    padding: 2rem 2.25rem 3.5rem;
  }}
  .folio-bar {{
    display: flex;
    justify-content: space-between;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: {muted};
    border-bottom: 1px solid color-mix(in oklch, {ink} 18%, transparent);
    padding-bottom: 1rem;
    margin-bottom: 2.5rem;
  }}
  .spread {{
    display: grid;
    grid-template-columns: minmax(0, 1.1fr) minmax(0, 0.9fr);
    gap: 3rem;
    align-items: start;
  }}
  .folio-num {{
    margin: 0 0 0.4rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    color: {accent};
    text-transform: uppercase;
  }}
  h1 {{
    margin: 0 0 0.6rem;
    font-family: '{display}', serif;
    font-size: clamp(2.8rem, 5vw, 4.3rem);
    font-weight: 600;
    line-height: 1.03;
  }}
  .plate-title {{
    margin: 0 0 1rem;
    font-family: '{display}', serif;
    font-size: 1.65rem;
    font-weight: 400;
    color: {muted};
  }}
  .essay {{
    margin: 0 0 1rem;
    font-size: 1.08rem;
    max-width: 52ch;
  }}
  .comp-spec {{
    margin: 0 0 1.75rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.82rem;
    color: {muted};
  }}
  .plate-switcher {{
    display: flex;
    flex-direction: column;
    gap: 0.55rem;
  }}
  .plate-btn {{
    padding: 0.85rem 1rem;
    text-align: left;
    background: transparent;
    color: {ink};
    border: 1px solid color-mix(in oklch, {ink} 22%, transparent);
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    cursor: pointer;
  }}
  .plate-btn.is-current {{
    background: {ink};
    color: {bg};
    border-color: {ink};
  }}
  .plate-frame {{
    margin: 0;
    background: {surface};
    padding: 1.5rem;
    border: 1px solid color-mix(in oklch, {ink} 16%, transparent);
  }}
  .plate-svg {{
    width: 100%;
    height: auto;
    display: block;
  }}
  .frame-border {{
    fill: none;
    stroke: color-mix(in oklch, {ink} 24%, transparent);
    stroke-width: 1.2;
  }}
  .plate-glyph {{
    fill: {accent};
  }}
  .baseline {{
    stroke: {ink};
    stroke-width: 1.5;
  }}
  figcaption {{
    margin-top: 0.9rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.76rem;
    color: {muted};
  }}
  @media (max-width: 880px) {{
    .monograph {{ padding: 1.25rem 1rem 2.5rem; }}
    .spread {{ grid-template-columns: 1fr; gap: 1.75rem; }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 5: Artisan Ceramics & Material E-Commerce (Warm Stoneware Light Storefront)
# ---------------------------------------------------------------------------
def render_ceramics_commerce(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Fraunces Variable")
    body = spec.get("body", "Plus Jakarta Sans Variable")
    bg = spec.get("bg", "oklch(0.95 0.016 74)")
    surface = spec.get("surface", "oklch(0.90 0.020 72)")
    ink = spec.get("ink", "oklch(0.17 0.018 52)")
    muted = spec.get("muted", "oklch(0.38 0.018 54)")
    accent = spec.get("accent", "oklch(0.47 0.12 38)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}

  interface Vessel {{
    id: string;
    name: string;
    glaze: 'Ash' | 'Iron' | 'Raw';
    tempC: number;
    weightG: number;
    priceUsd: number;
    dims: string;
  }}

  const vessels: Vessel[] = [
    {{ id: 'v1', name: 'Chawan No. 14', glaze: 'Ash', tempC: 1280, weightG: 310, priceUsd: 185, dims: '124 x 78 mm' }},
    {{ id: 'v2', name: 'Kyusu Teapot', glaze: 'Iron', tempC: 1265, weightG: 420, priceUsd: 260, dims: '148 x 92 mm' }},
    {{ id: 'v3', name: 'Tokkuri Carafe', glaze: 'Raw', tempC: 1300, weightG: 390, priceUsd: 210, dims: '88 x 176 mm' }}
  ];

  let glazeFilter = $state<'All' | 'Ash' | 'Iron' | 'Raw'>('All');
  let selectedId = $state<string>('v1');
  let kilnPulse = $state<number>(0);

  const visible = $derived(glazeFilter === 'All' ? vessels : vessels.filter((v) => v.glaze === glazeFilter));
  const selected = $derived(vessels.find((v) => v.id === selectedId) ?? vessels[0]);
  const curvePeakY = $derived(42 - Math.sin(kilnPulse) * 26);
  const heatBarPct = $derived(22 + Math.abs(Math.sin(kilnPulse * 0.8)) * 74);

  $effect(() => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;
    let rafId = 0;
    let last = performance.now();
    const tick = (now: number) => {{
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      kilnPulse += dt * 2.1;
      rafId = requestAnimationFrame(tick);
    }};
    rafId = requestAnimationFrame(tick);
    return () => {{
      cancelAnimationFrame(rafId);
    }};
  }});
</script>

<main class="kiln-store">
  <header class="store-head">
    <div>
      <p class="origin">{city} Wood-Fired Stoneware</p>
      <h1>{brand}</h1>
    </div>
    <div class="glaze-filters" role="group" aria-label="Filter by glaze">
      {{#each ['All', 'Ash', 'Iron', 'Raw'] as g (g)}}
        <button
          type="button"
          class="chip"
          class:active={{glazeFilter === g}}
          onclick={{() => {{ glazeFilter = g as 'All' | 'Ash' | 'Iron' | 'Raw'; }}}}
        >
          {{g}}
        </button>
      {{/each}}
    </div>
  </header>

  <section class="catalog-grid">
    {{#each visible as item (item.id)}}
      <button
        type="button"
        class="vessel-card"
        class:chosen={{selectedId === item.id}}
        onclick={{() => {{ selectedId = item.id; }}}}
      >
        <svg viewBox="0 0 180 140" class="vessel-svg" aria-hidden="true">
          <path d="M52 28 Q40 80 62 118 L118 118 Q140 80 128 28 Z" class="vessel-body" />
          <ellipse cx="90" cy="28" rx="38" ry="8" class="vessel-rim" />
        </svg>
        <strong class="v-name">{{item.name}}</strong>
        <span class="v-meta">{{item.glaze}} Glaze &middot; ${{item.priceUsd}}</span>
      </button>
    {{/each}}
  </section>

  <section class="kiln-detail">
    <div class="detail-copy">
      <h2>{{selected.name}}</h2>
      <p>Fired to {{selected.tempC}}&deg;C in reduction atmosphere. Dimensions {{selected.dims}}, weight {{selected.weightG}}g.</p>
      <div class="heat-track" aria-hidden="true">
        <div class="heat-fill" style="width: {{heatBarPct.toFixed(1)}}%"></div>
      </div>
    </div>
    <svg viewBox="0 0 320 90" class="kiln-svg" role="img" aria-label="Kiln temperature firing profile">
      <path d="M12 78 Q120 70 190 {{curvePeakY}} T308 74" class="kiln-curve" />
      <circle cx="190" cy={{curvePeakY}} r="8" class="kiln-dot" />
    </svg>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .kiln-store {{
    max-width: 1180px;
    margin: 0 auto;
    padding: 2rem 2rem 3.25rem;
    display: flex;
    flex-direction: column;
    gap: 2rem;
  }}
  .store-head {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1rem;
    flex-wrap: wrap;
    border-bottom: 1px solid color-mix(in oklch, {ink} 18%, transparent);
    padding-bottom: 1.25rem;
  }}
  .origin {{
    margin: 0 0 0.35rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    text-transform: uppercase;
    color: {accent};
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', serif;
    font-size: clamp(2.1rem, 4.5vw, 3.9rem);
    line-height: 1.05;
    overflow-wrap: anywhere;
  }}
  .glaze-filters {{
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
  }}
  .chip {{
    padding: 0.55rem 1rem;
    border: 1px solid color-mix(in oklch, {ink} 24%, transparent);
    background: transparent;
    color: {ink};
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    cursor: pointer;
  }}
  .chip.active {{
    background: {ink};
    color: {bg};
    border-color: {ink};
  }}
  .catalog-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1.25rem;
  }}
  .vessel-card {{
    background: {surface};
    border: 1px solid color-mix(in oklch, {ink} 16%, transparent);
    padding: 1.25rem;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
    color: {ink};
    cursor: pointer;
    text-align: left;
  }}
  .vessel-card.chosen {{
    border-color: {accent};
    box-shadow: inset 0 0 0 1px {accent};
  }}
  .vessel-svg {{ width: 100%; height: 120px; }}
  .vessel-body {{ fill: color-mix(in oklch, {ink} 82%, {accent}); }}
  .vessel-rim {{ fill: {accent}; }}
  .v-name {{ font-family: '{display}', serif; font-size: 1.2rem; }}
  .v-meta {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; color: {muted}; }}
  .kiln-detail {{
    background: {surface};
    border: 1px solid color-mix(in oklch, {ink} 16%, transparent);
    padding: 1.5rem;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 320px);
    gap: 1.5rem;
    align-items: center;
  }}
  .detail-copy h2 {{ margin: 0 0 0.4rem; font-family: '{display}', serif; }}
  .detail-copy p {{ margin: 0 0 0.75rem; color: {muted}; }}
  .heat-track {{ width: 100%; height: 12px; background: color-mix(in oklch, {ink} 14%, transparent); overflow: hidden; }}
  .heat-fill {{ height: 100%; background: {accent}; }}
  .kiln-svg {{ width: 100%; height: auto; }}
  .kiln-curve {{ fill: none; stroke: {accent}; stroke-width: 4; }}
  .kiln-dot {{ fill: {ink}; }}
  @media (max-width: 820px) {{
    .kiln-store {{ padding: 1.25rem 1rem 2rem; }}
    .catalog-grid {{ grid-template-columns: 1fr; }}
    .kiln-detail {{ grid-template-columns: minmax(0, 1fr); }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 6: 3D Hardware & Optical Stages (Three.js Procedural 3D Scene)
# ---------------------------------------------------------------------------
def render_three_hardware(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Unbounded Variable")
    body = spec.get("body", "Rethink Sans Variable")
    bg = spec.get("bg", "oklch(0.14 0.010 238)")
    surface = spec.get("surface", "oklch(0.19 0.014 238)")
    ink = spec.get("ink", "oklch(0.95 0.008 165)")
    muted = spec.get("muted", "oklch(0.78 0.012 165)")
    accent = spec.get("accent", "oklch(0.76 0.15 155)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}
  import * as THREE from 'three';

  const stops = ['T1.4', 'T2.0', 'T4.0', 'T8.0'] as const;
  let activeStop = $state<string>('T2.0');
  let stageEl = $state<HTMLDivElement | null>(null);
  let fallback = $state<boolean>(false);

  const speedFactor = $derived(activeStop === 'T1.4' ? 1.5 : activeStop === 'T2.0' ? 1.0 : activeStop === 'T4.0' ? 0.65 : 0.4);

  $effect(() => {{
    const host = stageEl;
    if (!host) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let renderer: THREE.WebGLRenderer | null = null;
    let rafId = 0;

    try {{
      const scene = new THREE.Scene();
      scene.background = new THREE.Color('#10151c');
      const camera = new THREE.PerspectiveCamera(42, Math.max(1, host.clientWidth) / Math.max(1, host.clientHeight), 0.1, 100);
      camera.position.set(0, 0.7, 5.2);

      renderer = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(Math.max(300, host.clientWidth), Math.max(260, host.clientHeight));
      host.innerHTML = '';
      host.appendChild(renderer.domElement);

      const group = new THREE.Group();
      const ringGeo = new THREE.TorusGeometry(1.35, 0.14, 24, 64);
      const innerGeo = new THREE.TorusGeometry(0.82, 0.08, 20, 48);
      const matOuter = new THREE.MeshStandardMaterial({{ color: '#58d8a8', metalness: 0.65, roughness: 0.28 }});
      const matInner = new THREE.MeshStandardMaterial({{ color: '#d6e4f0', metalness: 0.8, roughness: 0.2 }});
      const m1 = new THREE.Mesh(ringGeo, matOuter);
      const m2 = new THREE.Mesh(innerGeo, matInner);
      m2.rotation.x = Math.PI * 0.35;
      group.add(m1, m2);
      scene.add(group);

      const keyLight = new THREE.DirectionalLight('#ffffff', 2.4);
      keyLight.position.set(4, 5, 6);
      const ambLight = new THREE.AmbientLight('#8fb8d8', 1.1);
      scene.add(keyLight, ambLight);

      const resize = () => {{
        if (!renderer || !host) return;
        const w = Math.max(300, host.clientWidth);
        const h = Math.max(260, host.clientHeight);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
      }};
      window.addEventListener('resize', resize);

      if (reduced) {{
        group.rotation.set(0.35, 0.55, 0);
        renderer.render(scene, camera);
      }} else {{
        let last = performance.now();
        const loop = (now: number) => {{
          const dt = Math.min(0.05, (now - last) / 1000);
          last = now;
          group.rotation.y += dt * 0.9 * speedFactor;
          group.rotation.x += dt * 0.35 * speedFactor;
          renderer?.render(scene, camera);
          rafId = requestAnimationFrame(loop);
        }};
        rafId = requestAnimationFrame(loop);
      }}

      return () => {{
        cancelAnimationFrame(rafId);
        window.removeEventListener('resize', resize);
        ringGeo.dispose();
        innerGeo.dispose();
        matOuter.dispose();
        matInner.dispose();
        renderer?.dispose();
        host.innerHTML = '';
      }};
    }} catch {{
      fallback = true;
      return;
    }}
  }});
</script>

<main class="optics-grid">
  <section class="ctrl-panel">
    <p class="lab-kicker">{city} Precision Assembly &middot; Three.js 3D</p>
    <h1>{brand}</h1>
    <p class="desc">Procedural multi-element optical barrel rendered in real-time Three.js with deterministic GPU resource disposal.</p>
    <div class="stop-row" role="group" aria-label="Aperture T-stop">
      {{#each stops as st (st)}}
        <button type="button" class="stop-btn" class:active={{activeStop === st}} onclick={{() => {{ activeStop = st; }}}}>{{st}}</button>
      {{/each}}
    </div>
    <dl class="metrics">
      <div><dt>Active Stop</dt><dd>{{activeStop}}</dd></div>
      <div><dt>Rotation Rate</dt><dd>{{speedFactor.toFixed(2)}}x</dd></div>
    </dl>
  </section>

  <section class="viewport-box">
    {{#if fallback}}
      <div class="stage-fallback">WebGL renderer fallback active.</div>
    {{:else}}
      <div bind:this={{stageEl}} class="three-host" aria-label="Interactive 3D optical barrel"></div>
    {{/if}}
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.5;
    overflow-x: clip;
  }}
  .optics-grid {{
    max-width: 1260px;
    margin: 0 auto;
    padding: 2rem;
    display: grid;
    grid-template-columns: minmax(0, 420px) minmax(0, 1fr);
    gap: 2rem;
    align-items: stretch;
  }}
  .ctrl-panel {{
    background: {surface};
    border: 1px solid color-mix(in oklch, {ink} 16%, transparent);
    padding: 1.75rem;
    display: flex;
    flex-direction: column;
    gap: 1.15rem;
  }}
  .lab-kicker {{
    margin: 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.76rem;
    color: {accent};
    text-transform: uppercase;
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(1.65rem, 3.2vw, 2.8rem);
    line-height: 1.08;
    overflow-wrap: anywhere;
  }}
  .desc {{ margin: 0; color: {muted}; font-size: 0.96rem; }}
  .stop-row {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.45rem; }}
  .stop-btn {{
    padding: 0.65rem 0.5rem;
    background: transparent;
    color: {ink};
    border: 1px solid color-mix(in oklch, {ink} 24%, transparent);
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.82rem;
    cursor: pointer;
  }}
  .stop-btn.active {{
    background: {accent};
    color: {bg};
    border-color: {accent};
    font-weight: 700;
  }}
  .metrics {{
    margin: 0;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1rem;
    border-top: 1px solid color-mix(in oklch, {ink} 16%, transparent);
    padding-top: 1rem;
  }}
  dt {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.74rem; color: {muted}; text-transform: uppercase; }}
  dd {{ margin: 0.2rem 0 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 1.15rem; font-weight: 600; }}
  .viewport-box {{
    border: 1px solid color-mix(in oklch, {ink} 18%, transparent);
    background: oklch(0.11 0.010 238);
    min-height: 440px;
    overflow: hidden;
  }}
  .three-host {{ width: 100%; height: 440px; }}
  .stage-fallback {{ height: 440px; display: grid; place-items: center; font-family: 'JetBrains Mono Variable', monospace; }}
  @media (max-width: 900px) {{
    .optics-grid {{ grid-template-columns: minmax(0, 1fr); padding: 1.25rem 1rem; }}
    .ctrl-panel {{ padding: 1.1rem; }}
    .three-host {{ height: 300px; }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 7: Enterprise Calm Telemetry & Settlement Ledger (T0 Light Slate Paper)
# ---------------------------------------------------------------------------
def render_enterprise_ledger(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Bricolage Grotesque Variable")
    body = spec.get("body", "Rethink Sans Variable")
    bg = spec.get("bg", "oklch(0.90 0.036 118)")
    surface = spec.get("surface", "oklch(0.94 0.022 118)")
    ink = spec.get("ink", "oklch(0.14 0.022 155)")
    muted = spec.get("muted", "oklch(0.30 0.022 155)")
    accent = spec.get("accent", "oklch(0.42 0.14 28)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}

  interface LedgerRow {{
    id: string;
    ref: string;
    entity: string;
    status: 'Settled' | 'Pending' | 'Flagged';
    volume: string;
    timestamp: string;
    note: string;
  }}

  const rows: LedgerRow[] = [
    {{ id: 'r1', ref: 'STL-4012', entity: 'Nordic Bulk Carrier 04', status: 'Settled', volume: '14,820 MT', timestamp: '08:14 UTC', note: 'Customs manifest verified; berth cleared.' }},
    {{ id: 'r2', ref: 'STL-4019', entity: 'Baltic Reefer Express', status: 'Pending', volume: '6,410 MT', timestamp: '09:02 UTC', note: 'Awaiting harbor pilot sign-off at Quay 7.' }},
    {{ id: 'r3', ref: 'STL-4024', entity: 'Elbe Container Feeder', status: 'Flagged', volume: '11,250 MT', timestamp: '09:47 UTC', note: 'Temperature telemetry delta exceeds 0.4C tolerance.' }},
    {{ id: 'r4', ref: 'STL-4031', entity: 'Skagerrak LNG Shuttle', status: 'Settled', volume: '22,900 MT', timestamp: '10:15 UTC', note: 'Automated custody transfer logged.' }}
  ];

  let statusFilter = $state<'All' | 'Settled' | 'Pending' | 'Flagged'>('All');
  let query = $state<string>('');
  let selectedId = $state<string>('r1');

  const filtered = $derived(
    rows.filter((r) => {{
      const matchStatus = statusFilter === 'All' || r.status === statusFilter;
      const q = query.trim().toLowerCase();
      const matchQuery = !q || r.ref.toLowerCase().includes(q) || r.entity.toLowerCase().includes(q);
      return matchStatus && matchQuery;
    }})
  );
  const selected = $derived(rows.find((r) => r.id === selectedId) ?? rows[0]);
</script>

<main class="calm-console">
  <aside class="ledger-rail">
    <p class="desk-label">{city} &middot; T0 Calm</p>
    <h1>{brand}</h1>
    <svg viewBox="0 0 260 320" class="ledger-emblem" role="img" aria-label="Berth schematic">
      <rect x="8" y="8" width="244" height="304" class="emblem-frame" />
      <circle cx="110" cy="128" r="82" class="emblem-b" />
      <rect x="132" y="148" width="102" height="148" class="emblem-a" />
      <line x1="20" y1="160" x2="240" y2="160" class="emblem-line" />
    </svg>
    <div class="inspector" aria-label="Row inspection panel">
      <p class="ins-kicker">Selected Entry</p>
      <h2>{{selected.ref}}</h2>
      <p class="ins-entity">{{selected.entity}}</p>
      <dl class="ins-meta">
        <div><dt>Status</dt><dd>{{selected.status}}</dd></div>
        <div><dt>Volume</dt><dd>{{selected.volume}}</dd></div>
        <div><dt>Time</dt><dd>{{selected.timestamp}}</dd></div>
      </dl>
      <p class="ins-note">{{selected.note}}</p>
    </div>
  </aside>

  <section class="ledger-main">
    <div class="toolbar">
      <div class="filter-group" role="group" aria-label="Filter by status">
        {{#each ['All', 'Settled', 'Pending', 'Flagged'] as st (st)}}
          <button
            type="button"
            class="flt-btn"
            class:active={{statusFilter === st}}
            onclick={{() => {{ statusFilter = st as 'All' | 'Settled' | 'Pending' | 'Flagged'; }}}}
          >
            {{st}}
          </button>
        {{/each}}
      </div>
      <input type="search" class="search-input" placeholder="Search reference..." bind:value={{query}} aria-label="Search ledger" />
    </div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Reference</th>
            <th>Entity</th>
            <th>Status</th>
            <th>Volume</th>
          </tr>
        </thead>
        <tbody>
          {{#each filtered as row (row.id)}}
            <tr class:is-selected={{selectedId === row.id}} onclick={{() => {{ selectedId = row.id; }}}}>
              <td class="mono">{{row.ref}}</td>
              <td>{{row.entity}}</td>
              <td><span class="badge">{{row.status}}</span></td>
              <td class="mono">{{row.volume}}</td>
            </tr>
          {{/each}}
        </tbody>
      </table>
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.5;
    overflow-x: clip;
  }}
  .calm-console {{
    max-width: 1320px;
    margin: 0 auto;
    padding: 2rem;
    display: grid;
    grid-template-columns: minmax(0, 450px) minmax(0, 1fr);
    gap: 2.5rem;
    align-items: start;
  }}
  .ledger-rail {{
    display: flex;
    flex-direction: column;
    gap: 1.15rem;
  }}
  .desk-label {{
    margin: 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.76rem;
    color: {accent};
    text-transform: uppercase;
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.1rem, 3.4vw, 2.9rem);
    line-height: 1.06;
  }}
  .ledger-emblem {{ width: 100%; height: auto; display: block; }}
  .emblem-frame {{ fill: {surface}; stroke: {ink}; stroke-width: 2; }}
  .emblem-a {{ fill: {ink}; }}
  .emblem-b {{ fill: {accent}; }}
  .emblem-line {{ stroke: {bg}; stroke-width: 2; }}
  .ledger-main {{ display: flex; flex-direction: column; gap: 1.25rem; }}
  .toolbar {{ display: flex; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap; }}
  .filter-group {{ display: flex; gap: 0.45rem; flex-wrap: wrap; }}
  .flt-btn {{
    padding: 0.5rem 0.9rem;
    background: transparent;
    color: {ink};
    border: 1px solid color-mix(in oklch, {ink} 24%, transparent);
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    cursor: pointer;
  }}
  .flt-btn.active {{ background: {ink}; color: {bg}; border-color: {ink}; }}
  .search-input {{
    padding: 0.5rem 0.85rem;
    min-width: 220px;
    border: 1px solid color-mix(in oklch, {ink} 24%, transparent);
    background: {surface};
    color: {ink};
    font-family: inherit;
    font-size: 0.9rem;
  }}
  .table-wrap {{ overflow-x: auto; border-top: 2px solid {ink}; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.95rem; }}
  th, td {{ padding: 0.95rem 0.75rem; text-align: left; border-bottom: 1px solid color-mix(in oklch, {ink} 16%, transparent); }}
  th {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.74rem; text-transform: uppercase; color: {muted}; }}
  tbody tr {{ cursor: pointer; }}
  tbody tr.is-selected {{ background: color-mix(in oklch, {accent} 14%, {bg}); }}
  .mono {{ font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }}
  .badge {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.75rem; padding: 0.2rem 0.5rem; border: 1px solid {ink}; }}
  .inspector {{
    background: {ink};
    color: {bg};
    padding: 1.35rem;
  }}
  .ins-kicker {{ margin: 0 0 0.2rem; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.72rem; color: oklch(0.84 0.12 72); text-transform: uppercase; }}
  .inspector h2 {{ margin: 0 0 0.2rem; font-family: 'JetBrains Mono Variable', monospace; color: {bg}; }}
  .ins-entity {{ margin: 0 0 0.85rem; font-weight: 600; color: {bg}; }}
  .ins-meta {{ margin: 0 0 0.85rem; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.5rem; }}
  .ins-meta dt {{ font-size: 0.7rem; color: oklch(0.80 0.015 86); font-family: 'JetBrains Mono Variable', monospace; }}
  .ins-meta dd {{ margin: 0.15rem 0 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.82rem; color: {bg}; }}
  .ins-note {{ margin: 0; font-size: 0.88rem; color: oklch(0.86 0.012 86); }}
  @media (max-width: 900px) {{
    .calm-console {{ grid-template-columns: 1fr; padding: 1.25rem 1rem 2rem; }}
    .search-input {{ width: 100%; min-width: 0; }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 8: Interactive WebGL2 / OGL Thermal & Plasma Shaders (Full-Width Lab)
# ---------------------------------------------------------------------------
def render_ogl_shader(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Syne Variable")
    body = spec.get("body", "Space Grotesk Variable")
    bg = spec.get("bg", "oklch(0.10 0.006 38)")
    surface = spec.get("surface", "oklch(0.15 0.008 38)")
    ink = spec.get("ink", "oklch(0.98 0.004 80)")
    muted = spec.get("muted", "oklch(0.91 0.006 80)")
    accent = spec.get("accent", "oklch(0.84 0.12 52)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}
  import {{ Mesh, Program, Renderer, Triangle }} from 'ogl';

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let intensity = $state<number>(1.35);
  let pointerX = $state<number>(0.5);
  let pointerY = $state<number>(0.5);
  let fallback = $state<boolean>(false);

  $effect(() => {{
    const canvas = canvasEl;
    if (!canvas) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let renderer: Renderer | null = null;
    let rafId = 0;

    try {{
      renderer = new Renderer({{ canvas, alpha: false, antialias: true, dpr: Math.min(window.devicePixelRatio || 1, 2) }});
      const gl = renderer.gl;
      const geometry = new Triangle(gl);
      const uniforms = {{
        uTime: {{ value: 1.2 }},
        uGain: {{ value: intensity }},
        uMouse: {{ value: [0.5, 0.5] }}
      }};
      const program = new Program(gl, {{
        vertex: `
          attribute vec2 uv;
          attribute vec2 position;
          varying vec2 vUv;
          void main() {{
            vUv = uv;
            gl_Position = vec4(position, 0.0, 1.0);
          }}
        `,
        fragment: `
          precision highp float;
          varying vec2 vUv;
          uniform float uTime;
          uniform float uGain;
          uniform vec2 uMouse;
          void main() {{
            vec2 p = vUv * 2.0 - 1.0;
            vec2 m = uMouse * 2.0 - 1.0;
            float d = length(p - m * 0.35);
            float w = sin(p.x * 3.4 * uGain + uTime * 0.9) * cos(p.y * 2.8 - uTime * 0.7);
            float plume = exp(-d * 1.45) * 0.75 + 0.35 * sin(d * 6.0 - uTime * 1.6);
            float v = clamp(0.45 + 0.35 * w + 0.35 * plume, 0.0, 1.0);
            vec3 c1 = vec3(0.08, 0.07, 0.09);
            vec3 c2 = vec3(0.76, 0.24, 0.14);
            vec3 c3 = vec3(0.98, 0.74, 0.36);
            vec3 col = mix(c1, c2, smoothstep(0.15, 0.72, v));
            col = mix(col, c3, smoothstep(0.68, 0.98, v));
            gl_FragColor = vec4(col, 1.0);
          }}
        `,
        uniforms
      }});
      const mesh = new Mesh(gl, {{ geometry, program }});

      const resize = () => {{
        if (!renderer || !canvas) return;
        const rect = canvas.getBoundingClientRect();
        renderer.setSize(Math.max(320, Math.floor(rect.width)), Math.max(240, Math.floor(rect.height)));
      }};
      resize();
      window.addEventListener('resize', resize);

      if (reduced) {{
        renderer.render({{ scene: mesh }});
      }} else {{
        const start = performance.now();
        const frame = (now: number) => {{
          uniforms.uTime.value = (now - start) * 0.001;
          uniforms.uGain.value = intensity;
          uniforms.uMouse.value = [pointerX, pointerY];
          renderer?.render({{ scene: mesh }});
          rafId = requestAnimationFrame(frame);
        }};
        rafId = requestAnimationFrame(frame);
      }}

      return () => {{
        cancelAnimationFrame(rafId);
        window.removeEventListener('resize', resize);
        gl.getExtension('WEBGL_lose_context')?.loseContext();
      }};
    }} catch {{
      fallback = true;
      return;
    }}
  }});

  function handlePointer(e: PointerEvent) {{
    const el = e.currentTarget as HTMLCanvasElement;
    const rect = el.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      pointerX = (e.clientX - rect.left) / rect.width;
      pointerY = 1 - (e.clientY - rect.top) / rect.height;
    }}
  }}
</script>

<main class="shader-lab">
  <header class="lab-top">
    <div>
      <p class="lab-sub">{city} Thermal Field Bench &middot; GLSL Fragment Shader</p>
      <h1>{brand}</h1>
    </div>
    <label class="gain-slider">
      <span>Flux Intensity: <strong>{{intensity.toFixed(2)}}</strong></span>
      <input type="range" min="0.7" max="2.4" step="0.05" bind:value={{intensity}} />
    </label>
  </header>

  <section class="canvas-shell">
    {{#if fallback}}
      <div class="shader-fallback">WebGL2 context unavailable.</div>
    {{:else}}
      <canvas bind:this={{canvasEl}} onpointermove={{handlePointer}} class="shader-canvas" aria-label="Interactive thermal plume shader"></canvas>
    {{/if}}
  </section>

  <footer class="telemetry-row">
    <span>Pointer X: {{pointerX.toFixed(2)}}</span>
    <span>Pointer Y: {{pointerY.toFixed(2)}}</span>
    <span>Disposal: WEBGL_lose_context</span>
  </footer>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.5;
    overflow-x: clip;
  }}
  .shader-lab {{
    max-width: 1240px;
    margin: 0 auto;
    padding: 2rem 2rem 3rem;
    display: flex;
    flex-direction: column;
    gap: 1.5rem;
  }}
  .lab-top {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1.5rem;
    flex-wrap: wrap;
  }}
  .lab-sub {{
    margin: 0 0 0.35rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: {accent};
    text-transform: uppercase;
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.5rem, 4.5vw, 3.8rem);
    line-height: 1.04;
  }}
  .gain-slider {{
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
    min-width: 240px;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
  }}
  .gain-slider input {{ width: 100%; accent-color: {accent}; }}
  .canvas-shell {{
    border: 1px solid color-mix(in oklch, {ink} 20%, transparent);
    background: {surface};
    overflow: hidden;
  }}
  .shader-canvas {{ width: 100%; height: 430px; display: block; }}
  .shader-fallback {{ height: 430px; display: grid; place-items: center; font-family: 'JetBrains Mono Variable', monospace; }}
  .telemetry-row {{
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: {muted};
    border-top: 1px solid color-mix(in oklch, {ink} 16%, transparent);
    padding-top: 0.9rem;
  }}
  @media (max-width: 820px) {{
    .shader-lab {{ padding: 1.25rem 1rem 2rem; }}
    .shader-canvas {{ height: 300px; }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 9: Swiss Typographic Posters & GSAP Motion Choreography (Light Swiss Grid)
# ---------------------------------------------------------------------------
def render_gsap_swiss(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Archivo Variable")
    body = spec.get("body", "Newsreader Variable")
    bg = spec.get("bg", "oklch(0.97 0.004 95)")
    ink = spec.get("ink", "oklch(0.14 0.006 260)")
    muted = spec.get("muted", "oklch(0.35 0.008 260)")
    accent = spec.get("accent", "oklch(0.52 0.20 26)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}
  import gsap from 'gsap';

  let rootEl = $state<HTMLElement | null>(null);
  let cols = $state<2 | 3 | 4>(3);

  const specimens = [
    {{ code: 'S-01', title: 'Asymmetric Raster', ratio: '1 : 1.414', year: '1958' }},
    {{ code: 'S-02', title: 'Modular Hairline', ratio: '1 : 1.618', year: '1963' }},
    {{ code: 'S-03', title: 'Grotesque Hierarchy', ratio: '3 : 5 : 8', year: '1967' }},
    {{ code: 'S-04', title: 'Chromatic Vermilion', ratio: '4 : 9', year: '1971' }}
  ];

  $effect(() => {{
    const el = rootEl;
    if (!el) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;

    const ctx = gsap.context(() => {{
      gsap.to('.rule-bar', {{
        scaleX: 0.25,
        transformOrigin: 'left center',
        duration: 0.9,
        stagger: 0.12,
        repeat: -1,
        yoyo: true,
        ease: 'power2.inOut'
      }});
    }}, el);

    return () => {{
      ctx.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main class="swiss-poster" bind:this={{rootEl}}>
  <section class="poster-split">
    <svg viewBox="0 0 420 520" class="constructivist-svg" role="img" aria-label="Swiss constructivist poster">
      <rect x="0" y="0" width="420" height="520" class="cv-frame" />
      <circle cx="240" cy="196" r="138" class="cv-circle" />
      <rect x="34" y="54" width="220" height="44" class="cv-bar rule-bar" />
      <rect x="34" y="346" width="352" height="36" class="cv-ink" />
      <rect x="34" y="406" width="210" height="36" class="cv-bar rule-bar" />
    </svg>

    <div class="poster-col">
      <div class="poster-top">
        <span class="index-tag">{city} &middot; Swiss Archive</span>
        <div class="col-toggle" role="group" aria-label="Grid column density">
          <button type="button" class="grid-btn" class:on={{cols === 2}} onclick={{() => {{ cols = 2; }}}}>2 Col</button>
          <button type="button" class="grid-btn" class:on={{cols === 3}} onclick={{() => {{ cols = 3; }}}}>3 Col</button>
          <button type="button" class="grid-btn" class:on={{cols === 4}} onclick={{() => {{ cols = 4; }}}}>4 Col</button>
        </div>
      </div>
      <h1>{brand}</h1>
      <p class="manifesto">
        Objective grid systems, hairline spatial division, and disciplined GSAP choreography engineered for print-grade clarity.
      </p>
      <section class="specimen-grid" style="--cols: {{Math.min(cols, 2)}}">
        {{#each specimens as sp (sp.code)}}
          <article class="specimen-cell">
            <div class="rule-bar"></div>
            <span class="sp-code">{{sp.code}} &middot; {{sp.year}}</span>
            <h2>{{sp.title}}</h2>
            <p class="sp-ratio">Proportion {{sp.ratio}}</p>
          </article>
        {{/each}}
      </section>
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: oklch(0.89 0.052 74);
    color: {ink};
    font-family: '{body}', serif;
    line-height: 1.5;
    overflow-x: clip;
  }}
  .swiss-poster {{
    max-width: 1400px;
    margin: 0 auto;
    padding: 1.5rem 2rem;
  }}
  .poster-split {{
    display: grid;
    grid-template-columns: minmax(0, 520px) minmax(0, 1fr);
    gap: 2.5rem;
    align-items: start;
  }}
  .constructivist-svg {{ width: 100%; height: auto; display: block; }}
  .cv-frame {{ fill: oklch(0.84 0.062 72); stroke: {ink}; stroke-width: 5; }}
  .cv-circle {{ fill: {accent}; }}
  .cv-bar {{ fill: {ink}; }}
  .cv-ink {{ fill: {ink}; }}
  .poster-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    flex-wrap: wrap;
    border-bottom: 2px solid {ink};
    padding-bottom: 0.85rem;
    margin-bottom: 1.5rem;
  }}
  .index-tag {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: {muted};
  }}
  .col-toggle {{ display: flex; gap: 0.4rem; }}
  .grid-btn {{
    padding: 0.45rem 0.85rem;
    border: 1px solid {ink};
    background: transparent;
    color: {ink};
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    cursor: pointer;
  }}
  .grid-btn.on {{ background: {accent}; color: {bg}; border-color: {accent}; }}
  h1 {{
    margin: 0 0 0.85rem;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.8rem, 5vw, 4.4rem);
    font-weight: 700;
    line-height: 0.96;
    letter-spacing: -0.03em;
  }}
  .manifesto {{
    margin: 0 0 1.75rem;
    max-width: 52ch;
    font-size: 1.08rem;
  }}
  .specimen-grid {{
    display: grid;
    grid-template-columns: repeat(var(--cols, 2), minmax(0, 1fr));
    gap: 1.25rem;
  }}
  .specimen-cell {{
    border-top: 1px solid color-mix(in oklch, {ink} 28%, transparent);
    padding-top: 0.85rem;
  }}
  .rule-bar {{
    height: 14px;
    width: 100%;
    background: {accent};
    margin-bottom: 0.7rem;
  }}
  .sp-code {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.76rem; color: {muted}; }}
  .specimen-cell h2 {{ margin: 0.25rem 0 0.2rem; font-family: '{display}', sans-serif; font-size: 1.25rem; }}
  .sp-ratio {{ margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.8rem; color: {muted}; }}
  @media (max-width: 900px) {{
    .swiss-poster {{ padding: 1.25rem 1rem 2rem; }}
    .poster-split {{ grid-template-columns: 1fr; }}
    .specimen-grid {{ grid-template-columns: 1fr; }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Family 10: Lightweight-Charts v5 Financial & Energy Analytics (Precision Ivory)
# ---------------------------------------------------------------------------
def render_lwc_analytics(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Space Grotesk Variable")
    body = spec.get("body", "Rethink Sans Variable")
    bg = spec.get("bg", "oklch(0.92 0.024 108)")
    surface = spec.get("surface", "oklch(0.96 0.014 108)")
    ink = spec.get("ink", "oklch(0.16 0.025 155)")
    muted = spec.get("muted", "oklch(0.32 0.022 155)")
    accent = spec.get("accent", "oklch(0.42 0.12 155)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
{font_imports(display, body)}
  import {{ AreaSeries, ColorType, createChart, type Time }} from 'lightweight-charts';

  interface SeriesPreset {{
    id: string;
    label: string;
    unit: string;
    latest: string;
    points: Array<{{ time: Time; value: number }}>;
  }}

  const presets: SeriesPreset[] = [
    {{
      id: 'storage',
      label: 'Reservoir Storage',
      unit: 'GWh',
      latest: '418.4 GWh',
      points: [
        {{ time: '2026-01-01', value: 340 }},
        {{ time: '2026-02-01', value: 356 }},
        {{ time: '2026-03-01', value: 372 }},
        {{ time: '2026-04-01', value: 391 }},
        {{ time: '2026-05-01', value: 405 }},
        {{ time: '2026-06-01', value: 418.4 }}
      ]
    }},
    {{
      id: 'inflow',
      label: 'Meltwater Inflow',
      unit: 'm3/s',
      latest: '94.2 m3/s',
      points: [
        {{ time: '2026-01-01', value: 42 }},
        {{ time: '2026-02-01', value: 48 }},
        {{ time: '2026-03-01', value: 64 }},
        {{ time: '2026-04-01', value: 81 }},
        {{ time: '2026-05-01', value: 98 }},
        {{ time: '2026-06-01', value: 94.2 }}
      ]
    }}
  ];

  let chartHost = $state<HTMLDivElement | null>(null);
  let activeId = $state<string>('storage');
  const active = $derived(presets.find((p) => p.id === activeId) ?? presets[0]);

  $effect(() => {{
    const host = chartHost;
    if (!host) return;

    const chart = createChart(host, {{
      width: Math.max(300, host.clientWidth),
      height: 320,
      layout: {{
        background: {{ type: ColorType.Solid, color: '#fafaf7' }},
        textColor: '#1f242d'
      }},
      rightPriceScale: {{
        borderColor: '#d8dce3',
        scaleMargins: {{ top: 0.14, bottom: 0.12 }}
      }},
      timeScale: {{ borderColor: '#d8dce3' }}
    }});

    const area = chart.addSeries(AreaSeries, {{
      lineColor: '#1e5b8a',
      topColor: 'rgba(30, 91, 138, 0.28)',
      bottomColor: 'rgba(30, 91, 138, 0.02)',
      lineWidth: 2
    }});
    area.setData(active.points);
    chart.timeScale().fitContent();

    const ro = new ResizeObserver((entries) => {{
      const rect = entries[0]?.contentRect;
      if (rect && rect.width > 0) {{
        chart.applyOptions({{ width: Math.floor(rect.width) }});
      }}
    }});
    ro.observe(host);

    return () => {{
      ro.disconnect();
      chart.remove();
    }};
  }});
</script>

<main class="analytics-deck">
  <aside class="deck-rail">
    <p class="deck-tag">{city} Telemetry &middot; lightweight-charts v5</p>
    <h1>{brand}</h1>
    <svg viewBox="0 0 260 220" class="basin-gauge" role="img" aria-label="Basin telemetry gauge">
      <rect x="8" y="8" width="244" height="204" class="g-bg" />
      <circle cx="130" cy="110" r="74" class="g-core" />
      <line x1="130" y1="24" x2="130" y2="196" class="g-axis" />
      <line x1="32" y1="110" x2="228" y2="110" class="g-axis" />
    </svg>
    <div class="preset-bar" role="group" aria-label="Telemetry series">
      {{#each presets as p (p.id)}}
        <button type="button" class="p-btn" class:selected={{activeId === p.id}} onclick={{() => {{ activeId = p.id; }}}}>{{p.label}}</button>
      {{/each}}
    </div>
    <p class="latest-val">{{active.latest}}</p>
  </aside>

  <section class="chart-card">
    <div class="chart-meta">
      <span>Series: <strong>{{active.label}}</strong></span>
      <span>Unit: <strong>{{active.unit}}</strong></span>
    </div>
    <div bind:this={{chartHost}} class="lwc-host" aria-label="Time series area chart"></div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.5;
    overflow-x: clip;
  }}
  .analytics-deck {{
    max-width: 1320px;
    margin: 0 auto;
    padding: 2rem;
    display: grid;
    grid-template-columns: minmax(0, 380px) minmax(0, 1fr);
    gap: 2.5rem;
    align-items: center;
  }}
  .deck-rail {{ display: flex; flex-direction: column; gap: 1rem; }}
  .deck-tag {{
    margin: 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.76rem;
    color: {accent};
    text-transform: uppercase;
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.1rem, 3.4vw, 3rem);
    line-height: 1.06;
  }}
  .basin-gauge {{ width: 100%; height: auto; display: block; }}
  .g-bg {{ fill: oklch(0.88 0.032 108); stroke: {ink}; stroke-width: 3; }}
  .g-core {{ fill: {accent}; }}
  .g-axis {{ stroke: {bg}; stroke-width: 2; stroke-dasharray: 5 5; }}
  .preset-bar {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
  .p-btn {{
    padding: 0.6rem 1rem;
    background: transparent;
    color: {ink};
    border: 1px solid {ink};
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    cursor: pointer;
  }}
  .p-btn.selected {{ background: {ink}; color: {bg}; }}
  .latest-val {{ margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 1.6rem; font-weight: 700; }}
  .chart-card {{
    background: {surface};
    border-top: 3px solid {ink};
    padding: 1.35rem;
  }}
  .chart-meta {{
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.82rem;
    color: {muted};
    margin-bottom: 1rem;
  }}
  .chart-meta strong {{ color: {ink}; }}
  .lwc-host {{ width: 100%; height: 420px; }}
  @media (max-width: 900px) {{
    .analytics-deck {{ grid-template-columns: 1fr; padding: 1.25rem 1rem 2rem; }}
    .lwc-host {{ height: 300px; }}
  }}
</style>
"""


FAMILY_RENDERERS = {
    "horology": render_horology,
    "modular_audio": render_modular_audio,
    "cartography_ogl": render_cartography_ogl,
    "editorial_lookbook": render_editorial_lookbook,
    "ceramics_commerce": render_ceramics_commerce,
    "three_hardware": render_three_hardware,
    "enterprise_ledger": render_enterprise_ledger,
    "ogl_shader": render_ogl_shader,
    "gsap_swiss": render_gsap_swiss,
    "lwc_analytics": render_lwc_analytics,
}
