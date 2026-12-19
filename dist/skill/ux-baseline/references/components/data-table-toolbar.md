# 표 도구 모음(필터·결과 수·일괄 동작) (`.data-table-toolbar`)

ux-baseline 컴포넌트 규격. 자동 생성 파일이다. 표준 마크업·CSS는 lint/ 검사기로 검증했다.

데이터 표(data-table) 위에 두어 조건으로 행을 거르고(적용 버튼으로 제출), 결과 수와 보고 있는 범위를 알리고, 표에서 고른 행에 일괄 동작을 실행한다. 표 아래 페이지네이션(pagination)과 함께 쓴다.

## 대신 쓸 것
- 행이 20개 이하이고 거를 필요가 없음 → 데이터 표(data-table)만 (NAV-007)
- 고른 항목마다 여러 동작·편집 등 복잡한 상호작용이 필요함 → 구조화 목록(structured-list) (LAYOUT-045)
- 적용한 필터 조건을 하나씩 보여 주고 해제하게 함 → 태그(tag) (NAV-052)

## 구성

| 부분 | 클래스 | 요소 | 필수 | 설명 |
|---|---|---|---|---|
| 루트 | `.data-table-toolbar` | `div` | 예 | 필터 form·결과 요약·일괄 동작 form 을 이 순서로 묶는다. 표(data-table)와 페이지네이션은 이 뒤에 형제로 둔다(A11Y-008). |
| 필터 form | `.data-table-toolbar__filter` | `form` | 예 | role="search" 와 aria-label 로 이름을 준다. method="get" 이라 스크립트 없이도 조건이 주소에 남는다. 값을 바꾸는 것만으로 거르지 않고 적용 버튼으로 제출한다(FORM-002). |
| 필터 칸 | `.data-table-toolbar__field` | `div` | 예 | 보이는 레이블과 입력 하나를 묶는다(FORM-004). |
| 필터 레이블 | `.data-table-toolbar__label` | `label` | 예 | for=입력 id. |
| 검색어 입력 | `.data-table-toolbar__input` | `input` |  | type="search". 표의 이름 열 등 어느 열을 찾는지 레이블에 쓴다. |
| 조건 셀렉트 | `.data-table-toolbar__select` | `select` |  | 브라우저 기본 select. 첫 옵션은 '전체'(조건 없음). |
| 버튼 묶음 | `.data-table-toolbar__actions` | `div` | 예 | 적용 버튼과 조건 지우기 링크를 묶는다. |
| 적용·일괄 동작 버튼 | `.data-table-toolbar__button` | `button` | 예 | 적용 버튼은 data-table-toolbar__button--primary. 입력 상태와 관계없이 비활성화하지 않는다(FORM-080). |
| 조건 지우기 링크 | `.data-table-toolbar__reset` | `a` |  | 조건 없는 주소로 가는 링크. 필터 속성이 3개 이상이면 반드시 둔다(NAV-008). |
| 결과 요약 | `.data-table-toolbar__summary` | `p` | 예 | role="status". '전체 24건 중 12건 — 1~10번째' 처럼 전체 수, 걸러진 수, 이 쪽에 보이는 범위를 쓴다(STATE-001). |
| 일괄 동작 form | `.data-table-toolbar__bulk` | `form` |  | 표의 행 체크박스가 form 속성으로 이 form id 를 가리킨다. 필터 form 과 따로 둔다(form 은 겹칠 수 없다). |
| 선택 수 | `.data-table-toolbar__selected` | `p` |  | role="status". 고른 행 수와 '이 쪽에서 고른 항목만 처리합니다'를 쓴다. 아무것도 고르지 않고 동작 버튼을 누르면 고르는 방법을 쓴다(STATE-001, COPY-005). |

## 표준 마크업

