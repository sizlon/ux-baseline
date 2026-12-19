// ux-baseline 자체 stylelint 규칙. 내장 규칙으로 표현할 수 없는 확정 룰을 검사한다.
// 각 규칙 이름 옆 주석의 ID가 근거 룰이다.
import stylelint from "stylelint";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const { createPlugin, utils: { report, ruleMessages, validateOptions } } = stylelint;
const NS = "ux-baseline";

// 스크린 리더 전용(시각적으로 숨긴) 텍스트 클래스. 프로젝트에서 다른 이름을 쓰면 classNames 옵션으로 바꾼다.
const DEFAULT_SR_CLASSES = ["sr-only", "visually-hidden", "screen-out", "blind", "a11y-hidden"];

const isZero = (v) => /^(0|0(\.0+)?[a-z%]*)$/i.test(v.trim());
const isNone = (v) => /^(none|0|0px)$/i.test(v.trim());

function srSelector(selector, classes) {
  return classes.some((c) => new RegExp(`\\.${c}(?![\\w-])`).test(selector));
}

function makeRule(name, messages, check) {
  const ruleName = `${NS}/${name}`;
  const msgs = ruleMessages(ruleName, messages);
  const rule = (primary, secondary = {}) => (root, result) => {
    if (!validateOptions(result, ruleName, { actual: primary, possible: [true] })) return;
    check({ root, result, ruleName, msgs, options: secondary });
  };
  rule.ruleName = ruleName;
  rule.messages = msgs;
  return createPlugin(ruleName, rule);
}

// A11Y-016 — outline: none/0 은 같은 상태의 대체 초점 표시가 있어야 한다
const FOCUS_REPLACEMENT = /^(box-shadow|border(-.*)?|outline-(style|width|color|offset)|background(-color)?|text-decoration(-.*)?)$/;
const noOutlineNone = makeRule(
  "no-outline-none-without-replacement",
  { rejected: (sel) => `"${sel}" 에서 outline 을 없앴는데 대체 초점 표시가 없다 (A11Y-016)` },
  ({ root, result, ruleName, msgs }) => {
    const focusReplacements = new Set(); // :focus 가 붙은 선택자의 기본 선택자 중 대체 표시가 있는 것
    root.walkRules((r) => {
      if (!/:focus/.test(r.selector)) return;
      let has = false;
      r.walkDecls((d) => {
        if (FOCUS_REPLACEMENT.test(d.prop) && !isNone(d.value)) has = true;
        if (d.prop === "outline" && !isNone(d.value)) has = true;
      });
      if (has) for (const s of r.selectors) focusReplacements.add(s.replace(/:focus(-visible|-within)?/g, "").trim());
    });
    root.walkDecls("outline", (d) => {
      if (!isNone(d.value)) return;
      const r = d.parent;
      if (r.type !== "rule") return;
      let replaced;
      if (/:focus/.test(r.selector)) {
        replaced = r.nodes.some((n) => n.type === "decl" && FOCUS_REPLACEMENT.test(n.prop) && !isNone(n.value));
      } else {
        replaced = r.selectors.every((s) => focusReplacements.has(s.trim()));
      }
      if (!replaced) report({ ruleName, result, node: d, message: msgs.rejected(r.selector) });
    });
  }
);

// A11Y-046 — 스크린 리더 전용 클래스에 display:none·visibility:hidden 금지
const srNoHidden = makeRule(
  "sr-only-no-display-none",
  { rejected: (p, v) => `스크린 리더 전용 클래스에 ${p}: ${v} 를 쓰면 스크린 리더도 읽지 못한다 (A11Y-046)` },
  ({ root, result, ruleName, msgs, options }) => {
    const classes = options.classNames || DEFAULT_SR_CLASSES;
    root.walkRules((r) => {
      if (!srSelector(r.selector, classes)) return;
      r.walkDecls((d) => {
        if ((d.prop === "display" && d.value.trim() === "none") || (d.prop === "visibility" && d.value.trim() === "hidden")) {
          report({ ruleName, result, node: d, message: msgs.rejected(d.prop, d.value) });
        }
      });
    });
  }
);

