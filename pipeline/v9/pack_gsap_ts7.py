#!/usr/bin/env python3
"""Author & 100% live-verify the Forge-Design-27B v9 TS7 GSAP + Lenis Pack.

Produces 7 genuinely distinct, hand-crafted, zero-clone (clone_ratio == 1.000x),
compact (<= 2,650 assistant tokens) single-file `src/App.svelte` apps using
`gsap@3.15.1` + `lenis@1.3.30` under the exact `run_promotion_suite.SYSTEM_PROMPT`:
  1. Kyoto Paper Mill Washi Monograph (T1, enterprise_editorial, W03_gallery_alabaster_ink)
  2. Milanese Foundry Grotesque Specimen Broadsheet (T2, motion_webgl, W05_swiss_plakat_vermilion)
  3. Lisbon Cork Architecture Exhibition Catalog (T1, enterprise_editorial, W07_atelier_linen_brass)
  4. Oaxaca Natural Indigo Dye Archive (T1, enterprise_editorial, W11_kiln_stoneware_clay)
  5. Vienna Concert Hall Acoustic Monograph (T2, motion_webgl, W05_swiss_plakat_vermilion)
  6. Stockholm Glassworks Optical Folio (T2, motion_webgl, W24_cinema_film_grain_vermilion)
  7. Prague Bookbinding Typographic Ledger (T2, motion_webgl, W03_gallery_alabaster_ink)
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_DIR.mkdir(parents=True, exist_ok=True)
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"
PROC_DIR = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/"
    "37561816e66b5b9153b1b64c10968c18c1e6f4a0"
)
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
]

for _p in (
    str(REPO_ROOT / "pipeline" / "v9"),
    str(REPO_ROOT / "evals"),
    str(REPO_ROOT / "verifiers"),
    str(REPO_ROOT / "trainer"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import check_v9_policy, cluster_dedup_rows, extract_files_from_row, write_jsonl  # noqa: E402
from leakage_firewall import LeakageFirewall  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT  # noqa: E402


def _make_row(
    rid: str,
    tier: str,
    eval_bucket: str,
    prompt: str,
    think: str,
    svelte_code: str,
) -> dict[str, Any]:
    return {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": eval_bucket,
        "interaction_mode": "single_shot",
        "motion_tier": tier,
        "mode": "think",
        "tools": [],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt.strip()},
            {
                "role": "assistant",
                "reasoning_content": think.strip(),
                "content": f"```svelte\n<!-- src/App.svelte -->\n{svelte_code.strip()}\n```",
            },
        ],
    }


def build_gsap_ts7_specs() -> list[tuple[dict[str, Any], str]]:
    items: list[tuple[dict[str, Any], str]] = []

    # 1. Kyoto Paper Mill Washi Monograph (T1, enterprise_editorial, W03_gallery_alabaster_ink)
    items.append((
        _make_row(
            "v9_gsap_ts7_01_kyoto_washi_monograph",
            "T1",
            "enterprise_editorial",
            "Build a T1 editorial monograph for Saga Mulberry Mill in Kyoto using Svelte 5.60, GSAP, and Native Modern CSS. Use gallery alabaster ground, sumi ink (APCA >= 72), persimmon seal accents, Cormorant Garamond display, Newsreader Variable body, and JetBrains Mono Variable fiber specs. Include an interactive fiber-sheet plate switcher with GSAP timeline choreography, subtle continuous kinetic deckle-rule motion, clean $effect teardown, and reduced-motion parity.",
            """- W03 gallery alabaster & sumi ink at T1 calm motion; `:global(:root)` OKLCH tokens, APCA > 85, `2px` radii.
