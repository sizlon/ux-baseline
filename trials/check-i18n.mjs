// 언어 팩·글꼴·오른쪽에서 왼쪽(RTL) 배치를 실제 Chromium 에서 확인한다. check-components.mjs 가 마지막에 부른다.
//   node check-i18n.mjs
// - 언어 팩: lang 에 따라 글꼴 첫 항목·word-break 가 바뀌고, 한국어 안의 다른 언어는 keep-all 을 물려받지 않으며, code 는 고정폭 그대로.
// - 함께 넣은 글꼴: tokens/fonts.css 의 Pretendard 가 한글·라틴 글자에 실제로 불러와진다.
// - 방향: 같은 컴포넌트를 dir=ltr·rtl 로 그려 꺾쇠 방향·토글 핸들·가운데 정렬이 글 방향을 따르는지 기하로 잰다.
import { readFileSync, mkdirSync, writeFileSync, copyFileSync, cpSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { tmpdir } from "node:os";
import { createRequire } from "node:module";
import { launch } from "./grade.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = join(HERE, "..");
const req = createRequire(join(REPO, "lint", "package.json"));
const YAML = (await import(pathToFileURL(req.resolve("yaml")).href)).default;
const COMPONENTS = ["accordion", "disclosure", "breadcrumb", "side-navigation", "back-button", "calendar", "help-panel",
  "toggle-switch", "tooltip", "snackbar"];

function page(dir, lang, body, css) {
  const d = join(tmpdir(), "uxb-i18n", dir);
  mkdirSync(d, { recursive: true });
  copyFileSync(join(REPO, "tokens", "build", "tokens.css"), join(d, "tokens.css"));
  copyFileSync(join(REPO, "tokens", "base.css"), join(d, "base.css"));
  copyFileSync(join(REPO, "tokens", "fonts.css"), join(d, "fonts.css"));
  cpSync(join(REPO, "tokens", "fonts"), join(d, "fonts"), { recursive: true });
  writeFileSync(join(d, "style.css"), css + "\n");
  writeFileSync(join(d, "index.html"), `<!DOCTYPE html>\n<html ${lang}>\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>i18n</title>\n<link rel="stylesheet" href="fonts.css">\n<link rel="stylesheet" href="tokens.css">\n<link rel="stylesheet" href="base.css">\n<link rel="stylesheet" href="style.css">\n</head>\n<body>\n<main>\n${body}\n</main>\n</body>\n</html>\n`);
  return pathToFileURL(join(d, "index.html")).href;
}

export async function checkI18n(browser) {
  const errors = [];
  const ctx = await browser.newContext({ viewport: { width: 1024, height: 768 } });
  const pg = await ctx.newPage();

  // 1. 언어 팩
  await pg.goto(page("lang", 'lang="ko"', `
<p id="ko">한국어 문단 <span id="ja" lang="ja">日本語の文章です</span> <span id="en" lang="en">English words</span> <code id="code">npm ci</code></p>
<p id="ja-block" lang="ja">日本語の段落</p>`, ""));
  await pg.evaluate(() => document.fonts.ready);
  const lang = await pg.evaluate(() => {
    const g = (id) => getComputedStyle(document.getElementById(id));
    const first = (s) => s.fontFamily.split(",")[0].trim().replace(/"/g, "");
    return {
      ko: [first(g("ko")), g("ko").wordBreak, g("ko").overflowWrap],
      ja: [first(g("ja")), g("ja").wordBreak], jaBlock: [first(g("ja-block")), g("ja-block").wordBreak],
      en: [first(g("en")), g("en").wordBreak], code: g("code").fontFamily,
      hangul: document.fonts.check('16px "Pretendard"', "가"), latin: document.fonts.check('16px "Pretendard"', "A"),
      loaded: [...document.fonts].filter((f) => f.family.replace(/"/g, "") === "Pretendard" && f.status === "loaded").length,
    };
  });
  const expect = (cond, msg) => { if (!cond) errors.push(msg); };
  expect(lang.ko[0] === "Pretendard" && lang.ko[1] === "keep-all" && lang.ko[2] === "anywhere", `ko: 글꼴·줄바꿈 ${lang.ko}`);
  expect(lang.ja[0] === "Noto Sans JP" && lang.ja[1] === "normal", `한국어 안의 ja: keep-all 을 물려받으면 안 됨 ${lang.ja}`);
  expect(lang.jaBlock[0] === "Noto Sans JP" && lang.jaBlock[1] === "normal", `ja 문단 ${lang.jaBlock}`);
  expect(lang.en[0] === "Inter" && lang.en[1] === "normal", `en ${lang.en}`);
  expect(/monospace/.test(lang.code) && !/Pretendard/.test(lang.code), `code 는 고정폭 그대로여야 함: ${lang.code}`);
  expect(lang.hangul && lang.latin && lang.loaded >= 2, `Pretendard 글꼴 파일이 불러와지지 않음 (한글 ${lang.hangul}, 라틴 ${lang.latin}, 불러온 서브셋 ${lang.loaded})`);

  // 2. 방향(ltr·rtl)
  const specs = COMPONENTS.map((id) => YAML.parse(readFileSync(join(REPO, "components", `${id}.yaml`), "utf8")));
  const css = specs.map((c) => c.css).join("\n");
  const body = specs.map((c) => `<section data-c="${c.id}">\n${c.markup}\n</section>`).join("\n");
  for (const dir of ["ltr", "rtl"]) {
    await pg.goto(page(dir, `lang="ko" dir="${dir}"`, body, css));
    const r = await pg.evaluate(() => {
      // 꺾쇠(테두리 두 변 + 회전)가 가리키는 방향: 테두리가 있는 모서리 방향을 변환 행렬로 돌린 벡터
      const chevron = (el, pseudo) => {
        const s = getComputedStyle(el, pseudo);
        const w = (side) => parseFloat(s[`border${side}Width`]) > 0 && s[`border${side}Style`] !== "none";
        const x = (w("Right") ? 1 : 0) - (w("Left") ? 1 : 0), y = (w("Bottom") ? 1 : 0) - (w("Top") ? 1 : 0);
        const m = new DOMMatrix(s.transform === "none" ? undefined : s.transform);
        const v = { x: m.a * x + m.c * y, y: m.b * x + m.d * y };
        return Math.abs(v.x) > Math.abs(v.y) ? (v.x > 0 ? "right" : "left") : (v.y > 0 ? "down" : "up");
      };
      const q = (sel) => document.querySelector(sel);
      const rect = (sel) => q(sel).getBoundingClientRect();
      const center = (b) => b.left + b.width / 2;
      const thumb = rect(".toggle-switch__input:checked + .toggle-switch__track .toggle-switch__thumb");
      const track = rect(".toggle-switch__input:checked + .toggle-switch__track");
      const vt = q(".tooltip--vertical .tooltip__bubble");
      vt.classList.add("tooltip__bubble--visible");
      return {
        breadcrumb: chevron(q(".breadcrumb__list > li:last-child"), "::before"),
        accordionClosed: chevron(q('.accordion__trigger[aria-expanded="false"]'), "::after"),
        accordionOpen: chevron(q('.accordion__trigger[aria-expanded="true"]'), "::after"),
        disclosureClosed: chevron(q(".disclosure:not([open]) > .disclosure__summary") || q(".disclosure__summary"), "::before"),
        sideNav: chevron(q(".side-navigation__toggle"), "::after"),
        mirrored: [".back-button__icon", ".calendar__icon", ".help-panel__toggle-icon"].map((s) => [s, getComputedStyle(q(s)).scale]),
        thumbSide: center(thumb) > center(track) ? "right" : "left",
        thumbInside: thumb.left >= track.left - 0.5 && thumb.right <= track.right + 0.5,
        snackbarOffset: Math.abs(center(rect(".snackbar")) - document.documentElement.clientWidth / 2),
        tooltipOffset: Math.abs(center(vt.getBoundingClientRect()) - center(rect(".tooltip--vertical .tooltip__trigger"))),
        overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      };
    });
    const end = dir === "ltr" ? "right" : "left";
    const p = `[${dir}]`;
    expect(r.breadcrumb === end, `${p} 브레드크럼 구분 꺾쇠가 글 진행 방향(${end})이 아니라 ${r.breadcrumb}`);
    expect(r.accordionClosed === "down" && r.accordionOpen === "up", `${p} 아코디언 꺾쇠 닫힘 ${r.accordionClosed}·열림 ${r.accordionOpen} (기대 down·up)`);
    expect(r.disclosureClosed === end, `${p} 펼침 닫힘 꺾쇠 ${r.disclosureClosed} (기대 ${end})`);
    expect(["down", "up"].includes(r.sideNav), `${p} 사이드 메뉴 꺾쇠 ${r.sideNav} (기대 위·아래)`);
    for (const [s, v] of r.mirrored) expect(dir === "rtl" ? v === "-1 1" : v === "none", `${p} ${s} 좌우 뒤집기 ${v}`);
    expect(r.thumbSide === end && r.thumbInside, `${p} 켜진 토글 핸들이 ${r.thumbSide} 쪽·트랙 안 ${r.thumbInside} (기대 ${end}, 안)`);
    expect(r.snackbarOffset < 1, `${p} 스낵바가 화면 가운데에서 ${r.snackbarOffset.toFixed(1)}px 벗어남`);
    expect(r.tooltipOffset < 1, `${p} 세로형 툴팁이 트리거 가운데에서 ${r.tooltipOffset.toFixed(1)}px 벗어남`);
    expect(r.overflow <= 0, `${p} 가로 넘침 ${r.overflow}px`);
  }
  await ctx.close();
  return errors;
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const browser = await launch();
  const errors = await checkI18n(browser);
  await browser.close();
  for (const e of errors) console.log(`✗ ${e}`);
  console.log(errors.length ? `언어·방향 검사 실패 ${errors.length}건` : "언어·방향 검사 통과");
  process.exit(errors.length ? 1 : 0);
}
