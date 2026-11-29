[Open the finished Blender character](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/human_final.blend>). Both performances are baked, and all textures are packed.

[Opening proof](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/proof_open.png>) · [Peak posture](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/proof_payoff.png>) · [Neutral posture](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/proof_neutral.png>)

The opening follows the owner’s revised **2-second cut**. The baked action retains a 3.6-second version. At peak, the ear sits **13.59 cm ahead of the shoulder**. It returns to within **0.1 mm** of alignment over the next second.

I verified the exported head and neck matrices against the reopened blend on every editorial frame. Maximum skull-landmark error was **2.15 cm**, within the 3 cm target. C1–C7 positions are approximate. [Per-frame anchors](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/anchors.json>)

I inspected all three 1080 × 880 proofs and their four-sample quarter-size drafts. The camera sits 19° forward of profile to show the eye and phone screen. Rendering used CPU Cycles because the installed Blender CLI crashed during Metal detection in this environment.

[Build script](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/make_human.py>) · [Proof renderer](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/render_proofs.py>) · [Integration notes and limitations](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/NOTES.md>) · [Asset sources and licences](</Users/isaac/projects/verdict-kr/work/anat_kit/astra_human/SOURCES.md>)