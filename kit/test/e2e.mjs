// 꾸러미 도입 시험: npm pack → 빈 프로젝트에 설치 → init → check → update
//   node kit/test/e2e.mjs        (저장소 루트에서. Chromium 필요: CHROMIUM_PATH 또는 npx playwright-core install chromium)
// 확인하는 것
//   - init 이 설정·토큰·AGENTS.md 구역·스킬·CLAUDE.md·package.json 스크립트를 만든다
//   - 프로젝트 설정(extends 프리셋)으로 검사가 실제로 돈다: 좋은 화면 오류 0·종료 0, 나쁜 화면은 기대한 룰이 걸리고 종료 1
//   - init 두 번·update 가 AGENTS.md 구역을 늘리지 않고, 사용자가 쓴 내용은 남긴다
//   - 설치된 tokens.css·color-scheme.js 로 색 모드가 바뀐다: 시스템 설정, 사용자 선택(새로 고쳐도 유지), 선명한 화면 우선
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync, existsSync, cpSync, rmSync } from "node:fs";
import { join, resolve, dirname } from "node:path";
import { tmpdir } from "node:os";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const work = mkdtempSync(join(process.env.E2E_TMP || tmpdir(), "uxb-e2e-"));
let failed = 0;
const ok = (cond, msg) => { console.log(`${cond ? "✓" : "✗"} ${msg}`); if (!cond) failed++; };
const sh = (cmd, args, cwd) => execFileSync(cmd, args, { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] });
const run = (args, cwd) => spawnSync("npx", ["--no-install", "ux-baseline", ...args], { cwd, encoding: "utf8" });

