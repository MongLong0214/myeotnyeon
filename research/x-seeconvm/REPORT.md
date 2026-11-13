# X @seeconvm 2106096193235259564 분석 요약 (2026-11-08)
(하위 에이전트 쓰기가 막혀 CTO가 요약 저장. 접근: api.fxtwitter.com, x.com 직접 접속·우회 없음. 레포 clone: src/)

## 글
X Article 「Opus 5.5 Motion Design: What the Viral 'One-Prompt' Videos Are Hiding」. "원프롬프트" 바이럴 영상은 실제로 9.5k–19k자 브리프, seek(t) 순수 함수 렌더, 자기 비평 루프, 승인 단계로 만들어짐.
링크: JohnHeibel/ClaudeAnimationBase (MIT — ANIMATION_GUIDE.md, core.js spring/onTwos/boilSeed, clawd.js emotions() 589–618, render.mjs --strip/--crop-at), JohnHeibel/PDoomVideo (LICENSE 없음 — 아이디어만).

## 도입 후보 (노력)
1. reads 타이밍 시트: 샷마다 시청자가 이해할 것을 순서대로, 겹치지 않게, 원인 다음 반응, 의미에 홀드 — S
2. emotions() 연기 전환(예비 찡그림 → 표정 교체 → 테이크 → 오버슛 → 이모트), MIT 포팅 — M
3. 팔 끝 소품 훅, 양팔 같은 각도 금지, 접촉부 crop-at 검수 — M
4. strip / crop-at / 360px 폰 테스트 — S
5. 최악 3개 비평 루프(렌더 결과만 판정, 회차 상한 필요) — S
6. 쌓는 스프링 카메라, 객체별 모션 규칙 — S
7. 모든 이음매에 전환(매치컷, 액션 중 컷, 휩팬, 아이리스) — S–M
8. boil 선 떨림 + on twos — M (시험 컷 후 결정)
9. 레퍼런스 → style_guide 절차 — S
10. HOOK–PROBLEM–REVEAL–PROOF–CLOSE 구조 — S
11. 반복 모티프, 같은 무대로 돌아올 때마다 사건 확대, 오프닝·엔딩 운율 — S
12. 씬 파일 하나에 작업자 하나 — S
13. librosa BGM 비트 추출 — S

## 불가
Seedance(유료·워터마크 세탁 위험), Clawd 디자인(Anthropic 상표), PDoom 코드·곡(무라이선스·제3자 곡), p5.brush 엔진 교체(L), "No text" 그대로(자막 필수), 12시간 무인 xhigh 실행(토큰).
