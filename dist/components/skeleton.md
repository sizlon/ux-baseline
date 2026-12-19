# 스켈레톤 (`.skeleton`)

ux-baseline 컴포넌트 규격. 자동 생성 파일이다. 표준 마크업·CSS는 lint/ 검사기로 검증했다.

화면(페이지) 첫 로드 동안, 곧 나타날 실제 콘텐츠의 배치(제목·텍스트 줄·이미지 자리)를 본뜬 자리표시자를 먼저 보여 줄 때 쓴다.

## 대신 쓸 것
- 파일 업로드·다운로드·변환처럼 진행률을 계산할 수 있는 처리 → 진행 막대(progress) 또는 확정 스피너(spinner--determinate) (PERF-018)
- 이미 그려진 화면의 일부 영역만 다시 불러오는 처리(검색 결과 갱신, 탭 전환 뒤 목록 등 끝을 모르는 처리) → 스피너(spinner--large) (STATE-020)
- 모바일 앱 실행 화면(스플래시) → 이 체계 범위 밖 — 웹앱 첫 로드도 스켈레톤을 쓴다 (PERF-018)

## 구성

| 부분 | 클래스 | 요소 | 필수 | 설명 |
|---|---|---|---|---|
| 루트(자리표시자 묶음) | `.skeleton` | `div` | 예 | aria-hidden="true" — 자리표시자는 장식이라 보조기술이 무시하게 한다(A11Y-001). 불러올 영역(aria-busy 대상) 안에 실제 콘텐츠 자리에 둔다. |
| 제목 자리 | `.skeleton__heading` | `div` |  | 실제 제목과 같은 글자 크기·행간으로 한 줄 높이를 차지하고 막대는 ::before 로 그린다. 실제 제목이 이미 알려져 있으면(메뉴에서 들어온 화면 이름) 자리표시자 대신 실제 제목을 먼저 그린다. |
| 텍스트 줄 자리 | `.skeleton__line` | `div` | 예 | 본문 한 줄. 요소는 실제 본문과 같은 글자 크기·행간(font-line-height-base)으로 한 줄 높이를 차지하고, 막대는 ::before(높이 1em)로 그린다 — 실제 텍스트로 바뀔 때 높이가 바뀌지 않는다. 문단 끝 줄은 skeleton__line--short. |
| 이미지 자리 | `.skeleton__media` | `div` |  | 이미지·동영상 자리. 실제 이미지와 같은 가로세로 비율(aspect-ratio)을 준다 — 기본 16:9. |
| 원형 자리 | `.skeleton__circle` | `div` |  | 프로필 사진·아이콘 자리. 원형은 radius-max. |
| 불러오는 중 텍스트 | `.skeleton__status` | `p` | 예 | role="status". 무엇을 불러오는지 텍스트로 알린다(STATE-002). 화면에는 숨기고(sr-only) 보조기술에 전한다. 미리 DOM 에 두고 내용만 넣는다(STATE-001). |

## 표준 마크업

```html
<section class="skeleton-demo" aria-labelledby="notice-title" aria-busy="true">
  <h2 id="notice-title">공지사항</h2>
  <p class="skeleton__status sr-only" role="status">공지사항 목록을 불러오는 중입니다.</p>
  <div class="skeleton" aria-hidden="true">
    <div class="skeleton__item">
      <div class="skeleton__media"></div>
      <div class="skeleton__body">
        <div class="skeleton__heading"></div>
        <div class="skeleton__line"></div>
        <div class="skeleton__line"></div>
        <div class="skeleton__line skeleton__line--short"></div>
      </div>
    </div>
    <div class="skeleton__item">
      <div class="skeleton__circle"></div>
      <div class="skeleton__body">
        <div class="skeleton__line"></div>
        <div class="skeleton__line skeleton__line--short"></div>
      </div>
    </div>
  </div>
</section>
```

## 표준 CSS (토큰만 사용)

