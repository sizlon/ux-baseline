# 팝오버(비모달 패널) (`.popover`)

ux-baseline 컴포넌트 규격. 자동 생성 파일이다. 표준 마크업·CSS는 lint/ 검사기로 검증했다.

버튼 옆에 공유·필터 같은 작은 대화형 패널을 띄운다. 화면의 나머지는 그대로 쓸 수 있다(비모달). HTML popover 속성(popover="auto")으로 만들어 바깥 클릭·Esc 닫기와 초점 복귀를 브라우저가 처리한다.

## 대신 쓸 것
- 화면 요소에 대한 도움말·설명을 보여 줌 → 맥락적 도움말(contextual-help) (A11Y-055)
- 아이콘 단독 버튼의 이름을 보여 줌 → 툴팁(tooltip) (COPY-045)
- 그 화면에서 실행할 동작 목록 → 드롭다운 메뉴(dropdown-menu) (A11Y-059)
- 끝내기 전에는 다른 곳을 쓰면 안 되는 작업(되돌릴 수 없는 확인, 여러 단계 입력) → 모달(modal) (STATE-003)

## 구성

| 부분 | 클래스 | 요소 | 필수 | 설명 |
|---|---|---|---|---|
| 루트 | `.popover` | `div` | 예 | 여는 버튼과 팝오버를 묶는다. 팝오버는 DOM 에서 여는 버튼 바로 다음에 둔다 — 열리면 Tab 순서에서 버튼 다음이 팝오버다(A11Y-008, A11Y-015). |
| 여는 버튼 | `.popover__trigger` | `button` | 예 | popovertarget=팝오버 id. 브라우저가 펼침 상태(aria-expanded 와 같은 값)를 보조기술에 알린다. aria-controls·aria-haspopup 은 쓰지 않는다. |
| 팝오버 | `.popover__panel` | `div` | 예 | popover(= popover="auto"), role="group", aria-labelledby=팝오버 제목. 열리면 최상위 층(top layer)에 그려져 부모의 overflow 에 잘리지 않는다. |
| 팝오버 머리 | `.popover__header` | `div` | 예 | 제목 → 닫기 버튼 순서(A11Y-008). |
| 팝오버 제목 | `.popover__title` | `h2` | 예 |  |
| 닫기 버튼 | `.popover__close` | `button` | 예 | popovertarget=팝오버 id, popovertargetaction="hide", 접근 가능한 이름 '○○ 닫기'. |
| 내용 | `.popover__body` | `div` | 예 | 입력란·체크박스·버튼처럼 대화형 요소를 둔다. 각 요소는 해당 규격(text-field, checkbox, button)을 따른다. |

## 표준 마크업

```html
<div class="popover">
  <button class="popover__trigger" type="button" popovertarget="share-popover">공유</button>
  <div class="popover__panel" id="share-popover" popover role="group" aria-labelledby="share-popover-title">
    <div class="popover__header">
      <h2 class="popover__title" id="share-popover-title">이 공지 공유</h2>
      <button class="popover__close" type="button" popovertarget="share-popover" popovertargetaction="hide" aria-label="공유 닫기">
        <svg class="popover__close-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 6l12 12M18 6 6 18"/></svg>
      </button>
    </div>
    <div class="popover__body">
      <label class="popover__label" for="share-url">링크</label>
      <div class="popover__row">
        <input class="popover__input" id="share-url" type="url" value="https://example.go.kr/notice/1042" readonly>
        <button class="popover__action" type="button">링크 복사</button>
      </div>
    </div>
  </div>
</div>
```

## 표준 CSS (토큰만 사용)

