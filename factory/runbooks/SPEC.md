# SPEC — facts → episode spec

Input: the spec from RESEARCH.md. Output: a complete `episodes/specs/<id>.json` that passes
`.venv/bin/python factory/make_short.py validate episodes/specs/<id>.json`. Schema: `factory/schema/episode.schema.json`.
Copy the closest golden spec from `factory/specs/golden/` and change it: `q044.json` (ko), `en001.json` (en), `ja001.json` (ja),
`bc001.json` (Beast Clash: beats face, stat×3, prompt, clash 2-5, verdict 1-2, loop; animals and backgrounds in `factory/shorts/library.json` → `bc`).

## Fill in this order
1. `stage`: run `.venv/bin/python factory/make_short.py stages --tags money,bank --channel myeotnyeon`; take the top
   match that is not marked "previous episode". The open line or its fact must match the stage tags. `stage_day: true`
   only with the `cash` stage (day variant). `defendant`: a look from the stage's chars (or any look in the schema).
2. `quiz`: 3 choices, `answer` = index of the real sentence (validate rejects a 3rd same answer in a row: reorder; not in
   `result_first`). The correct choice must use the sentence type, number and unit of the `sentence_fact` quotes.
   `answer_text` (optional) = a longer answer wording that contains the correct choice (ja001: `実刑` → `実刑判決`).
   `format: "result_first"` (required when the channel has `spec_format: "result_first"` in factory/channels/registry.json — myeotnyeon does; then write no `quiz`, write `sentence` = the real sentence as the answer card shows it, e.g. `"sentence": "징역 1년 6개월"`): no quiz board; `hook` = the sentence outcome, 1-3 shots per line, and write
   `pinned` (one-line factual summary for the pinned comment).
3. `lines` — exactly this beat order: `open, hook, guess, twist, fact (1-4), answer2, loop`.
   - `text` = the subtitle, numbers as digits (`14억`, `12번`, `30 days`). Do not write `say`; the builder makes the spoken form.
   - `fact` = the fact id the line comes from. Every number in `text` must appear in that fact's quotes with the same unit (the `claim` does not count).
   - `shots`: `open` and `loop` have none. Others 1-2 shots, at most ~2.6 s of speech per shot.
     `react`/`cell` show the line `actor` (default the defendant); set `look` + `"other": true` only for someone else.
     Cards (`paper`, `bubble`, `stamp`, `phone`) must reuse words of the line; `tally.count` and `calendar.date` name a value (`F3.count`, `F1.start`).
   - `loop` = the words that lead back into `open` (e.g. `2020년 12월, 고객이 맡긴 통장과,`).
   - The builder adds choices, options, answer and the opinion question; do not write them.
4. `pops` (number pop-ups): `big`/`small` are templates with **no digits**; numbers come from `vars`:
   `F2.loan`, `F2.loan - F2.request`, `span(F1.start, F1.end)`, `months(F4.sentence)`, `days(...)`, `hours(...)`.
5. `hook` (2 short lines), `cover` (≤2 lines, `\n`), `title` (ko ≤30 chars, ends with `몇 년?` / `몇 년 나왔을까?` / `형량은?`,
   no 쟁점/어떤 형/최후), `description` (facts only; the builder adds finality, disclaimer, TTS credit, hashtags, sources),
   `hashtags` (3-6). Numbers in title, description, hook and cover must be in a fact quote.

## Hook-first (11-15 analytics; compile fails without it for every new `result_first` ko spec id)
Feed viewers who did not swipe away: 46-47% for acts at 0 s with plain narration, 19-24% for a static face or poster with legal text.
1. `lines[open]` has its own `shots[0]`: a `story` or `act` shot where a character does the incident. Never react, paper, stamp, bubble, judge, court, cell, poster, calendar or an empty stage.
2. The first clause of the open line says who did what in plain words. No 구형, 선고, 징역, 집행유예, 금고, 벌금, 무기징역, 사형, 대법원, 항소, 상고, 확정, 혐의, 기소, 재판 there; the verdict goes later in the line or in `hook`.
3. Frame 0 carries no legal word: no `label` with one on shot 1. The compiler fades the `hook` overlay in at 0.8 s (`hook_in_s`).
4. Between 25% and 75% of the runtime, non-acted time (court, cards, quiz, explanation) is at most 15%: put acts in the middle fact lines, cards only at the ends. Build checks report `middle_nonacted`.
5. Old ids (`defaults.hook_first_legacy`) rebuild as before; a new id is always checked, and `spec_version: 2` opts an old id in. Never add an id to that list.

Good: `{"beat":"open","text":"이불 씌우고, 밟았습니다.","shots":[{"scene":"act","set":"home","action":"strike","cam":"snap","who":"attacker","other":"passenger"}]}`
Bad: `{"beat":"open","text":"검찰 구형 사형, 그 이유는.","shots":[{"scene":"react","expr":"serious","move":"nod"}]}` (legal clause, static face)

## Beast Clash verdicts (CEO rule 11-17; compile fails on it)
- A verdict rests on a measurement (size, weight, speed, bite) or on a matchup between these exact animals in a comparable
  situation. A predation or fight record is not direct evidence, least of all one from another species, subspecies, size class
  or situation (a tiger killing a bear cub, a black bear, a captive animal).
- Mark each verdict fact: `"evidence": "measurement" | "matchup" | "record" | "proxy"`. When the sources record the opposite outcome
  too, add `"counter": "F<n>"` (the fact with the opposite record, or its own id when one fact quotes both).
- With a `record` / `proxy` fact or outcomes both ways, the verdict names no winner: no "Edge: X", "X wins", "winner", "beats".
  Say what the evidence says: "Heavier, but bears have killed tigers too." / "Tigers prey on bears, but bears have killed tigers too."
- A hypothetical verdict is allowed when it states its limits: the word "hypothetical" (or "on paper" / "if they met") plus a
  limiting clause that matches the evidence ("but", "though", "too", "only"): "Hypothetical edge: tiger, but bears have killed tigers too."
- Tests: `factory/tests/test_bc_verdict_evidence.py`.
- The validator (`factory/shorts/bc.py` `verdict_evidence_errors`) also flags predation wording in a verdict fact that has no
  `evidence` field.

## Never do
- No free TSX, no new stage names, no colours, sizes or coordinates: they are computed.
- No `#N`, `TBD`, `[...]`, `미정` anywhere. No gag wording or `dizzy` in a `grave` case.
- Do not edit `episodes/quiz/batch_1107/b_format/specs/` — that file is generated.

## Worked example (q044, ko)
`{"beat": "fact", "text": "서류 위조만, 12번이었습니다.", "fact": "F3", "actor": "suit", "shots": [{"scene": "tally", "count": "F3.count", "label": "문서 위조"}, {"scene": "react", "expr": "smug", "move": "nod"}]}`
→ spoken `서류 위조만, 열두 번이었습니다.`; tally of 12 checked against the text; pop `{real} → {forged}` renders `19억 5천만 → 16억 5천만`.