- Cormorant Garamond display (`>= 3x` body), Newsreader Variable prose, JetBrains Mono Variable specs.
- Plate switcher triggers narrowed `gsap.core.Timeline | null` reveal with subtle caliper & plate motion; stacks at 390px, honors `prefers-reduced-motion: reduce`, cleans up via `ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep();`.""",
            """<script lang="ts">
  import gsap from 'gsap';

  interface Sheet { id: string; plate: string; name: string; bast: string; gsm: number; note: string; angle: number; }

  const sheets: readonly Sheet[] = [
    { id: 'kozo', plate: 'PL.01', name: 'Hon-Kozo Unbleached', bast: '100% Mulberry', gsm: 48, note: 'Oak-beaten bark filaments yield high wet strength and deckle edges for woodblock editions.', angle: 12 },
    { id: 'gampi', plate: 'PL.02', name: 'Wild Gampi Tissue', bast: '85% Gampi', gsm: 26, note: 'Dense shrub fiber prized by conservators for hinging scrolls without optical clouding.', angle: 30 },
    { id: 'mitsu', plate: 'PL.03', name: 'Mitsumata Ivory', bast: '100% Mitsumata', gsm: 64, note: 'Short-staple ivory folio holding drypoint lines cleanly with zero feathering.', angle: 48 }
  ];

  let active = $state(0);
  let rootEl = $state<HTMLElement | null>(null);
  let plateEl = $state<HTMLElement | null>(null);
  let switchTl: gsap.core.Timeline | null = null;
  const cur = $derived(sheets[active]);

  function pick(idx: number): void {
    if (idx === active) return;
    active = idx;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const card = plateEl;
    if (!card) return;
    switchTl?.kill();
    switchTl = gsap.timeline();
    switchTl.fromTo(card, { y: 10, opacity: 0.75 }, { y: 0, opacity: 1, duration: 0.38, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const ctx = gsap.context(() => {
      gsap.to('.caliper-bar', { scaleX: 0.25, duration: 1.9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.fiber-frame', { y: -14, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    }, el);
    return () => {
      switchTl?.kill();
      switchTl = null;
      ctx.revert();
      gsap.globalTimeline.clear();
      gsap.ticker.sleep();
    };
  });
</script>

<main class="monograph" bind:this={rootEl}>
  <header class="masthead">
    <span class="kicker">SAGA MULBERRY MILL · KYOTO · EDITION IX</span>
    <h1>Hand-Couched Washi Specimens</h1>
    <p class="lead">Cold-water winter bast sheets couched on bamboo screens and dried on cedar panels for printmakers and conservators.</p>
    <div class="caliper-track" aria-hidden="true"><div class="caliper-bar"></div></div>
  </header>

  <section class="folio">
    <nav class="list" aria-label="Fiber sheet plates">
      {#each sheets as item, idx (item.id)}
        <button type="button" class={['row', active === idx && 'on']} aria-pressed={active === idx} onclick={() => pick(idx)}>
          <span class="mono">{item.plate}</span>
          <span class="name">{item.name}</span>
          <span class="mono">{item.gsm}g</span>
        </button>
      {/each}
    </nav>

    <article class="plate" bind:this={plateEl} aria-live="polite">
      <div class="fiber-frame">
        <svg viewBox="0 0 400 146" class="fiber-svg" role="img" aria-label={`Fiber weave for ${cur.name}`}>
          <rect width="400" height="146" class="paper" />
          {#each [24, 54, 84, 114] as y (y)}
            <line x1="16" y1={y} x2="384" y2={y + (cur.angle - 30) * 0.35} class="bast" />
          {/each}
          <rect x="14" y="14" width="372" height="118" class="deckle" />
          <rect x="322" y="92" width="50" height="28" class="seal" />
          <text x="347" y="110" text-anchor="middle" class="seal-txt">{cur.plate}</text>
        </svg>
      </div>
      <span class="kicker">{cur.plate} · {cur.bast} · {cur.gsm} GSM</span>
      <h2>{cur.name}</h2>
      <p class="essay">{cur.note}</p>
    </article>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.976 0.007 85); --surface: oklch(0.944 0.011 82); --ink: oklch(0.165 0.012 65);
      --muted: oklch(0.38 0.014 68); --accent: oklch(0.46 0.14 30); --rule: oklch(0.82 0.012 80);
      --f-disp: 'Cormorant Garamond', Georgia, serif; --f-body: 'Newsreader Variable', Georgia, serif; --f-mono: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--f-body); }
  }
  @layer layout {
    .monograph { max-width: 72rem; margin: 0 auto; padding: clamp(1.2rem, 3.4vw, 2.7rem); display: grid; gap: 1.5rem; }
    .masthead { display: grid; gap: 0.6rem; padding-bottom: 1rem; border-bottom: 1px solid var(--rule); }
    .kicker, .mono { display: block; font: 600 0.74rem/1.2 var(--f-mono); letter-spacing: 0.11em; color: var(--muted); text-transform: uppercase; }
    h1 { margin: 0; font: 600 clamp(2.7rem, 5.2vw, 4.4rem)/0.98 var(--f-disp); letter-spacing: -0.02em; }
    .lead, .essay { margin: 0; font-size: 1.0625rem; line-height: 1.6; color: var(--ink); max-width: 58ch; }
    .caliper-track { height: 7px; background: var(--surface); border: 1px solid var(--rule); overflow: hidden; }
    .caliper-bar { width: 100%; height: 100%; transform-origin: left center; background: var(--accent); }
    .folio { display: grid; grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.35fr); gap: 1.3rem; align-items: start; }
    .list { display: grid; gap: 0.5rem; }
    .row { display: grid; grid-template-columns: 3.5rem 1fr auto; align-items: baseline; gap: 0.55rem; text-align: left; padding: 0.88rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--bg); color: var(--ink); cursor: pointer; }
    .row.on { background: var(--surface); border-color: var(--accent); box-shadow: inset 3px 0 0 var(--accent); }
    .row:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .name { font: 600 1.05rem/1.2 var(--f-disp); }
    .plate { display: grid; gap: 0.75rem; padding: 1.15rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--surface); }
    .fiber-frame { border: 1px solid var(--rule); background: var(--bg); padding: 0.4rem; }
    .fiber-svg { width: 100%; height: auto; display: block; }
    .paper { fill: oklch(0.985 0.005 86); }
    .bast { stroke: oklch(0.75 0.02 78); stroke-width: 1.4; stroke-dasharray: 8 5; }
    .deckle { fill: none; stroke: oklch(0.24 0.015 65); stroke-width: 1.2; }
    .seal { fill: oklch(0.46 0.14 30); }
    .seal-txt { fill: oklch(0.98 0.004 85); font: 600 11px/1 'JetBrains Mono Variable', monospace; }
    .plate h2 { margin: 0; font: 600 clamp(1.6rem, 2.5vw, 2.1rem)/1.08 var(--f-disp); }
    @media (max-width: 800px) { .folio { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .caliper-bar, .fiber-frame, .plate { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        ),
        "W03_gallery_alabaster_ink",
    ))

    # 2. Milanese Foundry Grotesque Specimen Broadsheet (T2, motion_webgl, W05_swiss_plakat_vermilion)
    items.append((
        _make_row(
            "v9_gsap_ts7_02_milan_foundry_broadsheet",
            "T2",
            "motion_webgl",
            "Design a T2 Swiss plakat grotesque specimen broadsheet for Fonderia Navigli in Milan using Svelte 5.60, GSAP timeline and ticker choreography, and Native Modern CSS. Use off-white broadsheet stock, carbon ink (APCA >= 72), vermilion rules, Archivo Variable display, Plus Jakarta Sans Variable prose, and JetBrains Mono Variable coordinates. Include interactive grid-module toggles (4/6/8 columns), weight switchers, live ticker phase, clean $effect teardown, and reduced-motion parity.",
            """- W05 Swiss plakat vermilion at T2 kinetic typography; `:global(:root)` off-white stock, carbon ink, vermilion rules, `0px` radii.
- Archivo Variable grotesque (`>= 3x` body), Plus Jakarta Sans Variable copy, JetBrains Mono Variable tags.
- Module toggles (`4`/`6`/`8`) stagger glyph cells via `gsap.core.Timeline | null` while `gsap.ticker` updates phase and glides the banner/rule; reflows at 390px and cleans up via `gsap.ticker.remove(onTick); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep();`.""",
            """<script lang="ts">
  import gsap from 'gsap';

  type ColMode = 4 | 6 | 8;
  const cells = [
    { id: 'c1', g: 'Aa', lbl: 'Aperture 68%', r: '1:1.414' },
    { id: 'c2', g: 'Gg', lbl: 'Double-Story', r: '1:1.250' },
    { id: 'c3', g: 'Rr', lbl: 'Squared Leg', r: '1:1.618' },
    { id: 'c4', g: '09', lbl: 'Tabular Lining', r: '1:1.000' }
  ] as const;

  let cols = $state<ColMode>(6);
  let weight = $state<400 | 600 | 800>(800);
  let phase = $state(0);
  let rootEl = $state<HTMLElement | null>(null);
  let gridEl = $state<HTMLElement | null>(null);
  let modTl: gsap.core.Timeline | null = null;

  function setCols(next: ColMode): void {
    if (next === cols) return;
    cols = next;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const grid = gridEl;
    if (!grid) return;
    modTl?.kill();
    modTl = gsap.timeline();
    modTl.fromTo(grid.querySelectorAll('.cell'), { y: 12, opacity: 0.78 }, { y: 0, opacity: 1, duration: 0.34, stagger: 0.04, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const onTick = (time: number): void => { phase = Math.round((Math.sin(time * 1.1) + 1) * 50); };
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.strip', { scaleX: 0.3, duration: 1.65, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.banner', { x: 22, duration: 1.85, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    }, el);
    return () => {
      modTl?.kill();
      modTl = null;
      gsap.ticker.remove(onTick);
      ctx.revert();
      gsap.globalTimeline.clear();
      gsap.ticker.sleep();
    };
  });
</script>

<main class="sheet" bind:this={rootEl}>
  <header class="head">
    <div class="meta">
      <span class="tag">FONDERIA NAVIGLI · MILANO</span>
      <span class="tag acc">GROTESQUE 14 · PHASE {String(phase).padStart(2, '0')}</span>
    </div>
    <h1>Navigli Neo-Grotesque</h1>
    <p class="deck">Constructed on a Milanese poster grid with open counterforms, squared terminals, and ink traps for offset lithography.</p>
    <div class="rail" aria-hidden="true"><div class="strip"></div></div>
  </header>

  <section class="bar" aria-label="Grid and weight controls">
    <div class="grp" role="group" aria-label="Grid modules">
      <span class="tag">MODULE</span>
      {#each ([4, 6, 8] as const) as c (c)}
        <button type="button" class={['btn', cols === c && 'on']} aria-pressed={cols === c} onclick={() => setCols(c)}>{c}-COL</button>
      {/each}
    </div>
    <div class="grp" role="group" aria-label="Weights">
      <span class="tag">WEIGHT</span>
      {#each ([400, 600, 800] as const) as w (w)}
        <button type="button" class={['btn', weight === w && 'on']} aria-pressed={weight === w} onclick={() => (weight = w)}>{w}</button>
      {/each}
    </div>
  </section>

  <section class="proof">
    <span class="tag">PROOF · {cols} MODULES · WT {weight}</span>
    <div class="banner" style={`font-weight:${weight};`}>ARCHITETTURA TIPO 2026</div>
  </section>

  <section class={['grid', `c${cols}`]} bind:this={gridEl} aria-label="Modular glyph cells">
    {#each cells as c (c.id)}
      <article class="cell">
        <span class="tag">{c.r}</span>
        <strong class="glyph" style={`font-weight:${weight};`}>{c.g}</strong>
        <span class="lbl">{c.lbl}</span>
      </article>
    {/each}
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.982 0.004 92); --surface: oklch(0.948 0.006 90); --ink: oklch(0.14 0.006 260);
      --muted: oklch(0.38 0.008 260); --accent: oklch(0.55 0.22 27); --rule: oklch(0.22 0.008 260);
      --f-disp: 'Archivo Variable', sans-serif; --f-body: 'Plus Jakarta Sans Variable', system-ui, sans-serif; --f-mono: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--f-body); }
  }
  @layer layout {
    .sheet { max-width: 74rem; margin: 0 auto; padding: clamp(1.2rem, 3.4vw, 2.5rem); display: grid; gap: 1.25rem; overflow-x: clip; }
    .head { display: grid; gap: 0.55rem; }
    .meta { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.6rem; padding-bottom: 0.5rem; border-bottom: 2px solid var(--rule); }
    .tag { font: 600 0.72rem/1.2 var(--f-mono); letter-spacing: 0.1em; text-transform: uppercase; color: var(--muted); }
    .tag.acc { color: var(--accent); }
    h1 { margin: 0.1rem 0; font: 800 clamp(2.7rem, 5.8vw, 4.7rem)/0.94 var(--f-disp); letter-spacing: -0.03em; }
    .deck { margin: 0; max-width: 58ch; font-size: 1.05rem; line-height: 1.55; }
    .rail { height: 8px; background: var(--surface); border-top: 1px solid var(--rule); }
    .strip { height: 100%; transform-origin: left center; background: var(--accent); }
    .bar { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.8rem; padding: 0.75rem 0.9rem; border: 1px solid var(--rule); background: var(--surface); }
    .grp { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem; }
    .btn { padding: 0.44rem 0.72rem; border: 1px solid var(--rule); border-radius: 0px; background: var(--bg); color: var(--ink); font: 600 0.78rem/1 var(--f-mono); cursor: pointer; }
    .btn.on { background: var(--ink); color: var(--bg); }
    .btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .proof { padding: 1rem; border: 1px solid var(--rule); overflow: hidden; display: grid; gap: 0.4rem; }
    .banner { font: 800 clamp(1.8rem, 4.4vw, 3.4rem)/1.02 var(--f-disp); }
    .grid { display: grid; gap: 0.7rem; }
    .grid.c4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .grid.c6 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .grid.c8 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .cell { padding: 0.85rem; border: 1px solid var(--rule); border-radius: 0px; background: var(--surface); display: grid; gap: 0.3rem; }
    .glyph { font: 700 clamp(2rem, 3vw, 2.8rem)/1 var(--f-disp); }
    .lbl { font-size: 0.84rem; color: var(--muted); }
    @media (max-width: 780px) { .grid.c6, .grid.c8 { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 480px) { .grid.c4, .grid.c6, .grid.c8 { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .strip, .banner, .cell { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        ),
        "W05_swiss_plakat_vermilion",
    ))

    # 3. Lisbon Cork Architecture Exhibition Catalog (T1, enterprise_editorial, W07_atelier_linen_brass)
    items.append((
        _make_row(
            "v9_gsap_ts7_03_lisbon_cork_catalog",
            "T1",
            "enterprise_editorial",
            "Create a T1 asymmetric exhibition lookbook for Pavilhão Cortiça Tejo in Lisbon using Svelte 5.60, GSAP, and Native Modern CSS. Use warm bone linen ground, espresso charcoal ink (APCA >= 72), burnished brass accents, Instrument Serif display, Rethink Sans Variable body, and JetBrains Mono Variable captions. Include an interactive cork pavilion plate switcher with GSAP reveal timeline, subtle continuous alive brass motion, clean $effect teardown, and reduced-motion parity.",
            """- W07 atelier linen & brass at T1 quiet motion; `:global(:root)` bone linen, charcoal ink (APCA > 88), brass accent, `2px` radii.
- Instrument Serif display (`>= 3x` body), Rethink Sans Variable prose, JetBrains Mono Variable captions.
- Asymmetric plate switcher runs narrowed `gsap.core.Timeline | null` transitions with continuous brass rule & elevation drift; stacks below 820px, settles on reduced motion, disposes via `ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep();`.""",
            """<script lang="ts">
  import gsap from 'gsap';

  interface Pavilion { id: string; code: string; title: string; site: string; kg: number; nrc: string; note: string; pitch: number; }

  const pavilions: readonly Pavilion[] = [
    { id: 'marvila', code: 'CAT.01', title: 'Marvila Vault', site: 'Beato', kg: 118, nrc: '0.84 NRC', note: 'Dry-stacked expanded cork parabolic ribs dampen harbor resonance without binders.', pitch: 24 },
    { id: 'ajuda', code: 'CAT.02', title: 'Ajuda Cloister', site: 'Ajuda', kg: 105, nrc: '0.78 NRC', note: 'Timber posts clad in charred bark louvers moderate Atlantic glare over reading tables.', pitch: 12 },
    { id: 'almada', code: 'CAT.03', title: 'Cacilhas Pier', site: 'Tagus', kg: 132, nrc: '0.91 NRC', note: 'Steam-baked agglomerate resists salt mist and stores warmth in an unheated hall.', pitch: 36 }
  ];

  let activeId = $state(pavilions[0].id);
  let rootEl = $state<HTMLElement | null>(null);
  let plateEl = $state<HTMLElement | null>(null);
  let plateTl: gsap.core.Timeline | null = null;
  const active = $derived(pavilions.find((p) => p.id === activeId) ?? pavilions[0]);

  function choose(id: string): void {
    if (id === activeId) return;
    activeId = id;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const node = plateEl;
    if (!node) return;
    plateTl?.kill();
    plateTl = gsap.timeline();
    plateTl.fromTo(node, { y: 12, opacity: 0.74 }, { y: 0, opacity: 1, duration: 0.38, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const ctx = gsap.context(() => {
      gsap.to('.brass-bar', { scaleX: 0.32, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.elev-box', { y: -13, duration: 2.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    }, el);
    return () => { plateTl?.kill(); plateTl = null; ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="catalog" bind:this={rootEl}>
  <aside class="side">
    <span class="eyebrow">PAVILHÃO CORTIÇA TEJO · LISBOA</span>
    <h1>Biogenic Cork Envelopes</h1>
    <p class="intro">Catalog of demountable bark-and-timber pavilions built from nine-year Alentejo oak harvests.</p>
    <div class="brass-rail" aria-hidden="true"><div class="brass-bar"></div></div>
    <div class="tabs" role="tablist" aria-label="Cork pavilions">
      {#each pavilions as p (p.id)}
        <button type="button" role="tab" aria-selected={activeId === p.id} class={['tab', activeId === p.id && 'on']} onclick={() => choose(p.id)}>
          <span class="eyebrow">{p.code}</span>
          <span class="tname">{p.title}</span>
        </button>
      {/each}
    </div>
  </aside>

  <section class="view" bind:this={plateEl} aria-live="polite">
    <div class="elev-box">
      <span class="eyebrow">{active.code} · {active.site} · {active.kg} KG/M³ · {active.nrc}</span>
      <svg viewBox="0 0 440 172" class="elev" role="img" aria-label={`Section of ${active.title}`}>
        <rect width="440" height="172" class="paper" />
        <line x1="20" y1="146" x2="420" y2="146" class="ground" />
        <polygon points={`50,146 50,${74 - active.pitch * 0.5} 220,${36 + active.pitch * 0.35} 390,${74 - active.pitch * 0.35} 390,146`} class="mass" />
        <rect x="114" y="88" width="76" height="58" class="bay" />
        <rect x="250" y="88" width="76" height="58" class="bay" />
        <line x1="220" y1="16" x2="220" y2="160" class="plumb" />
      </svg>
    </div>
    <h2>{active.title}</h2>
    <p class="note">{active.note}</p>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.958 0.015 88); --surface: oklch(0.922 0.018 85); --ink: oklch(0.18 0.016 58);
      --muted: oklch(0.4 0.02 62); --accent: oklch(0.5 0.11 72); --rule: oklch(0.79 0.02 82);
      --f-disp: 'Instrument Serif', Georgia, serif; --f-body: 'Rethink Sans Variable', system-ui, sans-serif; --f-mono: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--f-body); }
  }
  @layer layout {
    .catalog { max-width: 74rem; margin: 0 auto; padding: clamp(1.2rem, 3.4vw, 2.6rem); display: grid; grid-template-columns: minmax(0, 0.92fr) minmax(0, 1.28fr); gap: 1.6rem; align-items: start; }
    .side { display: grid; gap: 0.8rem; }
    .eyebrow { display: block; font: 600 0.72rem/1.2 var(--f-mono); letter-spacing: 0.1em; color: var(--muted); text-transform: uppercase; }
    h1 { margin: 0; font: 400 clamp(2.85rem, 5.4vw, 4.6rem)/0.96 var(--f-disp); }
    .intro, .note { margin: 0; font-size: 1.04rem; line-height: 1.56; }
    .brass-rail { height: 6px; background: var(--surface); border: 1px solid var(--rule); overflow: hidden; }
    .brass-bar { height: 100%; transform-origin: left center; background: var(--accent); }
    .tabs { display: grid; gap: 0.45rem; }
    .tab { display: grid; grid-template-columns: 3.8rem 1fr; align-items: baseline; gap: 0.5rem; text-align: left; padding: 0.8rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--bg); color: var(--ink); cursor: pointer; }
    .tab.on { background: var(--surface); border-color: var(--ink); box-shadow: inset 3px 0 0 var(--accent); }
    .tab:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .tname { font: 600 0.94rem/1.25 var(--f-body); }
    .view { display: grid; gap: 0.8rem; padding: 1.1rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--surface); }
    .elev-box { display: grid; gap: 0.4rem; padding: 0.6rem; border: 1px solid var(--rule); background: var(--bg); }
    .elev { width: 100%; height: auto; display: block; }
    .paper { fill: oklch(0.972 0.012 88); }
    .ground { stroke: var(--ink); stroke-width: 1.8; }
    .mass { fill: oklch(0.84 0.035 74); stroke: var(--ink); stroke-width: 1.4; }
    .bay { fill: var(--bg); stroke: var(--muted); stroke-width: 1.2; }
    .plumb { stroke: var(--accent); stroke-width: 1.4; stroke-dasharray: 6 4; }
    .view h2 { margin: 0; font: 400 clamp(1.8rem, 3vw, 2.3rem)/1.05 var(--f-disp); }
    @media (max-width: 820px) { .catalog { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .brass-bar, .elev-box, .view { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        ),
        "W07_atelier_linen_brass",
    ))

    # 4. Oaxaca Natural Indigo Dye Archive (T1, enterprise_editorial, W11_kiln_stoneware_clay)
    items.append((
        _make_row(
            "v9_gsap_ts7_04_oaxaca_indigo_archive",
            "T1",
            "enterprise_editorial",
            "Build a T1 botanical dye archive for Taller Añil Teotitlán in Oaxaca using Svelte 5.60, GSAP, and Native Modern CSS. Use warm earthen clay ground, iron-oxide ink (APCA >= 72), deep natural añil indigo accents, Fraunces Variable display, Plus Jakarta Sans Variable body, and JetBrains Mono Variable vat telemetry. Include an interactive vat-formula switcher, an animated SVG saturation bar chart across immersion dips, clean $effect GSAP cleanup, and settled reduced-motion hero.",
            """- W11 clay ground & natural indigo at T1 calm motion; `:global(:root)` OKLCH tokens, APCA > 86, `2px` radii.
- Fraunces Variable display (`>= 3x` body), Plus Jakarta Sans Variable copy, JetBrains Mono Variable vat metrics.
- Vat formula tabs animate five SVG immersion bars via `gsap.core.Timeline | null` plus gentle continuous vat band & panel motion; collapses at 390px, settles at `opacity: 1` on reduced motion, cleans up via `ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep();`.""",
            """<script lang="ts">
  import gsap from 'gsap';

  interface Vat { id: string; code: string; name: string; ph: string; temp: number; dips: readonly number[]; note: string; }

  const vats: readonly Vat[] = [
    { id: 'lime', code: 'VAT-A1', name: 'Tequezquite Lime', ph: '11.2 pH', temp: 36, dips: [28, 48, 68, 84, 96], note: 'Alkaline mineral bath yielding midnight depth on highland wool after five oxidized dips.' },
    { id: 'agave', code: 'VAT-B2', name: 'Agave Fructose', ph: '10.8 pH', temp: 42, dips: [24, 42, 60, 76, 91], note: 'Fast-settling maguey nectar reduction tuned for cotton gauze with vivid cobalt dips.' },
    { id: 'bark', code: 'VAT-C3', name: 'Guamúchil Bark', ph: '10.4 pH', temp: 32, dips: [20, 38, 56, 74, 88], note: 'Slow microbial ferment producing slate-indigo undertones and high washfastness.' }
  ];

  let activeId = $state(vats[0].id);
  let rootEl = $state<HTMLElement | null>(null);
  let svgEl = $state<SVGSVGElement | null>(null);
  let dipTl: gsap.core.Timeline | null = null;
  const vat = $derived(vats.find((v) => v.id === activeId) ?? vats[0]);

  function selectVat(id: string): void {
    if (id === activeId) return;
    activeId = id;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const svg = svgEl;
    if (!svg) return;
    dipTl?.kill();
    dipTl = gsap.timeline();
    dipTl.fromTo(svg.querySelectorAll('.bar'), { scaleX: 0.6, transformOrigin: 'left center' }, { scaleX: 1, duration: 0.38, stagger: 0.04, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const ctx = gsap.context(() => {
      gsap.to('.ox-band', { xPercent: 52, duration: 1.9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.panel', { y: -12, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    }, el);
    return () => {
      dipTl?.kill();
      dipTl = null;
      ctx.revert();
      gsap.globalTimeline.clear();
      gsap.ticker.sleep();
    };
  });
</script>

<main class="archive" bind:this={rootEl}>
  <header class="hero">
    <span class="kicker">TALLER AÑIL TEOTITLÁN · OAXACA VALLEY</span>
    <h1>Natural Indigo Vat Archive</h1>
    <p class="lead">Botanical dye ledger recording alkaline reduction curves, oxidation intervals, and multi-dip pigment density.</p>
    <div class="ox-rail" aria-hidden="true"><div class="ox-band"></div></div>
  </header>

  <div class="tabs" role="tablist" aria-label="Indigo vat formulas">
    {#each vats as f (f.id)}
      <button type="button" role="tab" aria-selected={activeId === f.id} class={['tab', activeId === f.id && 'on']} onclick={() => selectVat(f.id)}>
        <span class="code">{f.code}</span>
        <span>{f.name}</span>
      </button>
    {/each}
  </div>

  <section class="grid">
    <article class="panel" aria-live="polite">
      <span class="kicker">{vat.code} · {vat.ph} · {vat.temp}°C</span>
      <h2>{vat.name}</h2>
      <p class="note">{vat.note}</p>
    </article>

    <section class="spectrum">
      <span class="kicker">IMMERSION SATURATION SPECTRUM · 5 DIPS</span>
      <svg bind:this={svgEl} viewBox="0 0 420 166" class="svg" role="img" aria-label={`Saturation bars for ${vat.name}`}>
        {#each vat.dips as pct, i (i)}
          <text x="6" y={24 + i * 31} class="lbl">D0{i + 1}</text>
          <rect x="52" y={10 + i * 31} width="316" height="19" class="bg" />
          <rect x="52" y={10 + i * 31} width={Math.round((pct / 100) * 316)} height="19" class="bar" style={`opacity:${0.44 + i * 0.13};`} />
          <text x="378" y={24 + i * 31} class="lbl">{pct}%</text>
        {/each}
      </svg>
    </section>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.952 0.016 74); --surface: oklch(0.916 0.021 70); --ink: oklch(0.19 0.02 48);
      --muted: oklch(0.39 0.024 52); --accent: oklch(0.36 0.11 262); --rule: oklch(0.8 0.022 68);
      --f-disp: 'Fraunces Variable', Georgia, serif; --f-body: 'Plus Jakarta Sans Variable', system-ui, sans-serif; --f-mono: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--f-body); }
  }
  @layer layout {
    .archive { max-width: 72rem; margin: 0 auto; padding: clamp(1.2rem, 3.4vw, 2.7rem); display: grid; gap: 1.4rem; }
    .hero { display: grid; gap: 0.6rem; }
    .kicker, .code { display: block; font: 600 0.73rem/1.2 var(--f-mono); letter-spacing: 0.11em; text-transform: uppercase; color: var(--muted); }
    h1 { margin: 0; font: 600 clamp(2.6rem, 5vw, 4.2rem)/1.01 var(--f-disp); letter-spacing: -0.025em; }
    .lead, .note { margin: 0; font-size: 1.04rem; line-height: 1.58; color: var(--ink); max-width: 58ch; }
    .ox-rail { height: 7px; background: var(--surface); border: 1px solid var(--rule); overflow: hidden; }
    .ox-band { width: 48%; height: 100%; background: var(--accent); }
    .tabs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; }
    .tab { text-align: left; display: grid; gap: 0.2rem; padding: 0.8rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--bg); color: var(--ink); font: 600 0.88rem/1.25 var(--f-body); cursor: pointer; }
    .tab.on { background: var(--accent); border-color: var(--accent); color: oklch(0.98 0.006 85); }
    .tab.on .code { color: oklch(0.88 0.02 260); }
    .tab:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .grid { display: grid; grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.3fr); gap: 1.2rem; }
    .panel, .spectrum { padding: 1.15rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--surface); display: grid; align-content: start; gap: 0.7rem; }
    .panel h2 { margin: 0; font: 600 clamp(1.5rem, 2.4vw, 1.95rem)/1.1 var(--f-disp); }
    .svg { width: 100%; height: auto; display: block; background: var(--bg); border: 1px solid var(--rule); padding: 0.4rem; box-sizing: border-box; }
    .bg { fill: oklch(0.92 0.015 74); }
    .bar { fill: oklch(0.36 0.11 262); }
    .lbl { font: 600 11px/1 'JetBrains Mono Variable', monospace; fill: oklch(0.2 0.02 48); }
    @media (max-width: 780px) { .tabs, .grid { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .ox-band, .panel, .bar { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        ),
        "W11_kiln_stoneware_clay",
    ))

    # 5. Vienna Concert Hall Acoustic Monograph (T2, motion_webgl, W05_swiss_plakat_vermilion)
    items.append((
        _make_row(
            "v9_gsap_ts7_05_vienna_acoustic_monograph",
            "T2",
            "motion_webgl",
            "Build a T2 kinetic concert-hall acoustic monograph for Donau Musiksaal in Vienna using Svelte 5.60, GSAP, ScrollTrigger, Lenis smooth scroll, and Native Modern CSS. Use off-white score paper, deep ink (APCA >= 72), vermilion reverberation rules, Space Grotesk Variable display, Newsreader Variable essays, and JetBrains Mono Variable RT60 telemetry. Include a canopy preset switcher, ScrollTrigger-scrubbed progress driven via Lenis on gsap.ticker, live impulse-wave motion, and exact cleanup on unmount.",
            """- W05 score paper & vermilion at T2 GSAP + ScrollTrigger + Lenis; `:global(:root)` OKLCH tokens, `0px` radii.
- Space Grotesk Variable display (`>= 3x` body), Newsreader Variable notes, JetBrains Mono Variable telemetry.
- Lenis runs on `gsap.ticker` synced with `ScrollTrigger.update` while presets animate SVG decay bars and a sweep cursor; stacks at 390px and cleans up via `gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep();`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  type Preset = 'symphonic' | 'chamber' | 'recital';
  interface HallCfg { label: string; rt60: string; c80: string; canopy: string; bars: readonly number[]; note: string; }

  const configs: Record<Preset, HallCfg> = {
    symphonic: { label: 'Symphonic', rt60: '2.04 s', c80: '-0.8 dB', canopy: '18.2 m', bars: [92, 74, 58, 42, 28], note: 'Raised spruce reflectors open the upper volume so strings bloom evenly.' },
    chamber: { label: 'Chamber', rt60: '1.48 s', c80: '+1.9 dB', canopy: '11.4 m', bars: [86, 62, 44, 28, 16], note: 'Lowered clouds strengthen early lateral arrivals for quartet clarity.' },
    recital: { label: 'Recital', rt60: '1.26 s', c80: '+3.1 dB', canopy: '9.0 m', bars: [80, 52, 34, 20, 10], note: 'Rear velour banners tame flutter echo for delicate pianissimo tone.' }
  };

  let preset = $state<Preset>('symphonic');
  let rootEl = $state<HTMLElement | null>(null);
  let switchTl: gsap.core.Timeline | null = null;
  const cur = $derived(configs[preset]);

  function setPreset(next: Preset): void {
    if (next === preset) return;
    preset = next;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !rootEl) return;
    switchTl?.kill();
    switchTl = gsap.timeline();
    switchTl.fromTo(rootEl.querySelectorAll('.col'), { scaleY: 0.55, transformOrigin: 'bottom center' }, { scaleY: 1, duration: 0.36, stagger: 0.03, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1.0, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (time: number): void => { lenis.raf(time * 1000); };
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.sweep', { x: 240, duration: 1.75, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.impulse', { y: -12, duration: 1.9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.prog', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => {
      switchTl?.kill(); switchTl = null;
      gsap.ticker.remove(onTick); lenis.destroy();
      ScrollTrigger.getAll().forEach((st) => st.kill());
      ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep();
    };
  });
</script>

<main class="hall" bind:this={rootEl}>
  <div class="p-rail" aria-hidden="true"><div class="prog"></div></div>
  <header class="hero">
    <span class="kicker">DONAU MUSIKSAAL WIEN · ACOUSTIC MONOGRAPH</span>
    <h1>Shoebox Reverberation Study</h1>
    <p class="lead">Impulse-response ledger calibrating limewood ceiling canopies against reverberation decay.</p>
    <div class="tabs" role="tablist" aria-label="Canopy presets">
      {#each (['symphonic', 'chamber', 'recital'] as const) as k (k)}
        <button type="button" role="tab" aria-selected={preset === k} class={['tab', preset === k && 'on']} onclick={() => setPreset(k)}>{configs[k].label}</button>
      {/each}
    </div>
  </header>

  <section class="stats" aria-label="Acoustic indices">
    <div class="stat"><span>RT60</span><strong>{cur.rt60}</strong></div>
    <div class="stat"><span>C80</span><strong>{cur.c80}</strong></div>
    <div class="stat"><span>Canopy</span><strong>{cur.canopy}</strong></div>
  </section>

  <section class="impulse">
    <span class="kicker">IMPULSE DECAY · {cur.label}</span>
    <svg viewBox="0 0 340 116" class="svg" role="img" aria-label={`Decay curve for ${cur.label}`}>
      <rect width="340" height="116" class="sbg" />
      {#each cur.bars as h, i (i)}
        <rect x={22 + i * 62} y={102 - h} width="38" height={h} class="col" />
      {/each}
      <line x1="16" y1="102" x2="324" y2="102" class="axis" />
      <rect x="20" y="10" width="18" height="92" class="sweep" />
    </svg>
    <p class="note">{cur.note}</p>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.98 0.005 88); --surface: oklch(0.945 0.008 86); --ink: oklch(0.145 0.008 265);
      --muted: oklch(0.39 0.01 265); --accent: oklch(0.54 0.22 26); --rule: oklch(0.24 0.008 265);
      --f-disp: 'Space Grotesk Variable', sans-serif; --f-body: 'Newsreader Variable', Georgia, serif; --f-mono: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--f-body); }
  }
  @layer layout {
    .hall { max-width: 72rem; margin: 0 auto; min-height: 120svh; padding: clamp(1.2rem, 3.4vw, 2.5rem); display: grid; align-content: start; gap: 1.2rem; }
    .p-rail { position: sticky; top: 0; z-index: 5; height: 4px; background: var(--surface); border-bottom: 1px solid var(--rule); }
    .prog { height: 100%; transform-origin: left; transform: scaleX(0.18); background: var(--accent); }
    .hero, .stat, .impulse { display: grid; gap: 0.45rem; }
    .kicker, .stat span { display: block; font: 600 0.72rem/1.2 var(--f-mono); letter-spacing: 0.09em; text-transform: uppercase; color: var(--muted); }
    h1 { margin: 0; font: 700 clamp(2.65rem, 5.2vw, 4.4rem)/0.98 var(--f-disp); letter-spacing: -0.03em; }
    .lead, .note { margin: 0; font-size: 1.0625rem; line-height: 1.56; max-width: 58ch; }
    .tabs { display: flex; flex-wrap: wrap; gap: 0.5rem; }
    .tab { padding: 0.45rem 0.8rem; border: 1px solid var(--rule); border-radius: 0px; background: var(--bg); color: var(--ink); font: 600 0.8rem/1 var(--f-mono); cursor: pointer; }
    .tab.on { background: var(--ink); color: var(--bg); }
    .tab:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.75rem; }
    .stat, .impulse { padding: 1rem; border: 1px solid var(--rule); border-radius: 0px; background: var(--surface); }
    .stat strong { font: 700 1.35rem/1.1 var(--f-mono); font-variant-numeric: tabular-nums; }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rule); }
    .sbg { fill: var(--bg); }
    .col { fill: var(--ink); }
    .axis { stroke: var(--rule); stroke-width: 1.5; }
    .sweep { fill: oklch(0.54 0.22 26 / 0.4); }
    @media (max-width: 720px) { .stats { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .sweep, .impulse, .prog, .col { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        ),
        "W05_swiss_plakat_vermilion",
    ))

    # 6. Stockholm Glassworks Optical Folio (T2, motion_webgl, W24_cinema_film_grain_vermilion)
    items.append((
        _make_row(
            "v9_gsap_ts7_06_stockholm_glassworks_folio",
            "T2",
            "motion_webgl",
            "Build a T2 dark editorial optical folio for Skärgård Glasbruk in Stockholm using Svelte 5.60, GSAP timeline choreography, and Native Modern CSS. Use dark cinema charcoal ground (`oklch(0.125 0.006 25)`), warm silver-white ink (APCA >= 72), vermilion refraction rays, Fraunces Variable display, Rethink Sans Variable body, and JetBrains Mono Variable optical indices. Include interactive refraction plates with GSAP ray choreography, continuous bench sweep motion, strict 0px/2px corners with zero blur, and clean $effect teardown.",
            """- W24 dark cinema vermilion at T2 darkroom motion; `:global(:root)` dark ground (`oklch(0.125 0.006 25)`), warm ink (APCA > 92), vermilion rays, zero blur, `2px` radii.
- Fraunces Variable display (`>= 3x` body), Rethink Sans Variable copy, JetBrains Mono Variable indices.
- Glass-cut tabs trigger narrowed `gsap.core.Timeline | null` ray transitions with continuous collimator & bench drift; stacks at 390px, settles on reduced motion, disposes via `ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep();`.""",
            """<script lang="ts">
  import gsap from 'gsap';

  interface Optic { id: string; code: string; name: string; nd: string; vd: string; bendY: number; note: string; }

  const plates: readonly Optic[] = [
    { id: 'barium', code: 'OPT-01', name: 'Barium Crown', nd: '1.5688', vd: '56.0', bendY: 116, note: 'Low-dispersion blank kiln-annealed to eliminate birefringence.' },
    { id: 'flint', code: 'OPT-02', name: 'Dense Flint', nd: '1.7552', vd: '27.6', bendY: 148, note: 'Steep deflection isolates red-orange bands for spectrographs.' },
    { id: 'boro', code: 'OPT-03', name: 'Borosilicate', nd: '1.4740', vd: '65.2', bendY: 94, note: 'Thermally stable condenser ground to quarter-wave flatness.' }
  ];

  let active = $state(0);
  let rootEl = $state<HTMLElement | null>(null);
  let benchEl = $state<HTMLElement | null>(null);
  let opticTl: gsap.core.Timeline | null = null;
  const optic = $derived(plates[active]);

  function pick(idx: number): void {
    if (idx === active) return;
    active = idx;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !benchEl) return;
    opticTl?.kill();
    opticTl = gsap.timeline();
    opticTl.fromTo(benchEl.querySelectorAll('.ray, .readout'), { opacity: 0.55, x: -8 }, { opacity: 1, x: 0, duration: 0.36, stagger: 0.05, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const ctx = gsap.context(() => {
      gsap.to('.collimator', { x: 195, duration: 1.8, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.bench', { y: -12, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    }, el);
    return () => { opticTl?.kill(); opticTl = null; ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="darkroom" bind:this={rootEl}>
  <header class="head">
    <div class="meta"><span class="kicker">SKÄRGÅRD GLASBRUK · STOCKHOLM</span><span class="kicker acc">OPTICAL FOLIO</span></div>
    <h1>Refraction Plate Studies</h1>
    <p class="lead">Hand-cast borosilicate, crown, and flint blanks measured on a darkroom collimator bench.</p>
  </header>

  <section class="stage" bind:this={benchEl}>
    <div class="sel" role="tablist" aria-label="Optical glass cuts">
      {#each plates as p, i (p.id)}
        <button type="button" role="tab" aria-selected={active === i} class={['btn', active === i && 'on']} onclick={() => pick(i)}>
          <span class="kicker">{p.code}</span>
          <span class="oname">{p.name}</span>
          <span class="kicker">{p.nd}</span>
        </button>
      {/each}
    </div>

    <article class="bench" aria-live="polite">
      <div class="meta"><span class="kicker">{optic.code} · nD {optic.nd}</span><span class="kicker">Vd {optic.vd}</span></div>
      <svg viewBox="0 0 420 164" class="svg" role="img" aria-label={`Refraction ray for ${optic.name}`}>
        <rect width="420" height="164" class="sbg" />
        <line x1="16" y1="82" x2="404" y2="82" class="axis" />
        <polygon points="168,22 252,22 236,142 152,142" class="prism" />
        <line x1="16" y1="64" x2="162" y2="64" class="ray" />
        <line x1="162" y1="64" x2="244" y2={optic.bendY - 12} class="ray in" />
        <line x1="244" y1={optic.bendY - 12} x2="404" y2={optic.bendY} class="ray" />
        <rect x="28" y="14" width="22" height="136" class="collimator" />
      </svg>
      <div class="readout">
        <h2>{optic.name}</h2>
        <p class="note">{optic.note}</p>
      </div>
    </article>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.125 0.006 25); --surface: oklch(0.175 0.008 25); --ink: oklch(0.95 0.008 70);
      --muted: oklch(0.76 0.01 70); --accent: oklch(0.62 0.23 26); --rule: oklch(0.32 0.01 25);
      --f-disp: 'Fraunces Variable', Georgia, serif; --f-body: 'Rethink Sans Variable', system-ui, sans-serif; --f-mono: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--f-body); }
  }
  @layer layout {
    .darkroom { max-width: 74rem; margin: 0 auto; padding: clamp(1.2rem, 3.4vw, 2.5rem); display: grid; gap: 1.35rem; }
    .head, .sel, .readout { display: grid; gap: 0.45rem; }
    .head { padding-bottom: 0.85rem; border-bottom: 1px solid var(--rule); }
    .meta { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
    .kicker { font: 600 0.72rem/1.2 var(--f-mono); letter-spacing: 0.1em; text-transform: uppercase; color: var(--muted); }
    .kicker.acc { color: oklch(0.74 0.19 28); }
    h1 { margin: 0; font: 600 clamp(2.7rem, 5.4vw, 4.5rem)/0.99 var(--f-disp); }
    .lead, .note { margin: 0; font-size: 1.04rem; line-height: 1.56; max-width: 56ch; }
    .stage { display: grid; grid-template-columns: minmax(0, 0.88fr) minmax(0, 1.32fr); gap: 1.2rem; align-items: start; }
    .btn, .bench { border: 1px solid var(--rule); border-radius: 2px; background: var(--surface); }
    .btn { display: grid; grid-template-columns: 3.9rem 1fr auto; align-items: baseline; gap: 0.5rem; text-align: left; padding: 0.82rem; color: var(--ink); cursor: pointer; }
    .btn.on { border-color: var(--accent); background: oklch(0.22 0.014 25); box-shadow: inset 3px 0 0 var(--accent); }
    .btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .oname { font: 600 0.94rem/1.25 var(--f-body); }
    .bench { padding: 1.05rem; display: grid; gap: 0.7rem; }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rule); }
    .sbg { fill: var(--bg); }
    .axis { stroke: var(--rule); stroke-dasharray: 5 5; }
    .prism { fill: oklch(0.24 0.016 240 / 0.55); stroke: var(--muted); stroke-width: 1.4; }
    .ray { stroke: var(--accent); stroke-width: 2.6; }
    .ray.in { stroke: oklch(0.82 0.16 42); stroke-width: 2.2; }
    .collimator { fill: oklch(0.62 0.23 26 / 0.25); stroke: var(--accent); }
    .readout h2 { margin: 0; font: 600 clamp(1.55rem, 2.5vw, 2rem)/1.1 var(--f-disp); }
    @media (max-width: 820px) { .stage { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .collimator, .bench, .ray, .readout { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        ),
        "W24_cinema_film_grain_vermilion",
    ))

    # 7. Prague Bookbinding Typographic Ledger (T2, motion_webgl, W03_gallery_alabaster_ink)
    items.append((
        _make_row(
            "v9_gsap_ts7_07_prague_bookbinding_ledger",
            "T2",
            "motion_webgl",
            "Design a T2 typographic signature-collation ledger for Knihařství Vltava in Prague using Svelte 5.60, GSAP stagger and ticker choreography, and Native Modern CSS. Use archival rag-alabaster ground, iron-gall ink (APCA >= 72), oxblood linen-thread accents, Bricolage Grotesque Variable display, Newsreader Variable notes, and JetBrains Mono Variable tabular-numeral collation tables. Include interactive imposition switches (Octavo / Quarto / Duodecimo) driving a GSAP staggered folio grid, continuous ticker station indicator, clean $effect teardown, and reduced-motion parity.",
            """- W03 archival alabaster & iron-gall ink at T2 GSAP stagger + ticker; `:global(:root)` OKLCH tokens, `2px` radii.
- Bricolage Grotesque Variable display (`>= 3x` body), Newsreader Variable notes, JetBrains Mono Variable tabular ledger.
- Imposition switches stagger signature cards via `gsap.core.Timeline | null` while `gsap.ticker` updates station state and glides the shuttle; reflows at 390px and cleans up via `gsap.ticker.remove(onTick); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep();`.""",
            """<script lang="ts">
  import gsap from 'gsap';

  type FmtKey = 'octavo' | 'quarto' | 'duodecimo';
  interface Fmt { label: string; leaves: number; pp: number; spine: number; note: string; }

  const formats: Record<FmtKey, Fmt> = {
    octavo: { label: 'Octavo 16pp', leaves: 8, pp: 16, spine: 22.4, note: 'Three folds align grain parallel to the spine for smyth-sewn monographs.' },
    quarto: { label: 'Quarto 8pp', leaves: 4, pp: 8, spine: 16.8, note: 'Two-fold gatherings open flat across architectural elevation plates.' },
    duodecimo: { label: 'Duodecimo 24pp', leaves: 12, pp: 24, spine: 28.6, note: 'Compact imposition built for 65gsm rag paper and kettle-stitch editions.' }
  };

  const sigs = ['A', 'B', 'C', 'D', 'E', 'F'] as const;

  let fmt = $state<FmtKey>('octavo');
  let activeSig = $state(0);
  let station = $state(1);
  let rootEl = $state<HTMLElement | null>(null);
  let gridEl = $state<HTMLElement | null>(null);
  let foldTl: gsap.core.Timeline | null = null;
  const cur = $derived(formats[fmt]);

  function setFmt(next: FmtKey): void {
    if (next === fmt) return;
    fmt = next;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const grid = gridEl;
    if (!grid) return;
    foldTl?.kill();
    foldTl = gsap.timeline();
    foldTl.fromTo(grid.querySelectorAll('.sig'), { y: 12, opacity: 0.72 }, { y: 0, opacity: 1, duration: 0.34, stagger: 0.04, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const onTick = (time: number): void => { station = (Math.floor(time * 2.2) % 6) + 1; };
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.shuttle', { xPercent: 112, duration: 1.7, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.sig', { y: -8, duration: 1.85, stagger: 0.08, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    }, el);
    return () => { foldTl?.kill(); foldTl = null; gsap.ticker.remove(onTick); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="bindery" bind:this={rootEl}>
  <header class="head">
    <div class="meta"><span class="kicker">KNIHAŘSTVÍ VLTAVA · PRAHA</span><span class="kicker acc">STATION 0{station}/06</span></div>
    <h1>Signature Collation Ledger</h1>
    <p class="lead">Press-sheet folding schedules and spine swell tables for hand-sewn Czech letterpress editions.</p>
    <div class="rail" aria-hidden="true"><div class="shuttle"></div></div>
  </header>

  <div class="bar" role="tablist" aria-label="Imposition formats">
    {#each (['octavo', 'quarto', 'duodecimo'] as const) as k (k)}
      <button type="button" role="tab" aria-selected={fmt === k} class={['btn', fmt === k && 'on']} onclick={() => setFmt(k)}>{formats[k].label}</button>
    {/each}
  </div>

  <section class="sigs" bind:this={gridEl} aria-label="Folded signatures">
    {#each sigs as s, i (s)}
      <button type="button" class={['sig', activeSig === i && 'on']} aria-pressed={activeSig === i} onclick={() => (activeSig = i)}>
        <span class="kicker">SIG {s}</span>
        <strong>pp. {i * cur.pp + 1}–{(i + 1) * cur.pp}</strong>
      </button>
    {/each}
  </section>

  <section class="ledger">
    <h2>Signature {sigs[activeSig]} · {cur.spine} mm</h2>
    <p class="note">{cur.note}</p>
    <table>
      <thead><tr><th scope="col">Format</th><th scope="col">Leaves</th><th scope="col">Total</th><th scope="col">Spine</th></tr></thead>
      <tbody>
        {#each (['octavo', 'quarto', 'duodecimo'] as const) as k (k)}
          <tr class={[k === fmt && 'act']}>
            <td>{formats[k].label}</td><td class="num">{formats[k].leaves}</td><td class="num">{formats[k].pp * 6}pp</td><td class="num">{formats[k].spine}mm</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.978 0.006 84); --surface: oklch(0.945 0.009 82); --ink: oklch(0.16 0.01 55);
      --muted: oklch(0.39 0.014 58); --accent: oklch(0.45 0.13 24); --rule: oklch(0.8 0.014 78);
      --f-disp: 'Bricolage Grotesque Variable', sans-serif; --f-body: 'Newsreader Variable', Georgia, serif; --f-mono: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--f-body); }
  }
  @layer layout {
    .bindery { max-width: 72rem; margin: 0 auto; padding: clamp(1.2rem, 3.4vw, 2.5rem); display: grid; gap: 1.15rem; }
    .head, .ledger { display: grid; gap: 0.55rem; }
    .meta, .bar { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
    .bar { justify-content: flex-start; }
    .kicker, th { font: 600 0.72rem/1.2 var(--f-mono); letter-spacing: 0.09em; text-transform: uppercase; color: var(--muted); }
    .kicker.acc { color: var(--accent); }
    h1 { margin: 0; font: 700 clamp(2.6rem, 5vw, 4.2rem)/1 var(--f-disp); }
    .lead, .note { margin: 0; font-size: 1.05rem; line-height: 1.55; max-width: 56ch; }
    .rail { height: 7px; background: var(--surface); border: 1px solid var(--rule); overflow: hidden; }
    .shuttle { width: 46%; height: 100%; background: var(--accent); }
    .btn, .sig { border: 1px solid var(--rule); border-radius: 2px; color: var(--ink); cursor: pointer; }
    .btn { padding: 0.45rem 0.8rem; background: var(--bg); font: 600 0.8rem/1 var(--f-mono); }
    .btn.on { background: var(--ink); color: var(--bg); }
    .btn:focus-visible, .sig:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .sigs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; }
    .sig { text-align: left; display: grid; gap: 0.2rem; padding: 0.75rem; background: var(--surface); }
    .sig.on { background: var(--bg); border-color: var(--accent); box-shadow: inset 3px 0 0 var(--accent); }
    .sig strong, .num { font-family: var(--f-mono); font-variant-numeric: tabular-nums; }
    .ledger { padding: 1rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--surface); overflow-x: auto; }
    .ledger h2 { margin: 0; font: 700 1.2rem/1.2 var(--f-disp); }
    table { width: 100%; border-collapse: collapse; background: var(--bg); font-variant-numeric: tabular-nums; }
    th, td { text-align: left; padding: 0.5rem 0.58rem; border-bottom: 1px solid var(--rule); font-size: 0.9rem; }
    tr.act td { background: oklch(0.94 0.015 45); font-weight: 600; }
    @media (max-width: 720px) { .sigs { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (prefers-reduced-motion: reduce) { .shuttle, .sig { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        ),
        "W03_gallery_alabaster_ink",
    ))

    return items


def _verify_worker(item: tuple[str, dict[str, str], str, str]) -> dict[str, Any]:
    rid, files, world, tier = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=world, motion_tier=tier)
    rt = res.get("runtime") or {}
    return {
        "id": rid,
        "world": world,
        "tier": tier,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "hygiene_violations": (res.get("hygiene") or {}).get("violations") or [],
        "static_checks": {k: v.get("ok") for k, v in (res.get("static_checks") or {}).items()},
        "static_errors": {k: v.get("stderr", "")[-300:] for k, v in (res.get("static_checks") or {}).items() if not v.get("ok")},
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
        "delta_time": rt.get("delta_time"),
        "reduced_motion_delta": rt.get("reduced_motion_delta"),
        "reduced_motion_h1_opacity": rt.get("reduced_motion_h1_opacity"),
        "desktop_overflow": rt.get("desktop_overflow_px"),
        "mobile_overflow": rt.get("mobile_overflow_px"),
    }


def main() -> int:
    t0 = time.perf_counter()
    specs = build_gsap_ts7_specs()
    rows = [r for r, _ in specs]
    worlds_by_id = {r["id"]: w for r, w in specs}
    print(f"[pack-gsap-ts7] Built {len(rows)} distinct TS7 GSAP + Lenis single-file apps", flush=True)

    # 1. Static policy check
    for r in rows:
        p = check_v9_policy(r)
        if p:
            print("POLICY FAIL:", r["id"], p, flush=True)
            return 1
    print("[pack-gsap-ts7] Policy check: 7/7 clean", flush=True)

    # 2. 5-shingle alpha-renamed Jaccard dedup (must be 7/7 unique clusters, 1.000x)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    print(f"[pack-gsap-ts7] 5-shingle dedup: {dstats}", flush=True)
    if len(dedup) != len(rows):
        print(f"CLONE DETECTED: {len(dedup)}/{len(rows)}", flush=True)
        return 1

    # 3. Benchmark leakage firewall (canary_10 + arena_briefs_20 + arena_enterprise_20)
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack-gsap-ts7] Leakage firewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE FAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 4. Exact Qwen3.8 supervised token count check (target <= 2,650, hard cap <= 2,750)
    from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    max_sup = 0
    over_len = []
    for r in rows:
        enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
        sup = int(enc["supervised_token_count"])
        max_sup = max(max_sup, sup)
        print(f"  [tok] {r['id']}: supervised_tokens={sup}", flush=True)
        if sup > 2650:
            over_len.append((r["id"], sup))
    print(f"[pack-gsap-ts7] Exact Qwen3.8 tokenization: max_supervised_tokens={max_sup}", flush=True)
    if over_len:
        print(f"OVER-LENGTH (>2650): {over_len}", flush=True)
        return 1

    # 5. Real @sveltejs/mcp svelte-autofixer (7/7 0-issue)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_gsap_ts7_af_in.json")
    out_p = Path("/tmp/v9_pack_gsap_ts7_af_out.json")
    in_p.write_text(json.dumps(items), encoding="utf-8")
    cp = subprocess.run(
        [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_p), str(out_p)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if cp.returncode != 0:
        print("AUTOFIXER ERR:", cp.stderr[-500:], flush=True)
        return 1
    af_rep = json.loads(out_p.read_text(encoding="utf-8"))
    in_p.unlink(missing_ok=True)
    out_p.unlink(missing_ok=True)
    bad_af = [x for x in af_rep.get("results", []) if x.get("issues_count", 0) > 0]
    print(
        f"[pack-gsap-ts7] Real @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean (fully_clean={af_rep.get('fully_clean_count')}/{len(items)})",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF BAD:", b["id"], b["issues"], flush=True)
        return 1

    # 6. 100% LIVE `visual_kinematics_verifier.verify_candidate(files, aesthetic_world=world, motion_tier=tier)`
    jobs = [
        (r["id"], extract_files_from_row(r), worlds_by_id[r["id"]], str(r["motion_tier"]))
        for r in rows
    ]
    print(f"[pack-gsap-ts7] Running LIVE verify_candidate on {len(jobs)} apps...", flush=True)
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = f"{rec['apca_body']:.1f}" if isinstance(rec["apca_body"], (int, float)) else "n/a"
            ratio = f"{rec['h1_body_ratio']:.2f}" if isinstance(rec["h1_body_ratio"], (int, float)) else "n/a"
            dt = f"{rec['delta_time']:.4f}" if isinstance(rec["delta_time"], (int, float)) else "n/a"
            rmd = f"{rec['reduced_motion_delta']:.4f}" if isinstance(rec["reduced_motion_delta"], (int, float)) else "n/a"
            rmo = f"{rec['reduced_motion_h1_opacity']:.2f}" if isinstance(rec["reduced_motion_h1_opacity"], (int, float)) else "n/a"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['tier']}, {rec['world']}) "
                f"apca={apca_b} h1/p={ratio} dt={dt} rm_d={rmd} rm_op={rmo} raf={rec['leaked_rafs']} "
                f"ov={rec['desktop_overflow']}/{rec['mobile_overflow']} {rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_errors"]:
                    print("    STATIC:", rec["static_errors"], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    extra_gate_fails: list[str] = []
    for rec in v_res:
        if rec["passed"]:
            if (rec["apca_body"] or 0.0) < 68.0:
                extra_gate_fails.append(f"{rec['id']}:apca_body<68({rec['apca_body']:.1f})")
            if (rec["h1_body_ratio"] or 0.0) < 2.3:
                extra_gate_fails.append(f"{rec['id']}:h1_body_ratio<2.3({rec['h1_body_ratio']:.2f})")
            if (rec["delta_time"] or 0.0) < 0.005:
                extra_gate_fails.append(f"{rec['id']}:delta_time<0.005({rec['delta_time']:.4f})")
    print(
        f"[pack-gsap-ts7] Live verify_candidate: {len(v_res) - len(failed)}/{len(v_res)} PASS "
        f"in {time.perf_counter() - t0:.1f}s (extra_gates={extra_gate_fails})",
        flush=True,
    )
    if failed or extra_gate_fails:
        return 1

    out_path = OUT_DIR / "pack_gsap_ts7.jsonl"
    write_jsonl(out_path, rows)
    print(f"[pack-gsap-ts7] CERTIFIED & WROTE {len(rows)} rows -> {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
