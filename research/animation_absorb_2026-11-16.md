# 2D 카툰 Shorts 애니메이션 품질 흡수 조사 (2026-11-16)

범위: 라이브러리·런타임, 에이전트 스킬, 기법 문헌, 무료 에셋. 후보 46개를 검토해 14개를 골랐다. 읽기 전용 조사이며 코드는 바꾸지 않았다.
라이선스와 활동 시점은 `gh api repos/...`와 `npm view` 출력(2026-11-16)으로 확인했다. 렌더 테스트는 하지 않았다.

## 엔진 현황 (짧게 확인한 것)

- Beast Clash: `episodes/beastclash/Film.tsx`(장면·카메라·충돌), `Rig.tsx`(동물 리그), `Beasts.tsx`(포즈 `POSES`/`pose()`), 타이밍은 `choreo.json`.
  - 충격: `imp` 4프레임 + `World sh` 흔들림 진폭. **히트스톱(시간 정지)은 없다.**
  - 보행: `Rig.tsx:62` `ph=t*.85`, `bob=-16*s*|sin(ph)|`. 다리마다 위상이 따로 없는 사인 보행이다. 동물별 `QC.step/lift/gait` 값은 있다(`Rig.tsx:228-251`).
  - 이징: `Film.tsx:23` `ease` 하나(cubic in-out)를 모든 `kf`가 같이 쓴다. 예비동작이나 오버슈트가 들어간 커브가 없다.
- 재연(사람): `episodes/quiz/batch_1107/b_format/look/v2/`. `Actor2.tsx`(리그, 20프레임 이력 위 `followN` 2차 스프링), `Acts.tsx`·`moves/*.tsx`(동작 라이브러리 약 30개), `Kit3.tsx`(`ITEMS` 소품, `ActionFn`), `Shots2.tsx`(IMPACT 직전 프레임에 `Smear`).
  - 공용 룩: `look/BLook.tsx`. `:104 shakeAt`는 `exp(-d/4.5)·sin(d·2.3)`라 규칙적인 사인 흔들림이다. `:119 SpeedLines`, `:130 Smear`, `:148 Dust`.
  - 공용 연기: `look/BActing.tsx:20 followN(xs,hz,zeta)`. 프레임 순수 2차 추종기이고 **응답 계수 r이 없다**.
- Remotion `4.0.538`(`production/compositor/package.json`). `@remotion/*`를 추가할 때는 **같은 4.0.538로 고정**해야 한다.
- 결정성 원칙은 이미 지켜지고 있다. `followN`은 고정 길이 창을 매 프레임 다시 적분하고, `rnd(i)`는 해시다. 아래 제안도 전부 이 방식(닫힌 식이거나 고정 창 재시뮬레이션)을 따른다.

## 숏리스트 (품질 이득 / 노력 순)

