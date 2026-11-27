# Body Inside topic ranking 2026-11-27

own median 2161 views, breakout = 3x. sigma(log) 1.957. back-test Spearman 0.181, breakout rate top quintile 0.297 vs base 0.221.

| # | topic | pred views (68% band) | P(breakout) | ref videos/channels, geo-mean lift, breakouts | best ref video | KR clean n / median |
|---|---|---|---|---|---|---|
| 1 | 상악동거상술 | 3597 (508-25470) | 38% | 4/3, 0.89x, 1 | Need an Implant? You Might Need a Sinus Lift First 451,493 | - / - |
| 2 | 신장 이식 | 3302 (466-23380) | 36% | 4/2, 5.52x, 2 | Kidney Transplant में पुरानी Kidney का क्या करते ह 20,407,799 | - / - |
| 3 | 코성형 | 3278 (463-23213) | 36% | 5/2, 2.27x, 2 | Transform Your Nose with Rhinoplasty #shorts - Cre 37,478,432 | - / - |
| 4 | 역류성식도염 | 3268 (462-23141) | 36% | 12/4, 2.44x, 4 | ASMR: Acid Reflux 74,212,797 | 2 / - |
| 5 | 충치 | 3252 (459-23029) | 36% | 21/6, 3.87x, 10 | Tooth Decay 45,918,679 | 3 / 566,650 |
| 6 | 절골술 | 3246 (458-22981) | 36% | 3/2, 2.33x, 1 | Osteotomy for Osteoarthritis #shorts 67,902 | - / - |
| 7 | 결절종 제거 | 3235 (457-22902) | 36% | 5/2, 2.14x, 2 | Ganglion Cyst Removal (3D Animation) 2,138,263 | - / - |
| 8 | 간이식 | 3220 (455-22797) | 36% | 3/2, 4.94x, 2 | आधा Liver शरीर में जाकर पूरा कैसे बन गया? 😱🫀 (Live 809,900 | - / - |
| 9 | 모발이식 수술 | 3215 (454-22764) | 36% | 3/3, 1.15x, 1 | 모발이식 과정 애니메이션/How Hair Transplant Works | Hair Res 553,802 | - / - |
| 10 | 탈장 수술 | 3186 (450-22559) | 36% | 13/5, 2.45x, 5 | Why Do Some People Have an Outie Belly Button 🤔 #s 9,303,660 | - / - |
| 11 | 임플란트 | 3179 (449-22511) | 36% | 33/7, 1.39x, 10 | Bone Grafting for Dental Implants #shorts #facts - 19,912,803 | 19 / 976,957 |
| 12 | 축농증 | 3177 (449-22494) | 36% | 5/3, 1.58x, 2 | Ballon Sinuplasty, Sinus Surgery #shorts 5,059,575 | - / - |
| 13 | 통풍 | 3165 (447-22411) | 36% | 5/3, 1.93x, 1 | 통풍에 걸리는 과정 애니메이션/How Gout Happens | Uric Acid and  2,069,461 | - / - |
| 14 | 혈전제거술 | 3102 (438-21961) | 35% | 4/2, 31.18x, 4 | Mechanical Thrombectomy Stroke Animation #ischemic 103,419,505 | - / - |
| 15 | 스케일링 | 3057 (432-21645) | 35% | 10/5, 2.46x, 3 | AMSR Tarter Removal: Dental Cleaning to Remove Pla 4,422,047 | 7 / 682,484 |

## Upcoming episodes (scored predictions; full choices in briefs/<episode>.json)

- anat_ingrown "내성발톱 제거 과정 #내성발톱 #발톱" 30.0s slot 2026-11-28T19:00+09:00: 3073 views (434-21759), P(breakout) 35%, engaged share 41%. Title: keep planned (gain under 10%).
- anat_sinuslift "상악동 거상술 임플란트 뼈이식" 40.1s slot -: 2041 views (288-14453), P(breakout) 28%, engaged share 41%. Title: keep planned (gain under 10%).
- anat_trach "기관절개술 과정 #기관절개술 #수술" 30.0s slot 2026-11-28T12:00+09:00: 3205 views (453-22696), P(breakout) 36%, engaged share 41%. Title: keep planned (gain under 10%).

## Market levers (mean lift inside each channel; reliable = 6+ channels, 70%+ same sign)

- duration <= 25 s (vs longer): x1.25 over 8 channels, agreement 0.5 -> no reliable effect
- duration 26-40 s (vs other): x1.26 over 9 channels, agreement 0.56 -> no reliable effect
- duration > 60 s (vs shorter): x0.21 over 9 channels, agreement 0.89 -> avoid
- title has a number: x1.09 over 10 channels, agreement 0.3 -> no reliable effect
- title is a question: x1.11 over 8 channels, agreement 0.75 -> do
- title has a process word (과정/수술/removal/how..works): x1.34 over 9 channels, agreement 0.67 -> no reliable effect
- title has emoji: x1.47 over 3 channels, agreement 1.0 -> no reliable effect
- no hashtags in title: x0.69 over 6 channels, agreement 1.0 -> avoid
- 3+ hashtags in title: x1.92 over 4 channels, agreement 1.0 -> no reliable effect
- bare title <= 25 chars: x0.73 over 8 channels, agreement 0.62 -> no reliable effect
- title names a known procedure: x2.57 over 9 channels, agreement 1.0 -> do
