# X @ClaudeCode_love — 「Claude Skills 67選」 (2026-11-08)

- 대상: https://x.com/claudecode_love/status/2045082723027751079 (2026-04-17, 조회 4,421,079, 좋아요 3,800). 원일이 11-07에 "이거전수분석해서 우리가 참고할만한게있나 체크해"라고 전달. 접근은 api.fxtwitter.com, Article 원문은 `post.json`.
- 정체: @polydao의 "Claude Skills 67" 글을 일본어로 옮긴 해설 Article. 링크는 anthropics/skills, mattpocock/skills, obra/superpowers, ComposioHQ/awesome-claude-skills, coreyhaines31/marketingskills, AgriciDaniel/claude-seo 등이다. 영상이나 사운드 전용 스킬은 본문에 없다.
- 11-07 분석은 채팅 답변으로만 남아 있었다. 이 문서가 그 기록을 대신한다.

## 판정
| 묶음 | 판정 | 이유 |
|---|---|---|
| PRD→Plan→Issues, Grill Me, design-an-interface | 거절 | 절차를 위한 절차. frontier-simplify 원칙과 충돌 |
| TDD, 디버깅, 코드 리뷰, Superpowers | 거절(중복) | 이미 쓰는 방식 |
| Stripe, SEO, 도메인, 오피스 문서 | 해당 없음 | — |
| Firecrawl, Nano Banana | 거절 | 유료 API |
| git guardrails 훅 | 보류 | 자기 설정 파일을 바꾸는 일이라 원일 요청 범위가 필요하다(CLAUDE.md §5) |
| Skill Creator 방식(반복 지적을 스킬로 묶기) | 일부 도입 | 검수 기준은 이미 `factory/REVIEW_CHECKLIST.md`와 BIBLE에 문서로 모여 있음 |
| marketingskills short-form-video, claude-youtube hook/retention | 도입 | 11-07 hooklib 레인에서 `factory/unslop/HOOKS.md`, `STYLE_VIDEO.md` §M/Y로 반영(`THIRD_PARTY.md` "Hook and caption distillation") |
| Claude-Code-Video-Toolkit 링크 감사: manim-skill lint-subtitles(MIT) 자막 읽기 속도 lint | **이번에 도입** | `factory/lib/captions.py lint(cps_max=...)`, opt-in, `tests/test_absorb2.py` |
| digitalsamba Captions.tsx 페이지 분할 | 이미 있음 | `captions.split`(쉼·문장 기준과 최대 글자 수) |
| 카라오케식 단어 강조 | 거절 | AI 템플릿처럼 보임(원일 규칙) |
