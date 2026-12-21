# PERC — Phase 20A: Academic Quality Audit Report

**Audit Date:** 2026-12-18  
**Audit Mode:** STRICT AUDIT-ONLY (zero curriculum edits, zero migrations, zero DB mutations, zero live Gemini calls)  
**Scope:** All **100** CBSE Class 10 concepts (**49** Mathematics across Chapters 1–14; **51** Science across Chapters 1–14) + Mobile Study Guide compatibility (`ConceptDetailScreen.tsx`, `curriculum_content_helpers.py`, `Concept` / `ConceptOut`).

---

## 1. Executive Summary

All 100 CBSE Class 10 concepts in PERC were individually inspected from source files (`cbse_class10_ch1_data.py`, `cbse_class10_maths_ch2_to_8.py`, `cbse_class10_maths_ch9_to_14.py`, `cbse_class10_science_ch2_to_8.py`, `cbse_class10_science_ch9_to_14.py`). Every numerical worked example was independently recalculated, chemical equations were checked for atom balance and physical states/conditions, and topic scope was compared against the rationalized NCERT/CBSE Class 10 curriculum.

| Subject | Total Concepts | PASS | PASS WITH IMPROVEMENTS | NEEDS CORRECTION | NEEDS REVIEW |
|---|---:|---:|---:|---:|---:|
| **Mathematics (`MATH-10`)** | 49 | 41 | 7 | 1 | 0 |
| **Science (`SCI-10`)** | 51 | 37 | 11 | 3 | 0 |
| **Combined Total** | **100** | **78** | **18** | **4** | **0** |

### Academic Readiness Decision
**NOT READY FOR UNCONDITIONAL ACADEMIC RELEASE — RECOMMEND PHASE 20B TARGETED CORRECTIONS (`4` confirmed errors + syllabus-tag refinements).**  
Overall pedagogical clarity, CBSE exam focus, and worked-example coverage are high across 96% of concepts (`78 PASS`, `18 PASS WITH IMPROVEMENTS`), with zero raw unrendered LaTeX markup (`0` hits) and sound Mobile Study Guide parsing. However, **4 confirmed factual/mathematical/physics defects** (`MATH-10` 13.1 Ex 2 indeterminate missing-frequency prompt; `SCI-10` 2.3 wrong tooth-enamel formula `Ca3(PO4)2` for hydroxyapatite; `SCI-10` 8.2 diploid `22 + XX` typo; `SCI-10` 12.1 inverted Right-Hand Thumb Rule directions above/below East-West power line) must be corrected before releasing content as verified CBSE study material.

---

## 2. Audit Methodology and Reference Sources

### Inspected Repository Sources
- **Content Source Modules:**
  - `apps/backend/app/services/cbse_class10_ch1_data.py` (Chapters 1: 4 Maths + 4 Science)
  - `apps/backend/app/services/cbse_class10_maths_ch2_to_8.py` (Maths Ch 2–8: 25 concepts)
  - `apps/backend/app/services/cbse_class10_maths_ch9_to_14.py` (Maths Ch 9–14: 20 concepts)
  - `apps/backend/app/services/cbse_class10_science_ch2_to_8.py` (Science Ch 2–8: 29 concepts)
  - `apps/backend/app/services/cbse_class10_science_ch9_to_14.py` (Science Ch 9–14: 18 concepts)
  - `apps/backend/app/services/cbse_class10_curriculum_data.py` & `syllabus_seed_service.py`
- **Parsing, Schema & UI Compatibility:**
  - `apps/backend/app/services/curriculum_content_helpers.py` (`parse_revision_sections`, `format_revision_sections`)
  - `apps/backend/app/models/core.py` (`Concept` properties) & `apps/backend/app/schemas/academic.py` (`ConceptOut`)
  - `apps/mobile/src/screens/student/ConceptDetailScreen.tsx` & `apps/mobile/src/api/client.ts`

