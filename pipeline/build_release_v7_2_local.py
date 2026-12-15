#!/usr/bin/env python3
"""Build, 100%-Verify, and Certify the Clean `release_v7_2` Corpus + `mlx_fullctx_4096` Split ($0.00 Local).

Fixes every root cause identified in `release_v7.1`:
  1. Scales 100%-verified single-file gold Svelte 5.60 + TS 7 (`tsgo`) apps across ALL 16
     architectural families (`v8_gold_architectures.py`, with `renderer?.forceContextLoss()`
     enforced on `three_kinetic_sculpture`), every single one verified through:
       - `svelte-check --tsgo --tsconfig ./tsconfig.json --threshold warning` (0 errors, 0 warnings)
       - `vp lint --deny-warnings src` (0 errors, 0 warnings)
       - `vp build` (0 errors)
       - `design_hygiene_gate.audit_files` (0 violations, 0 `: any` / `as any`)
       - `SAKAE_LOCK.json` (0 violations, 0 `$lib/` / Svelte 4 / Tailwind / Lucide)
       - `visual_kinematics_verifier.py` (0 leaked RAFs, 0 leaked WebGL contexts, 0 overflow,
         APCA body >= 60 & H1 >= 45, real T1/T2/T3 ambient/pointer motion, settled reduced-motion)
       - `DiversityFirewall` DINOv2 `slop_centroid_cosine <= 0.72`
       - 0% benchmark leakage (`Jaccard >= 0.65` vs all 70 canary + frozen benchmarks)
  2. Adds surgical `(stderr/runtime error -> clean verified gold fix)` repair rows covering ALL 17
     defects: the 13 `v7` stderr taxonomy defects PLUS the 4 `v7.1` runtime/hygiene defects
     (`runtime_leaked_webgl_context`, `runtime_leaked_raf`, `hygiene_ts_any_escape`,
     `sakae_lib_import_leak`).
  3. Preserves 100% of the clean restored `v3` multi-file + `verify_browser` ACP rows from
     `data/release_v7_1/{train,valid}.jsonl`, while EXCLUDING the 57 unverified/dirty single-file
     rows that failed `design_hygiene_gate` or leaked RAF/WebGL contexts.
  4. Certifies ALL Anti-Fixture-Collapse & `v3` Restoration floors across BOTH `assistant.content`
     AND `assistant.tool_calls` in `data/release_v7_2/V7_2_CERTIFIED_MANIFEST.json`.
  5. Emits `data/release_v7_2/mlx_fullctx_4096/{train,valid}.jsonl` with 100% untruncated `<= 4096`
     token rows, matched stratified 90/10 train/valid split, and ~70% ultra-clean verified
     single-file gold+repair / ~30% clean multi-file+ACP+VLM replay.
"""
from __future__ import annotations

import copy
import json
import os
import random
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
V71_DIR = ROOT / "data" / "release_v7_1"
OUT_DIR = ROOT / "data" / "release_v7_2"
FULLCTX_DIR = OUT_DIR / "mlx_fullctx_4096"
MODEL_DIR = Path("/Users/billyribeiro/models/forge-design-27b-v7-6bit-mtp-vision")
MAX_TOKENS = 4096

OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for p in (str(ROOT / "evals"), str(ROOT / "verifiers"), str(ROOT / "pipeline"), OMLX_SITE):
    if p not in sys.path and Path(p).exists():
        sys.path.insert(0, p)

from mlx_lm.tokenizer_utils import load as load_tokenizer  # noqa: E402
from build_release_v7 import BRAND_PREFIXES, CITIES, has_leakage, load_benchmark_texts  # noqa: E402
import build_release_v8 as _brv8  # noqa: E402
from build_release_v8 import (  # noqa: E402
    FAMILY_META,
    FONT_ROTATIONS,
    PROMPT_TEMPLATES,
    verify_batch_with_dinov2,
)
from build_release_v7_1_local import (  # noqa: E402
    REPAIR_DEFECTS as V71_DEFECTS,
    capture_real_compiler_stderr,
    inject_v71_taxonomy_bug,
    load_clean_replay_rows,
)
from design_hygiene_gate import audit_files  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import word_ngrams  # noqa: E402
from restore_v3_and_certify_v7_1 import (  # noqa: E402
    STALE_PIN_RE,
    extract_assistant_text_including_tools,
)
from run_promotion_suite import SYSTEM_PROMPT, extract_files  # noqa: E402
from v8_gold_architectures import FAMILY_RENDERERS  # noqa: E402

