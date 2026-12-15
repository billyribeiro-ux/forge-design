#!/usr/bin/env python3
"""Author & 100% live-verify the Forge-Design-27B v9 GSAP + Lenis Editorial Pack v2.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_gsap_editorial_v2.jsonl`
containing 10 genuinely distinct, hand-crafted, zero-clone (pairwise 5-shingle Jaccard < 0.50,
clone_ratio == 1.000x), compact (~1,800-2,700 supervised tokens) single-file `src/App.svelte`
apps built for Svelte 5.60.2 + TypeScript 7 (`svelte-check --tsgo`) + GSAP 3.15.1 + ScrollTrigger + Lenis:

  1. Porto Azulejo Conservation Archive — Oficina Cerâmica Douro (T1, Porcelain Cobalt)
  2. Lyon Jacquard Silk Loom Archive — Maison Canut Croix-Rousse (T2, Mulberry Noir & Madder)
  3. Bilbao Corten Structural Casting Monograph — Fundición Nervión (T2, Limestone & Rust)
  4. Fez Planispheric Brass Astrolabe Study — Dar Al-Mizan Instruments (T1, Parchment & Verdigris)
  5. Venice Murrine Glass Cane Lookbook — Fornace San Michele (T2, Lagoon Slate & Furnace Amber)
  6. Copenhagen Dry-Joint Oak Joinery Catalog — Snedkeri Christianshavn (T1, Birch & Spruce)
  7. Naples Lithographic Vulcanology Plates — Archivio Vesuviano 1841 (T2, Tuff Charcoal & Cinnabar)
  8. Cremona Spruce Soundboard Resonance Monograph — Bottega Stradivariana Torrazzo (T1, Maple & Crimson)
  9. Seoul Hanok Roof-Eaves Solar Survey — Bukchon Timber Survey (T2, Hanji Chalk & Celadon)
 10. Buenos Aires Wood-Type Letterpress Broadsheet — Imprenta San Telmo (T2, Newsprint & Ultramarine)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PATH = OUT_DIR / "pack_gsap_editorial_v2.jsonl"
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
FORBIDDEN_CITIES = (
    "oslo",
    "graz",
    "bergen",
    "antwerp",
    "mashiko",
    "munich",
    "rotterdam",
    "reykjavik",
    "basel",
    "zurich",
)

_OMLX_SP = Path(
    "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
)
for _p in (
    str(_OMLX_SP) if _OMLX_SP.is_dir() else "",
    str(REPO_ROOT / "pipeline" / "v9"),
    str(REPO_ROOT / "evals"),
    str(REPO_ROOT / "verifiers"),
    str(REPO_ROOT / "trainer"),
):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

from common import (  # noqa: E402
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    row_code_signature,
    shingle_jaccard,
    write_jsonl,
)
from leakage_firewall import LeakageFirewall  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT  # noqa: E402


def _make_row(
    rid: str,
    tier: str,
    prompt: str,
    think: str,
    svelte_code: str,
) -> dict[str, Any]:
    return {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": "motion_webgl",
        "interaction_mode": "single_shot",
        "motion_tier": tier,
        "mode": "think",
        "is_multimodal": False,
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


def build_specs() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. Porto Azulejo Conservation Archive (T1, Porcelain Cobalt)
    rows.append(
        _make_row(
            "v9_gsap_ed2_01_porto_azulejo_chronicle",
            "T1",
            "Build a T1 tin-glazed azulejo conservation chronicle for Oficina Cerâmica Douro in Porto using Svelte 5.60, TypeScript, GSAP with ScrollTrigger, Lenis smooth scroll, and Native Modern CSS. Use porcelain chalk ground, deep cobalt glaze ink (APCA >= 72), oxidized ultramarine accents, Cormorant Garamond display, Rethink Sans Variable body, and JetBrains Mono Variable kiln data. Include a sticky left dossier rail, interactive geometric tile inspector with SVG pattern plates, ScrollTrigger-scrubbed kiln meter, subtle continuous glaze ribbon motion, reduced-motion parity, and complete unmount teardown.",
            """- Porcelain chalk & cobalt glaze OKLCH tokens, `2px` radii, zero blur.
