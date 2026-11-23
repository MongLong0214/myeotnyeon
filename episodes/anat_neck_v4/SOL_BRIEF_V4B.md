# Sol: neck v4 ULTRA-LOW-RES DRAFT, fast

This replaces SOL_BRIEF_V4.md (stopped). Read that brief for the asset locations and rules. Everything in it still applies except the script and the render quality below.
The owner wants a very fast, very low-quality draft. Speed matters more than anything.
- Build it mostly by re-cutting existing frames: v1 ../anat_neck/final_hq.mp4 and v3d ../anat_neck_v3/final_hq_v3d.mp4, downscaled. Render new 3D only if unavoidable, and then with `--draft` and RS_PCT=20 RS_SPP=2. Output 540x960.
- Previous fast tempo, cuts every ≤2 s. No comparison cuts. Opening person 2 s with no bones visible.
- Script (Sohee voice; synthesize the new lines; the owner approved this text exactly):

| # | 자막 | 내레이션 |
|---|---|---|
| 1 | 목뼈는 원래 C자 곡선 | 목뼈는 원래 앞으로 살짝 휜 씨짜예요. |
| 2 | 고개 숙일수록 하중 증가 | 고개를 숙일수록 목이 받는 하중이 커져요. 계산해 보면 60도에서 약 27킬로예요. |
| 3 | 폰 볼 때, 위쪽 목뼈 마디 각도 변화 | 폰으로 문자를 칠 때 엑스레이를 찍어 보면, 위쪽 목뼈 마디들의 각도가 달라져요. |
| 4 | 머리가 몸통보다 앞으로 | 이 자세에선 머리가 몸통보다 앞으로 나와요. |
| 5 | 숙이면 목뼈 사이 압박 ↑ | 목을 45도 숙이면, 목뼈 사이를 누르는 힘이 두 배 가까이 커져요. |
| 6 | 폰 과사용, 디스크 퇴행 더 심해 | 목이 아픈 젊은 환자 2천4백 명을 조사했더니, 스마트폰을 과하게 쓰는 사람들의 디스크 퇴행이 더 심했어요. |
| 7 | 디스크가 신경뿌리 압박 | 디스크가 튀어나오면 바로 옆 신경뿌리를 눌러, 팔까지 저릴 수 있어요. |
| 8 | 지금 내 귀는 어깨 위에? | 지금 내 귀는 어깨 위에 있나요? |

- Visuals for 5–7: reuse the v1 disc and nerve beat frames (bulging disc pressing the root). No burst effect. Line 3 uses a single texting skeleton with dots at C1-C2, C3-C4 and C4-C5.
- Sources: line 2 Hansraj 2014; line 3 Trior Simonovich 2025 (PMID 41509843); line 5 Barrett 2020 (PMID 31594480); line 6 Zhuang 2021 (PMID 32205018); line 7 general cervical radiculopathy anatomy (StatPearls). Update SOURCES.md and REFERENCES.txt.
- Run the draft gates, but don't let non-critical gate failures block delivery. List them instead.

Output: v4b_draft.mp4 (under 15 MB) and sheet_v4b.png. Append a 6-line summary to SOL_V4_REPORT.md. No HQ render, no upload.
