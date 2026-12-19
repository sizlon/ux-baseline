#!/usr/bin/env python3
"""대비 게이트: 컴포넌트가 실제로 짝지어 쓰는 색(글자·아이콘·경계 ↔ 바탕)을 모드마다 계산한다.

build_tokens.py 가 빌드할 때마다 부른다. 설정은 tokens/contrast.yaml.
- 짝: components/*.yaml 의 CSS 규칙에서 뽑는다(같은 규칙의 color·fill·stroke·border ↔ background-color,
  바탕이 없으면 페이지 바탕들).
- 계산: WCAG 2.x 상대 휘도 대비. 반투명 색은 아래 바탕(바탕이 반투명이면 페이지 바탕) 위에 합성한다.
  표시는 소수 첫째 자리 버림(4.49 → 4.4) — 반올림으로 기준을 통과시키지 않는다.

단독 실행: python scripts/contrast_gate.py [--css tokens/build/tokens.css]  → 모드별 짝 수·미달 목록
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
CONFIG = REPO / "tokens/contrast.yaml"
COMPONENTS = REPO / "components"

VAR = re.compile(r"var\(--(color-[a-z0-9-]+)\)")
ON_FILL = re.compile(r"(inverse|static|-on-)")
STATE = re.compile(r":(hover|active|focus|focus-visible|focus-within)\b")


def norm(selector: str) -> str:
    """상태 의사 클래스를 뺀 선택자(공백 정리)."""
    return re.sub(r"\s+", " ", STATE.sub("", selector)).strip()


def load_config(path: Path = CONFIG) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


# ---------------- 짝 ----------------
@dataclass(frozen=True)
class Pair:
    kind: str   # text | icon | boundary | graphic
    fg: str
    bg: str


def fg_kind(token: str, prop: str, cfg: dict) -> str | None:
    if token in cfg["boundary_tokens"] and (prop.startswith("border") or prop == "background-color"):
        return "boundary"
    if prop in ("color", "fill", "stroke"):
        if token.startswith(("color-text-", "color-link-")):
            return "text"
        if token.startswith("color-icon-"):
            return "icon"
    return None


def collect_pairs(cfg: dict, components_dir: Path = COMPONENTS, tokens: set | None = None) -> dict[Pair, set]:
    """{Pair: {컴포넌트 id}}"""
    out: dict[Pair, set] = {}
    exempt = re.compile(cfg["exempt_pattern"])
    pages = cfg["page_backgrounds"]
    for f in sorted(components_dir.glob("*.yaml")):
        spec = yaml.safe_load(f.read_text(encoding="utf-8"))
        cid = spec.get("id", f.stem)
        rules = [(sel, re.findall(r"([a-z-]+)\s*:\s*([^;]+);", body))
                 for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", spec.get("css", ""))]
        # 상태 규칙(:hover·:active·:focus)이 바탕만 바꾸면 글자색은 기본 선택자에서 물려받는다
        base_fg: dict = {}
        for sel, decl in rules:
            for one in sel.split(","):
                fgs = [(k, v) for k, v in decl if k in ("color", "fill", "stroke")]
                if fgs and not STATE.search(one):
                    base_fg.setdefault(norm(one), []).extend(fgs)
        for sel, decl in rules:
            bgs = [t for k, v in decl if k == "background-color" for t in VAR.findall(v)]
            if bgs and not any(k in ("color", "fill", "stroke") for k, _ in decl):
                decl = decl + [fg for one in sel.split(",") if STATE.search(one) for fg in base_fg.get(norm(one), [])]
            for prop, val in decl:
                for tok in VAR.findall(val):
                    kind = fg_kind(tok, prop, cfg)
                    if not kind or exempt.search(tok):
                        continue
                    if kind == "boundary" and prop == "background-color":
                        targets = pages            # 채움 표식은 페이지 바탕과 구분돼야 한다
                    elif bgs and kind != "boundary":
                        targets = bgs
                    elif ON_FILL.search(tok):
                        continue                   # 반전·static 글자는 자기 바탕과 같은 규칙에 있어야 판정할 수 있다
                    else:
                        targets = pages
                    for bg in targets:
                        if bg != tok:
                            out.setdefault(Pair(kind, tok, bg), set()).add(cid)
    for s in cfg.get("standalone", []):
        pat = re.compile(s["pattern"])
        for tok in sorted(tokens or ()):
            if pat.search(tok) and not exempt.search(tok):
                for bg in s["backgrounds"]:
                    out.setdefault(Pair(s["kind"], tok, bg), set()).add("(단독)")
    return out


# ---------------- 색 계산 ----------------
def rgba(name_or_val: str, values: dict, depth: int = 0) -> tuple:
    v = values[name_or_val] if not name_or_val.startswith(("#", "var(", "rgb")) else name_or_val
    v = v.strip()
    if depth > 20:
        raise ValueError(f"var() 순환: {name_or_val}")
    m = re.fullmatch(r"var\(--([a-z0-9_-]+)\)", v)
    if m:
        return rgba(m.group(1), values, depth + 1)
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return (r, g, b, int(h[6:8], 16) / 255 if len(h) == 8 else 1.0)
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)\s*(?:[/,]\s*([\d.]+))?\s*\)", v)
    if m:
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4) or 1))
    raise ValueError(f"색으로 해석할 수 없다: {name_or_val} = {v}")


def over(fg: tuple, bg: tuple) -> tuple:
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def luminance(c: tuple) -> float:
    def ch(x):
        x /= 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def ratio(a: tuple, b: tuple) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def floor1(r: float) -> float:
    return math.floor(r * 10 + 1e-9) / 10


def pair_ratio(values: dict, fg: str, bg: str, page_token: str = "color-background-white") -> float:
    page = rgba(page_token, values)
    b = rgba(bg, values)
    if b[3] < 1:
        b = over(b, page)
    f = rgba(fg, values)
    if f[3] < 1:
        f = over(f, b)
    return floor1(ratio(f, b))


# ---------------- 판정 ----------------
@dataclass
class Result:
    mode: str
    pair: Pair
    ratio: float
    need: float
    components: set = field(default_factory=set)
    excepted: str | None = None

    @property
    def ok(self) -> bool:
        return self.ratio >= self.need


def threshold(cfg: dict, kind: str, mode: str) -> float:
    t = cfg["thresholds"][kind]
    return t.get(mode, t["default"])


def evaluate(values_by_mode: dict, pairs: dict, cfg: dict, only: set | None = None) -> list[Result]:
    """values_by_mode: {모드: {변수 이름(-- 없이): CSS 값}}. only: 이 토큰이 들어간 짝만."""
    exc = {(e["mode"], e["fg"], e["bg"]): e["reason"] for e in cfg.get("exceptions", [])}
    out = []
    for mode, values in values_by_mode.items():
        for p, comps in pairs.items():
            if only and p.fg not in only and p.bg not in only:
                continue
            if p.fg not in values or p.bg not in values:
                raise KeyError(f"대비 짝의 토큰이 없다: {p.fg} / {p.bg} ({', '.join(sorted(comps))})")
            r = pair_ratio(values, p.fg, p.bg)
            out.append(Result(mode, p, r, threshold(cfg, p.kind, mode), comps, exc.get((mode, p.fg, p.bg))))
    return out


def failures(results: list[Result]) -> list[Result]:
    return [r for r in results if not r.ok and not r.excepted]


def stale_exceptions(results: list[Result], cfg: dict) -> list[dict]:
    seen = {(r.mode, r.pair.fg, r.pair.bg): r for r in results}
    return [e for e in cfg.get("exceptions", [])
            if (e["mode"], e["fg"], e["bg"]) in seen and seen[(e["mode"], e["fg"], e["bg"])].ok
            or (e["mode"], e["fg"], e["bg"]) not in seen]


def describe(r: Result) -> str:
    return (f"[{r.mode}] {r.pair.fg} / {r.pair.bg} {r.ratio:g}:1 < {r.need:g}:1"
            f" ({r.pair.kind}; {', '.join(sorted(r.components))})")


# ---------------- 단독 실행 ----------------
def parse_css_blocks(text: str) -> dict:
    """tokens.css → {"root": {...}, "<selector>": {...}} (PC @media 블록은 대비와 무관해 건너뛴다)."""
    blocks: dict = {}
    cur = None
    for line in text.splitlines():
        s = line.strip()
        if s.endswith("{") and not s.startswith("@"):
            sel = s[:-1].strip()
            cur = None if line.startswith("  ") else ("root" if sel == ":root" else sel)
            if cur:
                blocks.setdefault(cur, {})
        elif s.startswith("@"):
            cur = None
        elif s == "}":
            cur = None
        elif cur:
            m = re.match(r"--([a-z0-9_-]+):\s*(.+);$", s)
            if m:
                blocks[cur][m.group(1)] = m.group(2)
    return blocks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--css", type=Path, default=REPO / "tokens/build/tokens.css")
    args = ap.parse_args()
    cfg = load_config()
    blocks = parse_css_blocks(args.css.read_text(encoding="utf-8"))
    root = blocks.pop("root")
    values = {"light": root}
    for sel, vals in blocks.items():
        m = re.search(r'data-(?:theme|color-scheme)="([a-z-]+)"', sel)
        values[m.group(1) if m else sel] = {**root, **vals}
    pairs = collect_pairs(cfg, tokens=set(root))
    res = evaluate(values, pairs, cfg)
    bad = failures(res)
    print(f"짝 {len(pairs)}개 × 모드 {len(values)}개 = {len(res)}건, 미달 {len(bad)}건, 알려진 예외 {sum(1 for r in res if r.excepted and not r.ok)}건")
    for r in bad:
        print("  ✗", describe(r))
    for e in stale_exceptions(res, cfg):
        print(f"  ! 예외가 더 이상 필요 없다(정리): [{e['mode']}] {e['fg']} / {e['bg']}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