| # | 항목 | URL | 라이선스 | 고치는 약점 | 통합 지점 | 노력 |
|---|---|---|---|---|---|---|
| 1 | 히트스톱 + 충격 프레임 시간 재매핑 (기법·자체 코드) | https://www.ssbwiki.com/Hitlag | 기법 | 약한 타격감 | `Film.tsx` `shotState`에 들어가는 `T`를 `hitWarp(T)`로 감싸고 `choreo.json`에 `stop` 키 추가. 재연은 `Shots2.tsx` IMPACT, `Kit3.Blk.impact` | S |
| 2 | 트라우마 기반 카메라 흔들림 + `@remotion/noise` | https://www.remotion.dev/docs/noise (GDC 2016 Eiserloh "Juicing Your Cameras With Math") | MIT | 약한 타격감, 정적인 화면 | `BLook.tsx:104 shakeAt` 교체(같은 시그니처), `Film.tsx World` `sh` 경로 | S |
| 3 | 예비동작·오버슈트 커브 + 2차 동역학 r 계수 (t3ssel8r) | https://gist.github.com/Andicraft/ab605dda924a0321e755abf8f573ebd7 | 기법(gist) | 뻣뻣한 포즈 | `BActing.followN`에 `r` 인자 추가(기본 0이면 현행과 같음). `Film.tsx kf`에 커브 이름 인자. `Beasts.pose()` 전환 | S |
| 4 | 소품 가독성 규칙 + 측정 | (기법) | 기법 | 소품이 안 읽힘 | `Kit3.ITEMS`, `Acts.tsx` 소품(`RICE`,`FAN`)에 `propStroke`·프레임 내 크기 하한. `factory/lib/frame_qa.py`에 소품 bbox 면적 측정 | S |
| 5 | `@remotion/motion-blur` (`<Trail>`, `<CameraMotionBlur>`) | https://www.remotion.dev/docs/motion-blur | MIT | 정적 / 빠른 동작이 순간이동처럼 보임 | `Film.tsx Clash`의 `one(st.front)`를 charge·strike 구간에서만 감싼다. 재연은 `Shots2` 휘두르기·`snapZoom` | S–M (렌더 시간 측정 필요) |
| 6 | 볼륨 보존 속도 기반 스쿼시·스트레치 | (기법) | 기법 | 뻣뻣함, 약한 타격 | `Rig.tsx` `sq`(345행 주석의 squash/stretch) 계산부, `Actor2.tsx:161 r.squash` | S |
| 7 | 스미어 7종 카탈로그 | https://github.com/airb0/smear-catalog | MIT | 빠른 동작의 질감 | `BLook.Smear` 확장(elongate·multiples·jagged), `Rig.tsx` `ghost` | S–M |
| 8 | 4족 보행 위상·듀티 팩터 생성기 (기법) | https://docs.rs/crate/sharira/1.1.0/source/src/gait.rs | 기법 | Beast 동작 라이브러리 한정, 뻣뻣한 보행 | `Rig.tsx:62/143`의 사인 보행을 다리별 위상으로 교체하고 기존 `ik()` 재사용. `QC`에 `duty`·`offsets` 추가 | M |
| 9 | Kenney Particle Pack + Smoke Particles | https://kenney.nl/assets/particle-pack , https://kenney.nl/assets/smoke-particles | CC0 | 먼지·연기·섬광의 질 | `public/fx/kenney/`에 두고, 닫힌 식 탄도 입자 `<Img>`로 `Film.tsx Dust/Debris`, `BLook.Dust` 보강 | S–M |
| 10 | 선 떨림(line boil) 투즈 + 종이 그레인 | https://ambientcg.com (Paper 계열) | CC0 (텍스처), 필터는 SVG 표준 | 디지털 벡터 특유의 밋밋함 | `BLook.tsx:74 BlurSvg`에 `feTurbulence seed=floor(f/2)` + `feDisplacementMap`, `World`/`Stage` 위에 multiply 오버레이 | S |
| 11 | `perfect-freehand` (테이퍼 스트로크) | https://github.com/steveruizok/perfect-freehand | MIT (2026-04 활동) | 속도선·스미어·임팩트 선이 균일 두께라 싸 보임 | `BLook.SpeedLines`, `Smear`, `Film.tsx Ring`/집중선의 path 생성부 | S |
| 12 | `@remotion/paths` `interpolatePath` / `evolvePath` | https://www.remotion.dev/docs/paths | MIT | 입모양·소품·이펙트 형태 전환의 팝 | `Lip.ts` 입 모양 전환, 임팩트 별/스파크 생성, 동물 턱(`jaw`) | S |
| 13 | remotion-dev/skills (공식) | https://github.com/remotion-dev/skills | 저장소에 라이선스 파일 없음 (설치만 하고 복제·재배포 안 함) | 에이전트의 API 오용 (motion-blur, lottie, effects, light-leaks 문서) | `npx skills add remotion-dev/skills`, 프로젝트 로컬 | S |
| 14 | `@remotion/lottie` + 선별한 Lottie FX | https://www.remotion.dev/docs/lottie , https://lottiefiles.com | `@remotion/lottie`는 Remotion License(이미 쓰는 코어와 같음). LottieFiles 무료 에셋은 Lottie Simple License(상업 가능, 출처 표기 불요). **에셋마다 확인 필요** | 이펙트 다양성 | `Film.tsx` 충돌 FX 슬롯(`st.fx`), `Kit3.Blk.over` | M (스톡 느낌 위험이 있어 선별 필수) |

## 바로 쓸 수 있는 공식·파라미터

### 1. 히트스톱 (30fps 기준)
Smash Ultimate 히트랙은 60fps에서 `floor(0.65·dmg + 6)`, 상한 30이다. 30fps로 내리면 프레임 수가 절반이다.
```ts
// power 0..1 (light .3, heavy .6, finisher 1)
const stopFrames=(p:number)=>Math.round(3+5*p);            // 3..8 frames
// 시간 재매핑: 맞는 프레임 h에서 stop 프레임 동안 공격자·피격자 시간을 정지, 그 뒤 재개
const hitWarp=(T:number,h:number,stop:number)=>T<h?T:T<h+stop?h:T-stop;
// 정지 중 피격자만 진동: 매 프레임 좌우 교대, 감쇠
const stopJitter=(T:number,h:number,stop:number,amp=10)=>T>=h&&T<h+stop?amp*(1-(T-h)/stop)*((T-h)%2?1:-1):0;
```
- 정지 첫 1–2프레임은 흰 실루엣 플래시(현행 4프레임 `imp` 앞부분). 넉백은 재개 뒤 `easeOutExpo`로 6–10프레임.
- 샷 길이는 `dur + stop`으로 늘리거나 앞 예비동작에서 같은 만큼 덜어 낸다. 오디오 큐(`sfx_bank.place`)는 `h`에 둔다.
- 섬광 제한(초당 플래시 3쌍 미만, `Film.tsx:4-5`)은 그대로 지킨다.

