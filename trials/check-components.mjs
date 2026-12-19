// 컴포넌트 규격을 실제 Chromium 에서 검사한다 (jsdom 으로 못 보는 것: 색 대비, 320px 리플로, 초점 표시).
//   node check-components.mjs [id,...]
// 색 모드 4조합(밝은 화면·다크·선명한 화면·다크+선명한 화면)을 모두 검사한다. UXB_MODES=light,dark 처럼 줄일 수 있다.
// 끝으로 언어 팩·글꼴·글 방향을 검사한다(check-i18n.mjs).
import { readFileSync, readdirSync, mkdirSync, writeFileSync, copyFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { tmpdir } from "node:os";
import { createRequire } from "node:module";
import { gradeDir, launch } from "./grade.mjs";
import { checkI18n } from "./check-i18n.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = join(HERE, "..");
const req = createRequire(join(REPO, "lint", "package.json"));
const YAML = (await import(pathToFileURL(req.resolve("yaml")).href)).default;
const only = process.argv[2] ? new Set(process.argv[2].split(",")) : null;
const work = join(tmpdir(), "uxb-components");
const MODES = [
  { name: "light", attrs: "" },
  { name: "dark", attrs: ' data-color-scheme="dark"' },
  { name: "high-contrast", attrs: ' data-theme="high-contrast"' },
  { name: "dark+high-contrast", attrs: ' data-color-scheme="dark" data-theme="high-contrast"' },
].filter((m) => !process.env.UXB_MODES || process.env.UXB_MODES.split(",").includes(m.name));
const browser = await launch();
let failed = 0;
for (const f of readdirSync(join(REPO, "components")).filter((x) => x.endsWith(".yaml")).sort()) {
  const c = YAML.parse(readFileSync(join(REPO, "components", f), "utf8"));
  if (only && !only.has(c.id)) continue;
  const bad = [];
  let warnings = 0;
  for (const m of MODES) {
  const d = join(work, c.id, m.name.replace("+", "-"));
  mkdirSync(d, { recursive: true });
  copyFileSync(join(REPO, "tokens", "build", "tokens.css"), join(d, "tokens.css"));
  copyFileSync(join(REPO, "tokens", "base.css"), join(d, "base.css"));
  writeFileSync(join(d, "style.css"), c.css + "\n");
  writeFileSync(join(d, "index.html"), `<!DOCTYPE html>\n<html lang="ko"${m.attrs}>\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>${/aria-invalid="true"|error-summary/.test(c.markup) ? "오류: " : ""}${c.title}</title>\n<link rel="stylesheet" href="tokens.css">\n<link rel="stylesheet" href="base.css">\n<link rel="stylesheet" href="style.css">\n</head>\n<body>\n<main>\n<h1>${c.title}</h1>\n${c.markup}\n</main>\n</body>\n</html>\n`);
  // popover 속성 요소는 처음에 숨어 있어 정적 검사가 안을 보지 못한다 — 여는 버튼을 눌러 연 상태도 검사한다
  const states = /popovertarget=/.test(c.markup)
    ? [{ page: "index.html", name: "팝오버 열림", steps: [{ click: "[popovertarget]" }, { waitFor: "[popover]:popover-open" }] }]
    : [];
  const { summary, findings } = await gradeDir(browser, d, { quiet: true, states });
  warnings += summary.warnings;
  if (summary.errors) bad.push({ mode: m.name, summary, findings });
  }
  if (bad.length) {
    failed++;
    for (const b of bad) {
      console.log(`✗ ${c.id} [${b.mode}]: 오류 ${b.summary.errors}`);
      for (const x of b.findings.filter((y) => y.severity === "error")) console.log(`    ${x.tool}/${x.rule} ${x.message.slice(0, 120)} @ ${String(x.where).slice(0, 90)}`);
    }
  } else console.log(`✓ ${c.id} (${MODES.map((m) => m.name).join("·")})${warnings ? ` (경고 ${warnings})` : ""}`);
}
// 언어 팩·글꼴·글 방향(ltr·rtl) — 컴포넌트를 골라 검사할 때는 건너뛴다
if (!only) {
  const errs = await checkI18n(browser);
  for (const e of errs) console.log(`✗ 언어·방향: ${e}`);
  if (errs.length) failed++;
  else console.log("✓ 언어 팩·글꼴·글 방향(ltr·rtl)");
}
await browser.close();
console.log(failed ? `실제 브라우저 검사 실패 ${failed}개` : "실제 브라우저 검사 통과");
process.exit(failed ? 1 : 0);
