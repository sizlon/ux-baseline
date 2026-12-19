# Pretendard (일반) — 출처·라이선스·포함 범위

| 항목 | 값 |
|---|---|
| 글꼴 | Pretendard 1.3.9 (일반판, Pretendard GOV 아님) |
| 저작권 | Copyright (c) 2021, Kil Hyung-jin, with Reserved Font Name Pretendard |
| 라이선스 | SIL Open Font License 1.1 — `LICENSE.txt`(배포본 원문 그대로) |
| 공식 저장소 | https://github.com/orioncactus/pretendard (릴리스 v1.3.9, 2023-11-05) |
| 받은 곳 | 공식 npm 패키지 `pretendard@1.3.9` (저장소 orioncactus/pretendard, 관리자 orioncactus) |
| npm integrity | `sha512-PaQAADyLY5v4kYFwkpSJHbSSYIkiriY/1xXw75TKoZ9UQQqeU+tvP05yTdZAWibiIYoo8ZKtRv8PM7w0IaywSw==` |
| 받은 날 | 2026-12-19 |
| 포함한 파일 | `dist/web/static/woff2-dynamic-subset/Pretendard-Regular.subset.0~91.woff2`, `Pretendard-Bold.subset.0~91.woff2` (184개, 수정 없음), `dist/LICENSE.txt` |
| 체크섬 | `SHA256SUMS` |

## 포함 범위
- **굵기**: 400(Regular)·700(Bold). 지금 토큰이 쓰는 굵기(`--font-weight-regular`·`--font-weight-bold`)만 넣었다.
  - 500·600은 굵기 정리(토큰 추가) 때 같은 배포본에서 더한다.
- **형식**: WOFF2만 넣었다(PERF-003). 배포본 CSS의 WOFF 대체 경로는 `tokens/fonts.css`에서 뺐다.
- **나눈 방식**: 배포본의 dynamic subset 그대로다. unicode-range 92개로, 한글 음절 U+AC00–D7A3 전체를 덮는다(PERF-002).
- `tokens/fonts.css`(이 폴더의 상위 `tokens/`)의 `@font-face` 184개는 배포본 `dist/web/static/pretendard-dynamic-subset.css`에서 굵기 400·700 규칙만 골랐다.
  - unicode-range·font-display(swap)는 원문 그대로다.
  - 바꾼 것은 src 경로(woff2 한 개)와 따옴표뿐이다.

## 라이선스 조건 요약 (OFL 1.1)
- 소프트웨어와 함께 번들·재배포할 수 있다.
- 사본마다 저작권 고지와 라이선스를 포함해야 한다(`LICENSE.txt`, `tokens/fonts.css` 머리말).
- 글꼴만 따로 팔 수 없다.
- 수정판에는 예약 글꼴 이름 "Pretendard"를 쓸 수 없다. 이 저장소는 파일을 수정하지 않았다.
- 글꼴은 이 저장소의 MIT·CC BY 4.0이 아니라 OFL 1.1로만 배포된다.
