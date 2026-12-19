# 콤보박스(입력 자동완성 목록) (`.combobox`)

ux-baseline 컴포넌트 규격. 자동 생성 파일이다. 표준 마크업·CSS는 lint/ 검사기로 검증했다.

옵션이 많은 단일 선택(20개 초과, FORM-037)에서 글자를 입력해 목록을 거른 뒤 하나를 고른다. APG 콤보박스 패턴의 목록 자동완성(수동 선택)을 따르고, DOM 초점은 입력란에 둔 채 aria-activedescendant 로 옵션을 가리킨다. 값은 목록의 옵션 하나만 된다(자유 입력 없음).

## 대신 쓸 것
- 옵션이 7~20개이고 사용자가 목록에 익숙함(시·도, 연도) → 셀렉트(select) — 브라우저 기본 select (FORM-036)
- 옵션이 6개 이하이거나 옵션을 서로 비교해야 고를 수 있음 → 라디오 그룹(radio-group) (FORM-029)
- 목록에 없는 값도 받아야 함(검색어, 자유 입력 주소) → 텍스트 입력(text-field) — 이 규격은 목록 밖 값을 받지 않는다 (FORM-004)
- 고른 항목이 그 화면에서 실행할 동작 → 드롭다운 메뉴(dropdown-menu) (A11Y-059)

## 구성

| 부분 | 클래스 | 요소 | 필수 | 설명 |
|---|---|---|---|---|
| 루트 | `.combobox` | `div` | 예 | 레이블·안내·입력 영역·목록을 묶고 목록 위치의 기준(position relative)이 된다. |
| 레이블 | `.combobox__label` | `label` | 예 | for=입력란 id. 목록의 aria-labelledby 도 이 레이블 id 를 가리킨다(FORM-004). |
| 안내 | `.combobox__hint` | `p` |  | 목록에서 고른다는 것과 글자로 거를 수 있다는 것을 알린다. 입력란의 aria-describedby 에 넣는다. |
| 입력 영역 | `.combobox__field` | `div` | 예 | 입력란과 펼침 버튼을 한 상자로 묶는다. |
| 입력란 | `.combobox__input` | `input` | 예 | type="text", role="combobox", aria-autocomplete="list", aria-expanded(열림 true·닫힘 false), aria-controls=목록 id, autocomplete="off"(브라우저 자동 채우기 목록과 겹치지 않게). 옵션 초점은 aria-activedescendant=옵션 id 로 가리킨다. name 은 두지 않는다 — 제출 값은 값 필드에 있다. |
| 펼침 버튼 | `.combobox__toggle` | `button` | 예 | tabindex="-1"(Tab 순서 밖 — 키보드는 입력란의 방향키로 연다), aria-label="○○ 목록", aria-controls=목록 id, aria-expanded 는 입력란과 같은 값. 터치 화면 읽기 프로그램 사용자가 목록을 여는 데 쓴다. |
| 목록 | `.combobox__list` | `ul` | 예 | role="listbox", aria-labelledby=레이블 id. 닫혀 있으면 hidden. 입력 영역 바로 아래에 펼친다. |
| 옵션 | `.combobox__option` | `li` | 예 | role="option", 고유 id. tabindex 를 두지 않는다(초점은 입력란에 남는다). 가리킨 옵션 하나에만 aria-selected="true". |
| 상태 메시지 | `.combobox__status` | `p` | 예 | role="status". 거른 결과가 0개이면 '일치하는 ○○이 없습니다. 다른 글자로 찾아보세요.'를 넣는다(STATE-001). 결과가 있으면 비운다. |
| 값 필드 | `.combobox__value` | `input` |  | type="hidden", name=제출 이름. 옵션을 고르면 옵션 값, 입력란 글자를 고치면 빈 값이 된다. |
| 오류 메시지 | `.combobox__message` | `p` |  | 제출했을 때 값 필드가 비어 있으면 보인다. 입력란 aria-invalid="true", aria-describedby 에 추가(FORM-080, COPY-005). |

## 표준 마크업