// A11Y-047 — 스크린 리더 전용 클래스에 width·height·font-size·line-height 0 금지
const srNoZero = makeRule(
  "sr-only-no-zero-size",
  { rejected: (p) => `스크린 리더 전용 클래스에 ${p}: 0 을 쓰면 일부 스크린 리더가 읽지 않는다 — 1px 과 clip 을 쓸 것 (A11Y-047)` },
  ({ root, result, ruleName, msgs, options }) => {
    const classes = options.classNames || DEFAULT_SR_CLASSES;
    root.walkRules((r) => {
      if (!srSelector(r.selector, classes)) return;
      r.walkDecls(/^(width|height|font-size|line-height)$/, (d) => {
        if (isZero(d.value)) report({ ruleName, result, node: d, message: msgs.rejected(d.prop) });
      });
    });
  }
);

// MOTION-012 — top·left·box-shadow 를 전환·애니메이션하지 않는다 (transform 사용)
const POSITION_PROPS = ["top", "left", "box-shadow"];
const noAnimatedPosition = makeRule(
  "no-animated-position-props",
  { rejected: (p) => `${p} 를 애니메이션하지 말고 transform 을 쓸 것 (MOTION-012)` },
  ({ root, result, ruleName, msgs }) => {
    root.walkDecls(/^transition(-property)?$/, (d) => {
      const words = d.value.toLowerCase().split(/[\s,]+/);
      for (const p of POSITION_PROPS) if (words.includes(p)) report({ ruleName, result, node: d, message: msgs.rejected(p) });
    });
    root.walkAtRules(/^(-webkit-)?keyframes$/i, (at) => {
      at.walkDecls((d) => {
        if (POSITION_PROPS.includes(d.prop.toLowerCase())) report({ ruleName, result, node: d, message: msgs.rejected(d.prop) });
      });
    });
  }
);

// ---------------------------------------------------------------------------
// 컴포넌트 범위 규칙. 대상은 선택자 안의 클래스 이름으로 찾는다.
// 기본 클래스 이름은 components/ 의 컴포넌트 규격(체계 기본 이름)이며, 프로젝트는 classNames 옵션으로 바꾼다.
const hasClass = (selector, classes) => classes.some((c) => new RegExp(`\\.${c}(?![\\w-])`).test(selector));
const lastCompound = (selector) => selector.split(/\s+|>|\+|~/).filter(Boolean).pop() || "";

// LAYOUT-044 — 표 셀에 세로 열 구분선 금지
const VERTICAL_BORDER = /^border-(left|right|inline|inline-start|inline-end)(-width|-style)?$/;
const tableNoVerticalBorder = makeRule(
  "table-cell-no-vertical-border",
  { rejected: (p) => `표 셀에 세로 구분선(${p})을 쓰지 않는다 (LAYOUT-044)` },
  ({ root, result, ruleName, msgs, options }) => {
    const allow = options.allowClasses || ["table--bordered"];
    root.walkRules((r) => {
      for (const sel of r.selectors) {
        if (!/^(td|th)(?![\w-])/.test(lastCompound(sel))) continue;
        if (hasClass(sel, allow)) continue;
        r.walkDecls(VERTICAL_BORDER, (d) => {
          if (!isNone(d.value) && !/^(none|hidden)$/i.test(d.value.trim())) report({ ruleName, result, node: d, message: msgs.rejected(d.prop) });
        });
        break;
      }
    });
  }
);

