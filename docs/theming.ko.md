[English](theming.md) | **한국어**

# 테마 만들기

한 사이트의 모습은 세 겹으로 정한다.

| 겹 | 바뀌는 것 | 파일 |
|---|---|---|
| 브랜드 테마 | 색·반경 같은 토큰 값 | `themes/<이름>.theme.json` |
| 언어 팩 | 글꼴·줄 간격·줄바꿈 | `locales/<lang>.pack.json` (+ 테마의 `locales`) |
| 공통 기준 | 접근성 기준(대비·초점·대상 크기)과 선명한 화면 | 바꾸지 않는다 |

테마는 토큰의 **값과 연결**만 바꾼다. 토큰 이름·구조·컴포넌트 CSS는 그대로라서, 테마를 바꿔도 컴포넌트 규격과 검사는 같다.

## 1. 가장 작은 테마 — 주조색 하나

```json
{
  "$schema": "../schema/theme.schema.json",
  "name": "acme",
  "extends": "zinc",
  "brand": {
    "variant": "default",
    "colors": { "primary": "#4f46e5" },
    "anchor": { "primary": "500" }
  },
  "overrides": {}
}
```

- **`extends`**: 부모 테마. 기본 테마 `zinc`(shadcn/ui 느낌)를 물려받고 다른 것만 적는다.
- **`brand.colors`**: 계열(primary·secondary·danger·warning·success·information·point)마다 기준색 하나를 적으면 11단계(5…95)를 만든다.
  - 알고리즘과 정확한 수치: [palette-generator.ko.md](palette-generator.ko.md)
- **`brand.variant`**: 같은 기준색의 후보 3벌 중 하나. 밝기는 같고 채도만 다르다.
  - `muted`: 상대 채도 × 0.8
  - `default`
  - `vivid`: × 1.2
  - 미리 보기: `python scripts/palette_gen.py "#4f46e5" --anchor 500 --variant vivid`
- **`brand.anchor`**: 기준색을 놓을 단계. 버튼 채움 색(`color-button-primary-fill` = `primary.50`)이 기준색과 정확히 같아야 하면 `"500"`(= KRDS 50)으로 둔다.
  - `auto`(기본)는 밝기가 가장 가까운 단계에 놓는다.

## 2. 값 직접 지정 — `overrides`

생성한 값이나 물려받은 값을 토큰 경로로 덮는다. 모든 항목에 값의 근거(`source`)를 적는다.

```json
"overrides": {
  "palette.light.primary.60": { "$value": "#4338ca", "source": "PREFERENCE — 브랜드 가이드 hover 색" },
  "theme.light.color.link.default": { "$value": "{palette.light.primary.60}", "source": "PREFERENCE — 링크를 주조색 계열로" },
  "theme.dark.color.background.white": { "$value": "{palette.light.gray.95}", "source": "PREFERENCE — 다크 바탕" },
  "radius.medium1": { "$value": { "value": 0.5, "unit": "rem" }, "source": "PREFERENCE — 둥근 모서리 8px" }
}
```

| 경로 | 뜻 |
|---|---|
| `palette.light.<계열>.<단계>` | 팔레트 원색(`#rrggbb`) |
| `theme.light.color.…` | 밝은 화면 의미 토큰. 팔레트 참조 `{palette.light.…}` 또는 색 |
| `theme.dark.color.…` | 다크 의미 토큰(아래 3절) |
| `radius.…`, `shadow.…` 등 | 모드와 무관한 토큰. 크기는 DTCG 형식 `{ "value": 0.5, "unit": "rem" }` |

- **적용 순서**: 부모 테마 → 이 테마의 `brand` 생성 값 → 이 테마의 `overrides`. 직접 지정이 언제나 이긴다.
- **오류가 되는 것**
  - 없는 토큰 경로
  - 없는 참조
  - `source` 빠짐(스키마)
  - `palette.high-contrast.*`·`theme.high-contrast.*` — 선명한 화면은 브랜드와 무관한 공통 모드라 `tokens/base.fixes.json`에서만 바꾼다.

## 3. 다크 모드

다크 값은 밝은 화면 값에서 저절로 만든다(`derive_dark`).

1. 의미 토큰이 가리키는 팔레트 단계를 같은 계열 안에서 뒤집는다(`100 − 단계`, 가장 가까운 단계).
   - 예: `gray.5` → `gray.95`
2. 그대로 두는 것:
   - `*-static` 토큰
   - `text-on-*` 토큰(채움 위 글자)
   - 반투명(alpha) 계열
   - 팔레트를 가리키지 않는 값
3. 그 뒤에 테마의 `theme.dark.*`를 덮는다. 바탕·글자 단계처럼 뒤집기만으로 어색한 곳은 여기서 직접 정한다. `zinc`의 `theme.dark.*`가 예다.

사이트에서는 시스템 설정을 따르거나 `<html data-color-scheme="dark|light">`로 고른다. 사용자 선택 저장은 `color-scheme.js`가 맡는다.

## 4. 대비 게이트 — 빌드가 막는다

빌드할 때마다 컴포넌트 CSS에서 실제로 함께 쓰는 글자·아이콘·경계 ↔ 바탕 짝을 모드마다 잰다.

- **기준**
  - 글자 4.5:1(선명한 화면 7:1)
  - 아이콘·컨트롤 경계·차트 색 3:1
- **자동 보정**: 밝은 화면·다크에서 미달이면 같은 계열의 가장 가까운 통과 단계로 옮긴다.
  - 채움 위 글자는 채움 색을 옮긴다.
  - 기본 → hover → pressed 순서(COLOR-007)는 유지한다.