```html
<div class="data-table-toolbar">
  <form class="data-table-toolbar__filter" role="search" aria-label="시설 찾기" method="get" action="/facilities">
    <div class="data-table-toolbar__field">
      <label class="data-table-toolbar__label" for="facility-q">시설 이름</label>
      <input class="data-table-toolbar__input" id="facility-q" name="q" type="search" value="회의실">
    </div>
    <div class="data-table-toolbar__field">
      <label class="data-table-toolbar__label" for="facility-kind">종류</label>
      <select class="data-table-toolbar__select" id="facility-kind" name="kind">
        <option value="">전체</option>
        <option value="indoor" selected>실내</option>
        <option value="outdoor">야외</option>
      </select>
    </div>
    <div class="data-table-toolbar__actions">
      <button class="data-table-toolbar__button data-table-toolbar__button--primary" type="submit">적용</button>
      <a class="data-table-toolbar__reset" href="/facilities">조건 지우기</a>
    </div>
  </form>
  <p class="data-table-toolbar__summary" role="status">전체 24건 중 12건 — 1~10번째를 보고 있습니다.</p>
  <form class="data-table-toolbar__bulk" id="facility-bulk" method="post" action="/facilities/export">
    <p class="data-table-toolbar__selected" role="status">1개 선택됨 — 이 쪽에서 고른 항목만 처리합니다.</p>
    <button class="data-table-toolbar__button" type="submit">고른 시설 내려받기(CSV)</button>
  </form>
</div>
```

## 표준 CSS (토큰만 사용)

```css
.data-table-toolbar {
  display: flex;
  flex-direction: column;
  gap: var(--space-gap-5);
  margin-block-end: var(--space-gap-5);
}
.data-table-toolbar__filter {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--space-gap-5);
}
.data-table-toolbar__field {
  display: flex;
  flex-direction: column;
  gap: var(--space-gap-3);
}
.data-table-toolbar__label {
  color: var(--color-text-basic);
  font-size: var(--font-size-label-medium);
  font-weight: var(--font-weight-bold);
}
.data-table-toolbar__input,
.data-table-toolbar__select {
  min-block-size: var(--size-height-6);
  padding-inline: var(--space-padding-6);
  border: var(--border-width-variable-regular) solid var(--color-input-border);
  border-radius: var(--radius-medium1);
  background-color: var(--color-input-surface);
  color: var(--color-text-basic);
  font-size: var(--font-size-body-medium);
}
.data-table-toolbar__input:focus-visible,
.data-table-toolbar__select:focus-visible {
  outline: var(--space-scale-2) solid var(--color-input-border-active);
  outline-offset: var(--space-scale-1);
}
.data-table-toolbar__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-gap-5);
}
.data-table-toolbar__button {
  min-block-size: var(--size-height-6);
  padding-inline: var(--space-padding-7);
  border: var(--border-width-variable-regular) solid var(--color-button-secondary-border);
  border-radius: var(--radius-medium1);
  background-color: var(--color-button-secondary-fill);
  color: var(--color-text-primary);
  font-size: var(--font-size-label-large);
  cursor: pointer;
}
.data-table-toolbar__button:hover {
  background-color: var(--color-button-secondary-fill-hover);
}
.data-table-toolbar__button:focus-visible,
.data-table-toolbar__reset:focus-visible {
  outline: var(--space-scale-2) solid var(--color-border-primary);
  outline-offset: var(--space-scale-1);
}
.data-table-toolbar__button--primary {
  border-color: var(--color-button-primary-fill);
  background-color: var(--color-button-primary-fill);
  color: var(--color-text-on-primary);
}
.data-table-toolbar__button--primary:hover {
  background-color: var(--color-button-primary-fill-hover);
}
.data-table-toolbar__reset {
  display: inline-flex;
  align-items: center;
  min-block-size: var(--layout-target-min);
  color: var(--color-link-default);
  font-size: var(--font-size-label-medium);
}
.data-table-toolbar__summary,
.data-table-toolbar__selected {
  margin: 0;
  color: var(--color-text-basic);
  font-size: var(--font-size-body-small);
}
.data-table-toolbar__summary:empty,
.data-table-toolbar__selected:empty {
  display: none;
}
.data-table-toolbar__bulk {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-gap-5);
  padding-block-start: var(--space-padding-5);
  border-block-start: var(--border-width-static-regular) solid var(--color-divider-gray-light);
}
```

## 상태
- **기본(조건 없음)**: 입력은 비고 셀렉트는 '전체'. 결과 요약은 '전체 24건 — 1~10번째를 보고 있습니다.'
- **조건 적용**: 적용을 누르면 표·결과 요약·페이지네이션을 걸러진 결과의 1쪽으로 바꾸고 결과 요약 텍스트를 바꾼다. 초점은 적용 버튼에 남는다(NAV-009). 고른 행은 지운다.
- **결과 없음**: 표와 페이지네이션을 숨기고 결과 요약에 비어 있는 이유와 다음 행동을 쓴다. 예 '시설 이름에 "회의실"이 들어가고 종류가 야외인 시설이 없습니다. 검색어를 줄이거나 종류를 전체로 바꿔 보세요.' 조건 지우기 링크는 보인다.
- **행 선택**: 표의 체크박스를 바꿀 때마다 선택 수 텍스트를 'N개 선택됨 — 이 쪽에서 고른 항목만 처리합니다.'로 바꾼다. 0개이면 텍스트를 비운다.
- **고른 것 없이 일괄 동작**: 제출을 막고 선택 수 영역에 '먼저 내려받을 시설을 고르세요. 표 첫 열의 체크박스로 고를 수 있습니다.'를 쓴다. 초점은 버튼에 남는다. 버튼은 비활성화하지 않는다.