### Verification Procedures & Authoritative References
1. **Independent Numerical & Physics/Chemistry Verification:** Every numerical problem across Maths Ch 1–14 and Physics/Chemistry Ch 1–4, 9–14 was solved independently from first principles (quadratic factorisations, discriminants, AP sums, coordinate ratios, surface areas/volumes, grouped mean/median/mode, probabilities, optics mirror/lens/magnification/power equations, Ohm's law/resistivity/series-parallel/Joule heating, vector cross products for magnetic fields/Lorentz force, and full chemical stoichiometry).
2. **Authoritative Curriculum References:**
   - **NCERT Class 10 Mathematics** (Rationalized Edition: Chapters 1–14, *Real Numbers* through *Probability*).
   - **NCERT Class 10 Science** (Rationalized Edition: Chapters 1–13, *Chemical Reactions and Equations* through *Our Environment*).
   - **CBSE Class 10 Syllabus Alignment Check:** Verified rationalized deletions (*Euclid's Division Lemma*, *Areas of Similar Triangles*, *Pythagoras Theorem proofs*, *Step-Deviation Method*, *Ogives*, *Sources of Energy*, *Electric Motor / Electromagnetic Induction / Generator*, *Evolution / Acquired Traits*) and noted retained chapters (*Human Eye and the Colourful World* prism/dispersion/scattering scope).

---

## 3. Mathematics Audit Results (49 Concepts)

- **Overall Strength:** `48 / 49` concepts are mathematically accurate across definitions, identities, formulas, and worked calculations (`96` Maths worked examples verified independently). Notable board patterns—such as rejecting `k = 0` in `kx(x - 2) + 6 = 0` (`Ch 4.3`), checking `k = -6` against `c1/c2` (`Ch 3.4`), rejecting unphysical `n = 25` in log stacking (`Ch 5.3`), cylinder-with-conical-cavity exposed surface area `17.6 cm^2` (`Ch 12.2`), and capsule height `14 - 2(2.5) = 9 mm` (`Ch 12.4`)—are solved cleanly.
- **Confirmed Mathematical Error (`1`):**
  - **`MATH-10` Ch 13.1 (`Mean of grouped data`, Example 2):** Prompt specifies symmetric frequencies `0–10(5), 10–20(p), 20–30(5)` with `Mean = 15`. Because `15` equals the middle class mark and flanking frequencies are equal (`5 = 5`), `15(10 + p) = 150 + 15p` holds for *all* `p >= 0` (indeterminate). Step 2 abandons the prompt's numbers and solves a different dataset (`0–10(3), 10–20(p), 20–30(7)`, `Mean = 17` -> `p = 10`).
- **Syllabus & Labeling Improvements (`7`):**
  - `Ch 7.4 Areas of similar triangles` & `Ch 13.6 Step-deviation method` are deleted in rationalized NCERT/CBSE exams (though requested in Phase 19); currently marked `syllabus_status="active"` without an optional/enrichment note (unlike `Ch 1.4 Euclid's Division Lemma`, which is properly tagged `enrichment`).
  - `Ch 7.5 Pythagoras theorem and its converse`: Applications remain core CBSE syllabus, while theoretical proofs (`Theorems 6.7–6.9`) were deleted in rationalized NCERT.
  - `Ch 4.2 Quadratic formula`: Briefly describes Completing the Square derivation (method deleted from NCERT exercises).
  - `Ch 8.2` & `Ch 8.3`: Refer to `"Theorem 10.1"` and `"Theorem 10.2"` (NCERT Chapter 10 numbering) inside PERC Chapter 8.
  - `Ch 9.3 Trigonometric identities`: References `NCERT Exercise 8.3/8.4` (`8.4` was renumbered `8.3` in rationalized NCERT).

---

## 4. Science Audit Results (51 Concepts)

- **Overall Strength:** `48 / 51` Science concepts are scientifically sound across balanced equations (`3Fe + 4H2O -> Fe3O4 + 4H2`, `2Pb(NO3)2 -> 2PbO + 4NO2 + O2`, `MnO2 + 4HCl -> MnCl2 + 2H2O + Cl2`, `Al2O3 + 2NaOH -> 2NaAlO2 + H2O`, `6CO2 + 12H2O -> C6H12O6 + 6O2 + 6H2O`), New Cartesian optics sign conventions (`v = -30 cm`, `v = +1.15 m`, `u = -30 cm`, `m = -3 => f = -7.5 cm`), eye prescriptions (`-1.25 D`, `+3.0 D`), electricity calculations (`9.375x10^20` electrons, `R = 24 Ohm`, wire stretch `4R = 24 Ohm`, `96 kWh`), and ecological energy pyramids (`20,000 J -> 20 J -> 2 J`).
- **Confirmed Scientific / Physics Errors (`3`):**
  1. **`SCI-10` Ch 12.1 (`Magnetic fields`, Example 1):** Inverts the Right-Hand Thumb Rule for a horizontal East-to-West power line (`Directly below: toward North; Directly above: toward South` instead of **Directly above: toward North; Directly below: toward South**).
  2. **`SCI-10` Ch 8.2 (`Sex determination`, Formula 1):** States `Mother (22 + XX) x Father (22 + XY)` on LHS while showing `44 + XX / 44 + XY` on RHS, confusing `22 pairs` with `22` single autosomes (`24` chromosomes total instead of `46`).
  3. **`SCI-10` Ch 2.3 (`Everyday applications`, detailed text & formula notes):** Writes `"calcium hydroxyapatite Ca3(PO4)2"` for tooth enamel; `Ca3(PO4)2` is tricalcium phosphate, whereas calcium hydroxyapatite is `Ca10(PO4)6(OH)2` (or `Ca5(PO4)3(OH)`).
- **Clarity, Stoichiometry & Syllabus Improvements (`11`):**
  - Stoichiometric/notation clarity: `Ch 1.1` (label mentions Photosynthesis though equation shows only Methanol `CO + 2H2 -> CH3OH`), `Ch 1.4` (`green CuCO3` vs basic copper carbonate `CuCO3.Cu(OH)2`), `Ch 3.3` (`[:Cl:]2-` vs `2[:Cl:]^-`), `Ch 5.2` (`Pyruvate -> 6CO2 + 6H2O` should show `2 Pyruvate` from 1 glucose), `Ch 11.2` (`doubling diameter makes R -> R/4` needs `"at same length"`).
  - Rationalized NCERT alignment: `Ch 8.1` (`Heredity & Evolution` title / acquired-traits note), `Ch 10.1–10.2` (PERC Ch 10 omits prism/dispersion/atmospheric refraction/scattering from NCERT Ch 10), `Ch 12.3` (`Electric motor` deleted in rationalized NCERT while Fleming's Left-Hand Rule & domestic circuits remain core), `Ch 13.1–13.2` (`Sources of Energy` chapter deleted from rationalized NCERT).

---

## 5. Concept-by-Concept Audit Status (All 100 Concepts)

Legend: **Acad.** = Academic Accuracy, **Syll.** = Syllabus Alignment, **Ex.** = Worked Examples, **Form.** = Formulas/Definitions, **Expl.** = Explanation Quality, **Rev.** = Revision Quality. Statuses: `PASS`, `PASS+` (`PASS WITH IMPROVEMENTS`), `FIX` (`NEEDS CORRECTION`), `REV` (`NEEDS REVIEW`).

### Part A — Mathematics (`MATH-10`: 49 Concepts)

| # | Ch | Concept Title | Acad. | Syll. | Ex. | Form. | Expl. | Rev. | Overall | Issues Found & Proposed Correction | Reference |
|---:|---:|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | Fundamental Theorem of Arithmetic | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (3825 factorization & `6^n` proof verified). | NCERT Maths Ch 1 |
| 2 | 1 | HCF and LCM | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`HCF=13, LCM=182, 2366`; `LCM(306,657)=22338`). | NCERT Maths Ch 1 |
| 3 | 1 | Irrational Numbers | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`sqrt(2)` & `3+2sqrt(5)` proofs sound). | NCERT Maths Ch 1 |
| 4 | 1 | Euclid's Division Lemma (Optional Enrichment) | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (marked `enrichment`; `HCF(135,225)=45`, `HCF(867,255)=51`). | NCERT Rationalized Ch 1 (Deleted -> Enrichment) |
| 5 | 2 | Geometrical meaning of zeros | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (x-intercepts vs y-intercepts accurate). | NCERT Maths Ch 2 |
| 6 | 2 | Relationship between zeros and coefficients | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`-1/3, 3/2`, sum `7/6`, prod `-1/2`; `13, 5/6`). | NCERT Maths Ch 2 |
| 7 | 2 | Quadratic polynomials | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`4x^2-x-4`; `x^2-6x+7` verified). | NCERT Maths Ch 2 |
| 8 | 3 | Graphical method | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`(4,3)` & area `4 sq. units` verified). | NCERT Maths Ch 3 |
| 9 | 3 | Substitution method | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`(49/29, 19/29)` & `(2, 3)` verified). | NCERT Maths Ch 3 |
| 10 | 3 | Elimination method | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`(2, 1)` & `(5.5, 4.5)` verified). | NCERT Maths Ch 3 |
| 11 | 3 | Consistency of equations | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`k=6`, rejects `k=-6`; parallel `2x-3y=8, 4x-6y=9`). | NCERT Maths Ch 3 |
| 12 | 3 | Word problems | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`18`; `Rs 5 + Rs 10/km` verified). | NCERT Maths Ch 3 |
| 13 | 4 | Factorisation | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`-5/sqrt(2), -sqrt(2)` & `1/4, 1/4` verified). | NCERT Maths Ch 4 |
| 14 | 4 | Quadratic formula | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Derivation notes completing the square (method removed from NCERT exercise; formula itself is core). Add brief optional note. | NCERT Maths Ch 4 (Rationalized) |
| 15 | 4 | Nature of roots | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`k=6` rejecting `0`; `20 m x 40 m` verified). | NCERT Maths Ch 4 |
| 16 | 4 | Real roots and applications | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`40 km/h`; `25 h, 15 h` verified). | NCERT Maths Ch 4 |
| 17 | 5 | General term | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`35th term = -81`; AP `3,4,5,6` verified). | NCERT Maths Ch 5 |
| 18 | 5 | Sum of the first n terms | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`286`; `12 terms` verified). | NCERT Maths Ch 5 |
| 19 | 5 | Applications of arithmetic progressions | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`60 multiples`; `16 rows, 5 logs` verified). | NCERT Maths Ch 5 |
| 20 | 6 | Distance formula | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`(-7, 0)`; square sides `sqrt(34)`, diag `sqrt(68)`). | NCERT Maths Ch 6/7 |
| 21 | 6 | Section formula for internal division | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`1:1, (-3/2, 0)`; `x=6, y=3` verified). | NCERT Maths Ch 6/7 |
| 22 | 7 | Similar figures | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (angles + side ratios distinction accurate). | NCERT Maths Ch 6 |
| 23 | 7 | Basic Proportionality Theorem | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`EC = 2 cm`; trapezium proof valid). | NCERT Maths Ch 6 |
| 24 | 7 | Criteria for similarity of triangles | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`42 m`; `SAS` `2/3` verified). | NCERT Maths Ch 6 |
| 25 | 7 | Areas of similar triangles | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Math (`11.2 cm`, `1:4`) is exact, but Theorem 6.6 was deleted in rationalized NCERT. Add rationalized-syllabus status note or `enrichment` tag. | NCERT Maths Ch 6 (Rationalized) |
| 26 | 7 | Pythagoras theorem and its converse | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Math (`6 m`, `13-12-5`) is exact, but formal theorem *proofs* were deleted in rationalized NCERT while numerical applications stay active. Clarify scope. | NCERT Maths Ch 6 (Rationalized) |
| 27 | 8 | Tangent to a circle | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`0, 1, 2` tangents; chord distance `3 cm`). | NCERT Maths Ch 10 |
| 28 | 8 | Theorems related to tangents | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Math (`sqrt(119) cm`, `8 cm`) exact; labels NCERT numbering `"Theorem 10.1"` inside PERC Ch 8—qualify `(NCERT Ch 10 Thm 10.1)` to prevent confusion. | NCERT Maths Ch 10 |
| 29 | 8 | Tangents from an external point | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Math (`35°`, `AD=3 cm`) exact; qualifies `"Theorem 10.2"` best as `(NCERT Ch 10 Thm 10.2)`. | NCERT Maths Ch 10 |
| 30 | 9 | Trigonometric ratios | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`7/25, 24/25`; `49/64` verified). | NCERT Maths Ch 8 |
| 31 | 9 | Ratios of 30°, 45° and 60° | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`(43-24sqrt(3))/11`; `A=45°, B=15°` verified). | NCERT Maths Ch 8 |
| 32 | 9 | Trigonometric identities | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Both proofs verified; exam tip cites `Exercise 8.3/8.4` (`8.4` became `8.3` in rationalized NCERT). Update reference. | NCERT Maths Ch 8 |
| 33 | 10 | Heights and distances | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`8sqrt(3) m ≈ 13.86 m`; `30 m` verified). | NCERT Maths Ch 9 |
| 34 | 10 | Problems involving angles of elevation and depression | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`75(sqrt(3)-1) m`; `3 seconds` verified). | NCERT Maths Ch 9 |
| 35 | 11 | Circumference and area | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`4,375 rev`; `R = 10 cm` verified). | NCERT Maths Ch 11/12 |
| 36 | 11 | Areas of sectors and segments | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`154/3 cm^2`; `4.19 & 46.05 cm^2` verified). | NCERT Maths Ch 11 |
| 37 | 11 | Central angles of 60°, 90° and 120° | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`20.4375 cm^2`; `88.44 cm^2` verified). | NCERT Maths Ch 11 |
| 38 | 12 | Cube and cuboid | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`126 cm^2`; `40 m^2` verified). | NCERT Maths Ch 12/13 |
| 39 | 12 | Cylinder and cone | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`26 m, Rs 1,37,280`; `17.6 cm^2` verified). | NCERT Maths Ch 12/13 |
| 40 | 12 | Sphere and hemisphere | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`25.12 cm^3`; `332.5 cm^2` verified). | NCERT Maths Ch 12/13 |
| 41 | 12 | Combinations of solids | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`220 mm^2`; `523.53 cm^3` verified). | NCERT Maths Ch 12/13 |
| 42 | 13 | Mean of grouped data | FIX | PASS | FIX | PASS | PASS | PASS | **NEEDS CORRECTION** | **Ex 2 prompt mismatch:** `0-10(5), 10-20(p), 20-30(5)` with `Mean=15` is an identity for all `p`; step swaps to `3, p, 7` with `Mean=17`. Align prompt & step 1 to `(3, p, 7), Mean=17`. | NCERT Maths Ch 13 |
| 43 | 13 | Median | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`42`; `x=8, y=7` verified). | NCERT Maths Ch 13 |
| 44 | 13 | Mode | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`26.05`; `x=10` verified). | NCERT Maths Ch 13 |
| 45 | 13 | Direct method | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`8.1 plants`; `f=20` verified). | NCERT Maths Ch 13 |
| 46 | 13 | Assumed-mean method | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`Rs 145.20`; `12.48 days` verified). | NCERT Maths Ch 13 |
| 47 | 13 | Step-deviation method | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Math (`69.43%`, `Rs 211`) is exact, but Step-Deviation was deleted in rationalized NCERT Statistics. Add enrichment/optional CBSE note. | NCERT Maths Ch 13 (Rationalized) |
| 48 | 14 | Classical definition of probability | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`0.38`; `1/2, 0` verified). | NCERT Maths Ch 14 |
| 49 | 14 | Simple probability problems | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`13/23, 1/23`; `5/36, 5/6` verified). | NCERT Maths Ch 14 |