// 같은 규칙 안에 필요한 선언이 모두 있어야 하는 컴포넌트 (LAYOUT-055·NAV-021)
function requiredDecls(name, ruleId, defaults, required) {
  return makeRule(
    name,
    { missing: (sel, what) => `"${sel}" 에 ${what} 가 필요하다 (${ruleId})` },
    ({ root, result, ruleName, msgs, options }) => {
      const classes = options.classNames || defaults;
      root.walkRules((r) => {
        if (!r.selectors.some((s) => hasClass(lastCompound(s), classes))) return;
        if (/:(hover|focus|active|focus-visible|focus-within)/.test(r.selector)) return;
        const decls = {};
        r.walkDecls((d) => { decls[d.prop] = d.value.trim(); });
        for (const [prop, ok, label] of required) {
          if (!(prop in decls) || !ok(decls[prop])) report({ ruleName, result, node: r, message: msgs.missing(r.selector, label) });
        }
      });
    }
  );
}

// LAYOUT-055 — 파일 이름은 한 줄 + 말줄임표
const fileNameEllipsis = requiredDecls("file-name-ellipsis", "LAYOUT-055", ["file-item__name"], [
  ["white-space", (v) => v === "nowrap", "white-space: nowrap"],
  ["overflow", (v) => /^(hidden|clip)$/.test(v), "overflow: hidden"],
  ["text-overflow", (v) => v === "ellipsis", "text-overflow: ellipsis"],
]);

// NAV-021 — 메인 메뉴 드롭다운 높이 70vh 이하 + 자체 스크롤
const vhAtMost = (limit) => (v) => {
  const m = v.match(/^(\d+(\.\d+)?)(d|s|l)?vh$/);
  return Boolean(m) && parseFloat(m[1]) <= limit;
};
const menuPanelHeight = requiredDecls("menu-panel-max-height", "NAV-021", ["main-menu__panel"], [
  ["max-height", vhAtMost(70), "max-height: 70vh 이하"],
  ["overflow-y", (v) => /^(auto|scroll)$/.test(v), "overflow-y: auto"],
]);

// SPACE-003 — 텍스트 입력 필드 간격 토큰
const textFieldSpacing = makeRule(
  "text-field-spacing",
  { wrong: (sel, p, v) => `"${sel}" 의 ${p} 는 ${v} 여야 한다 (SPACE-003)` },
  ({ root, result, ruleName, msgs, options }) => {
    const field = options.fieldClassNames || ["text-field"];
    const input = options.inputClassNames || ["text-field__input"];
    const want = [
      [field, /^(row-)?gap$/, "var(--space-gap-3)"],
      [input, /^padding-inline$/, "var(--space-padding-6)"],
    ];
    root.walkRules((r) => {
      for (const [classes, prop, value] of want) {
        if (!r.selectors.some((s) => hasClass(lastCompound(s), classes))) continue;
        r.walkDecls(prop, (d) => {
          if (d.value.trim() !== value) report({ ruleName, result, node: d, message: msgs.wrong(r.selector, d.prop, value) });
        });
      }
    });
  }
);

// SHAPE-003 — % 반경은 원형 허용 클래스에서 50% 만
const radiusPercent = makeRule(
  "radius-percent-allowlist",
  { rejected: (sel, v) => `"${sel}" 의 border-radius ${v} — % 반경은 원형 요소(허용 클래스)의 50% 만 쓴다 (SHAPE-003)` },
  ({ root, result, ruleName, msgs, options }) => {
    const allow = options.allowClasses || ["avatar", "icon-button--circle"];
    root.walkDecls(/^border(-.*)?-radius$/, (d) => {
      if (!/%/.test(d.value)) return;
      const r = d.parent;
      const sel = r.type === "rule" ? r.selector : "";
      const allowed = r.type === "rule" && r.selectors.every((s) => hasClass(lastCompound(s), allow)) && d.value.trim() === "50%";
      if (!allowed) report({ ruleName, result, node: d, message: msgs.rejected(sel, d.value) });
    });
  }
);

