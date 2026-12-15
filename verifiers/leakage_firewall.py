#!/usr/bin/env python3
"""Forge-Design-27B 6-Gram Jaccard & Arena Entity Leakage Firewall.

Ensures zero prompt/content/entity leakage against:
  1. Frozen `evals/arena_briefs_20.jsonl` (both 6-gram Jaccard AND fail-closed entity/brand blocklist)
  2. All 13 frozen `forge-27b-v1` benchmarks (read-only)
  3. Intra-lane near-duplicate clones (> 0.78 Jaccard)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

WORD_RE = re.compile(r"[a-z0-9]+")

# Fail-closed held-out Arena brand & domain entities (never permitted in synthetic training rows)
ARENA_FORBIDDEN_ENTITIES: tuple[str, ...] = (
    "calibre 41",
    "kunsthalle limmat",
    "tallinn energy",
    "kurotani paper",
    "veloce-x",
    "barro vivo",
    "kinetik form",
    "north sea wave-buoy",
    "north sea buoy",
    "maison sorel",
    "lisbon independent art book",
    "klangwerk modular",
    "studio brera",
    "verona roastery",
    "vienna 35mm film restoration",
    "vienna film restoration",
    "oaxaca stoneware",
    "biel mechanical horology",
    "watchmaker in biel",
    # Held-out canary_10.jsonl brand & workshop entities (zero leakage permitted)
    "solberg & son",
    "solberg",
    "steiermark klangwerk",
    "vestland hydrography",
    "scheldt woolworks",
    "tsukamoto kiln",
    "isar anamorphic optics",
    "maasvlakte dispatch",
    "krafla borehole observatory",
    "rheinische druckerei",
    "gotthard energy storage",
)


def word_ngrams(text: str, n: int = 6) -> set[tuple[str, ...]]:
    words = WORD_RE.findall(text.lower())
    if len(words) < n:
        return {tuple(words)} if words else set()
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def jaccard(a: set[Any], b: set[Any]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / float(len(a | b))


def prompt_text(row: dict[str, Any]) -> str:
    for key in ("prompt", "instruction"):
        if isinstance(row.get(key), str):
            return row[key]
    chunks = []
    for message in row.get("prompt_messages", row.get("messages", [])):
        if message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str):
            chunks.append(content.split("</turn_context>")[-1].strip())
        elif isinstance(content, list):
            chunks.extend(part["text"] for part in content if part.get("type") == "text")
    return "\n".join(chunks)


class LeakageFirewall:
    def __init__(
        self,
        benchmark_paths: list[Path],
        n: int = 6,
        benchmark_fail_threshold: float = 0.55,
        intra_clone_threshold: float = 0.78,
        forbidden_entities: tuple[str, ...] = ARENA_FORBIDDEN_ENTITIES,
    ):
        self.n = n
        self.benchmark_fail_threshold = benchmark_fail_threshold
        self.intra_clone_threshold = intra_clone_threshold
        entities = {e.lower() for e in forbidden_entities}
        self.benchmark_sets: list[tuple[str, set[tuple[str, ...]]]] = []
        self.benchmark_prompts: list[tuple[str, set[tuple[str, ...]]]] = []
        self.benchmark_files: dict[str, int] = {}
        self.missing_benchmark_paths: list[str] = []
        for p in benchmark_paths:
            if not p.is_file():
                self.missing_benchmark_paths.append(str(p))
                continue
            lines = p.read_text(encoding="utf-8").splitlines()
            self.benchmark_files[str(p)] = sum(bool(line.strip()) for line in lines)
            for idx, line in enumerate(lines, start=1):
                if not line.strip():
                    continue
                row = json.loads(line)
                label = f"{p.name}:{idx}"
                self.benchmark_sets.append((label, word_ngrams(line, n)))
                self.benchmark_prompts.append((label, word_ngrams(prompt_text(row), n)))
                if isinstance(row.get("entity"), str) and row["entity"].strip():
                    entities.add(row["entity"].strip().lower())
        self.forbidden_entities = tuple(sorted(entities))

    def check_corpus(self, rows: list[dict[str, Any]], check_intra_clones: bool = True) -> dict[str, Any]:
        leaks: list[dict[str, Any]] = []
        entity_leaks: list[dict[str, Any]] = []
        clones: list[dict[str, Any]] = []
        seen: list[tuple[str, set[tuple[str, ...]]]] = []

        for idx, row in enumerate(rows):
            rid = str(row.get("id", row.get("brief_id", f"row_{idx}")))
            text = json.dumps(row, ensure_ascii=False)
            text_lc = text.lower()
            ng = word_ngrams(text, self.n)
            user_ng = word_ngrams(prompt_text(row), self.n)

            for ent in self.forbidden_entities:
                if ent in text_lc:
                    entity_leaks.append({"row_id": rid, "entity": ent})
                    break

            for (b_id, b_ng), (_, b_prompt) in zip(self.benchmark_sets, self.benchmark_prompts, strict=True):
                sim = max(jaccard(ng, b_ng), jaccard(user_ng, b_prompt))
                if sim >= self.benchmark_fail_threshold:
                    leaks.append({"row_id": rid, "benchmark": b_id, "jaccard": round(sim, 4)})
                    break

            if check_intra_clones:
                for prev_id, prev_ng in seen:
                    sim = jaccard(ng, prev_ng)
                    if sim >= self.intra_clone_threshold:
                        clones.append({"row_id": rid, "duplicate_of": prev_id, "jaccard": round(sim, 4)})
                        break
                seen.append((rid, ng))

        return {
            "passed": not (leaks or entity_leaks or clones or self.missing_benchmark_paths),
            "missing_benchmark_paths": self.missing_benchmark_paths,
            "benchmark_entries_loaded": len(self.benchmark_sets),
            "rows_checked": len(rows),
            "leaks": leaks,
            "entity_leaks": entity_leaks,
            "clones": clones,
        }
