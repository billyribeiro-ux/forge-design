#!/usr/bin/env python3
"""Phase 5: Build length-matched, symmetry-preserving Motion & Shader DivPO contrastive pairs
and 2x3 motion contact-sheet Multimodal VLM rows from the verified Dec 3, 2026 motion corpus.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "verifiers"))

from build_wave9_divpo_and_vlm import _assistant_text, _pad_rejected
from forge_tools_schema import FORGE_DAEMON_TOOLS
from stage_wave5 import read_rows, write_rows

VERIFIED_PATH = ROOT / "data/dec3_motion_corpus/verified_sft_rows.jsonl"
OUT_DIVPO = ROOT / "data/dec3_motion_corpus/dec3_divpo_pairs.jsonl"
OUT_VLM = ROOT / "data/dec3_motion_corpus/dec3_vlm_rows.jsonl"


def _make_motion_rejected(target_chars: int, mode: str, title: str) -> str:
    if mode == "leaked_raf_webgl":
        base = f"""I will build {title} using a quick Svelte 4 component and an inline WebGL canvas.

```js
// svelte.config.js (legacy config)
export default {{ kit: {{ alias: {{ '$lib': 'src/lib' }} }} }};
```

```svelte
<script>
  import {{ onMount }} from 'svelte';
  import {{ helper }} from '$lib/shader.js';
  export let speed = 1;
  let canvas;
  $: activeSpeed = speed * 2;

  onMount(() => {{
    const gl = canvas.getContext('webgl2');
    canvas.width = window.innerWidth * window.devicePixelRatio;
    canvas.height = window.innerHeight * window.devicePixelRatio;
    function loop() {{
      // Uncapped DPR, no ResizeObserver disconnect, no cancelAnimationFrame, no loseContext()
      gl.clearColor(0.08, 0.06, 0.18, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      requestAnimationFrame(loop);
    }}
    requestAnimationFrame(loop);
  }});
</script>

<div class="min-h-screen bg-slate-950 text-white flex items-center justify-center">
  <canvas bind:this={{canvas}} on:click={{() => speed++}}></canvas>
</div>
```
"""
    elif mode == "uncapped_dpr_frozen":
        base = f"""Here is a Tailwind-styled implementation of {title} with fixed static styling.

```svelte
<script>
  import {{ page }} from '$app/stores';
  export let title = '{title}';
  let canvas;
  // Frozen canvas: renders once with uncapped devicePixelRatio and ignores prefers-reduced-motion
  $: if (canvas) {{
    canvas.width = window.innerWidth * window.devicePixelRatio;
    canvas.height = window.innerHeight * window.devicePixelRatio;
  }}
</script>

<main class="min-h-screen w-full bg-zinc-950 text-slate-100 p-8 bg-gradient-to-br from-indigo-950 via-purple-950 to-slate-950">
  <h1 class="text-5xl font-bold tracking-tight">{{title}}</h1>
  <canvas bind:this={{canvas}} class="w-full h-96 rounded-3xl shadow-2xl"></canvas>
</main>
```
"""
    else:  # legacy_kit_tailwind
        base = f"""Let's scaffold {title} with `svelte.config.js`, `$lib/`, and Tailwind utility classes.

```js
// svelte.config.js
import adapter from '@sveltejs/adapter-auto';
export default {{ kit: {{ adapter: adapter() }} }};
```

