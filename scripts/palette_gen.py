#!/usr/bin/env python3
"""색 단계 생성기 — 기준색 하나에서 팔레트 11단계(KRDS 5·10·20…90·95 = Tailwind 50·100·200…900·950)를 만든다.

규칙 기반·결정적이다(같은 입력 → 같은 출력). 알고리즘과 모든 상수는 docs/palette-generator.md 에 같은 값으로 적혀 있고,
tests/vectors/palette-generator.json 의 기대 출력으로 다른 구현(예: 고르기 도구)과 결과를 맞춘다.
상수를 바꾸면 ALGORITHM_VERSION 을 올리고 문서와 시험 벡터를 함께 다시 만든다.

사용
  python scripts/palette_gen.py "#4f46e5"              # 후보 3벌(muted·default·vivid)을 표로
  python scripts/palette_gen.py "#4f46e5" --json       # JSON
  python scripts/palette_gen.py --write-vectors        # 시험 벡터 파일을 다시 만든다(알고리즘을 바꿨을 때만)
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ALGORITHM_VERSION = 1
REPO = Path(__file__).resolve().parent.parent
VECTORS = REPO / "tests/vectors/palette-generator.json"

STEPS = ["5", "10", "20", "30", "40", "50", "60", "70", "80", "90", "95"]
TAILWIND = {s: str(int(s) * 10) for s in STEPS}                 # 5 → 50, 95 → 950
# 단계별 목표 밝기(OKLCH L, 0~1)
L_TARGET = {"5": 0.975, "10": 0.935, "20": 0.880, "30": 0.810, "40": 0.720, "50": 0.640,
            "60": 0.570, "70": 0.500, "80": 0.430, "90": 0.370, "95": 0.270}
# 단계별 상대 채도 곡선 — 상대 채도 = C / Cmax(L, H), Cmax 는 그 밝기·색상에서 sRGB 가 낼 수 있는 최대 채도
REL_CURVE = {"5": 0.60, "10": 0.70, "20": 0.80, "30": 0.90, "40": 0.95, "50": 1.00,
             "60": 1.00, "70": 1.00, "80": 0.95, "90": 0.90, "95": 0.85}
VARIANTS = {"muted": 0.80, "default": 1.00, "vivid": 1.20}      # 상대 채도 계수(결과는 1 을 넘지 않는다)
CMAX_HI = 0.5                                                   # Cmax 탐색 상한
GAMUT_EPS = 1e-9
BISECT_STEPS = 30
FAMILIES = ("primary", "secondary", "danger", "warning", "success", "information", "point")


# ---------------- 색 공간 (sRGB ↔ OKLab: Björn Ottosson, 2020, 2021-01-25 갱신 행렬) ----------------
def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(x: float) -> float:
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6 or any(c not in "0123456789abcdefABCDEF" for c in h):
        raise ValueError(f"#rrggbb 형식이 아니다: {h}")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_to_hex(rgb) -> str:
    return "#" + "".join(f"{math.floor(min(1.0, max(0.0, c)) * 255 + 0.5):02x}" for c in rgb)


def linear_to_oklab(r: float, g: float, b: float) -> tuple[float, float, float]:
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = math.cbrt(l), math.cbrt(m), math.cbrt(s)
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def oklab_to_linear(L: float, a: float, b: float) -> tuple[float, float, float]:
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ * l_ * l_, m_ * m_ * m_, s_ * s_ * s_
    return (+4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def hex_to_oklch(h: str) -> tuple[float, float, float]:
    L, a, b = linear_to_oklab(*(srgb_to_linear(c) for c in hex_to_rgb(h)))
    C = math.hypot(a, b)
    H = math.degrees(math.atan2(b, a)) % 360 if C >= 1e-4 else 0.0
    return L, C, H


def oklch_to_linear(L: float, C: float, H: float):
    r = math.radians(H)
    return oklab_to_linear(L, C * math.cos(r), C * math.sin(r))


def in_gamut(lin) -> bool:
    return all(-GAMUT_EPS <= x <= 1 + GAMUT_EPS for x in lin)


def oklch_to_hex(L: float, C: float, H: float) -> tuple[str, float]:
    """sRGB 밖이면 L·H 를 두고 C 만 이분 탐색으로 줄인다. (hex, 실제로 쓴 C)."""
    if not in_gamut(oklch_to_linear(L, C, H)):
        lo, hi = 0.0, C
        for _ in range(BISECT_STEPS):
            mid = (lo + hi) / 2
            if in_gamut(oklch_to_linear(L, mid, H)):
                lo = mid
            else:
                hi = mid
        C = lo
    return rgb_to_hex(linear_to_srgb(x) for x in oklch_to_linear(L, C, H)), C


def cmax(L: float, H: float) -> float:
    """밝기 L·색상 H 에서 sRGB 안에 드는 최대 채도(이분 탐색, BISECT_STEPS 회)."""
    lo, hi = 0.0, CMAX_HI
    for _ in range(BISECT_STEPS):
        mid = (lo + hi) / 2
        if in_gamut(oklch_to_linear(L, mid, H)):
            lo = mid
        else:
            hi = mid
    return lo


# ---------------- 생성 ----------------
def anchor_step(L: float) -> str:
    """기준색 밝기에 가장 가까운 목표 밝기의 단계(같으면 STEPS 순서에서 앞 단계)."""
    return min(STEPS, key=lambda s: (abs(L_TARGET[s] - L), STEPS.index(s)))


def parse_anchor(anchor: str | None) -> str | None:
    """"auto"·None → None. KRDS 단계(5·10…95) 또는 Tailwind 이름(50·100…950) → KRDS 단계."""
    if anchor in (None, "auto"):
        return None
    a = str(anchor)
    if a in STEPS:
        return a
    for s_, tw in TAILWIND.items():
        if tw == a:
            return s_
    raise ValueError(f"anchor 는 auto, KRDS 단계({', '.join(STEPS)}) 또는 Tailwind 이름({', '.join(TAILWIND.values())}): {anchor}")


def step_lightness(L0: float, anchor: str) -> dict:
    """기준 단계의 밝기를 L0 으로 두고, 양 끝(5·95)의 목표 밝기는 고정한 채 사이 단계를 구간별 선형으로 옮긴다."""
    a = STEPS.index(anchor)
    lo_end, hi_end = L_TARGET[STEPS[0]], L_TARGET[STEPS[-1]]
    out = {}
    for i, s_ in enumerate(STEPS):
        if i == a:
            out[s_] = L0
        elif i < a:
            f = (L0 - lo_end) / (L_TARGET[anchor] - lo_end)
            out[s_] = lo_end + (L_TARGET[s_] - lo_end) * f
        else:
            f = (L0 - hi_end) / (L_TARGET[anchor] - hi_end)
            out[s_] = hi_end + (L_TARGET[s_] - hi_end) * f
    seq = [out[s_] for s_ in STEPS]
    if any(seq[i] <= seq[i + 1] for i in range(len(seq) - 1)):
        raise ValueError(f"기준색 밝기(L {L0:.3f})로는 {anchor} 단계에 둘 수 없다 — 단계 밝기가 뒤집힌다. anchor 를 auto 로 두거나 가까운 단계를 고른다")
    return out


def generate(base_hex: str, variant: str = "default", anchor: str | None = "auto") -> dict:
    if variant not in VARIANTS:
        raise ValueError(f"variant 는 {', '.join(VARIANTS)} 중 하나: {variant}")
    base = "#" + "".join(f"{round(c * 255):02x}" for c in hex_to_rgb(base_hex))
    L0, C0, H0 = hex_to_oklch(base)
    forced = parse_anchor(anchor)
    anchor = forced or anchor_step(L0)
    Ls = step_lightness(L0, anchor)
    k = VARIANTS[variant]
    cm0 = cmax(L0, H0)
    r0 = min(1.0, C0 / cm0) if cm0 > 0 else 0.0                  # 기준색의 상대 채도
    steps = {}
    for s in STEPS:
        L = Ls[s]
        rel = min(1.0, r0 * REL_CURVE[s] / REL_CURVE[anchor] * k)
        C = rel * cmax(L, H0)
        if s == anchor and variant == "default":
            hx, used = base, C0                       # 기준색은 그대로 둔다(변환 왕복 오차 없음)
        else:
            hx, used = oklch_to_hex(L, C, H0)
        steps[s] = {"hex": hx, "tailwind": TAILWIND[s], "oklch": [round(L, 6), round(used, 6), round(H0, 6)]}
    return {"algorithm": ALGORITHM_VERSION, "input": base, "variant": variant,
            "anchor_option": forced and TAILWIND[forced] or "auto", "anchor": anchor,
            "input_oklch": [round(L0, 6), round(C0, 6), round(H0, 6)], "steps": steps}


def candidates(base_hex: str, anchor: str | None = "auto") -> dict:
    return {v: generate(base_hex, v, anchor) for v in VARIANTS}


def brand_overrides(brand: dict, where: str = "theme") -> dict:
    """테마 brand 항목 → palette.light.<계열>.<단계> 덮어쓰기."""
    variant = brand.get("variant", "default")
    anchors = brand.get("anchor") or {}
    out = {}
    for fam, hx in (brand.get("colors") or {}).items():
        if fam not in FAMILIES:
            raise ValueError(f"{where}: brand.colors 의 계열은 {', '.join(FAMILIES)} 중 하나: {fam}")
        g = generate(hx, variant, anchors.get(fam, "auto"))
        for s, v in g["steps"].items():
            out[f"palette.light.{fam}.{s}"] = {
                "$value": v["hex"],
                "source": f"생성(scripts/palette_gen.py v{ALGORITHM_VERSION}): brand.colors.{fam} {g['input']}, variant {variant}, 기준 단계 {g['anchor']}(anchor {g['anchor_option']})"}
    return out


# ---------------- 시험 벡터 ----------------
VECTOR_ANCHORED = [("#4f46e5", "500"), ("#f97316", "600"), ("#16a34a", "500")]
VECTOR_INPUTS = ["#4f46e5", "#f97316", "#16a34a", "#facc15", "#0ea5e9", "#e11d48", "#18181b", "#7c3aed", "#ffffff", "#000000"]


def build_vectors() -> dict:
    cases = [generate(h, v) for h in VECTOR_INPUTS for v in VARIANTS]
    cases += [generate(h, v, a) for h, a in VECTOR_ANCHORED for v in VARIANTS]
    return {"$description": "scripts/palette_gen.py 의 기대 출력. 다른 구현은 같은 입력(input·variant·anchor_option)에서 hex 가 모두 같아야 한다(docs/palette-generator.md).",
            "algorithm": ALGORITHM_VERSION, "cases": cases}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("color", nargs="?")
    ap.add_argument("--variant", choices=[*VARIANTS, "all"], default="all")
    ap.add_argument("--anchor", default="auto", help="auto, KRDS 단계(50) 또는 Tailwind 이름(500)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--write-vectors", action="store_true")
    args = ap.parse_args()
    if args.write_vectors:
        VECTORS.parent.mkdir(parents=True, exist_ok=True)
        VECTORS.write_text(json.dumps(build_vectors(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"시험 벡터 → {VECTORS.relative_to(REPO)}")
        return 0
    if not args.color:
        ap.error("기준색(#rrggbb)을 준다")
    vs = list(VARIANTS) if args.variant == "all" else [args.variant]
    res = {v: generate(args.color, v, args.anchor) for v in vs}
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    first = next(iter(res.values()))
    print(f"기준색 {first['input']}  OKLCH {first['input_oklch']}  기준 단계 {first['anchor']} (Tailwind {TAILWIND[first['anchor']]})")
    print("단계  TW    " + "  ".join(f"{v:9}" for v in res))
    for s in STEPS:
        print(f"{s:>4}  {TAILWIND[s]:>4}  " + "  ".join(f"{r['steps'][s]['hex']:9}" for r in res.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