```html
<div class="combobox">
  <label class="combobox__label" id="district-label" for="district-input">시·군·구 (필수)</label>
  <p class="combobox__hint" id="district-hint">목록에서 하나를 고르세요. 글자를 입력하면 목록이 줄어듭니다.</p>
  <div class="combobox__field">
    <input class="combobox__input" id="district-input" type="text" role="combobox" aria-autocomplete="list" aria-expanded="true" aria-controls="district-list" aria-activedescendant="district-option-2" aria-describedby="district-hint" autocomplete="off" required value="강">
    <button class="combobox__toggle" type="button" tabindex="-1" aria-label="시·군·구 목록" aria-controls="district-list" aria-expanded="true">
      <svg class="combobox__chevron" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m6 9 6 6 6-6"/></svg>
    </button>
  </div>
  <!-- [html-validate-disable-next prefer-native-element: 글자로 거르는 입력형 콤보박스의 목록은 select 로 만들 수 없다(A11Y-060)] -->
  <ul class="combobox__list" id="district-list" role="listbox" aria-labelledby="district-label">
    <li class="combobox__option" id="district-option-1" role="option" data-value="gangnam">강남구</li>
    <li class="combobox__option" id="district-option-2" role="option" aria-selected="true" data-value="gangdong">강동구</li>
    <li class="combobox__option" id="district-option-3" role="option" data-value="gangbuk">강북구</li>
    <li class="combobox__option" id="district-option-4" role="option" data-value="gangseo">강서구</li>
  </ul>
  <p class="combobox__status" role="status"></p>
  <input class="combobox__value" type="hidden" name="district" value="">
</div>
```

## 표준 CSS (토큰만 사용)

```css
.combobox {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--space-gap-3);
}
.combobox__label {
  color: var(--color-text-basic);
  font-size: var(--font-size-label-medium);
  font-weight: var(--font-weight-bold);
}
.combobox__hint {
  margin: 0;
  color: var(--color-text-subtle);
  font-size: var(--font-size-body-small);
}
.combobox__field {
  position: relative;
}
.combobox__input {
  inline-size: 100%;
  min-block-size: var(--size-height-6);
  padding-inline: var(--space-padding-6) calc(var(--layout-target-min) + var(--space-padding-4));
  border: var(--border-width-variable-regular) solid var(--color-input-border);
  border-radius: var(--radius-medium1);
  background-color: var(--color-input-surface);
  color: var(--color-text-basic);
  font-size: var(--font-size-body-medium);
}
.combobox__input:focus-visible {
  outline: var(--space-scale-2) solid var(--color-input-border-active);
  outline-offset: var(--space-scale-1);
}
.combobox__toggle {
  position: absolute;
  inset-block: 0;
  inset-inline-end: var(--space-padding-2);
  display: inline-grid;
  place-items: center;
  inline-size: var(--layout-target-min);
  block-size: var(--layout-target-min);
  margin-block: auto;
  padding: 0;
  border: 0;
  border-radius: var(--radius-small1);
  background-color: transparent;
  cursor: pointer;
}
.combobox__toggle:hover {
  background-color: var(--color-action-secondary-hover);
}
.combobox__chevron {
  inline-size: var(--size-height-2);
  block-size: var(--size-height-2);
  fill: none;
  stroke: var(--color-icon-gray);
  stroke-width: 2;
}
.combobox__toggle[aria-expanded="true"] .combobox__chevron {
  rotate: 180deg;
}
.combobox__list {
  position: absolute;
  inset-block-start: calc(100% + var(--space-gap-1));
  inset-inline: 0;
  z-index: 20;
  max-block-size: calc(var(--size-height-4) * 8.5);
  margin: 0;
  padding: var(--space-padding-2);
  overflow-y: auto;
  border: var(--border-width-static-regular) solid var(--color-border-gray-light);
  border-radius: var(--radius-medium1);
  background-color: var(--color-surface-white);
  box-shadow: var(--shadow-2);
  list-style: none;
}
.combobox__list[hidden] {
  display: none;
}
.combobox__option {
  display: flex;
  align-items: center;
  min-block-size: var(--size-height-4);
  padding-inline: var(--space-padding-4);
  border-radius: var(--radius-small1);
  color: var(--color-text-basic);
  font-size: var(--font-size-body-medium);
  cursor: pointer;
}
.combobox__option[hidden] {
  display: none;
}
.combobox__option:hover {
  background-color: var(--color-action-secondary-hover);
}
.combobox__option[aria-selected="true"] {
  background-color: var(--color-action-secondary-hover);
  outline: var(--space-scale-2) solid var(--color-border-primary);
  outline-offset: calc(var(--space-scale-2) * -1);
}
.combobox__status {
  margin: 0;
  color: var(--color-text-subtle);
  font-size: var(--font-size-body-small);
}
.combobox__status:empty {
  display: none;
}
.combobox--error .combobox__input {
  border-color: var(--color-input-border-error);
}
.combobox__message {
  margin: 0;
  color: var(--color-text-danger);
  font-size: var(--font-size-body-small);
}
@media (forced-colors: active) {
  .combobox__option[aria-selected="true"] {
    outline-color: Highlight;
  }
}
```