// STATE-004 — 피드백 요소를 화면에 고정하지 않는다
const feedbackNotFixed = makeRule(
  "feedback-not-fixed",
  { rejected: (sel, v) => `"${sel}" 에 position: ${v} — 피드백 요소는 본문 아래·사이드에 둔다 (STATE-004)` },
  ({ root, result, ruleName, msgs, options }) => {
    const classes = options.classNames || ["feedback", "feedback__trigger"];
    root.walkRules((r) => {
      if (!r.selectors.some((s) => hasClass(lastCompound(s), classes))) return;
      r.walkDecls("position", (d) => {
        if (/^(fixed|sticky)$/i.test(d.value.trim())) report({ ruleName, result, node: d, message: msgs.rejected(r.selector, d.value) });
      });
    });
  }
);

// TYPO-018 — flex·grid 항목과 표 셀에서 overflow-wrap: break-word 대신 anywhere
const flexGridBreakWord = makeRule(
  "flex-grid-child-no-break-word",
  { rejected: (sel) => `"${sel}" 는 min-content 로 크기가 정해지는 요소다 — overflow-wrap: anywhere 를 쓴다 (TYPO-018)` },
  ({ root, result, ruleName, msgs }) => {
    const containers = new Set();
    root.walkDecls("display", (d) => {
      if (/^(inline-)?(flex|grid)$/i.test(d.value.trim()) && d.parent.type === "rule") {
        for (const s of d.parent.selectors) containers.add(s.trim());
      }
    });
    root.walkDecls(/^(overflow-wrap|word-wrap)$/, (d) => {
      if (d.value.trim() !== "break-word" || d.parent.type !== "rule") return;
      const r = d.parent;
      const hit = r.selectors.some((s) => {
        if (/^(td|th)(?![\w-])/.test(lastCompound(s))) return true;
        const m = s.match(/^(.*?)\s*>\s*[^>]+$/);
        return Boolean(m && containers.has(m[1].trim()));
      });
      if (hit) report({ ruleName, result, node: d, message: msgs.rejected(r.selector) });
    });
  }
);

// TYPO-031 — 본문 텍스트 블록 한 줄 40자(40ic) 이하
const proseMeasure = makeRule(
  "prose-max-inline-size",
  { wrong: (sel) => `"${sel}" 는 max-inline-size 를 40ic 이하로 둔다 (TYPO-031)` },
  ({ root, result, ruleName, msgs, options }) => {
    const classes = options.classNames || ["prose"];
    root.walkRules((r) => {
      if (!r.selectors.some((s) => hasClass(lastCompound(s), classes))) return;
      if (/:/.test(r.selector)) return;
      let ok = false;
      r.walkDecls(/^(max-inline-size|max-width)$/, (d) => {
        const m = d.value.trim().match(/^(\d+(\.\d+)?)ic$/);
        if (m && parseFloat(m[1]) <= 40) ok = true;
      });
      if (!ok) report({ ruleName, result, node: r, message: msgs.wrong(r.selector) });
    });
  }
);