### 2. 트라우마 흔들림 (Eiserloh)
```ts
import {noise2D} from '@remotion/noise';
// hits: [frame, trauma add]  light .35 / heavy .6 / finisher .9
const trauma=(f:number,hits:[number,number][])=>Math.min(1,hits.reduce((s,[at,a])=>f<at?s:s+Math.max(0,a-(f-at)*0.045),0)); // 감쇠 ≈1.35/s
export const shakeAt=(f:number,hits:[number,number][])=>{const k=trauma(f,hits)**2,fr=0.45; // 제곱이 핵심
 return {x:42*k*noise2D('x',f*fr,0),y:42*k*noise2D('y',f*fr,0),r:3.2*k*noise2D('r',f*fr,0)};};      // px, deg (1080 폭)
```
- 첫 2프레임은 타격 방향 벡터로 `+0.6·42·k` 편향(방향성 있는 펀치).
- 히트스톱 중에는 카메라 흔들림을 멈추고 피격자만 진동시킨다. 재개 프레임에 흔들림을 시작하면 타격이 두 번 들어간 것처럼 읽힌다.

### 3. 예비동작·오버슈트
- 커브(c1=1.70158): `easeInBack(u)=(c1+1)u³−c1u²`(예비동작), `easeOutBack(u)=1+(c1+1)(u−1)³+c1(u−1)²`(오버슈트). 세게 줄 때는 c1=2.5.
- 타이밍(30fps): 예비동작 4–8프레임, 동작 2–4프레임, 팔로스루·안착 8–14프레임. 비율은 대략 3 : 1 : 4다. 공격 동작은 동작 구간을 짧게, 예비동작을 길게 둔다.
- 2차 동역학(f, ζ, r): `k1=ζ/(πf)`, `k2=1/(2πf)²`, `k3=rζ/(2πf)`, `y'' = (x + k3·x' − y − k1·y')/k2`.
  r<0(−0.5 안팎)이면 반대로 먼저 움직여 자동 예비동작이 되고, r>1(1.5–2)이면 즉시 튀어나가 오버슈트한다. 현행 `followN`은 r=0인 경우다. 같은 고정 창 재적분을 유지하면서 `x'`(입력의 프레임 차분)만 더하면 된다.
- 권장 프리셋: 머리 `f2.5 ζ.45 r-.3`, 손 `f5 ζ.5 r1.4`, 꼬리·귀 `f3 ζ.3 r0`, 몸통 `f3.5 ζ.7 r0`.

### 6. 스쿼시·스트레치
```ts
const sqAlong=(vx:number,vy:number,vmax=60,k=.35)=>{const s=1+k*Math.min(1,Math.hypot(vx,vy)/vmax); // 속도 방향으로 늘림
 return {rot:Math.atan2(vy,vx)*180/Math.PI,sx:s,sy:1/s};};   // 2D 넓이 보존 sx·sy=1. 덜 과하게 하려면 sy=1/√s
// 착지·피격 squash: sy=1-a, sx=1/(1-a), a=.25 heavy, 3프레임 유지 후 easeOutBack로 복귀
```
- 뼈대 transform에 `rotate(rot) scale(sx sy) rotate(-rot)`를 루트 그룹에만 건다. 얼굴 요소는 역스케일로 보호한다.