## 키보드

| 키 | 동작 |
|---|---|
| Tab | 검색어 → 종류 → 적용 → 조건 지우기 → 일괄 동작 버튼 → 표(전체 선택·행 체크박스) → 페이지네이션 순으로 초점이 간다(A11Y-015). |
| Enter (검색어 입력) | 필터 form 을 제출한다 — 적용 버튼과 같다. |

## 동작
- 필터 입력·셀렉트 값을 바꾸는 것만으로 표를 거르지 않는다. 적용 버튼(또는 검색어 칸의 Enter)으로 제출했을 때만 거른다(FORM-002).
- 적용하면 페이지를 다시 불러오지 않고 표·결과 요약·페이지네이션을 바꾸며 초점은 적용 버튼에 둔다(NAV-009). 결과 요약은 role="status" 라 바뀐 텍스트가 초점 이동 없이 전달된다(STATE-001). 스크립트가 없으면 method="get" 제출로 같은 결과 화면을 서버가 그린다.
- 결과 요약에는 전체 수, 조건에 맞는 수, 이 쪽에 보이는 범위를 함께 쓴다. 조건이 없으면 걸러진 수를 빼고 쓴다.
- 결과가 0건이면 빈 표를 두지 않고 표·페이지네이션을 숨긴 뒤, 결과 요약에 검색·필터 결과가 없다는 것과 조건을 바꾸는 방법을 쓴다(STATE-041).
- 필터 속성이 3개 이상이면 적용한 조건을 한 번에 지우는 '조건 지우기'를 둔다(NAV-008). 적용한 조건을 하나씩 해제하게 하려면 태그를 쓴다(NAV-052).
- 페이지네이션(pagination)은 표 바로 아래에 하나만 둔다(LAYOUT-019). 쪽 링크는 적용한 조건·정렬을 주소에 그대로 담는다(예 ?q=회의실&kind=indoor&page=2). 한 쪽의 행 수는 10 이상으로 고정하고 화면 크기에 따라 바꾸지 않는다(NAV-007, RESP-011).
- 쪽을 옮기거나 조건·정렬을 다시 적용하면 표에서 고른 행을 지운다. 일괄 동작은 이 쪽에서 고른 행에만 적용하고, 그 사실을 선택 수 영역에 쓴다.
- 일괄 동작 버튼은 고른 행이 없어도 비활성화하지 않는다. 고른 행 없이 누르면 실행하지 않고 고르는 방법을 알린다(FORM-080, COPY-005).
- 삭제처럼 서비스 안에서 되돌릴 수 없는 일괄 동작은 실행 전에 확인 대화상자(modal)를 띄우고, 본문에 고른 항목 수와 결과를 쓴다(STATE-003).
- DOM 순서는 필터 form → 결과 요약 → 일괄 동작 form → 표 → 페이지네이션이며 화면 순서와 같다(A11Y-008).

## 적용 룰