- Cormorant Garamond 600 display, Rethink Sans Variable prose, JetBrains Mono Variable kiln labels.
- Sticky rail + Lenis/ScrollTrigger kiln meter, continuous glaze tape & cobalt orbit; cleans up ticker, Lenis, ScrollTriggers, context, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  interface Tile { code: string; era: string; name: string; kiln: number; note: string; rings: readonly number[]; }

  const tiles: readonly Tile[] = [
    { code: 'AZ-1718', era: 'Baroque', name: 'Miragaia Rosette', kiln: 980, note: 'Charcoal transfers over majolica hold crisp cobalt halos.', rings: [20, 42, 64] },
    { code: 'AZ-1846', era: 'Pombaline', name: 'Cedofeita Lozenge', kiln: 1015, note: 'Molded lattices shed rain off riverfront facades.', rings: [16, 36, 58] },
    { code: 'AZ-1904', era: 'Border', name: 'Ribeira Frieze', kiln: 995, note: 'Corner tiles bridge window reveals at 140mm joints.', rings: [24, 46, 66] }
  ];

  let idx = $state(0);
  let rot = $state(0);
  let rootEl = $state<HTMLElement | null>(null);
  let svgEl = $state<SVGSVGElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  const cur = $derived(tiles[idx]);

  function pick(i: number): void {
    if (i === idx) return;
    idx = i; rot = (rot + 45) % 180;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !svgEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(svgEl.querySelectorAll('.motif'), { opacity: 0.45, scale: 0.9, transformOrigin: 'center' }, { opacity: 1, scale: 1, duration: 0.36, stagger: 0.04, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1.0, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number): void => { lenis.raf(t * 1000); };
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.tape', { xPercent: -24, duration: 8, repeat: -1, ease: 'none' });
      gsap.to('.stage', { y: -14, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.orbit', { rotation: 360, transformOrigin: '160px 88px', duration: 20, repeat: -1, ease: 'none' });
      gsap.to('.meter', { scaleY: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { tl?.kill(); tl = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<div class="shell" bind:this={rootEl}>
  <aside class="rail">
    <div class="track" aria-hidden="true"><div class="meter"></div></div>
    <nav class="col" aria-label="Azulejo plates">
      <span class="tag">OFICINA DOURO · PORTO</span>
      {#each tiles as t, i (t.code)}
        <button type="button" class={['pbtn', idx === i && 'on']} aria-pressed={idx === i} onclick={() => pick(i)}>
          <span class="tag">{t.code} · {t.kiln}°C</span><span class="pname">{t.name}</span>
        </button>
      {/each}
    </nav>
  </aside>

  <main class="col">
    <header class="col">
      <span class="tag acc">MONOGRAFIA · {cur.era}</span>
      <h1>Tin-Glazed Cobalt Facades</h1>
      <p>Conservation ledger cataloging stoneware across Porto riverfront cloisters.</p>
      <div class="win" aria-hidden="true"><div class="tape"><span>COBALTO 995°C · PORTO · </span><span>COBALTO 995°C · PORTO · </span></div></div>
    </header>

    <section class="stage" aria-live="polite">
      <div class="row"><span class="tag">{cur.code}</span><span class="tag acc">{cur.kiln}°C</span></div>
      <svg bind:this={svgEl} viewBox="0 0 320 176" class="svg" role="img" aria-label={`Geometry for ${cur.name}`}>
        <rect width="320" height="176" class="chalk" />
        <g class="orbit">
          {#each cur.rings as r (r)}
            <rect x={160 - r} y={88 - r} width={r * 2} height={r * 2} transform={`rotate(${rot + r}, 160, 88)`} class="motif" />
          {/each}
        </g>
      </svg>
      <h2>{cur.name}</h2>
      <p>{cur.note}</p>
    </section>
  </main>
</div>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.976 0.006 240); --sf: oklch(0.942 0.012 242); --ink: oklch(0.185 0.058 256);
      --mut: oklch(0.38 0.055 256); --acc: oklch(0.41 0.145 258); --rl: oklch(0.81 0.025 245);
      --fd: 'Cormorant Garamond', Georgia, serif; --fb: 'Rethink Sans Variable', system-ui, sans-serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .shell { max-width: 74rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; grid-template-columns: minmax(0, 15.5rem) minmax(0, 1fr); gap: 1.4rem; align-items: start; }
    .rail { position: sticky; top: 1rem; display: grid; grid-template-columns: 6px minmax(0, 1fr); gap: 0.65rem; }
    .track { background: var(--sf); border: 1px solid var(--rl); overflow: hidden; }
    .meter { width: 100%; height: 100%; transform-origin: top; transform: scaleY(0.2); background: var(--acc); }
    .col, .stage { display: grid; gap: 0.55rem; }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
    .tag { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
    .acc { color: var(--acc); }
    h1, h2, p { margin: 0; }
    h1 { font: 600 clamp(2.85rem, 5.4vw, 4.6rem)/0.96 var(--fd); }
    h2 { font: 600 clamp(1.55rem, 2.5vw, 2.1rem)/1.06 var(--fd); }
    p { font-size: 1.02rem; line-height: 1.56; max-width: 56ch; }
    .win { overflow: hidden; border-block: 1px solid var(--rl); background: var(--sf); padding: 0.42rem 0; }
    .tape { display: flex; white-space: nowrap; width: max-content; font: 600 0.78rem/1 var(--fm); letter-spacing: 0.14em; color: var(--acc); }
    .pbtn, .stage { border: 1px solid var(--rl); border-radius: 2px; }
    .pbtn { display: grid; gap: 0.14rem; text-align: left; padding: 0.68rem; background: var(--bg); color: var(--ink); cursor: pointer; }
    .pbtn.on { background: var(--sf); border-color: var(--acc); }
    .pbtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .pname { font: 600 1.05rem/1.2 var(--fd); }
    .stage { padding: 0.95rem; background: var(--sf); }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rl); }
    .chalk { fill: oklch(0.985 0.004 240); }
    .motif { fill: oklch(0.41 0.145 258 / 0.14); stroke: var(--acc); stroke-width: 1.6; }
    @media (max-width: 840px) { .shell { grid-template-columns: 1fr; } .rail { position: static; } }
    @media (prefers-reduced-motion: reduce) { .tape, .stage, .orbit, .meter, .motif { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 2. Lyon Jacquard Silk Loom Archive (T2, Mulberry Noir & Madder)
    rows.append(
        _make_row(
            "v9_gsap_ed2_02_lyon_jacquard_loom",
            "T2",
            "Create a T2 dark editorial monograph for Maison Canut Croix-Rousse in Lyon showcasing punched-card Jacquard silk weaving in Svelte 5.60, TypeScript, GSAP, ScrollTrigger, Lenis, and Native Modern CSS. Use deep mulberry charcoal ground, ecru silk ink (APCA >= 72), madder-vermilion shuttle accents, Instrument Serif display, Plus Jakarta Sans Variable copy, and JetBrains Mono Variable binary warp codes. Include an interactive punch-card weave matrix, pointer-tracked shuttle crosshair using gsap.quickTo, continuous warp marquee, ScrollTrigger tension bar, reduced-motion parity, and strict $effect teardown.",
            """- Mulberry charcoal & ecru silk OKLCH tokens, `0px`/`2px` radii, zero blur.
- Instrument Serif (400) display, Plus Jakarta Sans Variable copy, JetBrains Mono Variable punch codes.
- Lenis + ScrollTrigger scrub tension rail; silk marquee & `gsap.quickTo` shuttle reticle sustain T2 motion; disposes ticker, Lenis, ScrollTriggers, context, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  interface Weave { id: string; ref: string; name: string; ends: number; note: string; bits: readonly number[]; }

  const weaves: readonly Weave[] = [
    { id: 'damas', ref: 'C-042', name: 'Damas Grand Teint', ends: 96, note: 'Reversible satin cut across 1,200 cards.', bits: [1, 0, 1, 1, 0, 1, 0, 1] },
    { id: 'brocat', ref: 'C-118', name: 'Brocatelle Relief', ends: 112, note: 'Linen weft raises ribs over mulberry silk.', bits: [1, 1, 0, 1, 1, 0, 1, 0] },
    { id: 'lampas', ref: 'C-205', name: 'Lampas Croix-Rousse', ends: 128, note: 'Dual warps carry long luminous silk floats.', bits: [0, 1, 1, 0, 1, 1, 1, 0] }
  ];

  let idx = $state(0);
  let rootEl = $state<HTMLElement | null>(null);
  let cardEl = $state<HTMLElement | null>(null);
  let retEl = $state<HTMLDivElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  let qx: gsap.QuickToFunc | null = null;
  const cur = $derived(weaves[idx]);

  function pick(i: number): void {
    if (i === idx) return;
    idx = i;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !cardEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(cardEl.querySelectorAll('.cell'), { scale: 0.8, opacity: 0.5 }, { scale: 1, opacity: 1, duration: 0.3, stagger: 0.02, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1.0, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number): void => { lenis.raf(t * 1000); };
    gsap.ticker.add(onTick);
    if (retEl) qx = gsap.quickTo(retEl, 'x', { duration: 0.28, ease: 'power3.out' });
    const onMove = (ev: PointerEvent): void => {
      if (!cardEl || !qx) return;
      const r = cardEl.getBoundingClientRect();
      qx(ev.clientX - r.left - r.width * 0.5);
    };
    window.addEventListener('pointermove', onMove);
    const ctx = gsap.context(() => {
      gsap.to('.mq', { xPercent: -30, duration: 8.5, repeat: -1, ease: 'none' });
      gsap.to('.card', { y: -13, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.fill', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { window.removeEventListener('pointermove', onMove); tl?.kill(); tl = null; qx = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <div class="bar" aria-hidden="true"><div class="fill"></div></div>
  <header class="stack">
    <div class="row"><span class="mono">MAISON CANUT · LYON</span><span class="mono acc">{cur.ref} · {cur.ends}</span></div>
    <h1>Jacquard Punched-Card Silk</h1>
    <p>Perforated pasteboard chains driving silk warp hooks on Lyonnais looms.</p>
    <div class="rib" aria-hidden="true"><div class="mq"><span>ORGANZINE · CROIX-ROUSSE · LYON · </span><span>ORGANZINE · CROIX-ROUSSE · LYON · </span></div></div>
  </header>

  <section class="split">
    <div class="stack" role="tablist" aria-label="Cartridges">
      {#each weaves as w, i (w.id)}
        <button type="button" role="tab" aria-selected={idx === i} class={['tab', idx === i && 'on']} onclick={() => pick(i)}>
          <span class="mono">{w.ref}</span><strong class="tname">{w.name}</strong>
        </button>
      {/each}
    </div>

    <article class="card" bind:this={cardEl} aria-live="polite">
      <div class="ret" bind:this={retEl} aria-hidden="true"></div>
      <div class="mat" role="img" aria-label={`Matrix for ${cur.name}`}>
        {#each cur.bits as b, i (i)}
          <div class={['cell', b === 1 && 'hit']}>0{i + 1}</div>
        {/each}
      </div>
      <h2>{cur.name}</h2>
      <p>{cur.note}</p>
    </article>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.13 0.012 315); --sf: oklch(0.18 0.014 315); --ink: oklch(0.95 0.012 85);
      --mut: oklch(0.75 0.014 82); --acc: oklch(0.64 0.21 25); --rl: oklch(0.32 0.018 315);
      --fd: 'Instrument Serif', Georgia, serif; --fb: 'Plus Jakarta Sans Variable', system-ui, sans-serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 74rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 1rem; overflow-x: clip; }
    .bar { position: sticky; top: 0; z-index: 4; height: 4px; background: var(--sf); }
    .fill { height: 100%; transform-origin: left; transform: scaleX(0.2); background: var(--acc); }
    .stack, .card { display: grid; gap: 0.48rem; }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; padding-bottom: 0.3rem; border-bottom: 1px solid var(--rl); }
    .mono { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
    .acc { color: oklch(0.76 0.18 27); }
    h1, h2, p { margin: 0; }
    h1 { font: 400 clamp(2.9rem, 5.8vw, 4.9rem)/0.95 var(--fd); }
    h2 { font: 400 clamp(1.7rem, 2.8vw, 2.2rem)/1.05 var(--fd); }
    p { font-size: 1.03rem; line-height: 1.56; max-width: 56ch; }
    .rib { overflow: hidden; border: 1px solid var(--rl); background: var(--sf); padding: 0.46rem 0; }
    .mq { display: flex; width: max-content; white-space: nowrap; font: 600 0.8rem/1 var(--fm); letter-spacing: 0.14em; }
    .split { display: grid; grid-template-columns: minmax(0, 0.82fr) minmax(0, 1.38fr); gap: 1.1rem; align-items: start; }
    .tab, .card { border: 1px solid var(--rl); background: var(--sf); }
    .tab { display: grid; gap: 0.12rem; text-align: left; padding: 0.7rem; border-radius: 0px; color: var(--ink); cursor: pointer; }
    .tab.on { border-color: var(--acc); background: oklch(0.22 0.022 315); }
    .tab:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .tname { font: 400 1.32rem/1.1 var(--fd); }
    .card { position: relative; overflow: hidden; padding: 1rem; border-radius: 2px; }
    .ret { position: absolute; inset: 0 auto 0 50%; width: 4px; background: var(--acc); pointer-events: none; }
    .mat { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.4rem; }
    .cell { padding: 0.6rem 0.45rem; border: 1px solid var(--rl); background: var(--bg); font: 600 0.72rem/1 var(--fm); color: var(--mut); }
    .cell.hit { background: oklch(0.64 0.21 25 / 0.3); border-color: var(--acc); color: var(--ink); }
    @media (max-width: 820px) { .split { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .mq, .card, .fill, .ret, .cell { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 3. Bilbao Corten Structural Casting Monograph (T2, Limestone & Rust)
    rows.append(
        _make_row(
            "v9_gsap_ed2_03_bilbao_foundry_manifesto",
            "T2",
            "Design a T2 architectural structural-casting monograph for Fundición Nervión in Bilbao using Svelte 5.60, TypeScript, GSAP, ScrollTrigger, Lenis, and Native Modern CSS. Use sunlit limestone concrete ground, forged iron ink (APCA >= 72), weathered corten-rust accents, Unbounded Variable display, Space Grotesk Variable copy, and JetBrains Mono Variable alloy metrics. Include an interactive structural section switcher (I-Beam / Cantilever / Box-Girder), pointer-linked laser plumb line via gsap.quickTo, ScrollTrigger scrubbed horizontal girder shifts, reduced-motion parity, and deterministic teardown.",
            """- Limestone concrete, forged iron, and corten-rust OKLCH tokens with `0px` corners.
- Unbounded Variable display, Space Grotesk Variable copy, JetBrains Mono Variable yield ratings.
- Lenis + ScrollTrigger scrub chapters while carriage, SVG profile, and `gsap.quickTo` plumb line sustain T2 motion; disposes ticker, Lenis, ScrollTriggers, context, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  type PKey = 'ibeam' | 'cant' | 'box';
  interface Sec { code: string; name: string; spec: string; note: string; poly: string; }

  const secs: Record<PKey, Sec> = {
    ibeam: { code: 'NRV-420', name: 'I-Beam', spec: '355 MPa · 28.5m', note: 'Weathering flange resisting estuary winds with oxide scales.', poly: '52,22 268,22 268,48 184,48 184,124 268,124 268,150 52,150 52,124 136,124 136,48 52,48' },
    cant: { code: 'NRV-610', name: 'Cantilever', spec: '420 MPa · 19.2m', note: 'Sand-cast rib concentrating modulus at the quay abutment.', poly: '42,24 282,50 282,84 118,104 118,150 42,150' },
    box: { code: 'NRV-800', name: 'Box-Girder', spec: '460 MPa · 41.0m', note: 'Hollow casting delivering stiffness for shipyard roofs.', poly: '46,24 274,24 274,148 46,148' }
  };

  const keys: readonly PKey[] = ['ibeam', 'cant', 'box'];
  let active = $state<PKey>('ibeam');
  let rootEl = $state<HTMLElement | null>(null);
  let boardEl = $state<HTMLElement | null>(null);
  let plumbEl = $state<HTMLDivElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  let px: gsap.QuickToFunc | null = null;
  const spec = $derived(secs[active]);

  function pick(k: PKey): void {
    if (k === active) return;
    active = k;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !boardEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(boardEl.querySelectorAll('.poly'), { opacity: 0.5, y: 10 }, { opacity: 1, y: 0, duration: 0.34, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 0.95, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number): void => { lenis.raf(t * 1000); };
    gsap.ticker.add(onTick);
    if (plumbEl) px = gsap.quickTo(plumbEl, 'x', { duration: 0.25, ease: 'power3.out' });
    const onMove = (ev: PointerEvent): void => {
      if (!boardEl || !px) return;
      const r = boardEl.getBoundingClientRect();
      px(Math.max(10, Math.min(r.width - 10, ev.clientX - r.left)));
    };
    window.addEventListener('pointermove', onMove);
    const ctx = gsap.context(() => {
      gsap.to('.car', { xPercent: 86, duration: 1.9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.poly', { x: 22, duration: 1.9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.slide', { xPercent: -5, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { window.removeEventListener('pointermove', onMove); tl?.kill(); tl = null; px = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <header class="stack">
    <div class="row"><span class="code">FUNDICIÓN NERVIÓN · BILBAO</span><span class="code acc">CORTEN</span></div>
    <h1>Cast Corten Architecture</h1>
    <p>Structural profiles poured in green-sand flasks for footbridges and riverfront cantilevers.</p>
    <div class="rail" aria-hidden="true"><div class="car"></div></div>
  </header>

  <div class="tri" role="tablist" aria-label="Steel profiles">
    {#each keys as k (k)}
      <button type="button" role="tab" aria-selected={active === k} class={['pbtn', active === k && 'on']} onclick={() => pick(k)}>
        <span class="code">{secs[k].code}</span><span>{secs[k].name}</span>
      </button>
    {/each}
  </div>

  <section class="board slide" bind:this={boardEl} aria-live="polite">
    <div class="plumb" bind:this={plumbEl} aria-hidden="true"></div>
    <svg viewBox="0 0 320 172" class="svg" role="img" aria-label={`Section of ${spec.name}`}>
      <rect width="320" height="172" class="stone" />
      <polygon points={spec.poly} class="poly" />
    </svg>
    <div class="stack">
      <span class="code acc">{spec.code} · {spec.spec}</span>
      <h2>{spec.name}</h2>
      <p>{spec.note}</p>
    </div>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.945 0.008 95); --sf: oklch(0.905 0.01 92); --ink: oklch(0.145 0.008 40);
      --mut: oklch(0.37 0.012 42); --acc: oklch(0.49 0.165 36); --rl: oklch(0.24 0.01 40);
      --fd: 'Unbounded Variable', sans-serif; --fb: 'Space Grotesk Variable', system-ui, sans-serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 74rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 1rem; overflow-x: clip; }
    .stack { display: grid; align-content: start; gap: 0.45rem; }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; padding-bottom: 0.3rem; border-bottom: 2px solid var(--rl); }
    .code { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
    .acc { color: var(--acc); }
    h1, h2, p { margin: 0; }
    h1 { font: 700 clamp(2.45rem, 4.9vw, 4.1rem)/1.02 var(--fd); letter-spacing: -0.03em; }
    h2 { font: 700 clamp(1.3rem, 2.2vw, 1.75rem)/1.12 var(--fd); }
    p { font-size: 1.02rem; line-height: 1.54; max-width: 56ch; }
    .rail { height: 8px; border: 1px solid var(--rl); background: var(--sf); overflow: hidden; }
    .car { width: 54%; height: 100%; background: var(--acc); }
    .tri { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.5rem; }
    .pbtn, .board { border: 1px solid var(--rl); border-radius: 0px; }
    .pbtn { display: grid; gap: 0.12rem; text-align: left; padding: 0.65rem 0.72rem; background: var(--bg); color: var(--ink); font: 600 0.9rem/1.2 var(--fb); cursor: pointer; }
    .pbtn.on { background: var(--ink); color: var(--bg); }
    .pbtn.on .code { color: oklch(0.84 0.02 90); }
    .pbtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .board { position: relative; overflow: hidden; display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); gap: 1rem; padding: 0.95rem; background: var(--sf); }
    .plumb { position: absolute; inset: 0 auto 0 0; width: 2px; background: var(--acc); pointer-events: none; }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rl); }
    .stone { fill: var(--bg); }
    .poly { fill: var(--acc); stroke: var(--ink); stroke-width: 1.6; }
    @media (max-width: 820px) { .tri, .board { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .car, .poly, .slide, .plumb { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 4. Fez Planispheric Brass Astrolabe Study (T1, Parchment & Verdigris)
    rows.append(
        _make_row(
            "v9_gsap_ed2_04_fez_brass_astrolabe",
            "T1",
            "Build a T1 celestial instrument monograph for Dar Al-Mizan Instruments in Fez using Svelte 5.60, TypeScript, GSAP, ScrollTrigger, and Native Modern CSS. Use warm parchment travertine ground, walnut-brown ink (APCA >= 72), oxidized verdigris-teal accents, Fraunces Variable display, Newsreader Variable commentary, and JetBrains Mono Variable degree scales. Include an interactive latitude tympan plate switcher (Fez 34°N / Córdoba 37°N / Marrakech 31°N), rotating engraved brass rete SVG, ScrollTrigger scrubbed ecliptic altitude rule, reduced-motion parity, and clean $effect teardown.",
            """- Travertine parchment, walnut ink, and verdigris OKLCH tokens with `2px` radii.
- Fraunces Variable display, Newsreader Variable notes, JetBrains Mono Variable degree scales.
- GSAP + ScrollTrigger scrub ecliptic rule while rete rotates smoothly and plate floats calmly; disposes ScrollTriggers, context, timelines, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';

  interface Tympan { id: string; city: string; lat: string; zy: number; r: number; note: string; }

  const tympans: readonly Tympan[] = [
    { id: 'fez', city: 'Fez Qarawiyyin', lat: '34°03′ N', zy: 80, r: 54, note: 'Yellow brass calibrated for twilight horizon depression across the Sebou basin.' },
    { id: 'cordoba', city: 'Córdoba Alcázar', lat: '37°53′ N', zy: 72, r: 60, note: 'Steeper almucantar arcs measure winter transit with silver star pointers.' },
    { id: 'marrakech', city: 'Marrakech Koutoubia', lat: '31°38′ N', zy: 88, r: 48, note: 'Broad southern ecliptic ring expands summer projection for desert sighting.' }
  ];

  let activeId = $state(tympans[0].id);
  let rootEl = $state<HTMLElement | null>(null);
  let dialEl = $state<SVGSVGElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  const cur = $derived(tympans.find((t) => t.id === activeId) ?? tympans[0]);

  function swap(id: string): void {
    if (id === activeId) return;
    activeId = id;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !dialEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(dialEl.querySelectorAll('.arcs'), { opacity: 0.45, scale: 0.92, transformOrigin: '160px 92px' }, { opacity: 1, scale: 1, duration: 0.38, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.to('.rete', { rotation: 360, transformOrigin: '160px 92px', duration: 24, repeat: -1, ease: 'none' });
      gsap.to('.vern', { xPercent: 84, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.frame', { y: -13, duration: 2.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.ebar', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { tl?.kill(); tl = null; ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <div class="erail" aria-hidden="true"><div class="ebar"></div></div>
  <header class="head">
    <span class="cap">DAR AL-MIZAN INSTRUMENTS · FEZ</span>
    <h1>Planispheric Brass Astrolabe</h1>
    <p>Stereographic sky projections engraved on interchangeable latitude tympans with pierced star pointers.</p>
    <div class="vtrk" aria-hidden="true"><div class="vern"></div></div>
  </header>

  <section class="grid">
    <div class="list" role="tablist" aria-label="Latitude tympans">
      {#each tympans as t (t.id)}
        <button type="button" role="tab" aria-selected={activeId === t.id} class={['tbtn', activeId === t.id && 'on']} onclick={() => swap(t.id)}>
          <span class="cap">{t.lat}</span><span class="city">{t.city}</span>
        </button>
      {/each}
    </div>

    <figure class="frame" aria-live="polite">
      <div class="row"><span class="cap">TYMPAN · {cur.city}</span><span class="cap acc">{cur.lat}</span></div>
      <svg bind:this={dialEl} viewBox="0 0 320 184" class="svg" role="img" aria-label={`Astrolabe plate for ${cur.city}`}>
        <rect width="320" height="184" class="pap" />
        <circle cx="160" cy="92" r="78" class="limb" />
        <g class="arcs"><circle cx="160" cy={cur.zy} r={cur.r} class="arc" /></g>
        <g class="rete"><circle cx="160" cy="80" r="48" class="ecl" /><line x1="84" y1="92" x2="236" y2="92" class="ali" /><polygon points="160,22 166,40 154,40" class="ptr" /></g>
      </svg>
      <figcaption><h2>{cur.city}</h2><p>{cur.note}</p></figcaption>
    </figure>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.955 0.018 82); --sf: oklch(0.918 0.022 79); --ink: oklch(0.18 0.022 55);
      --mut: oklch(0.39 0.024 58); --acc: oklch(0.39 0.095 182); --rl: oklch(0.78 0.024 76);
      --fd: 'Fraunces Variable', Georgia, serif; --fb: 'Newsreader Variable', Georgia, serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 72rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 1.15rem; }
    .erail { position: sticky; top: 0; z-index: 4; height: 4px; background: var(--sf); border-bottom: 1px solid var(--rl); }
    .ebar { height: 100%; transform-origin: left; transform: scaleX(0.16); background: var(--acc); }
    .head, .list, .frame { display: grid; gap: 0.5rem; }
    .head { padding-bottom: 0.72rem; border-bottom: 1px solid var(--rl); }
    .cap { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.11em; text-transform: uppercase; color: var(--mut); }
    .acc { color: var(--acc); }
    h1, h2, p { margin: 0; }
    h1 { font: 600 clamp(2.7rem, 5.2vw, 4.4rem)/0.99 var(--fd); }
    h2 { font: 600 clamp(1.55rem, 2.5vw, 2rem)/1.08 var(--fd); }
    p { font-size: 1.0625rem; line-height: 1.58; max-width: 58ch; }
    .vtrk { height: 7px; border: 1px solid var(--rl); background: var(--sf); overflow: hidden; }
    .vern { width: 52%; height: 100%; background: var(--acc); }
    .grid { display: grid; grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.35fr); gap: 1.15rem; align-items: start; }
    .tbtn, .frame { border: 1px solid var(--rl); border-radius: 2px; }
    .tbtn { display: grid; gap: 0.16rem; text-align: left; padding: 0.76rem; background: var(--bg); color: var(--ink); cursor: pointer; }
    .tbtn.on { background: var(--sf); border-color: var(--acc); box-shadow: inset 3px 0 0 var(--acc); }
    .tbtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .city { font: 600 1.1rem/1.2 var(--fd); }
    .frame { margin: 0; padding: 1rem; background: var(--sf); }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rl); }
    .pap { fill: oklch(0.972 0.014 84); }
    .limb { fill: none; stroke: var(--ink); stroke-width: 1.8; }
    .arc { fill: none; stroke: var(--mut); stroke-width: 1.1; stroke-dasharray: 4 4; }
    .ecl { fill: oklch(0.39 0.095 182 / 0.12); stroke: var(--acc); stroke-width: 2; }
    .ali { stroke: var(--ink); stroke-width: 1.5; }
    .ptr { fill: var(--acc); }
    @media (max-width: 820px) { .grid { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .rete, .vern, .frame, .ebar, .arcs { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 5. Venice Murrine Glass Cane Lookbook (T2, Lagoon Slate & Amber)
    rows.append(
        _make_row(
            "v9_gsap_ed2_05_venice_glass_murrine",
            "T2",
            "Create a T2 nocturnal editorial lookbook for Fornace San Michele in Venice showcasing cane-pulled murrine glass mosaic craft in Svelte 5.60, TypeScript, GSAP, ScrollTrigger, Lenis, and Native Modern CSS. Use deep lagoon nocturnal slate ground, pearl-chalk ink (APCA >= 72), furnace-amber accents, Syne Variable display, Rethink Sans Variable body, and JetBrains Mono Variable kiln metrics. Include a 3-stage cane-pulling switcher, pointer-reactive murrine rosette stage using gsap.quickTo, continuous kiln ribbon, ScrollTrigger scrubbed annealing curve, reduced-motion parity, and clean teardown.",
            """- Lagoon slate, pearl ink, furnace-amber OKLCH tokens (`2px` radii, zero blur).
- Syne Variable display, Rethink Sans Variable prose, JetBrains Mono Variable lehr labels.
- Lenis + ScrollTrigger scrub annealing rail; cane ticker, spinning rosette, `gsap.quickTo` parallax drive T2 motion; full teardown + `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  interface Stage { id: string; code: string; name: string; temp: string; n: number; note: string; }

  const stages: readonly Stage[] = [
    { id: 'gather', code: 'S-01', name: 'Star Gather', temp: '1140°C', n: 8, note: 'Parisons dip into star molds, trapping enamel.' },
    { id: 'pull', code: 'S-02', name: 'Cane Draw', temp: '880°C', n: 12, note: 'Masters draw the bundle into a radial cane.' },
    { id: 'anneal', code: 'S-03', name: 'Lehr Slice', temp: '510°C', n: 6, note: 'Slices fuse overnight into glass tesserae.' }
  ];

  let step = $state(0);
  let rootEl = $state<HTMLElement | null>(null);
  let boxEl = $state<HTMLElement | null>(null);
  let rosEl = $state<SVGGElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  let rx: gsap.QuickToFunc | null = null;
  const cur = $derived(stages[step]);
  const degs = $derived(Array.from({ length: cur.n }, (_, i) => (360 / cur.n) * i));

  function pick(i: number): void {
    if (i === step) return;
    step = i;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !boxEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(boxEl.querySelectorAll('.ray'), { opacity: 0.4, scale: 0.86, transformOrigin: '160px 84px' }, { opacity: 1, scale: 1, duration: 0.34, stagger: 0.02, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1.0, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number): void => { lenis.raf(t * 1000); };
    gsap.ticker.add(onTick);
    if (rosEl) rx = gsap.quickTo(rosEl, 'x', { duration: 0.3, ease: 'power3.out' });
    const onMove = (ev: PointerEvent): void => {
      if (!boxEl || !rx) return;
      const r = boxEl.getBoundingClientRect();
      rx(((ev.clientX - r.left) / r.width - 0.5) * 36);
    };
    window.addEventListener('pointermove', onMove);
    const ctx = gsap.context(() => {
      gsap.to('.tick', { xPercent: -28, duration: 8.5, repeat: -1, ease: 'none' });
      gsap.to('.stage', { y: -13, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.spin', { rotation: 360, transformOrigin: '160px 84px', duration: 20, repeat: -1, ease: 'none' });
      gsap.to('.prog', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { window.removeEventListener('pointermove', onMove); tl?.kill(); tl = null; rx = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <div class="rail" aria-hidden="true"><div class="prog"></div></div>
  <header class="col">
    <div class="row"><span class="tag">FORNACE SAN MICHELE · VENEZIA</span><span class="tag acc">MURRINE</span></div>
    <h1>Pulled Glass Canes</h1>
    <p>Radial enamel stars stretched from gathers and annealed into lagoon tesserae.</p>
    <div class="win" aria-hidden="true"><div class="tick"><span>MURRINE 1140°C · VENEZIA · </span><span>MURRINE 1140°C · VENEZIA · </span></div></div>
  </header>

  <section class="split">
    <article class="stage" bind:this={boxEl} aria-live="polite">
      <svg viewBox="0 0 320 168" class="svg" role="img" aria-label={cur.name}>
        <rect width="320" height="168" class="sbg" />
        <g bind:this={rosEl}><g class="spin">
          <circle cx="160" cy="84" r="62" class="out" />
          {#each degs as d (d)}
            <line x1="160" y1="26" x2="160" y2="142" transform={`rotate(${d},160,84)`} class="ray" />
          {/each}
          <circle cx="160" cy="84" r="16" class="core" />
        </g></g>
      </svg>
      <h2>{cur.name} · {cur.temp}</h2>
      <p>{cur.note}</p>
    </article>

    <div class="col" role="tablist" aria-label="Stages">
      {#each stages as s, i (s.id)}
        <button type="button" role="tab" aria-selected={step === i} class={['sbtn', step === i && 'on']} onclick={() => pick(i)}>
          <span class="tag">{s.code}</span><strong class="sname">{s.name}</strong>
        </button>
      {/each}
    </div>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.14 0.02 225); --sf: oklch(0.19 0.024 225); --ink: oklch(0.955 0.008 90);
      --mut: oklch(0.76 0.014 215); --acc: oklch(0.73 0.16 68); --rl: oklch(0.32 0.025 225);
      --fd: 'Syne Variable', sans-serif; --fb: 'Rethink Sans Variable', system-ui, sans-serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 74rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 1rem; overflow-x: clip; }
    .rail { position: sticky; top: 0; z-index: 4; height: 4px; background: var(--sf); }
    .prog { height: 100%; transform-origin: left; transform: scaleX(0.22); background: var(--acc); }
    .col, .stage { display: grid; gap: 0.5rem; }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
    .tag { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
    .acc { color: var(--acc); }
    h1, h2, p { margin: 0; }
    h1 { font: 700 clamp(2.65rem, 5.4vw, 4.45rem)/0.98 var(--fd); letter-spacing: -0.025em; }
    h2 { font: 700 clamp(1.5rem, 2.4vw, 2rem)/1.08 var(--fd); }
    p { font-size: 1.03rem; line-height: 1.56; max-width: 56ch; }
    .win { overflow: hidden; border-block: 1px solid var(--rl); background: var(--sf); padding: 0.45rem 0; }
    .tick { display: flex; width: max-content; white-space: nowrap; font: 600 0.78rem/1 var(--fm); letter-spacing: 0.15em; color: var(--acc); }
    .split { display: grid; grid-template-columns: minmax(0, 1.32fr) minmax(0, 0.85fr); gap: 1.1rem; align-items: start; }
    .stage, .sbtn { border: 1px solid var(--rl); border-radius: 2px; background: var(--sf); }
    .stage { padding: 0.9rem; }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rl); }
    .sbg { fill: var(--bg); }
    .out { fill: oklch(0.24 0.032 225); stroke: var(--mut); }
    .ray { stroke: var(--acc); stroke-width: 2; }
    .core { fill: var(--acc); }
    .sbtn { display: grid; gap: 0.14rem; text-align: left; padding: 0.7rem; color: var(--ink); cursor: pointer; }
    .sbtn.on { border-color: var(--acc); background: oklch(0.24 0.028 225); }
    .sbtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .sname { font: 700 1rem/1.2 var(--fd); }
    @media (max-width: 820px) { .split { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .tick, .stage, .spin, .prog, .ray { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 6. Copenhagen Dry-Joint Oak Joinery Catalog (T1, Birch & Spruce)
    rows.append(
        _make_row(
            "v9_gsap_ed2_06_copenhagen_timber_joinery",
            "T1",
            "Build a T1 architectural timber-joinery catalog for Snedkeri Christianshavn in Copenhagen using Svelte 5.60, TypeScript, GSAP, ScrollTrigger, Lenis, and Native Modern CSS. Use bleached birch paper ground, pine-soot ink (APCA >= 72), forest-spruce accents, Bricolage Grotesque Variable display, Plus Jakarta Sans Variable prose, and JetBrains Mono Variable tolerance data. Include an interactive 4-joint exploded blueprint toggle (Dovetail, Scarf, Mortise, Finger), a tabular timber-moisture schedule with tabular numerals, ScrollTrigger scrubbed joinery gauge, continuous calm vernier motion, reduced-motion parity, and clean teardown.",
            """- Bleached birch, pine-soot ink, and spruce OKLCH tokens with `2px` radii.
- Bricolage Grotesque Variable display, Plus Jakarta Sans Variable prose, JetBrains Mono Variable tabular table.
- Four oak joints toggle exploded SVG members via GSAP timeline while Lenis + ScrollTrigger scrub depth and caliper glides; disposes ticker, Lenis, ScrollTriggers, context, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  interface Joint { id: string; ref: string; name: string; tol: string; kn: string; note: string; dx: number; }

  const joints: readonly Joint[] = [
    { id: 'dove', ref: 'JN-01', name: 'Dovetail', tol: '±0.15mm', kn: '18.6kN', note: '1:7 oak tail locks corners without metal fasteners.', dx: 26 },
    { id: 'scarf', ref: 'JN-02', name: 'Wedged Scarf', tol: '±0.20mm', kn: '24.2kN', note: 'Opposing wedges draw roof purlins flush under tension.', dx: 32 },
    { id: 'mort', ref: 'JN-03', name: 'Drawbore', tol: '±0.12mm', kn: '21.0kN', note: 'Offset riven pegs pull tenon shoulders tight seasonally.', dx: 22 }
  ];

  let idx = $state(0);
  let split = $state(false);
  let rootEl = $state<HTMLElement | null>(null);
  let svgEl = $state<SVGSVGElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  const cur = $derived(joints[idx]);

  function runSplit(open: boolean, dx: number): void {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !svgEl) return;
    tl?.kill();
    tl = gsap.timeline()
      .to(svgEl.querySelector('.ml'), { x: open ? -dx : 0, duration: 0.35, ease: 'power2.out' }, 0)
      .to(svgEl.querySelector('.mr'), { x: open ? dx : 0, duration: 0.35, ease: 'power2.out' }, 0);
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1.0, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number): void => { lenis.raf(t * 1000); };
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.cal', { xPercent: 118, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.bp', { y: -13, duration: 2.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.prog', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { tl?.kill(); tl = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <div class="rail" aria-hidden="true"><div class="prog"></div></div>
  <header class="col">
    <div class="row"><span class="mono">SNEDKERI CHRISTIANSHAVN · KØBENHAVN</span><span class="mono acc">OAK JOINERY</span></div>
    <h1>Architectural Timber Joinery</h1>
    <p>Danish oak joints milled to tenth-millimeter tolerances for demountable pavilions.</p>
    <div class="ctrk" aria-hidden="true"><div class="cal"></div></div>
  </header>

  <section class="row">
    <div class="tabs" role="tablist" aria-label="Timber joints">
      {#each joints as j, i (j.id)}
        <button type="button" role="tab" aria-selected={idx === i} class={['btn', idx === i && 'on']} onclick={() => { idx = i; runSplit(split, j.dx); }}>{j.ref} · {j.name}</button>
      {/each}
    </div>
    <button type="button" class="btn" aria-pressed={split} onclick={() => { split = !split; runSplit(split, cur.dx); }}>{split ? 'Assemble' : 'Explode'}</button>
  </section>

  <section class="bp" aria-live="polite">
    <svg bind:this={svgEl} viewBox="0 0 420 128" class="svg" role="img" aria-label={`Section of ${cur.name}`}>
      <rect width="420" height="128" class="sbg" />
      <g class="ml"><polygon points="48,20 212,20 230,42 196,64 230,86 212,108 48,108" class="oa" /></g>
      <g class="mr"><polygon points="372,20 214,20 232,42 198,64 232,86 214,108 372,108" class="ob" /></g>
    </svg>
    <p>{cur.note}</p>
    <table>
      <thead><tr><th scope="col">Code</th><th scope="col">Joint</th><th scope="col">Tol.</th><th scope="col">Shear</th></tr></thead>
      <tbody>
        {#each joints as j, i (j.id)}
          <tr class={[idx === i && 'hi']}><td class="num">{j.ref}</td><td>{j.name}</td><td class="num">{j.tol}</td><td class="num">{j.kn}</td></tr>
        {/each}
      </tbody>
    </table>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.968 0.01 92); --sf: oklch(0.932 0.014 88); --ink: oklch(0.165 0.01 110);
      --mut: oklch(0.38 0.014 115); --acc: oklch(0.39 0.085 152); --rl: oklch(0.79 0.014 90);
      --fd: 'Bricolage Grotesque Variable', sans-serif; --fb: 'Plus Jakarta Sans Variable', system-ui, sans-serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 72rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 0.95rem; }
    .rail { position: sticky; top: 0; z-index: 4; height: 4px; background: var(--sf); }
    .prog { height: 100%; transform-origin: left; transform: scaleX(0.16); background: var(--acc); }
    .col, .bp { display: grid; gap: 0.45rem; }
    .row, .tabs { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.4rem; align-items: center; }
    .mono, th { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.09em; text-transform: uppercase; color: var(--mut); }
    .acc { color: var(--acc); }
    h1, p { margin: 0; }
    h1 { font: 700 clamp(2.6rem, 5vw, 4.2rem)/0.99 var(--fd); letter-spacing: -0.025em; }
    p { font-size: 1.03rem; line-height: 1.56; max-width: 56ch; }
    .ctrk { height: 7px; border: 1px solid var(--rl); background: var(--sf); overflow: hidden; }
    .cal { width: 44%; height: 100%; background: var(--acc); }
    .btn, .bp { border: 1px solid var(--rl); border-radius: 2px; }
    .btn { padding: 0.4rem 0.64rem; background: var(--bg); color: var(--ink); font: 600 0.76rem/1.1 var(--fm); cursor: pointer; }
    .btn.on, .btn[aria-pressed='true'] { background: var(--acc); border-color: var(--acc); color: oklch(0.98 0.005 90); }
    .btn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .bp { padding: 0.85rem; background: var(--sf); overflow-x: auto; }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rl); }
    .sbg { fill: var(--bg); }
    .oa { fill: oklch(0.84 0.032 82); stroke: var(--ink); stroke-width: 1.4; }
    .ob { fill: oklch(0.39 0.085 152 / 0.22); stroke: var(--acc); stroke-width: 1.5; }
    table { width: 100%; border-collapse: collapse; background: var(--bg); font-variant-numeric: tabular-nums; }
    th, td { text-align: left; padding: 0.4rem 0.46rem; border-bottom: 1px solid var(--rl); font-size: 0.88rem; }
    .num { font-family: var(--fm); }
    tr.hi td { background: oklch(0.92 0.025 148); font-weight: 600; }
    @media (prefers-reduced-motion: reduce) { .cal, .bp, .prog, .ml, .mr { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 7. Naples Lithographic Vulcanology Plates (T2, Tuff Charcoal & Cinnabar)
    rows.append(
        _make_row(
            "v9_gsap_ed2_07_naples_vulcanology_plates",
            "T2",
            "Design a T2 documentary scrollytelling monograph for Archivio Vesuviano 1841 in Naples using Svelte 5.60, TypeScript, GSAP, ScrollTrigger, Lenis, and Native Modern CSS. Use volcanic tuff darkroom charcoal ground, archival cream ink (APCA >= 72), cinnabar-vermilion accents, Archivo Variable display, Newsreader Variable commentary, and JetBrains Mono Variable chronostratigraphy. Include an eruption era index (1631 / 1794 / 1872 / 1944), interactive seismic trace plate with continuous stylus sweep, ScrollTrigger scrubbed stratigraphic depth ruler, reduced-motion parity, and full unmount cleanup.",
            """- Volcanic tuff charcoal, cream ink, and cinnabar OKLCH tokens (`0px`/`2px` radii).
- Archivo Variable display, Newsreader Variable notes, JetBrains Mono Variable depths.
- Lenis + ScrollTrigger scrub vertical depth rail while seismograph stylus sweeps continuously and era tabs animate waveforms; disposes ticker, Lenis, ScrollTriggers, context, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  interface Plate { yr: string; no: string; bed: string; dep: string; d: string; note: string; }

  const plates: readonly Plate[] = [
    { yr: '1631', no: 'TAV. I', bed: 'Sub-Plinian Lapilli', dep: '410cm', d: 'M14,68 L64,66 L94,24 L124,110 L158,38 L196,100 L346,68', note: 'Grey pumice fall recorded across Torre del Greco in copperplate folios.' },
    { yr: '1794', no: 'TAV. II', bed: 'Fissure Basalt Flow', dep: '285cm', d: 'M14,68 L72,64 L108,42 L144,94 L176,28 L212,110 L346,68', note: 'Southwest fracture opened seven vents simultaneously along the coast.' },
    { yr: '1872', no: 'TAV. III', bed: 'Atrio Scoria Veil', dep: '165cm', d: 'M14,68 L62,62 L102,50 L138,86 L172,18 L206,118 L346,68', note: 'Electromagnetic drums logged harmonic tremor before the main paroxysm.' }
  ];

  let idx = $state(0);
  let rootEl = $state<HTMLElement | null>(null);
  let pathEl = $state<SVGPathElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  const cur = $derived(plates[idx]);

  function pick(i: number): void {
    if (i === idx) return;
    idx = i;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !pathEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(pathEl, { opacity: 0.35, scaleY: 0.55, transformOrigin: 'center' }, { opacity: 1, scaleY: 1, duration: 0.36, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1.0, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number): void => { lenis.raf(t * 1000); };
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.sty', { x: 280, duration: 1.85, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.plate', { y: -13, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.fill', { scaleY: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { tl?.kill(); tl = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <header class="head">
    <div class="row"><span class="mono">ARCHIVIO VESUVIANO 1841 · NAPOLI</span><span class="mono acc">LITHOGRAPH FOLIO</span></div>
    <h1>Vesuvian Ash Strata</h1>
    <p>Nineteenth-century electromagnetic seismograms paired with core-sampled tephra horizons from Naples.</p>
  </header>

  <section class="grid">
    <aside class="aside">
      <div class="trk" aria-hidden="true"><div class="fill"></div></div>
      <div class="col" role="tablist" aria-label="Eruption plates">
        {#each plates as p, i (p.yr)}
          <button type="button" role="tab" aria-selected={idx === i} class={['ebtn', idx === i && 'on']} onclick={() => pick(i)}>
            <span class="mono">{p.no} · {p.dep}</span><strong class="yr">{p.yr}</strong>
          </button>
        {/each}
      </div>
    </aside>

    <article class="plate" aria-live="polite">
      <div class="row"><span class="mono">{cur.no} · {cur.yr}</span><span class="mono acc">DEPTH {cur.dep}</span></div>
      <svg viewBox="0 0 360 136" class="svg" role="img" aria-label={`Seismogram for ${cur.yr}`}>
        <rect width="360" height="136" class="sbg" />
        <line x1="14" y1="68" x2="346" y2="68" class="zero" />
        <path bind:this={pathEl} d={cur.d} class="tr" />
        <rect x="24" y="10" width="22" height="116" class="sty" />
      </svg>
      <h2>{cur.yr} — {cur.bed}</h2>
      <p>{cur.note}</p>
    </article>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.135 0.008 30); --sf: oklch(0.185 0.01 30); --ink: oklch(0.945 0.01 80);
      --mut: oklch(0.75 0.012 75); --acc: oklch(0.62 0.22 28); --rl: oklch(0.32 0.012 30);
      --fd: 'Archivo Variable', sans-serif; --fb: 'Newsreader Variable', Georgia, serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 74rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 1.15rem; overflow-x: clip; }
    .head, .col, .plate { display: grid; gap: 0.45rem; }
    .head { padding-bottom: 0.7rem; border-bottom: 1px solid var(--rl); }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
    .mono { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
    .acc { color: oklch(0.75 0.19 28); }
    h1, h2, p { margin: 0; }
    h1 { font: 800 clamp(2.65rem, 5.4vw, 4.5rem)/0.96 var(--fd); letter-spacing: -0.03em; }
    h2 { font: 700 clamp(1.5rem, 2.4vw, 2rem)/1.1 var(--fd); }
    p { font-size: 1.0625rem; line-height: 1.56; max-width: 58ch; }
    .grid { display: grid; grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.35fr); gap: 1.15rem; align-items: start; }
    .aside { display: grid; grid-template-columns: 6px minmax(0, 1fr); gap: 0.6rem; }
    .trk, .ebtn, .plate { border: 1px solid var(--rl); background: var(--sf); }
    .trk { overflow: hidden; }
    .fill { width: 100%; height: 100%; transform-origin: top; transform: scaleY(0.24); background: var(--acc); }
    .ebtn { display: grid; gap: 0.14rem; text-align: left; padding: 0.68rem; border-radius: 0px; color: var(--ink); cursor: pointer; }
    .ebtn.on { border-color: var(--acc); background: oklch(0.23 0.016 28); box-shadow: inset 3px 0 0 var(--acc); }
    .ebtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .yr { font: 700 1.35rem/1 var(--fd); }
    .plate { padding: 1rem; border-radius: 2px; }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rl); }
    .sbg { fill: var(--bg); }
    .zero { stroke: var(--rl); stroke-dasharray: 5 5; }
    .tr { fill: none; stroke: var(--acc); stroke-width: 2.3; }
    .sty { fill: oklch(0.62 0.22 28 / 0.28); stroke: var(--acc); stroke-width: 1.2; }
    @media (max-width: 820px) { .grid { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .sty, .plate, .fill, .tr { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 8. Cremona Spruce Soundboard Resonance Monograph (T1, Maple & Crimson)
    rows.append(
        _make_row(
            "v9_gsap_ed2_08_cremona_luthier_varnish",
            "T1",
            "Build a T1 acoustic lutherie monograph for Bottega Stradivariana Torrazzo in Cremona using Svelte 5.60, TypeScript, GSAP, ScrollTrigger, and Native Modern CSS. Use aged maple-ivory ground, ebony fingerboard ink (APCA >= 72), madder-crimson varnish accents, Instrument Serif display, Newsreader Variable notes, and JetBrains Mono Variable tap-tone data. Include an interactive Chladni nodal mode switcher (Mode 2 X-Cross / Mode 5 Ring / Helmholtz A0), SVG spruce soundboard graduation visualizer, ScrollTrigger scrubbed thickness rule, calm continuous bow-stroke motion, reduced-motion parity, and clean $effect teardown.",
            """- Maple ivory, ebony ink, and madder-crimson OKLCH tokens with `2px` radii.
- Instrument Serif (400) display, Newsreader Variable notes, JetBrains Mono Variable Hz readouts.
- GSAP + ScrollTrigger scrub graduation rule while bow-hair rail & soundboard float calmly; mode tabs animate nodal rings; disposes ScrollTriggers, context, timelines, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';

  interface Mode { id: string; code: string; name: string; hz: string; mm: string; rx: number; ry: number; note: string; }

  const modes: readonly Mode[] = [
    { id: 'm2', code: 'MODE 2', name: 'X-Cross Torsional', hz: '168 Hz', mm: '2.7 mm', rx: 68, ry: 32, note: 'Symmetrical nodal curves equalize bass and treble flexibility across spruce.' },
    { id: 'm5', code: 'MODE 5', name: 'Ring Breathing', hz: '354 Hz', mm: '3.0 mm', rx: 52, ry: 56, note: 'Closed oval nodal ring centers under the bridge feet, setting the tap-tone.' },
    { id: 'a0', code: 'AIR A0', name: 'Helmholtz Cavity', hz: '276 Hz', mm: '2.4 mm', rx: 84, ry: 44, note: 'F-hole compliance couples with top arching to reinforce the G fundamental.' }
  ];

  let idx = $state(0);
  let rootEl = $state<HTMLElement | null>(null);
  let svgEl = $state<SVGSVGElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  const cur = $derived(modes[idx]);

  function pick(i: number): void {
    if (i === idx) return;
    idx = i;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !svgEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(svgEl.querySelectorAll('.ring'), { opacity: 0.4, scale: 0.86, transformOrigin: '180px 86px' }, { opacity: 1, scale: 1, duration: 0.38, stagger: 0.05, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.to('.bow', { xPercent: 105, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.panel', { y: -13, duration: 2.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.fill', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { tl?.kill(); tl = null; ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <div class="rail" aria-hidden="true"><div class="fill"></div></div>
  <header class="head">
    <span class="lbl">BOTTEGA TORRAZZO · CREMONA</span>
    <h1>Spruce Soundboard Resonance</h1>
    <p>Free-plate Chladni nodal patterns and madder varnish graduations tuned on split alpine spruce.</p>
    <div class="btrk" aria-hidden="true"><div class="bow"></div></div>
  </header>

  <section class="grid">
    <div class="col" role="tablist" aria-label="Acoustic eigenmodes">
      {#each modes as m, i (m.id)}
        <button type="button" role="tab" aria-selected={idx === i} class={['mbtn', idx === i && 'on']} onclick={() => pick(i)}>
          <span class="lbl">{m.code} · {m.hz}</span><span class="mname">{m.name}</span>
        </button>
      {/each}
    </div>

    <article class="panel" aria-live="polite">
      <div class="row"><span class="lbl">{cur.code} · {cur.hz}</span><span class="lbl acc">CROWN {cur.mm}</span></div>
      <svg bind:this={svgEl} viewBox="0 0 360 172" class="svg" role="img" aria-label={`Chladni contour for ${cur.name}`}>
        <rect width="360" height="172" class="sbg" />
        <ellipse cx="180" cy="86" rx="146" ry="68" class="out" />
        <ellipse cx="180" cy="86" rx={cur.rx} ry={cur.ry} class="ring r1" />
        <ellipse cx="180" cy="86" rx={Math.round(cur.rx * 0.58)} ry={Math.round(cur.ry * 0.58)} class="ring r2" />
        <path d="M132,62 C124,78 140,94 132,110" class="fh" /><path d="M228,62 C236,78 220,94 228,110" class="fh" />
      </svg>
      <h2>{cur.name}</h2>
      <p>{cur.note}</p>
    </article>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.965 0.016 86); --sf: oklch(0.928 0.02 82); --ink: oklch(0.16 0.014 45);
      --mut: oklch(0.38 0.018 48); --acc: oklch(0.45 0.16 24); --rl: oklch(0.79 0.02 78);
      --fd: 'Instrument Serif', Georgia, serif; --fb: 'Newsreader Variable', Georgia, serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 72rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 1.15rem; }
    .rail { position: sticky; top: 0; z-index: 4; height: 4px; background: var(--sf); border-bottom: 1px solid var(--rl); }
    .fill { height: 100%; transform-origin: left; transform: scaleX(0.2); background: var(--acc); }
    .head, .col, .panel { display: grid; gap: 0.45rem; }
    .head { padding-bottom: 0.72rem; border-bottom: 1px solid var(--rl); }
    .lbl { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.11em; text-transform: uppercase; color: var(--mut); }
    .acc { color: var(--acc); }
    h1, h2, p { margin: 0; }
    h1 { font: 400 clamp(2.9rem, 5.8vw, 4.9rem)/0.95 var(--fd); }
    h2 { font: 400 clamp(1.7rem, 2.8vw, 2.2rem)/1.05 var(--fd); }
    p { font-size: 1.0625rem; line-height: 1.58; max-width: 58ch; }
    .btrk { height: 7px; border: 1px solid var(--rl); background: var(--sf); overflow: hidden; }
    .bow { width: 48%; height: 100%; background: var(--acc); }
    .grid { display: grid; grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.35fr); gap: 1.15rem; align-items: start; }
    .mbtn, .panel { border: 1px solid var(--rl); border-radius: 2px; }
    .mbtn { display: grid; gap: 0.16rem; text-align: left; padding: 0.76rem; background: var(--bg); color: var(--ink); cursor: pointer; }
    .mbtn.on { background: var(--sf); border-color: var(--acc); box-shadow: inset 3px 0 0 var(--acc); }
    .mbtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .mname { font: 400 1.4rem/1.1 var(--fd); }
    .panel { padding: 1rem; background: var(--sf); }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rl); }
    .sbg { fill: oklch(0.978 0.012 88); }
    .out { fill: oklch(0.91 0.025 78); stroke: var(--ink); stroke-width: 1.6; }
    .ring { fill: none; stroke: var(--acc); }
    .r1 { stroke-width: 2; stroke-dasharray: 7 4; }
    .r2 { stroke-width: 1.5; }
    .fh { fill: none; stroke: var(--ink); stroke-width: 2.2; }
    @media (max-width: 820px) { .grid { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { .bow, .panel, .fill, .ring { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 9. Seoul Hanok Roof-Eaves Solar Survey (T2, Hanji Chalk & Celadon)
    rows.append(
        _make_row(
            "v9_gsap_ed2_09_seoul_hanok_eaves",
            "T2",
            "Create a T2 architectural solar-geometry monograph for Bukchon Timber Survey in Seoul using Svelte 5.60, TypeScript, GSAP, ScrollTrigger, Lenis, and Native Modern CSS. Use crisp hanji-chalk ground, inkstone black ink (APCA >= 72), celadon-jade accents, Space Grotesk Variable display, Rethink Sans Variable body, and JetBrains Mono Variable solar-altitude telemetry. Include a season switcher (Winter Solstice / Equinox / Summer Solstice), pointer-reactive shadow projection via gsap.quickTo, continuous diurnal sun-arc sweep, ScrollTrigger scrubbed bracket elevation track, reduced-motion parity, and clean teardown.",
            """- Hanji chalk, inkstone black, and celadon-jade OKLCH tokens with `1px`/`2px` radii.
- Space Grotesk Variable display, Rethink Sans Variable prose, JetBrains Mono Variable solar metrics.
- Lenis + ScrollTrigger scrub bracket rail while sun disc, eaves card, and `gsap.quickTo` shadow wedge drive T2 motion; disposes ticker, Lenis, ScrollTriggers, context, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  type SKey = 'winter' | 'equinox' | 'summer';
  interface Solar { name: string; alt: string; reach: string; ry: number; sx: number; note: string; }

  const seasons: Record<SKey, Solar> = {
    winter: { name: 'Winter Solstice', alt: '29.1°', reach: '3,420mm', ry: 136, sx: 288, note: 'Low December sun clears the 1,150mm pine eaves, warming the veranda.' },
    equinox: { name: 'Vernal Equinox', alt: '52.5°', reach: '1,640mm', ry: 100, sx: 236, note: 'Spring incidence bisects the granite step while ventilating the hall.' },
    summer: { name: 'Summer Solstice', alt: '75.9°', reach: '290mm', ry: 60, sx: 190, note: 'Steep zenith strikes only the ceramic drip edge, shading the floor.' }
  };

  const order: readonly SKey[] = ['winter', 'equinox', 'summer'];
  let active = $state<SKey>('winter');
  let rootEl = $state<HTMLElement | null>(null);
  let cardEl = $state<HTMLElement | null>(null);
  let shadeEl = $state<SVGPolygonElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  let qx: gsap.QuickToFunc | null = null;
  const cur = $derived(seasons[active]);

  function pick(k: SKey): void {
    if (k === active) return;
    active = k;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !cardEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(cardEl.querySelectorAll('.ray'), { opacity: 0.4, y: 8 }, { opacity: 1, y: 0, duration: 0.34, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 0.98, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number): void => { lenis.raf(t * 1000); };
    gsap.ticker.add(onTick);
    if (shadeEl) qx = gsap.quickTo(shadeEl, 'x', { duration: 0.28, ease: 'power3.out' });
    const onMove = (ev: PointerEvent): void => {
      if (!cardEl || !qx) return;
      const r = cardEl.getBoundingClientRect();
      qx(((ev.clientX - r.left) / r.width - 0.5) * 32);
    };
    window.addEventListener('pointermove', onMove);
    const ctx = gsap.context(() => {
      gsap.to('.sun', { x: 112, y: -16, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.card', { y: -13, duration: 2.0, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.prog', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { window.removeEventListener('pointermove', onMove); tl?.kill(); tl = null; qx = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <div class="rail" aria-hidden="true"><div class="prog"></div></div>
  <header class="col">
    <div class="row"><span class="mono">BUKCHON TIMBER SURVEY · SEOUL</span><span class="mono acc">SOLAR GEOMETRY</span></div>
    <h1>Hanok Eaves & Solstice Light</h1>
    <p>Cantilevered red-pine rafters calibrated to admit winter sun while shielding verandas from zenith glare.</p>
    <div class="tabs" role="tablist" aria-label="Solar seasons">
      {#each order as s (s)}
        <button type="button" role="tab" aria-selected={active === s} class={['sbtn', active === s && 'on']} onclick={() => pick(s)}>{seasons[s].name}</button>
      {/each}
    </div>
  </header>

  <section class="card" bind:this={cardEl} aria-live="polite">
    <div class="row"><span class="mono">{cur.name} · ALT {cur.alt}</span><span class="mono acc">REACH {cur.reach}</span></div>
    <svg viewBox="0 0 420 168" class="svg" role="img" aria-label={`Eaves shadow for ${cur.name}`}>
      <rect width="420" height="168" class="sbg" />
      <circle cx="56" cy="40" r="14" class="sun" />
      <polygon bind:this={shadeEl} points={`182,66 ${cur.sx},140 396,140 396,66`} class="shd" />
      <line x1="66" y1="46" x2={cur.sx} y2={cur.ry} class="ray" />
      <polygon points="154,66 396,32 396,60 182,74" class="roof" />
      <rect x="242" y="66" width="12" height="74" class="roof" />
      <line x1="20" y1="140" x2="400" y2="140" class="gnd" />
    </svg>
    <p>{cur.note}</p>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.978 0.005 90); --sf: oklch(0.942 0.009 92); --ink: oklch(0.15 0.01 255);
      --mut: oklch(0.38 0.012 245); --acc: oklch(0.43 0.085 174); --rl: oklch(0.8 0.012 210);
      --fd: 'Space Grotesk Variable', sans-serif; --fb: 'Rethink Sans Variable', system-ui, sans-serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 72rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 1.1rem; }
    .rail { position: sticky; top: 0; z-index: 4; height: 4px; background: var(--sf); border-bottom: 1px solid var(--rl); }
    .prog { height: 100%; transform-origin: left; transform: scaleX(0.18); background: var(--acc); }
    .col, .card { display: grid; gap: 0.5rem; }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
    .tabs { display: flex; flex-wrap: wrap; gap: 0.45rem; }
    .mono { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
    .acc { color: var(--acc); }
    h1, p { margin: 0; }
    h1 { font: 700 clamp(2.6rem, 5.2vw, 4.4rem)/0.98 var(--fd); letter-spacing: -0.03em; }
    p { font-size: 1.03rem; line-height: 1.56; max-width: 58ch; }
    .sbtn, .card { border: 1px solid var(--rl); border-radius: 1px; }
    .sbtn { padding: 0.44rem 0.76rem; background: var(--bg); color: var(--ink); font: 600 0.78rem/1 var(--fm); cursor: pointer; }
    .sbtn.on { background: var(--ink); border-color: var(--ink); color: var(--bg); }
    .sbtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .card { padding: 1rem; background: var(--sf); }
    .svg { width: 100%; height: auto; display: block; border: 1px solid var(--rl); }
    .sbg { fill: var(--bg); }
    .sun { fill: var(--acc); }
    .shd { fill: oklch(0.43 0.085 174 / 0.18); }
    .ray { stroke: var(--acc); stroke-width: 2; stroke-dasharray: 6 4; }
    .roof { fill: var(--ink); }
    .gnd { stroke: var(--ink); stroke-width: 1.8; }
    @media (prefers-reduced-motion: reduce) { .sun, .card, .prog, .shd, .ray { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    # 10. Buenos Aires Wood-Type Letterpress Broadsheet (T2, Newsprint & Ultramarine)
    rows.append(
        _make_row(
            "v9_gsap_ed2_10_buenos_aires_letterpress",
            "T2",
            "Design a T2 kinetic letterpress poster broadsheet for Imprenta San Telmo in Buenos Aires using Svelte 5.60, TypeScript, GSAP, ScrollTrigger, Lenis, and Native Modern CSS. Use warm newsprint buff ground, carbon-press ink (APCA >= 72), ultramarine press-ink accents, Syne Variable display, Plus Jakarta Sans Variable prose, and JetBrains Mono Variable chase specs. Include twin counter-gliding wood-type proof bands, interactive chase lockup switcher (Titular 144pt / Cartel 96pt / Volante 60pt), a tabular ink-density press ledger with tabular numerals, ScrollTrigger scrubbed cylinder-impression bar, reduced-motion parity, and strict teardown.",
            """- Newsprint buff, carbon ink, and ultramarine OKLCH tokens with `0px` radii.
- Syne Variable display, Plus Jakarta Sans Variable prose, JetBrains Mono Variable tabular table.
- Lenis + ScrollTrigger scrub impression bar while twin wood-type proof bands glide continuously and lockup tabs stagger slugs; disposes ticker, Lenis, ScrollTriggers, context, and `gsap.ticker.sleep()`.""",
            """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';

  type LKey = 'titular' | 'cartel' | 'volante';
  interface Chase { name: string; wood: string; pt: number; ink: string; proof: string; slugs: readonly string[]; }

  const lockups: Record<LKey, Chase> = {
    titular: { name: 'Titular 144pt', wood: 'Pearwood', pt: 144, ink: '1.68D', proof: 'TEATRO · MILONGA · EDICIÓN', slugs: ['144PT', 'QUOIN-L', 'FURN-36', 'REGLET'] },
    cartel: { name: 'Cartel 96pt', wood: 'Maple', pt: 96, ink: '1.52D', proof: 'SAN TELMO · TIPOGRAFÍA', slugs: ['96PT', 'QUOIN-M', 'FURN-24', 'CHASE'] },
    volante: { name: 'Volante 60pt', wood: 'Boxwood', pt: 60, ink: '1.44D', proof: 'PRENSA · BUENOS AIRES', slugs: ['60PT', 'QUOIN-S', 'FURN-12', 'BEARER'] }
  };

  const keys: readonly LKey[] = ['titular', 'cartel', 'volante'];
  let active = $state<LKey>('titular');
  let rootEl = $state<HTMLElement | null>(null);
  let chaseEl = $state<HTMLElement | null>(null);
  let tl: gsap.core.Timeline | null = null;
  const spec = $derived(lockups[active]);

  function pick(k: LKey): void {
    if (k === active) return;
    active = k;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !chaseEl) return;
    tl?.kill();
    tl = gsap.timeline().fromTo(chaseEl.querySelectorAll('.slug'), { y: 12, opacity: 0.6 }, { y: 0, opacity: 1, duration: 0.34, stagger: 0.04, ease: 'power2.out' });
  }

  $effect(() => {
    const el = rootEl;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 0.96, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number): void => { lenis.raf(t * 1000); };
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.fwd', { xPercent: -26, duration: 8, repeat: -1, ease: 'none' });
      gsap.fromTo('.rev', { xPercent: -26 }, { xPercent: 0, duration: 9.2, repeat: -1, ease: 'none' });
      gsap.to('.prog', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, el);
    return () => { tl?.kill(); tl = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  });
</script>

<main class="wrap" bind:this={rootEl}>
  <div class="rail" aria-hidden="true"><div class="prog"></div></div>
  <header class="col">
    <div class="row"><span class="mono">IMPRENTA SAN TELMO · BUENOS AIRES</span><span class="mono acc">CYLINDER PRESS</span></div>
    <h1>Wood-Type Poster Lockups</h1>
    <p>Hand-inked pearwood and maple display founts locked into iron chases for Buenos Aires broadsheets.</p>
  </header>

  <section class="bands" aria-hidden="true">
    <div class="win"><div class="fwd"><span>{spec.proof} · {spec.proof} · </span><span>{spec.proof} · {spec.proof} · </span></div></div>
    <div class="win alt"><div class="rev"><span>ULTRAMARINE {spec.ink} · </span><span>ULTRAMARINE {spec.ink} · </span></div></div>
  </section>

  <div class="tabs" role="tablist" aria-label="Lockups">
    {#each keys as k (k)}
      <button type="button" role="tab" aria-selected={active === k} class={['lbtn', active === k && 'on']} onclick={() => pick(k)}>{lockups[k].name}</button>
    {/each}
  </div>

  <section class="box" bind:this={chaseEl} aria-live="polite">
    <div class="slugs">
      {#each spec.slugs as s (s)}
        <div class="slug">{s}</div>
      {/each}
    </div>
    <table>
      <thead><tr><th scope="col">Lockup</th><th scope="col">Wood</th><th scope="col">Pt</th><th scope="col">Ink</th></tr></thead>
      <tbody>
        {#each keys as k (k)}
          <tr class={[active === k && 'hi']}><td>{lockups[k].name}</td><td>{lockups[k].wood}</td><td class="num">{lockups[k].pt}</td><td class="num">{lockups[k].ink}</td></tr>
        {/each}
      </tbody>
    </table>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.955 0.014 88); --sf: oklch(0.918 0.017 85); --ink: oklch(0.14 0.008 260);
      --mut: oklch(0.37 0.012 255); --acc: oklch(0.41 0.17 264); --rl: oklch(0.22 0.01 260);
      --fd: 'Syne Variable', sans-serif; --fb: 'Plus Jakarta Sans Variable', system-ui, sans-serif; --fm: 'JetBrains Mono Variable', monospace;
    }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 74rem; margin: 0 auto; min-height: 124svh; padding: clamp(1.2rem, 3vw, 2.2rem); display: grid; align-content: start; gap: 0.95rem; overflow-x: clip; }
    .rail { position: sticky; top: 0; z-index: 4; height: 4px; background: var(--sf); }
    .prog { height: 100%; transform-origin: left; transform: scaleX(0.18); background: var(--acc); }
    .col, .box { display: grid; gap: 0.45rem; }
    .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; padding-bottom: 0.3rem; border-bottom: 2px solid var(--rl); }
    .mono, th { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
    .acc { color: var(--acc); }
    h1, p { margin: 0; }
    h1 { font: 800 clamp(2.65rem, 5.4vw, 4.5rem)/0.96 var(--fd); letter-spacing: -0.03em; }
    p { font-size: 1.03rem; line-height: 1.56; max-width: 56ch; }
    .bands { display: grid; gap: 0.34rem; }
    .win { overflow: hidden; border: 1px solid var(--rl); background: var(--ink); color: var(--bg); padding: 0.56rem 0; }
    .win.alt { background: var(--acc); color: oklch(0.98 0.005 90); }
    .fwd, .rev { display: flex; width: max-content; white-space: nowrap; font: 700 clamp(1.15rem, 2.2vw, 1.55rem)/1 var(--fd); letter-spacing: 0.06em; }
    .tabs { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .lbtn, .box { border: 1px solid var(--rl); border-radius: 0px; }
    .lbtn { padding: 0.4rem 0.72rem; background: var(--bg); color: var(--ink); font: 600 0.78rem/1 var(--fm); cursor: pointer; }
    .lbtn.on { background: var(--ink); color: var(--bg); }
    .lbtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .box { padding: 0.88rem; background: var(--sf); overflow-x: auto; }
    .slugs { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.42rem; }
    .slug { padding: 0.58rem; border: 1px solid var(--rl); background: var(--bg); font: 700 1.02rem/1.1 var(--fm); }
    table { width: 100%; border-collapse: collapse; background: var(--bg); font-variant-numeric: tabular-nums; }
    th, td { text-align: left; padding: 0.4rem 0.46rem; border-bottom: 1px solid var(--rl); font-size: 0.88rem; }
    .num { font-family: var(--fm); }
    tr.hi td { background: oklch(0.9 0.03 262); font-weight: 600; }
    @media (max-width: 720px) { .slugs { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (prefers-reduced-motion: reduce) { .fwd, .rev, .prog, .slug { transform: none !important; opacity: 1 !important; } }
  }
</style>""",
        )
    )

    return rows


def _verify_worker(item: tuple[str, dict[str, str], str]) -> dict[str, Any]:
    rid, files, tier = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(
        files,
        aesthetic_world="W24_cinema_film_grain_vermilion",
        motion_tier=tier,
    )
    rt = res.get("runtime") or {}
    sc = res.get("static_checks") or {}
    return {
        "id": rid,
        "tier": tier,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "hygiene_violations": (res.get("hygiene") or {}).get("violations") or [],
        "static_checks": {k: bool(v.get("ok")) for k, v in sc.items()},
        "static_errors": {k: (v.get("stderr") or "")[-400:] for k, v in sc.items() if not v.get("ok")},
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
        "delta_time": rt.get("delta_time", 0.0),
        "delta_pointer": rt.get("delta_pointer", 0.0),
        "strobe": bool(rt.get("strobe_flicker_detected", False)),
        "reduced_motion_delta": rt.get("reduced_motion_delta", 0.0),
        "reduced_motion_h1_opacity": rt.get("reduced_motion_h1_opacity", 0.0),
        "desktop_overflow": rt.get("desktop_overflow_px", 0),
        "mobile_overflow": rt.get("mobile_overflow_px", 0),
    }


def _check_contract(rows: list[dict[str, Any]]) -> list[str]:
    errs: list[str] = []
    hex_in_style = re.compile(r"#[0-9a-fA-F]{3,8}\b")
    style_re = re.compile(r"<style\b[^>]*>([\s\S]*?)</style>", re.I)
    radius_re = re.compile(r"border-radius\s*:\s*([0-9]+(?:\.[0-9]+)?)(rem|px|%)", re.I)
    for r in rows:
        rid = r["id"]
        files = extract_files_from_row(r)
        code = files.get("src/App.svelte", "")
        if not code:
            errs.append(f"{rid}:missing_src_App_svelte")
            continue
        low = (r["messages"][1]["content"] + "\n" + code).lower()
        for city in FORBIDDEN_CITIES:
            if re.search(rf"\b{re.escape(city)}\b", low):
                errs.append(f"{rid}:forbidden_city:{city}")
        if "gsap.registerPlugin(ScrollTrigger)" not in code:
            errs.append(f"{rid}:missing_registerPlugin_ScrollTrigger")
        if "gsap.ticker.sleep()" not in code:
            errs.append(f"{rid}:missing_gsap_ticker_sleep")
        if "ctx.revert()" not in code:
            errs.append(f"{rid}:missing_ctx_revert")
        if "@import" in code:
            errs.append(f"{rid}:font_or_css_import_banned")
        for m in style_re.finditer(code):
            css = m.group(1)
            if hex_in_style.search(css):
                errs.append(f"{rid}:hex_color_in_style:{hex_in_style.search(css).group(0)}")
            for rm in radius_re.finditer(css):
                val = float(rm.group(1))
                unit = rm.group(2).lower()
                px = val if unit == "px" else (val * 16.0 if unit == "rem" else 999.0)
                if px > 2.001:
                    errs.append(f"{rid}:radius_exceeds_2px:{val}{unit}")
    return errs


def main() -> int:
    t0 = time.perf_counter()
    rows = build_specs()
    assert len(rows) == 10, f"Expected 10 rows, got {len(rows)}"
    print(f"[pack-gsap-ed2] Built {len(rows)} distinct GSAP + Lenis Svelte 5.60 editorial apps", flush=True)

    # 1. Static v9 policy & strict contract check
    for r in rows:
        pv = check_v9_policy(r)
        if pv:
            print("POLICY FAIL:", r["id"], pv, flush=True)
            return 1
    c_errs = _check_contract(rows)
    if c_errs:
        print("CONTRACT FAIL:", c_errs, flush=True)
        return 1
    print("[pack-gsap-ed2] Policy & strict contract check: 10/10 clean", flush=True)

    # 2. Pairwise 5-shingle alpha-renamed Jaccard (< 0.50) + cluster_dedup_rows (clone_ratio == 1.0)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_j = 0.0
    max_pair = ("", "")
    over_half: list[tuple[str, str, float]] = []
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            jac = shingle_jaccard(sigs[i][1], sigs[j][1])
            if jac > max_j:
                max_j = jac
                max_pair = (sigs[i][0], sigs[j][0])
            if jac >= 0.50:
                over_half.append((sigs[i][0], sigs[j][0], round(jac, 4)))
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.50, max_per_cluster=1)
    print(
        f"[pack-gsap-ed2] 5-shingle pairwise max_jaccard={max_j:.4f} ({max_pair[0]} vs {max_pair[1]}), "
        f"dedup={dstats}",
        flush=True,
    )
    if over_half or len(dedup) != len(rows) or dstats.get("clone_ratio") != 1.0:
        print("CLONE/JACCARD FAIL:", over_half, dstats, flush=True)
        return 1

    # 3. Leakage firewall against canary_10 + arena_briefs_20 + arena_enterprise_20
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.50)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack-gsap-ed2] Leakage firewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE FAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 4. Exact Qwen3.8 supervised token count check
    from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    sup_counts: list[tuple[str, int]] = []
    over_cap: list[tuple[str, int]] = []
    for r in rows:
        enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
        sup = int(enc["supervised_token_count"])
        sup_counts.append((r["id"], sup))
        print(f"  [tok] {r['id']}: supervised_tokens={sup}", flush=True)
        if sup > 2800:
            over_cap.append((r["id"], sup))
    min_sup = min(s for _, s in sup_counts)
    max_sup = max(s for _, s in sup_counts)
    print(f"[pack-gsap-ed2] Qwen3.8 supervised tokens: min={min_sup}, max={max_sup}", flush=True)
    if over_cap:
        print("OVER TOKEN CAP (>2800):", over_cap, flush=True)
        return 1

    # 5. Real @sveltejs/mcp svelte-autofixer batch check (10/10 0-issue)
    af_items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_gsap_ed2_af_in.json")
    out_p = Path("/tmp/v9_pack_gsap_ed2_af_out.json")
    in_p.write_text(json.dumps(af_items), encoding="utf-8")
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
        f"[pack-gsap-ed2] @sveltejs/mcp svelte-autofixer: "
        f"{len(af_items) - len(bad_af)}/{len(af_items)} 0-issue clean "
        f"(fully_clean={af_rep.get('fully_clean_count')}/{len(af_items)})",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF BAD:", b["id"], b["issues"], flush=True)
        return 1

    # 6. 100% LIVE verify_candidate(..., aesthetic_world="W24_cinema_film_grain_vermilion", motion_tier=tier)
    jobs = [(r["id"], extract_files_from_row(r), str(r["motion_tier"])) for r in rows]
    print(f"[pack-gsap-ed2] Running LIVE verify_candidate on {len(jobs)} apps (W24_cinema_film_grain_vermilion)...", flush=True)
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = f"{rec['apca_body']:.1f}" if isinstance(rec["apca_body"], (int, float)) else "n/a"
            ratio = f"{rec['h1_body_ratio']:.2f}" if isinstance(rec["h1_body_ratio"], (int, float)) else "n/a"
            dt = float(rec["delta_time"] or 0.0)
            dp = float(rec["delta_pointer"] or 0.0)
            m_delta = max(dt, dp)
            rmd = float(rec["reduced_motion_delta"] or 0.0)
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['tier']}) "
                f"apca={apca_b} h1/p={ratio} dt={dt:.4f} dp={dp:.4f} max_d={m_delta:.4f} "
                f"strobe={rec['strobe']} rm_d={rmd:.4f} raf={rec['leaked_rafs']} "
                f"ov={rec['desktop_overflow']}/{rec['mobile_overflow']} {rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_errors"]:
                    print("    STATIC:", rec["static_errors"], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    extra_fails: list[str] = []
    for rec in v_res:
        if rec["leaked_rafs"] != 0:
            extra_fails.append(f"{rec['id']}:leaked_rafs={rec['leaked_rafs']}")
        m_delta = max(float(rec["delta_time"] or 0.0), float(rec["delta_pointer"] or 0.0))
        if m_delta < 0.008:
            extra_fails.append(f"{rec['id']}:max_delta<0.008({m_delta:.4f})")
        if rec["strobe"]:
            extra_fails.append(f"{rec['id']}:strobe_flicker")
        if float(rec["reduced_motion_delta"] or 0.0) > 0.015:
            extra_fails.append(f"{rec['id']}:rm_delta>0.015({rec['reduced_motion_delta']:.4f})")
        if rec["hygiene_violations"]:
            extra_fails.append(f"{rec['id']}:hygiene={len(rec['hygiene_violations'])}")
        for sk in ("svelte_check", "oxlint", "vite_build"):
            if not rec["static_checks"].get(sk):
                extra_fails.append(f"{rec['id']}:{sk}=False")

    print(
        f"[pack-gsap-ed2] Live verify_candidate: {len(v_res) - len(failed)}/{len(v_res)} PASS "
        f"in {time.perf_counter() - t0:.1f}s (extra_fails={extra_fails})",
        flush=True,
    )
    if failed or extra_fails:
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack-gsap-ed2] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
