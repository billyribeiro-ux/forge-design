#!/usr/bin/env python3
"""Author & 100% live-verify Forge-Design-27B v9 Implicit-Motion T1 Editorial Pack.

Solves the implicit-motion prompt gap: every user prompt is a realistic flagship /
lookbook / artisan craft catalog / monograph brief specifying only
"Svelte 5.60 + Native Modern CSS" (ZERO mention of T1/T2/T3/GSAP/Lenis/RAF/ambient/animated),
teaching the model that editorial flagships and craft catalogs naturally deserve refined,
living, subtle continuous motion that settles cleanly under `prefers-reduced-motion: reduce`.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_implicit_t1_editorial.jsonl`
containing 10 genuinely diverse, compact (1,800-2,700 tokens) single-file Svelte 5.60.2 +
TypeScript 7 (`svelte-check --tsgo`) apps:

  01. Maison Valois Linen Archive · Lille        — Flemish Flax Lookbook         (RAF + @attach, Light)
  02. Qingbai Kiln Editions · Jingdezhen         — Celadon Porcelain Catalog     (RAF + @attach, Light)
  03. Legatoria Oltrarno · Florence              — Marbled Paper Bindery Folio   (GSAP + @attach, Light)
  04. Maison Lévêque Parfumeur · Grasse          — Botanical Essence Monograph   (RAF + @attach, Light)
  05. Klingenwerk Wupper · Solingen              — Hand-Forged Cutlery Folio     (GSAP + @attach, Dark)
  06. Kantmuseum Minnewater · Bruges             — Bobbin-Lace Gallery Lookbook  (RAF + @attach, Light)
  07. Yoshino Hinoki Joinery Studio · Nara       — Cypress Joinery Monograph     (GSAP + @attach, Light)
  08. Bottega Scala Maiolica · Caltagirone       — Tin-Glazed Tile Studio        (GSAP + @attach, Light)
  09. Atelier Pastel du Tarn · Albi              — Woad-Blue Dye Monograph       (RAF + @attach, Dark)
  10. Sklárna Ohře Glassworks · Karlovy Vary     — Cut-Crystal Vessel Archive    (GSAP + @attach, Dark)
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
STAGING_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_PATH = STAGING_DIR / "pack_implicit_t1_editorial.jsonl"
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"
SVELTE_COMPILER_JS = REPO_ROOT / "sandbox_v2" / "node_modules" / "svelte" / "src" / "compiler" / "index.js"
PROC_DIR = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/"
    "snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0"
)
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
]
EXISTING_PACK_PATHS = [
    STAGING_DIR / "compact_ts7_mastery.jsonl",
    STAGING_DIR / "pack_webgl_ts7.jsonl",
    STAGING_DIR / "pack_gsap_ts7.jsonl",
    STAGING_DIR / "pack_lwc_ts7.jsonl",
    STAGING_DIR / "pack_raf_editorial_ts7.jsonl",
    STAGING_DIR / "pack_ogl_strict_ts7.jsonl",
    STAGING_DIR / "pack_gsap_editorial_v2.jsonl",
    STAGING_DIR / "pack_ogl_webgl2_v2.jsonl",
    STAGING_DIR / "pack_three_stage_v2.jsonl",
    STAGING_DIR / "pack_lwc_raf_v2.jsonl",
    STAGING_DIR / "pack_attach_motion_ts7.jsonl",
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
    "geneva",
    "berlin",
    "oaxaca",
    "coimbra",
)
FORBIDDEN_PROMPT_WORDS_RE = re.compile(
    r"\b(?:t1|t2|t3|gsap|lenis|requestanimationframe|raf|ambient|animated)\b",
    re.I,
)
VERIFIER_WORLD = "W24_cinema_film_grain_vermilion"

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
    prompt: str,
    think: str,
    svelte_code: str,
) -> dict[str, Any]:
    return {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": "motion_webgl",
        "interaction_mode": "single_shot",
        "motion_tier": "T1",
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


# =============================================================================
# 01. Maison Valois Linen Archive · Lille — Flemish Flax Lookbook (RAF, Light)
# =============================================================================
def build_01_lille_linen_lookbook() -> dict[str, Any]:
    prompt = (
        "Build an asymmetric editorial lookbook for Maison Valois Linen Archive in Lille using "
        "Svelte 5.60 + Native Modern CSS. Warm alabaster ground, sculptural serif masthead, "
        "3 seasonal weave specimens with interactive plate selector and tactile loom provenance specifications."
    )
    think = (
        "Maison Valois (Lille) is an editorial linen lookbook, so quiet living shuttle and warp motion "
        "elevates the craft even without motion keywords in the prompt. Use `{@attach loomAttach}` with "
        "`requestAnimationFrame` + `MediaQuery('(prefers-reduced-motion: reduce)')` so reduced motion settles "
        "at `opacity: 1` and teardown cancels cleanly. Alabaster/indigo `oklch(...)` (`<=2px`), Cormorant Garamond, Newsreader."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const PL = [
    ['VL-01', 'Dew-Retted', 'Toile de Lys', 185, '26/1 Flax', '14/cm', 'Lys Valley', 1.0, 'Unbleached plain weave beaten lightly so flax slubs stay luminous in gallery daylight.'],
    ['VL-02', 'Half-Bleach', 'Croisé Flandres', 260, '18/2 Twist', '18/cm', 'Armentières', 1.35, 'Steep 2/2 diagonal twill woven on wooden looms for architectural drape and crease memory.'],
    ['VL-03', 'Indigo Vat', 'Damas Ardoise', 310, '16/2 Line', '20/cm', 'Wambrechies', 1.65, 'Heavy chevron linen dyed in mineral slate and cold-pressed between beechwood rollers.']
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), ph = $state(0.8), lp = $state(0.5);
  let lm = $state.raw({ n: 42.6, pk: 28, rh: 64 });
  const cur = $derived(PL[idx]);
  const sx = $derived(92 + ((Math.sin(ph * 0.9) + 1) * 0.5) * 456);
  const sh = $derived(22 + Math.sin(ph * 1.4) * 14);
  const rib = $derived.by(() => {
    let d = '';
    for (let i = 0; i <= 20; i++) {
      const u = i / 20, x = 44 + u * 552, y = 158 + Math.sin(u * 9 * cur[7] + ph * 1.4) * (30 + cur[7] * 8) * Math.sin(u * Math.PI);
      d += `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)} `;
    }
    return d;
  });
  const warps = $derived(Array.from({ length: 6 }, (_, k) => ({ k, x: 108 + k * 84, cy: 158 + Math.sin(ph * 1.1 + k * 0.8) * 22 })));

  function pick(i: number): void { idx = i; lm = { n: +(38.4 + PL[i][7] * 7.2).toFixed(1), pk: 24 + i * 6, rh: 62 + i * 3 }; }
  function onMove(ev: PointerEvent): void {
    if (reduced.current) return;
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    if (r.width) lp = Math.max(0.08, Math.min(0.92, (ev.clientX - r.left) / r.width));
  }

  const loomAttach: Attachment<HTMLElement> = () => {
    if (reduced.current) { ph = 0.8; return; }
    let alive = true, raf = 0, prev = performance.now();
    const tick = (now: number): void => { if (!alive) return; ph += Math.min(0.05, (now - prev) / 1000) * 1.7; prev = now; raf = requestAnimationFrame(tick); };
    raf = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(raf); };
  };
</script>

{#snippet plate(it: (typeof PL)[number], i: number)}
  <button type="button" class={['pb', idx === i && 'on']} onclick={() => pick(i)}><span class="mn">{it[0]} · {it[3]}G</span><strong>{it[2]}</strong><span class="sb">{it[1]}</span></button>
{/snippet}

<div class="lb" {@attach loomAttach}>
  <main class="lf">
    <header class="hd"><span class="mn ac">MAISON VALOIS · LILLE</span><h1>Flemish Flax &amp; Loom Monograph</h1><p class="dk">Wet-spun linen editions woven along the Lys basin, recorded via draft geometry and shuttle cadence.</p></header>
    <section class="st" aria-label="Loom specimen" onpointermove={onMove}>
      <div class="rw"><span class="mn">{cur[0]} · {cur[6]}</span><span class="mn ac">SHED {sh.toFixed(0)} MM</span></div>
      <svg viewBox="0 0 640 296" class="sv" role="img" aria-label={cur[2]}>
        <rect width="640" height="296" fill="var(--sh)" /><rect x="44" y="24" width="552" height="248" fill="none" stroke="var(--ln)" />
        <path d={`${rib} L596,272 L44,272 Z`} class="ws" />
        {#each warps as w (w.k)}<rect x={w.x - 11} y={w.cy - 24} width="22" height="48" class="hb" />{/each}
        <path d={rib} fill="none" stroke="var(--ind)" stroke-width="3" />
        <polygon transform={`translate(${sx.toFixed(1)}, 158)`} points="-46,0 -20,-14 20,-14 46,0 20,14 -20,14" fill="var(--ink)" stroke="var(--acc)" stroke-width="2" />
        <line x1={(44 + lp * 552).toFixed(1)} y1="14" x2={(44 + lp * 552).toFixed(1)} y2="282" stroke="var(--acc)" stroke-width="1.8" />
      </svg>
      <p class="dk">{cur[8]}</p>
    </section>
  </main>
  <aside class="rt">
    <div class="ls" role="group" aria-label="Weave plates">
      <div class="rw"><span class="mn">SPECIMENS</span><span class="mn">0{idx + 1}/03</span></div>
      {#each PL as it, i (it[0])}{@render plate(it, i)}{/each}
    </div>
    <section class="pr" aria-label="Provenance">
      <span class="mn ac">PROVENANCE</span>
      <dl class="dl"><div><dt>Yarn</dt><dd>{cur[4]}</dd></div><div><dt>Reed</dt><dd>{cur[5]}</dd></div><div><dt>Tension</dt><dd>{lm.n} N/cm</dd></div><div><dt>Weft</dt><dd>{lm.pk}/cm · {lm.rh}%</dd></div></dl>
    </section>
  </aside>
</div>

<style>
  :global(:root){--bg:oklch(.964 .011 86);--sf:oklch(.936 .015 84);--sh:oklch(.984 .007 86);--ink:oklch(.175 .032 256);--mut:oklch(.33 .032 254);--acc:oklch(.45 .115 68);--ind:oklch(.34 .075 256);--ln:oklch(.79 .018 82)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Newsreader Variable',serif}
  .lb{max-width:80rem;margin:0 auto;padding:1.3rem;box-sizing:border-box;display:grid;grid-template-columns:1.38fr .82fr;gap:1.1rem;align-items:start}
  .lf,.rt,.ls,.hd,.st,.pr,.dl{display:grid;gap:.55rem;min-width:0}.hd{gap:.2rem;padding-bottom:.6rem;border-bottom:2px solid var(--ink)}
  .mn,dt,dd{font-family:'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}.mn,dt{font-size:.7rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--mut)}.ac{color:var(--acc)}
  h1,.dk,.dl,dd{margin:0}h1{font:600 clamp(2.8rem,4.5vw,3.8rem)/.95 'Cormorant Garamond',serif}.dk{font-size:1rem;line-height:1.5}
  .st,.pr,.pb{border:1px solid var(--ln);border-radius:2px;background:var(--sf);padding:.72rem}
  .rw,.dl div{display:flex;justify-content:space-between;align-items:center;gap:.4rem;flex-wrap:wrap}
  .sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}.ws{fill:oklch(.72 .06 252/.42)}.hb{fill:oklch(.83 .045 74/.74);stroke:var(--ind)}
  .pb{text-align:left;display:grid;gap:.1rem;color:var(--ink);background:var(--sh);cursor:pointer}.pb strong{font:600 1.28rem/1.08 'Cormorant Garamond',serif}.sb{font-size:.83rem;color:var(--mut)}
  .pb.on{background:var(--ink);border-color:var(--ink);color:var(--sh)}.pb.on .mn,.pb.on .sb{color:oklch(.86 .018 84)}
  .dl{gap:.32rem}.dl div{padding-bottom:.28rem;border-bottom:1px solid var(--ln)}.dl div:last-child{border:0;padding:0}dd{font-size:.82rem;font-weight:600}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.lb{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>"""
    return _make_row("v9_imp_t1_01_lille_linen_lookbook", prompt, think, code)