### Part B — Science (`SCI-10`: 51 Concepts)

| # | Ch | Concept Title | Acad. | Syll. | Ex. | Form. | Expl. | Rev. | Overall | Issues Found & Proposed Correction | Reference |
|---:|---:|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 1 | Chemical Equations | PASS | PASS | PASS | PASS+ | PASS | PASS | **PASS WITH IMPROVEMENTS** | Formula 2 label `"Photosynthesis / Methanol Condition Notation"` cites Photosynthesis while showing only `CO+2H2 -> CH3OH`. Rename label cleanly. | NCERT Science Ch 1 |
| 51 | 1 | Balancing Chemical Equations | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`3Fe+4H2O->Fe3O4+4H2`, `2Pb(NO3)2`, `2FeSO4` balanced). | NCERT Science Ch 1 |
| 52 | 1 | Types of Chemical Reactions | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`Fe+CuSO4`, `Na2SO4+BaCl2`, 3 decomposition modes exact). | NCERT Science Ch 1 |
| 53 | 1 | Oxidation and Reduction | PASS+ | PASS | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Lists copper tarnish as `green CuCO3` instead of basic copper carbonate `CuCO3.Cu(OH)2` (unlike Ch 3.4). Align formula. | NCERT Science Ch 1 & 3 |
| 54 | 2 | Properties | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`Na2ZnO2`, `Ca(HCO3)2`, dry HCl test accurate). | NCERT Science Ch 2 |
| 55 | 2 | pH | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`C < E < D < A < B` `[H+]` ordering exact). | NCERT Science Ch 2 |
| 56 | 2 | Everyday applications | FIX | PASS | PASS | FIX | PASS | PASS | **NEEDS CORRECTION** | **Wrong formula:** Calls tooth-enamel calcium hydroxyapatite `Ca3(PO4)2` (tricalcium phosphate). Correct to `Ca10(PO4)6(OH)2` (crystalline calcium phosphate). | NCERT Science Ch 2 (2.3.3) |
| 57 | 2 | Preparation of common salts | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (Chlor-alkali, `CaOCl2`, baking/washing soda, PoP `373 K` exact). | NCERT Science Ch 2 |
| 58 | 3 | Properties | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`Al2O3` amphoteric reactions, HNO3 oxidizing exception exact). | NCERT Science Ch 3 |
| 59 | 3 | Reactivity series | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (roasting/calcination, Thermit, electrolytic Cu refining exact). | NCERT Science Ch 3 |
| 60 | 3 | Ionic compounds | PASS | PASS | PASS+ | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Solution notation `Mg2+ [:Cl:]2-` visually resembles a `2-` chloride ion; write `Mg2+ 2[:Cl:]^-` or `[:Cl:]^-_2` for clarity. | NCERT Science Ch 3 |
| 61 | 3 | Corrosion | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`CuCO3.Cu(OH)2`, `Ag2S`, galvanisation, alloys exact). | NCERT Science Ch 3 |
| 62 | 4 | Covalent bonding | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`CH4`, `CO2`, `C5H10`, diamond/graphite/C60 exact). | NCERT Science Ch 4 |
| 63 | 4 | Homologous series | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`CnH2n`, `14 u`, no methene exact). | NCERT Science Ch 4 |
| 64 | 4 | Nomenclature | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (bromoethane, methanal, propanone, propanoic acid exact). | NCERT Science Ch 4 |
| 65 | 4 | Chemical properties | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (combustion, `KMnO4` oxidation, `Ni` addition, sunlight substitution exact). | NCERT Science Ch 4 |
| 66 | 4 | Ethanol | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`Na` reaction, `443 K` conc. `H2SO4` dehydration exact). | NCERT Science Ch 4 |
| 67 | 4 | Ethanoic acid | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (glacial `290 K`, esterification, saponification, carbonate fizz exact). | NCERT Science Ch 4 |
| 68 | 4 | Soaps and detergents | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (micelle orientation, `Ca2+/Mg2+` scum, sulphonate detergents exact). | NCERT Science Ch 4 |
| 69 | 5 | Nutrition | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`6CO2+12H2O`, pepsin/HCl/mucus, bile emulsification, villi exact). | NCERT Science Ch 5 |
| 70 | 5 | Respiration | PASS+ | PASS | PASS | PASS | PASS+ | PASS | **PASS WITH IMPROVEMENTS** | Detailed path writes `3C Pyruvate` then `Pyruvate -> 6CO2 + 6H2O` (missing factor `2`: 1 pyruvate has 3C, **2** pyruvates yield `6CO2`). Clarify `2 Pyruvate`. | NCERT Science Ch 5 |
| 71 | 5 | Transport | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (double circulation, pulmonary artery/vein, xylem/phloem exact). | NCERT Science Ch 5 |
| 72 | 5 | Excretion | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`180 L/day` filtrate, selective reabsorption vs dialysis exact). | NCERT Science Ch 5 |
| 73 | 6 | Nervous system | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (synapse unidirectionality, cerebrum/cerebellum/medulla exact). | NCERT Science Ch 6 |
| 74 | 6 | Reflex actions | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (spinal reflex arc & notification path accurate). | NCERT Science Ch 6 |
| 75 | 6 | Hormones | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (auxin shaded side, iodine/thyroxine, insulin feedback exact). | NCERT Science Ch 6 |
| 76 | 7 | Asexual reproduction | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (Amoeba/Leishmania/Plasmodium, Bryophyllum, Rhizopus exact). | NCERT Science Ch 7 |
| 77 | 7 | Sexual reproduction | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (ovule->seed, ovary->fruit, oviduct fertilization, placenta exact). | NCERT Science Ch 7 |
| 78 | 7 | Reproductive health | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (STDs, condoms/pills/Copper-T/vasectomy/tubectomy exact). | NCERT Science Ch 7 |
| 79 | 8 | Mendel's laws | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Cross math (`600` tall, `200 tt`) exact, but legacy chapter title (`Heredity & Evolution`) & Formula 2 (`Inherited vs Acquired`) retain rationalized-deleted Evolution terminology. | NCERT Science Ch 8 (Rationalized) |
| 80 | 8 | Sex determination | FIX | PASS | PASS | FIX | PASS | PASS | **NEEDS CORRECTION** | **Chromosome count error:** Formula 1 states `Mother (22 + XX) x Father (22 + XY)` (=24) leading to `44 + XX / 44 + XY` (=46). Fix LHS to `(44 + XX)` / `(44 + XY)` or `(22 pairs + XX)`. | NCERT Science Ch 8 |
| 81 | 9 | Reflection | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`i=r=60°`, ray angle `120°`, plane `m=+1` exact). | NCERT Science Ch 9 |
| 82 | 9 | Refraction | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`v_glass=2.0e8 m/s`, `n=1.13`, optical vs mass density exact). | NCERT Science Ch 9 |
| 83 | 9 | Spherical mirrors and lenses | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`0<u<15 cm`, `f=-40 cm` concave verified). | NCERT Science Ch 9 |
| 84 | 9 | Mirror formula | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`v=-30 cm`; `v=+1.15 m` verified). | NCERT Science Ch 9 |
| 85 | 9 | Lens formula | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`u=-30 cm`; `v=+30 cm` verified). | NCERT Science Ch 9 |
| 86 | 9 | Magnification | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`v=-30, f=-7.5 cm`; `m=-2` verified). | NCERT Science Ch 9 |
| 87 | 10 | Defects of vision | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Concept itself accurate, though Ch 10 (`Human Eye & Vision`) omits *Prism refraction, Dispersion, Atmospheric refraction, Scattering* from NCERT Ch 10. | NCERT Science Ch 10 |
| 88 | 10 | Correction of vision defects | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | `-1.25 D` & `+3.0 D` calculations exact; shares Ch 10 chapter-level omission of prism/dispersion/scattering scope. | NCERT Science Ch 10 |
| 89 | 11 | Ohm's law | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`150 C`, `9.375e20`, `24 Ohm`, `1800 J` verified). | NCERT Science Ch 11 |
| 90 | 11 | Resistance | PASS | PASS | PASS | PASS | PASS | PASS+ | **PASS WITH IMPROVEMENTS** | `0.02 Ohm` & `24 Ohm` exact; bullet `"doubling diameter makes R -> R/4"` should clarify `at constant length` vs stretching `R/16`. | NCERT Science Ch 11 |
| 91 | 11 | Series circuits | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`R_s=24 Ohm, I=0.25 A, 5 V, 1 V` verified). | NCERT Science Ch 11 |
| 92 | 11 | Parallel circuits | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`2+(3||6)=4 Ohm`, `2||3||6=1 Ohm` verified). | NCERT Science Ch 11 |
| 93 | 11 | Heating effects of electric current | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`9.09 A > 5 A` blows fuse; `96 kWh -> Rs 288`; `25 W` at `110 V` verified). | NCERT Science Ch 11 |
| 94 | 12 | Magnetic fields | FIX | PASS | FIX | PASS | PASS | PASS | **NEEDS CORRECTION** | **Physics direction error (Ex 1):** East-to-West wire field given backwards (`below: North, above: South`). Correct: **Above: toward North; Below: toward South**. | NCERT Science Ch 12 Ex 12.1 |
| 95 | 12 | Electromagnets | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (solenoid uniform interior field, soft iron vs steel exact). | NCERT Science Ch 12 |
| 96 | 12 | Electric motor | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Fleming LHR (`electron moving right => Force downward`) & Domestic wiring exact/active, while DC Motor itself was deleted in rationalized NCERT Ch 12. Annotate DC motor part as enrichment. | NCERT Science Ch 12 (Rationalized) |
| 97 | 13 | Renewable sources | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Technically accurate (`~75% CH4`, `15 km/h` wind, `>=20°C` OTEC), but entire *Sources of Energy* chapter was deleted from rationalized NCERT. Mark `enrichment` or state-board note. | NCERT Rationalized Science (Deleted) |
| 98 | 13 | Non-renewable sources | PASS | PASS+ | PASS | PASS | PASS | PASS | **PASS WITH IMPROVEMENTS** | Technically accurate (`E=mc^2`, fission vs fusion), same rationalized NCERT deletion applies (*Sources of Energy*). | NCERT Rationalized Science (Deleted) |
| 99 | 14 | Ecosystems | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (`20,000 J -> 20 J -> 2 J`, 1% solar capture, `O3` / Montreal Protocol exact). | NCERT Science Ch 13 |
| 100 | 14 | Waste management | PASS | PASS | PASS | PASS | PASS | PASS | **PASS** | None (enzyme specificity, green/blue bins, reuse > recycle exact). | NCERT Science Ch 13 |

