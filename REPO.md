# 저장소 규칙

GitHub `MongLong0214/myeotnyeon`(공개, 기본 브랜치 `dev`)이 SSOT다. 남길 가치가 있는 작업은 모두 GitHub에 있어야 하고, 로컬에만 있는 커밋·파일은 허용하지 않는다. 작업을 끝내면 커밋하고 아래 방식으로 push한 뒤 `commitlore sync`로 노트까지 올린다.

## 브랜치

이 checkout의 원격 이름은 `public`이다. 이 저장소의 로컬 이력은 `dev`와 뿌리가 다르므로 `work/<로컬 브랜치>`로 올린다. PR은 만들 수 없고(공통 이력 없음) `dev`·`main`에 직접 push하지 않는다.

| 원격 브랜치 | 내용 |
|---|---|
| `work/beastclash-e4-r2` | 이 checkout. 철컹철컹·Beast Clash·해부 숏츠 전체 작업 트리 |
| `work/anat-kit-pipeline` | 해부 키트 파이프라인(충치 포함), Astra 브리프 |
| `work/caption-refuse-scope-line` | 공용 자막 렌더러 범위 문구 거부 |
| `work/anat-kit-bar` | 해부 품질 바 리뷰(분리된 worktree) |
| `work/anat-kit-neck` | MPFB2 인물 리그·목 해부 |
| `work/bc-engine` | Beast Clash 엔진·스펙 |
| `work/quiz-layout` | 퀴즈 레이아웃·en004 |
| `work/bodyinside` | Body Inside 제작 소스(원격 `bodyinside`/PR #23과는 별개 이력) |
| `work/research/topicrank` | 주제 순위 연구 |
| `work/wip/operative-unrendered-2026-11-24` | 미렌더 수술 장면 WIP |
| `work/main`, `work/gates-*`, `work/integrate`, `work/merge-gates`, `work/test-triage` | 11-16~11-20 게이트 작업, 위 브랜치들에 포함됨 |

## 공개 이력은 정리본이다

로컬 옛 커밋에는 기사 원문, 기사 인용 QA 덤프, X 캡처, BodyParts3D 라이선스 페이지가 들어 있다. 그래서 로컬 브랜치를 그대로 push하지 않는다. 임시 bare clone(`git clone --bare --no-local`)에서 다음을 돌리고 결과를 `work/*`로 push한다.
```sh
uvx git-filter-repo --force --invert-paths --paths-from-file <work>/docs/publish_exclude.txt \
  --email-callback 'return b"97578200+MongLong0214@users.noreply.github.com" if email.endswith(b"@gmail.com") else email'
```
filter-repo가 메시지 속 커밋 해시도 바꾸므로 결과 SHA가 실행마다 달라질 수 있다. push가 거절되면 원격 tip 위에 새 커밋만 같은 tree로 다시 쌓는다(`git commit-tree <tree> -p <원격 tip>`). 제외할 경로가 생기면 `docs/publish_exclude.txt`와 `.gitignore`에 함께 추가한다(목록을 바꾸면 SHA가 달라지니 새 이름으로 push). force-push는 하지 않는다.

## 넣지 않는 것

미디어(mp4·wav·png 렌더·blend·exr), 1,000,000바이트를 넘는 파일, 비밀값, `.env`, Freesound 페이지, X 북마크, 원시 YouTube Analytics 덤프(`channel/analytics/daily/`), GitHub 지원 요청 초안은 모두 `.gitignore`로 막는다. LFS는 쓰지 않는다(repo check가 이미지 형식을 거부한다).

커밋 전에 `python3 repo_check.py screen`을 실행한다. pre-commit 훅이 staged 내용을 검사한다. 커밋은 `commitlore commit -m "..."`로 한다(트레일러는 `X-Claude-Session`).

## 알려진 노출 (삭제는 원일 승인 필요)
이력 재작성 없이 남겨 둔 것: 원격 옛 커밋 속 원시 Analytics 덤프 26개와 제3자 YouTube 자막(현재 tip에서는 삭제, PR #24), 원격 커밋 13개의 개인 gmail 작성자 정보, PR #23의 미참조 커밋 3개(BodyParts3D HTML).