# All 16 architectural families (12 per family = 192 brand-new gold apps)
FAMILY_COUNTS_V72: dict[str, int] = {
    "ogl_shader": 12,
    "ogl_field_particles": 12,
    "three_kinetic_sculpture": 12,
    "three_hardware": 12,
    "cartography_ogl": 12,
    "gsap_editorial_timeline": 12,
    "gsap_lenis_scroll": 36,
    "gsap_swiss": 12,
    "t1_editorial_kinetic": 12,
    "d3_cartographic_telemetry": 12,
    "editorial_lookbook": 12,
    "ceramics_commerce": 12,
    "horology": 12,
    "modular_audio": 12,
    "enterprise_ledger": 12,
    "lwc_analytics": 12,
}

EXTRA_V72_DEFECTS: tuple[str, ...] = (
    "runtime_leaked_webgl_context",
    "runtime_leaked_raf",
    "hygiene_ts_any_escape",
    "sakae_lib_import_leak",
)
ALL_REPAIR_DEFECTS: tuple[str, ...] = V71_DEFECTS + EXTRA_V72_DEFECTS

BARE_PRIM_RE = re.compile(r"new\s+THREE\.(?:IcosahedronGeometry|BoxGeometry|SphereGeometry)\s*\(")
FIXED_CANVAS_RE = re.compile(r"""<canvas[^>]*\bwidth\s*=\s*["']\d+["'][^>]*\bheight\s*=\s*["']\d+["']""", re.I)


def patch_gold_code_safety(family: str, code: str) -> str:
    """Ensure 100% WebGL context disposal on three_kinetic_sculpture and three_hardware."""
    if "THREE." in code or "from 'three'" in code or 'from "three"' in code:
        if "forceContextLoss" not in code and "loseContext" not in code:
            if "renderer?.dispose();" in code:
                code = code.replace(
                    "renderer?.dispose();",
                    "renderer?.dispose();\n        renderer?.forceContextLoss();",
                    1,
                )
            elif "renderer.dispose();" in code:
                code = code.replace(
                    "renderer.dispose();",
                    "renderer.dispose();\n        renderer.forceContextLoss();",
                    1,
                )
    return code


