#!/usr/bin/env python3
"""Work through complete SvelteKit projects in isolated scratch directories."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from stage_wave5 import ROOT, read_rows, trajectory_files

SANDBOX_NODE_MODULES = ROOT / "sandbox_v2/node_modules"


def safe_path(name: str) -> PurePosixPath:
    relative = PurePosixPath(name)
    if not relative.parts or relative.is_absolute() or ".." in relative.parts or "\\" in name:
        raise ValueError(f"Invalid project path: {name!r}")
    if relative.parts[0] in ("node_modules", ".git", ".svelte-kit"):
        raise ValueError(f"Project cannot supply reserved path: {name!r}")
    return relative


def run_command(project: Path, command: list[str], timeout: int = 60) -> dict:
    try:
        result = subprocess.run(command, cwd=project, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"command": command, "returncode": None, "diagnostics": str(error)}
    return {"command": command, "returncode": result.returncode,
            "diagnostics": (result.stdout + result.stderr).strip()[-5000:]}


def verify_static(row: dict, dependencies: Path, cached_diagnostic: bool) -> dict:
    files = trajectory_files(row["messages"])
    source_sha = hashlib.sha256(json.dumps(files, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    package = json.loads(files["package.json"])
    expected = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
    versions = {}
    for name in expected:
        metadata = dependencies / name / "package.json"
        versions[name] = json.loads(metadata.read_text())["version"] if metadata.is_file() else None
    missing = sorted(name for name, version in versions.items() if version is None)
    mismatches = {name: {"expected": pin, "installed": versions[name]} for name, pin in expected.items()
                  if re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.-]+)?", pin) and versions[name] != pin}
    result = {"id": row["id"], "source_sha256": source_sha, "installed_versions": versions,
              "missing_dependencies": missing, "pin_mismatches": mismatches, "static_commands": {}}
    if (missing or mismatches) and not cached_diagnostic:
        return dict(result, status="blocked_dependencies")

    with tempfile.TemporaryDirectory(prefix="forge-kit-check-") as directory:
        project = Path(directory)
        cloned = subprocess.run(["cp", "-cR", str(dependencies), str(project / "node_modules")], capture_output=True)
        if cloned.returncode != 0:
            return dict(result, status="dependency_clone_failed", diagnostics=cloned.stderr.decode(errors="replace"))
        for name, contents in files.items():
            target = project / safe_path(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(contents, encoding="utf-8")

        if cached_diagnostic and versions.get("@sveltejs/adapter-static") is None:
            config = project / "vite.config.ts"
            text = config.read_text(encoding="utf-8")
            config.write_text(text.replace("import adapter from '@sveltejs/adapter-static';\n", "")
                              .replace("adapter: adapter({ fallback: '200.html' }), ", ""), encoding="utf-8")
            result["diagnostic_source_adjustment"] = "Removed unavailable deployment adapter in scratch only"

        bin_dir = project / "node_modules/.bin"
        def bin_path(name: str) -> str:
            return str(bin_dir / name)

        commands = [
            ("sync", [bin_path("svelte-kit"), "sync"]),
            ("check", [bin_path("svelte-check"), *([] if cached_diagnostic else ["--tsgo"]), "--threshold", "warning"]),
            ("lint", [bin_path("vp"), "lint", "--deny-warnings", "src"]),
            ("build", [bin_path("vite" if cached_diagnostic else "vp"), "build"]),
        ]
        for name, command in commands:
            result["static_commands"][name] = run_command(project, command)
            if name == "sync" and result["static_commands"][name]["returncode"] != 0:
                break
    all_succeeded = len(result["static_commands"]) == len(commands) and all(
        step["returncode"] == 0 for step in result["static_commands"].values())
    return dict(result, status=("diagnostic_static_pass" if cached_diagnostic else "static_pass_pending_browser")
                if all_succeeded else "static_failed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dependencies", type=Path, default=SANDBOX_NODE_MODULES)
    parser.add_argument("--cached-diagnostic", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    rows = read_rows(args.input)
    if not rows:
        parser.error("Input must contain at least one project row")
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda row: verify_static(row, args.dependencies.resolve(), args.cached_diagnostic), rows))
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({status: sum(r["status"] == status for r in results) for status in sorted({r["status"] for r in results})}))
    passing = "diagnostic_static_pass" if args.cached_diagnostic else "static_pass_pending_browser"
    return 0 if all(row["status"] == passing for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
