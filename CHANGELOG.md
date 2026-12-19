# 변경 기록 — ux-baseline

버전 규칙
- 메이저: MUST 룰 추가·강화, 토큰 이름 변경·삭제처럼 기존 프로젝트 검사가 새로 실패할 수 있는 변경
- 마이너: SHOULD·MAY 룰·컴포넌트 규격·토큰 추가, 검사 추가(경고)
- 패치: 문구·예시·오탐 수정
0.x 동안은 마이너 버전에서도 검사가 강화될 수 있다.

## Unreleased

### Added
- Component spec `combobox`: single choice from a long list (more than 20 options, FORM-037), filtered by typing. Follows the APG combobox pattern with list autocomplete (manual selection): DOM focus stays in the text box and `aria-activedescendant` points at the option. Only list values are accepted (no free text, no multi-select).
- Rule A11Y-060 (confirmed, platformed; SHOULD): roles, states and keys of an editable combobox with list autocomplete, from the APG Combobox pattern and its list autocomplete example. Its axe-core checks (aria-required-children, aria-required-parent, aria-valid-attr-value) are configured, and the combobox spec lists it in `rules`.
- Component spec `data-table-toolbar`: sits above a `data-table`. It has a filter form that applies only when the Apply button is pressed (FORM-002), a `role="status"` summary with the total, filtered count and visible range, an empty-result message (STATE-041), and a bulk-action form. Bulk-action buttons are never disabled; pressing one with nothing selected explains how to select (FORM-080). It is used with `pagination` below the table; page links keep the filter and sort, and the page size is fixed.

### Changed
- `data-table`: optional row selection. A native checkbox goes in a first-column cell, named by the row header through `aria-labelledby`. A visible "전체 선택" (select all) checkbox goes in the header row and turns mixed when only some rows are selected (FORM-042). The selected row also gets a background. Selection covers only the current page. The root (the scroll region) and the existing classes are unchanged.
- LAYOUT-045: measurement now treats native controls inside a cell (links, row-selection checkboxes) as allowed. The row and the cell themselves still get no handler, role or tabindex, and clicking a row does not toggle its checkbox. This is a human decision (2026-12-20); the KRDS source does not mention checkboxes.

## 0.3.0 — 2026-12-19
Swappable themes. Token names are unchanged (tokens were only added), but the default look, the default font and some lint rules changed — read **Breaking** before upgrading. From this release on, entries are written in English.

### Breaking
- **Default look is now the `zinc` theme** (shadcn/ui-like: near-black primary, zinc grays, larger radii, Tailwind-style shadows) instead of the KRDS colors. Default control height is 40px (`size-height-6`) instead of 56px. — To change the brand, write a theme file (`themes/<name>.theme.json`, [docs/theming.md](docs/theming.md)). To keep the 0.2.1 look, stay on `#v0.2.1`; a KRDS-look theme is not shipped yet.
- **Dark mode follows the system setting by default** (`prefers-color-scheme: dark`). Pages whose own CSS uses fixed light colors may look broken for dark-mode users. — Opt out with `<html data-color-scheme="light">`, or let users choose with `color-scheme.js`.
- **Default font is Pretendard 1.3.9** (bundled, SIL OFL 1.1) instead of Pretendard GOV; it is only used if `fonts.css` is loaded. — Load `vendor/ux-baseline/fonts.css` before `tokens.css` (`init`/`update` install it). KRDS standard-type services (TYPO-010) set `locales.ko.font_family` to `["Pretendard GOV", …]` in a theme and load that font themselves.
- **`word-break: keep-all` comes from the language pack** and only applies under `lang="ko"`; it was removed from 10 component rules. — Set `<html lang="ko">` (or `lang` on the element) on Korean pages.
- **New stylelint error `ux-baseline/token-family`**: each property only accepts tokens of its own family (e.g. spacing tokens for margin, `--font-line-height-*` for line-height), and raw palette tokens are not allowed in component CSS. Literal sizes and border widths are now also checked by `declaration-strict-value`. Existing project CSS may get new errors. — Replace the token with one from the right family; the error message names the family.

### Added
- Theme files `themes/<name>.theme.json`: `extends`, `brand` (one base color → 11-step palette), `overrides` (direct values, each with a `source`) and `locales` (fonts), validated by `schema/theme.schema.json`. Default theme `zinc`. High contrast is a shared mode that themes cannot change.
- Palette generator `scripts/palette_gen.py`: OKLCH, deterministic, three candidates (muted · default · vivid), anchor step. Specification and test vectors are public ([docs/palette-generator.md](docs/palette-generator.md), `tests/vectors/`), with an independent JavaScript check.
- Dark mode, derived from the light values; themes refine it with `theme.dark.*`. `tokens/color-scheme.js` stores the user's choice (light · dark · system).
- Contrast gate: every build measures the color pairs actually used in component CSS for each mode. Failures in light and dark are corrected within the same color family, or the build fails.
- Tokens `color-text-on-primary` and `layout-help-panel-width`.
- Shape consistency: `kind` on every component spec (control · compact · row · container · overlay · feedback · composite) and the table `tokens/shape-standards.yaml`. New lint warning `ux-baseline/radius-by-height` (SHAPE-002).
- Language packs `locales/` (ko · en · ja): fonts and line breaking switch with `<html lang>`. `overflow-wrap: anywhere` is global. Lint warning `ux-baseline/keep-all-lang-ko` (TYPO-017 · TYPO-024).
- Minimal RTL: direction icons, chevrons, toggle, tooltip and snackbar follow `dir="rtl"`.
- New rule LAYOUT-060 (logical properties for the inline direction, SHOULD) with lint warnings for physical left/right; decision CF-071.
- New rule A11Y-059 (SHOULD, source: WAI-ARIA APG): action menus use the ARIA menu button · menu pattern; lists of page links use a disclosure button and Tab. Partly checked by axe-core `aria-required-children` · `aria-required-parent`.
- New component specs:
  - `skeleton`: first page load only (PERF-018, CF-016, CF-063); placeholders are `aria-hidden` with a status text and `aria-busy`; line height follows body text; the pulse stops after 4 s (MOTION-001) and is off under reduced motion.
  - `dropdown-menu` (action menu): `aria-haspopup="menu"`, items with `tabindex="-1"`, disabled items stay focusable, destructive items last and confirmed by a dialog (STATE-003), no submenus.
  - `popover` (non-modal panel for share · filter): built on the HTML `popover` attribute, so opening, Esc, outside click, focus return and Tab order come from the browser with no script.