## 상태
- **닫힘(기본)**: 목록에 hidden, 입력란·펼침 버튼 aria-expanded="false", 입력란에 aria-activedescendant 없음. 예시 markup 은 '강'을 입력하고 두 번째 옵션을 가리킨 열림 상태다.
- **열림**: 목록의 hidden 을 지우고 aria-expanded="true". 아래 방향키로 열면 첫 옵션을, 위 방향키로 열면 마지막 옵션을 가리킨다. 글자 입력이나 펼침 버튼으로 열면 아무 옵션도 가리키지 않는다. 펼침 버튼은 거르지 않은 전체 목록을 연다 — 이미 고른 값이 있어도 다른 옵션을 볼 수 있다.
- **옵션 가리킴**: 입력란 aria-activedescendant=옵션 id, 그 옵션만 aria-selected="true". 목록이 스크롤되면 가리킨 옵션이 보이게 스크롤한다(scrollIntoView block nearest). DOM 초점은 입력란에 있다.
- **걸러짐**: 입력한 글자를 포함하지 않는 옵션에 hidden. aria-activedescendant 를 지운다. 남은 옵션이 0개이면 상태 메시지에 '일치하는 ○○이 없습니다…'를 넣는다.
- **선택됨**: 입력란 값 = 옵션 텍스트, 값 필드 = 옵션 data-value, 목록 닫힘. 입력란 글자를 다시 고치면 값 필드를 비운다.
- **오류**: 제출했을 때 값 필드가 비어 있으면 루트에 combobox--error, 입력란 aria-invalid="true", aria-describedby 에 오류 메시지 id 를 더한다. 예 '시·군·구를 목록에서 골라 주세요. 글자를 입력한 뒤 아래 방향키로 고를 수 있습니다.'

## 키보드

| 키 | 동작 |
|---|---|
| 글자 입력 | 입력란에 글자를 넣고 목록을 열어 그 글자를 포함하는 옵션만 남긴다. 옵션을 가리키고 있었으면 가리킴을 지운다. |
| 조합 중의 키 (한글 등 IME) | 조합 중(isComposing)에 누른 Enter·방향키·Esc 는 무시한다 — 조합 확정에 쓰인다. 조합이 끝나면(compositionend) 목록을 열고 거른다. |
| 아래 방향키 (입력란) | 목록이 닫혀 있으면 열고 첫 옵션을 가리킨다. 열려 있으면 다음 옵션을 가리키고, 마지막 옵션에서는 첫 옵션으로 돈다. |
| 위 방향키 (입력란) | 목록이 닫혀 있으면 열고 마지막 옵션을 가리킨다. 열려 있으면 이전 옵션을 가리키고, 첫 옵션에서는 마지막 옵션으로 돈다. |
| Alt + 아래 방향키 | 옵션을 가리키지 않고 목록만 연다. |
| Enter | 옵션을 가리키고 있으면 그 옵션을 고르고(입력란 값·값 필드 설정) 목록을 닫는다. 가리킨 옵션이 없으면 목록만 닫는다 — 폼을 제출하지 않는다(FORM-002). |
| Esc | 목록이 열려 있으면 닫고 가리킴을 지운다. 닫혀 있으면 입력란과 값 필드를 비운다. 초점은 입력란에 남는다(A11Y-040). |
| 왼쪽 / 오른쪽 방향키, Home / End | 입력란 안에서 커서를 옮기고 옵션 가리킴을 지운다(브라우저 기본 편집 키). |
| Tab / Shift+Tab | 목록을 닫고 다음·이전 요소로 초점을 옮긴다. 옵션을 고르지 않는다. 펼침 버튼은 Tab 순서에 없다. |

