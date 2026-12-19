// tools/theme-picker/index.html 의 생성 함수(스크립트 안 `const STEPS=` ~ `self.uxbGen=gen;`)를 꺼내 시험 벡터로 돌린다.
// 도구가 docs/palette-generator.md 알고리즘과 같은 hex 를 내는지 확인한다(palette_gen.check.mjs 와 같은 방식).
// node scripts/theme_picker.check.mjs [tools/theme-picker/index.html] [tests/vectors/palette-generator.json]
import { readFileSync } from "node:fs";
const html = readFileSync(process.argv[2] || new URL("../tools/theme-picker/index.html", import.meta.url), "utf8");
const start = html.indexOf("const STEPS="), endMark = "self.uxbGen=gen;", end = html.indexOf(endMark);
if (start < 0 || end < start) { console.log("생성 함수 구간(const STEPS= ~ self.uxbGen=gen;)을 찾지 못했다"); process.exit(1); }
const self = {};
new Function("self", html.slice(start, end + endMark.length))(self);
const v = JSON.parse(readFileSync(process.argv[3] || new URL("../tests/vectors/palette-generator.json", import.meta.url), "utf8"));
let bad = 0, n = 0;
for (const c of v.cases) {
  const g = self.uxbGen(c.input, c.variant, c.anchor_option);
  if (g.anchor !== c.anchor) { bad++; console.log("기준 단계 차이", c.input, c.variant, c.anchor_option, g.anchor, c.anchor); }
  for (const s of Object.keys(c.steps)) { n++; if (g.steps[s] !== c.steps[s].hex) { bad++; console.log("차이", c.input, c.variant, c.anchor_option, s, g.steps[s], c.steps[s].hex); } }
}
console.log(`색 고르기 도구: 경우 ${v.cases.length}개, 색 ${n}개 중 다른 것 ${bad}개`);
process.exit(bad ? 1 : 0);
