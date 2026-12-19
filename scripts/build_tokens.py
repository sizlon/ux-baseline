#!/usr/bin/env python3
"""디자인 토큰 빌드: KRDS 원본 + 체계 추가 토큰 → DTCG 2025.10 JSON + CSS 변수.

입력
  tokens/vendor/krds/transformed_tokens.json   KRDS 원본 (Tokens Studio 형식, 1rem = 10px)
  tokens/system.tokens.json                    이 체계가 추가로 정의한 토큰 (DTCG, 1rem = 16px)
  tokens/semantic.additions.json               KRDS 에 없는 의미 토큰(예: color-text-on-primary)
  tokens/base.fixes.json                       모든 테마에 먼저 적용하는 접근성 보정(선명한 화면 연결 등)
  themes/<이름>.theme.json                     테마 — 브랜드·집 스타일 값 덮어쓰기(기본 zinc). extends 로 다른 테마를 물려받는다.
                                               brand.colors 의 기준색에서 팔레트를 생성할 수 있다(scripts/palette_gen.py).
  locales/<lang>.pack.json                     언어 팩 — 글꼴·줄 간격·줄바꿈(브랜드 테마와 따로). tokens.css 끝에 언어 블록으로 나간다.
  (KRDS 원본은 그대로 두고 값·연결만 바꾼다. 토큰 이름·구조는 바꾸지 않는다.)
출력
  tokens/ux-baseline.tokens.json               통합 DTCG 토큰 (1rem = 16px로 환산)
  tokens/build/tokens.css                      CSS 변수 (:root, 다크, 고대비 테마, PC 반응형)

다크 모드: KRDS 에 없다. 밝은 화면 의미 토큰에서 만든다(derive_dark) — 같은 팔레트 계열 안에서 단계를 뒤집는다
  (5↔95, 0↔100, 50 은 그대로). static·on- 토큰, alpha 계열, 팔레트를 거치지 않은 값은 그대로 둔다.
  테마는 theme.dark.* 로 값을 고르고, 대비 게이트가 다크도 검사·보정한다.
  런타임: 시스템 설정(prefers-color-scheme: dark) 또는 <html data-color-scheme="dark">. data-color-scheme="light" 는 시스템 설정을 끈다.
  선명한 화면(data-theme="high-contrast")은 맨 뒤에 와서 다크보다 우선한다.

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contrast_gate as gate  # noqa: E402
import palette_gen  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
KRDS = REPO / "tokens/vendor/krds/transformed_tokens.json"
ADDITIONS = REPO / "tokens/semantic.additions.json"
LOCALES = REPO / "locales"
DEFAULT_LOCALE = "ko"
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
# palette: 이 모드의 의미 토큰이 가리키는 팔레트 모드(자동 보정이 단계를 찾는 곳). derive: KRDS 에 없어 다른 모드에서 만든다.
# media: 이 블록을 시스템 설정 미디어 쿼리 안에도 한 번 더 낸다(media_selector 로).
MODES = [
    {"key": "light", "krds": "light", "palette_prefix": "", "palette": "light", "selector": None, "themable": True,
     "comment": None},
    {"key": "dark", "krds": None, "palette_prefix": None, "palette": "light", "derive": "light",
     "selector": ':root[data-color-scheme="dark"]', "media": "(prefers-color-scheme: dark)",
     "media_selector": ':root:not([data-color-scheme="light"])', "color_scheme": "dark", "themable": True,
     "comment": "/* 다크 모드: 시스템 설정(prefers-color-scheme: dark) 또는 <html data-color-scheme=\"dark\">. data-color-scheme=\"light\" 는 시스템 설정을 끈다 */"},
    {"key": "high-contrast", "krds": "high-contrast", "palette_prefix": "hc", "palette": "high-contrast",
     "selector": ':root[data-theme="high-contrast"]', "color_scheme": "dark",   # KRDS 선명한 화면은 검은 바탕
     "themable": False, "comment": "/* 고대비(선명한 화면) 모드: <html data-theme=\"high-contrast\"> */"},
]
MODE_BY_KRDS = {m["krds"]: m for m in MODES if m["krds"]}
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


def build(theme: str | Path = DEFAULT_THEME, fixes: list | None = None, locales: list | None = None) -> dict:
    """fixes 에 리스트를 주면 대비 자동 보정 내역을 담는다. 보정 뒤에도 남는 미달은 ContrastError.
    locales 에 리스트를 주면 테마 값을 반영한 언어 팩을 담는다(build_css 에 넘긴다)."""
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
    add_tokens(tokens, json.loads(ADDITIONS.read_text(encoding="utf-8"))["tokens"])
    apply_overrides(tokens, json.loads(BASE_FIXES.read_text(encoding="utf-8"))["overrides"])
    # 테마의 팔레트·밝은 화면 값을 먼저 넣고, 그 결과에서 다크를 만든 뒤, 테마의 다크 값을 넣는다
    loaded = load_theme(theme)
    overrides = loaded["overrides"]
    if "font.family.base" in overrides:
        raise ValueError("font.family.base 는 테마 overrides 에서 바꾸지 않는다 — 테마의 locales.<lang>.font_family 로 바꾼다")
    packs = load_locales()
    default = next((p for p in packs if p["lang"] == DEFAULT_LOCALE), None)
    if default is None:
        raise FileNotFoundError(f"기본 언어 팩 없음: locales/{DEFAULT_LOCALE}.pack.json")
    if tokens["font"]["family"]["base"]["$value"] != default["font_family"]:
        raise ValueError(f"tokens/system.tokens.json 의 font.family.base 가 기본 언어 팩({DEFAULT_LOCALE})의 font_family 와 다르다 — 둘을 같게 맞출 것")
    packs = merge_locales(packs, loaded.get("locales", {}))
    tokens["font"]["family"]["base"]["$value"] = next(p for p in packs if p["lang"] == DEFAULT_LOCALE)["font_family"]
    if locales is not None:
        locales.extend(packs)
    derived = [m for m in MODES if m.get("derive")]
    later = {k: v for k, v in overrides.items() if any(k.startswith(f"theme.{m['key']}.") for m in derived)}
    apply_overrides(tokens, {k: v for k, v in overrides.items() if k not in later})
    for m in derived:
        tokens["theme"][m["key"]] = derive_dark(tokens, m["derive"], m["key"])
    apply_overrides(tokens, later)
    log = autofix_contrast(tokens)
    if fixes is not None:
        fixes.extend(log)
    return tokens


def add_tokens(tokens: dict, additions: dict) -> None:
    """KRDS 에 없는 의미 토큰을 더한다. 이미 있으면 오류(값 바꾸기는 base.fixes·테마에서)."""
    for dotted, spec in additions.items():
        *parent, leaf = dotted.split(".")
        node = tokens
        for k in parent:
            if k not in node:
                raise KeyError(f"추가 토큰의 상위 그룹이 없다: {dotted}")
            node = node[k]
        if leaf in node:
            raise KeyError(f"이미 있는 토큰이다(추가가 아니라 덮어쓰기로): {dotted}")
        node[leaf] = {"$type": spec["$type"], "$value": spec["$value"], "$extensions": {"ux-baseline.source": spec["source"]}}


KEEP_IN_DARK = re.compile(r"(^|-)static($|-)|^text-on-")   # 모드와 무관한 값, 채움 위 글자(채움 쪽을 바꾼다)


def mirror_step(steps: list[str], step: str) -> str:
    """팔레트 단계를 밝기 축에서 뒤집는다(100 - 단계). 그 계열에 없는 단계면 가장 가까운 단계."""
    want = 100 - float(step)
    return min(steps, key=lambda s_: (abs(float(s_) - want), float(s_)))


def derive_dark(tokens: dict, src: str, dst: str) -> dict:
    """theme.<src> 를 복사해 색 토큰의 팔레트 단계를 뒤집은 theme.<dst> 를 만든다."""
    import copy
    out = copy.deepcopy(tokens["theme"][src])

    def walk(node, path):
        if isinstance(node, dict) and "$value" in node:
            v = node["$value"]
            m = REF.match(v) if isinstance(v, str) else None
            parts = m.group(1).split(".") if m else []
            name = "-".join(path[1:])
            node["$extensions"] = {"ux-baseline.source": f"다크: theme.{src}.{'.'.join(path)} 에서 생성"}
            if (path[0] != "color" or len(parts) != 4 or parts[0] != "palette" or parts[2] == "alpha"
                    or KEEP_IN_DARK.search(name)):
                node["$extensions"]["ux-baseline.source"] += "(그대로)"
                return
            fam = tokens["palette"][parts[1]][parts[2]]
            steps = [k for k in fam if not k.startswith("$")]
            node["$value"] = "{palette.%s.%s.%s}" % (parts[1], parts[2], mirror_step(steps, parts[3]))
            return
        if isinstance(node, dict):
            for k, c in node.items():
                if not k.startswith("$"):
                    walk(c, path + [k])
    walk(out, [])
    return out


# ---------------- 대비 게이트·자동 보정 ----------------
class ContrastError(Exception):
    pass


def mode_values(tokens: dict) -> dict:
    """{모드 key: {CSS 변수 이름(-- 없이): 값}} — 그 모드에서 실제로 쓰이는 값(:root + 모드 블록)."""
    flat = list(flatten(tokens))
    by_path = {".".join(p): p for p, _, _ in flat}
    root: dict = {}
    per: dict = {m["key"]: {} for m in MODES if m["selector"]}
    for p, t, v in flat:
        if p[0] == "responsive" and p[1] == "pc":
            continue
        val = css_value(t, v, lambda r: by_path[r])
        name = var_name(p)[2:]
        (per[p[1]] if p[0] == "theme" and p[1] in per else root)[name] = val
    return {m["key"]: {**root, **per.get(m["key"], {})} for m in MODES}


def _node(tokens: dict, path: tuple):
    n = tokens
    for k in path:
        n = n[k]
    return n


def _step_of(v) -> tuple | None:
    m = REF.match(v) if isinstance(v, str) else None
    parts = m.group(1).split(".") if m else []
    return (parts[2], parts[3]) if len(parts) == 4 and parts[0] == "palette" else None


def _keep_state_order(tokens: dict, key: str, sem: dict, before: dict, pairs: dict, cfg: dict, log: list, pkey: str) -> None:
    """X·X-hover·X-pressed 가 보정으로 같은 단계에 모이면, 원래 방향(진해지는 쪽)으로 한 단계씩 벌린다(COLOR-007)."""
    for base in [n for n in sem if f"{n}-hover" in sem and f"{n}-pressed" in sem]:
        names = [base, f"{base}-hover", f"{base}-pressed"]
        orig = [_step_of(before[n]) for n in names]
        now = [_step_of(_node(tokens, sem[n])["$value"]) for n in names]
        if None in orig or None in now or len({f for f, _ in orig + now}) != 1:
            continue
        fam = orig[0][0]
        steps = sorted((k for k in _node(tokens, ("palette", pkey, fam)) if not k.startswith("$")), key=float)
        oi = [steps.index(s_) for _, s_ in orig]
        ni = [steps.index(s_) for _, s_ in now]
        direction = 1 if oi[1] > oi[0] else -1 if oi[1] < oi[0] else 0
        if not direction or all((ni[i + 1] - ni[i]) * direction > 0 for i in range(2)):
            continue
        for i in (1, 2):
            if (ni[i] - ni[i - 1]) * direction > 0:
                continue
            node = _node(tokens, sem[names[i]])
            old = node["$value"]
            j = ni[i - 1] + direction
            while 0 <= j < len(steps):
                node["$value"] = "{palette.%s.%s.%s}" % (pkey, fam, steps[j])
                if not gate.failures(gate.evaluate({key: mode_values(tokens)[key]}, pairs, cfg, only={names[i]})):
                    break
                j += direction
            else:
                node["$value"] = old
                raise ContrastError(f"상태 단계를 벌릴 수 없다(palette.{pkey}.{fam} 끝에 닿음): {names[i]} — 기본색을 덜 극단적인 단계로 정할 것")
            ni[i] = j
            node.setdefault("$extensions", {})["ux-baseline.contrast-fix"] = f"{old} → {node['$value']}"
            log.append({"mode": key, "token": names[i], "from": old, "to": node["$value"],
                        "because": f"상태 순서 유지(COLOR-007): {names[i - 1]} 과 같은 단계가 됐다"})


def autofix_contrast(tokens: dict, cfg: dict | None = None, pairs: dict | None = None) -> list[dict]:
    """테마가 바꿀 수 있는 모드에서 미달 짝을 같은 팔레트 계열의 가장 가까운 통과 단계로 다시 잇는다.
    채움 위 글자(반전·static·on-)는 글자 대신 바탕(채움)을 옮긴다. 공통 모드(선명한 화면)는 보정하지 않는다.
    보정 뒤에도 남은 미달(예외 목록 밖)은 ContrastError."""
    cfg = cfg or gate.load_config()
    values = mode_values(tokens)
    pairs = pairs if pairs is not None else gate.collect_pairs(cfg, tokens=set(values[MODES[0]["key"]]))
    log: list[dict] = []
    for m in MODES:
        if not m["themable"]:
            continue
        key = m["key"]
        sem = {var_name(p)[2:]: p for p, _, _ in flatten(tokens) if p[:2] == ("theme", key)}
        before = {n: _node(tokens, p)["$value"] for n, p in sem.items()}
        for _round in range(30):
            bad = gate.failures(gate.evaluate({key: mode_values(tokens)[key]}, pairs, cfg))
            if not bad:
                break
            r = bad[0]
            target = r.pair.bg if gate.ON_FILL.search(r.pair.fg) else r.pair.fg
            path = sem.get(target)
            ref = REF.match(_node(tokens, path)["$value"]) if path and isinstance(_node(tokens, path)["$value"], str) else None
            pal = ref.group(1).split(".") if ref else []
            # 같은 팔레트 모드·계열 안에서만 옮긴다(KRDS 는 일부 밝은 화면 토큰이 선명한 화면 팔레트를 가리킨다)
            pkey = pal[1] if len(pal) == 4 else m["palette"]
            if not (len(pal) == 4 and pal[0] == "palette"):
                raise ContrastError("자동 보정 불가(팔레트 단계에 바로 연결된 토큰이 아니다): " + gate.describe(r))
            fam = _node(tokens, ("palette", pkey, pal[2]))
            steps = sorted((k for k in fam if not k.startswith("$")), key=lambda x: float(x))
            cur = steps.index(pal[3])
            node = _node(tokens, path)
            old = node["$value"]
            chosen = None
            for step in sorted(steps, key=lambda s_: (abs(steps.index(s_) - cur), steps.index(s_))):
                if step == pal[3]:
                    continue
                node["$value"] = "{palette.%s.%s.%s}" % (pkey, pal[2], step)
                if not gate.failures(gate.evaluate({key: mode_values(tokens)[key]}, pairs, cfg, only={target})):
                    chosen = step
                    break
            if chosen is None:
                node["$value"] = old
                raise ContrastError(f"자동 보정 불가(같은 계열 palette.{pkey}.{pal[2]} 에 통과 단계가 없다): " + gate.describe(r))
            node.setdefault("$extensions", {})["ux-baseline.contrast-fix"] = f"{old} → {node['$value']}"
            log.append({"mode": key, "token": target, "from": old, "to": node["$value"],
                        "because": gate.describe(r)})
        else:
            raise ContrastError("자동 보정이 끝나지 않는다(30회 초과)")
        if log:
            _keep_state_order(tokens, key, sem, before, pairs, cfg, log, m["palette"])
    left = gate.failures(gate.evaluate(mode_values(tokens), pairs, cfg))
    if left:
        raise ContrastError("대비 미달(자동 보정 대상 밖 — 공통 모드는 tokens/base.fixes.json, 알려진 미달은 tokens/contrast.yaml exceptions):\n  "
                            + "\n  ".join(gate.describe(r) for r in left))
    return log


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
    from jsonschema import Draft202012Validator
    schema = json.loads((REPO / "schema/theme.schema.json").read_text(encoding="utf-8"))
    errs = sorted(Draft202012Validator(schema).iter_errors(t), key=lambda e: list(e.absolute_path))
    if errs:
        raise ValueError(f"테마 {path.name} 형식 오류(schema/theme.schema.json): " + "; ".join(
            f"{'.'.join(map(str, e.absolute_path)) or '(최상위)'}: {e.message}" for e in errs[:5]))
    merged: dict = {}
    if t.get("extends"):
        merged.update(load_theme(t["extends"], _seen + (path,))["overrides"])
    # 이 테마의 brand 생성 값이 물려받은 값을 덮고, 이 테마의 overrides(직접 지정)가 생성 값을 덮는다
    if t.get("brand"):
        merged.update(palette_gen.brand_overrides(t["brand"], path.name))
    merged.update(t["overrides"])
    locales: dict = {}
    if t.get("extends"):
        for lang, vals in load_theme(t["extends"], _seen + (path,)).get("locales", {}).items():
            locales.setdefault(lang, {}).update(vals)
    for lang, vals in t.get("locales", {}).items():
        locales.setdefault(lang, {}).update(vals)
    return {**t, "overrides": merged, "locales": locales}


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


LOCALE_THEMABLE = ("font_family", "line_height")


def check_locale(p: dict, where: str) -> None:
    """언어 팩 검사: 스키마, TYPO-030(마지막 generic family), TYPO-004(줄 간격 1.5 이상), keep-all 은 ko 만(TYPO-017)."""
    from jsonschema import Draft202012Validator
    v = Draft202012Validator(json.loads((REPO / "schema/locale-pack.schema.json").read_text(encoding="utf-8")))
    errs = [e.message for e in v.iter_errors(p)]
    if errs:
        raise ValueError(f"{where}: " + "; ".join(errs))
    if p["font_family"][-1] not in ("sans-serif", "serif", "monospace", "system-ui", "cursive", "fantasy"):
        raise ValueError(f"{where}: font_family 마지막은 generic family(TYPO-030)")
    if p["word_break"] == "keep-all" and p["lang"] != "ko":
        raise ValueError(f"{where}: keep-all 은 한국어에만 쓴다(TYPO-017)")


def load_locales(directory: Path = LOCALES) -> list[dict]:
    packs = []
    for f in sorted(directory.glob("*.pack.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        check_locale(p, f"언어 팩 {f.name}")
        if f.name != f"{p['lang']}.pack.json":
            raise ValueError(f"언어 팩 파일 이름은 <lang>.pack.json: {f.name} (lang {p['lang']})")
        packs.append(p)
    return packs


def merge_locales(packs: list[dict], theme_locales: dict) -> list[dict]:
    """테마의 locales.<lang> 값(font_family·line_height)을 언어 팩에 덮는다. 없는 언어·다른 키는 오류."""
    by = {p["lang"]: dict(p) for p in packs}
    for lang, vals in theme_locales.items():
        if lang not in by:
            raise KeyError(f"테마 locales.{lang}: 언어 팩 locales/{lang}.pack.json 이 없다")
        bad = set(vals) - set(LOCALE_THEMABLE)
        if bad:
            raise KeyError(f"테마 locales.{lang}: 바꿀 수 있는 것은 {', '.join(LOCALE_THEMABLE)} 뿐 — {', '.join(sorted(bad))}")
        by[lang].update(vals)
        check_locale(by[lang], f"테마 locales.{lang}")
    return [by[p["lang"]] for p in packs]


def locale_css(packs: list[dict]) -> list[str]:
    fam = lambda xs: css_value("fontFamily", xs, None)  # noqa: E731
    out = ["/* 언어 팩(locales/*.pack.json) — lang 속성으로 전환한다. lang 을 단 요소에서 글꼴·줄바꿈을 다시 지정해 자손이 물려받게 한다",
           "   (:lang() 으로 모든 요소에 걸면 code 의 고정폭 같은 기본 글꼴까지 덮는다). 한국어 안의 다른 언어(lang=\"ja\" 등)는 자기 블록의",
           "   word-break 로 keep-all 상속을 끊는다. keep-all 은 [lang|=\"ko\"] 블록에서만 쓴다(TYPO-017). 글자 방향은 dir 속성으로 정한다. */"]
    for p in packs:
        body = [f"  --font-family-base: {fam(p['font_family'])};", "  font-family: var(--font-family-base);"]
        if p.get("line_height") is not None:
            body += [f"  --font-line-height-base: {p['line_height']:g};", "  line-height: var(--font-line-height-base);"]
        body.append(f"  word-break: {p['word_break']};")
        out += [f'[lang|="{p["lang"]}"] {{', *body, "}"]
    return out + [""]


def build_css(tokens: dict, locales: list | None = None) -> str:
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
        if not m["selector"]:
            continue
        body = ([f'  color-scheme: {m["color_scheme"]};'] if m.get("color_scheme") else []) + modes[m["key"]]
        mode_blocks.append(m["comment"])
        if m.get("media"):
            mode_blocks += [f'@media {m["media"]} {{', f'  {m["media_selector"]} {{', *["  " + x for x in body], "  }", "}"]
        mode_blocks += [f'{m["selector"]} {{', *body, "}", ""]
    return "\n".join([
        "/* ux-baseline 디자인 토큰 — 자동 생성(scripts/build_tokens.py). 직접 고치지 않는다. */",
        "/* 1rem = 16px(브라우저 기본) 기준. 루트 font-size 를 px로 고정하지 않는다(TYPO-026). */",
        ":root {", *root, "}", "",
        *mode_blocks,
        f"/* PC(뷰포트 {PC_MIN_WIDTH} 이상) 글자·레이아웃 간격 */",
        f"@media (min-width: {PC_MIN_WIDTH}) {{", "  :root {", *["  " + x for x in pc], "  }", "}", "",
        *locale_css(load_locales() if locales is None else locales)])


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
    ap.add_argument("--report", type=Path, help="대비 자동 보정 보고(Markdown) 출력 경로")
    args = ap.parse_args()
    global OUT_CSS, OUT_JSON
    if args.out_css:
        OUT_CSS = args.out_css.resolve()
    if args.out_json:
        OUT_JSON = args.out_json.resolve()
    if args.theme != DEFAULT_THEME and not (args.out_css and args.out_json):
        ap.error("기본이 아닌 테마는 --out-css 와 --out-json 을 함께 준다(저장소 기본 산출물은 zinc 테마)")
    fixes: list = []
    packs: list = []
    try:
        tokens = build(args.theme, fixes, packs)
    except ContrastError as e:
        print(f"대비 게이트 실패: {e}")
        return 1
    for f in fixes:
        print(f"대비 자동 보정 [{f['mode']}] {f['token']}: {f['from']} → {f['to']}  (원인: {f['because']})")
    if args.report:
        args.report.write_text("# 대비 자동 보정 보고\n\n" + ("".join(
            f"- [{f['mode']}] `{f['token']}`: `{f['from']}` → `{f['to']}` — {f['because']}\n" for f in fixes) or "보정 없음\n"),
            encoding="utf-8")
    out_json = json.dumps(tokens, ensure_ascii=False, indent=2) + "\n"
    out_css = build_css(tokens, packs)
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