## 동작
- 값은 목록의 옵션 하나만 된다. 목록에 없는 글자를 남기고 떠나면 값 필드는 비어 있고, 제출할 때 오류로 알린다(FORM-080). 입력란을 벗어날 때(blur) 오류를 띄우거나 글자를 지우지 않는다.
- 입력한 글자가 옵션 텍스트와 정확히 같으면(앞뒤 공백 제외) 그 옵션을 고른 것으로 본다 — 목록을 열지 않고 정확히 입력한 사람도 값이 들어간다.
- 거르기는 옵션 텍스트에 입력한 글자가 들어 있는지로 한다(한글은 완성된 음절 기준). 조합 중인 글자(compositionstart~compositionend)로는 거르지 않는다 — 조합이 끝난 뒤 거른다.
- 한글 등 조합 입력이 끝날 때(compositionend)에도 목록을 열고 거른다. 브라우저는 compositionend 뒤에 input 이벤트를 다시 내지 않을 수 있으므로, input 에서만 목록을 열면 조합으로 친 글자로는 목록이 열리지 않는다.
- 조합 중(keydown 의 isComposing 이 true)에 누른 Enter·방향키·Esc 등은 조합을 확정하거나 고치는 데 쓰이므로 콤보박스 동작(옵션 고르기·가리키기·목록 닫기)에 쓰지 않고 무시한다.
- 옵션을 마우스로 누르면 그 옵션을 고르고 목록을 닫는다. 초점은 입력란에 남는다(mousedown 기본 동작을 막아 입력란이 blur 되지 않게 한다).
- 입력 영역·목록 바깥을 누르면 목록을 닫는다. 초점은 옮기지 않는다(A11Y-040).
- 옵션을 고르거나 가리키는 것만으로 폼 제출·페이지 이동·다른 입력 변경을 일으키지 않는다(FORM-002).
- 목록은 입력 영역 바로 아래에 펼친다. 아래 공간이 목록 높이보다 작으면 입력 영역 위로 펼친다. 목록이 다른 내용을 가리는 동안에도 입력란은 가리지 않는다.

## 적용 룰

