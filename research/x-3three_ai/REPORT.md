# X @3three_AI — AI 영상 사운드 소스 6곳 (2026-11-08)

- 대상: https://x.com/3three_ai/status/2114545802211103044 (2026-10-26, 조회 27,377, 좋아요 500). 원일이 10-26에 "이거도참고해"라고 전달. 접근은 api.fxtwitter.com, 원문은 `post.json`.
- 내용(중국어): "AI 영상이 그럴듯해지는 건 결국 소리"라며 사이트 6곳을 소개한다. ① pixabay.com/music(BGM) ② freesound.org(환경음) ③ soundeffect-lab.info(일본어 효과음) ④ mixkit.co 전환 효과음 ⑤ ElevenLabs Sound Effects(문장으로 생성) ⑥ github.com/Leonxlnx/earshot(Claude Code와 함께 코드로 효과음 생성).

## 소스별 판정
| # | 소스 | 라이선스·비용 | 판정 |
|---|---|---|---|
| 1 | Pixabay Music | Pixabay Content License(무료). Content ID에 등록된 곡이 섞여 있어 claim 위험 | 보류. 쓰려면 곡별로 claim 이력을 확인해야 함 |
| 2 | freesound | 파일마다 CC0, CC-BY, CC-BY-NC가 섞여 있음 | CC0만 쓴다. 파일별 라이선스를 기록해야 함 |
| 3 | soundeffect-lab | 자체 약관(상업 이용 가능, 재배포 금지) | 보류. 약관 원문을 확인하지 않음 |
| 4 | Mixkit transitions | Mixkit License(무료, 재배포 금지) | 보류 |
| 5 | ElevenLabs SFX | 유료이고 외부로 전송됨 | 거절. 유료 서비스 금지 |
| 6 | **earshot** | **MIT © 2026 Leon Lin**, CPU 로컬. 커밋 4ac3d2a를 `src/`에 클론 | **도입** |

## earshot 정독 결과
- 코드로 만든 효과음 252종이 들어 있다(whoosh, cut_hit, impact, riser, sub_drop, typing, shutter, glitch 등). `sfx render ID --dur/--apex/--pitch` 명령이 모델이나 네트워크 없이 몇 초 만에 WAV를 만들고 onset·peak·end를 함께 보고한다. 우리 `.venv`에서 그대로 작동한다(numpy·scipy·soundfile만 필요).
- `kit` 명령은 필름의 효과음을 역할별로 관리하고 컷 대비 위치 규칙을 적용한다: 탭은 컷보다 먼저, whoosh 정점은 컷 뒤.
- `timeline`/`sheet`/`critique`/`describe`는 CLAP 같은 모델(transformers, librosa)이 필요한데, 우리 venv에 없다. 설치하지 않았다.
- `llm` 명령(Gemini)은 외부 업로드이므로 쓰지 않는다.

## 도입한 것
| 항목 | 우리 파일 | 상태 |
|---|---|---|
| 효과음을 정점 기준으로 배치(earshot bank 또는 로컬 파일) | `factory/lib/sfx_bank.py` `place()` | opt-in. 정점 오차 earshot −0.5 ms, 파일 0.0 ms (`tests/test_absorb2.py`) |
| whoosh 정점을 컷 2프레임 전에 두는 규칙 | `sfx_bank.whoosh_before_cut` | opt-in |
| earshot은 로컬 클론을 subprocess로 호출한다(코드를 우리 트리에 넣지 않음) | `factory/THIRD_PARTY.md` | 기록함 |

## 남은 것
- earshot `timeline`/`sheet`(파형·스펙트로그램·싱크 표시가 들어간 PNG)는 모델 의존성 때문에 미도입. 대신 ffmpeg로 만드는 `factory/lib/audio_evidence.py`를 쓴다.
- 실제 필름 믹스(`n18_film`, `lf3_heist`의 `finish_audio.py`)에는 연결하지 않았다. 다른 담당자가 작업 중인 파일이라, 다음 믹스 때 `sfx_bank.place`의 결과를 `audio_mix.mix_new(sfx=...)`에 넘기면 된다.
