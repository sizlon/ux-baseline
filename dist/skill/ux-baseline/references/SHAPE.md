# SHAPE — 형태 (반경·그림자·엘리베이션·딤드)

ux-baseline 확정 룰. 자동 생성 파일이다.

| ID | 강도 | 룰 |
|---|---|---|
| SHAPE-001 | MUST | 모서리 반경은 디자인 토큰의 단계 값에서만 고르고, 같은 크기 단계에 속하거나 함께 배치되는 비슷한 크기의 컴포넌트에는 같은 반경 토큰을 쓴다. |
| SHAPE-003 | SHOULD | % 단위 반경은 프로필 사진·원형 아이콘 버튼처럼 완전한 원형이 필요한 정사각형 요소에만 쓰고, 그 밖의 컴포넌트에는 px 기반 반경 토큰을 쓴다. |
| SHAPE-005 | SHOULD | 배경 딤드는 모달·바텀시트·알림 팝업처럼 주의를 집중시켜야 하는 레이어에만 쓰고, 한 번에 한 겹만 표시하며, 딤드 위에서도 닫기 버튼 같은 조작 영역이 분명히 보이게 한다. |
| SHAPE-002 | MAY | KRDS 표준형 반경은 컨테이너 높이 × 0.125를 반올림하고, 결과가 홀수면 바로 위 짝수로 올리며, 12px를 넘지 않게 한다. |
| SHAPE-004 | MAY | 그림자는 정의된 단계 토큰만 쓰고 단계를 용도에 고정한다(KRDS: 셀렉트 shadow2, 툴팁 shadow3, 모달 shadow4와 딤드, 긴급 공지 shadow2와 고도 -1 표면). |
| SHAPE-006 | MAY | 그림자가 약한 엘리베이션 단계(그림자 1단계·고도 +1)의 표면과 선명한 화면 모드의 표면에는 경계선을 함께 써서 배경과 구분한다. |

## SHAPE-001 반경은 단계 토큰에서

- 강도: **MUST**
- 룰: 모서리 반경은 디자인 토큰의 단계 값에서만 고르고, 같은 크기 단계에 속하거나 함께 배치되는 비슷한 크기의 컴포넌트에는 같은 반경 토큰을 쓴다.
- 측정 기준: (1) CSS의 border-radius* 값이 var(--radius-*) 토큰, 0, 또는 완전한 원형용 토큰(radius-max) 중 하나다. (2) 같은 단계 컴포넌트는 같은 토큰을 쓴다 — KRDS 표준형: Small(칩·체크박스·라디오·스위치·태그), Medium(버튼·텍스트 입력·텍스트 영역·셀렉트·캐러셀 숫자·단계 표시기·페이지네이션), Large(카드·대화상자), Xlarge(배너·대화상자·바텀시트).
- 판정 방법: stylelint로 값 형식을 검사하고, 컴포넌트별 반경 토큰 매핑표를 대조한다.
- 자동 검사: partial (stylelint/scale-unlimited/declaration-strict-value, stylelint/ux-baseline/token-family)
- 적용 대상: border-radius
- 예외: 외부 라이브러리·KRDS 키트 원본 CSS(CF-049)
- 결정 CF-024: SPACE-001, SHAPE-001, MOTION-010을 MUST로 올린다. 색·타이포 토큰 강제 룰은 COLOR-022·TYPO-032(MUST)로 새로 만든다(4단계 토큰 정의 후). 다섯 룰 모두 프로젝트가 작성한 CSS·JS에만 적용하고, 외부 라이브러리·KRDS 키트 원본 CSS는 검사 대상에서 뺀다(CF-049).
- 근거: 반경이 제각각이면 함께 놓인 컴포넌트가 어긋나 보이고 시스템 일관성이 깨진다.
- 출처: KRDS 디자인 스타일 > 형태 > 표준형 스타일 (가이드라인 PDF 2025.08 129~130·135쪽)

좋은 예 — 함께 배치되는 Medium 단계 컴포넌트가 같은 반경 토큰을 쓴다.
```css
.btn, .input, .select { border-radius: var(--radius-medium1); } /* 같은 Medium 단계 = 같은 토큰 */
```
나쁜 예 — 토큰 밖 값을 쓰고 같은 단계 컴포넌트의 반경이 다르다.
```css
.btn { border-radius: 7px; } .input { border-radius: 3px; } /* 나란히 놓이는데 반경이 다르고 토큰도 아님 */
```

## SHAPE-003 % 반경 제한