### 8. 4족 보행
| 보법 | duty β | 위상 오프셋 (LH, LF, RH, RF) | 주기(30fps) |
|---|---|---|---|
| walk | 0.65–0.75 | 0, 0.25, 0.5, 0.75 | 30–40f |
| trot | 0.40–0.50 | 0, 0.5, 0.5, 0 (대각 동기) | 18–24f |
| rotary gallop | 0.25–0.30 | 0.13, 0.37, 0.63, 0.87 (출처마다 다리 순서가 달라 검증 필요) | 10–14f |
```ts
const leg=(t:number,T:number,off:number,beta:number,step:number,lift:number)=>{const ph=((t/T+off)%1+1)%1;
 if(ph<beta){const u=ph/beta;return {x:step*(.5-u),y:0};}            // 지면 고정: 몸이 나아가는 만큼 발이 뒤로
 const u=(ph-beta)/(1-beta),e=u*u*(3-2*u);return {x:step*(e-.5),y:-lift*Math.sin(Math.PI*u)};}; // 스윙 호
// 몸 상하: 보폭 주파수의 2배, 머리는 반대 위상으로 30% 상쇄. 발 위치는 기존 ik(a,b,l1,l2,bend)로 무릎 해결
```
- 코끼리·하마는 walk만, 재규어·북극곰은 gallop 전환(charge 구간), 코뿔소는 trot→gallop. `QC.gait` 값을 β로 쓸 수 있다.
- 꼬리·뱀(아나콘다·코브라)은 FABRIK 대신 위의 2차 동역학 체인(마디마다 1–2프레임 지연)이 더 싸고 결정적이다.

### 10. 선 떨림
`<filter><feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves="2" seed={Math.floor(f/2)}/><feDisplacementMap in="SourceGraphic" scale="3.5"/></filter>`
- 캐릭터 레이어에만 건다. 자막·숫자에는 걸지 않는다. 충격 프레임에서는 scale을 8로 올린다. 렌더 비용을 측정해야 한다.

### 4. 소품 가독성
- 소품 외곽선 = 캐릭터 선의 1.3배(`S.strokeWidth` 9 → 12). 배경과 명도 차 ≥ 30%(L*). 등장 시 6프레임 `easeOutBack` 스케일 팝, 화면 폭의 8% 이상, 12프레임 이상 유지. 카메라 쪽으로 15–25° 기울인다.
- 손에 든 소품은 `followN props`(이미 있음)에 r=1.2를 준다. 소품이 손보다 1–2프레임 늦게 따라와야 무게가 읽힌다.

## 먼저 할 5개

1. **히트스톱 + 시간 재매핑** (S): `Film.tsx shotState`에 `hitWarp`, `choreo.json`에 `stop`, `Shots2` IMPACT 재연에도 적용. 타격감 불만을 직접 겨냥하고 코드는 20줄 안팎이다.
2. **트라우마 흔들림** (S): `BLook.shakeAt`를 같은 시그니처로 교체하면 재연 전체에 한 번에 들어간다. `Film.tsx World`의 `sh`도 hits 목록으로 바꾼다. `@remotion/noise@4.0.538` 고정.
3. **예비동작·오버슈트 커브 + `followN` r 계수** (S): 뻣뻣한 포즈 불만 대응. 기본값 r=0이면 기존 영상 출력이 바뀌지 않는다.
4. **스쿼시·스트레치 + 스미어 확장** (S–M): 위 셋과 같은 타격 구간에서 겹쳐 효과가 커진다. `smear-catalog`의 elongate·multiples부터.
5. **4족 보행 생성기** (M): Beast Clash charge·retreat·verdict 보행을 다리별 위상으로 바꾼다. 동물 동작 라이브러리 한계를 푸는 가장 큰 레버다.

