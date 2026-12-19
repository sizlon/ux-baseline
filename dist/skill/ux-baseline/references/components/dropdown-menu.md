# 드롭다운 메뉴(동작 메뉴) (`.dropdown-menu`)

ux-baseline 컴포넌트 규격. 자동 생성 파일이다. 표준 마크업·CSS는 lint/ 검사기로 검증했다.

버튼을 누르면 그 화면에서 실행할 동작(편집·복사·삭제·내보내기 등) 목록을 펼친다. ARIA 메뉴 버튼·메뉴 패턴(role="menu", 방향키 이동)을 따른다(A11Y-059).

## 대신 쓸 것
- 펼친 항목이 다른 페이지로 가는 링크(유틸리티 링크, 언어 목록) → 디스클로저 + 링크 목록(header 의 유틸리티 드롭다운, language-switcher) — role="menu" 를 쓰지 않고 Tab 으로 이동 (A11Y-059)
- 여러 값 중 하나를 골라 폼 값으로 제출 → 셀렉트(select) (FORM-039)
- 안에 입력란·체크박스·버튼 묶음 같은 자유로운 내용(필터, 공유 패널) → 팝오버(popover) (A11Y-059)
- 동작이 2개 이하이고 자리가 있음 → 버튼을 화면에 그대로 둔다 — 메뉴 안의 동작은 열기 전에는 보이지 않는다 (COPY-009)

## 구성

| 부분 | 클래스 | 요소 | 필수 | 설명 |
|---|---|---|---|---|
| 루트 | `.dropdown-menu` | `div` | 예 | 여는 버튼과 메뉴를 묶고 메뉴 위치의 기준(position relative)이 된다. |
| 여는 버튼 | `.dropdown-menu__trigger` | `button` | 예 | aria-haspopup="menu", aria-expanded(열림 true·닫힘 false), aria-controls=메뉴 id. 보이는 텍스트 레이블을 둔다. 아이콘만 쓰면(더보기 ⋯) 툴팁 규격으로 이름을 준다(A11Y-025). |
| 펼침 아이콘 | `.dropdown-menu__chevron` | `svg` |  | aria-hidden="true". 열리면 위로 뒤집힌다. |
| 메뉴 | `.dropdown-menu__list` | `ul` | 예 | role="menu", aria-labelledby=여는 버튼 id. DOM 에서 여는 버튼 바로 다음에 둔다(A11Y-008). 닫혀 있으면 hidden. |
| 메뉴 항목 | `.dropdown-menu__item` | `li` | 예 | role="menuitem", tabindex="-1" — Tab 순서에 넣지 않고 방향키로 스크립트가 초점을 옮긴다. 쓸 수 없는 항목은 aria-disabled="true"(초점은 받고 실행하지 않는다). 켜고 끄는 항목은 role="menuitemcheckbox" + aria-checked. |
| 위험 항목 | `.dropdown-menu__item--danger` | `li` |  | 삭제처럼 되돌릴 수 없는 동작. 글자 색만이 아니라 레이블 문구로 위험을 알리고(COLOR-001), 실행하면 확인 대화상자를 연다(STATE-003). 메뉴 끝에 구분선 다음에 둔다. |
| 구분선 | `.dropdown-menu__separator` | `li` |  | role="separator". 초점을 받지 않는다. |

## 표준 마크업

```html
<div class="dropdown-menu">
  <button class="dropdown-menu__trigger" type="button" id="row-actions-button" aria-haspopup="menu" aria-expanded="true" aria-controls="row-actions">
    동작
    <svg class="dropdown-menu__chevron" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m6 9 6 6 6-6"/></svg>
  </button>
  <ul class="dropdown-menu__list" role="menu" id="row-actions" aria-labelledby="row-actions-button">
    <li class="dropdown-menu__item" role="menuitem" tabindex="-1">편집</li>
    <li class="dropdown-menu__item" role="menuitem" tabindex="-1">복사본 만들기</li>
    <li class="dropdown-menu__item" role="menuitem" tabindex="-1" aria-disabled="true">내보내기</li>
    <li class="dropdown-menu__separator" role="separator"></li>
    <li class="dropdown-menu__item dropdown-menu__item--danger" role="menuitem" tabindex="-1">삭제</li>
  </ul>
</div>
```

## 표준 CSS (토큰만 사용)