```css
.skeleton {
  display: flex;
  flex-direction: column;
  gap: var(--space-gap-7);
}
.skeleton__item {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: var(--space-gap-5);
}
.skeleton__body {
  display: flex;
  flex: 1 1 var(--layout-in-page-navigation-width);
  flex-direction: column;
  min-inline-size: 0;
}
.skeleton__heading {
  font-size: var(--font-size-heading-small);
  line-height: var(--font-line-height-base);
}
.skeleton__line {
  font-size: var(--font-size-body-medium);
  line-height: var(--font-line-height-base);
}
.skeleton__heading::before,
.skeleton__line::before {
  content: "";
  display: inline-block;
  inline-size: 100%;
  block-size: 1em;
  border-radius: var(--radius-small1);
  vertical-align: middle;
}
.skeleton__heading::before,
.skeleton__line--short::before {
  inline-size: 50%;
}
.skeleton__media {
  flex: 1 1 var(--layout-in-page-navigation-width);
  aspect-ratio: 16 / 9;
  border-radius: var(--radius-medium3);
}
.skeleton__circle {
  flex: none;
  inline-size: var(--size-height-7);
  block-size: var(--size-height-7);
  border-radius: var(--radius-max);
}
.skeleton__heading::before,
.skeleton__line::before,
.skeleton__media,
.skeleton__circle {
  background-color: var(--color-surface-gray-subtle);
  animation-name: skeleton-pulse;
  animation-duration: var(--motion-duration-max);
  animation-timing-function: var(--motion-easing-standard);
  animation-iteration-count: 8;
  animation-direction: alternate;
}
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}
@media (prefers-reduced-motion: reduce) {
  .skeleton__heading::before,
  .skeleton__line::before,
  .skeleton__media,
  .skeleton__circle {
    animation-name: none;
  }
}
@media (forced-colors: active) {
  .skeleton__heading::before,
  .skeleton__line::before,
  .skeleton__media,
  .skeleton__circle {
    border: var(--border-width-static-regular) solid CanvasText;
  }
}
@keyframes skeleton-pulse {
  to {
    opacity: 0.5;
  }
}
```

## 상태
- **불러오는 중(기본)**: 불러올 영역에 aria-busy="true", 실제 콘텐츠 자리에 skeleton(aria-hidden="true"), 영역 안 status 영역(skeleton__status)에 '○○을 불러오는 중입니다.' 텍스트를 둔다.
- **완료**: skeleton 을 실제 콘텐츠로 바꾸고 aria-busy 를 지운다. status 영역의 텍스트를 지우거나 '공지사항 24건' 같은 결과 요약으로 바꾼다(STATE-001).
- **실패**: skeleton 을 지우고 같은 자리에 오류 메시지와 다시 시도 버튼을 둔다. aria-busy 를 지운다. 자리표시자를 남겨 두어 계속 불러오는 것처럼 보이게 하지 않는다.

## 동작
- 스켈레톤은 화면(페이지) 첫 로드에만 쓴다 — 웹앱(SPA)의 첫 로드와 화면 전환 뒤 새 화면의 첫 로드를 포함한다. 진행률을 계산할 수 있는 처리에는 진행 막대를, 이미 그려진 화면의 일부만 다시 불러올 때는 스피너를 쓴다(PERF-018, CF-016, CF-063).
- 자리표시자는 머리글·바닥글·배경만이 아니라 본문 콘텐츠 블록(제목·텍스트 줄·이미지 자리)을 본뜬다. 실제 콘텐츠와 같은 자리·크기로 두어 콘텐츠가 들어올 때 아래 내용이 밀리지 않게 한다(PERF-018, PERF-011).
- 자리표시자는 장식이라 aria-hidden 으로 보조기술에서 숨기고, 불러오는 중이라는 사실은 status 영역의 텍스트로 전한다(A11Y-001, STATE-002). 영역에는 aria-busy="true" 를 두고 끝나면 지운다(STATE-046).
- 밝기 깜빡임(opacity 1 → 0.5)은 다른 콘텐츠와 함께 보이므로 4초(motion-duration-max 500ms × 8회)가 지나면 멈춘다. 멈춘 뒤에도 자리표시자와 status 텍스트가 남아 불러오는 중임을 전한다(MOTION-001).
- 모션 줄이기 설정(prefers-reduced-motion reduce)에서는 깜빡이지 않는다(MOTION-004).
- 강제 색 모드(Windows 고대비)에서는 배경색이 사라지므로 자리표시자에 CanvasText 테두리를 그려 모양을 남긴다.
- 자리표시자 색(surface-gray-subtle)은 장식이라 대비 기준(COLOR-003)의 대상이 아니다. 실제 정보를 자리표시자 색만으로 전하지 않는다.