- Theme picker `tools/theme-picker/index.html` (English, single HTML file): pick primary, accent and saturation, preview on sample screens, copy or download the theme file. Its generator is checked against the test vectors (`scripts/theme_picker.check.mjs`).
- Design-system sync `scripts/ds_sync.py`: generates the claude.ai design system's tokens (3 themes: default, dark, high contrast), contrast figures and descriptions from this repository. Token descriptions live in `tokens/design-system.yaml`; a token without a description is a validation error.
- Browser checks: 4 color-mode combinations (light · dark · high contrast · dark + high contrast), language · font · LTR/RTL geometry (`trials/check-i18n.mjs`), and popovers in their open state.

### Changed
- Borders: 14 control borders use `border-width-variable-*` (thicker in high contrast), 7 container borders `border-width-static-regular`. Radii follow SHAPE-002 (40 · 44px controls → 6px, 28–32px → 4px).
- High contrast: filled primary buttons reach 7:1.
- Human-facing docs are English first (`README.md`, `docs/theming.md`, `docs/palette-generator.md`, `docs/adoption.md`), with Korean versions alongside (`*.ko.md`). Rule texts stay in Korean for now. README has a demo video.
- Repository moved from `ngenieer/ux-baseline` to `sizlon/ux-baseline` (the old address redirects): install commands, `package.json` (`repository`, `homepage`, `bugs`), schema `$id`s, release notes. Earlier entries below keep the address of their time.
- Copyright holder is Sizlon (LICENSE, NOTICE.md); contact dev@sizlon.io.
- CI: jobs that install Chromium run on `ubuntu-24.04`, because playwright-core 1.56.1 does not support Chromium on Ubuntu 26.04. Upgrading Playwright is a later task.

### Fixed
- `tag`: text can wrap (`nowrap` removed).
- `breadcrumb`: the collapsed last link now actually truncates with an ellipsis.

## 0.2.1 — 2026-10-19
공개 저장소(github.com/ngenieer/ux-baseline)로 옮긴 첫 판. 룰·검사 내용은 0.2.0 과 같다.
- 라이선스: 코드 MIT, 룰·결정·규격·문서 CC BY 4.0 (LICENSE). 제3자 자료 조건과 출처 표기는 NOTICE.md
- 설치 주소를 `github:ngenieer/ux-baseline` 로 바꿈

## 0.2.0 — 2026-10-18
공개 전 정비. 기존 프로젝트의 `check` 가 새로 실패할 수 있다(0.x 라 마이너 버전으로 올림).

검사 (`ux-baseline check`)
- 스크립트로 바뀌는 상태 검사 `states`(재현 단계: click·fill·check·select·press·waitFor·wait, page 에 쿼리·해시 허용) — 상태마다 axe-core·320px·초점, 렌더된 DOM 에 html-validate
- 새 검사: COPY-001 감각 표현 후보(경고), STATE-032 입력 중 이탈 확인(경고), STATE-002 1초 미만 진행 표시 깜빡임(경고), A11Y-007 기호 없앤 목록의 role="list"(오류), TYPO-014 배지 nowrap(경고), LAYOUT-020 버튼 그룹 크기(경고)
- 브라우저 동작 검사를 rule-map 도구 `ux-baseline-check` 로 등록(룰 ↔ 검사 대응의 정본을 룰 YAML 로)
- 오탐 수정: 마우스 단계 뒤 초점 표시 판정, MOTION-010 의 `0s`, html-validate prefer-native-element 의 role="list"
- 토큰 규칙 메시지에 속성·값 표시

룰
- KRDS 를 출처로 쓴 확정 룰 약 400개를 가이드라인 PDF(2025.08)와 대조 — 쪽 번호 기록, 원문과 다른 룰 9개 수정(예: NAV-044 숫자 링크 10개, NAV-027 브레드크럼 1수준, COPY-046 강도 MAY)
- 측정 기준이 모호한 룰 27개 정비(시험 3·4 독립 검토), 결정 CF-065~070 추가, CF-066 정정
- 컴포넌트 규격: 목록 8개에 role="list", spinner 의 progressbar 이름·설명 연결

## 0.1.0 — 2026-10-18
첫 배포.
- 확정 룰 484개(MUST 68), 충돌 결정 CF-001~064, 컴포넌트 규격 56개
- `tokens.css`·`base.css`, stylelint·html-validate·axe-core 설정(검사 185개 중 130개 설정 반영)
- `ux-baseline init`·`check`·`update`