- 강도: **SHOULD**
- 룰: % 단위 반경은 프로필 사진·원형 아이콘 버튼처럼 완전한 원형이 필요한 정사각형 요소에만 쓰고, 그 밖의 컴포넌트에는 px 기반 반경 토큰을 쓴다.
- 측정 기준: border-radius에 % 값이 쓰인 요소는 모두 너비 = 높이이고 값이 50%다. 그 밖의 요소의 border-radius는 길이 단위 토큰 값이다.
- 판정 방법: stylelint로 % 반경 선언을 찾고, 해당 요소의 렌더링 크기를 확인한다.
- 자동 검사: partial (stylelint/ux-baseline/radius-percent-allowlist)
- 적용 대상: border-radius
- 근거: % 반경은 컴포넌트 크기 비율마다 모양이 달라져 일관성을 잃고, 작은 컴포넌트에 50%를 주면 의도보다 둥글어진다.
- 출처: KRDS 디자인 스타일 > 형태 > 표현 방법 (가이드라인 PDF 2025.08 134·138쪽)

좋은 예 — % 반경은 정사각형 원형 요소에만 쓴다.
```css
.avatar { inline-size: 40px; block-size: 40px; border-radius: 50%; } /* 정사각형 → 완전한 원 */
.btn { border-radius: var(--radius-medium1); }
```
나쁜 예 — 정사각형이 아닌 컴포넌트에 % 반경을 썼다.
```css
.tag { border-radius: 50%; } /* 가로로 긴 태그가 타원이 됨 */
```

## SHAPE-005 딤드는 한 겹만

- 강도: **SHOULD**
- 룰: 배경 딤드는 모달·바텀시트·알림 팝업처럼 주의를 집중시켜야 하는 레이어에만 쓰고, 한 번에 한 겹만 표시하며, 딤드 위에서도 닫기 버튼 같은 조작 영역이 분명히 보이게 한다.
- 측정 기준: (1) 딤드 오버레이(::backdrop 또는 전체 화면 반투명 레이어)는 모달형 레이어(dialog.showModal(), [role=dialog][aria-modal=true], 바텀시트, 알림 팝업)가 열려 있을 때만 존재한다. (2) 동시에 표시되는 딤드 레이어 수 ≤ 1. (3) 딤드 위 레이어의 닫기·액션 버튼이 딤드보다 위(z-order)에 있고 COLOR-003의 비텍스트 대비 3:1을 충족한다.
- 판정 방법: 모달 위에서 다른 모달·바텀시트를 여는 흐름을 포함해 딤드 레이어 수를 확인한다.
- 자동 검사: none
- 적용 대상: ::backdrop, dialog, 바텀시트, 딤드
- 결정 CF-017: 바텀시트를 겹쳐 띄우더라도 배경 딤드는 맨 위 시트 아래 한 겹만 표시한다.
- 근거: 딤드는 강한 집중 효과라 남용하면 피로를 주고, 겹치면 시각적 혼란이 생긴다.
- 출처: KRDS 디자인 스타일 > 엘리베이션 > 딤드 효과 (가이드라인 PDF 2025.08 189쪽); KRDS 컴포넌트 (여러 페이지)

좋은 예 — 모달이 겹쳐도 딤드는 한 겹만 보인다.
```css
dialog::backdrop { background: var(--color-background-dim); }
dialog.stacked::backdrop { background: transparent; } /* 다른 모달 위에 여는 대화상자는 딤드를 더하지 않음 */
```
나쁜 예 — 중첩 모달마다 딤드를 그려 두 겹이 된다.
```css
dialog::backdrop { background: var(--color-background-dim); } /* 모달 위에 확인 대화상자를 열면 딤드가 두 겹 */
```

## SHAPE-002 표준형 반경 공식

- 강도: **MAY**
- 룰: KRDS 표준형 반경은 컨테이너 높이 × 0.125를 반올림하고, 결과가 홀수면 바로 위 짝수로 올리며, 12px를 넘지 않게 한다.
- 측정 기준: 컴포넌트 높이 h(px)에 대해 반경 r = min(12, 짝수올림(반올림(h × 0.125))). 예: 12→2, 20→4, 40→6, 72→10, 96→12, 120→12.
- 판정 방법: 컴포넌트별 높이와 반경 토큰 값을 표로 만들어 공식 결과와 비교한다.
- 자동 검사: partial (stylelint/ux-baseline/radius-by-height)
- 적용 대상: KRDS 표준형 스타일을 쓰는 공공 서비스
- 예외: KRDS 확장형 스타일은 기관별 비율로 반경을 정할 수 있다(표준형 계층 구조를 참고해 일관성 유지).
- 결정 CF-057: 계산법을 정본으로 한다. 56px·64px 컨테이너의 반경은 8px(토큰 값)이고, 표의 6px는 따르지 않는다.
- 근거: 높이에 비례한 반경은 크기가 달라도 같은 형태감을 유지하게 한다.
- 출처: KRDS 디자인 스타일 > 형태 > 표준형 계산법 (가이드라인 PDF 2025.08 131~132쪽)

좋은 예 — 높이 40px에 공식대로 6px 반경 토큰을 쓴다.
```css
.btn { block-size: 40px; border-radius: var(--radius-medium1); } /* 40 × 0.125 = 5 → 홀수라 6px */
```
나쁜 예 — 공식의 상한 12px를 넘는 반경을 정의했다.
```css
:root { --radius-xlarge: 15px; } /* 배너 높이 120px × 0.125 = 15 그대로 — 상한 12px 초과 */
.banner { block-size: 120px; border-radius: var(--radius-xlarge1); }
```

