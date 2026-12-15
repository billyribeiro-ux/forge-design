#!/usr/bin/env python3
"""Clean Dec 10, 2026 version & Svelte 5.60.2 legacy stragglers across v9 staging pools.

Transforms:
  1. ">=26.14.0" -> ">=26.15.0" (Node 26.15.0 Lithium LTS, Dec 7 2026)
  2. "vite-plus-core@8.4.1" -> "vite-plus-core@8.4.2"
  3. 4 legacy `use:action` DOM-ref helpers -> idiomatic Svelte 5.60 `{@attach fn(arg)}` factories
  4. Legacy `class:name={expr}` / `class:name` directives -> Svelte 5.60 clsx array syntax `class={[...]}`
Verifies 100% of modified `.svelte` files with real `@sveltejs/mcp` `svelte-autofixer` (0 issues).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
DATA_V9_DIR = REPO_ROOT / "data" / "release_v9"
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"

sys.path.insert(0, str(REPO_ROOT / "pipeline" / "v9"))
from common import extract_files_from_row  # noqa: E402


def _read_balanced_brace(s: str, open_pos: int) -> int:
    """Return index of matching `}` for `{` at `open_pos`, or -1."""
    depth = 0
    in_str: str | None = None
    esc = False
    for i in range(open_pos, len(s)):
        ch = s[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == in_str:
                in_str = None
            continue
        if ch in ("'", '"', "`"):
            in_str = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _find_tag_end(s: str, start: int) -> int:
    """Find closing `>` of an HTML/Svelte opening tag starting at `<` (respecting `{...}` and quotes)."""
    brace = 0
    in_str: str | None = None
    esc = False
    for i in range(start + 1, len(s)):
        ch = s[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == in_str:
                in_str = None
            continue
        if ch in ("'", '"', "`"):
            in_str = ch
        elif ch == "{":
            brace += 1
        elif ch == "}":
            if brace > 0:
                brace -= 1
        elif ch == ">" and brace == 0:
            return i
    return -1


def _rewrite_opening_tag(tag: str) -> str:
    """Rewrite `class:foo={expr}` / `class:foo` inside a single opening tag to `class={[...]}`."""
    if "class:" not in tag:
        return tag

    # Parse out all `class:name={expr}` or `class:name`
    directives: list[tuple[int, int, str, str]] = []
    i = 0
    while i < len(tag):
        m = re.search(r"\sclass:([A-Za-z_][A-Za-z0-9_-]*)", tag[i:])
        if not m:
            break
        abs_start = i + m.start()
        abs_end = i + m.end()
        cname = m.group(1)
        if abs_end < len(tag) and tag[abs_end] == "=":
            if abs_end + 1 < len(tag) and tag[abs_end + 1] == "{":
                close_b = _read_balanced_brace(tag, abs_end + 1)
                if close_b == -1:
                    return tag  # bail safely
                expr = tag[abs_end + 2 : close_b].strip()
                directives.append((abs_start, close_b + 1, cname, expr))
                i = close_b + 1
                continue
            return tag  # unexpected syntax, bail safely
        else:
            # shorthand `class:active` -> `active && 'active'`
            directives.append((abs_start, abs_end, cname, cname))
            i = abs_end

    if not directives:
        return tag

    # Build clsx parts for directives
    cond_parts: list[str] = []
    for _, _, cname, expr in directives:
        # Wrap complex expressions in parens if needed
        if re.search(r"[?:]|&&|\|\|", expr):
            cond_parts.append(f"({expr}) && '{cname}'")
        else:
            cond_parts.append(f"{expr} && '{cname}'")

    # Remove directives from tag (from right to left)
    cleaned = tag
    for st, en, _, _ in reversed(directives):
        cleaned = cleaned[:st] + cleaned[en:]

    # Now merge with existing `class="..."` or `class={...}` or add new `class={[...]}`
    # 1. Static `class="..."`
    m_static = re.search(r'(\s)class="([^"]*)"', cleaned)
    if m_static:
        base_cls = m_static.group(2).strip()
        parts = ([f"'{base_cls}'"] if base_cls else []) + cond_parts
        repl = f"{m_static.group(1)}class={{[{', '.join(parts)}]}}"
        return cleaned[: m_static.start()] + repl + cleaned[m_static.end() :]

    # 2. Static `class='...'`
    m_static_sq = re.search(r"(\s)class='([^']*)'", cleaned)
    if m_static_sq:
        base_cls = m_static_sq.group(2).strip()
        parts = ([f'"{base_cls}"'] if base_cls else []) + cond_parts
        repl = f"{m_static_sq.group(1)}class={{[{', '.join(parts)}]}}"
        return cleaned[: m_static_sq.start()] + repl + cleaned[m_static_sq.end() :]

    # 3. Dynamic `class={...}`
    m_dyn = re.search(r"(\s)class=\{", cleaned)
    if m_dyn:
        open_b = m_dyn.end() - 1
        close_b = _read_balanced_brace(cleaned, open_b)
        if close_b != -1:
            inner = cleaned[open_b + 1 : close_b].strip()
            if inner.startswith("[") and inner.endswith("]"):
                inner_items = inner[1:-1].strip()
                parts = ([inner_items] if inner_items else []) + cond_parts
            else:
                parts = [inner] + cond_parts
            repl = f"{m_dyn.group(1)}class={{[{', '.join(parts)}]}}"
            return cleaned[: m_dyn.start()] + repl + cleaned[close_b + 1 :]

    # 4. No existing class attribute — insert right before `/>` or `>`
    insert_expr = f" class={{[{', '.join(cond_parts)}]}}"
    if cleaned.endswith("/>"):
        return cleaned[:-2] + insert_expr + " />"
    return cleaned[:-1] + insert_expr + ">"


def convert_class_directives(text: str) -> str:
    if "class:" not in text:
        return text
    out: list[str] = []
    pos = 0
    n = len(text)
    while pos < n:
        idx = text.find("class:", pos)
        if idx == -1:
            out.append(text[pos:])
            break
        # Find enclosing opening tag `<tag ...>`
        lt = text.rfind("<", pos, idx)
        if lt == -1 or (lt + 1 < n and text[lt + 1] in ("/", "!", "?")):
            out.append(text[pos : idx + 6])
            pos = idx + 6
            continue
        gt = _find_tag_end(text, lt)
        if gt == -1 or gt < idx:
            out.append(text[pos : idx + 6])
            pos = idx + 6
            continue
        out.append(text[pos:lt])
        tag = text[lt : gt + 1]
        out.append(_rewrite_opening_tag(tag))
        pos = gt + 1
    return "".join(out)


def migrate_use_actions(text: str) -> str:
    """Migrate the 4 legacy DOM-ref `use:<fn>={arg}` helpers to Svelte 5.60 `{@attach fn(arg)}`."""
    if "use:" not in text:
        return text
    # Pattern:
    # function fnName(node: HTMLXElement, param: Type): { destroy: () => void } {
    #   <assign>;
    #   return {
    #     destroy: () => {
    #       <cleanup>;
    #     },
    #   };
    # }
    def_rx = re.compile(
        r"function\s+(attachLayer|bindStrip|bindPrism|bindGlyph)\s*\(\s*node:\s*(HTML\w+Element)\s*,\s*(\w+):\s*(string|number)\s*\):\s*\{\s*destroy:\s*\(\)\s*=>\s*void\s*\}\s*\{\n"
        r"([ \t]+)([^\n]+)\n"
        r"[ \t]+return\s*\{\n"
        r"[ \t]+destroy:\s*\(\)\s*=>\s*\{\n"
        r"[ \t]+([^\n]+)\n"
        r"[ \t]+\},\n"
        r"[ \t]+\};\n"
        r"([ \t]+)\}",
        re.MULTILINE,
    )

    def _repl_def(m: re.Match[str]) -> str:
        fn, el_t, pname, ptype, indent, set_stmt, del_stmt, close_indent = m.groups()
        return (
            f"function {fn}({pname}: {ptype}): (node: {el_t}) => () => void {{\n"
            f"{indent}return (node) => {{\n"
            f"{indent}  {set_stmt}\n"
            f"{indent}  return () => {{\n"
            f"{indent}    {del_stmt}\n"
            f"{indent}  }};\n"
            f"{indent}}};\n"
            f"{close_indent}}}"
        )

    text = def_rx.sub(_repl_def, text)
    text = re.sub(
        r"\buse:(attachLayer|bindStrip|bindPrism|bindGlyph)=\{([^}]+)\}",
        r"{@attach \1(\2)}",
        text,
    )
    return text


def clean_string(s: str) -> str:
    s = s.replace(">=26.14.0", ">=26.15.0")
    s = s.replace("vite-plus-core@8.4.1", "vite-plus-core@8.4.2")
    s = migrate_use_actions(s)
    s = convert_class_directives(s)
    return s


def clean_row(r: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    changed = False
    new_msgs = []
    for m in r.get("messages") or []:
        nm = dict(m)
        c = nm.get("content")
        if isinstance(c, str):
            nc = clean_string(c)
            if nc != c:
                nm["content"] = nc
                changed = True
        elif isinstance(c, list):
            new_parts = []
            for p in c:
                np = dict(p)
                if np.get("type") == "text" and isinstance(np.get("text"), str):
                    nt = clean_string(np["text"])
                    if nt != np["text"]:
                        np["text"] = nt
                        changed = True
                new_parts.append(np)
            nm["content"] = new_parts
        rc = nm.get("reasoning_content")
        if isinstance(rc, str):
            nrc = rc.replace(">=26.14.0", ">=26.15.0").replace("vite-plus-core@8.4.1", "vite-plus-core@8.4.2")
            if nrc != rc:
                nm["reasoning_content"] = nrc
                changed = True
        tcs = nm.get("tool_calls")
        if isinstance(tcs, list):
            new_tcs = []
            for tc in tcs:
                ntc = json.loads(json.dumps(tc))
                fn = ntc.get("function") or {}
                args = fn.get("arguments")
                if isinstance(args, str):
                    try:
                        parsed = json.loads(args)
                        if isinstance(parsed, dict):
                            d_changed = False
                            for k, v in list(parsed.items()):
                                if isinstance(v, str):
                                    nv = clean_string(v)
                                    if nv != v:
                                        parsed[k] = nv
                                        d_changed = True
                            if d_changed:
                                fn["arguments"] = json.dumps(parsed, ensure_ascii=False)
                                changed = True
                    except Exception:
                        nargs = clean_string(args)
                        if nargs != args:
                            fn["arguments"] = nargs
                            changed = True
                elif isinstance(args, dict):
                    for k, v in list(args.items()):
                        if isinstance(v, str):
                            nv = clean_string(v)
                            if nv != v:
                                args[k] = nv
                                changed = True
                new_tcs.append(ntc)
            nm["tool_calls"] = new_tcs
        new_msgs.append(nm)
    if changed:
        nr = dict(r)
        nr["messages"] = new_msgs
        return nr, True
    return r, False


def main() -> int:
    files = [DATA_V9_DIR / "stage1_salvaged.jsonl"] + sorted((DATA_V9_DIR / "staging").glob("*.jsonl"))
    total_modified = 0
    modified_rows: list[dict[str, Any]] = []

    for fp in files:
        if not fp.is_file():
            continue
        rows = [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines() if l.strip()]
        out_rows = []
        file_mod = 0
        for r in rows:
            nr, ch = clean_row(r)
            out_rows.append(nr)
            if ch:
                file_mod += 1
                total_modified += 1
                modified_rows.append(nr)
        if file_mod:
            fp.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in out_rows) + "\n", encoding="utf-8")
            print(f"[clean] {fp.name:36s} modified={file_mod}/{len(rows)}")

    print(f"[clean] Total modified rows across staging pools: {total_modified}")

    # Verify zero remaining stragglers across ALL staging pools
    rxs = {
        "node_26_14": re.compile(r">=26\.14\.0"),
        "vite_8_4_1": re.compile(r"vite-plus-core@8\.4\.1"),
        "use_action": re.compile(r"\buse:(?!enhance\b)[a-zA-Z_][\w]*"),
        "class_dir": re.compile(r"\bclass:[a-zA-Z_-]+"),
    }
    rem = {k: 0 for k in rxs}
    for fp in files:
        if not fp.is_file():
            continue
        txt = fp.read_text(encoding="utf-8")
        for k, rx in rxs.items():
            rem[k] += len(rx.findall(txt))
    print(f"[clean] Remaining straggler matches across ALL staging pools: {rem}")

    # Run real @sveltejs/mcp svelte-autofixer on every modified .svelte file
    items = []
    for r in modified_rows:
        fmap = extract_files_from_row(r)
        for rel, code in sorted(fmap.items()):
            if rel.endswith(".svelte") and len(code.strip()) > 30:
                items.append({"id": f"{r['id']}::{rel}", "filename": Path(rel).name, "code": code})
    if items:
        in_p = Path("/tmp/v9_clean_af_in.json")
        out_p = Path("/tmp/v9_clean_af_out.json")
        in_p.write_text(json.dumps(items), encoding="utf-8")
        cp = subprocess.run(
            [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_p), str(out_p)],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if cp.returncode != 0:
            print("AUTOFIXER ERROR:", cp.stderr[-500:])
            return 1
        rep = json.loads(out_p.read_text(encoding="utf-8"))
        in_p.unlink(missing_ok=True)
        out_p.unlink(missing_ok=True)
        res = rep.get("results", {})
        bad = [k for k, v in (res.items() if isinstance(res, dict) else []) if not v.get("ok")]
        print(f"[clean] Real @sveltejs/mcp svelte-autofixer on {len(items)} modified .svelte files: ok={len(items)-len(bad)}/{len(items)}, bad={len(bad)}")
        if bad:
            for bid in bad[:5]:
                print("  BAD:", bid, res[bid])
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