```css
.popover {
  display: inline-block;
}
.popover__trigger,
.popover__action {
  display: inline-flex;
  align-items: center;
  min-block-size: var(--size-height-6);
  padding-inline: var(--space-padding-6);
  border: var(--border-width-variable-regular) solid var(--color-border-gray);
  border-radius: var(--radius-medium1);
  background-color: var(--color-surface-white);
  color: var(--color-text-basic);
  font-size: var(--font-size-label-medium);
  cursor: pointer;
}
.popover__trigger:hover,
.popover__action:hover,
.popover__close:hover {
  background-color: var(--color-action-secondary-hover);
}
.popover__trigger:active,
.popover__action:active,
.popover__close:active {
  background-color: var(--color-action-secondary-pressed);
}
.popover__panel {
  inline-size: min(22.5rem, 100vw - var(--layout-screen-margin-small) * 2);
  padding: var(--space-padding-6);
  border: var(--border-width-variable-regular) solid var(--color-border-gray);
  border-radius: var(--radius-xlarge2);
  background-color: var(--color-surface-white-subtler);
  box-shadow: var(--shadow-3);
  color: var(--color-text-basic);
  font-size: var(--font-size-body-small);
  line-height: var(--font-line-height-base);
}
@supports (position-area: block-end) {
  .popover__panel {
    inset: auto;
    margin: 0;
    margin-block-start: var(--space-gap-3);
    position-area: block-end span-inline-end;
    position-try-fallbacks: flip-block, flip-inline;
  }
}
.popover__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-gap-3);
}
.popover__title {
  margin: 0;
  font-size: var(--font-size-heading-xsmall);
  font-weight: var(--font-weight-bold);
}
.popover__close {
  display: inline-grid;
  place-items: center;
  inline-size: var(--layout-target-min);
  block-size: var(--layout-target-min);
  padding: 0;
  border: 0;
  border-radius: var(--radius-small1);
  background-color: transparent;
  cursor: pointer;
}
.popover__close-icon {
  inline-size: var(--size-height-2);
  block-size: var(--size-height-2);
  fill: none;
  stroke: var(--color-icon-gray);
  stroke-width: 2;
}
.popover__body {
  display: flex;
  flex-direction: column;
  gap: var(--space-gap-2);
  margin-block-start: var(--space-gap-5);
}
.popover__label {
  font-size: var(--font-size-label-medium);
  font-weight: var(--font-weight-bold);
}
.popover__row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-gap-2);
}
.popover__input {
  flex: 1 1 10rem;
  min-inline-size: 0;
  min-block-size: var(--size-height-6);
  padding-inline: var(--space-padding-4);
  border: var(--border-width-variable-regular) solid var(--color-input-border);
  border-radius: var(--radius-medium1);
  background-color: var(--color-input-surface);
  color: var(--color-text-basic);
  font-size: var(--font-size-body-medium);
}
.popover__trigger:focus-visible,
.popover__action:focus-visible,
.popover__close:focus-visible,
.popover__input:focus-visible {
  outline: var(--space-scale-2) solid var(--color-border-primary);
  outline-offset: var(--space-scale-1);
}
```

## 상태
- **닫힘(기본)**: popover 속성 요소는 처음에 숨어 있다(브라우저 기본). 여는 버튼은 접힘 상태로 알려진다.
- **열림**: 여는 버튼을 누르면 브라우저가 팝오버를 최상위 층에 보이고 펼침 상태를 알린다. 초점은 여는 버튼에 그대로 있고, 다음 Tab 이 팝오버 안 첫 요소다. 다른 popover="auto" 팝오버(조상이 아닌 것)는 닫힌다.
- **닫힘(사용자)**: Esc·닫기 버튼·여는 버튼 다시 누름·바깥 클릭으로 닫힌다. 키보드(Esc)로 닫으면 브라우저가 초점을 여는 버튼으로 돌린다. 닫기 버튼으로 닫을 때 초점이 팝오버 안에 있었으면 스크립트가 여는 버튼으로 옮긴다.
- **위치 뒤집기**: 기본은 여는 버튼 아래·시작 쪽 정렬. 뷰포트 밖으로 나가면 위·끝 쪽으로 뒤집는다(position-try-fallbacks). 버튼을 가리지 않는다. 앵커 배치를 지원하지 않는 브라우저에서는 뷰포트 가운데에 뜬다(브라우저 기본).

## 키보드

| 키 | 동작 |
|---|---|
| Enter / Space (여는 버튼) | 팝오버를 열고 닫는다. 초점은 버튼에 남는다. |
| Tab / Shift+Tab | 열려 있으면 여는 버튼 → 팝오버 안 요소 → 페이지의 다음 요소 순서로 이동한다. 팝오버 밖으로 Tab 으로 나갈 수 있다(초점 가둠 없음, A11Y-012). 초점이 밖으로 나가도 팝오버는 닫히지 않는다. |
| Esc | 팝오버를 닫고 초점을 여는 버튼으로 돌린다(브라우저 기본, A11Y-040). |

## 동작
- 팝오버는 비모달이다. 배경을 어둡게 하지 않고 초점을 가두지 않으며, 바깥을 클릭하면 닫힌다(popover="auto" 의 바깥 클릭 닫기). 끝내기 전에 다른 곳을 쓰면 안 되는 작업에는 모달을 쓴다.
- 여닫기·Esc·바깥 클릭·초점 복귀·Tab 순서는 브라우저의 popover 기능에 맡긴다 — 이 규격은 스크립트 없이 동작한다. 같은 기능을 스크립트로 다시 만들지 않는다.
- 한 번에 팝오버 하나만 연다. 다른 auto 팝오버를 열면 앞의 것이 닫힌다(브라우저 기본). 팝오버 안에서 다른 팝오버나 모달을 열지 않는다(STATE-027 과 같은 원칙).
- 도움말·설명만 담으면 맥락적 도움말을 쓴다(A11Y-055). 팝오버에는 공유·필터처럼 사용자가 조작하는 내용을 둔다.
- 작업에 꼭 필요한 정보는 팝오버 안에만 두지 않는다(COPY-009).
- 팝오버는 뷰포트 안에 전부 보이게 하고 여는 버튼을 가리지 않는다(LAYOUT-057). 너비는 화면 여백을 뺀 뷰포트 너비를 넘지 않는다.