## SHAPE-004 엘리베이션 단계 고정

- 강도: **MAY**
- 룰: 그림자는 정의된 단계 토큰만 쓰고 단계를 용도에 고정한다(KRDS: 셀렉트 shadow2, 툴팁 shadow3, 모달 shadow4와 딤드, 긴급 공지 shadow2와 고도 -1 표면).
- 측정 기준: (1) box-shadow 값이 그림자 단계 토큰(var(--shadow-1~4)) 또는 none이다. (2) 컴포넌트별 단계가 매핑표와 같다: 기본 버튼·카드 1, 드롭다운·셀렉트·메인 메뉴 2, 툴팁·패널 3, 플로팅 버튼 2(체계 선택, CF-060), 긴급 공지 2(KRDS 엘리베이션 적용 절 — 단계 설명의 '긴급 알림 4단계'는 같은 컴포넌트로 보고 적용 절을 따름, CF-060), 모달 4.
- 판정 방법: stylelint로 값 형식을 검사하고 컴포넌트별 토큰을 매핑표와 대조한다.
- 자동 검사: partial (stylelint/scale-unlimited/declaration-strict-value, stylelint/ux-baseline/token-family)
- 적용 대상: box-shadow, select, [role=tooltip], dialog, 긴급 공지
- 결정 CF-060: FORM-072: aria-disabled 만 쓰고 disabled 금지, aria-disabled 상태에서 클릭·Enter·Space를 해도 값은 경계값 그대로. A11Y-039: 첫 태그를 지우면 새 첫 태그로 초점. STATE-020: 네이티브 progress 우선(html-validate prefer-native-element 와 일치). COPY-048: 아이콘 버튼 이름 툴팁은 대상 아님. SHAPE-004: 플로팅 버튼 2(KRDS에 없는 체계 선택), 긴급 공지 2, 모달 4. KRDS 그림자 단계 설명(PDF 183쪽)의 '4단계: 모달, 긴급 알림'과 엘리베이션 적용(PDF 191쪽)의 '긴급 공지 shadow2'는 같은 컴포넌트(KRDS 컴포넌트 목록에는 '긴급 알림'이 없고 '긴급 공지(Critical alerts)'만 있다)로 보고, 컴포넌트별로 지정한 적용 절(2단계)을 따른다. SPACE-001: var(--layout-screen-margin-*) 도 간격 값으로 허용.
- 근거: 용도별 그림자 단계를 고정하면 요소의 중요도와 상호작용 우선순위가 화면 전체에서 같은 깊이로 읽힌다.
- 출처: KRDS 디자인 스타일 > 엘리베이션 > 단계 구성 / 컴포넌트별 적용 (가이드라인 PDF 2025.08 183·191쪽); UXB_SYSTEM_CHOICE CF-060

좋은 예 — 용도별 그림자 단계 토큰을 매핑표대로 쓴다.
```css
.select-list { box-shadow: var(--shadow-2); }
[role=tooltip] { box-shadow: var(--shadow-3); }
dialog { box-shadow: var(--shadow-4); }
```
나쁜 예 — 툴팁에 매핑표와 다른 그림자 단계를 썼다.
```css
[role=tooltip] { box-shadow: var(--shadow-1); } /* 툴팁은 3단계인데 1단계 사용 */
```

## SHAPE-006 얕은 엘리베이션엔 경계선

- 강도: **MAY**
- 룰: 그림자가 약한 엘리베이션 단계(그림자 1단계·고도 +1)의 표면과 선명한 화면 모드의 표면에는 경계선을 함께 써서 배경과 구분한다.
- 측정 기준: 그림자 1단계 토큰을 쓰거나 고도 +1인 표면(카드·탭·사이드 메뉴 등)과, 선명한 화면 모드의 떠 있는 표면에 border 1px 이상이 있다.
- 판정 방법: 기본 모드와 선명한 화면 모드에서 해당 표면의 border 계산값을 확인한다.
- 자동 검사: none
- 적용 대상: .card, 고도 +1 표면, 선명한 화면 모드
- 근거: 그림자가 미세하거나 어두운 배경에서 잘 보이지 않으면 표면이 배경과 구분되지 않는다.
- 출처: KRDS 디자인 스타일 > 엘리베이션 > 경계선 사용 (가이드라인 PDF 2025.08 190쪽)

좋은 예 — 그림자 1단계 표면에 경계선을 함께 쓴다.
```css
.card { box-shadow: var(--shadow-1); border: 1px solid var(--color-border-gray-light); }
```
나쁜 예 — 얕은 그림자만 있고 경계선이 없다.
```css
.card { box-shadow: var(--shadow-1); border: 0; } /* 미세한 그림자만 있어 밝은 배경과 구분되지 않음 */
```
