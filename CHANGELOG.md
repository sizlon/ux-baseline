# 변경 기록 — ux-baseline

버전 규칙
- 메이저: MUST 룰 추가·강화, 토큰 이름 변경·삭제처럼 기존 프로젝트 검사가 새로 실패할 수 있는 변경
- 마이너: SHOULD·MAY 룰·컴포넌트 규격·토큰 추가, 검사 추가(경고)
- 패치: 문구·예시·오탐 수정
0.x 동안은 마이너 버전에서도 검사가 강화될 수 있다.

## 0.3.0 — 미배포 (feat/theming)
테마 교체 구조. 토큰 이름은 그대로다. 컴포넌트 CSS 일부가 바뀌어(아래) 기존 프로젝트의 `check` 에 새 경고가 날 수 있다.

Components and rules
- New rule A11Y-059 (SHOULD, source: WAI-ARIA APG): action menus use the ARIA menu button · menu pattern (role="menu", arrow keys, Home/End, type-ahead, Esc returns focus to the button, Tab closes); lists of page links use a disclosure button and Tab. Partly checked by axe-core aria-required-children · aria-required-parent.
- New spec dropdown-menu (action menu): trigger with aria-haspopup="menu", items with tabindex="-1", disabled items stay focusable (aria-disabled), destructive items last after a separator and confirmed by a dialog (STATE-003), no submenus.
- New spec popover (non-modal panel for share · filter): built on the HTML `popover` attribute (auto), so opening, Esc, outside click, focus return and Tab order come from the browser with no script. role="group", focus stays on the trigger, positioned with CSS anchor positioning where supported (otherwise centered by the browser). Help content stays in contextual-help (A11Y-055).
- The component browser check (`trials/check-components.mjs`) now also opens `popovertarget` popovers and checks the open state (axe-core, 320px, focus).

Documentation (entries from here on are written in English)
- CI: jobs that install Chromium (validate.yml `browser-check` · `kit-e2e`, release.yml `release`) run on `ubuntu-24.04` instead of `ubuntu-latest`, because playwright-core 1.56.1 does not support Chromium on Ubuntu 26.04. Upgrading Playwright is a later task.
- The repository moved from `ngenieer/ux-baseline` to `sizlon/ux-baseline` (the old address redirects). Install commands, package metadata (`repository`, `homepage`, `bugs`), schema `$id`s and the release notes template now use the new address. Earlier entries below keep the address that was current at the time.
- Copyright holder is now Sizlon (LICENSE: MIT and CC BY 4.0 sections, NOTICE.md); contact dev@sizlon.io (README, NOTICE, package.json `author`).
- English is now the default for human-facing docs: `README.md`, `docs/theming.md`, `docs/palette-generator.md`, `docs/adoption.md`. The Korean versions moved to `*.ko.md` alongside them, with language links at the top of each file. Rule texts (`rules/`, `conflicts/`, `components/`) stay in Korean for now.
- Theme picker `tools/theme-picker/index.html` (English, single HTML file): pick a primary color, compare the muted · default · vivid palettes on sample screens, and copy or download the theme file. Its generator is checked against the test vectors by `scripts/theme_picker.check.mjs` (run from `tests/test_palette_gen.py`).

테마
- 테마 파일 `themes/<이름>.theme.json`: `extends`, `brand`(주조색 → 11단계 생성), `overrides`(값 직접 지정), `locales`(글꼴). 스키마 검사. 기본 테마 `zinc`
- 색 단계 생성기 `scripts/palette_gen.py`: OKLCH, 후보 3벌(muted·default·vivid), 기준 단계 지정. 결정적이며 수치와 시험 벡터를 [docs/palette-generator.md](docs/palette-generator.md)·`tests/vectors/` 에 공개
- 다크 모드: `data-color-scheme="dark|light"` 또는 시스템 설정. 밝은 화면에서 저절로 만들고 테마가 덮는다. `color-scheme.js`(사용자 선택 저장)
- 대비 게이트: 빌드마다 컴포넌트 CSS 의 실제 색 짝을 모드별로 재고, 미달은 같은 계열 안에서 자동 보정하거나 빌드를 막는다
- 새 토큰 `color-text-on-primary`, `layout-help-panel-width`

모양
- 컴포넌트 규격에 `kind`(control·compact·row·container·overlay·feedback·composite), 기준표 `tokens/shape-standards.yaml`
- 새 lint: `ux-baseline/token-family`(오류 — 속성마다 그 계열 토큰만), `ux-baseline/radius-by-height`(경고, SHAPE-002)
- 테두리 두께 리터럴·크기 리터럴도 토큰 검사 대상

글꼴·언어
- 기본 글꼴을 Pretendard GOV → Pretendard 1.3.9(SIL OFL 1.1, 400·700 한글 서브셋 함께 배포, `fonts.css`)
- 언어 팩 `locales/`(ko·en·ja): `<html lang>` 으로 글꼴·줄바꿈 전환. keep-all 은 한국어 블록에만(컴포넌트 10개에서 제거), `overflow-wrap: anywhere` 는 전역
- 새 룰 LAYOUT-060(가로 방향 논리 속성, SHOULD) + lint(물리 방향 속성·값 경고), 결정 CF-071
- 새 lint `ux-baseline/keep-all-lang-ko`(경고, TYPO-017·TYPO-024)
- 최소 RTL: 방향 아이콘·꺾쇠·토글·툴팁·스낵바가 `dir="rtl"` 을 따른다

컴포넌트
- 새 규격 skeleton(스켈레톤): 화면 첫 로드에만(PERF-018·CF-016·CF-063), 자리표시자는 aria-hidden + status 텍스트·aria-busy, 줄 높이는 본문 행간을 그대로, 깜빡임 4초 뒤 정지(MOTION-001)·모션 줄이기에서 없음, 강제 색 모드 테두리
- tag: 줄바꿈 허용(nowrap 제거). breadcrumb: 축약 상태 마지막 링크 말줄임이 실제로 걸리게 수정
- 테두리: 컨트롤 14곳 `border-width-variable-*`, 컨테이너 7곳 `static-regular`. 반경: breadcrumb 링크·icon-button 툴팁

디자인 시스템
- `scripts/ds_sync.py`: claude.ai 디자인 시스템의 tokens.json·tokens.css·글꼴을 저장소에서 생성. 테마 3개(기본·다크·선명한 화면), 대비 수치·기준 미달·테두리 분류·글자 스타일 설명 생성
- 토큰 설명(usage)의 정본을 `tokens/design-system.yaml` 로 옮김. 설명이 없는 토큰은 validate 오류

검사
- 브라우저 검사: 색 모드 4조합(밝은·다크·선명한·다크+선명한) + 언어·글꼴·ltr/rtl 기하 검사(`trials/check-i18n.mjs`)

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