## 적용 룰

| ID | 강도 | 룰 |
|---|---|---|
| A11Y-008 | MUST | 읽는 순서가 의미에 영향을 주는 콘텐츠는 DOM 순서를 시각적 읽기 순서와 같게 한다. |
| A11Y-012 | MUST | 키보드 초점이 들어갈 수 있는 모든 컴포넌트에서 키보드만으로 초점을 빼낼 수 있게 하고, 수정자 없는 방향키·Tab 같은 표준 방법이 아니면 빠져나오는 방법을 안내한다. |
| A11Y-015 | MUST | 순차 탐색 순서가 의미나 조작에 영향을 주는 페이지에서는 초점이 의미와 조작을 보존하는 순서로 이동하게 한다. |
| A11Y-016 | MUST | 키보드로 조작할 수 있는 모든 UI에서 키보드 초점 표시가 보이게 한다. |
| A11Y-025 | MUST | 모든 UI 컴포넌트(폼 요소·링크·스크립트로 만든 위젯)의 이름과 역할을 프로그램으로 판별할 수 있게 하고, 사용자가 설정하는 상태·속성·값과 그 변경을 보조기술에 전달한다. |
| A11Y-040 | SHOULD | 셀렉트·언어 변경·화면 크기 조정 같은 드롭다운의 옵션 목록이 펼쳐진 상태에서 레이블·컨테이너·목록이 아닌 영역을 클릭하면 목록을 접고, Esc를 누르면 목록을 접은 뒤 초점을 컨테이너로 옮긴다. |
| A11Y-055 | SHOULD | 팝오버 안에 링크·버튼 같은 대화형 요소가 필요하면 툴팁 대신 맥락적 도움말을 쓴다. |
| A11Y-059 | SHOULD | 버튼으로 여는 목록의 항목이 그 화면에서 실행하는 동작(편집·복사·삭제·내보내기 등)이면 ARIA 메뉴 버튼·메뉴 패턴으로 만들고(여는 버튼에 aria-haspopup="menu"와 aria-expanded, 목록에 role="menu", 항목에 role="menuitem"·menuitemcheckbox·menuitemradio, 위·아래 방향키로 항목 이동, Home·End로 처음·마지막 항목, Esc로 닫고 여는 버튼으로 초점, Tab으로 메뉴를 닫고 다음 요소로 이동), 항목이 다른 페이지로 가는 링크이면 role="menu"를 쓰지 않고 aria-expanded 디스클로저 버튼과 링크 목록으로 만들어 Tab으로 이동하게 한다. |
| COPY-009 | SHOULD | 사용자가 작업을 마치는 데 반드시 알아야 하는 정보는 별도 조작 없이 보이는 본문(인라인 텍스트)에 두고, 툴팁·맥락적 도움말·도움 패널·접힌 디스클로저·아코디언·캐러셀 안에만 두지 않는다. |
| COPY-045 | SHOULD | 아이콘 단독 컨트롤의 레이블을 보여줄 때는 맥락적 도움말 대신 툴팁을 쓰고, 작업 완료에 반드시 필요한 정보는 맥락적 도움말 팝오버에 숨기지 않고 인라인 도움말이나 도움 패널로 제공한다. |
| LAYOUT-057 | SHOULD | 툴팁·맥락적 도움말·코치마크 팝오버는 모든 화면 너비에서 뷰포트 안에 전부 보이게 하고, 활성화 버튼과 안내 대상 본문 요소를 가리지 않는 방향으로 표시한다. |
| SHAPE-004 | MAY | 그림자는 정의된 단계 토큰만 쓰고 단계를 용도에 고정한다(KRDS: 셀렉트 shadow2, 툴팁 shadow3, 모달 shadow4와 딤드, 긴급 공지 shadow2와 고도 -1 표면). |
| STATE-003 | SHOULD | 확인(재확인) 대화상자는 실행 후 서비스 안에서 되돌릴 수 없거나 사용자가 결과·부작용을 알아야 하는 동작에만 쓰고, 대화상자 본문에 실행될 내용과 그 결과를 쓰며, 실행 버튼과 취소 버튼을 함께 둔다. |
| STATE-027 | SHOULD | 맥락적 도움말 팝오버는 한 번에 1개만 열고, 팝오버 안에서 다른 맥락적 도움말 팝오버나 모달을 열지 않는다. |