# =============================================================================
# 02. Qingbai Kiln Editions · Jingdezhen — Celadon Porcelain Catalog (RAF, Light)
# =============================================================================
def build_02_jingdezhen_celadon_catalog() -> dict[str, Any]:
    prompt = (
        "Create an artisan porcelain vessel catalog for Qingbai Kiln Editions in Jingdezhen using "
        "Svelte 5.60 + Native Modern CSS. Pale celadon-chalk ground, sculptural display serif headings, "
        "3 wood-fired vessel editions with glaze-firing selector, kiln atmosphere control, and clay provenance notes."
    )
    think = (
        "Qingbai Kiln Editions (Jingdezhen) is an artisan porcelain catalog where gentle dragon-kiln isotherm "
        "motion gives the firing archive life even without motion terms in the brief. Drive `$state` in "
        "`{@attach kilnAttach}` via `requestAnimationFrame` + `MediaQuery('(prefers-reduced-motion: reduce)')` so "
        "reduced motion settles at `opacity: 1` with clean teardown. Celadon-chalk/iron `oklch(...)` (`<=2px`), Fraunces, Plus Jakarta Sans, JetBrains Mono."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const ED = [
    ['QB-108', 'Shadow-Blue Bowl', 'Qingbai Glaze', 1295, 74, 12, 14, 'Gaoling Kaolin', 'Thin translucent porcelain pooling ice-blue inside incised lotus ribs under wood reduction.'],
    ['QB-214', 'Plum-Vase Meiping', 'Fenqing Celadon', 1310, 71, 18, 18, 'Sanbao Stone', 'Triple-dipped jade celadon cooled forty-eight hours for satin micro-bubble depth.'],
    ['QB-329', 'Ash Crackle Censer', 'Ge-Type Crackle', 1275, 68, 23, 22, 'Ferrous Clay', 'High-alumina ash glaze tuned for golden-thread craze lines brushed with roasted tea.']
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let sel = $state(0), temp = $state(1295), clk = $state(1.1);
  let bat = $state.raw({ co: 3.4, hrs: 34, ch: 'IV' });
  const vs = $derived(ED[sel]), hn = $derived((temp - 1240) / 80);

  const iso = $derived.by(() => {
    const up: string[] = [], lo: string[] = [];
    for (let i = 0; i <= 18; i++) {
      const u = i / 18, x = 36 + u * 588, y1 = 222 - Math.sin(u * Math.PI) * (90 + hn * 40) + Math.sin(u * 8 - clk * 1.45) * (18 + hn * 10);
      up.push(`${i === 0 ? 'M' : 'L'}${x.toFixed(0)},${y1.toFixed(0)}`);
      lo.unshift(`L${x.toFixed(0)},${(y1 + 42 + Math.cos(u * 5 + clk) * 10).toFixed(0)}`);
    }
    return { ln: up.join(' '), bd: `${up.join(' ')} ${lo.join(' ')} Z` };
  });
  const flueY = $derived(90 + Math.sin(clk * 1.2) * 42);
  const draftX = $derived(56 + ((clk * 86) % 480));

  function pick(i: number): void { sel = i; temp = ED[i][3]; bat = { co: +(2.8 + i * 0.7).toFixed(1), hrs: 32 + i * 4, ch: ['IV', 'II', 'V'][i] }; }

  const kilnAttach: Attachment<HTMLElement> = () => {
    if (reduced.current) { clk = 1.1; return; }
    let alive = true, raf = 0, last = performance.now();
    const step = (now: number): void => { if (!alive) return; clk += Math.min(0.05, (now - last) / 1000) * 1.42; last = now; raf = requestAnimationFrame(step); };
    raf = requestAnimationFrame(step);
    return () => { alive = false; cancelAnimationFrame(raf); };
  };
</script>

{#snippet bar(lbl: string, val: number, u: string)}<div class="mr"><div class="rw"><span class="mn">{lbl}</span><strong class="mn">{val}{u}</strong></div><div class="tk"><div class="fl" style={`width:${val}%`}></div></div></div>{/snippet}

<div class="ct" {@attach kilnAttach}>
  <header class="bn">
    <div class="hd"><span class="mn ac">QINGBAI KILN · JINGDEZHEN</span><h1>Celadon Porcelain Monograph</h1><p class="in">Wood-ash celadon vessels cast in Gaoling porcelain stone and reduced in dragon chambers.</p></div>
    <nav class="tb" aria-label="Editions">{#each ED as ed, i (ed[0])}<button type="button" class={['bt', sel === i && 'on']} onclick={() => pick(i)}><span class="mn">{ed[0]}</span><strong>{ed[1]}</strong></button>{/each}</nav>
  </header>
  <main class="gr">
    <section class="kc" aria-label="Kiln draft">
      <div class="rw"><span class="mn">CH {bat.ch} · CO {bat.co}%</span><span class="mn ac">{temp}°C</span></div>
      <svg viewBox="0 0 660 292" class="sv" role="img" aria-label={vs[1]}>
        <rect width="660" height="292" fill="var(--sh)" /><rect x="36" y="26" width="588" height="240" fill="none" stroke="var(--ln)" />
        <rect x={draftX.toFixed(1)} y="26" width="90" height="240" class="db" />
        <path d={iso.bd} class="gz" /><path d={iso.ln} fill="none" stroke="var(--ink)" stroke-width="3" />
        <rect x="536" y={(flueY - 14).toFixed(1)} width="52" height="28" fill="var(--emb)" stroke="var(--ink)" />
      </svg>
      <label class="rg"><span class="mn">SOAK · {temp}°C</span><input type="range" min="1240" max="1320" step="5" bind:value={temp} /></label>
    </section>
    <aside class="ds">
      <span class="mn ac">{vs[0]} · {vs[2]}</span><h2>{vs[1]}</h2><p class="in">{vs[8]}</p>
      <div class="mb">{@render bar('SILICA', vs[4], '%')}{@render bar('ASH', vs[6], '%')}{@render bar('IRON', vs[5], '‰')}</div>
      <footer class="ft"><div><span class="mn">CLAY</span><strong>{vs[7]}</strong></div><div><span class="mn">CYCLE</span><strong>{bat.hrs}H</strong></div></footer>
    </aside>
  </main>
</div>

<style>
  :global(:root){--bg:oklch(.966 .013 166);--sf:oklch(.935 .017 164);--sh:oklch(.986 .008 166);--ink:oklch(.17 .02 172);--mut:oklch(.33 .024 170);--acc:oklch(.39 .088 168);--emb:oklch(.49 .135 36);--ln:oklch(.79 .022 164)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .ct{max-width:80rem;margin:0 auto;padding:1.3rem;box-sizing:border-box;display:grid;gap:.8rem}
  .bn{display:grid;grid-template-columns:1.2fr 1fr;gap:.8rem;align-items:end;padding-bottom:.65rem;border-bottom:2px solid var(--ink)}
  .hd,.kc,.ds,.mb,.mr,.rg,.ft div{display:grid;gap:.26rem;min-width:0}
  .mn,.ft strong{font-family:'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}.mn{font-size:.69rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--mut)}.ac{color:var(--acc)}
  h1,h2,.in{margin:0}h1,h2,.bt strong{font-family:'Fraunces Variable',serif;font-weight:600}h1{font-size:clamp(2.5rem,4.2vw,3.45rem);line-height:.98}h2{font-size:1.58rem;line-height:1.1}.in{font-size:.96rem;line-height:1.5}
  .tb{display:grid;grid-template-columns:repeat(3,1fr);gap:.34rem}
  .bt,.kc,.ds{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .bt{text-align:left;padding:.5rem .56rem;display:grid;gap:.1rem;background:var(--sh);color:var(--ink);cursor:pointer}.bt strong{font-size:.86rem}
  .bt.on{background:var(--ink);border-color:var(--ink);color:var(--sh)}.bt.on .mn{color:oklch(.85 .022 166)}
  .gr{display:grid;grid-template-columns:1.32fr .88fr;gap:.8rem}.kc,.ds{padding:.75rem;gap:.54rem;align-content:start}
  .rw{display:flex;justify-content:space-between;align-items:center;gap:.4rem;flex-wrap:wrap}
  .sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}.db{fill:oklch(.74 .068 168/.42)}.gz{fill:oklch(.56 .095 168/.46)}
  input{width:100%;accent-color:var(--acc)}
  .mb{gap:.38rem;padding-top:.32rem;border-top:1px solid var(--ln)}.tk{height:7px;background:var(--sh);border:1px solid var(--ln)}.fl{height:100%;background:var(--acc)}
  .ft{display:grid;grid-template-columns:1fr 1fr;gap:.4rem;padding-top:.42rem;border-top:1px solid var(--ln)}.ft strong{font-size:.81rem}
  button:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.bn,.gr,.tb{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>"""
    return _make_row("v9_imp_t1_02_jingdezhen_celadon_catalog", prompt, think, code)


# =============================================================================
# 03. Legatoria Oltrarno · Florence — Marbled Paper Bindery Folio (GSAP, Light)
# =============================================================================
def build_03_florence_marbled_bindery() -> dict[str, Any]:
    prompt = (
        "Design a Florentine hand-marbled paper and bookbinding monograph for Legatoria Oltrarno "
        "in Florence using Svelte 5.60 + Native Modern CSS. Warm cotton-rag paper palette, tall "
        "editorial serif masthead, 3 historic comb-pattern folios with interactive binding switcher and sheet dimensions."
    )
    think = (
        "Legatoria Oltrarno (Florence) is a marbling monograph; subtle comb-rake glide, drifting pigment veins, "
        "and a turning bindery seal give the craft life even without motion words in the prompt. Mount GSAP in "
        "`{@attach binderyAttach}` with `gsap.context(...)` + `MediaQuery('(prefers-reduced-motion: reduce)')` for "
        "settled `opacity: 1`, tearing down with `ctx.revert()`, `gsap.globalTimeline.clear()`, `gsap.ticker.sleep()`. "
        "Cotton-rag/carmine `oklch(...)` (`<=2px`), Instrument Serif, Rethink Sans, JetBrains Mono."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const FL = [
    ['OLT-I', 'Pettine Nonpareil', 'Quarter Vellum', '500×700 mm', 'Madder & Umber', 12, 'Brass-tooth rake drawn across carrageenan size to pull scalloped feathering onto Fabriano rag.'],
    ['OLT-II', 'Pavone Peacock', 'Limp Paper', '480×660 mm', 'Prussian & Ochre', 16, 'Double-comb plumes opened with ox-gall drops and burnished flat with agate stone.'],
    ['OLT-III', 'Conchiglia Shell', 'Linen Tape', '520×720 mm', 'Venetian & Soot', 10, 'Concentric spiral veins combed from one pigment drop, sewn over linen tapes.']
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let act = $state(0), pr = $state.raw({ gsm: 130, c: 19.5, h: 18 });
  const fol = $derived(FL[act]);
  let moveG: ((v: number) => gsap.core.Tween) | null = null;

  function pick(i: number): void { act = i; pr = { gsm: 130 + i * 20, c: +(19.5 + i * 0.4).toFixed(1), h: 18 + i * 6 }; }

  const binderyAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.ticker.wake();
    const ctx = gsap.context(() => {
      gsap.to('.rk', { x: 255, duration: 3.4, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.va', { x: 58, duration: 3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.sl', { rotation: 360, transformOrigin: '566px 76px', duration: 12, repeat: -1, ease: 'none' });
      const bg = root.querySelector('.bg-r');
      if (bg) moveG = gsap.quickTo(bg, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { moveG = null; ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet tab(it: (typeof FL)[number], i: number)}<button type="button" class={['sb', act === i && 'on']} onclick={() => pick(i)}><span class="mn">{it[0]} · {it[5]} SIG</span><strong>{it[1]}</strong><span class="su">{it[2]}</span></button>{/snippet}

<svelte:window onpointermove={(e) => moveG?.((e.clientX / (window.innerWidth || 1) - 0.5) * 180)} />

<div class="bd" {@attach binderyAttach}>
  <aside class="rl">
    <div class="br"><span class="mn ac">LEGATORIA OLTRARNO</span><p class="rn">Florence · Marbled Paper &amp; Bindings</p></div>
    <div class="st" role="group" aria-label="Folios">{#each FL as it, i (it[0])}{@render tab(it, i)}{/each}</div>
    <dl class="bm"><div><dt>Stock</dt><dd>{pr.gsm}g</dd></div><div><dt>Bath</dt><dd>{pr.c}°C · {pr.h}h</dd></div></dl>
  </aside>
  <main class="sp">
    <header class="fh"><span class="mn ac">{fol[0]} · {fol[3]}</span><h1>Florentine Paper &amp; Bindery Folio</h1><p class="rn">{fol[6]}</p></header>
    <section class="vf" aria-label="Marbling tray">
      <svg viewBox="0 0 680 300" class="sv" role="img" aria-label={fol[1]}>
        <rect width="680" height="300" fill="var(--sh)" /><rect x="28" y="18" width="624" height="264" fill="none" stroke="var(--ln)" />
        <g class="va"><path d="M-20,92Q90,44 200,92T420,92T640,92T740,92V146H-20Z" class="pc" /><path d="M-20,194Q110,152 230,194T470,194T720,194V246H-20Z" class="po" /></g>
        <g class="rk"><rect x="110" y="24" width="20" height="252" fill="var(--ink)" stroke="var(--gd)" /><path d="M130,64H156M130,124H156M130,184H156M130,244H156" stroke="var(--acc)" stroke-width="2.4" /></g>
        <g class="sl"><circle cx="566" cy="76" r="34" fill="none" stroke="var(--acc)" stroke-width="2" stroke-dasharray="6 4" /><path d="M566,38V114M528,76H604" stroke="var(--ink)" /></g>
        <g class="bg-r"><line x1="340" y1="14" x2="340" y2="286" stroke="var(--acc)" stroke-width="1.8" stroke-dasharray="5 4" /></g>
      </svg>
    </section>
    <footer class="sm"><div><span class="mn">PIGMENT</span><strong>{fol[4]}</strong></div><div><span class="mn">SEWING</span><strong>{fol[2]}</strong></div><div><span class="mn">TRIM</span><strong>{fol[3]}</strong></div></footer>
  </main>
</div>

<style>
  :global(:root){--bg:oklch(.968 .012 82);--sf:oklch(.938 .016 78);--sh:oklch(.988 .007 82);--ink:oklch(.17 .026 42);--mut:oklch(.34 .028 42);--acc:oklch(.43 .155 24);--gd:oklch(.56 .11 76);--ln:oklch(.79 .02 76)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .bd{max-width:80rem;margin:0 auto;min-height:100svh;display:grid;grid-template-columns:17rem minmax(0,1fr)}
  .rl{background:var(--sf);border-right:1px solid var(--ln);padding:.95rem .8rem;display:flex;flex-direction:column;gap:.7rem;box-sizing:border-box}
  .br,.fh,.st,.sm div{display:grid;gap:.24rem}.br{padding-bottom:.55rem;border-bottom:1px solid var(--ln)}
  h1,.rn,dd{margin:0}.rn{font-size:.95rem;line-height:1.5}
  .mn,dt,dd{font-family:'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}.mn,dt{font-size:.69rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}.ac{color:var(--acc)}
  h1,.sb strong{font-family:'Instrument Serif',serif;font-weight:400}h1{font-size:clamp(2.85rem,4.7vw,3.9rem);line-height:.94}
  .sb{text-align:left;padding:.55rem .64rem;border:1px solid var(--ln);border-radius:2px;background:var(--sh);color:var(--ink);display:grid;gap:.1rem;cursor:pointer}.sb strong{font-size:1.25rem;line-height:1.05}.su{font-size:.79rem;color:var(--mut)}
  .sb.on{background:var(--ink);border-color:var(--ink);color:var(--sh)}.sb.on .mn,.sb.on .su{color:oklch(.86 .015 80)}
  .bm{margin:auto 0 0;padding-top:.6rem;border-top:1px solid var(--ln);display:grid;gap:.3rem}.bm div{display:flex;justify-content:space-between}dd{font-size:.81rem;font-weight:700}
  .sp{padding:1.25rem;display:grid;gap:.72rem;align-content:start;min-width:0}
  .vf{border:1px solid var(--ln);border-radius:2px;background:var(--sf);padding:.48rem}.sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}.pc{fill:oklch(.55 .14 24/.5)}.po{fill:oklch(.68 .115 74/.52)}
  .sm{display:grid;grid-template-columns:repeat(3,1fr);gap:.45rem;padding-top:.4rem;border-top:1px solid var(--ln)}.sm strong{font-size:.83rem}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.bd,.sm{grid-template-columns:1fr}.rl{border-right:0;border-bottom:1px solid var(--ln)}}
  @media(prefers-reduced-motion:reduce){.rk,.va,.sl,.bg-r{transform:none!important;animation:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_imp_t1_03_florence_marbled_bindery", prompt, think, code)


# =============================================================================
# 04. Maison Lévêque Parfumeur · Grasse — Botanical Essence Monograph (RAF, Light)
# =============================================================================
def build_04_grasse_perfumer_monograph() -> dict[str, Any]:
    prompt = (
        "Build a botanical essence monograph and harvest catalog for Maison Lévêque Parfumeur in Grasse "
        "using Svelte 5.60 + Native Modern CSS. Sun-warmed parchment surfaces, editorial serif masthead, "
        "3 harvest absolutes with interactive note pyramid, copper-still extraction specs, and maceration controls."
    )
    think = (
        "Maison Lévêque (Grasse) is a botanical essence monograph; subtle alembic vapor waves and Florentine "
        "meniscus motion bring extraction alive even without motion terms in the prompt. Drive `$state` in "
        "`{@attach stillAttach}` via `requestAnimationFrame` + `MediaQuery('(prefers-reduced-motion: reduce)')` "
        "for settled `opacity: 1` and clean teardown. Parchment/plum `oklch(...)` (`<=2px`), Newsreader, Plus Jakarta Sans, JetBrains Mono."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const HV = [
    ['GR-04', 'Centifolia Dawn', 'Rosa centifolia · May', 'Cold Wash', '380 kg/kg', 'Green calyx, bergamot', 'Honeyed rose, geranium', 'Beeswax, pale cedar', 'Hand-gathered before eight on terraced slopes above Plascassier to keep honey esters intact.'],
    ['GR-09', 'Jasmin Enfleurage', 'Jasminum · Sept', '36-Chassis', '720 kg/kg', 'Bitter neroli, white tea', 'Nocturnal jasmine, ylang', 'Benzoin, orris butter', 'Laid fresh across glass châssis coated in botanical wax for thirty-six twilight renewals.'],
    ['GR-11', 'Iris Pallida', 'Iris pallida · 3-Yr', 'Steam Still', '500 kg/kg', 'Violet leaf, limestone', '15% irones orris butter', 'Ambrette, vetiver root', 'Aged three winters on chestnut racks prior to slow distillation in copper alembics.']
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), days = $state(28), ph = $state(0.9);
  let fl = $state.raw({ c: 84, bar: 1.04, prf: 92 });
  const lot = $derived(HV[idx]);

  const vw = $derived.by(() => {
    let d = '';
    for (let i = 0; i <= 20; i++) {
      const u = i / 20, x = 188 + u * 356, y = 132 + Math.sin(u * 10 - ph * 1.9) * (18 + (days / 60) * 18);
      d += `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)} `;
    }
    return d;
  });
  const menY = $derived(144 + Math.sin(ph * 1.35) * 32);
  const potY = $derived(126 + Math.cos(ph * 1.1) * 26);

  function pick(i: number): void { idx = i; fl = { c: i === 0 ? 84 : i === 1 ? 62 : 98, bar: +(1.02 + i * 0.06).toFixed(2), prf: 90 + i * 3 }; }

  const stillAttach: Attachment<HTMLElement> = () => {
    if (reduced.current) { ph = 0.9; return; }
    let alive = true, raf = 0, prev = performance.now();
    const step = (now: number): void => {
      if (!alive) return;
      ph += Math.min(0.05, (now - prev) / 1000) * 1.5;
      prev = now;
      raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => { alive = false; cancelAnimationFrame(raf); };
  };
</script>

{#snippet tier(rk: string, tx: string)}<article class="tr"><span class="mn ac">{rk}</span><p class="st">{tx}</p></article>{/snippet}

<main class="mg" {@attach stillAttach}>
  <header class="ms">
    <span class="mn ac">MAISON LÉVÊQUE · GRASSE</span>
    <h1>Botanical Essence Monograph</h1>
    <p class="st mx">{lot[8]}</p>
    <div class="lr" role="group" aria-label="Harvest absolutes">{#each HV as h, i (h[0])}<button type="button" class={['ch', idx === i && 'on']} aria-pressed={idx === i} onclick={() => pick(i)}><span class="mn">{h[0]}</span> · {h[1]}</button>{/each}</div>
  </header>
  <section class="ss" aria-label="Copper alembic">
    <div class="rw"><span class="mn">{lot[2]} · {lot[3]}</span><span class="mn ac">{fl.c}°C · {fl.bar} BAR</span></div>
    <svg viewBox="0 0 780 256" class="sv" role="img" aria-label={lot[1]}>
      <rect width="780" height="256" fill="var(--sh)" />
      <rect x="34" y="34" width="132" height="186" fill="var(--sf)" stroke="var(--ink)" /><rect x="44" y={potY.toFixed(1)} width="112" height={(220 - potY).toFixed(1)} class="ml" />
      <path d="M100,34C100,10 188,10 188,44" fill="none" stroke="var(--cop)" stroke-width="4" /><rect x="188" y="44" width="356" height="172" fill="var(--bg)" stroke="var(--ln)" />
      <path d={`${vw} L544,216 L188,216 Z`} class="vw" /><path d={vw} fill="none" stroke="var(--acc)" stroke-width="3" />
      <rect x="574" y="34" width="172" height="186" fill="var(--sf)" stroke="var(--ink)" /><rect x="584" y={menY.toFixed(1)} width="152" height={(220 - menY).toFixed(1)} class="ep" />
      <line x1="574" y1={menY.toFixed(1)} x2="746" y2={menY.toFixed(1)} stroke="var(--cop)" stroke-width="2.4" />
    </svg>
    <div class="sf">
      <label class="rg"><span class="mn">MACERATION · {days} DAYS</span><input type="range" min="14" max="60" step="2" bind:value={days} /></label>
      <div class="yb"><span class="mn">YIELD</span><strong>{lot[4]}</strong></div>
      <div class="yb"><span class="mn">PROOF</span><strong>{fl.prf}%</strong></div>
    </div>
  </section>
  <section class="py" aria-label="Note pyramid">{@render tier('01 · TOP', lot[5])}{@render tier('02 · HEART', lot[6])}{@render tier('03 · BASE', lot[7])}</section>
</main>

<style>
  :global(:root){--bg:oklch(.966 .015 88);--sf:oklch(.935 .019 84);--sh:oklch(.986 .009 88);--ink:oklch(.175 .032 312);--mut:oklch(.33 .036 314);--acc:oklch(.39 .118 322);--cop:oklch(.53 .125 56);--ln:oklch(.79 .022 82)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .mg{max-width:78rem;margin:0 auto;padding:1.3rem;box-sizing:border-box;display:grid;gap:.8rem}
  .ms{display:grid;gap:.28rem;text-align:center;justify-items:center;padding-bottom:.65rem;border-bottom:2px solid var(--ink)}
  .mn,.yb strong{font-family:'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}.mn{font-size:.69rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--mut)}.ac{color:var(--acc)}
  h1,.st{margin:0}h1{font:500 clamp(2.6rem,4.4vw,3.6rem)/.98 'Newsreader Variable',serif}.st{font-size:.95rem;line-height:1.5}.mx{max-width:56ch}
  .lr{display:flex;flex-wrap:wrap;gap:.36rem;justify-content:center;margin-top:.18rem}
  .ch,.ss,.tr,.yb{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .ch{padding:.42rem .7rem;background:var(--sh);color:var(--ink);font:600 .82rem/1.2 inherit;cursor:pointer}
  .ch.on{background:var(--ink);border-color:var(--ink);color:var(--sh)}.ch.on .mn{color:oklch(.86 .02 88)}
  .ss{padding:.72rem;display:grid;gap:.48rem}.rw{display:flex;justify-content:space-between;flex-wrap:wrap;gap:.4rem}
  .sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}.ml{fill:oklch(.62 .115 56/.6)}.vw{fill:oklch(.56 .11 322/.42)}.ep{fill:oklch(.46 .11 322/.48)}
  .sf{display:grid;grid-template-columns:1.4fr 1fr .7fr;gap:.55rem;align-items:end}.rg,.yb,.tr{display:grid;gap:.16rem}
  input{width:100%;accent-color:var(--acc)}.yb,.tr{padding:.45rem .58rem;background:var(--sh)}.yb strong{font-size:.81rem}
  .py{display:grid;grid-template-columns:repeat(3,1fr);gap:.48rem}.tr{padding:.68rem}
  button:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:820px){.sf,.py{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>"""
    return _make_row("v9_imp_t1_04_grasse_perfumer_monograph", prompt, think, code)


# =============================================================================
# 05. Klingenwerk Wupper · Solingen — Hand-Forged Cutlery Folio (GSAP, Dark)
# =============================================================================
def build_05_solingen_cutlery_folio() -> dict[str, Any]:
    prompt = (
        "Build a hand-forged carbon-steel cutlery folio for Klingenwerk Wupper in Solingen using "
        "Svelte 5.60 + Native Modern CSS. Deep forge-charcoal ground with luminous steel-chalk typography, "
        "3 blade geometries with interactive profile selector and comparative metallurgical specifications table."
    )
    think = (
        "Klingenwerk Wupper (Solingen) is a cutlery folio; a steadily turning sandstone wheel, gliding bevel "
        "band, and pointer-tracked pin give the workshop living presence even without motion terms in the brief. "
        "Mount GSAP in `{@attach forgeAttach}` via `gsap.context(...)` + `MediaQuery('(prefers-reduced-motion: reduce)')` "
        "for settled `opacity: 1`, tearing down with `ctx.revert()`, `gsap.globalTimeline.clear()`, `gsap.ticker.sleep()`. "
        "Charcoal/brass `oklch(...)` (`<=2px`), Syne, Rethink Sans, JetBrains Mono, `tabular-nums` table."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const BL = [
    ['KW-210', 'Kochmesser 210', '1.2519 Tungsten', '62.5 HRC', 14, '3.2→0.7', 174, 'Full distal taper hand-ground on water-cooled Bentheim sandstone for effortless cuts.'],
    ['KW-165', 'Gemüsemesser 165', 'C100 Carbon', '61.5 HRC', 12, '2.4→0.5', 132, 'Tall flat-bellied profile thinned behind the edge with bog-oak octagonal handle.'],
    ['KW-240', 'Tranchiermesser 240', '1.2442 Forged', '63.0 HRC', 15, '2.8→0.9', 158, 'Narrow slicing blade oil-quenched and double-tempered for sustained edge stability.']
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let sel = $state(0), ht = $state.raw({ q: 810, t: 185, g: 4000 });
  const bl = $derived(BL[sel]);
  let movePin: ((v: number) => gsap.core.Tween) | null = null;

  function pick(i: number): void { sel = i; ht = { q: i === 0 ? 810 : i === 1 ? 795 : 820, t: 180 + i * 10, g: i === 1 ? 6000 : 4000 }; }

  const forgeAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.ticker.wake();
    const ctx = gsap.context(() => {
      gsap.to('.gw', { rotation: 360, transformOrigin: '148px 130px', duration: 5, repeat: -1, ease: 'none' });
      gsap.to('.bs', { x: 255, duration: 3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      const bp = root.querySelector('.bp');
      if (bp) movePin = gsap.quickTo(bp, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { movePin = null; ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet bBtn(b: (typeof BL)[number], i: number)}
  <button type="button" class={['bb', sel === i && 'on']} aria-pressed={sel === i} onclick={() => pick(i)}><span class="mn">{b[0]}</span><strong>{b[1]}</strong></button>
{/snippet}

<svelte:window onpointermove={(e) => movePin?.((e.clientX / (window.innerWidth || 1) - 0.5) * 190)} />

<main class="fg" {@attach forgeAttach}>
  <header class="ms">
    <div class="hd"><span class="mn ac">KLINGENWERK WUPPER · SOLINGEN</span><h1>Hand-Forged Cutlery Folio</h1><p class="ld">{bl[7]}</p></div>
    <div class="pk" role="group" aria-label="Blade profiles">{#each BL as b, i (b[0])}{@render bBtn(b, i)}{/each}</div>
  </header>
  <section class="ch" aria-label="Blade geometry">
    <div class="rw"><span class="mn">{bl[0]} · {bl[4]}° · QUENCH {ht.q}°C</span><span class="mn ac">TEMPER {ht.t}°C · {ht.g} GRIT</span></div>
    <svg viewBox="0 0 740 252" class="sv" role="img" aria-label={bl[1]}>
      <rect width="740" height="252" fill="var(--dp)" />
      <g class="gw"><circle cx="148" cy="130" r="82" fill="var(--sf)" stroke="var(--acc)" stroke-width="2" /><circle cx="148" cy="130" r="22" fill="var(--acc)" /><path d="M148,48V212M66,130H230M90,72L206,188M206,72L90,188" stroke="var(--mut)" stroke-width="1.6" /></g>
      <path d="M292,150H560Q656,150 686,94L560,88H292Z" fill="var(--ln)" stroke="var(--ink)" stroke-width="2" /><rect x="292" y="130" width="340" height="18" class="be" />
      <rect x="308" y="54" width="80" height="148" class="bs" />
      <g class="bp"><line x1="468" y1="20" x2="468" y2="232" stroke="var(--emb)" stroke-width="2" stroke-dasharray="6 4" /></g>
    </svg>
  </section>
  <section class="tx" aria-label="Metallurgical table">
    <div class="tw"><table>
      <thead><tr><th scope="col">Ref</th><th scope="col">Profile</th><th scope="col">Alloy</th><th scope="col">HRC</th><th scope="col" class="nm">Bevel</th><th scope="col" class="nm">Spine</th><th scope="col" class="nm">Mass</th></tr></thead>
      <tbody>{#each BL as r, i (r[0])}<tr class={[sel === i && 'hi']}><td class="mn">{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td class="mn">{r[3]}</td><td class="mn nm">{r[4]}°</td><td class="mn nm">{r[5]}</td><td class="mn nm">{r[6]}g</td></tr>{/each}</tbody>
    </table></div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.135 .012 248);--sf:oklch(.178 .014 246);--dp:oklch(.115 .012 248);--ink:oklch(.958 .008 88);--mut:oklch(.84 .014 86);--acc:oklch(.8 .135 78);--emb:oklch(.66 .175 28);--ln:oklch(.32 .018 248)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .fg{max-width:78rem;margin:0 auto;padding:1.3rem;box-sizing:border-box;display:grid;gap:.75rem}
  .ms{display:grid;grid-template-columns:1.3fr 1fr;gap:.75rem;align-items:end;padding-bottom:.6rem;border-bottom:2px solid var(--acc)}
  .hd,.ch{display:grid;gap:.24rem}.mn,th{font:600 .69rem/1.2 'JetBrains Mono Variable',monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--mut)}.ac{color:var(--acc)}
  h1,.ld{margin:0}h1,.bb strong{font-family:'Syne Variable',sans-serif;font-weight:700}h1{font-size:clamp(2.35rem,4vw,3.25rem);line-height:.98}.ld{font-size:.95rem;line-height:1.5}
  .pk{display:grid;grid-template-columns:repeat(3,1fr);gap:.34rem}
  .bb,.ch,.tx{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .bb{text-align:left;padding:.48rem .54rem;display:grid;gap:.1rem;background:var(--dp);color:var(--ink);cursor:pointer}.bb strong{font-size:.84rem}
  .bb.on{background:var(--acc);border-color:var(--acc);color:var(--dp)}.bb.on .mn{color:var(--dp)}
  .ch{padding:.68rem;gap:.4rem}.rw{display:flex;justify-content:space-between;flex-wrap:wrap;gap:.4rem}
  .sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}.be{fill:oklch(.82 .025 84/.4)}.bs{fill:oklch(.8 .135 78/.42)}
  .tx{min-width:0;padding:.48rem .62rem}.tw{overflow-x:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.36rem .42rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.83rem;white-space:nowrap}th{background:var(--dp)}tr.hi td{background:oklch(.23 .024 246);font-weight:600}.nm{text-align:right}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.ms,.pk{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.gw,.bs,.bp{transform:none!important;animation:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_imp_t1_05_solingen_cutlery_folio", prompt, think, code)


# =============================================================================
# 06. Kantmuseum Minnewater · Bruges — Bobbin-Lace Lookbook (RAF, Light)
# =============================================================================
def build_06_bruges_lace_lookbook() -> dict[str, Any]:
    prompt = (
        "Craft a gallery exhibition lookbook for Kantmuseum Minnewater in Bruges using "
        "Svelte 5.60 + Native Modern CSS. Ecru museum chalk palette, sculptural serif typography, "
        "3 historic Flemish bobbin-lace patterns with interactive plate inspection and archival curatorial notes."
    )
    think = (
        "Kantmuseum Minnewater (Bruges) is a bobbin-lace lookbook; subtly interweaving braid paths and orbiting "
        "pins clarify thread geometry even without motion terms in the prompt. Drive `$state` in `{@attach pillowAttach}` "
        "via `requestAnimationFrame` + `MediaQuery('(prefers-reduced-motion: reduce)')` for settled `opacity: 1` and clean "
        "teardown. Ecru chalk/cobalt `oklch(...)` (`<=2px`), Cormorant Garamond, Archivo, JetBrains Mono."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const LC = [
    ['KM-1742', '18th C.', 'Binche Snowflake', 168, '240/2 Flax', 3, 2, 'Continuous straight-lace worked without cordonnet outline for gossamer cinq-trous ground meshes.', 'Mounted on unbuffered rag board at 48% RH under filtered 50-lux lighting.'],
    ['KM-1819', 'Early 19th', 'Bruges Bloemwerk', 84, '180/2 Flax', 4, 3, 'Meandering floral cloth-stitch ribbons joined with plaited tallies and picoted brides.', 'Wet-cleaned in deionized bath (2024); archival stitches along lower border.'],
    ['KM-1864', 'Late 19th', 'Duchesse Guipure', 120, '200/2 Flax', 5, 2, 'Raised relief medallions linked by braided bars with open architectural space between petals.', 'Stored horizontally inside acid-free Tyvek folio between gallery rotations.']
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), ten = $state(1.0), ph = $state(0.7);
  let mt = $state.raw({ pins: 312, w: 14.5, pr: 84 });
  const sp = $derived(LC[idx]);

  const br = $derived.by(() => {
    let a = '', b = '';
    for (let i = 0; i <= 40; i++) {
      const u = (i / 40) * Math.PI * 2, c = i === 0 ? 'M' : 'L';
      a += `${c}${(270 + Math.sin(u * sp[5] + ph) * 174 * ten).toFixed(1)},${(180 + Math.cos(u * sp[6] - ph * 0.7) * 120).toFixed(1)} `;
      b += `${c}${(270 + Math.cos(u * sp[6] + ph * 0.85) * 156 * ten).toFixed(1)},${(180 + Math.sin(u * sp[5] + ph * 0.55) * 106).toFixed(1)} `;
    }
    return { a: `${a}Z`, b: `${b}Z` };
  });
  const pins = $derived(Array.from({ length: 8 }, (_, k) => {
    const g = (k / 8) * Math.PI * 2 + ph * 0.65;
    return { k, cx: 270 + Math.cos(g) * 184, cy: 180 + Math.sin(g) * 130 };
  }));

  function pick(i: number): void { idx = i; mt = { pins: LC[i][3] * 2 - 24, w: +(11.5 + i * 3.2).toFixed(1), pr: LC[i][3] / 2 }; }

  const pillowAttach: Attachment<HTMLElement> = () => {
    if (reduced.current) { ph = 0.7; return; }
    let alive = true, raf = 0, prev = performance.now();
    const loop = (now: number): void => {
      if (!alive) return;
      ph += Math.min(0.05, (now - prev) / 1000) * 1.25;
      prev = now;
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  };
</script>

{#snippet entry(it: (typeof LC)[number], i: number)}
  <button type="button" class={['en', idx === i && 'on']} aria-pressed={idx === i} onclick={() => pick(i)}>
    <span class="mn">{it[0]} · {it[1]}</span><strong>{it[2]}</strong><span class="mt">{it[3]} bobbins · {it[4]}</span>
  </button>
{/snippet}

<div class="gl" {@attach pillowAttach}>
  <header class="pl">
    <div><span class="mn ac">KANTMUSEUM MINNEWATER · BRUGES</span><h1>Flemish Bobbin-Lace Archive</h1></div>
    <p class="pc">Curatorial plates examining thread geometry, pin-pricking cadence, and flax tension from Bruges guilds.</p>
  </header>
  <div class="du">
    <section class="pb" aria-label="Bobbin diagram">
      <div class="rw"><span class="mn">PRICKING · {sp[0]}</span><span class="mn ac">{mt.pr} PAIRS · {mt.pins} PINS</span></div>
      <svg viewBox="0 0 540 360" class="sv" role="img" aria-label={sp[2]}>
        <rect width="540" height="360" fill="var(--sh)" /><rect x="24" y="20" width="492" height="320" fill="none" stroke="var(--ln)" />
        <path d={br.b} class="mw" /><path d={br.a} fill="none" stroke="var(--acc)" stroke-width="2.8" />
        {#each pins as p (p.k)}<line x1="270" y1="180" x2={p.cx.toFixed(1)} y2={p.cy.toFixed(1)} stroke="var(--ln)" stroke-dasharray="4 4" /><rect x={(p.cx - 8).toFixed(1)} y={(p.cy - 8).toFixed(1)} width="16" height="16" fill="var(--ink)" stroke="var(--acc)" />{/each}
      </svg>
      <label class="rg"><span class="mn">TENSION · {Math.round(ten * 100)}%</span><input type="range" min="0.72" max="1.08" step="0.02" bind:value={ten} /></label>
    </section>
    <aside class="cu">
      <div class="es" role="group" aria-label="Lace plates">{#each LC as it, i (it[0])}{@render entry(it, i)}{/each}</div>
      <article class="nc">
        <span class="mn ac">PLATE · {mt.w} CM</span><h2>{sp[2]}</h2><p class="pc">{sp[7]}</p>
        <details open><summary class="mn">CONSERVATION</summary><p class="pc">{sp[8]}</p></details>
      </article>
    </aside>
  </div>
</div>

<style>
  :global(:root){--bg:oklch(.968 .009 80);--sf:oklch(.938 .012 78);--sh:oklch(.988 .005 80);--ink:oklch(.165 .025 252);--mut:oklch(.34 .028 250);--acc:oklch(.38 .115 258);--tp:oklch(.46 .045 68);--ln:oklch(.79 .016 78)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Archivo Variable',sans-serif}
  .gl{max-width:80rem;margin:0 auto;padding:1.3rem;box-sizing:border-box;display:grid;gap:.8rem}
  .pl{display:grid;grid-template-columns:1.2fr .9fr;gap:.8rem;align-items:end;padding-bottom:.65rem;border-bottom:2px solid var(--ink)}
  .mn{font:600 .69rem/1.2 'JetBrains Mono Variable',monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--mut);font-variant-numeric:tabular-nums}.ac{color:var(--acc)}
  h1,h2,.pc{margin:0}h1,h2,.en strong{font-family:'Cormorant Garamond',serif;font-weight:600}h1{margin-top:.1rem;font-size:clamp(2.7rem,4.4vw,3.75rem);line-height:.95}h2{font-size:1.52rem;line-height:1.08}.pc{font-size:.94rem;line-height:1.5}
  .du{display:grid;grid-template-columns:1.15fr .95fr;gap:.8rem;align-items:start}
  .pb,.en,.nc{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .pb,.cu,.es,.rg,.nc{display:grid;gap:.44rem;min-width:0}.pb,.nc{padding:.72rem}.rw{display:flex;justify-content:space-between;gap:.4rem;flex-wrap:wrap}
  .sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}.mw{fill:oklch(.66 .08 258/.36);stroke:var(--tp);stroke-width:1.6}
  input{width:100%;accent-color:var(--acc)}
  .es{gap:.36rem}.en{text-align:left;padding:.58rem .68rem;background:var(--sh);color:var(--ink);display:grid;gap:.1rem;cursor:pointer}.en strong{font-size:1.22rem;line-height:1.08}.mt{font-size:.8rem;color:var(--mut)}
  .en.on{background:var(--ink);border-color:var(--ink);color:var(--sh)}.en.on .mn,.en.on .mt{color:oklch(.86 .015 80)}
  .nc{background:var(--sh)}details{padding-top:.34rem;border-top:1px solid var(--ln)}summary{cursor:pointer;margin-bottom:.2rem;color:var(--acc)}
  button:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.pl,.du{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>"""
    return _make_row("v9_imp_t1_06_bruges_lace_lookbook", prompt, think, code)


# =============================================================================
# 07. Yoshino Hinoki Joinery Studio · Nara — Cypress Joinery Monograph (GSAP, Light)
# =============================================================================
def build_07_nara_cypress_joinery() -> dict[str, Any]:
    prompt = (
        "Design a cypress timber joinery monograph for Yoshino Hinoki Joinery Studio in Nara using "
        "Svelte 5.60 + Native Modern CSS. Warm hinoki cedar-paper surfaces, tall serif headlines, "
        "3 interlocking structural joints with elevation selector and seasonal timber seasoning specifications."
    )
    think = (
        "Yoshino Hinoki Joinery Studio (Nara) is a timber monograph; gently seating the oak draw-wedge, "
        "drifting grain lines, and turning a framing-square gauge express nail-free craft even without motion "
        "terms in the prompt. Mount GSAP in `{@attach joineryAttach}` via `gsap.context(...)` + `MediaQuery` "
        "for settled `opacity: 1`, tearing down with `ctx.revert()`, `gsap.globalTimeline.clear()`, `gsap.ticker.sleep()`. "
        "Hinoki/sumi `oklch(...)` (`<=2px`), Instrument Serif, Plus Jakarta Sans, JetBrains Mono."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const JN = [
    ['YH-01', 'Kanawa-Tsugi Splice', '金輪継ぎ', 48.5, '±0.15 mm', 'Sill Beams', 'Symmetrical T-head scarf locked by a tapered oak draw-pin pulling both shoulders tight.'],
    ['YH-02', 'Okuri-Ari Dovetail', '送り蟻', 34.2, '±0.12 mm', 'Girders', 'Sloped mortise channel housing a stepped dovetail tenon with unbroken exterior grain.'],
    ['YH-03', 'Shihō-Ari Four-Way', '四方蟻継ぎ', 41.8, '±0.10 mm', 'Temple Posts', 'Diagonal forty-five degree sliding assembly showing identical dovetails on all faces.']
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), seas = $state<'air' | 'kiln'>('air');
  let sp = $state.raw({ mc: 13.8, rg: 14, yr: 110 });
  const jn = $derived(JN[idx]);

  function pick(i: number): void { idx = i; sp = { mc: seas === 'air' ? 13.8 - i * 0.3 : 10.6 - i * 0.2, rg: 14 + i * 2, yr: 110 + i * 25 }; }
  function setSeas(m: 'air' | 'kiln'): void { seas = m; sp = { ...sp, mc: m === 'air' ? 13.8 : 10.6 }; }

  const joineryAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.ticker.wake();
    const ctx = gsap.context(() => {
      gsap.to('.tk', { y: 52, duration: 2.5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.gd', { x: 68, duration: 3.6, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.sd', { rotation: 360, transformOrigin: '642px 138px', duration: 10, repeat: -1, ease: 'none' });
    }, root);
    return () => { ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet card(it: (typeof JN)[number], i: number)}<button type="button" class={['jc', idx === i && 'on']} onclick={() => pick(i)}><div class="rw"><span class="mn">{it[0]}</span><span class="mn">{it[2]}</span></div><strong>{it[1]}</strong><span class="ju">{it[5]} · {it[3]} kN</span></button>{/snippet}

<main class="sh" {@attach joineryAttach}>
  <header class="tb">
    <div class="tm"><span class="mn ac">YOSHINO HINOKI · NARA</span><h1>Cypress Timber Joinery Monograph</h1><p class="ld">{jn[6]}</p></div>
    <div class="sb">
      <span class="mn">SEASONING</span>
      <div class="sg" role="group" aria-label="Seasoning"><button type="button" class={['bt', seas === 'air' && 'on']} onclick={() => setSeas('air')}>Air 6yr</button><button type="button" class={['bt', seas === 'kiln' && 'on']} onclick={() => setSeas('kiln')}>Kiln</button></div>
      <div class="rw"><span class="mn">MC {sp.mc.toFixed(1)}%</span><span class="mn">{sp.rg} R/CM</span><span class="mn">{sp.yr} YR</span></div>
    </div>
  </header>
  <section class="bd" aria-label="Joinery elevation">
    <div class="rw"><span class="mn">ELEVATION · {jn[1]} ({jn[2]})</span><span class="mn ac">{jn[3]} kN · {jn[4]}</span></div>
    <svg viewBox="0 0 760 270" class="sv" role="img" aria-label={jn[1]}>
      <rect width="760" height="270" fill="var(--sh)" />
      <g class="gd"><path d="M-40,70Q140,52 320,70T700,70T820,70M-40,140Q140,122 320,140T700,140T820,140M-40,210Q140,192 320,210T700,210T820,210" fill="none" stroke="var(--ln)" stroke-width="1.6" /></g>
      <path d="M44,90H296V130H372V190H44Z" class="tl" /><path d="M524,90H356V146H284V190H524Z" class="tr" />
      <g class="tk"><rect x="306" y="28" width="50" height="130" fill="var(--acc)" stroke="var(--ink)" stroke-width="2" /></g>
      <g class="sd"><circle cx="642" cy="138" r="66" fill="none" stroke="var(--ms)" stroke-width="2.4" stroke-dasharray="9 5" /><path d="M642,72V204M576,138H708" stroke="var(--ink)" /><rect x="634" y="76" width="16" height="16" fill="var(--acc)" /></g>
    </svg>
  </section>
  <section class="js" aria-label="Interlocking joints">{#each JN as it, i (it[0])}{@render card(it, i)}{/each}</section>
</main>

<style>
  :global(:root){--bg:oklch(.962 .016 78);--sf:oklch(.928 .022 76);--sh:oklch(.985 .01 80);--ink:oklch(.17 .02 54);--mut:oklch(.34 .026 54);--acc:oklch(.45 .145 34);--ms:oklch(.38 .075 148);--ln:oklch(.78 .024 74)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .sh{max-width:80rem;margin:0 auto;padding:1.3rem;box-sizing:border-box;display:grid;gap:.75rem}
  .tb{display:grid;grid-template-columns:1.35fr .85fr;gap:.8rem;align-items:end;padding-bottom:.6rem;border-bottom:2px solid var(--ink)}
  .tm,.sb,.bd{display:grid;gap:.26rem;min-width:0}
  .mn{font:600 .69rem/1.2 'JetBrains Mono Variable',monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--mut);font-variant-numeric:tabular-nums}.ac{color:var(--acc)}
  h1,.ld{margin:0}h1,.jc strong{font-family:'Instrument Serif',serif;font-weight:400}h1{font-size:clamp(2.85rem,4.6vw,3.9rem);line-height:.94}.ld{font-size:.95rem;line-height:1.5}
  .sb,.bd,.jc{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .sb{padding:.62rem}.sg{display:grid;grid-template-columns:1fr 1fr;gap:.28rem}
  .bt{padding:.34rem .42rem;border:1px solid var(--ln);border-radius:1px;background:var(--sh);color:var(--ink);font:600 .78rem/1.2 inherit;cursor:pointer}.bt.on{background:var(--ink);border-color:var(--ink);color:var(--sh)}
  .rw{display:flex;justify-content:space-between;gap:.4rem;flex-wrap:wrap}
  .bd{padding:.68rem;gap:.4rem}.sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}
  .tl{fill:oklch(.84 .048 74);stroke:var(--ink);stroke-width:2}.tr{fill:oklch(.78 .056 72);stroke:var(--ink);stroke-width:2}
  .js{display:grid;grid-template-columns:repeat(3,1fr);gap:.48rem}
  .jc{text-align:left;padding:.62rem .7rem;background:var(--sh);color:var(--ink);display:grid;gap:.12rem;cursor:pointer}.jc strong{font-size:1.34rem;line-height:1.05}.ju{font-size:.79rem;color:var(--mut)}
  .jc.on{background:var(--ink);border-color:var(--ink);color:var(--sh)}.jc.on .mn,.jc.on .ju{color:oklch(.86 .018 78)}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.tb,.js{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.tk,.gd,.sd{transform:none!important;animation:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_imp_t1_07_nara_cypress_joinery", prompt, think, code)


# =============================================================================
# 08. Bottega Scala Maiolica · Caltagirone — Tin-Glazed Tile Studio (GSAP, Light)
# =============================================================================
def build_08_caltagirone_maiolica_studio() -> dict[str, Any]:
    prompt = (
        "Build a hand-painted tin-glazed ceramic tile lookbook for Bottega Scala Maiolica in Caltagirone "
        "using Svelte 5.60 + Native Modern CSS. Sunlit Sicilian limestone ground, expressive grotesque display "
        "typography, 3 historic maiolica tile motifs with pigment swatch selector and firing provenance."
    )
    think = (
        "Bottega Scala Maiolica (Caltagirone) is a ceramic tile lookbook; counter-rotating rosette rings, "
        "sweeping tin-glaze sheen, and a pointer divider express wheel-turned craft even without motion words "
        "in the brief. Mount GSAP in `{@attach tileAttach}` with `gsap.context(...)` + `MediaQuery` for settled "
        "`opacity: 1`, tearing down with `ctx.revert()`, `gsap.globalTimeline.clear()`, `gsap.ticker.sleep()`. "
        "Limestone/cobalt `oklch(...)` (`<=2px`), Bricolage Grotesque, Rethink Sans, JetBrains Mono."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const MT = [
    { c: 'SC-1608', n: 'Blu Cobalto Rosone', o: 'Cobalt · Tin White', s: '20 × 20 cm', f: 960, cl: 'gc', cp: 'Eight-petal stair-riser rosette brushed freehand over raw stanniferous slip before firing.' },
    { c: 'SC-1694', n: 'Giallo Zolfo Acanto', o: 'Antimony · Manganese', s: '20 × 20 cm', f: 945, cl: 'go', cp: 'Baroque acanthus scroll glazed with Sicilian antimony yellow and manganese line work.' },
    { c: 'SC-1732', n: 'Terracotta Ramina', o: 'Iron Red · Copper', s: '15 × 15 cm', f: 930, cl: 'gt', cp: 'Pavement geometric star alternating iron-earth sienna reserves with translucent copper green.' }
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let act = $state(0), kn = $state.raw({ clay: 'San Michele Clay', dips: 3, mm: 0.42 });
  const mt = $derived(MT[act]);
  let moveDiv: ((v: number) => gsap.core.Tween) | null = null;

  function pick(i: number): void { act = i; kn = { clay: i === 2 ? 'San Giorgio Clay' : 'San Michele Clay', dips: 2 + i, mm: +(0.38 + i * 0.05).toFixed(2) }; }

  const tileAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.ticker.wake();
    const ctx = gsap.context(() => {
      gsap.to('.po', { rotation: 360, transformOrigin: '290px 176px', duration: 10, repeat: -1, ease: 'none' });
      gsap.to('.pi', { rotation: -360, transformOrigin: '290px 176px', duration: 7, repeat: -1, ease: 'none' });
      gsap.to('.gs', { x: 410, duration: 3.2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      const dv = root.querySelector('.dv');
      if (dv) moveDiv = gsap.quickTo(dv, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { moveDiv = null; ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet sw(it: (typeof MT)[number], i: number)}
  <button type="button" class={['sw', act === i && 'on']} aria-pressed={act === i} onclick={() => pick(i)}>
    <span class="mn">{it.c} · {it.f}°C</span><strong>{it.n}</strong><span class="ox">{it.o}</span>
  </button>
{/snippet}

<svelte:window onpointermove={(e) => moveDiv?.((e.clientX / (window.innerWidth || 1) - 0.5) * 180)} />

<div class="st" {@attach tileAttach}>
  <div class="tg">
    <section class="tt" aria-label="Maiolica turntable">
      <div class="rw"><span class="mn">BOTTEGA SCALA · {mt.c}</span><span class="mn ac">{mt.s} · {mt.f}°C</span></div>
      <svg viewBox="0 0 580 352" class="sv" role="img" aria-label={mt.n}>
        <rect width="580" height="352" fill="var(--sh)" /><rect x="74" y="18" width="432" height="316" fill="none" stroke="var(--ink)" stroke-width="1.6" />
        <rect x="44" y="18" width="90" height="316" class="gs" />
        <g class="po"><circle cx="290" cy="176" r="130" fill="none" stroke="var(--ink)" stroke-width="1.8" stroke-dasharray="8 5" /><polygon points="290,46 324,142 420,176 324,210 290,306 256,210 160,176 256,142" class={mt.cl} /></g>
        <g class="pi"><rect x="234" y="120" width="112" height="112" fill="var(--sh)" stroke="var(--acc)" stroke-width="2.2" /><circle cx="290" cy="176" r="32" fill="var(--tr)" stroke="var(--ink)" stroke-width="1.8" /></g>
        <g class="dv"><line x1="290" y1="8" x2="290" y2="344" stroke="var(--tr)" stroke-width="1.8" stroke-dasharray="5 4" /></g>
      </svg>
    </section>
    <aside class="ed">
      <header class="hc"><span class="mn ac">BOTTEGA SCALA · CALTAGIRONE</span><h1>Sicilian Tin-Glaze Tile Archive</h1><p class="ld">{mt.cp}</p></header>
      <div class="sl" role="group" aria-label="Tile motifs">{#each MT as it, i (it.c)}{@render sw(it, i)}{/each}</div>
    </aside>
  </div>
  <footer class="lg" aria-label="Firing provenance">
    <div class="cl"><span class="mn">QUARRY</span><strong>{kn.clay}</strong></div>
    <div class="cl"><span class="mn">TIN-SLIP</span><strong>{kn.dips} Dips</strong></div>
    <div class="cl"><span class="mn">GLAZE</span><strong>{kn.mm} mm</strong></div>
    <div class="cl"><span class="mn">OXIDES</span><strong>{mt.o}</strong></div>
  </footer>
</div>

<style>
  :global(:root){--bg:oklch(.968 .011 88);--sf:oklch(.936 .016 82);--sh:oklch(.988 .006 88);--ink:oklch(.175 .022 252);--mut:oklch(.34 .026 250);--acc:oklch(.39 .138 258);--tr:oklch(.49 .142 36);--ln:oklch(.79 .018 82)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .st{max-width:80rem;margin:0 auto;padding:1.4rem;box-sizing:border-box;display:grid;gap:.82rem}
  .tg{display:grid;grid-template-columns:1.18fr .92fr;gap:.85rem;align-items:start}
  .tt,.sw,.cl{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .tt,.ed,.hc,.sl{display:grid;gap:.45rem;min-width:0}.tt{padding:.74rem}.rw{display:flex;justify-content:space-between;gap:.4rem;flex-wrap:wrap}
  .mn{font:600 .69rem/1.2 'JetBrains Mono Variable',monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--mut);font-variant-numeric:tabular-nums}.ac{color:var(--acc)}
  .sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}.gs{fill:oklch(.78 .075 86/.42)}
  .gc{fill:oklch(.45 .14 258/.78);stroke:var(--ink);stroke-width:1.8}.go{fill:oklch(.72 .145 86/.84);stroke:var(--ink);stroke-width:1.8}.gt{fill:oklch(.54 .145 36/.8);stroke:var(--ink);stroke-width:1.8}
  .ed{gap:.72rem}.hc{gap:.26rem;padding-bottom:.64rem;border-bottom:2px solid var(--ink)}
  h1{margin:0;font:700 clamp(2.45rem,4vw,3.3rem)/.98 'Bricolage Grotesque Variable',sans-serif}.ld{margin:0;font-size:.95rem;line-height:1.5;color:var(--ink)}
  .sw{text-align:left;padding:.62rem .72rem;background:var(--sh);color:var(--ink);display:grid;gap:.1rem;cursor:pointer}.sw strong{font:700 1.06rem/1.15 'Bricolage Grotesque Variable',sans-serif}.ox{font-size:.8rem;color:var(--mut)}
  .sw.on{background:var(--ink);border-color:var(--ink);color:var(--sh)}.sw.on .mn,.sw.on .ox{color:oklch(.86 .015 88)}
  .lg{display:grid;grid-template-columns:repeat(4,1fr);gap:.45rem}.cl{padding:.58rem .68rem;display:grid;gap:.12rem;background:var(--sh)}.cl strong{font:600 .82rem/1.2 'JetBrains Mono Variable',monospace}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.tg,.lg{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.po,.pi,.gs,.dv{transform:none!important;animation:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_imp_t1_08_caltagirone_maiolica_studio", prompt, think, code)


# =============================================================================
# 09. Atelier Pastel du Tarn · Albi — Woad-Blue Dye Monograph (RAF, Dark)
# =============================================================================
def build_09_albi_woad_tapestry() -> dict[str, Any]:
    prompt = (
        "Create a woad-blue botanical dye and tapestry monograph for Atelier Pastel du Tarn in Albi "
        "using Svelte 5.60 + Native Modern CSS. Deep indigo-vat ground, luminous ivory serif headlines, "
        "3 dye-bath saturation plates with immersion dip stepper and natural pigment archive notes."
    )
    think = (
        "Atelier Pastel du Tarn (Albi) celebrates Occitan woad dyeing; gentle vat waves and swaying skeins "
        "express living oxidation even without motion terms in the prompt. Drive `$state` in `{@attach vatAttach}` "
        "via `requestAnimationFrame` + `MediaQuery('(prefers-reduced-motion: reduce)')` for settled `opacity: 1` "
        "and clean teardown. Woad-indigo/ivory `oklch(...)` (`<=2px`), Newsreader, Space Grotesk, JetBrains Mono."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const BT = [
    { c: 'PT-01', s: 'Ciel de Tarn Pale', d: 2, ph: 'pH 9.6', f: 'Lacaune Fleece', n: 'Two brief immersions followed by open-air oxidation yielding translucent glacial blue.' },
    { c: 'PT-02', s: 'Bleu de Lectoure', d: 5, ph: 'pH 9.9', f: 'Tapestry Warp', n: 'Five sequential dips built over a fructose-lime vat for deep botanical clarity.' },
    { c: 'PT-03', s: 'Nuit Occitane', d: 9, ph: 'pH 10.2', f: 'Felted Serge', n: 'Nine slow immersions topped with a brief weld-leaf glaze for lightfast twilight blue.' }
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), dips = $state(5), wt = $state(0.8);
  let vt = $state.raw({ c: 48, mv: -640, iso: 'ISO 7/8' });
  const cur = $derived(BT[idx]);

  const wv = $derived.by(() => {
    let a = '', b = '';
    for (let i = 0; i <= 24; i++) {
      const u = i / 24, x = 32 + u * 696, p = i === 0 ? 'M' : 'L';
      a += `${p}${x.toFixed(1)},${(146 + Math.sin(u * 8.6 + wt * 1.4) * (18 + dips * 1.6)).toFixed(1)} `;
      b += `${p}${x.toFixed(1)},${(180 + Math.cos(u * 6.8 - wt * 1.15) * (15 + dips * 1.4)).toFixed(1)} `;
    }
    return { cr: a, ff: `${a}L728,254 L32,254 Z`, bf: `${b}L728,254 L32,254 Z` };
  });
  const sks = $derived(Array.from({ length: 5 }, (_, k) => ({ k, cx: 136 + k * 122, sw: Math.sin(wt * 1.2 + k * 0.9) * 18, dy: 70 + Math.cos(wt * 0.95 + k * 0.7) * 24 })));

  function pick(i: number): void { idx = i; dips = BT[i].d; vt = { c: 46 + i * 2, mv: -610 - i * 35, iso: i === 2 ? 'ISO 8/8' : 'ISO 7/8' }; }
  function step(d: number): void { dips = Math.max(1, Math.min(12, dips + d)); }

  const vatAttach: Attachment<HTMLElement> = () => {
    if (reduced.current) { wt = 0.8; return; }
    let alive = true, raf = 0, prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      wt += Math.min(0.05, (now - prev) / 1000) * 1.5;
      prev = now;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(raf); };
  };
</script>

{#snippet bCard(b: (typeof BT)[number], i: number)}
  <button type="button" class={['bc', idx === i && 'on']} aria-pressed={idx === i} onclick={() => pick(i)}>
    <span class="mn">{b.c} · {b.d} DIPS · {b.ph}</span><strong>{b.s}</strong><span class="fb">{b.f}</span>
  </button>
{/snippet}

<main class="br" {@attach vatAttach}>
  <header class="hr">
    <div class="hc"><span class="mn ac">ATELIER PASTEL DU TARN · ALBI</span><h1>Woad-Blue Tapestry Monograph</h1><p class="ld">{cur.n}</p></div>
    <div class="dp">
      <span class="mn">IMMERSION</span>
      <div class="sp"><button type="button" class="sb" onclick={() => step(-1)} aria-label="Decrease dips">−</button><strong class="dn">{dips} Dips</strong><button type="button" class="sb" onclick={() => step(1)} aria-label="Increase dips">+</button></div>
      <div class="rw"><span class="mn">{vt.c}°C</span><span class="mn">{vt.mv} mV</span><span class="mn ac">{vt.iso}</span></div>
    </div>
  </header>
  <section class="vs" aria-label="Woad vat diagram">
    <div class="rw"><span class="mn">ISATIS TINCTORIA VAT · {cur.c}</span><span class="mn ac">{cur.f}</span></div>
    <svg viewBox="0 0 760 274" class="sv" role="img" aria-label={cur.s}>
      <rect width="760" height="274" fill="var(--dp)" /><rect x="32" y="18" width="696" height="236" fill="none" stroke="var(--ln)" />
      <path d={wv.bf} class="bd" /><path d={wv.ff} class="bm" /><path d={wv.cr} fill="none" stroke="var(--gd)" stroke-width="2.8" />
      {#each sks as s (s.k)}<line x1={s.cx} y1="18" x2={(s.cx + s.sw).toFixed(1)} y2={s.dy.toFixed(1)} stroke="var(--gd)" stroke-width="1.6" stroke-dasharray="4 4" /><rect x={(s.cx + s.sw - 22).toFixed(1)} y={s.dy.toFixed(1)} width="44" height="86" class="yh" />{/each}
    </svg>
  </section>
  <section class="bw" aria-label="Dye plates">{#each BT as b, i (b.c)}{@render bCard(b, i)}{/each}</section>
</main>

<style>
  :global(:root){--bg:oklch(.14 .032 258);--sf:oklch(.185 .036 256);--dp:oklch(.115 .028 260);--ink:oklch(.958 .012 88);--mut:oklch(.84 .018 240);--acc:oklch(.76 .115 242);--gd:oklch(.82 .13 84);--ln:oklch(.33 .04 256)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Space Grotesk Variable',sans-serif}
  .br{max-width:78rem;margin:0 auto;padding:1.4rem;box-sizing:border-box;display:grid;gap:.82rem}
  .hr{display:grid;grid-template-columns:1.4fr .75fr;gap:.85rem;align-items:end;padding-bottom:.65rem;border-bottom:2px solid var(--acc)}
  .hc,.dp,.vs{display:grid;gap:.28rem;min-width:0}
  .mn{font:600 .69rem/1.2 'JetBrains Mono Variable',monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--mut);font-variant-numeric:tabular-nums}.ac{color:var(--gd)}
  h1{margin:0;font:500 clamp(2.55rem,4.3vw,3.55rem)/.98 'Newsreader Variable',serif}.ld{margin:0;font-size:.95rem;line-height:1.5;color:var(--ink)}
  .dp,.vs,.bc{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .dp{padding:.64rem .72rem}.sp{display:grid;grid-template-columns:2rem 1fr 2rem;align-items:center;gap:.32rem}
  .sb{height:1.95rem;border:1px solid var(--ln);border-radius:1px;background:var(--dp);color:var(--ink);font:700 1rem/1 'JetBrains Mono Variable',monospace;cursor:pointer}
  .dn{text-align:center;font:700 .94rem/1 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}.rw{display:flex;justify-content:space-between;gap:.4rem;flex-wrap:wrap}
  .vs{padding:.74rem;gap:.42rem}.sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}
  .bd{fill:oklch(.32 .085 256/.78)}.bm{fill:oklch(.48 .115 246/.68)}.yh{fill:oklch(.84 .03 86/.86);stroke:var(--acc);stroke-width:2}
  .bw{display:grid;grid-template-columns:repeat(3,1fr);gap:.5rem}
  .bc{text-align:left;padding:.66rem .74rem;background:var(--dp);color:var(--ink);display:grid;gap:.14rem;cursor:pointer}.bc strong{font:500 1.18rem/1.15 'Newsreader Variable',serif}.fb{font-size:.8rem;color:var(--mut)}
  .bc.on{background:var(--acc);border-color:var(--acc);color:var(--dp)}.bc.on .mn,.bc.on .fb{color:var(--dp)}
  button:focus-visible{outline:2px solid var(--gd);outline-offset:2px}
  @media(max-width:860px){.hr,.bw{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>"""
    return _make_row("v9_imp_t1_09_albi_woad_tapestry", prompt, think, code)


# =============================================================================
# 10. Sklárna Ohře Glassworks · Karlovy Vary — Cut-Crystal Archive (GSAP, Dark)
# =============================================================================
def build_10_karlovy_crystal_archive() -> dict[str, Any]:
    prompt = (
        "Build a Bohemian hand-cut crystal vessel archive for Sklárna Ohře Glassworks in Karlovy Vary "
        "using Svelte 5.60 + Native Modern CSS. Smoked mineral-slate surfaces, sculptural serif masthead, "
        "3 wheel-cut crystal forms with interactive facet index and exhibition provenance ledger."
    )
    think = (
        "Sklárna Ohře (Karlovy Vary) is a cut-crystal archive; a turning cutting wheel, drifting amber-silver "
        "refraction beams, and a pointer-tracked axis evoke crystal even without motion terms in the brief. "
        "Mount GSAP in `{@attach crystalAttach}` with `gsap.context(...)` + `MediaQuery` for settled `opacity: 1`, "
        "tearing down via `ctx.revert()`, `gsap.globalTimeline.clear()`, `gsap.ticker.sleep()`. Smoked slate/amber "
        "`oklch(...)` (`<=2px`), Fraunces, Space Grotesk, JetBrains Mono, `tabular-nums` table."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const FM = [
    ['KV-014', 'Karlsbad Decanter', '24-Flute Mitre', 'nD 1.548', '8.4 mm', 292, 2025, 'Free-blown barium crystal hand-faceted on stone wheels and acid-polished.'],
    ['KV-029', 'Ohře Prism Carafe', '8-Facet Column', 'nD 1.562', '11.2 mm', 248, 2026, 'Heavy vessel carved with deep bevels splitting daylight into amber-silver bands.'],
    ['KV-041', 'Bohemia Lens Bowl', 'Concave Punty', 'nD 1.554', '9.6 mm', 164, 2026, 'Smoked potash glass hollowed with circular lenses inverting gallery space.']
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let sel = $state(0), an = $state.raw({ c: 518, hrs: 14, rpm: 420 });
  const cur = $derived(FM[sel]);
  let moveRay: ((v: number) => gsap.core.Tween) | null = null;

  function pick(i: number): void { sel = i; an = { c: 518 + i * 6, hrs: 14 + i * 3, rpm: 420 - i * 45 }; }

  const crystalAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.ticker.wake();
    const ctx = gsap.context(() => {
      gsap.to('.dw', { rotation: 360, transformOrigin: '154px 132px', duration: 6, repeat: -1, ease: 'none' });
      gsap.to('.pb', { x: 164, duration: 3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.cb', { x: -138, duration: 3.5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      const rx = root.querySelector('.rx');
      if (rx) moveRay = gsap.quickTo(rx, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { moveRay = null; ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet tab(f: (typeof FM)[number], i: number)}<button type="button" class={['ct', sel === i && 'on']} onclick={() => pick(i)}><span class="mn">{f[0]} · {f[3]}</span><strong>{f[1]}</strong></button>{/snippet}

<svelte:window onpointermove={(e) => moveRay?.((e.clientX / (window.innerWidth || 1) - 0.5) * 200)} />

<main class="ar" {@attach crystalAttach}>
  <header class="tb">
    <div class="cp"><span class="mn ac">SKLÁRNA OHŘE · KARLOVY VARY</span><h1>Bohemian Cut-Crystal Archive</h1><p class="ld">{cur[7]}</p></div>
    <div class="pl" role="group" aria-label="Forms">{#each FM as f, i (f[0])}{@render tab(f, i)}{/each}</div>
  </header>
  <section class="ps" aria-label="Refraction">
    <div class="rw"><span class="mn">{cur[2]}</span><span class="mn ac">ANNEAL {an.c}°C · {an.hrs}H · {an.rpm} RPM</span></div>
    <svg viewBox="0 0 760 264" class="sv" role="img" aria-label={cur[1]}>
      <rect width="760" height="264" fill="var(--dp)" />
      <g class="dw"><circle cx="154" cy="132" r="80" fill="var(--sf)" stroke="var(--ice)" stroke-width="2" stroke-dasharray="10 5" /><polygon points="154,58 228,132 154,206 80,132" class="wc" /><path d="M154,52V212M74,132H234" stroke="var(--acc)" stroke-width="1.6" /></g>
      <g class="pb"><polygon points="266,44 364,44 438,220 340,220" class="ay" /></g>
      <g class="cb"><polygon points="520,44 618,44 554,220 456,220" class="sy" /></g>
      <polygon points="338,34 624,34 664,132 624,230 338,230 298,132" fill="none" stroke="var(--ink)" stroke-width="2.2" />
      <g class="rx"><line x1="482" y1="16" x2="482" y2="248" stroke="var(--acc)" stroke-width="2" stroke-dasharray="6 4" /></g>
    </svg>
  </section>
  <section class="lc" aria-label="Provenance ledger">
    <div class="ls"><table>
      <thead><tr><th scope="col">Inv</th><th scope="col">Form</th><th scope="col">Cut</th><th scope="col">Index</th><th scope="col" class="rt">Wall</th><th scope="col" class="rt">Height</th><th scope="col" class="rt">Yr</th></tr></thead>
      <tbody>{#each FM as it, i (it[0])}<tr class={[sel === i && 'hi']}><td class="mn">{it[0]}</td><td>{it[1]}</td><td>{it[2]}</td><td class="mn">{it[3]}</td><td class="mn rt">{it[4]}</td><td class="mn rt">{it[5]} mm</td><td class="mn rt">{it[6]}</td></tr>{/each}</tbody>
    </table></div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.13 .016 252);--sf:oklch(.175 .02 250);--dp:oklch(.108 .015 254);--ink:oklch(.96 .008 86);--mut:oklch(.84 .018 236);--acc:oklch(.81 .135 76);--ice:oklch(.84 .036 232);--ln:oklch(.32 .024 250)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Space Grotesk Variable',sans-serif}
  .ar{max-width:78rem;margin:0 auto;padding:1.3rem;box-sizing:border-box;display:grid;gap:.74rem}
  .tb{display:grid;grid-template-columns:1.25fr 1fr;gap:.75rem;align-items:end;padding-bottom:.6rem;border-bottom:2px solid var(--acc)}
  .cp,.ps{display:grid;gap:.24rem}.mn,th{font:600 .69rem/1.2 'JetBrains Mono Variable',monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--mut)}.ac{color:var(--acc)}
  h1,.ld{margin:0}h1,.ct strong{font-family:'Fraunces Variable',serif;font-weight:600}h1{font-size:clamp(2.5rem,4.1vw,3.4rem);line-height:.98}.ld{font-size:.95rem;line-height:1.5}
  .pl{display:grid;grid-template-columns:repeat(3,1fr);gap:.34rem}
  .ct,.ps,.lc{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .ct{text-align:left;padding:.48rem .56rem;display:grid;gap:.1rem;background:var(--dp);color:var(--ink);cursor:pointer}.ct strong{font-size:.88rem}
  .ct.on{background:var(--acc);border-color:var(--acc);color:var(--dp)}.ct.on .mn{color:var(--dp)}
  .ps{padding:.68rem;gap:.4rem}.rw{display:flex;justify-content:space-between;gap:.4rem;flex-wrap:wrap}
  .sv{width:100%;height:auto;display:block;border:1px solid var(--ln)}.wc{fill:oklch(.81 .135 76/.28);stroke:var(--acc);stroke-width:1.8}.ay{fill:oklch(.81 .135 76/.42)}.sy{fill:oklch(.84 .036 232/.34)}
  .lc{min-width:0;padding:.48rem .62rem}.ls{overflow-x:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.36rem .42rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.83rem;white-space:nowrap}th{background:var(--dp)}tr.hi td{background:oklch(.23 .028 248);font-weight:600}.rt{text-align:right}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.tb,.pl{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.dw,.pb,.cb,.rx{transform:none!important;animation:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_imp_t1_10_karlovy_crystal_archive", prompt, think, code)


def build_all_rows() -> list[dict[str, Any]]:
    return [
        build_01_lille_linen_lookbook(),
        build_02_jingdezhen_celadon_catalog(),
        build_03_florence_marbled_bindery(),
        build_04_grasse_perfumer_monograph(),
        build_05_solingen_cutlery_folio(),
        build_06_bruges_lace_lookbook(),
        build_07_nara_cypress_joinery(),
        build_08_caltagirone_maiolica_studio(),
        build_09_albi_woad_tapestry(),
        build_10_karlovy_crystal_archive(),
    ]


def _audit_contract(row: dict[str, Any], svelte_code: str) -> list[str]:
    rid = str(row["id"])
    errs: list[str] = []

    user_prompt = str(row["messages"][1]["content"])
    if "Svelte 5.60 + Native Modern CSS" not in user_prompt:
        errs.append("prompt_missing_svelte560_native_css")
    bad_prompt_hit = FORBIDDEN_PROMPT_WORDS_RE.search(user_prompt)
    if bad_prompt_hit:
        errs.append(f"prompt_forbidden_word:{bad_prompt_hit.group(0)}")

    if "{@attach " not in svelte_code:
        errs.append("missing_attach_directive")
    if "from 'svelte/attachments'" not in svelte_code:
        errs.append("missing_svelte_attachments_import")
    if "MediaQuery" not in svelte_code or "from 'svelte/reactivity'" not in svelte_code:
        errs.append("missing_MediaQuery_svelte_reactivity")
    if "document.querySelector<SVG" in svelte_code or "document.querySelector(" in svelte_code:
        errs.append("forbidden_document_querySelector")
    if "{#snippet " not in svelte_code or "{@render " not in svelte_code:
        errs.append("missing_snippet_render")

    is_gsap = "from 'gsap'" in svelte_code
    is_raf = "requestAnimationFrame" in svelte_code
    if is_gsap:
        for req in ("gsap.context(", "ctx.revert()", "gsap.ticker.sleep()"):
            if req not in svelte_code:
                errs.append(f"gsap_missing:{req}")
    elif is_raf:
        if "cancelAnimationFrame(" not in svelte_code:
            errs.append("raf_missing_cancelAnimationFrame")
    else:
        errs.append("missing_motion_driver")

    style_m = re.search(r"<style[^>]*>(.*?)</style>", svelte_code, re.S | re.I)
    if not style_m:
        errs.append("missing_style_block")
    else:
        css = style_m.group(1)
        if "oklch(" not in css:
            errs.append("missing_oklch_in_style")
        if re.search(r"#[0-9a-fA-F]{3,8}\b", css):
            errs.append("hex_color_in_style")
        if "backdrop-filter" in css:
            errs.append("forbidden_backdrop_filter")
        for m in re.finditer(r"border-radius\s*:\s*([0-9.]+)(px|rem|%)", css, re.I):
            val = float(m.group(1))
            unit = m.group(2).lower()
            if (unit == "px" and val > 2.0) or (unit == "rem" and val > 0.125) or (unit == "%" and val > 0):
                errs.append(f"radius_exceeds_2px:{val}{unit}")
        no_rm = re.sub(
            r"@media\s*\([^)]*prefers-reduced-motion[^)]*\)\s*\{(?:[^{}]*|\{[^{}]*\})*\}",
            "",
            css,
            flags=re.S,
        )
        if "!important" in no_rm:
            errs.append("important_outside_reduced_motion")

    return [f"{rid}:{e}" for e in errs]


def _check_svelte_compiler(rows: list[dict[str, Any]]) -> list[str]:
    payload = [
        {"id": r["id"], "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_implicit_t1_compiler_in.json")
    in_p.write_text(json.dumps(payload), encoding="utf-8")
    js = f"""
import fs from 'node:fs';
import {{ compile }} from '{SVELTE_COMPILER_JS}';
const items = JSON.parse(fs.readFileSync('{in_p}', 'utf8'));
const errs = [];
for (const it of items) {{
  try {{
    const res = compile(it.code, {{ filename: 'App.svelte', runes: true }});
    if (res.warnings && res.warnings.length > 0) {{
      errs.push(`${{it.id}}:warnings=${{res.warnings.map((w) => w.code + ':' + w.message).join(' | ')}}`);
    }}
  }} catch (e) {{
    errs.push(`${{it.id}}:compile_error=${{String(e)}}`);
  }}
}}
console.log(JSON.stringify(errs));
"""
    cp = subprocess.run([NODE24, "--input-type=module", "-e", js], capture_output=True, text=True, timeout=60)
    in_p.unlink(missing_ok=True)
    if cp.returncode != 0:
        return [f"compiler_runner_failed:{cp.stderr[-400:]}"]
    return json.loads(cp.stdout.strip() or "[]")


def _verify_worker(item: tuple[str, dict[str, str], str]) -> dict[str, Any]:
    rid, files, kind = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=VERIFIER_WORLD, motion_tier="T1")
    rt = res.get("runtime") or {}
    hygiene = res.get("hygiene") or {}
    static_checks = res.get("static_checks") or {}
    return {
        "id": rid,
        "kind": kind,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "hygiene_violations": hygiene.get("violations") or [],
        "svelte_check_ok": bool(static_checks.get("svelte_check", {}).get("ok")),
        "oxlint_ok": bool(static_checks.get("oxlint", {}).get("ok")),
        "vite_build_ok": bool(static_checks.get("vite_build", {}).get("ok")),
        "static_errors": {
            k: v.get("stderr", "")[-500:]
            for k, v in static_checks.items()
            if not v.get("ok")
        },
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "strobe": bool(rt.get("strobe_flicker_detected")),
        "delta_time": rt.get("delta_time", 0.0),
        "delta_pointer": rt.get("delta_pointer", 0.0),
        "reduced_motion_delta": rt.get("reduced_motion_delta", 1.0),
        "rm_h1_op": rt.get("reduced_motion_h1_opacity", 0.0),
        "rm_body_op": rt.get("reduced_motion_body_opacity", 0.0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
        "desktop_ov": rt.get("desktop_overflow_px", 0),
        "mobile_ov": rt.get("mobile_overflow_px", 0),
    }


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    t0 = time.perf_counter()
    rows = build_all_rows()
    print(f"[pack_implicit_t1_editorial] Built {len(rows)} implicit-motion T1 editorial apps", flush=True)

    # 1. Policy, forbidden-city, and strict implicit-prompt + technical contract audit
    for r in rows:
        p = check_v9_policy(r)
        if p:
            print("POLICY FAIL:", r["id"], p, flush=True)
            return 1
        blob = json.dumps(r).lower()
        for city in FORBIDDEN_CITIES:
            if re.search(rf"\b{re.escape(city)}\b", blob):
                print(f"FORBIDDEN CITY LEAK: {r['id']} contains {city!r}", flush=True)
                return 1
        files = extract_files_from_row(r)
        contract_errs = _audit_contract(r, files.get("src/App.svelte", ""))
        if contract_errs:
            print("CONTRACT FAIL:", contract_errs, flush=True)
            return 1

    # 2. Real svelte@5.60.2 compiler check (0 errors, 0 warnings)
    comp_errs = _check_svelte_compiler(rows)
    print(
        f"[pack_implicit_t1_editorial] svelte/compiler (runes:true): {len(rows) - len(comp_errs)}/{len(rows)} 0-warning clean",
        flush=True,
    )
    if comp_errs:
        for ce in comp_errs:
            print("  COMPILER WARN/ERR:", ce, flush=True)
        return 1

    # 3. Benchmark leakage firewall
    fw = LeakageFirewall(BENCHMARK_PATHS)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_implicit_t1_editorial] LeakageFirewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE DETAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 4. 5-shingle alpha-renamed Jaccard diversity (<0.45 pairwise AND vs existing packs)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.45, max_per_cluster=1)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_implicit_t1_editorial] Standalone dedup (<0.45): {dstats} | "
        f"max_pair={max_pair[0]:.4f} ({max_pair[1]} vs {max_pair[2]})",
        flush=True,
    )
    if len(dedup) != len(rows) or dstats["clone_ratio"] != 1.0 or max_pair[0] >= 0.45:
        print("STANDALONE SHINGLE DIVERSITY FAIL!", flush=True)
        return 1

    existing_rows: list[dict[str, Any]] = []
    for pth in EXISTING_PACK_PATHS:
        existing_rows.extend(_load_jsonl(pth))
    ex_sigs = [(str(r.get("id", "")), row_code_signature(r)) for r in existing_rows]
    max_vs_ex = (0.0, "", "")
    for rid, s in sigs:
        for eid, es in ex_sigs:
            sim = shingle_jaccard(s, es)
            if sim > max_vs_ex[0]:
                max_vs_ex = (sim, rid, eid)
    combined = existing_rows + rows
    comb_dedup, comb_stats = cluster_dedup_rows(combined, threshold=0.70, max_per_cluster=1)
    print(
        f"[pack_implicit_t1_editorial] Cross-pack Jaccard vs {len(existing_rows)} existing rows: "
        f"max_sim={max_vs_ex[0]:.4f} ({max_vs_ex[1]} vs {max_vs_ex[2]}) | comb_clone_ratio={comb_stats['clone_ratio']}",
        flush=True,
    )
    if max_vs_ex[0] >= 0.45 or len(comb_dedup) != len(combined) or comb_stats["clone_ratio"] != 1.0:
        print("CROSS-PACK DIVERSITY FAIL!", flush=True)
        return 1

    # 5. Exact Qwen3.8 supervised token count check (1,800-2,700 tokens)
    from vlm_trajectory_format import (
        encode_sft_example,
        load_qwen38_processor,
        verify_chat_template_pin,
    )

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    tok_counts: list[tuple[str, int]] = []
    for r in rows:
        enc = encode_sft_example(
            proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True
        )
        tok_counts.append((r["id"], int(enc["supervised_token_count"])))
    min_sup = min(c for _, c in tok_counts)
    max_sup = max(c for _, c in tok_counts)
    print(f"[pack_implicit_t1_editorial] Qwen3.8 supervised tokens: min={min_sup} max={max_sup}", flush=True)
    for rid, c in tok_counts:
        flag = " [OUT]" if c < 1800 or c > 2700 else ""
        print(f"  [TOK] {rid}: {c}{flag}", flush=True)
    if max_sup > 2700 or min_sup < 1800:
        print(f"TOKEN BUDGET OUT OF RANGE: min={min_sup} max={max_sup} (target 1800-2700)", flush=True)
        return 1

    # 6. Real @sveltejs/mcp svelte-autofixer check (10/10 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_implicit_t1_af_in.json")
    out_p = Path("/tmp/v9_pack_implicit_t1_af_out.json")
    in_p.write_text(json.dumps(items), encoding="utf-8")
    cp = subprocess.run(
        [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_p), str(out_p)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if cp.returncode != 0:
        print("AUTOFIXER ERR:", cp.stderr[-600:], flush=True)
        return 1
    af_rep = json.loads(out_p.read_text(encoding="utf-8"))
    in_p.unlink(missing_ok=True)
    out_p.unlink(missing_ok=True)
    bad_af = [x for x in af_rep.get("results", []) if x.get("issues_count", 0) > 0]
    sugg_af = [x for x in af_rep.get("results", []) if x.get("suggestions_count", 0) > 0]
    print(
        f"[pack_implicit_t1_editorial] @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean, "
        f"{len(items) - len(sugg_af)}/{len(items)} 0-suggestion clean",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF ISSUE:", b["id"], b["issues"], flush=True)
        return 1

    # 7. 100% LIVE verify_candidate on all 10 apps (2 Chromium workers)
    jobs = []
    for r in rows:
        files = extract_files_from_row(r)
        kind = "gsap" if "from 'gsap'" in files["src/App.svelte"] else "raf"
        jobs.append((r["id"], files, kind))
    print(f"[pack_implicit_t1_editorial] Running LIVE verify_candidate ({VERIFIER_WORLD}, T1) on {len(jobs)} apps...", flush=True)
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = rec["apca_body"]
            apca_s = f"{apca_b:.1f}" if isinstance(apca_b, (int, float)) else "None"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['kind']}/T1) "
                f"apca_b={apca_s} ratio={rec['h1_body_ratio']:.2f} "
                f"dt={rec['delta_time']:.4f} dp={rec['delta_pointer']:.4f} "
                f"rm={rec['reduced_motion_delta']:.4f} strobe={rec['strobe']} "
                f"raf={rec['leaked_rafs']} {rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_errors"]:
                    print("    STATIC:", rec["static_errors"], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    bad_static = [x for x in v_res if not (x["svelte_check_ok"] and x["oxlint_ok"] and x["vite_build_ok"])]
    bad_leak = [x for x in v_res if x["leaked_rafs"] != 0 or x["hygiene_violations"] or x["strobe"]]
    bad_apca = [x for x in v_res if not isinstance(x["apca_body"], (int, float)) or float(x["apca_body"]) < 72.0]
    bad_motion = [
        x for x in v_res
        if max(float(x["delta_time"]), float(x["delta_pointer"])) < 0.012
        or float(x["reduced_motion_delta"]) != 0.0
    ]

    print(
        f"[pack_implicit_t1_editorial] Summary: pass={len(v_res) - len(failed)}/{len(v_res)} "
        f"| static_ok={len(v_res) - len(bad_static)}/{len(v_res)} "
        f"| zero_leaks_strobe_hygiene={len(v_res) - len(bad_leak)}/{len(v_res)} "
        f"| apca_ge_72={len(v_res) - len(bad_apca)}/{len(v_res)} "
        f"| motion_rm_ok={len(v_res) - len(bad_motion)}/{len(v_res)} "
        f"in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed or bad_static or bad_leak or bad_apca or bad_motion:
        if bad_apca:
            print("BAD APCA (<72):", [(x["id"], x["apca_body"]) for x in bad_apca], flush=True)
        if bad_motion:
            print("BAD MOTION/RM:", [(x["id"], x["delta_time"], x["delta_pointer"], x["reduced_motion_delta"]) for x in bad_motion], flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_implicit_t1_editorial] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