// SPACE-001 · SHAPE-001 · SHAPE-004 · MOTION-010 · COLOR-022 · TYPO-032 — 속성마다 그 종류의 토큰만 쓴다.
// declaration-strict-value 는 "var() 인가"만 본다. 이 규칙은 "어느 토큰 계열인가"를 본다(예: 높이에 테두리 두께 토큰, 테두리에 간격 토큰 금지).
// 이 저장소의 토큰 계열(아래 KNOWN)만 검사한다 — 프로젝트가 따로 정의한 변수는 건드리지 않는다.
const KNOWN = /^--(border|breakpoint|color|font|gap|layout|motion|padding|palette|radius|shadow|size|space)-/;
const SPACING = ["space-", "gap-", "padding-", "layout-"];
const SIZE = ["size-", "space-scale-", "layout-"];
const FAMILIES = [
  [/^(color|background-color|border(-(top|right|bottom|left|block|inline)(-(start|end))?)?-color|outline-color|fill|stroke|text-decoration-color|caret-color|accent-color|column-rule-color)$/, ["color-"], "색"],
  [/^border(-.*)?-radius$/, ["radius-"], "반경"],
  [/^box-shadow$/, ["shadow-"], "그림자"],
  [/^font-size$/, ["font-size-"], "글자 크기"],
  [/^font-weight$/, ["font-weight-"], "글자 굵기"],
  [/^line-height$/, ["font-line-height-"], "줄 간격"],
  [/^font-family$/, ["font-family-"], "글꼴"],
  [/^border(-(top|right|bottom|left|block|inline)(-(start|end))?)?-width$/, ["border-width-"], "테두리 두께"],
  [/^border(-(top|right|bottom|left|block|inline)(-(start|end))?)?$/, ["border-width-", "color-"], "테두리"],
  [/^outline$/, ["space-scale-", "border-width-", "color-"], "초점 외곽선"],
  [/^outline-(width|offset)$/, ["space-scale-", "border-width-"], "초점 외곽선"],
  [/^(min-|max-)?(block|inline)-size$|^(min-|max-)?(width|height)$|^flex-basis$/, SIZE, "크기"],
  [/^(margin|padding|scroll-margin|scroll-padding)(-.*)?$|^(row-|column-)?gap$|^inset(-.*)?$|^(top|right|bottom|left)$/, [...SPACING, "size-"], "간격·위치"],
  [/^(transition|animation)-(duration|delay)$/, ["motion-duration-"], "모션 시간"],
  [/^(transition|animation)-timing-function$/, ["motion-easing-"], "모션 이징"],
  [/^(transition|animation)$/, ["motion-"], "모션"],
];
const tokenFamily = makeRule(
  "token-family",
  {
    palette: (p, t) => `${p}: var(${t}) — 원시 팔레트 토큰은 직접 쓰지 않는다. 의미 토큰 var(--color-*) 를 쓴다 (COLOR-022)`,
    family: (p, t, what, allowed) => `${p}: var(${t}) — ${what}에는 ${allowed.map((a) => `--${a}*`).join(" · ")} 토큰만 쓴다 (SPACE-001·SHAPE-001·SHAPE-004·MOTION-010·TYPO-032)`,
  },
  ({ root, result, ruleName, msgs }) => {
    root.walkDecls((d) => {
      if (d.prop.startsWith("--")) return;
      const vars = [...d.value.matchAll(/var\(\s*(--[a-z0-9-]+)/g)].map((m) => m[1]).filter((v) => KNOWN.test(v));
      if (!vars.length) return;
      const fam = FAMILIES.find(([re]) => re.test(d.prop));
      for (const v of vars) {
        if (v.startsWith("--palette-")) { report({ ruleName, result, node: d, message: msgs.palette(d.prop, v) }); continue; }
        if (fam && !fam[1].some((a) => v.startsWith(`--${a}`))) report({ ruleName, result, node: d, message: msgs.family(d.prop, v, fam[2], fam[1]) });
      }
    });
  }
);

// SHAPE-002 — 높이 토큰과 반경 토큰을 같은 규칙에 쓰면 반경 = 높이 × 0.125 를 반올림, 홀수면 다음 짝수, 12px 상한
// 토큰 값은 tokens.css(:root)에서 읽는다(옵션 tokens 로 경로 지정). radius-max(알약)·50%(원형)·0 은 대상이 아니다.
const PLUGIN_DIR = dirname(fileURLToPath(import.meta.url));
const tokenCache = new Map();
function rootTokens(path) {
  if (tokenCache.has(path)) return tokenCache.get(path);
  const vals = {};
  if (existsSync(path)) {
    const css = readFileSync(path, "utf8");
    const m = css.match(/(^|\n):root\s*\{([^}]*)\}/);
    for (const [, k, v] of (m ? m[2] : "").matchAll(/(--[a-z0-9-]+)\s*:\s*([^;]+);/g)) vals[k] = v.trim();
  }
  tokenCache.set(path, vals);
  return vals;
}
function tokenPx(name, vals, depth = 0) {
  const v = vals[name];
  if (v === undefined || depth > 10) return null;
  const ref = v.match(/^var\((--[a-z0-9-]+)\)$/);
  if (ref) return tokenPx(ref[1], vals, depth + 1);
  const n = v.match(/^(-?\d*\.?\d+)(rem|px)$/);
  return n ? parseFloat(n[1]) * (n[2] === "rem" ? 16 : 1) : null;
}
export function shape002(heightPx) {
  let r = Math.round(heightPx * 0.125);
  if (r % 2) r += 1;
  return Math.min(r, 12);
}
const radiusByHeight = makeRule(
  "radius-by-height",
  { wrong: (sel, h, r, want) => `"${sel}" 높이 ${h}px 에 반경 ${r}px — SHAPE-002 로는 ${want}px (높이 × 0.125, 반올림, 홀수면 다음 짝수, 12px 상한)` },
  ({ root, result, ruleName, msgs, options }) => {
    const vals = rootTokens(options.tokens || join(PLUGIN_DIR, "../../tokens/build/tokens.css"));
    root.walkRules((r) => {
      let h = null, rad = null, radNode = null;
      r.each((d) => {
        if (d.type !== "decl") return;
        const v = d.value.trim().match(/^var\((--[a-z0-9-]+)\)$/);
        if (/^(min-)?block-size$|^(min-)?height$/.test(d.prop) && v && /^--size-height-/.test(v[1])) h = tokenPx(v[1], vals);
        if (d.prop === "border-radius" && v && /^--radius-/.test(v[1]) && v[1] !== "--radius-max") { rad = tokenPx(v[1], vals); radNode = d; }
      });
      if (h == null || rad == null) return;
      const want = shape002(h);
      if (rad !== want) report({ ruleName, result, node: radNode, message: msgs.wrong(r.selector, h, rad, want) });
    });
  }
);