---

## 6. Confirmed Errors and Exact Proposed Corrections

### Error 1 — `MATH-10` Ch 13.1 (`Mean of grouped data`, `cbse_class10_maths_ch9_to_14.py` lines 456–462)
- **Defect:** Example 2 (`missing_freq_mean`) poses `"Intervals 0–10 (f=5), 10–20 (f=p), 20–30 (f=5) have Mean = 15. Find missing frequency p."` This gives `(150 + 15p) / (10 + p) = 15 => 150 + 15p = 150 + 15p`, which leaves `p` completely undetermined; Step 2 switches mid-solution to `0–10(3), 10–20(p), 20–30(7), Mean = 17` to produce `p = 10`.
- **Exact Proposed Correction (Phase 20B):** Update the problem prompt and steps consistently to:
  - `problem`: `"Intervals 0–10 (f=3), 10–20 (f=p), 20–30 (f=7) have Mean = 17. Find missing frequency p."`
  - `steps`: `["Class marks x_i = 5, 15, 25 -> sum(f*x) = 3(5) + 15p + 7(25) = 190 + 15p; sum(f) = 10 + p.", "17 = (190 + 15p) / (10 + p) => 170 + 17p = 190 + 15p => 2p = 20 => p = 10."]`
  - `solution`: `"p = 10"`

