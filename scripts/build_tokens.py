#!/usr/bin/env python3
"""디자인 토큰 빌드: KRDS 원본 + 체계 추가 토큰 → DTCG 2025.10 JSON + CSS 변수.

입력
  tokens/vendor/krds/transformed_tokens.json   KRDS 원본 (Tokens Studio 형식, 1rem = 10px)
  tokens/system.tokens.json                    이 체계가 추가로 정의한 토큰 (DTCG, 1rem = 16px)
  tokens/base.fixes.json                       모든 테마에 먼저 적용하는 접근성 보정(선명한 화면 연결 등)
  themes/<이름>.theme.json                     테마 — 브랜드·집 스타일 값 덮어쓰기(기본 zinc). extends 로 다른 테마를 물려받는다.
  (KRDS 원본은 그대로 두고 값·연결만 바꾼다. 토큰 이름·구조는 바꾸지 않는다.)
출력
  tokens/ux-baseline.tokens.json               통합 DTCG 토큰 (1rem = 16px로 환산)
  tokens/build/tokens.css                      CSS 변수 (:root, 고대비 테마, PC 반응형)

사용
  python scripts/build_tokens.py           # 생성
  python scripts/build_tokens.py --check   # 커밋된 결과와 같은지 검사 (CI)
  python scripts/build_tokens.py --theme <이름|경로> --out-css site/tokens.css --out-json site/tokens.json
                                           # 다른 테마로 사이트용 산출물을 만든다
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KRDS = REPO / "tokens/vendor/krds/transformed_tokens.json"
SYSTEM = REPO / "tokens/system.tokens.json"
BASE_FIXES = REPO / "tokens/base.fixes.json"
THEMES = REPO / "themes"
DEFAULT_THEME = "zinc"
OUT_JSON = REPO / "tokens/ux-baseline.tokens.json"
OUT_CSS = REPO / "tokens/build/tokens.css"
PC_MIN_WIDTH = "1024px"  # KRDS: PC 모드 = large(1024px) 이상 (RESP-004)

REF = re.compile(r"^\{([^}]+)\}$")

# 색 모드 축. key 는 통합 토큰 경로(palette.<key>, theme.<key>)의 둘째 칸이다.
# krds: KRDS 원본에서 이 모드를 읽는 이름(primitive.color.<krds>, mode-<krds>). palette_prefix: CSS 변수 접두어.
# selector: 이 모드의 의미 토큰(theme.<key>.*)을 담는 CSS 블록. None 이면 :root(기본 모드).
# 테마가 바꿀 수 있는지(themable): 선명한 화면은 브랜드와 무관하게 공통으로 둔다.
MODES = [
    {"key": "light", "krds": "light", "palette_prefix": "", "selector": None, "themable": True,
     "comment": None},
    {"key": "high-contrast", "krds": "high-contrast", "palette_prefix": "hc", "selector": ':root[data-theme="high-contrast"]',
     "themable": False, "comment": "/* 고대비(선명한 화면) 모드: <html data-theme=\"high-contrast\"> */"},
]
MODE_BY_KRDS = {m["krds"]: m for m in MODES}
MODE_BY_KEY = {m["key"]: m for m in MODES}


def hex_to_color(h: str) -> dict:
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    out = {"colorSpace": "srgb", "components": [round(r, 4), round(g, 4), round(b, 4)], "hex": "#" + h[:6].lower()}
    if len(h) == 8:
        out["alpha"] = round(int(h[6:8], 16) / 255, 4)
    return out


def rem10_to_dim(v: str) -> dict:
    m = re.fullmatch(r"(-?[\d.]+)rem", v.strip())
    if not m:
        raise ValueError(v)
    return {"value": round(float(m.group(1)) * 10 / 16, 4), "unit": "rem"}


def krds_walk(o, path=()):
    if isinstance(o, dict) and "value" in o and not isinstance(o["value"], dict):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from krds_walk(v, path + (k,))


# KRDS 경로 → 통합 토큰 경로 매핑
def map_path(p: tuple) -> tuple | None:
    top = p[0]
    if top == "primitive" and p[1] == "color":
        return ("palette", MODE_BY_KRDS[p[2]]["key"]) + p[3:]
    if top == "primitive" and p[1] == "number":
        return ("space", "scale") + p[2:]
    if top == "primitive" and p[1] == "typo":
        return None  # 서체·두께는 system.tokens.json 에서 정의(KRDS 값은 'Regular' 같은 이름이라 DTCG 형식이 아님)
    if top.startswith("mode-") and top[5:] in MODE_BY_KRDS:
        return ("theme", MODE_BY_KRDS[top[5:]]["key"]) + p[1:]
    if top in ("responsive-pc", "responsive-mobile"):
        return ("responsive", "pc" if top.endswith("pc") else "mobile") + p[1:]
    if top == "semantic":
        return ("space",) + p[1:] if p[1] in ("gap", "padding") else (p[1],) + p[2:]
    return None


def convert_ref(v: str, pathmap: dict) -> str:
    m = REF.match(v)
    if not m:
        return v
    src = tuple(m.group(1).split("."))
    tgt = pathmap.get(src)
    if not tgt:
        raise KeyError(f"참조 대상 없음: {v}")
    return "{" + ".".join(tgt) + "}"


def set_in(d: dict, path: tuple, value: dict) -> None:
    for k in path[:-1]:
        d = d.setdefault(k, {})
    d[path[-1]] = value


def build(theme: str | Path = DEFAULT_THEME) -> dict:
    krds = json.loads(KRDS.read_text(encoding="utf-8"))
    items = list(krds_walk(krds))
    pathmap = {p: map_path(p) for p, _ in items}
    tokens: dict = {
        "$description": "ux-baseline 디자인 토큰. KRDS v1.1.0 토큰을 1rem = 16px 기준으로 환산하고 체계 토큰을 더했다. 자동 생성 파일.",
    }
    for p, o in items:
        tgt = pathmap[p]
        if not tgt:
            continue
        t, v = o.get("type"), o["value"]
        if isinstance(v, str) and REF.match(v):
            val = convert_ref(v, pathmap)
        elif t == "color":
            val = hex_to_color(v)
        elif t == "dimension":
            val = rem10_to_dim(v)
        else:
            continue
        set_in(tokens, tgt, {"$type": t, "$value": val, "$extensions": {"ux-baseline.source": "KRDS/" + "/".join(p)}})
    system = json.loads(SYSTEM.read_text(encoding="utf-8"))
    for k, v in system.items():
        if k.startswith("$"):
            continue
        if k in tokens:
            raise KeyError(f"system 토큰 그룹 {k} 가 KRDS 그룹과 겹친다")
        tokens[k] = v
    apply_overrides(tokens, json.loads(BASE_FIXES.read_text(encoding="utf-8"))["overrides"])
    apply_overrides(tokens, load_theme(theme)["overrides"])
    return tokens


def theme_path(theme: str | Path) -> Path:
    p = Path(theme)
    if p.suffix == ".json":
        return p if p.is_absolute() else (Path.cwd() / p)
    return THEMES / f"{theme}.theme.json"


def load_theme(theme: str | Path, _seen: tuple = ()) -> dict:
    """테마 파일을 읽어 extends 사슬을 풀고 overrides 를 합친다(자식이 이긴다).
    테마는 선명한 화면(palette.high-contrast·theme.high-contrast)을 바꿀 수 없다 — 브랜드와 무관한 공통 모드다."""
    path = theme_path(theme)
    if not path.exists():
        raise FileNotFoundError(f"테마 파일 없음: {path}")
    if path in _seen:
        raise ValueError(f"테마 extends 순환: {' → '.join(str(x) for x in _seen + (path,))}")
    t = json.loads(path.read_text(encoding="utf-8"))
    for key in ("name", "overrides"):
        if key not in t:
            raise KeyError(f"테마 {path.name}: '{key}' 가 없다")
    locked = [k for k in t["overrides"]
              if k.split(".")[0] in ("palette", "theme") and len(k.split(".")) > 1
              and k.split(".")[1] in MODE_BY_KEY and not MODE_BY_KEY[k.split(".")[1]]["themable"]]
    if locked:
        raise ValueError(f"테마 {path.name}: 공통 모드 토큰은 테마에서 바꿀 수 없다(tokens/base.fixes.json 에서만): " + ", ".join(locked))
    merged: dict = {}
    if t.get("extends"):
        merged.update(load_theme(t["extends"], _seen + (path,))["overrides"])
    merged.update(t["overrides"])
    return {**t, "overrides": merged}


def apply_overrides(tokens: dict, overrides: dict) -> None:
    """이미 있는 토큰의 값만 바꾼다(이름·구조는 그대로). 없는 경로·그룹·없는 참조는 오류."""
    for dotted, spec in overrides.items():
        node = tokens
        for k in dotted.split("."):
            if not isinstance(node, dict) or k not in node:
                raise KeyError(f"덮어쓸 토큰 없음: {dotted}")
            node = node[k]
        if "$value" not in node:
            raise KeyError(f"토큰이 아니라 그룹이다: {dotted}")
        v = spec["$value"]
        if isinstance(v, str) and REF.match(v):
            ref = REF.match(v).group(1).split(".")
            tgt = tokens
            for k in ref:
                if not isinstance(tgt, dict) or k not in tgt:
                    raise KeyError(f"참조 대상 없음: {dotted} → {v}")
                tgt = tgt[k]
            node["$value"] = v
        elif isinstance(v, str) and v.startswith("#"):
            node["$value"] = hex_to_color(v)
        else:
            node["$value"] = v
        node["$extensions"] = {"ux-baseline.source": spec["source"]}


# ---------------- CSS ----------------
def flatten(o, path=(), inherited=None):
    t = o.get("$type", inherited) if isinstance(o, dict) else inherited
    if isinstance(o, dict) and "$value" in o:
        yield path, t, o["$value"]
        return
    if isinstance(o, dict):
        for k, v in o.items():
            if not k.startswith("$"):
                yield from flatten(v, path + (k,), t)


def var_name(path: tuple) -> str:
    p = list(path)
    if p[0] == "theme":            # theme.light.color.text.basic → --color-text-basic
        p = p[2:]
    elif p[0] == "responsive":     # responsive.pc.font-size.body.large → --font-size-body-large
        p = p[2:]
    elif p[0] == "palette":        # palette.light.primary.50 → --palette-primary-50 / palette.high-contrast... → --palette-hc-...
        pre = MODE_BY_KEY[p[1]]["palette_prefix"]
        p = ["palette"] + ([pre] if pre else []) + p[2:]
    return "--" + "-".join(str(x) for x in p).replace(".", "_")


def css_value(t: str, v, lookup) -> str:
    if isinstance(v, str) and REF.match(v):
        return f"var({var_name(lookup(REF.match(v).group(1)))})"
    if t == "color":
        if "alpha" in v:
            r, g, b = (round(c * 255) for c in v["components"])
            return f"rgb({r} {g} {b} / {v['alpha']})"
        return v["hex"]
    if t in ("dimension", "duration"):
        return f"{v['value']:g}{v['unit']}"
    if t == "cubicBezier":
        return "cubic-bezier(" + ", ".join(f"{x:g}" for x in v) + ")"
    if t == "fontFamily":
        vals = v if isinstance(v, list) else [v]
        return ", ".join(f'"{x}"' if " " in x and x not in ("sans-serif", "serif") else x for x in vals)
    if t in ("fontWeight", "number"):
        return f"{v:g}" if isinstance(v, (int, float)) else str(v)
    if t == "shadow":
        layers = v if isinstance(v, list) else [v]
        out = []
        for s in layers:
            col = css_value("color", s["color"], lookup) if isinstance(s["color"], dict) else css_value("color", s["color"], lookup)
            out.append(" ".join([("inset " if s.get("inset") else "")
                                 + css_value("dimension", s["offsetX"], lookup),
                                 css_value("dimension", s["offsetY"], lookup),
                                 css_value("dimension", s["blur"], lookup),
                                 css_value("dimension", s["spread"], lookup), col]))
        return ", ".join(out)
    raise ValueError(f"CSS 변환 불가 타입 {t}: {v}")


def build_css(tokens: dict) -> str:
    flat = list(flatten(tokens))
    by_path = {".".join(p): p for p, _, _ in flat}

    def lookup(ref: str) -> tuple:
        return by_path[ref]

    root, pc = [], []
    modes = {m["key"]: [] for m in MODES if m["selector"]}
    for p, t, v in flat:
        line = f"  {var_name(p)}: {css_value(t, v, lookup)};"
        if p[0] == "theme" and p[1] in modes:
            modes[p[1]].append(line)
        elif p[0] == "responsive" and p[1] == "pc":
            pc.append(line)
        else:
            root.append(line)
    mode_blocks = []
    for m in MODES:
        if m["selector"]:
            mode_blocks += [m["comment"], f'{m["selector"]} {{', *modes[m["key"]], "}", ""]
    return "\n".join([
        "/* ux-baseline 디자인 토큰 — 자동 생성(scripts/build_tokens.py). 직접 고치지 않는다. */",
        "/* 1rem = 16px(브라우저 기본) 기준. 루트 font-size 를 px로 고정하지 않는다(TYPO-026). */",
        ":root {", *root, "}", "",
        *mode_blocks,
        f"/* PC(뷰포트 {PC_MIN_WIDTH} 이상) 글자·레이아웃 간격 */",
        f"@media (min-width: {PC_MIN_WIDTH}) {{", "  :root {", *["  " + x for x in pc], "  }", "}", ""])


def rel(p: Path) -> str:
    try:
        return str(p.relative_to(REPO))
    except ValueError:
        return str(p)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--theme", default=DEFAULT_THEME, help="테마 이름(themes/<이름>.theme.json) 또는 .json 경로")
    ap.add_argument("--out-css", type=Path, help="CSS 출력 경로(기본 tokens/build/tokens.css)")
    ap.add_argument("--out-json", type=Path, help="DTCG JSON 출력 경로(기본 tokens/ux-baseline.tokens.json)")
    args = ap.parse_args()
    global OUT_CSS, OUT_JSON
    if args.out_css:
        OUT_CSS = args.out_css.resolve()
    if args.out_json:
        OUT_JSON = args.out_json.resolve()
    if args.theme != DEFAULT_THEME and not (args.out_css and args.out_json):
        ap.error("기본이 아닌 테마는 --out-css 와 --out-json 을 함께 준다(저장소 기본 산출물은 zinc 테마)")
    tokens = build(args.theme)
    out_json = json.dumps(tokens, ensure_ascii=False, indent=2) + "\n"
    out_css = build_css(tokens)
    if args.check:
        bad = [rel(p) for p, c in ((OUT_JSON, out_json), (OUT_CSS, out_css))
               if not p.exists() or p.read_text(encoding="utf-8") != c]
        if bad:
            print("토큰 산출물이 최신이 아니다. python scripts/build_tokens.py 실행 후 커밋:", *bad, sep="\n  ")
            return 1
        print("토큰 산출물 최신")
        return 0
    OUT_JSON.write_text(out_json, encoding="utf-8")
    OUT_CSS.parent.mkdir(parents=True, exist_ok=True)
    OUT_CSS.write_text(out_css, encoding="utf-8")
    n = sum(1 for _ in flatten(tokens))
    print(f"토큰 {n}개 → {rel(OUT_JSON)}, {rel(OUT_CSS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
