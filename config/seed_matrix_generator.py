#!/usr/bin/env python3
"""Stratified 6-Axis Anti-Collapse Brief Generator for Forge-Design-27B.

Samples unique (world, tier, topology, domain, library_slice, interaction_mode)
tuples without replacement so synthetic training data cannot collapse onto
repetitive layouts, dark-only palettes, or generic AI SaaS brand clichés.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path
from typing import Any

ROOT = Path("/Users/billyribeiro/forge-design-27b")
WORLDS_PATH = ROOT / "config" / "aesthetic_worlds_30.json"
TOPOLOGIES_PATH = ROOT / "config" / "layout_topologies_18.json"
TIERS_PATH = ROOT / "config" / "library_tiers.json"

GROUNDED_DOMAINS = [
    ("Glashutte Barometer Works", "precision mechanical aneroid barometers and tide clocks"),
    ("Mashiko Ash-Glaze Pottery", "traditional climbing-kiln stoneware workshop in Tochigi"),
    ("Baltic Icebreaker Routing", "winter sea-ice thickness and shipping lane telemetry"),
    ("Ghent Tape-Echo Workshop", "hand-wired magnetic tape delay and spring reverb studio"),
    ("Vesterbro Vinyl Press", "short-run audiophile vinyl pressing plant and mastering house"),
    ("Alpen Architectural Salvage", "cataloged mid-century stone, timber, and brass salvage archive"),
    ("Sapporo Botanical Herbarium", "digitized alpine flora field monograph and specimen index"),
    ("Trieste Cacao & Spice Mill", "single-estate stone-ground cacao nibs and roast profiling"),
    ("Gothenburg Tram Dispatch", "real-time streetcar and ferry headway operations console"),
    ("Kobe Precision Acoustics", "anechoic chamber testing lab and studio monitor maker"),
    ("Lyon Jacquard Looms", "bespoke architectural textile weaver and swatch archive"),
    ("Reykjavik Geothermal Grid", "district heating wellhead flow and turbine telemetry desk"),
    ("Genoa Letterpress Foundry", "variable display typeface foundry and specimen bookstore"),
    ("Bergen Marine Acoustics", "underwater hydrophone migration map and spectrogram lab"),
    ("Antwerp Optical Lenses", "cinema anamorphic prime lens workshop and rental house"),
    ("Kyoto Indigo Dyeworks", "natural sukumo fermentation dye house and textile journal"),
    ("Turin Industrial Furniture", "tubular steel and basalt contract furniture studio"),
    ("Bristol Independent Press", "small-batch architecture and photography book publisher"),
    ("Basel Biometric Diagnostics", "clinical wearable ECG waveform and clinician review portal"),
    ("Montreal Spatial Audio", "3D ambisonic sound design studio and reel archive"),
    ("Rotterdam Bulk Freight Desk", "real-time dry-bulk charter index and port berth clearing"),
    ("Helsinki Timber Architecture", "cross-laminated timber bridge and pavilion engineering firm"),
    ("Porto Ceramic Tiles", "hand-glazed architectural azulejo studio and pattern configurator"),
    ("Bologna Nitrate Print Vault", "silent-era archival print catalog and photochemical conservation"),
]

MOTION_TIERS = ["T0", "T1", "T2", "T3"]
TIER_WEIGHTS = [0.21, 0.35, 0.30, 0.14]

INTERACTION_MODES = ["agentic_tool_loop", "single_shot", "plan_mode_readonly"]
INTERACTION_WEIGHTS = [0.60, 0.30, 0.10]


def generate_briefs(count: int, seed: int = 20261129, lane: str = "D1") -> list[dict[str, Any]]:
    rng = random.Random(seed)
    worlds = json.loads(WORLDS_PATH.read_text())["worlds"]
    topologies = json.loads(TOPOLOGIES_PATH.read_text())["topologies"]
    lib_cfg = json.loads(TIERS_PATH.read_text())
    tier_a = lib_cfg["tier_a_core"]
    tier_b = lib_cfg["tier_b_interop"]

    light_worlds = [w for w in worlds if w["mode"] == "light"]
    dark_worlds = [w for w in worlds if w["mode"] == "dark"]

    seen_keys: set[str] = set()
    briefs: list[dict[str, Any]] = []

    for idx in range(count):
        # Enforce strict 50/50 Light/Dark alternation across sampled briefs
        pool = light_worlds if idx % 2 == 0 else dark_worlds
        for _attempt in range(64):
            world = rng.choice(pool)
            topo = rng.choice(topologies)
            domain_name, domain_desc = rng.choice(GROUNDED_DOMAINS)
            m_tier = rng.choices(MOTION_TIERS, weights=TIER_WEIGHTS, k=1)[0]
            # Respect world defaults when possible while keeping tier diversity
            if m_tier == "T3" and world["id"] in {"W09_clinical_biometric", "W12_institutional_daylight_desk", "W19_institutional_night_desk"}:
                m_tier = "T0"
            use_tier_a = rng.random() < lib_cfg["tier_a_core_weight"]
            lib_slice = rng.choice(tier_a if use_tier_a else tier_b)
            mode = rng.choices(INTERACTION_MODES, weights=INTERACTION_WEIGHTS, k=1)[0]
            sig = f"{world['id']}|{topo['id']}|{domain_name}|{m_tier}|{lib_slice['id']}"
            if sig not in seen_keys:
                seen_keys.add(sig)
                break
        brief_hash = hashlib.sha256(f"{lane}:{idx}:{sig}".encode()).hexdigest()[:12]
        briefs.append({
            "brief_id": f"{lane.lower()}_{idx:04d}_{brief_hash}",
            "lane": lane,
            "mode": world["mode"],
            "aesthetic_world": world["id"],
            "aesthetic_label": world["label"],
            "palette": {
                "bg": world["bg_oklch"],
                "surface": world["surface_oklch"],
                "ink": world["ink_oklch"],
                "accent": world["accent_oklch"],
            },
            "fonts": {
                "display": world["display_font"],
                "body": world["body_font"],
                "mono": world["mono_font"],
            },
            "world_policy": {
                "allow_blur": world["allow_blur"],
                "max_radius_rem": world["max_radius_rem"],
            },
            "motion_tier": m_tier,
            "layout_topology": topo["id"],
            "layout_name": topo["name"],
            "domain_name": domain_name,
            "domain_description": domain_desc,
            "library_tier": "tier_a_core" if use_tier_a else "tier_b_interop",
            "library_slice": lib_slice["id"],
            "packages": lib_slice["packages"],
            "interaction_mode": mode,
        })
    return briefs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=20)
    ap.add_argument("--lane", default="D1")
    ap.add_argument("--seed", type=int, default=20261129)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    briefs = generate_briefs(args.count, seed=args.seed, lane=args.lane)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w") as f:
            for b in briefs:
                f.write(json.dumps(b, ensure_ascii=False) + "\n")
    else:
        print(json.dumps(briefs[:3], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