- **보정 기록**: 빌드 출력과 `--report <파일>`에 남는다.
- **실패**: 보정해도 통과하지 못하면 빌드가 실패한다. 값을 바꾸거나, 근거가 있는 예외만 `tokens/contrast.yaml`에 사유와 함께 적는다.

자세한 규칙: [palette-generator.ko.md 7절](palette-generator.ko.md#7-대비-보정-규칙-생성-뒤-빌드-단계)

## 5. 모양 — 반경·테두리

반경·테두리 두께는 컴포넌트 종류(`kind`)별 기준표 `tokens/shape-standards.yaml`을 따르고, 검사기가 확인한다.

- lint `ux-baseline/token-family`: 속성마다 그 계열의 토큰만
- lint `ux-baseline/radius-by-height`: 높이 × 0.125

테마에서 `radius.*` 값을 바꾸면 같은 종류의 컴포넌트가 함께 바뀐다. 컴포넌트마다 다른 반경을 주지 않는다.

## 6. 글꼴과 언어 — 언어 팩

- **기본 언어 팩**
  - `ko`: Pretendard(함께 배포, SIL OFL 1.1), `word-break: keep-all`
  - `en`: Inter
  - `ja`: Noto Sans JP
  - Inter·Noto Sans JP는 함께 넣지 않았다. 사이트가 불러오지 않으면 시스템 글꼴로 보인다.
- **전환**: `<html lang>`으로 바뀐다. 한 페이지 안에서 `<span lang="en">`처럼 섞어 써도 된다.
  - `tokens.css`의 `[lang|="xx"]` 블록이 글꼴·줄바꿈을 다시 지정한다.
  - 한국어 안의 다른 언어는 keep-all을 물려받지 않는다.
- **Pretendard 쓰기**: `fonts.css`를 `tokens.css` 앞에 불러온다. 한글 서브셋이라 쓰인 글자의 파일만 내려받는다.
- **keep-all**: 언어 팩에만 둔다. 컴포넌트 CSS에 다시 쓰면 lint(`ux-baseline/keep-all-lang-ko`)가 경고한다.
- **브랜드 글꼴**은 테마의 `locales`로 바꾼다. `font.family.base`를 `overrides`로 바꾸면 오류다.

  ```json
  "locales": {
    "ko": { "font_family": ["Brand Sans KR", "Pretendard", "sans-serif"] },
    "en": { "font_family": ["Brand Sans", "Inter", "sans-serif"], "line_height": 1.6 }
  }
  ```

  - 바꿀 수 있는 것은 `font_family`(마지막은 generic family, TYPO-030)와 `line_height`(1.5 이상, TYPO-004)뿐이다.
  - KRDS 표준형 서비스(TYPO-010)는 `ko.font_family`를 `["Pretendard GOV", …]`로 두고, 그 글꼴은 사이트가 불러온다.
- **오른쪽에서 왼쪽 언어**: `<html dir="rtl">`. 컴포넌트는 논리 방향 속성(LAYOUT-060)만 써서 배치가 저절로 뒤집힌다.
  - 방향 아이콘·`translateX`만 `:dir(rtl)`에서 따로 뒤집었다.

## 7. 빌드와 사용

```sh
python scripts/build_tokens.py --theme themes/acme.theme.json \
  --out-css build/acme/tokens.css --out-json build/acme/tokens.json --report build/acme/contrast.md
```

- 저장소 기본 산출물(`tokens/build/tokens.css`)은 `zinc` 테마다. 다른 테마는 출력 경로를 따로 준다.
- 사이트에서는 빌드한 `tokens.css`를 `vendor/ux-baseline/tokens.css` 대신 불러온다.
  - `npx ux-baseline update`는 vendor 폴더의 파일만 다시 쓰므로, 테마 산출물은 그 밖에 둔다.
- 테마를 고치면 같은 명령으로 다시 빌드한다. 대비 게이트·스키마 검사가 함께 돈다.

## 8. 디자인 시스템(claude.ai)에 반영

claude.ai 의 "UX Baseline design system" 토큰은 저장소에서 만든다.

```sh
python scripts/ds_sync.py --out build/design-system     # tokens.json·tokens.css·fonts/pretendard/
python scripts/ds_sync.py --check                       # 만들지 않고 검사만(validate.py 도 같은 검사를 돌린다)
```

- **정본은 `tokens/design-system.yaml`**이다. 토큰 설명 문구, 대비를 잴 짝, 글자 스타일 묶음과 견본 문구가 들어 있다. 설명을 고칠 때는 디자인 시스템이 아니라 이 파일을 고친다.
- **생성하는 것**
  - 모든 값
  - 테마 3개(기본·다크·선명한 화면)의 대비 수치. 계산은 대비 게이트와 같다.
  - 기준 미달 문장. KRDS 원본 미달은 선명한 화면과 `tokens/contrast.yaml` 예외로 판단한다.
  - 테두리 3:1 분류
  - 팔레트의 흰색·검정 대비
  - 글자 스타일 설명
- **토큰을 더하면** 이 파일에도 설명을 더해야 한다. 빠지면 `validate.py`가 오류를 낸다.
- **올리는 일(design-sync)은 사람이 한다.** 나온 폴더를 확인한 뒤 올린다. 컴포넌트 미리보기(디자인 시스템의 components/)는 이 스크립트 범위 밖이다.