## 적용 룰

| ID | 강도 | 룰 |
|---|---|---|
| A11Y-001 | MUST | 텍스트가 아닌 콘텐츠(이미지·아이콘·그래프·차트 등)에는 같은 목적을 전달하는 텍스트 대체를 제공하고, 장식용·서식용 콘텐츠는 보조기술이 무시하도록 처리한다. |
| COLOR-003 | MUST | UI 컴포넌트와 그 상태를 식별하는 데 필요한 시각 정보(경계·아이콘·상태 표시)와 내용 이해에 필요한 그래픽 부분은 인접 색과 3:1 이상 대비를 갖게 한다. |
| MOTION-001 | MUST | 자동으로 시작해 5초를 넘게 다른 콘텐츠와 함께 움직이거나 깜빡이거나 스크롤되는 콘텐츠와, 자동으로 시작해 다른 콘텐츠와 함께 표시되는 자동 갱신 콘텐츠에는 일시정지·정지·숨기기 수단(자동 갱신은 갱신 빈도 조절도 가능)을 제공한다. |
| MOTION-004 | SHOULD | prefers-reduced-motion: reduce일 때 사용자 상호작용(클릭·탭·스크롤·호버·초점)으로 시작되는 모션 애니메이션 가운데 기능·정보 전달에 필수가 아닌 것은 끄거나 요소의 위치·크기·모양이 변하지 않는 효과로 바꾼다. |
| MOTION-010 | MUST | 애니메이션·전환의 지속 시간(duration)과 이징(easing)은 모션 디자인 토큰(CSS 변수)에서만 고르고 CSS·JS에 ms 값이나 cubic-bezier() 값을 직접 쓰지 않는다. |
| PERF-011 | SHOULD | 사용자 상호작용 없이 기존 콘텐츠 위나 사이에 배너·폼·목록 항목을 끼워 넣지 않고, 필요하면 공간을 미리 예약하거나 문서 흐름 밖 오버레이로 띄우거나 '더 보기' 같은 사용자 조작으로 불러온다. |
| PERF-018 | SHOULD | 스켈레톤 화면은 전체 페이지(화면) 로드에만 쓰고 실제 콘텐츠 배치를 본뜬 자리표시자를 포함하며, 다운로드·업로드·파일 변환 같은 처리 작업에는 스켈레톤 대신 진행 막대를 쓴다. |
| SHAPE-001 | MUST | 모서리 반경은 디자인 토큰의 단계 값에서만 고르고, 같은 크기 단계에 속하거나 함께 배치되는 비슷한 크기의 컴포넌트에는 같은 반경 토큰을 쓴다. |
| STATE-001 | MUST | 초점을 옮기지 않고 화면에 표시하는 상태 메시지(작업 결과, 대기 상태, 진행 상황, 오류 발생 알림)는 role(status·alert·log·progressbar) 또는 aria-live 속성으로 지정해 보조기술이 초점 이동 없이 사용자에게 전달할 수 있게 한다. |
| STATE-002 | SHOULD | 요청 후 1초 안에 끝나지 않는 처리에는 처리 중인 영역에 진행 표시(스피너 또는 진행 막대)와 처리 중임을 알리는 텍스트를 표시하고, 1초 안에 끝나는 처리에는 진행 표시를 띄우지 않는다. |
| STATE-020 | SHOULD | 진행률을 계산할 수 있는 처리(파일 업로드·다운로드처럼 끝 지점이 정해진 처리)에는 진행률 값을 보여주는 확정 진행 표시를 쓰고, 완료 시점을 알 수 없는 처리에는 불확정 진행 표시를 쓰며, 진행 표시 요소에 접근 가능한 이름을 준다. |
| STATE-046 | MAY | 영역의 콘텐츠를 불러오거나 여러 번에 나눠 갱신하는 동안 그 영역에 aria-busy="true"를 두고, 갱신이 끝나면 aria-busy="false"로 바꾸거나 속성을 제거한다. |
