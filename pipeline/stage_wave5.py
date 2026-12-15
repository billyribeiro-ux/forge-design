#!/usr/bin/env python3
"""Stage Wave 5 candidates and audit historical evidence without publishing training splits."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from build_greenfield_sveltekit_d7 import D7_STATIC_LAYOUT, D7_VITE_CONFIG, local_font_imports
from forge_tools_schema import wrap_single_shot_row
from design_hygiene_gate import CSS_BLOCKS, audit_files, important_outside_reduced_motion, stack_telemetry

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"```[^\n]*\n// ([^\n]+)\n(.*?)\n```", re.S)
WORLDS = {
    world["id"]: world
    for world in json.loads((ROOT / "config/aesthetic_worlds_30.json").read_text())["worlds"]
}


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def trajectory_files(messages: list[dict]) -> dict[str, str]:
    files: dict[str, str] = {}
    for message in messages:
        if message.get("role") != "assistant":
            continue
        for path, contents in FENCE.findall(message.get("content") or ""):
            files[path] = contents
        for call in message.get("tool_calls") or []:
            function = call["function"]
            args = function["arguments"]
            if isinstance(args, str):
                args = json.loads(args)
            if function["name"] == "write_file":
                files[args["path"]] = args["content"]
            if function["name"] == "edit_file" and args.get("path") in files:
                path = args["path"]
                search = args.get("search")
                if not search or files[path].count(search) != 1:
                    raise ValueError(f"Ambiguous edit for {path}")
                files[path] = files[path].replace(search, args["replace"], 1)
    return files


def repair_greenfield(row: dict) -> dict:
    files = trajectory_files(row["messages"])
    del files["svelte.config.js"]
    files["vite.config.ts"] = D7_VITE_CONFIG
    files["src/routes/+layout.ts"] = D7_STATIC_LAYOUT
    layout = files["src/routes/+layout.svelte"]
    world = WORLDS[row["meta"]["aesthetic_world"]]
    font_imports, font_dependencies = local_font_imports({
        role: world[f"{role}_font"] for role in ("display", "body", "mono")
    })
    layout = re.sub(r"^\s*<nav aria-label=\"Primary\"[^\n]*\n|^\s*nav(?: a)? \{[^\n]*\n", "\n", layout, flags=re.M)
    layout = layout.replace('<script lang="ts">\n', '<script lang="ts">\n' + font_imports, 1)
    if world["body_font"] in ("Instrument Serif", "Cormorant Garamond"):
        layout = layout.replace(world["body_font"] + " Variable", world["body_font"])
    files["src/routes/+layout.svelte"] = layout
    package = json.loads(files["package.json"])
    package["name"] = re.sub(r"[^a-z0-9]+", "-", package["name"].lower()).strip("-") or "studio"
    package["engines"] = {"node": ">=26.14.0"}
    package["scripts"]["dev"] = "vp dev"
    package["scripts"]["preview"] = "vp preview"
    package["scripts"]["build"] = "vp build"
    package["scripts"]["lint"] = "vp lint --deny-warnings src"
    page = files["src/routes/+page.svelte"]
    package["dependencies"] = {**font_dependencies, **({"gsap": "3.15.1"} if "from 'gsap'" in page else {})}
    package["devDependencies"].pop("oxlint", None)
    package["devDependencies"].update({
        "@sveltejs/adapter-static": "4.0.1", "@sveltejs/kit": "3.4.1",
        "@sveltejs/vite-plugin-svelte": "7.3.3", "@typescript/native": "npm:typescript@7.0.2",
        "svelte": "5.60.0", "svelte-check": "4.7.9", "typescript": "6.0.3",
        "vite": "npm:@voidzero-dev/vite-plus-core@8.4.0", "vite-plus": "1.9.0",
    })
    files["package.json"] = json.dumps(package, indent=2)
    tsconfig = json.loads(files["tsconfig.json"])
    tsconfig.update(extends="$app/tsconfig", include=["src", "vite.config.ts"])
    files["tsconfig.json"] = json.dumps(tsconfig, indent=2)
    prompt = row["messages"][0]["content"]
    prompt = (prompt.replace("3.4+", "3.4.1").replace("Svelte 5.59 ", "Svelte 5.60.0 ")
              .replace("typescript: ^7", "typescript 6.0.3 + @typescript/native 7.0.2").replace("./.svelte-kit/tsconfig.json", "$app/tsconfig")
              .replace("`svelte.config.js`, `vite.config.ts` (`sveltekit()`)",
                       "`vite.config.ts` with inline Kit options, `src/routes/+layout.ts` with prerendering"))
    reasoning = row["messages"][1].get("reasoning_content", "").replace("0px overflow 390px layout verified", "check for zero overflow at 390px")
    meta = {key: value for key, value in row["meta"].items() if key != "tsgo_enabled"}
    meta.update(verification_status="pending_full_project_verification", stack_telemetry=stack_telemetry(files))
    return wrap_single_shot_row(
        row["id"], row["lane"], row["category"], prompt, reasoning, files,
        "The scaffold places Kit and adapter options in the Vite plugin, with strict TypeScript and a prerendered route.",
        meta,
    )


def repair_plan(row: dict) -> dict:
    for message in row["messages"]:
        content = message.get("content")
        if isinstance(content, str):
            message["content"] = (
                content.replace("svelte.config.js", "vite.config.ts")
                .replace("(`0` warnings/errors, `0` Tailwind/Lucide/Svelte 4/`$lib/`).",
                         "(zero warnings and errors). Require `#lib/*` subpath imports, Svelte 5 runes, native CSS, and inline Kit configuration.")
            )
    return row


def inspect_drop(row: dict, receipts: dict[tuple[str, str], dict]) -> dict:
    meta = row["meta"]
    entry = receipts.get((meta["drop_id"], meta["drop_sha256"]))
    if not entry or not entry.get("promoted") or not entry.get("runtime") or entry.get("diversity", {}).get("passed") is not True:
        return {"id": row["id"], "status": "missing_exact_ingest_receipt"}
    hygiene = audit_files(trajectory_files(row["messages"]), meta["aesthetic_world"], meta["motion_tier"])
    if not hygiene["passed"]:
        return {"id": row["id"], "status": "requires_repair_and_reverification", "violations": hygiene["violations"]}
    return {"id": row["id"], "status": "exact_ingest_receipt_found", "stack_telemetry": hygiene["stack_telemetry"]}


def repair_drop_css(row: dict) -> dict | None:
    files = trajectory_files(row["messages"])
    changed = False
    for path, source in files.items():
        if not path.endswith(".css") or not important_outside_reduced_motion(source):
            continue
        cleaned = re.sub(r"#v2-harness-unmount\s*\{\s*z-index:\s*2147483647\s*!important\s*;?\s*}", "", source)
        cleaned = re.sub(r"\[hidden\]\s*\{\s*display:\s*none\s*!important\s*;?\s*}",
                         "body [hidden][hidden] { display: none; }", cleaned)
        if row["meta"]["drop_id"] == "kimi_22_biella_cashmere_pdp" and path.endswith("/atelier.css"):
            cleaned = cleaned.replace(".buy { width:", "button.buy { width:").replace("#fff8ec !important", "#fff8ec")
        if row["meta"]["drop_id"] == "kimi_40_milan_editorial_checkout_flow" and path.endswith("/checkout.css"):
            cleaned = cleaned.replace(".no-payment { font-size:10px!important; margin:20px 0 0!important; }",
                                      ".checkout-main .step-panel .no-payment { font-size:10px; margin:20px 0 0; }")
        if cleaned != source:
            files[path] = cleaned
            changed = True
    if not changed:
        return None
    hygiene = audit_files(files, row["meta"]["aesthetic_world"], row["meta"]["motion_tier"])
    prompt = row["messages"][0]["content"].replace("Build a verified studio", "Build a studio", 1)
    meta = {
        key: value for key, value in row["meta"].items()
        if key not in ("dinov2_slop_sim", "dinov2_intra_sim", "drop_sha256")
    }
    meta.update(source_drop_sha256=row["meta"]["drop_sha256"], stack_telemetry=hygiene["stack_telemetry"],
                verification_status="pending_reverification", hygiene_violations=hygiene["violations"])
    return wrap_single_shot_row(
        row["id"], row["lane"], row["category"], prompt, "", files,
        "The studio components and styles are provided below.", meta,
    )


def write_rows(path: Path, rows: list[dict]) -> str:
    data = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(data, encoding="utf-8")
    return hashlib.sha256(data.encode()).hexdigest()


def main() -> None:
    output = ROOT / "data" / "wave5_staging"
    output.mkdir(exist_ok=True)
    merged = [row for path in sorted((ROOT / "data/merged_sft").glob("*.jsonl")) for row in read_rows(path)]
    merged_ids = {row["id"] for row in merged}
    greenfield = [repair_greenfield(row) for row in merged if row.get("category") == "greenfield_sveltekit_ts7"]
    plans = [repair_plan(row) for row in merged if row.get("category") == "plan_mode_design_architecture"]
    drops = read_rows(ROOT / "lanes/studio_drops_promoted.jsonl")
    ingest = json.loads((ROOT / "inbox_studio_drops/_gallery/INGEST_RECEIPT.json").read_text())
    index = {(row["drop_id"], row["sha256"]): row for row in ingest["records"]}
    audits = [dict(inspect_drop(row, index), already_merged=row["id"] in merged_ids) for row in drops]
    css_repairs = [candidate for row in drops if (candidate := repair_drop_css(row)) is not None]
    promotion_candidates = [
        row for row, audit in zip(drops, audits, strict=True)
        if not audit["already_merged"] and audit["status"] == "exact_ingest_receipt_found"
    ]
    css_violations = {}
    unresolved_edits = []
    for row in merged:
        try:
            files = trajectory_files(row["messages"])
        except ValueError:
            unresolved_edits.append(row["id"])
            continue
        n = sum(len(important_outside_reduced_motion(block)) for name, source in files.items()
                for block in ([source] if name.endswith(".css") else CSS_BLOCKS.findall(source)))
        if n:
            css_violations[row["id"]] = n
    report = {
        "status": "staged",
        "published": False,
        "greenfield_candidates": len(greenfield),
        "plan_candidates": len(plans),
        "css_important_baseline": css_violations,
        "unresolved_edits": unresolved_edits,
        "studio_drops": len(drops),
        "studio_drops_already_merged": sum(record["already_merged"] for record in audits),
        "studio_drop_status_counts": dict(Counter(record["status"] for record in audits)),
        "studio_drop_css_repair_candidates": len(css_repairs),
        "studio_drop_promotion_candidates": len(promotion_candidates),
        "studio_drop_promotion_candidates_sha256": write_rows(output / "studio_drop_promotion_candidates.jsonl", promotion_candidates),
        "studio_drop_css_repairs_sha256": write_rows(output / "studio_drop_css_repair_candidates.jsonl", css_repairs),
        "studio_drop_audit": audits,
        "greenfield_sha256": write_rows(output / "greenfield_candidates.jsonl", greenfield),
        "plans_sha256": write_rows(output / "plan_candidates.jsonl", plans),
    }
    (ROOT / "WAVE5_STAGING_RECEIPT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "studio_drop_audit"}, indent=2))


if __name__ == "__main__":
    main()