| ID | 강도 | 룰 |
|---|---|---|
| A11Y-008 | MUST | 읽는 순서가 의미에 영향을 주는 콘텐츠는 DOM 순서를 시각적 읽기 순서와 같게 한다. |
| A11Y-011 | MUST | 모든 기능을 키 입력 타이밍에 의존하지 않는 키보드 조작만으로 쓸 수 있게 한다. |
| A11Y-016 | MUST | 키보드로 조작할 수 있는 모든 UI에서 키보드 초점 표시가 보이게 한다. |
| A11Y-025 | MUST | 모든 UI 컴포넌트(폼 요소·링크·스크립트로 만든 위젯)의 이름과 역할을 프로그램으로 판별할 수 있게 하고, 사용자가 설정하는 상태·속성·값과 그 변경을 보조기술에 전달한다. |
| A11Y-037 | SHOULD | 커스텀 셀렉트의 옵션에 초점이 있을 때 Enter를 누르면 그 옵션 값을 선택하고 목록을 접는다. |
| A11Y-040 | SHOULD | 셀렉트·언어 변경·화면 크기 조정 같은 드롭다운의 옵션 목록이 펼쳐진 상태에서 레이블·컨테이너·목록이 아닌 영역을 클릭하면 목록을 접고, Esc를 누르면 목록을 접은 뒤 초점을 컨테이너로 옮긴다. |
| COPY-005 | SHOULD | 오류 메시지는 오류가 난 항목 이름, 무엇이 잘못됐는지, 고치는 방법(또는 사용자가 할 수 있는 다음 행동)을 담아 높임 종결어미로 쓰고, 사용자를 탓하는 표현과 '오류가 발생했습니다'·'유효하지 않은 값입니다' 같은 일반 문구만으로 된 메시지를 쓰지 않는다. |
| FORM-002 | MUST | 입력 필드·셀렉트·라디오 버튼·체크박스·파일 선택의 값을 바꾸거나 항목을 선택하는 것만으로 폼 제출, 페이지 이동, 새 창 열기, 모달 열기, 선택한 항목이 뜻하는 기능(삭제·정렬·저장 등) 실행을 일으키지 않고, 이런 동작은 함께 제공한 실행 버튼을 눌렀을 때만 일으킨다. 값 입력을 마친 뒤 초점을 다음 필드로 옮기는 동작은 입력 전에 그 동작을 텍스트로 알린 경우에만 쓴다(FORM-026). |
| FORM-004 | MUST | 사용자 입력을 받는 모든 컴포넌트에 무엇을 입력하는지 알려주는 보이는 레이블이나 입력 안내를 제공한다. |
| FORM-030 | MAY | 단일 선택 옵션이 7개 이상이고 사용자가 그 옵션 목록(예: 시·도, 연도)에 익숙하면 라디오 버튼 대신 셀렉트나 콤보 상자를 쓴다. |
| FORM-036 | MAY | 셀렉트는 옵션이 7개 이상 20개 이하인 단일 선택에 쓰고, 옵션이 20개를 넘으면 콤보 상자를 쓰거나 셀렉트를 여러 개로 나눈다. |
| FORM-037 | SHOULD | 단일 선택 옵션이 20개를 넘으면 셀렉트 대신 입력으로 옵션을 걸러 주는 콤보 상자를 쓰거나 셀렉트 여러 개로 단계를 나눈다. |
| FORM-029 | MAY | 사용자가 옵션을 서로 비교해야 고를 수 있거나 선택 속도가 중요한 단일 선택(설문 응답 문항 등)에는 셀렉트·콤보 상자 대신 모든 옵션이 펼쳐 보이는 라디오 버튼을 쓴다. |
| FORM-080 | SHOULD | 입력 필드의 오류(오류 메시지와 aria-invalid="true")는 사용자가 필드를 벗어날 때(blur)나 입력하는 동안이 아니라 다음 단계·제출 버튼을 눌렀을 때 표시하고, 다음 단계·제출 버튼은 입력 상태와 관계없이 비활성화하지 않는다. 제출 전에는 aria-invalid를 설정하지 않고 aria-describedby로 연결한 role="status" 영역의 텍스트만 바꾸는 조건 안내(입력 중 비밀번호 조건 충족 여부, 아이디 '중복 확인' 버튼 결과)를 허용한다. |
| A11Y-059 | SHOULD | 버튼으로 여는 목록의 항목이 그 화면에서 실행하는 동작(편집·복사·삭제·내보내기 등)이면 ARIA 메뉴 버튼·메뉴 패턴으로 만들고(여는 버튼에 aria-haspopup="menu"와 aria-expanded, 목록에 role="menu", 항목에 role="menuitem"·menuitemcheckbox·menuitemradio, 위·아래 방향키로 항목 이동, Home·End로 처음·마지막 항목, Esc로 닫고 여는 버튼으로 초점, Tab으로 메뉴를 닫고 다음 요소로 이동), 항목이 다른 페이지로 가는 링크이면 role="menu"를 쓰지 않고 aria-expanded 디스클로저 버튼과 링크 목록으로 만들어 Tab으로 이동하게 한다. |
| A11Y-060 | SHOULD | 글자를 입력해 옵션 목록을 거르는 콤보박스는 APG 콤보박스 패턴의 목록 자동완성으로 만든다. 입력란에 role="combobox", aria-autocomplete="list", aria-expanded(목록 열림 true·닫힘 false), 목록이 열려 있으면 aria-controls=목록 id 를 두고, 목록은 role="listbox", 항목은 role="option" 으로 둔다. 방향키로 옮기는 옵션 초점은 DOM 초점을 입력란에 둔 채 입력란의 aria-activedescendant 로 그 옵션 id 를 가리키고, 그 옵션에 aria-selected="true" 를 둔다. 아래 방향키는 목록을 열거나 다음 옵션으로, 위 방향키는 이전 옵션으로 옮기고, 옵션에 초점이 있을 때 Enter 는 그 옵션 값을 입력란에 넣고 목록을 닫으며, Esc 는 목록을 닫는다. 글자를 입력하면 시각 초점이 입력란으로 돌아오고 목록이 걸러진다. |
| SHAPE-004 | MAY | 그림자는 정의된 단계 토큰만 쓰고 단계를 용도에 고정한다(KRDS: 셀렉트 shadow2, 툴팁 shadow3, 모달 shadow4와 딤드, 긴급 공지 shadow2와 고도 -1 표면). |
| STATE-001 | MUST | 초점을 옮기지 않고 화면에 표시하는 상태 메시지(작업 결과, 대기 상태, 진행 상황, 오류 발생 알림)는 role(status·alert·log·progressbar) 또는 aria-live 속성으로 지정해 보조기술이 초점 이동 없이 사용자에게 전달할 수 있게 한다. |
