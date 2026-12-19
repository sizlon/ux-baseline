#!/usr/bin/env python3
"""형태 기준표 검사: 컴포넌트 부품의 kind 와 CSS 형태 토큰이 tokens/shape-standards.yaml 범위 안인지 본다.

validate.py 가 부른다. 단독 실행: python scripts/shape_check.py [<component id> …]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
STANDARDS = REPO / "tokens/shape-standards.yaml"
TOKENS_CSS = REPO / "tokens/build/tokens.css"

VAR = re.compile(r"var\(\s*--([a-z0-9-]+)")


def load_standards(path: Path = STANDARDS) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["kinds"]


def root_tokens(path: Path = TOKENS_CSS) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"(?m)^:root\s*\{([^}]*)\}", text)
    return dict(re.findall(r"--([a-z0-9-]+)\s*:\s*([^;]+);", m.group(1) if m else ""))


def token_px(name: str, vals: dict, depth: int = 0) -> float | None:
    v = vals.get(name)
    if v is None or depth > 10:
        return None
    v = v.strip()
    ref = re.fullmatch(r"var\(--([a-z0-9-]+)\)", v)
    if ref:
        return token_px(ref.group(1), vals, depth + 1)
    n = re.fullmatch(r"(-?\d*\.?\d+)(rem|px)", v)
    return float(n.group(1)) * (16 if n.group(2) == "rem" else 1) if n else None


def shape002(height_px: float) -> int:
    r = int(height_px * 0.125 + 0.5)      # 반올림(0.5 는 올림)
    if r % 2:
        r += 1
    return min(r, 12)


def part_decls(css: str, cls: str) -> dict:
    """클래스 하나만 쓴 선택자(.cls)가 들어 있는 규칙의 선언(먼저 나온 값 우선)."""
    out: dict = {}
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if "." + cls not in [s.strip() for s in sel.split(",")]:
            continue
        for k, v in re.findall(r"([a-z-]+)\s*:\s*([^;]+);", body):
            out.setdefault(k, v.strip())
    return out


def check_part(cid: str, cls: str, kind: str, css: str, std: dict, vals: dict) -> list[str]:
    s = std[kind]
    d = part_decls(css, cls)
    errs: list[str] = []
    where = f"{cid} .{cls} (kind: {kind})"

    def toks(*props):
        return [t for p in props if p in d for t in VAR.findall(d[p])]

    heights = toks("min-block-size", "block-size")
    height_tok = next((t for t in heights if t.startswith(("size-height-", "layout-target"))), None)
    if s.get("heights") is not None:
        for t in heights:
            if t not in s["heights"]:
                errs.append(f"{where}: 높이 {t} 는 기준표 밖 — 허용 {', '.join(s['heights']) or '없음(내용에 맞춤)'}")
    if s.get("radius") is not None:
        for t in toks("border-radius"):
            if t == "radius-max" and t in s["radius"]:
                continue
            if t in s["radius"] and not ("shape002" in s["radius"] and height_tok):
                continue
            if "shape002" in s["radius"] and height_tok:
                h, r = token_px(height_tok, vals), token_px(t, vals)
                if h is not None and r is not None and r == shape002(h):
                    continue
                errs.append(f"{where}: 반경 {t}({r:g}px) — 높이 {height_tok}({h:g}px)의 SHAPE-002 값은 {shape002(h)}px")
                continue
            errs.append(f"{where}: 반경 {t} 는 기준표 밖 — 허용 {', '.join(s['radius'])}")
    if s.get("border_width") is not None:
        # 한쪽 테두리(border-block-end 등)는 구분선·선택 표시라 외곽선 두께 기준을 적용하지 않는다
        for p in d:
            if p in ("border", "border-width", "border-block", "border-inline"):
                for t in VAR.findall(d[p]):
                    if t.startswith(("border-width-", "space-")) and not t.startswith(tuple(s["border_width"])):
                        errs.append(f"{where}: 테두리 두께 {t} — 이 종류는 {', '.join(x + '*' for x in s['border_width'])}"
                                    + (" (컨트롤 테두리는 선명한 화면에서 굵어져야 한다, COLOR-011)" if kind == "control" else ""))
    if s.get("font_size"):
        for t in toks("font-size"):
            if t not in s["font_size"]:
                errs.append(f"{where}: 글자 크기 {t} 는 기준표 밖 — 허용 {', '.join(s['font_size'])}")
    if s.get("shadow") is not None:
        sh = toks("box-shadow")
        for t in sh:
            if t not in s["shadow"]:
                errs.append(f"{where}: 그림자 {t} 는 기준표 밖 — 허용 {', '.join(s['shadow']) or '없음'}")
        if s.get("require_shadow") and not sh:
            errs.append(f"{where}: 뜨는 층은 그림자 토큰이 있어야 한다 — {', '.join(s['shadow'])}")
    return errs


def check_component(data: dict, std: dict, vals: dict) -> list[str]:
    errs: list[str] = []
    kind = data.get("kind")
    if kind not in std:
        return [f"{data['id']}: kind 가 없거나 기준표에 없다 — {', '.join(std)} 중 하나"]
    for i, part in enumerate(data["anatomy"]):
        k = part.get("kind") or (kind if i == 0 else None)
        if not k:
            continue
        if k not in std:
            errs.append(f"{data['id']} .{part['class']}: kind {k} 는 기준표에 없다")
            continue
        errs += check_part(data["id"], part["class"], k, data["css"], std, vals)
    return errs


def main(argv: list[str]) -> int:
    std, vals = load_standards(), root_tokens()
    files = sorted((REPO / "components").glob("*.yaml"))
    if argv:
        files = [f for f in files if f.stem in argv]
    n = 0
    for f in files:
        for e in check_component(yaml.safe_load(f.read_text(encoding="utf-8")), std, vals):
            print(e)
            n += 1
    print(f"형태 기준표 위반 {n}건 (컴포넌트 {len(files)}개)")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