// TYPO-017·TYPO-024 — 어절 단위 줄바꿈(keep-all·auto-phrase)은 한국어 범위(:lang(ko))에서만, auto-phrase 앞에는 keep-all
// 띄어쓰기가 없는 언어(일본어·중국어 등)에 keep-all 이 걸리면 문장 전체가 한 덩어리가 되어 줄이 끊기지 않는다.
const LANG_KO = /:lang\(\s*["']?ko(-[\w-]+)?["']?\s*\)|\[lang\|=["']?ko["']?\]/i;
const keepAllLangKo = makeRule(
  "keep-all-lang-ko",
  {
    scope: (sel, v) => `word-break: ${v} 는 한국어 범위에서만 쓴다 — "${sel}" 에 :lang(ko) 를 붙이거나 tokens.css 언어 팩(:lang(ko))에 맡긴다 (TYPO-017)`,
    order: (sel) => `"${sel}": word-break: auto-phrase 앞에 같은 블록에서 word-break: keep-all 을 먼저 선언한다 (TYPO-024)`,
  },
  ({ root, result, ruleName, msgs }) => {
    root.walkDecls("word-break", (d) => {
      const v = d.value.trim().toLowerCase();
      if (v !== "keep-all" && v !== "auto-phrase") return;
      let r = d.parent;
      while (r && r.type !== "rule") r = r.parent;
      if (!r || !r.selectors.every((sel) => LANG_KO.test(sel))) {
        report({ ruleName, result, node: d, message: msgs.scope(r ? r.selector : "(규칙 밖)", v) });
      }
      if (v === "auto-phrase") {
        let ok = false;
        for (let n = d.prev(); n; n = n.prev()) {
          if (n.type === "decl" && n.prop.toLowerCase() === "word-break" && n.value.trim().toLowerCase() === "keep-all") { ok = true; break; }
        }
        if (!ok) report({ ruleName, result, node: d, message: msgs.order(r ? r.selector : "(규칙 밖)") });
      }
    });
  }
);

export default [
  noOutlineNone, srNoHidden, srNoZero, noAnimatedPosition,
  tableNoVerticalBorder, fileNameEllipsis, menuPanelHeight, textFieldSpacing,
  radiusPercent, feedbackNotFixed, flexGridBreakWord, proseMeasure,
  tokenFamily, radiusByHeight, keepAllLangKo,
];