그다음: 소품 규칙(#4, 원일 지적 항목), `@remotion/motion-blur`(렌더 시간 측정 후), Kenney FX, 선 떨림.

## 기각 목록

| 후보 | 이유 |
|---|---|
| Spine runtimes (EsotericSoftware) | Spine Runtimes License: 유료 Spine 에디터 라이선스가 필요해 상업 무료 조건을 못 맞춘다 |
| DragonBonesJS | 런타임은 MIT지만 에디터가 단종됐다. 11-08에 이미 아이디어(IK 가중치 블렌드)만 흡수했다 |
| Rive / `@remotion/rive` | 런타임은 MIT. 그러나 에디터 작업(무료 플랜은 스플래시, 유료 플랜 필요 여부는 출처마다 다름)과 손그림 TSX 리그 전면 이관이 필요하다(L). 지금 손으로 만드는 리그 방식과 맞지 않는다 |
| Theatre.js | Apache-2.0이지만 2024-08 이후 커밋이 없다. 스튜디오 UI 중심이라 에이전트가 쓰는 코드 파이프라인과 맞지 않는다 |
| Motion Canvas | MIT. 별도 렌더러라 Remotion 안에 못 넣는다. 대사 이벤트에 맞춘 카메라 큐 아이디어는 11-08에 흡수했다 |
| react-spring, Motion(framer), react-motion, popmotion, anime.js, tween.js | 실시간 시계·내부 상태로 돈다. Remotion에서는 `spring()`/`interpolate`가 같은 일을 프레임 결정적으로 한다 |
| GSAP | 무료지만 OSI 라이선스가 아니다(자체 라이선스). 타임라인 seek은 되지만 기존 `kf`와 중복된다 |
| matter-js, verlet-js, planck | 상태 누적 물리라 0프레임부터 재시뮬레이션해야 한다. verlet-js는 라이선스 불명에 2019년 이후 정지 |
| tsParticles, pixi particle-emitter | 캔버스·실시간 시계 기반이다. 닫힌 식 탄도 입자 10줄로 대체한다 |
| PixiJS, three.js / `@remotion/three`, claude-animated-shorts | 3D·별도 렌더러다. Real3D는 11-15에 종료됐다 |
| Inochi2D | BSD-2지만 D 언어 네이티브라 웹에서 못 쓴다 (11-08 판정 유지) |
| flubber | MIT지만 2022 이후 정지. `@remotion/paths interpolatePath`가 대신한다 |
| rough.js | MIT이고 `seed`로 결정적이다. 다만 스케치 질감이 깔끔한 잉크 톤과 충돌해 싸 보일 위험이 있다. 그림자 해칭 실험용으로만 보류 |
| lottie-web, dotlottie-web 직접 사용 | 자체 재생 시계를 쓴다. 쓴다면 `@remotion/lottie`(프레임 seek)를 경유한다 |
| FABRIK 저장소들 (Sopiro 등) | 별 0–2개, 유지되지 않는다. 기존 2-bone `ik()`와 2차 동역학 체인으로 충분하다 |
| LittleJS, canvas-sketch | 게임 엔진·스케치 도구라 범위 밖 |
| klik-anim-skill-creation, wshuyi/remotion-video-skill, buainoai/remotion-skills | 라이선스 파일 없음. 내용도 모션그래픽 일반론이다 |
| frankxai/awesome-motion-design-agent-skills, charlie947/motion-graphics-skills, oil-motion, motion-dev skill | 웹 UI·런칭 영상 모션그래픽용이고 캐릭터 연기와 무관하다 |
| NiazMorshed2007/reanimate | 웹 UI 애니메이션 역설계용(Bun+Playwright). 영상 레퍼런스 프레임 비교 아이디어는 이미 `references/frame_metrics.py`에 있다 |
| zhuyansen/awesome-claude-video-skills, jacksonwuu/awesome-remotion | 목록일 뿐이다. 캐릭터 애니메이션 항목은 위 기각 대상과 겹친다 |
| haidrrrry/claude-remotion-skill, what-if-animation, skill-multik | 설명형 템플릿 영상이라 AI 템플릿처럼 보일 위험이 있다(Unslop 지적) |
| svg-path-commander, d3-shape | 경로 유틸. `@remotion/paths`로 충분하다 |

## 확인하지 않은 것

- 렌더 시간: motion-blur 샘플 수와 선 떨림 필터의 실제 비용은 재지 않았다.
- 보행 위상표: 출처마다 다리 순서 표기가 달라서 gallop 값은 영상 실측으로 검증해야 한다.
- Smash 히트랙 공식은 커뮤니티 위키 값이다. 우리 쪽 기준은 결국 30fps 실측이다.
- LottieFiles 무료 에셋은 에셋마다 라이선스 페이지를 확인해야 한다(CC-BY가 섞여 있다).

출처: [SmashWiki Hitlag](https://www.ssbwiki.com/Hitlag), [GDC Vault Eiserloh](https://gdcvault.com/play/1023146/Math-for-Game-Programmers-Juicing), [gamejuice screen shake](https://gamejuice.pages.dev/articles/screen-shake-guide), [Second-order dynamics gist](https://gist.github.com/Andicraft/ab605dda924a0321e755abf8f573ebd7), [Allen Chou numeric springing](https://allenchou.net/2015/04/game-math-precise-control-over-numeric-springing), [sharira gait.rs](https://docs.rs/crate/sharira/1.1.0/source/src/gait.rs), [arXiv 2510.17249](https://arxiv.org/pdf/2510.17249), [LottieFiles licensing](https://help.lottiefiles.com/animation-licensing-basics-), [Kenney particle-pack](https://kenney.nl/assets/particle-pack), [Kenney smoke](https://kenney.nl/assets/smoke-particles), [ambientCG](https://ambientcg.com), [Rive exporting](https://rive.app/docs/editor/exporting), [remotion-dev/skills](https://github.com/remotion-dev/skills), [smear-catalog](https://github.com/airb0/smear-catalog).