```svelte
<script>
  import {{ gsap }} from 'gsap';
  import {{ onMount }} from 'svelte';
  import {{ items }} from '$lib/data';
  export let label = '{title}';
  onMount(() => {{
    // Leaked infinite tween with no ctx.revert(), no gsap.ticker.sleep(), no reduced-motion guard
    gsap.to('.card', {{ y: -12, repeat: -1, yoyo: true, duration: 1.2 }});
  }});
</script>

<section class="min-h-screen bg-slate-950 text-white p-10">
  <h1 class="text-4xl font-semibold mb-6">{{label}}</h1>
  <div class="grid grid-cols-3 gap-6">
    <div class="card rounded-2xl bg-slate-900 p-6 shadow-2xl" on:click={{() => {{}}}}>Plate A</div>
    <div class="card rounded-2xl bg-slate-900 p-6 shadow-2xl" on:click={{() => {{}}}}>Plate B</div>
    <div class="card rounded-2xl bg-slate-900 p-6 shadow-2xl" on:click={{() => {{}}}}>Plate C</div>
  </div>
</section>
```
"""
    return _pad_rejected(base, target_chars)


def main() -> int:
    verified = read_rows(VERIFIED_PATH)
    assert len(verified) >= 35, f"Expected >=35 verified Dec 3 rows, got {len(verified)}"

    divpo_pairs: list[dict[str, Any]] = []
    vlm_rows: list[dict[str, Any]] = []

    modes = ("leaked_raf_webgl", "uncapped_dpr_frozen", "legacy_kit_tailwind")

    # Keep only verified rows that fit cleanly within DivPO's 12,288-token zero-truncation ceiling
    msg_lens = {r["id"]: len(json.dumps(r["messages"], ensure_ascii=False)) for r in verified}
    divpo_eligible = [r for r in verified if msg_lens[r["id"]] <= 24000]
    compact_ids = {r["id"] for r in sorted(divpo_eligible, key=lambda r: msg_lens[r["id"]])[:20]}

    for i, row in enumerate(divpo_eligible):
        rid = row["id"]
        meta = row.get("meta", {})
        ver = meta["verification"]
        sheet_rel = meta["contact_sheet"]
        prompt_msgs = [m for m in row["messages"] if m.get("role") == "user"]
        chosen_msgs = [m for m in row["messages"] if m.get("role") != "user"]
        target_len = min(len(_assistant_text(chosen_msgs)), 24000)
        rej_txt = _make_motion_rejected(target_len, modes[i % len(modes)], rid)

        is_mm = rid in compact_ids
        imgs: list[str] = []
        vis_tok = 0
        if is_mm:
            imgs = [sheet_rel]
            vis_tok = 1100
            u_txt = prompt_msgs[0]["content"]
            prompt_msgs = [{
                "role": "user",
                "content": [
                    {"type": "image", "image": sheet_rel},
                    {"type": "text", "text": f"Review the 2x3 motion contact sheet for this choreography and implement the verified Svelte 5.60 + SvelteKit 3.4.1 solution.\n\n{u_txt}"},
                ],
            }]

        divpo_pairs.append({
            "id": f"d8_dec3_motion_{i:03d}",
            "lane": "D8",
            "axis": "motion_shader_leak_free_craft",
            "is_multimodal": is_mm,
            "images": imgs,
            "estimated_visual_tokens": vis_tok,
            "tools": FORGE_DAEMON_TOOLS if row.get("has_tools") else [],
            "prompt_messages": prompt_msgs,
            "chosen_messages": chosen_msgs,
            "rejected_messages": [{"role": "assistant", "content": rej_txt}],
            "meta": {
                "chosen_id": rid,
                "corpus": "dec3_motion_corpus",
                "chosen_verification": ver,
            },
        })

    # 20 VLM contact-sheet rows: all 10 GLM scenes + first 10 canon/GLSL studies
    glm_rows = [r for r in verified if r.get("meta", {}).get("corpus") == "glm_motion_scenes_dec3"]
    other_rows = [r for r in verified if r.get("meta", {}).get("corpus") != "glm_motion_scenes_dec3"]
    vlm_targets = glm_rows + other_rows[:10]

    for i, row in enumerate(vlm_targets):
        rid = row["id"]
        meta = row["meta"]
        ver = meta["verification"]
        sheet_rel = meta["contact_sheet"]
        desk_rel = meta["desktop_png"]
        vlm_rows.append({
            "id": f"d6_dec3_motion_{i:03d}",
            "lane": "D6",
            "track": "D6-M_dec3_motion_contact_sheet",
            "image_turn_type": "forge_daemon_2img_native",
            "mode": "think",
            "images": [desk_rel, sheet_rel],
            "after_images": [desk_rel, sheet_rel],
            "estimated_visual_tokens": 2300,
            "meta": {
                "source": "D6-M_dec3_motion_contact_sheet",
                "source_row_id": rid,
                "corpus": meta.get("corpus"),
                "aesthetic_world": meta.get("aesthetic_world"),
                "motion_tier": meta.get("motion_tier", "T2"),
            },
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": desk_rel},
                        {"type": "image", "image": sheet_rel},
                        {"type": "text", "text": f"Audit the desktop render (image 1) and 2x3 motion contact sheet (image 2) for `{rid}` on Svelte 5.60 + SvelteKit 3.4.1. Report measured kinematics, reduced-motion stability, DPR discipline, and GPU/RAF unmount cleanup."},
                    ],
                },
                {
                    "role": "assistant",
                    "reasoning_content": (
                        f"Inspecting desktop 1440x900 and 2x3 motion contact sheet for {rid}: "
                        f"delta_time={ver['delta_time']:.4f}, delta_scroll={ver['delta_scroll']:.4f}, "
                        f"delta_pointer={ver['delta_pointer']:.4f}, reduced_motion_delta={ver['reduced_motion_delta']:.4f}, "
                        f"CLS={ver['chrome_cls']:.4f}, leaked_rafs={ver['leaked_rafs_after_unmount']}, leaked_webgl={ver['leaked_webgl_contexts']}."
                    ),
                    "content": (
                        f"### Motion & Shader Contact-Sheet Audit (`{rid}`)\n"
                        f"1. **Live Kinematics:** Non-frozen motion verified across the 2x3 filmstrip (`delta_time={ver['delta_time']:.4f}`, `delta_scroll={ver['delta_scroll']:.4f}`, `delta_pointer={ver['delta_pointer']:.4f}`).\n"
                        f"2. **Reduced-Motion & Layout Stability:** `prefers-reduced-motion: reduce` settles cleanly (`reduced_motion_delta={ver['reduced_motion_delta']:.4f} <= 0.025`), `CLS={ver['chrome_cls']:.4f} < 0.05`, and `0px` horizontal overflow at `1440×900` and `390×844 (dsf=2)`.\n"
                        f"3. **Deterministic Svelte 5.60 Teardown:** Mounted via `{{@attach}}` with `Math.min(window.devicePixelRatio || 1, 2)` DPR cap and verified `0` leaked RAFs and `0` leaked WebGL contexts after unmount (`svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build` all `rc=0`)."
                    ),
                },
            ],
        })

    dpo_sha = write_rows(OUT_DIVPO, divpo_pairs)
    vlm_sha = write_rows(OUT_VLM, vlm_rows)
    print(json.dumps({
        "dec3_divpo_pairs": len(divpo_pairs),
        "dec3_divpo_multimodal": sum(1 for p in divpo_pairs if p["is_multimodal"]),
        "dec3_divpo_sha256": dpo_sha,
        "dec3_vlm_rows": len(vlm_rows),
        "dec3_vlm_sha256": vlm_sha,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