```css
.dropdown-menu {
  position: relative;
  display: inline-block;
}
.dropdown-menu__trigger {
  display: inline-flex;
  align-items: center;
  gap: var(--space-gap-2);
  min-block-size: var(--size-height-6);
  padding-inline: var(--space-padding-6) var(--space-padding-4);
  border: var(--border-width-variable-regular) solid var(--color-border-gray);
  border-radius: var(--radius-medium1);
  background-color: var(--color-surface-white);
  color: var(--color-text-basic);
  font-size: var(--font-size-label-medium);
  cursor: pointer;
}
.dropdown-menu__trigger:hover {
  background-color: var(--color-action-secondary-hover);
}
.dropdown-menu__trigger:active {
  background-color: var(--color-action-secondary-pressed);
}
.dropdown-menu__trigger:focus-visible {
  outline: var(--space-scale-2) solid var(--color-border-primary);
  outline-offset: var(--space-scale-1);
}
.dropdown-menu__chevron {
  inline-size: var(--size-height-2);
  block-size: var(--size-height-2);
  fill: none;
  stroke: var(--color-icon-gray);
  stroke-width: 2;
}
.dropdown-menu__trigger[aria-expanded="true"] .dropdown-menu__chevron {
  rotate: 180deg;
}
.dropdown-menu__list {
  position: absolute;
  inset-block-start: calc(100% + var(--space-gap-1));
  inset-inline-start: 0;
  z-index: 20;
  min-inline-size: max(100%, 10rem);
  max-inline-size: calc(100vw - var(--layout-screen-margin-small) * 2);
  margin: 0;
  padding: var(--space-padding-2);
  border: var(--border-width-static-regular) solid var(--color-border-gray-light);
  border-radius: var(--radius-medium1);
  background-color: var(--color-surface-white);
  box-shadow: var(--shadow-2);
  list-style: none;
}
.dropdown-menu__list[hidden] {
  display: none;
}
.dropdown-menu__item {
  display: flex;
  align-items: center;
  min-block-size: var(--size-height-4);
  padding-inline: var(--space-padding-4);
  border-radius: var(--radius-small1);
  color: var(--color-text-basic);
  font-size: var(--font-size-label-medium);
  cursor: pointer;
}
.dropdown-menu__item:hover,
.dropdown-menu__item:focus {
  background-color: var(--color-action-secondary-hover);
}
.dropdown-menu__item:focus-visible {
  outline: var(--space-scale-2) solid var(--color-border-primary);
  outline-offset: calc(var(--space-scale-2) * -1);
}
.dropdown-menu__item--danger {
  color: var(--color-text-danger);
}
.dropdown-menu__item[aria-disabled="true"] {
  color: var(--color-text-disabled);
  cursor: not-allowed;
}
.dropdown-menu__separator {
  margin-block: var(--space-gap-1);
  border-block-start: var(--border-width-static-regular) solid var(--color-divider-gray-light);
}
@media (forced-colors: active) {
  .dropdown-menu__item:hover,
  .dropdown-menu__item:focus {
    outline: var(--space-scale-1) solid Highlight;
  }
}
```

## 상태
- **닫힘(기본)**: 메뉴에 hidden, 여는 버튼은 aria-expanded="false". 예시 markup 은 열림 상태다.
- **열림**: 메뉴의 hidden 을 지우고 aria-expanded="true". 연 키에 따라 첫 항목(Enter·Space·아래 방향키) 또는 마지막 항목(위 방향키)에 초점을 옮긴다.
- **항목 실행**: Enter(또는 Space)·클릭으로 동작을 실행하고 메뉴를 닫은 뒤 초점을 여는 버튼으로 옮긴다. 대화상자를 여는 동작이면 대화상자가 닫힐 때 초점이 여는 버튼으로 돌아온다.
- **위치 뒤집기**: 아래 공간이 메뉴 높이보다 작으면 버튼 위에 펼치고, 끝 정렬로 뷰포트 밖으로 나가면 inset-inline-end 0 으로 옮긴다. 버튼을 가리지 않는다.

## 키보드

| 키 | 동작 |
|---|---|
| Enter / Space (여는 버튼) | 메뉴를 열고 첫 항목에 초점을 옮긴다. |
| 아래 / 위 방향키 (여는 버튼) | 메뉴를 열고 첫 항목(아래) 또는 마지막 항목(위)에 초점을 옮긴다. |
| 아래 / 위 방향키 (메뉴 안) | 다음·이전 항목으로 초점을 옮긴다. 마지막에서 아래는 첫 항목으로, 첫 항목에서 위는 마지막으로 돈다. 구분선은 건너뛰고, aria-disabled 항목에는 초점이 간다. |
| Home / End | 첫·마지막 항목으로 초점을 옮긴다. |
| 글자 키 | 그 글자로 시작하는 다음 항목으로 초점을 옮긴다(한글은 첫 음절 기준). |
| Enter / Space (항목) | 항목을 실행하고 메뉴를 닫는다. aria-disabled 항목은 아무것도 하지 않는다. |
| Esc | 메뉴를 닫고 초점을 여는 버튼으로 옮긴다(A11Y-040). |
| Tab / Shift+Tab | 메뉴 항목 사이를 오가지 않는다. 메뉴를 닫고 여는 버튼의 다음·이전 요소로 초점을 옮긴다(A11Y-012). |

