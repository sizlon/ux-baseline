"""디자인 시스템(claude.ai "UX Baseline design system")의 토큰 파일을 저장소에서 만든다.

  python scripts/ds_sync.py --out <폴더>            # <폴더>/tokens.json, tokens.css, fonts/pretendard/
  python scripts/ds_sync.py --check                 # 만들지 않고 정본·토큰 대응만 검사

입력(모두 저장소)
  tokens/design-system.yaml   설명 문구·대비를 잴 짝·글자 스타일 묶음(정본)
  tokens/build/tokens.css     값 — 모드 블록: 밝은 화면(:root)·다크·선명한 화면, PC(@media min-width)
  tokens/fonts.css            글꼴 @font-face(Pretendard 서브셋) → type.fonts
생성하는 것: 모든 값, 대비 수치(모드마다), 기준 미달 문장, 테두리 3:1 분류, 팔레트 흰색·검정 대비, 글자 스타일 설명.
대비 계산은 빌드의 대비 게이트(scripts/contrast_gate.py)와 같은 함수다(반투명 합성, 소수 첫째 자리 버림).

디자인 시스템에 올리는 일(design-sync)은 이 스크립트가 하지 않는다. 나온 폴더를 사람이 확인하고 올린다.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contrast_gate as cg  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
CONTENT = REPO / "tokens/design-system.yaml"
CSS = REPO / "tokens/build/tokens.css"
FONTS_CSS = REPO / "tokens/fonts.css"
FONTS_DIR = REPO / "tokens/fonts/pretendard"

# 디자인 시스템 테마 id → tokens.css 블록 선택자(없으면 :root 값 그대로)
MODE_SELECTORS = {
    "light": None,
    "dark": ':root[data-color-scheme="dark"]',
    "high-contrast": ':root[data-theme="high-contrast"]',
}
MODE_LABEL = {"light": "기본", "dark": "다크", "high-contrast": "선명한 화면"}
PC_MEDIA = "@media (min-width: 1024px)"
THEMED_GROUPS = ("color", "shadow")   # 모드마다 값이 달라질 수 있는 묶음(tokens.css 의 모드 블록에 들어간다)

HEAD = {"fg": "바탕별 대비", "bg": "위에 올리는 글자·아이콘"}
BORDER_HI = "3:1 이상 — 경계로 알아봐야 하는 컨트롤(입력·선택 상자)에도 쓸 수 있다(COLOR-003)."
BORDER_LO = ("3:1 미만 — 카드·패널 윤곽, 글자 레이블이 있는 버튼 윤곽처럼 경계 없이도 알아볼 수 있는 곳에만 쓴다. "
             "경계로 알아봐야 하는 컨트롤에는 color-input-border·color-border-gray-dark를 쓴다(COLOR-003).")
WARN_KRDS = " ⚠ 기준 미달 — 원본(KRDS) 값 그대로 둔다: {}."
WARN_OTHER = " ⚠ 기준 미달 — 이 조합으로 쓰지 않는다: {}."


# ---------------- 입력 ----------------
def parse_css(text: str) -> dict:
    """tokens.css → {"root": {...}, 선택자: {...}, "pc": {...}}. @media 안 블록은 "<media> / <선택자>" 로 읽어 PC 만 쓴다."""
    blocks: dict = {}
    stack: list = []
    for line in text.splitlines():
        s = line.strip()
        if s.endswith("{"):
            stack.append(s[:-1].strip())
            continue
        if s == "}":
            if stack:
                stack.pop()
            continue
        m = re.match(r"--([a-z0-9_-]+):\s*(.+);$", s)
        if m and stack:
            key = " / ".join(stack)
            blocks.setdefault(key, {})[m.group(1)] = m.group(2)
    out = {"root": blocks.get(":root", {}), "pc": blocks.get(f"{PC_MEDIA} / :root", {})}
    for sel in MODE_SELECTORS.values():
        if sel:
            out[sel] = blocks.get(sel, {})
    return out


def mode_values(blocks: dict, modes: list[str]) -> dict:
    vals = {}
    for m in modes:
        d = dict(blocks["root"])
        sel = MODE_SELECTORS[m]
        if sel:
            if not blocks.get(sel):
                raise ValueError(f"tokens.css 에 {m} 모드 블록({sel})이 없다")
            d.update(blocks[sel])
        vals[m] = d
    return vals


def load_fonts(text: str) -> list[dict]:
    fonts = []
    for body in re.findall(r"@font-face\s*\{([^}]*)\}", text):
        d = dict((k.strip(), v.strip()) for k, v in re.findall(r"([a-z-]+)\s*:\s*([^;]+);", body))
        src = re.search(r'url\("([^"]+)"\)', d["src"]).group(1)
        f = {"family": d["font-family"].strip('"\''), "file": src, "weight": d["font-weight"], "style": d.get("font-style", "normal")}
        if "unicode-range" in d:
            f["unicodeRange"] = d["unicode-range"]
        fonts.append(f)
    return fonts


# ---------------- 값 ----------------
def ds_color(v: str) -> str:
    """CSS 값 → 디자인 시스템 표기: var(--x) → {x}, 16진수 소문자, rgb(r g b / a) → rgba(r, g, b, a)."""
    v = v.strip()
    m = re.fullmatch(r"var\(--([a-z0-9_-]+)\)", v)
    if m:
        return "{%s}" % m.group(1)
    if v.startswith("#"):
        return v.lower()
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)\s*(?:[/,]\s*([\d.]+))?\s*\)", v)
    if m:
        r, g, b, a = m.groups()
        return f"rgba({r}, {g}, {b}, {float(a or 1):g})"
    return v


def literal(name: str, d: dict, depth: int = 0) -> str:
    v = d[name].strip()
    if depth > 20:
        raise ValueError(f"var() 순환: {name}")
    return re.sub(r"var\(--([a-z0-9_-]+)\)", lambda m: literal(m.group(1), d, depth + 1), v)


def shadow_value(name: str, d: dict) -> str:
    def col(m):
        c = cg.rgba(m.group(1), d)
        return "rgba(%d, %d, %d, %s)" % (c[0], c[1], c[2], f"{round(c[3], 4):g}")
    return re.sub(r"var\(--([a-z0-9_-]+)\)", col, d[name])


def resolve(name: str, blocks: dict, vals: dict) -> tuple[str, dict]:
    """디자인 시스템 토큰 이름 → (기준 이름, 값을 읽을 모드별 dict). -pc 는 PC 블록, -high-contrast 는 선명한 화면 블록."""
    if name in blocks["root"]:
        return name, vals
    if name.endswith("-pc") and name[:-3] in blocks["pc"]:
        d = {**blocks["root"], **blocks["pc"]}
        return name[:-3], {m: d for m in vals}
    if name.endswith("-high-contrast") and "high-contrast" in vals and name[:-14] in vals["high-contrast"]:
        d = vals["high-contrast"]
        return name[:-14], {m: d for m in vals}
    raise KeyError(f"tokens/design-system.yaml 의 {name} 가 토큰 빌드에 없다")


def themed(per_mode: dict):
    vs = list(per_mode.values())
    return vs[0] if all(v == vs[0] for v in vs) else per_mode


# ---------------- 대비 ----------------
def fmt(r: float) -> str:
    s = f"{cg.floor1(r):.1f}"
    return (s[:-2] if s.endswith(".0") else s) + ":1"


def need(fg: str, mode: str, usage: str, name: str) -> float | None:
    """디자인 시스템 설명의 기준 미달 표시용 기준(대비 게이트 tokens/contrast.yaml 과 같은 수치)."""
    if "disabled" in fg or ("대비 요구 예외" in usage and fg == name):
        return None
    if fg.startswith(("color-text-", "color-link-")):
        return 7 if mode == "high-contrast" else 4.5
    if fg.startswith("color-icon-"):
        return None if fg == "color-icon-gray-fill" else 3
    if fg.startswith(("color-graphic-", "color-element-", "color-action-")) and fg == name:
        return None if "옅은 단계" in usage else 3
    if fg == "color-input-border":
        return 3
    return None


def krds_original(mode: str, fg: str, bg: str, exceptions: set) -> bool:
    """선명한 화면은 브랜드와 무관한 KRDS 원본 모드다. 다른 모드는 대비 게이트 예외(tokens/contrast.yaml)에 KRDS 원본으로 적힌 짝만."""
    return mode == "high-contrast" or (mode, fg, bg) in exceptions


def render_color_usage(name: str, spec: dict, vals: dict, modes: list[str], exceptions: set = frozenset()) -> tuple[str, list]:
    u = spec["usage"]
    fails: list = []
    if "contrast" in spec:
        c = spec["contrast"]
        parts, mins = [], []
        for other in c["with"]:
            fg, bg = (name, other) if c["role"] == "fg" else (other, name)
            rs = []
            for m in modes:
                r = cg.pair_ratio(vals[m], fg, bg)
                rs.append(fmt(r))
                mins.append(cg.floor1(r))
                n = need(fg, m, u, name)
                if n and cg.floor1(r) < n:
                    fails.append((krds_original(m, fg, bg, exceptions), f"{other} {MODE_LABEL[m]} {fmt(r)}"))
            parts.append(f"{other} " + " / ".join(rs))
        head = f"{HEAD[c['role']]}({' / '.join(MODE_LABEL[m] for m in modes)}): "
        u = u.replace("{contrast}", head + "; ".join(parts))
        warn = ""
        other_fails = [t for k, t in fails if not k]
        krds_fails = [t for k, t in fails if k]
        if krds_fails:
            warn += WARN_KRDS.format(", ".join(krds_fails))
        if other_fails:
            warn += WARN_OTHER.format(", ".join(other_fails))
        u = u.replace("{warn}", warn)
        if "{border}" in u:
            u = u.replace("{border}", BORDER_HI if min(mins) >= 3 else BORDER_LO)
    if "{white_black}" in u:
        col = cg.rgba(name, vals[modes[0]])
        w, k = (255, 255, 255, 1.0), (0, 0, 0, 1.0)
        u = u.replace("{white_black}", f"흰색 대비 {fmt(cg.ratio(col, w))}, 검정 대비 {fmt(cg.ratio(col, k))}")
    left = re.findall(r"\{(contrast|warn|border|white_black)\}", u)
    if left:
        raise ValueError(f"{name}: 채우지 못한 자리표시 {left} (contrast 짝이 필요한 자리표시인지 확인)")
    return u, fails


# ---------------- 조립 ----------------
def git_ref() -> str:
    try:
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
        return f"{branch}@{head}" + (" + 작업 트리(미커밋)" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def build(content: dict, css_text: str, fonts_text: str | None, modes: list[str] | None = None,
          synced: str | None = None, ref: str | None = None) -> tuple[dict, dict]:
    """→ (tokens.json 내용, 기준 미달 보고 {토큰: [문장]})"""
    modes = modes or [t["id"] for t in content["themes"]]
    unknown = [m for m in modes if m not in MODE_SELECTORS]
    if unknown:
        raise ValueError(f"알 수 없는 테마 id: {unknown} (가능: {list(MODE_SELECTORS)})")
    blocks = parse_css(css_text)
    vals = mode_values(blocks, modes)
    exceptions = {(e["mode"], e["fg"], e["bg"]) for e in cg.load_config().get("exceptions", [])}

    # 정본 ↔ 토큰 빌드 대응: 정본에 없는 토큰은 오류(설명 없이 디자인 시스템에 빠지지 않게)
    listed = {n for g in content["groups"].values() for n in g["tokens"]}
    missing = sorted(n for n in blocks["root"] if n not in listed and n != "font-family-base")
    if missing:
        raise KeyError("토큰 빌드에 있는데 tokens/design-system.yaml 에 설명이 없다: " + ", ".join(missing))
    for g in content["groups"].values():
        for n, spec in g["tokens"].items():
            for other in spec.get("contrast", {}).get("with", []):
                if other not in blocks["root"]:
                    raise KeyError(f"{n}: 대비 짝 {other} 가 토큰 빌드에 없다")

    pkg = json.loads((REPO / "package.json").read_text(encoding="utf-8"))
    out: dict = {
        "name": content["name"],
        "version": content["version"],
        "meta": {
            "source": "local",
            "repo": "ngenieer/ux-baseline",
            "ref": ref if ref is not None else git_ref(),
            "version": pkg["version"],
            "paths": {
                "tokens": ["tokens/build/tokens.css", "tokens/ux-baseline.tokens.json", "tokens/design-system.yaml", "themes/zinc.theme.json"],
                "docs": ["README.md", "docs/theming.md", "dist/core.md", "dist/components/*.md"],
                "components": ["components/*.yaml"],
                "fonts": ["tokens/fonts.css", "tokens/fonts/pretendard/ (Pretendard 1.3.9, SIL OFL 1.1)"],
            },
            "synced": synced or date.today().isoformat(),
        },
    }
    report: dict = {}
    for gname, g in content["groups"].items():
        toks = []
        for n, spec in g["tokens"].items():
            base, src = resolve(n, blocks, vals)
            if gname == "color":
                value = themed({m: ds_color(src[m][base]) for m in modes})
                usage, fails = render_color_usage(n, spec, vals, modes, exceptions)
                if fails:
                    report[n] = [t for _, t in fails]
            elif gname == "shadow":
                value = themed({m: shadow_value(base, src[m]) for m in modes})
                usage = spec["usage"]
            else:
                value = literal(base, src[modes[0]])
                usage = spec["usage"]
            toks.append({"name": n, "value": value, "usage": usage})
        entry = {}
        if gname == "color":
            entry["themes"] = [t for t in content["themes"] if t["id"] in modes]
        if g.get("note"):
            entry["note"] = g["note"]
        entry["tokens"] = toks
        out[gname] = entry
        if gname == "color":
            out["type"] = None  # 자리 — 게시본과 같은 순서(color 다음 type)
    out["type"] = build_type(content, blocks, fonts_text)
    return out, report


def build_type(content: dict, blocks: dict, fonts_text: str | None) -> dict:
    root, pc = blocks["root"], blocks["pc"]
    lh = float(literal("font-line-height-base", root)) if content["type"]["groups"] else None
    groups = []
    for gr in content["type"]["groups"]:
        styles = []
        for s in gr["styles"]:
            tok = f"font-size-{s['name']}"
            size = literal(tok, root)
            weight = int(literal(f"font-weight-{s['weight']}", root))
            usage = f"var(--{tok}) · 행간 {lh:g} · 굵기 {weight}."
            pc_size = literal(tok, {**root, **pc}) if tok in pc else size
            if pc_size != size:  # PC 값이 다를 때만 적는다
                usage += f" 1024px 이상에서 {tok}-pc({pc_size}). 클래스 .{s['name']} 도 토큰을 따라 커진다."
            styles.append({"name": s["name"], "fontSize": size, "lineHeight": lh if lh != int(lh) else int(lh),
                           "fontWeight": weight, "sample": s["sample"], "usage": usage})
        groups.append({"name": gr["name"], "family": gr["family"], "styles": styles})
    return {
        "fonts": load_fonts(fonts_text) if fonts_text else [],
        "families": {"family-base": root["font-family-base"]} if content["type"]["groups"] or "font-family-base" in root else {},
        "groups": groups,
    }


def render_css(d: dict) -> str:
    """tokens.json → 디자인 시스템 tokens.css. 모드마다 값이 다른 토큰만 모드 블록에 쓴다."""
    def r(v):
        m = re.fullmatch(r"\{([^}]+)\}", str(v))
        return f"var(--{m.group(1)})" if m else str(v)
    themes = [t["id"] for t in d["color"]["themes"]]
    groups = [(g, v) for g, v in d.items() if isinstance(v, dict) and "tokens" in v]
    out = ["/* UX Baseline design system — generated from tokens.json */"]
    for i, th in enumerate(themes):
        out.append(':root, [data-theme="light"] {' if i == 0 else f'[data-theme="{th}"] {{')
        for g, v in groups:
            if g not in THEMED_GROUPS:
                continue
            for t in v["tokens"]:
                val = t["value"]
                if isinstance(val, dict):
                    out.append(f"  --{t['name']}: {r(val[th])};")
                elif i == 0:
                    out.append(f"  --{t['name']}: {r(val)};")
        out.append("}")
    out.append(":root {")
    for g, v in groups:
        if g in THEMED_GROUPS:
            continue
        for t in v["tokens"]:
            out.append(f"  --{t['name']}: {r(t['value'])};")
    for k, v in d["type"]["families"].items():
        out.append(f"  --font-{k}: {v};")
    out.append("}")
    for gr in d["type"]["groups"]:
        for s in gr["styles"]:
            out.append(f".{s['name']} {{ font-family: var(--font-{gr['family']}); font-size: {s['fontSize']}; "
                       f"line-height: {s['lineHeight']}; font-weight: {s['fontWeight']}; }}")
    for f in d["type"]["fonts"]:
        ur = f" unicode-range: {f['unicodeRange']};" if f.get("unicodeRange") else ""
        out.append(f'@font-face {{ font-family: "{f["family"]}"; src: url("{f["file"]}") format("woff2"); '
                   f'font-weight: {f["weight"]}; font-style: {f["style"]}; font-display: swap;{ur} }}')
    return "\n".join(out) + "\n"


def load_content(path: Path = CONTENT) -> dict:
    c = yaml.safe_load(path.read_text(encoding="utf-8"))
    ids = [t["id"] for t in c["themes"]]
    if ids[0] != "light" or len(set(ids)) != len(ids):
        raise ValueError(f"themes: 첫 테마는 light, id 는 겹치지 않아야 한다: {ids}")
    for g, v in c["groups"].items():
        for n, spec in v["tokens"].items():
            if ("{contrast}" in spec["usage"]) != ("contrast" in spec):
                raise ValueError(f"{n}: {{contrast}} 자리표시와 contrast 짝은 함께 있어야 한다")
            if "contrast" in spec and spec["contrast"].get("role") not in HEAD:
                raise ValueError(f"{n}: contrast.role 은 fg·bg")
            if g != "color" and re.search(r"\{(contrast|warn|border|white_black)\}", spec["usage"]):
                raise ValueError(f"{n}: 자리표시는 color 묶음에서만 쓴다")
    return c


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, help="출력 폴더(tokens.json·tokens.css·fonts/)")
    ap.add_argument("--check", action="store_true", help="만들지 않고 검사만")
    ap.add_argument("--css", type=Path, default=CSS)
    ap.add_argument("--date", help="meta.synced (기본: 오늘)")
    args = ap.parse_args()
    if not args.out and not args.check:
        ap.error("--out 또는 --check")
    content = load_content()
    tokens, report = build(content, args.css.read_text(encoding="utf-8"), FONTS_CSS.read_text(encoding="utf-8"), synced=args.date)
    n = sum(len(v["tokens"]) for v in tokens.values() if isinstance(v, dict) and "tokens" in v)
    for k, v in report.items():
        print(f"기준 미달 표시 {k}: {', '.join(v)}")
    if args.check:
        print(f"디자인 시스템 정본 검사 통과: 토큰 {n}개, 테마 {', '.join(t['id'] for t in content['themes'])}, 기준 미달 표시 {len(report)}개")
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "tokens.json").write_text(json.dumps(tokens, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (args.out / "tokens.css").write_text(render_css(tokens), encoding="utf-8")
    dst = args.out / "fonts/pretendard"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(FONTS_DIR, dst)
    print(f"디자인 시스템 토큰 {n}개 → {args.out}/tokens.json, tokens.css, fonts/pretendard/ (기준 미달 표시 {len(report)}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
