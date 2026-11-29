# anat_wisdom: CC BY-SA scope note (2026-11-21)

Facts and licence text only. Not legal advice; item 4 is left open for the owner.
Sources: `base.py`, `build.py`, `wisdom_final.blend` (every third frame checked for render visibility), `research/anatomy3d/zanatomy/License.txt`, CC BY-SA 4.0 legal code fetched today from creativecommons.org/licenses/by-sa/4.0/legalcode.en.

## 1. Inventory: Z-Anatomy / BodyParts3D meshes in the video
| Mesh | In frame | What was done |
|---|---|---|
| Mandible | f0–f299 | Our bone block unioned in, voxel-remeshed (9,388 to 290,923 verts), socket, canal and section booleaned out, new materials. Heavily modified. |
| Lower second molar tooth.l | f0–f299 | Rotated upright 12 degrees, root vertices moved (shortened), re-seated, new material, animated tilt. Deformed. |
| Lower first molar, both premolars, canine, both incisors (.l) | f0–f299 | Geometry unchanged (vertex counts equal to the import); new material only. |
| GumLayer | f0–f299 | Built from the remeshed mandible's crest faces (solidify, boolean). Derived from the mandible, not from Z-Anatomy "Gingiva", which was removed. |
- Imported but never rendered: skull bones, maxilla, upper teeth, right lower teeth, vertebrae, hyoid, tongue, and the Z-Anatomy inferior alveolar, mental and lingual nerves.
- Ours, not Z-Anatomy: the third molar (metaball asset `third_molar_v3b`), the nerve shown (`Nerve2`, a curve through hand-set points in `build.py`), `M2Septum`, rims, bur, handpiece, chips, bracket.
- Distribution: no mesh file is tracked in the git repository (0 `.blend`/`.fbx` files), and the upload consists of the video and its description. On these facts the Z-Anatomy meshes were rendered into the video only. Whether any file was sent elsewhere by hand cannot be checked from here.
- Z-Anatomy's License.txt also lists third-party models under other licences (Dundee cranial nerves CC BY 4.0; inner ear and kidney, NonCommercial). None of the rendered meshes above is a nerve, ear or kidney. Whether the unrendered Z-Anatomy nerve comes from the Dundee set is not recorded.

## 2. Licence text (CC BY-SA 4.0)
- **1(a):** "Adapted Material means material subject to Copyright and Similar Rights that is derived from or based upon the Licensed Material and in which the Licensed Material is translated, altered, arranged, transformed, or otherwise modified in a manner requiring permission under the Copyright and Similar Rights held by the Licensor."
- **3(a)(1):** "If You Share the Licensed Material (including in modified form), You must: retain the following if it is supplied by the Licensor with the Licensed Material: identification of the creator(s) of the Licensed Material and any others designated to receive attribution, in any reasonable manner requested by the Licensor (including by pseudonym if designated); a copyright notice; a notice that refers to this Public License; a notice that refers to the disclaimer of warranties; a URI or hyperlink to the Licensed Material to the extent reasonably practicable; indicate if You modified the Licensed Material and retain an indication of any previous modifications; and indicate the Licensed Material is licensed under this Public License, and include the text of, or the URI or hyperlink to, this Public License."
- **3(a)(2):** "You may satisfy the conditions in Section 3(a)(1) in any reasonable manner based on the medium, means, and context in which You Share the Licensed Material."
- **3(b):** "In addition to the conditions in Section 3(a), if You Share Adapted Material You produce, the following conditions also apply. The Adapter's License You apply must be a Creative Commons license with the same License Elements, this version or later, or a BY-SA Compatible License. You must include the text of, or the URI or hyperlink to, the Adapter's License You apply. … You may not offer or impose any additional or different terms or conditions on, or apply any Effective Technological Measures to, Adapted Material that restrict exercise of the rights granted under the Adapter's License You apply."
- Z-Anatomy's own file asks for these two credit strings: "BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan" and "Z-Anatomy - The open source atlas of anatomy - CC-BY-SA 4.0". The 2.1 JP text for BodyParts3D was not read for this note.

## 3. Our description line against 3(a)(1)
Line: "3D anatomy: Z-Anatomy (CC BY-SA 4.0, z-anatomy.com) based on BodyParts3D © The Database Center for Life Science (CC BY-SA 2.1 JP); modified."
| Element | Present? |
|---|---|
| Creator identification | Yes, both. |
| Copyright notice | Yes for BodyParts3D ("©"). None for Z-Anatomy; its file supplies none beyond the credit string. |
| Licence named | Yes, both. |
| Licence URI or text | **Missing.** No link to creativecommons.org/licenses/by-sa/4.0/ or /by-sa/2.1/jp/. |
| Link to the licensed material | Partly. "z-anatomy.com" is plain text with no scheme; no link to BodyParts3D. |
| Disclaimer-of-warranties notice | **Missing.** Whether the licensor "supplied" one beyond the licence itself is unclear. A licence link would carry it. |
| Indication of modification | Yes ("modified"). It does not say what was changed. |
| Adapter's licence (3(b)) | **Not stated.** The description names no licence for our adapted material. |

## 4. Open question for the owner (unresolved)
Does ShareAlike reach the whole video or only the adapted 3D model? The licence text above does not settle it for this case, and I have not found an authority that does. Our own SOURCES.md calls licensing the video CC BY-SA "the safe reading". Options, not a recommendation:
- A. License the whole video CC BY-SA 4.0 and say so in the description. Others may then re-share and adapt it under the same terms.
- B. Treat only the modified meshes as Adapted Material: attribute fully, state that the modified model is available under CC BY-SA 4.0, and keep standard terms on the video. This rests on a reading that a render is not itself Adapted Material of the mesh, which is not established here.
- C. Ask Z-Anatomy how they regard rendered videos, or get legal advice, before more anatomy videos ship.
- D. Replace the remaining Z-Anatomy meshes with our own in later videos, which removes the question going forward but not for this upload.
Independent of the choice: adding the two licence links to the description closes the gaps in item 3.