try {
  const tgz = sh("npm", ["pack", "--silent", "--pack-destination", work], REPO).trim().split("\n").pop();
  const proj = join(work, "proj");
  cpSync(join(REPO, "kit/test/fixtures"), join(proj, "pages"), { recursive: true });
  writeFileSync(join(proj, "package.json"), JSON.stringify({ name: "uxb-e2e", private: true }, null, 2));
  writeFileSync(join(proj, "AGENTS.md"), "# 프로젝트 지침\n\n사용자가 쓴 내용.\n");
  sh("npm", ["i", "-D", "--no-audit", "--no-fund", join(work, tgz)], proj);

  // init
  const i1 = run(["init"], proj);
  ok(i1.status === 0, "init 성공");
  for (const f of ["ux-baseline.config.json", "stylelint.config.mjs", ".htmlvalidate.json", "vendor/ux-baseline/tokens.css",
    "vendor/ux-baseline/base.css", "vendor/ux-baseline/color-scheme.js", "vendor/ux-baseline/fonts.css",
    "vendor/ux-baseline/fonts/pretendard/LICENSE.txt", "vendor/ux-baseline/fonts/pretendard/Pretendard-Regular.subset.0.woff2", ".claude/skills/ux-baseline/SKILL.md", ".claude/skills/ux-baseline/references/core.md", "CLAUDE.md"]) {
    ok(existsSync(join(proj, f)), `init 이 ${f} 를 만든다`);
  }
  const agents = () => readFileSync(join(proj, "AGENTS.md"), "utf8");
  ok(agents().includes("사용자가 쓴 내용.") && agents().includes("npx ux-baseline check"), "AGENTS.md 에 사용자 내용과 ux-baseline 구역이 함께 있다");
  ok(JSON.parse(readFileSync(join(proj, "package.json"), "utf8")).scripts["ux:check"] === "ux-baseline check", "package.json 에 ux:check 스크립트");
  ok(!/`categories\/|`components\//.test(agents()), "AGENTS.md 구역의 상세 파일 경로가 설치된 스킬을 가리킨다");

  // 페이지를 프로젝트의 vendor 경로에 맞춘다 (fixtures 는 ../vendor 기준 → pages/<x>/ 에서는 ../../vendor)
  for (const d of ["good", "bad", "state"]) {
    const p = join(proj, "pages", d, "index.html");
    writeFileSync(p, readFileSync(p, "utf8").replaceAll('href="../vendor/', 'href="../../vendor/'));
  }

  // 색 모드 — 설치된 파일로 실제 브라우저에서
  {
    // 설치된 꾸러미가 쓰는 playwright-core 를 그대로 쓴다
    const pwPath = createRequire(join(proj, "node_modules/ux-baseline/kit/cli.mjs")).resolve("playwright-core");
    const pw = await import(pathToFileURL(pwPath).href);
    const chromium = pw.chromium || pw.default.chromium;
    const exe = process.env.CHROMIUM_PATH || (existsSync("/opt/pw-browsers/chromium") ? "/opt/pw-browsers/chromium" : undefined);
    const browser = await chromium.launch(exe ? { executablePath: exe } : {});
    const page0 = join(proj, "pages", "scheme.html");
    writeFileSync(page0, `<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>색 모드</title>
<script src="../vendor/ux-baseline/color-scheme.js"></script>
<link rel="stylesheet" href="../vendor/ux-baseline/tokens.css"><link rel="stylesheet" href="../vendor/ux-baseline/base.css">
<script>window.__attrAtHead = document.documentElement.getAttribute("data-color-scheme");</script>
</head><body><main><h1>색 모드</h1><p>본문</p></main></body></html>`);
    const url = pathToFileURL(page0).href;
    const bg = (p) => p.evaluate(() => getComputedStyle(document.body).backgroundColor);
    const ctx = await browser.newContext({ colorScheme: "dark" });
    const p = await ctx.newPage();
    await p.goto(url);
    ok(await bg(p) === "rgb(24, 24, 27)", `색 모드: 시스템 설정이 다크면 다크 면 색 (${await bg(p)})`);
    ok(await p.evaluate(() => uxbColorScheme.get() === "system" && uxbColorScheme.resolved() === "dark"), "색 모드: 선택이 없으면 system, 실제 모드는 dark");
    await p.evaluate(() => uxbColorScheme.set("light"));
    ok(await bg(p) === "rgb(255, 255, 255)", "색 모드: 시스템이 다크여도 사용자가 밝은 화면을 고르면 밝은 화면");
    await p.reload();
    ok(await p.evaluate(() => window.__attrAtHead) === "light" && await bg(p) === "rgb(255, 255, 255)", "색 모드: 새로 고쳐도 선택이 유지되고, CSS 보다 먼저 적용된다(깜빡임 없음)");
    await p.evaluate(() => document.documentElement.setAttribute("data-theme", "high-contrast"));
    ok(await bg(p) === "rgb(0, 0, 0)", "색 모드: 선명한 화면이 다크·밝은 화면 선택보다 우선");
    await p.evaluate(() => { document.documentElement.removeAttribute("data-theme"); uxbColorScheme.set("system"); });
    ok(await bg(p) === "rgb(24, 24, 27)" && await p.evaluate(() => !document.documentElement.hasAttribute("data-color-scheme")), "색 모드: system 으로 되돌리면 속성을 지우고 시스템 설정을 따른다");
    const lp = await (await browser.newContext({ colorScheme: "light" })).newPage();
    await lp.goto(url);
    await lp.evaluate(() => uxbColorScheme.set("dark"));
    ok(await bg(lp) === "rgb(24, 24, 27)" && await lp.evaluate(() => getComputedStyle(document.documentElement).colorScheme) === "dark", "색 모드: 시스템이 밝은 화면이어도 다크를 고르면 다크, color-scheme: dark");
    await browser.close();
  }

  // check — 좋은 화면
  const g = run(["check", "pages/good", "--json", "good.json"], proj);
  const gj = JSON.parse(readFileSync(join(proj, "good.json"), "utf8"));
  ok(g.status === 0 && gj.summary.errors === 0, `좋은 화면: 종료 0, 오류 0 (종료 ${g.status}, 오류 ${gj.summary.errors})`);
  ok(gj.summary.browser.ran && gj.summary.browser.pages === 1, "좋은 화면: 브라우저 검사를 실제로 했다");
  if (g.status !== 0) console.log(g.stdout);

  // check — 나쁜 화면
  const b = run(["check", "pages/bad", "--json", "bad.json", "--report", "bad.md"], proj);
  const bj = JSON.parse(readFileSync(join(proj, "bad.json"), "utf8"));
  const hit = new Set(bj.findings.flatMap((f) => f.rules));
  ok(b.status === 1 && bj.summary.errors > 0, `나쁜 화면: 종료 1, 오류 있음 (종료 ${b.status}, 오류 ${bj.summary.errors})`);
  for (const id of ["A11Y-016", "COLOR-022", "COPY-056", "FORM-077"]) ok(hit.has(id), `나쁜 화면: ${id} 위반을 찾는다`);
  ok(existsSync(join(proj, "bad.md")) && readFileSync(join(proj, "bad.md"), "utf8").includes("references/A11Y.md"), "보고서가 룰 상세 파일 위치를 알려 준다");

  // 상태(states): 처음 상태는 통과, 버튼을 누른 뒤 상태의 낮은 대비를 잡는다
  const s0 = run(["check", "pages/state"], proj);
  ok(s0.status === 0, `상태 페이지 처음 상태: 종료 0 (종료 ${s0.status})`);
  const cfgPath = join(proj, "ux-baseline.config.json");
  const cfg0 = readFileSync(cfgPath, "utf8");
  const cfg = JSON.parse(cfg0);
  cfg.html = ["pages/state/**/*.html"]; cfg.css = ["pages/state/**/*.css"];
  cfg.states = [{ page: "pages/state/index.html", name: "결과 표시", steps: [{ click: "#show" }, { waitFor: "#result" }] },
    { page: "pages/state/index.html", name: "없는 요소", steps: [{ click: "#nope" }] },
    { page: "pages/state/index.html?show=1", name: "쿼리", steps: [{ waitFor: "#result" }] }];
  writeFileSync(cfgPath, JSON.stringify(cfg));
  const s1 = run(["check", "--json", "state.json"], proj);
  const sj = JSON.parse(readFileSync(join(proj, "state.json"), "utf8"));
  ok(s1.status === 1 && sj.findings.some((f) => f.rule === "color-contrast" && f.where.includes("[상태: 결과 표시]")), "states: 버튼을 누른 뒤 상태의 색 대비 위반을 찾는다");
  ok(sj.findings.some((f) => f.rule === "state-step" && f.where.includes("[상태: 없는 요소]")), "states: 실행할 수 없는 단계를 오류로 알린다");
  ok(sj.summary.browser.states === 2, "states: 단계가 성공한 상태만 검사 수에 센다");
  ok(sj.findings.some((f) => f.rule === "color-contrast" && f.where.includes("[상태: 쿼리]")), "states: page 의 쿼리로 상태를 재현한다");
  writeFileSync(cfgPath, cfg0);

  // 설정 없이(--no-browser) 전체 검사 — vendor·.claude·node_modules 는 빠진다
  const all = run(["check", "--no-browser", "--json", "all.json"], proj);
  const aj = JSON.parse(readFileSync(join(proj, "all.json"), "utf8"));
  ok(!aj.findings.some((f) => /vendor\/|\.claude\/|node_modules\//.test(f.where)), "전체 검사가 관리 파일·의존성을 검사하지 않는다");
  ok(aj.notes.some((n) => n.includes("--no-browser")), "--no-browser 면 보고서에 그 사실을 적는다");

  // init 두 번, update — 구역이 하나로 유지된다
  run(["init"], proj);
  const u = run(["update"], proj);
  ok(u.status === 0, "update 성공");
  ok(agents().split("<!-- ux-baseline:start").length === 2, "AGENTS.md 의 ux-baseline 구역은 하나다");
  ok(agents().includes("사용자가 쓴 내용."), "update 뒤에도 사용자 내용이 남는다");
} finally {
  if (!process.env.E2E_KEEP) rmSync(work, { recursive: true, force: true });
  else console.log(`작업 디렉터리: ${work}`);
}
console.log(failed ? `\n실패 ${failed}건` : "\n꾸러미 도입 시험 통과");
process.exit(failed ? 1 : 0);