| ID | 강도 | 룰 |
|---|---|---|
| A11Y-008 | MUST | 읽는 순서가 의미에 영향을 주는 콘텐츠는 DOM 순서를 시각적 읽기 순서와 같게 한다. |
| A11Y-015 | MUST | 순차 탐색 순서가 의미나 조작에 영향을 주는 페이지에서는 초점이 의미와 조작을 보존하는 순서로 이동하게 한다. |
| A11Y-016 | MUST | 키보드로 조작할 수 있는 모든 UI에서 키보드 초점 표시가 보이게 한다. |
| COPY-005 | SHOULD | 오류 메시지는 오류가 난 항목 이름, 무엇이 잘못됐는지, 고치는 방법(또는 사용자가 할 수 있는 다음 행동)을 담아 높임 종결어미로 쓰고, 사용자를 탓하는 표현과 '오류가 발생했습니다'·'유효하지 않은 값입니다' 같은 일반 문구만으로 된 메시지를 쓰지 않는다. |
| FORM-002 | MUST | 입력 필드·셀렉트·라디오 버튼·체크박스·파일 선택의 값을 바꾸거나 항목을 선택하는 것만으로 폼 제출, 페이지 이동, 새 창 열기, 모달 열기, 선택한 항목이 뜻하는 기능(삭제·정렬·저장 등) 실행을 일으키지 않고, 이런 동작은 함께 제공한 실행 버튼을 눌렀을 때만 일으킨다. 값 입력을 마친 뒤 초점을 다음 필드로 옮기는 동작은 입력 전에 그 동작을 텍스트로 알린 경우에만 쓴다(FORM-026). |
| FORM-004 | MUST | 사용자 입력을 받는 모든 컴포넌트에 무엇을 입력하는지 알려주는 보이는 레이블이나 입력 안내를 제공한다. |
| FORM-080 | SHOULD | 입력 필드의 오류(오류 메시지와 aria-invalid="true")는 사용자가 필드를 벗어날 때(blur)나 입력하는 동안이 아니라 다음 단계·제출 버튼을 눌렀을 때 표시하고, 다음 단계·제출 버튼은 입력 상태와 관계없이 비활성화하지 않는다. 제출 전에는 aria-invalid를 설정하지 않고 aria-describedby로 연결한 role="status" 영역의 텍스트만 바꾸는 조건 안내(입력 중 비밀번호 조건 충족 여부, 아이디 '중복 확인' 버튼 결과)를 허용한다. |
| LAYOUT-019 | SHOULD | 페이지네이션은 목록 아래에 가운데 정렬로 두고, 한 화면에 하나만 쓴다. |
| LAYOUT-045 | SHOULD | 표의 행·셀 자체를 클릭·선택하는 대화형 요소로 만들지 않고(열 헤더 정렬 컨트롤 제외), 데이터에 복잡한 상호작용이 필요하면 표 대신 구조화 목록을 쓴다. |
| NAV-007 | SHOULD | 전체 항목이 20개를 넘거나 한 화면에 모두 표시했을 때 목록 높이가 뷰포트 높이의 2배를 넘는 목록은 페이지 단위로 나누고, 페이지네이션을 쓰면 한 페이지에 기본 10개 이상 항목을 표시한다. |
| NAV-008 | SHOULD | 3개 이상 속성에 대한 필터 컨트롤을 제공하면 적용한 필터 옵션을 한 번에 해제하는 컨트롤을 제공한다. |
| NAV-009 | SHOULD | 필터·정렬·조회를 실행한 뒤 키보드 초점을, 결과를 즉시 반영하는 방식이면 값을 바꾼 옵션에, 일괄 반영하는 방식이면 적용(제출) 버튼에 유지하고 문서 처음이나 다른 요소로 옮기지 않는다. |
| NAV-052 | MAY | 사용자가 설정한 필터링·정렬 옵션을 표시하고 해제하게 할 때는 태그를 쓰고, 상호작용 없이 데이터의 분류·속성만 강조할 때는 배지를 쓴다. |
| RESP-011 | SHOULD | 화면 크기가 바뀌어도 페이지네이션의 전체 화면(페이지) 수와 화면당 항목 수를 바꾸지 않는다. |
| STATE-001 | MUST | 초점을 옮기지 않고 화면에 표시하는 상태 메시지(작업 결과, 대기 상태, 진행 상황, 오류 발생 알림)는 role(status·alert·log·progressbar) 또는 aria-live 속성으로 지정해 보조기술이 초점 이동 없이 사용자에게 전달할 수 있게 한다. |
| STATE-003 | SHOULD | 확인(재확인) 대화상자는 실행 후 서비스 안에서 되돌릴 수 없거나 사용자가 결과·부작용을 알아야 하는 동작에만 쓰고, 대화상자 본문에 실행될 내용과 그 결과를 쓰며, 실행 버튼과 취소 버튼을 함께 둔다. |
| STATE-041 | SHOULD | 목록·표·대시보드 영역에 보여줄 데이터가 없으면 아무것도 없는 빈 영역으로 두지 않고, '데이터 없음(처음 사용)', '사용자 행동의 결과(검색·필터 결과 없음)', '데이터를 가져올 수 없음(권한·시스템 문제·설정 필요)' 중 어느 경우인지 구분해 경우마다 비어 있는 이유와 사용자가 할 수 있는 다음 행동을 텍스트로 표시한다. |
