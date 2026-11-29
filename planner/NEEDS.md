# What the planner needs from the composer

Written against `anat_kit/composer/vocabulary.json` version 1 (copy in `planner/vocabulary.json`, taken 2026-11-29 11:17). The planner never works around a gap: `plan.py` refuses the topic and names what is missing.

## For 역류성식도염 (`plans/reflux.json`) — renders with version 1, these would make it truer

| Need | Why | Until then |
|---|---|---|
| Diaphragm crus at the junction (FJ3131 is in the BodyParts3D index) | The anti-reflux barrier is the sphincter plus the crural diaphragm (PMID 34803489) | The plan shows the sphincter only and claims nothing about the diaphragm |
| `clear` action: a swallow wave pushing refluxate back down | Impaired clearance is a cited cause of damage (PMID 40562014) | Not shown, not claimed |
| An uncut exterior view of both organs | Orientation before the cutaway | The plan ends on `wide:whole` instead |
| `heal` ranges written in vocabulary.json (0-100 mm, 0-1) | `plan.py` reads ranges from the vocabulary text | The two ranges are a constant in plan.py |

## For other topics — each row is a topic `plan.py` refuses today

Version 1 has one subject kind (`tube_into_body`) and one supported pair (oesophagus into stomach). Everything in RANKING.md outside that is refused at the first call. The next subject kinds, by RANKING order, with meshes that already exist in BodyParts3D 4.0:

| RANKING topic | Subject kind needed | Meshes in the index | Actions needed |
|---|---|---|---|
| 통풍 | joint with a cavity | foot bones are split into named parts (`grep -i 'metatarsal\|phalanx of big toe' isa_element_parts.txt`) | crystals deposit, joint lining inflames |
| 요로결석 | tube out of a body (kidney, ureter, bladder) | FJ3147/3145 kidneys, FJ3146/3144 ureters, FJ3149 bladder | stone forms, lodges, passes |
| 대장내시경, 치질 | long tube with an instrument inside | FJ2566, FJ2572, FJ2567, FJ2571 | endoscope advance, polyp snare |
| 기관지내시경 | branching tube with an instrument | FJ2541 trachea, FJ2450 left main bronchus | endoscope advance |
| 담낭절제술 | sac on a duct | FJ2817 gallbladder | stone, clip, cut (instruments) |

No geometry is proposed here: every FJ id above is an existing BodyParts3D 4.0 mesh (CC BY 4.0), and none has been checked for fitness on screen.

## Format the planner adds to the composer's step list

- Top level `claims`: `{id, statement_ko, pmid, quote, source}`; the quote is a sentence found verbatim in the PubMed abstract.
- Per step `claim` (id in that table) and `target` (the FJ id the step is about). `pmid` is always present.
- `subject.tube` and `subject.body` are FJ ids.