### Error 2 — `SCI-10` Ch 2.3 (`Everyday applications`, `cbse_class10_science_ch2_to_8.py` lines 81 & 92)
- **Defect:** Detailed text and Formula 1 label tooth-enamel calcium hydroxyapatite as `Ca3(PO4)2`. Tricalcium phosphate is `Ca3(PO4)2`, whereas calcium hydroxyapatite has formula `Ca10(PO4)6(OH)2` (or `Ca5(PO4)3(OH)`).
- **Exact Proposed Correction (Phase 20B):** Replace `"calcium hydroxyapatite Ca3(PO4)2 crystal"` and `"Calcium hydroxyapatite"` note with `"calcium hydroxyapatite (a crystalline form of calcium phosphate, Ca10(PO4)6(OH)2)"`.

### Error 3 — `SCI-10` Ch 8.2 (`Sex determination`, `cbse_class10_science_ch2_to_8.py` line 753)
- **Defect:** Formula 1 reads `"Mother (22 + XX) x Father (22 + XY)  ->  50% (44 + XX Female) + 50% (44 + XY Male)"`, omitting `"pairs"` on the LHS (`22 + 2 = 24` instead of `44 + 2 = 46`).
- **Exact Proposed Correction (Phase 20B):** Update expression to `"Mother (44 + XX) x Father (44 + XY)  ->  50% (44 + XX Female) + 50% (44 + XY Male)"` (or explicitly `"Mother (22 pairs + XX) x Father (22 pairs + XY)"`).