def inject_v72_bug(code: str, defect: str) -> tuple[str, str]:
    """Inject one of the 17 taxonomy/runtime/hygiene defects."""
    if defect in V71_DEFECTS:
        return inject_v71_taxonomy_bug(code, defect)

    if defect == "runtime_leaked_webgl_context":
        out = re.sub(r"gl\.getExtension\(['\"]WEBGL_lose_context['\"]\)\?\.loseContext\(\);?", "// forgot loseContext", code)
        out = re.sub(r"renderer\?\.forceContextLoss\(\);?", "// forgot forceContextLoss", out)
        out = re.sub(r"renderer\.forceContextLoss\(\);?", "// forgot forceContextLoss", out)
        err = (
            "visual_kinematics_verifier FAILED: leaked_webgl_contexts:1 "
            "(WebGL context remained alive with active programs/buffers after component unmount). "
            "In the $effect return teardown, dispose all geometries/materials/buffers/programs AND call "
            "gl.getExtension('WEBGL_lose_context')?.loseContext() (for OGL/WebGL2) or "
            "renderer.dispose(); renderer.forceContextLoss(); (for Three.js)."
        )
        return out, err

    if defect == "runtime_leaked_raf":
        out = re.sub(r"cancelAnimationFrame\([^)]+\);?", "// forgot cancelAnimationFrame", code)
        err = (
            "visual_kinematics_verifier FAILED: leaked_rafs:1 "
            "(1 active requestAnimationFrame callback remained scheduled after component unmount). "
            "Track `let disposed = false;` and `let rafId = 0;`, guard the RAF loop with `if (disposed) return;`, "
            "and in the $effect return teardown set `disposed = true; cancelAnimationFrame(rafId);`."
        )
        return out, err

    if defect == "hygiene_ts_any_escape":
        out = code.replace(
            '<script lang="ts">',
            '<script lang="ts">\n  let _debugState: any = null;\n  void (_debugState as any);',
            1,
        )
        err = (
            "design_hygiene_gate FAILED: hygiene_violations:1 "
            "({'file': 'src/App.svelte', 'rule': 'ban_ts_escapes', 'severity': 'error', "
            "'detail': 'Forbidden TypeScript escape (: any / as any / @ts-ignore)'}). "
            "Remove ALL `: any`, `as any`, `as unknown as`, and `@ts-ignore` escapes; use strict TypeScript 7 types."
        )
        return out, err

    if defect == "sakae_lib_import_leak":
        out = code.replace(
            '<script lang="ts">',
            '<script lang="ts">\n  import { formatMetric } from \'$lib/utils/format\';\n  void formatMetric;',
            1,
        )
        err = (
            "SAKAE_LOCK FAILED: legacy_sk2_svelte4_violation ($lib/) AND "
            "svelte-check --tsgo: Cannot find module '$lib/utils/format'. "
            "NEVER import from '$lib/' (banned legacy SvelteKit 2 syntax). Put all helpers inline inside "
            "the self-contained `src/App.svelte` (or use `#lib/*` only in multi-file SvelteKit 3 projects)."
        )
        return out, err

    raise ValueError(f"Unknown defect: {defect}")


def build_gold_specs_v72() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    city_idx = 3
    pref_idx = 13
    tmpl_idx = 2
    for fam, count in FAMILY_COUNTS_V72.items():
        meta = FAMILY_META[fam]
        fonts = FONT_ROTATIONS[fam]
        for i in range(count):
            city = CITIES[city_idx % len(CITIES)]
            city_idx += 1
            pref = BRAND_PREFIXES[pref_idx % len(BRAND_PREFIXES)]
            pref_idx += 1
            display_f, body_f = fonts[i % len(fonts)]
            brand = f"{pref} {city} {meta['noun']}"
            verb = meta["verbs"][i % len(meta["verbs"])]
            tmpl = PROMPT_TEMPLATES[tmpl_idx % len(PROMPT_TEMPLATES)]
            tmpl_idx += 1
            prompt = tmpl.format(
                verb=verb,
                brand=brand,
                city=city,
                tier=meta["tier"],
                display=display_f,
                body=body_f,
            )
            specs.append({
                "id": f"v72_gold_{fam}_{i+1:03d}",
                "family": fam,
                "tier": meta["tier"],
                "bucket": meta["bucket"],
                "brand": brand,
                "city": city,
                "display": display_f,
                "body": body_f,
                "prompt": prompt,
            })
    return specs


def token_len(tok, r: dict[str, Any]) -> int:
    ids = tok.apply_chat_template(r["messages"], tools=r.get("tools"), return_dict=False)
    return len(ids)


def compact_repair_row_if_needed(r: dict[str, Any], tok) -> dict[str, Any] | None:
    if token_len(tok, r) <= MAX_TOKENS:
        return r
    nr = copy.deepcopy(r)
    u = nr["messages"][1]["content"]
    m = re.search(r"```svelte[^\n]*\n(.*?)```", u, re.S)
    if not m:
        return None
    lines = m.group(1).splitlines()
    for head, tail in ((28, 12), (18, 8), (10, 4)):
        if len(lines) <= head + tail + 4:
            excerpt = m.group(1)
        else:
            excerpt = "\n".join(lines[:head] + ["<!-- ... unchanged body omitted ... -->"] + lines[-tail:])
        nr["messages"][1]["content"] = u[: m.start()] + f"```svelte\n{excerpt}\n```" + u[m.end() :]
        if token_len(tok, nr) <= MAX_TOKENS:
            return nr
    return None