## 동작
- 동작 메뉴만 이 규격을 쓴다. 항목이 페이지 이동 링크이면 role="menu" 를 쓰지 않고 디스클로저 + 링크 목록으로 둔다(A11Y-059).
- 메뉴 바깥을 클릭하면 메뉴를 닫는다. 초점은 옮기지 않는다(A11Y-040).
- 항목 초점은 tabindex="-1" 항목에 element.focus() 로 옮긴다(롤링 초점). 메뉴가 열려 있는 동안 초점은 메뉴 안에만 있고, 메뉴를 닫으면 여는 버튼으로 돌아온다.
- 쓸 수 없는 항목은 숨기지 않고 aria-disabled 로 보여 주고 초점도 받게 한다 — 무엇을 할 수 없는지 알 수 있게 한다.
- 삭제처럼 되돌릴 수 없는 동작은 메뉴 끝, 구분선 다음에 두고, 실행하면 확인 대화상자를 연다(STATE-003). 위험은 색만이 아니라 레이블로 알린다(COLOR-001).
- 하위 메뉴(메뉴 안의 메뉴)는 쓰지 않는다. 항목이 많으면 동작을 화면에 꺼내거나 묶음을 나눈다.
- 메뉴는 뷰포트 안에 전부 보이게 하고 여는 버튼을 가리지 않는다(LAYOUT-057).

## 적용 룰

| ID | 강도 | 룰 |
|---|---|---|
| A11Y-008 | MUST | 읽는 순서가 의미에 영향을 주는 콘텐츠는 DOM 순서를 시각적 읽기 순서와 같게 한다. |
| A11Y-011 | MUST | 모든 기능을 키 입력 타이밍에 의존하지 않는 키보드 조작만으로 쓸 수 있게 한다. |
| A11Y-012 | MUST | 키보드 초점이 들어갈 수 있는 모든 컴포넌트에서 키보드만으로 초점을 빼낼 수 있게 하고, 수정자 없는 방향키·Tab 같은 표준 방법이 아니면 빠져나오는 방법을 안내한다. |
| A11Y-015 | MUST | 순차 탐색 순서가 의미나 조작에 영향을 주는 페이지에서는 초점이 의미와 조작을 보존하는 순서로 이동하게 한다. |
| A11Y-016 | MUST | 키보드로 조작할 수 있는 모든 UI에서 키보드 초점 표시가 보이게 한다. |
| A11Y-025 | MUST | 모든 UI 컴포넌트(폼 요소·링크·스크립트로 만든 위젯)의 이름과 역할을 프로그램으로 판별할 수 있게 하고, 사용자가 설정하는 상태·속성·값과 그 변경을 보조기술에 전달한다. |
| A11Y-040 | SHOULD | 셀렉트·언어 변경·화면 크기 조정 같은 드롭다운의 옵션 목록이 펼쳐진 상태에서 레이블·컨테이너·목록이 아닌 영역을 클릭하면 목록을 접고, Esc를 누르면 목록을 접은 뒤 초점을 컨테이너로 옮긴다. |
| A11Y-059 | SHOULD | 버튼으로 여는 목록의 항목이 그 화면에서 실행하는 동작(편집·복사·삭제·내보내기 등)이면 ARIA 메뉴 버튼·메뉴 패턴으로 만들고(여는 버튼에 aria-haspopup="menu"와 aria-expanded, 목록에 role="menu", 항목에 role="menuitem"·menuitemcheckbox·menuitemradio, 위·아래 방향키로 항목 이동, Home·End로 처음·마지막 항목, Esc로 닫고 여는 버튼으로 초점, Tab으로 메뉴를 닫고 다음 요소로 이동), 항목이 다른 페이지로 가는 링크이면 role="menu"를 쓰지 않고 aria-expanded 디스클로저 버튼과 링크 목록으로 만들어 Tab으로 이동하게 한다. |
| COLOR-001 | MUST | 색만으로 정보를 전달하거나 동작·응답 요청·요소를 구분하지 않고, 텍스트·아이콘·패턴·밑줄 같은 다른 시각 단서를 함께 쓰거나 두 색의 명도 대비를 3:1 이상으로 한다. |
| COPY-009 | SHOULD | 사용자가 작업을 마치는 데 반드시 알아야 하는 정보는 별도 조작 없이 보이는 본문(인라인 텍스트)에 두고, 툴팁·맥락적 도움말·도움 패널·접힌 디스클로저·아코디언·캐러셀 안에만 두지 않는다. |
| FORM-039 | MAY | 옵션 목록을 펼쳐 둘 공간이 부족하거나 모바일 웹 사용이 중요한 화면의 단일 선택에는 커스텀 드롭다운 대신 브라우저 기본 select 요소를 쓴다. |
| LAYOUT-057 | SHOULD | 툴팁·맥락적 도움말·코치마크 팝오버는 모든 화면 너비에서 뷰포트 안에 전부 보이게 하고, 활성화 버튼과 안내 대상 본문 요소를 가리지 않는 방향으로 표시한다. |
| SHAPE-004 | MAY | 그림자는 정의된 단계 토큰만 쓰고 단계를 용도에 고정한다(KRDS: 셀렉트 shadow2, 툴팁 shadow3, 모달 shadow4와 딤드, 긴급 공지 shadow2와 고도 -1 표면). |
| STATE-003 | SHOULD | 확인(재확인) 대화상자는 실행 후 서비스 안에서 되돌릴 수 없거나 사용자가 결과·부작용을 알아야 하는 동작에만 쓰고, 대화상자 본문에 실행될 내용과 그 결과를 쓰며, 실행 버튼과 취소 버튼을 함께 둔다. |