### Error 4 — `SCI-10` Ch 12.1 (`Magnetic fields`, `cbse_class10_science_ch9_to_14.py` lines 379–385)
- **Defect:** Worked Example 1 (`right_hand_thumb`) asks for the magnetic field directly below and directly above a horizontal overhead power line carrying current **East to West**, and answers `"Directly below: toward North; Directly above: toward South"`. Applying the Right-Hand Thumb Rule (`thumb West`, looking from East end toward West = clockwise rotation; vector `I x r` with `I = -i`) yields **Above the wire: toward North (`+j`)** and **Below the wire: toward South (`-j`)**, matching NCERT Science Ch 12 Example 12.1.
- **Exact Proposed Correction (Phase 20B):** Update steps and solution to:
  - `["Point right thumb West (direction of current). Looking from the East end toward West, field lines circle clockwise.", "Directly ABOVE the wire, fingers point South -> North (toward North).", "Directly BELOW the wire, fingers point North -> South (toward South)."]`
  - `solution`: `"Directly above: toward North; Directly below: toward South."`

---

## 7. Syllabus Coverage Gaps & Rationalization Alignment

1. **Missing Core Subtopics in PERC Science Chapter 10 (*The Human Eye and the Colourful World*):** Under PERC's Phase 19 chapter structure (`Human Eye & Vision`), only *Defects of vision* and *Correction of vision defects* are present. Official NCERT Class 10 Science Chapter 10 also covers **Refraction through a Glass Prism**, **Dispersion of White Light (VIBGYOR + Newton's inverted prism recombination + Rainbow)**, **Atmospheric Refraction (twinkling stars, advanced sunrise/delayed sunset)**, and **Scattering of Light (Tyndall effect, blue sky, reddish sunrise/sunset)**. Note: adding concepts changes chapter scope, so defer any chapter/concept additions cleanly if approved later.
2. **Rationalized-Deleted Topics Currently Marked `syllabus_status="active"`:** Unlike Maths Ch 1.4 (`Euclid's Division Lemma`), which is tagged `enrichment`, the following rationalized-deleted CBSE topics are currently marked `active`:
   - `MATH-10` Ch 7.4 (*Areas of similar triangles*) and Ch 7.5 (*proofs* of Pythagoras theorem & converse — applications remain active).
   - `MATH-10` Ch 13.6 (*Step-deviation method*).
   - `SCI-10` Ch 12.3 (DC *Electric motor* portion; *Fleming's Left-Hand Rule* & *Domestic circuits* inside the same concept remain active).
   - `SCI-10` Ch 13.1–13.2 (*Sources of Energy* — entire chapter deleted from rationalized NCERT).
   - `SCI-10` Ch 8 chapter title (`Heredity & Evolution` vs rationalized `Heredity`) and acquired-traits note.

---

## 8. Content Clarity and Student-Understandability Findings

- **Strengths:**
  - Simple explanations consistently use Class 10–level analogies (*root detector D*, *pizza slice vs crust*, *water pipe resistance*, *double-ended micelle bridge*) without introducing college calculus or university thermodynamics.
  - Worked examples follow explicit `Given -> Formula/Method -> Step-by-step arithmetic -> Unit-bearing Answer` structure.
  - Common mistakes target genuine Class 10 exam traps (`m = +3` vs `-3` for real images, inverting `1/R_p`, adding acid to water, `1` not prime, accepting `k = 0` in quadratic coefficient).
  - Read-only regex check across all 100 concepts confirmed **`0` raw LaTeX/backslash artifacts** (`\frac`, `\sqrt`, `$...$`), keeping text cleanly readable on Android.
- **Targeted Polish Items (among `PASS WITH IMPROVEMENTS`):**
  - `SCI-10` Ch 5.2 (*Respiration*): Show `2 Pyruvate` explicitly before `6CO2 + 6H2O` so students do not wonder why 3 carbons turn into 6.
  - `SCI-10` Ch 11.2 (*Resistance*): Add `"at same length"` to `"doubling diameter makes R -> R/4"` to prevent confusion with fixed-volume stretching (`R/16`).
  - `SCI-10` Ch 3.3 (*Ionic compounds*): Write `Mg2+ 2[:Cl:]^-` instead of `Mg2+ [:Cl:]2-`.
  - `SCI-10` Ch 1.4 & Ch 1.1: Align copper basic carbonate `CuCO3.Cu(OH)2` and rename the Methanol formula label.

---

## 9. Mobile Study Guide Compatibility Findings

Inspected `apps/mobile/src/screens/student/ConceptDetailScreen.tsx`, `apps/backend/app/services/curriculum_content_helpers.py`, `apps/backend/app/models/core.py`, and `apps/backend/app/schemas/academic.py`, plus executed an in-memory legacy compatibility script across empty, plain, bulleted, case-insensitive, and `None` payloads:

1. **Sequential 1→9 Order Verified:** `activeTab === 'learn'` (*Study Guide*) renders Sections 1–9 in exact order: Title, Simple Explanation, Detailed Explanation, Important Points, Worked Examples, Formulas & Definitions, Common Mistakes to Avoid, Quick Revision Notes, and CBSE Exam Preparation.
2. **Legacy & Empty-Section Resilience Verified:**
   - Empty/`""` `quick_revision_notes` cleanly parses to `[]` across all 4 arrays; `renderBulletCard` returns `null` (no empty card or crash), and the Quick Revision fallback displays `'No quick revision notes added yet.'`.
   - Legacy plain strings (`"Single plain revision note without headers."`) and unheaded bullet strings (`- Bullet one`) map cleanly into `quick_revision_bullets` (and legacy string items inside `formulas_definitions` normalize to `{ label: 'Key Point N', expression: item }`).
   - Empty `examples` or missing `steps` are safely guarded (`examples.length === 0`, `ex.steps && ex.steps.length > 0`).
3. **Long Text & Formula Wrapping:** Formulas use `<Text className="mt-1.5 rounded-lg bg-slate-50 p-2.5 font-mono text-xs font-semibold text-slate-900">` without `numberOfLines` clipping, wrapped inside `ScreenContainer` (`ScrollView`). Tab bar uses horizontal `ScrollView` to prevent crowding on narrow Android screens.
4. **One Minor UX Observation (`ConceptDetailScreen.tsx` line 326–335):** In legacy concepts containing raw text *without* headers (e.g., `"Single plain note"`), `parse_revision_sections` assigns unheaded lines to `quick_revision_bullets`, so the `revisionBullets.length > 0` branch handles them directly cleanly; if raw text consists solely of `"Important Points:\n..."` with no `"Quick Revision Notes:"` header, `revisionBullets` is `[]` and the fallback box at line 332 renders the full `quick_revision_notes` text—safe without crashing, though slightly redundant in that rare edge configuration.

---

## 10. Automated Validation Results

All validation checks were executed in read/build-only mode with zero edits to curriculum data:

| Check | Exact Command | Result |
|---|---|---|
| **Backend Automated Test Suite** | `Set-Location c:\Client\PERC\apps\backend; .\.venv\Scripts\pytest.exe -v` | **33 passed, 0 failed** (41.93s; includes Phase 1–20 regression, security, curriculum integrity, and `test_phase20_content_quality.py`) |
| **Admin Typecheck & Production Build** | `Set-Location c:\Client\PERC\apps\admin; npx tsc -b; if ($LASTEXITCODE -eq 0) { npm run build }` | **Passed** (`tsc -b` + `vite build`, `1637 modules transformed`, built in `19.50s`) |
| **Mobile Typecheck & Android Export** | `Set-Location c:\Client\PERC\apps\mobile; npm run typecheck; if ($LASTEXITCODE -eq 0) { $env:EXPO_NO_TELEMETRY='1'; npx expo export --platform android }` | **Passed** (`tsc --noEmit` exit 0; Android bundle `2725 modules`, `5.78 MB` `.hbc`, exported `dist`) |
| **Study Guide Legacy Parser Check** | Read-only Python verification of `parse_revision_sections` & `Concept` properties on empty, `None`, plain, unheaded bullets, and mixed-case headers | **Passed** (5/5 edge cases parsed cleanly without exception) |
| **Unrendered LaTeX Scan (100 Concepts)** | Read-only Python regex scan for `\\...` and `$` across all 100 concepts | **Passed** (`0` hits across all fields) |

---

**Audit Complete.** Awaiting approval before initiating Phase 20B to apply the 4 confirmed corrections and optional syllabus/clarity refinements.