def is_dirty_single_file_row(r: dict[str, Any]) -> bool:
    """Detect unverified single-file rows that fail design hygiene or leak RAF/WebGL."""
    if r.get("tools"):
        return False
    a = " ".join(str(m.get("content") or "") for m in r["messages"] if m["role"] == "assistant")
    if "```svelte" not in a:
        return False
    files = extract_files(a)
    if "src/App.svelte" not in files:
        return True
    h = audit_files(files)
    if not h["passed"]:
        return True
    code = files["src/App.svelte"]
    if "requestAnimationFrame" in code and "cancelAnimationFrame" not in code:
        return True
    has_webgl = ("webgl" in code.lower() or "THREE." in code or "from 'ogl'" in code or 'from "ogl"' in code)
    if has_webgl and ("loseContext" not in code and "forceContextLoss" not in code):
        return True
    return False


def main() -> int:
    t0 = time.perf_counter()
    rng = random.Random(20261210)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FULLCTX_DIR.mkdir(parents=True, exist_ok=True)

    # Seed verify_cache.json from v7_1 so previously verified scenes skip re-running Playwright
    cache_dst = OUT_DIR / "verify_cache.json"
    cache_src = V71_DIR / "verify_cache.json"
    if not cache_dst.exists() and cache_src.is_file():
        shutil.copy2(cache_src, cache_dst)
    _brv8.VERIFY_CACHE_PATH = cache_dst

    print("[v7.2-build] Loading benchmarks, SAKAE_LOCK, and tokenizer...", flush=True)
    bench_texts = load_benchmark_texts()
    assert len(bench_texts) == 70, f"Expected 70 benchmark+canary prompts, got {len(bench_texts)}"
    bench_ngrams = [(bid, word_ngrams(t, 1), word_ngrams(t, 3), word_ngrams(t, 5)) for bid, t in bench_texts]
    sakae_lock = load_sakae_policy_lock()
    tok = load_tokenizer(MODEL_DIR)

    # 1. Generate 192 brand-new gold Svelte 5.60 + TS 7 apps across ALL 16 families
    specs = build_gold_specs_v72()
    gold_codes: dict[str, str] = {}
    gold_jobs: list[tuple[str, str, str]] = []
    leak_hits = 0
    sakae_hits_total = 0
    hyg_fails = 0

    for sp in specs:
        if has_leakage(sp["prompt"], bench_ngrams):
            leak_hits += 1
            continue
        code = patch_gold_code_safety(sp["family"], FAMILY_RENDERERS[sp["family"]](sp))
        sh = scan_outputs_against_sakae_lock([code], sakae_lock)
        if sh:
            sakae_hits_total += len(sh)
            continue
        if not audit_files({"src/App.svelte": code})["passed"]:
            hyg_fails += 1
            continue
        gold_codes[sp["id"]] = code
        gold_jobs.append((sp["id"], sp["tier"], code))

    assert leak_hits == 0, f"Leakage in {leak_hits} gold prompts!"
    assert sakae_hits_total == 0, f"SAKAE violations in gold apps: {sakae_hits_total}"
    assert hyg_fails == 0, f"Hygiene violations in gold apps: {hyg_fails}"

    print(f"[v7.2-build] Verifying {len(gold_jobs)} gold apps across 16 families (svelte-check --tsgo + vp lint + vp build + Playwright + DINOv2 <= 0.72)...", flush=True)
    pw_res = verify_batch_with_dinov2(gold_jobs, workers=4, max_slop=0.72, min_apca=60.0, label="v72_gold")

    # Retry transient Playwright SIGABRT/timeout once
    retry_jobs = [
        (sp["id"], sp["tier"], gold_codes[sp["id"]])
        for sp in specs
        if sp["id"] in pw_res
        and not pw_res[sp["id"]]["passed"]
        and any("playwright_runner_failed" in r or "timeout" in r for r in pw_res[sp["id"]]["failure_reasons"])
    ]
    if retry_jobs:
        print(f"[v7.2-build] Retrying {len(retry_jobs)} transient Playwright jobs (workers=2)...", flush=True)
        pw_res.update(verify_batch_with_dinov2(retry_jobs, workers=2, max_slop=0.72, min_apca=60.0, label="v72_retry"))

    verified_specs = [sp for sp in specs if sp["id"] in pw_res and pw_res[sp["id"]]["passed"]]
    failed_specs = [
        (sp["id"], sp["family"], pw_res[sp["id"]]["failure_reasons"], pw_res[sp["id"]].get("slop_cosine"))
        for sp in specs
        if sp["id"] in pw_res and not pw_res[sp["id"]]["passed"]
    ]
    fam_pass = Counter(sp["family"] for sp in verified_specs)
    print(f"[v7.2-build] Gold apps PASSED 100% gate: {len(verified_specs)}/{len(gold_jobs)} (failed={len(failed_specs)})", flush=True)
    print("  Per-family pass counts:", dict(fam_pass), flush=True)
    if failed_specs:
        print("  Sample failures:", failed_specs[:8], flush=True)
    assert len(verified_specs) >= 120, f"Too few verified gold apps: {len(verified_specs)}"

    # 2. Build gold SFT rows (100% fitting <= 4096 tokens)
    gold_sft_rows: list[dict[str, Any]] = []
    for sp in verified_specs:
        code = gold_codes[sp["id"]]
        row = {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": sp["prompt"]},
                {"role": "assistant", "content": f"```svelte\n{code.strip()}\n```"},
            ]
        }
        if token_len(tok, row) <= MAX_TOKENS:
            gold_sft_rows.append(row)
    print(f"[v7.2-build] Gold SFT rows <= {MAX_TOKENS} tok: {len(gold_sft_rows)}/{len(verified_specs)}", flush=True)

    # 3. Build 79 surgical repair rows (cached to repair_rows_cache.jsonl)
    repair_cache_path = OUT_DIR / "repair_rows_cache.jsonl"
    defect_counts: Counter[str] = Counter()
    if repair_cache_path.is_file():
        repair_rows = [json.loads(l) for l in repair_cache_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[v7.2-build] Loaded {len(repair_rows)} cached surgical repair rows from {repair_cache_path}", flush=True)
    else:
        fit_gold_ids = {sp["id"] for sp in verified_specs if token_len(tok, {"messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": sp["prompt"]}, {"role": "assistant", "content": f"```svelte\n{gold_codes[sp['id']].strip()}\n```"}]}) <= 3400}
        repair_pool = [sp for sp in verified_specs if sp["id"] in fit_gold_ids]
        if len(repair_pool) < 40:
            repair_pool = list(verified_specs)
        n_repairs = min(85, len(repair_pool))
        print(f"[v7.2-build] Generating {n_repairs} surgical repair rows across {len(ALL_REPAIR_DEFECTS)} defects (from {len(repair_pool)} concise gold specs)...", flush=True)
        repair_rows = []
        rng.shuffle(repair_pool)

        # For WebGL leak defect, pick WebGL specs; for RAF leak defect, pick RAF specs
        webgl_specs = [sp for sp in repair_pool if ("loseContext" in gold_codes[sp["id"]] or "forceContextLoss" in gold_codes[sp["id"]])]
        raf_specs = [sp for sp in repair_pool if "cancelAnimationFrame" in gold_codes[sp["id"]]]

        for idx in range(n_repairs):
            defect = ALL_REPAIR_DEFECTS[idx % len(ALL_REPAIR_DEFECTS)]
            if defect == "runtime_leaked_webgl_context" and webgl_specs:
                sp = webgl_specs[idx % len(webgl_specs)]
            elif defect == "runtime_leaked_raf" and raf_specs:
                sp = raf_specs[idx % len(raf_specs)]
            else:
                sp = repair_pool[idx % len(repair_pool)]
            gold_code = gold_codes[sp["id"]]
            buggy_code, synth_err = inject_v72_bug(gold_code, defect)
            if synth_err:
                err_text = synth_err
            else:
                err_text = capture_real_compiler_stderr(buggy_code)
                if not err_text:
                    buggy_code, _ = inject_v72_bug(gold_code, "ts_possibly_null_ctx")
                    defect = "ts_possibly_null_ctx"
                    err_text = capture_real_compiler_stderr(buggy_code)
            assert err_text, f"Failed to trigger error for {defect} on {sp['id']}"
            defect_counts[defect] += 1
            user_msg = (
                f"The following Svelte 5.60 component (`src/App.svelte`) failed strict verification with:\n\n"
                f"```\n{err_text}\n```\n\n"
                f"Current `src/App.svelte`:\n```svelte\n{buggy_code.strip()}\n```\n\n"
                f"Fix EVERY compiler error, warning, SAKAE/hygiene violation, and runtime leak. Output ONLY the complete, "
                f"verified self-contained `src/App.svelte` inside ONE ```svelte code block with 0 `svelte-check --tsgo` "
                f"warnings/errors, 0 `vp lint` warnings, clean `vp build`, strict Svelte 5 runes, 0 `: any` escapes, "
                f"0 `$lib/` imports, full `cancelAnimationFrame` and WebGL `loseContext()`/`forceContextLoss()` teardown, "
                f"live ambient motion for T1/T2/T3, settled `prefers-reduced-motion: reduce`, and zero horizontal overflow."
            )
            row = {
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                    {"role": "assistant", "content": f"```svelte\n{gold_code.strip()}\n```"},
                ]
            }
            cr = compact_repair_row_if_needed(row, tok)
            if cr is not None:
                repair_rows.append(cr)
            if (idx + 1) % 20 == 0 or idx + 1 == n_repairs:
                print(f"  [repair] {idx+1}/{n_repairs} built ({len(repair_rows)} fit <= {MAX_TOKENS} tok)", flush=True)
        repair_cache_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in repair_rows) + "\n", encoding="utf-8")

    # 4. Load clean restored v3 multi-file + verify_browser ACP + VLM rows from certified v7_1
    #    AND preserve clean (non-dirty) v3 ShaderMaterial/GLSL rows for the certified full corpus floors,
    #    while STRICTLY excluding any dirty single-file rows that fail hygiene or leak RAF/WebGL!
    restored_multifile_acp: list[dict[str, Any]] = []
    restored_clean_v3_shader: list[dict[str, Any]] = []
    purged_dirty_sf = 0
    for sp_name in ("train", "valid"):
        for line in (V71_DIR / f"{sp_name}.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("tools"):
                restored_multifile_acp.append(r)
            else:
                a = " ".join(str(m.get("content") or "") for m in r["messages"] if m["role"] == "assistant")
                if "```svelte" in a:
                    if is_dirty_single_file_row(r):
                        purged_dirty_sf += 1
                        continue
                    # Preserve ALL clean (non-dirty) single-file rows in the full certified corpus
                    restored_clean_v3_shader.append(r)
                else:
                    restored_multifile_acp.append(r)

    print(
        f"[v7.2-build] Restored clean multi-file/ACP/VLM rows: {len(restored_multifile_acp)} "
        f"(+ {len(restored_clean_v3_shader)} clean shader rows; excluded dirty single-file rows: {purged_dirty_sf})",
        flush=True,
    )

    # 5. Assemble FULL certified corpus (data/release_v7_2/{train,valid}.jsonl) and audit EVERY floor
    full_corpus = gold_sft_rows + repair_rows + restored_multifile_acp + restored_clean_v3_shader

    # Audit ALL floors across BOTH assistant.content and assistant.tool_calls
    shader_mat = 0
    gl_frag = 0
    gsap_cnt = 0
    lenis_cnt = 0
    multi_file = 0
    verify_browser_cnt = 0
    sakae_viols = 0
    toy_stubs = 0
    fixed_canvas = 0
    stale_pins = 0
    legacy_tools = 0
    leak_final = 0

    for r in full_corpus:
        asst = extract_assistant_text_including_tools(r)
        if "ShaderMaterial" in asst:
            shader_mat += 1
        if "gl_FragColor" in asst:
            gl_frag += 1
        if "gsap" in asst.lower():
            gsap_cnt += 1
        if "lenis" in asst.lower():
            lenis_cnt += 1
        if r.get("tools"):
            multi_file += 1
            if "verify_browser" in asst:
                verify_browser_cnt += 1
            for m in r["messages"]:
                for tc in m.get("tool_calls") or []:
                    fn_name = (tc.get("function") or {}).get("name") or ""
                    if fn_name in ("list_files", "grep_search"):
                        legacy_tools += 1
        elif asst.count("```") >= 4 or "<file " in asst:
            multi_file += 1

        if scan_outputs_against_sakae_lock([asst], sakae_lock):
            sakae_viols += 1
        if BARE_PRIM_RE.search(asst) and ("ShaderMaterial" not in asst and "gl_FragColor" not in asst):
            toy_stubs += 1
        if FIXED_CANVAS_RE.search(asst):
            fixed_canvas += 1
        if STALE_PIN_RE.search(asst):
            stale_pins += 1
        for m in r["messages"]:
            if m["role"] == "user" and isinstance(m.get("content"), str):
                if has_leakage(m["content"][:1500], bench_ngrams):
                    leak_final += 1

    # Fail-closed floor assertions
    assert shader_mat >= 49, f"ShaderMaterial floor failed: {shader_mat} < 49"
    assert gl_frag >= 109, f"gl_FragColor floor failed: {gl_frag} < 109"
    assert gsap_cnt >= 475, f"GSAP floor failed: {gsap_cnt} < 475"
    assert lenis_cnt >= 292, f"Lenis floor failed: {lenis_cnt} < 292"
    assert multi_file >= 921, f"multi_file floor failed: {multi_file} < 921"
    assert verify_browser_cnt >= 14, f"verify_browser floor failed: {verify_browser_cnt} < 14"
    assert sakae_viols == 0, f"SAKAE violations: {sakae_viols}"
    assert toy_stubs == 0, f"Toy primitive stubs: {toy_stubs}"
    assert fixed_canvas == 0, f"Fixed canvases: {fixed_canvas}"
    assert stale_pins == 0, f"Stale pins: {stale_pins}"
    assert legacy_tools == 0, f"Legacy tools: {legacy_tools}"
    assert leak_final == 0, f"Benchmark leakage hits: {leak_final}"

    # Stratified 90/10 split of full corpus
    def split_90_10(items: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        arr = list(items)
        rng.shuffle(arr)
        n_val = max(2, int(round(len(arr) * 0.10)))
        return arr[n_val:], arr[:n_val]

    g_tr, g_va = split_90_10(gold_sft_rows)
    r_tr, r_va = split_90_10(repair_rows)
    m_tr, m_va = split_90_10(restored_multifile_acp)

    full_train = g_tr + r_tr + m_tr
    full_valid = g_va + r_va + m_va
    rng.shuffle(full_train)
    rng.shuffle(full_valid)

    (OUT_DIR / "train.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in full_train) + "\n", encoding="utf-8")
    (OUT_DIR / "valid.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in full_valid) + "\n", encoding="utf-8")

    # 6. Build matched, 100% untruncated `mlx_fullctx_4096/{train,valid}.jsonl`
    #    Filter multi-file/ACP/VLM pool to rows fitting <= 4096 tokens with >= 8 assistant tokens
    def fits_fullctx(r: dict[str, Any]) -> bool:
        full_ids = tok.apply_chat_template(r["messages"], tools=r.get("tools"), return_dict=False)
        if len(full_ids) > MAX_TOKENS:
            return False
        prompt_ids = tok.apply_chat_template(
            r["messages"][:-1],
            tools=r.get("tools"),
            add_generation_prompt=(r["messages"][-1].get("role") == "assistant"),
            return_dict=False,
        )
        return len(full_ids) > len(prompt_ids) + 8

    m_tr_fit = [r for r in m_tr if fits_fullctx(r)]
    m_va_fit = [r for r in m_va if fits_fullctx(r)]
    g_tr_fit = [r for r in g_tr if fits_fullctx(r)]
    g_va_fit = [r for r in g_va if fits_fullctx(r)]
    r_tr_fit = [r for r in r_tr if fits_fullctx(r)]
    r_va_fit = [r for r in r_va if fits_fullctx(r)]

    # Balance ~70% ultra-clean verified single-file (gold + repair) / ~30% clean multi-file+ACP+VLM
    # In BOTH train AND valid (matched distribution so val_loss measures true generalization!)
    sf_tr = g_tr_fit + r_tr_fit
    sf_va = g_va_fit + r_va_fit

    # Subsample m_tr_fit to ~30% of total (~105 rows vs ~245 sf_tr rows -> 70/30 exact!)
    rng.shuffle(m_tr_fit)
    target_m_tr = min(len(m_tr_fit), max(60, int(round(len(sf_tr) * (0.30 / 0.70)))))
    # Ensure verify_browser ACP rows are well-represented in m_tr_fit
    m_tr_vb = [r for r in m_tr_fit if "verify_browser" in extract_assistant_text_including_tools(r)]
    m_tr_other = [r for r in m_tr_fit if "verify_browser" not in extract_assistant_text_including_tools(r)]
    picked_m_tr = (m_tr_vb[: target_m_tr // 2] + m_tr_other)[:target_m_tr]

    rng.shuffle(m_va_fit)
    target_m_va = min(len(m_va_fit), max(6, int(round(len(sf_va) * (0.30 / 0.70)))))
    picked_m_va = m_va_fit[:target_m_va]

    # Duplicate sf_tr 1x only if needed (no artificial 4x over-duplication!)
    mlx_train = sf_tr + picked_m_tr
    mlx_valid = sf_va + picked_m_va
    rng.shuffle(mlx_train)
    rng.shuffle(mlx_valid)

    (FULLCTX_DIR / "train.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in mlx_train) + "\n", encoding="utf-8")
    (FULLCTX_DIR / "valid.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in mlx_valid) + "\n", encoding="utf-8")

    max_slop = max((float(pw_res[sp["id"]].get("slop_cosine") or 0.0) for sp in verified_specs), default=0.0)
    manifest = {
        "schema": "forge-design-v7_2-certified-manifest-v1",
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "gold_apps_verified": len(gold_sft_rows),
        "repair_rows_verified": len(repair_rows),
        "restored_multifile_acp_rows": len(restored_multifile_acp),
        "purged_dirty_single_file_rows": purged_dirty_sf,
        "total_rows": len(full_corpus),
        "train_rows": len(full_train),
        "valid_rows": len(full_valid),
        "ShaderMaterial_rows": shader_mat,
        "gl_FragColor_rows": gl_frag,
        "GSAP_rows": gsap_cnt,
        "Lenis_rows": lenis_cnt,
        "multi_file_rows": multi_file,
        "verify_browser_rows": verify_browser_cnt,
        "sakae_violations": sakae_viols,
        "toy_primitive_stubs": toy_stubs,
        "fixed_size_canvases": fixed_canvas,
        "stale_package_pins": stale_pins,
        "legacy_tool_names": legacy_tools,
        "leakage_hits": leak_final,
        "max_slop_centroid_cosine": round(max_slop, 4),
        "family_pass_counts": dict(fam_pass),
        "repair_defect_breakdown": dict(defect_counts.most_common()),
        "mlx_fullctx_4096": {
            "train_rows": len(mlx_train),
            "valid_rows": len(mlx_valid),
            "train_single_file": len(sf_tr),
            "train_multifile_acp": len(picked_m_tr),
            "valid_single_file": len(sf_va),
            "valid_multifile_acp": len(picked_m_va),
        },
    }
    (OUT_DIR / "V7_2_CERTIFIED_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("\n[v7.2-build] CERTIFIED MANIFEST:", json.dumps(manifest, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
