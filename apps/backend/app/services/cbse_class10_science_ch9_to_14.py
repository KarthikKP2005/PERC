"""Enhanced Phase 20 CBSE Class 10 Science content (Chapters 9 to 14)."""

from typing import Any, Dict, List

from app.services.curriculum_content_helpers import build_concept, build_example, build_formula


CBSE_CLASS_10_SCIENCE_CH9_TO_14: List[Dict[str, Any]] = [
    # Chapter 9: Light (Unit III: 12 marks)
    {
        "subject_name": "Science",
        "subject_code": "SCI-10",
        "description": "CBSE Class 10 Science",
        "chapter_number": 9,
        "chapter_title": "Light",
        "glimpse": "Unit III — Natural Phenomenon (12 marks). Study reflection, refraction, ray diagrams for spherical mirrors and lenses, formulas, magnification, and lens power.",
        "learning_objectives": [
            "Unit III — Natural Phenomenon (12 marks)",
            "Apply laws of reflection and Snell's law of refraction with New Cartesian sign convention.",
            "Draw image positions for concave/convex mirrors and lenses.",
            "Solve numericals using mirror formula, lens formula, magnification, and lens power P = 1/f.",
        ],
        "concepts": [
            build_concept(
                1,
                "Reflection",
                "Reflection is the bouncing back of light into the same medium after striking a polished mirror surface. The angle at which light arrives (from the perpendicular normal) always equals the angle at which it leaves.",
                "1. Laws of Reflection (valid for ALL mirrors—plane & spherical!):\n   - Law 1: Angle of incidence (i) equals angle of reflection (r).\n   - Law 2: Incident ray, reflected ray, and normal at the point of incidence all lie in the same plane.\n2. Plane Mirror Image Properties:\n   - Virtual and erect (cannot be captured on a screen).\n   - Same size as object (magnification m = +1).\n   - Image distance behind mirror = object distance in front.\n   - Laterally inverted (left appears right).",
                [
                    build_example(
                        "Normal vs Surface Grazing Angle Calculation",
                        "A light ray strikes a plane mirror making an angle of 30° with the mirror surface. Find angle of incidence, angle of reflection, and angle between incident and reflected rays.",
                        ["Given: angle with mirror surface = 30°.", "Normal is at 90° to mirror surface => angle i = 90° - 30° = 60°.", "By law of reflection, angle r = angle i = 60°; total deviation between rays = i + r = 120°."],
                        "angle i = 60°, angle r = 60°, angle between rays = 120°",
                        "reflection_normal_angle",
                    ),
                ],
                [
                    build_formula("rule", "Laws of Reflection", "angle i = angle r  (measured strictly from the NORMAL)", "Normal incidence (i = 0°) gives r = 0° (ray retraces its exact path)."),
                    build_formula("definition", "Plane Mirror Characteristics", "Virtual, erect, same size (m = +1), equal distance, laterally inverted", "Radius of curvature of a plane mirror is infinite (f = infinity)."),
                ],
                ["Angles i and r are ALWAYS measured from the NORMAL (perpendicular to surface), NEVER from the mirror surface itself!", "Laws of reflection hold on curved concave and convex mirrors too."],
                ["angle i = angle r for every reflecting surface.", "Incident ray, reflected ray, and normal share the same plane.", "Plane mirror image: virtual, erect, same size, laterally inverted.", "Plane mirror magnification m = +1 (always).", "Ray hitting perpendicular (i = 0°) bounces straight back (r = 0°)."],
                ["Reporting angle with mirror surface (30°) as angle of incidence instead of 90° - 30° = 60°.", "Thinking plane mirror images are real because you can see them."],
                ["1–2 mark MCQ/short question: Normal-angle trap or plane mirror m = +1 interpretation."],
            ),
            build_concept(
                2,
                "Refraction",
                "Refraction is the bending of light when it crosses obliquely from one transparent medium into another—like air into water or glass—because light travels at different speeds in different optical densities.",
                "1. Laws of Refraction:\n   - Incident ray, refracted ray, and normal lie in same plane.\n   - Snell's Law: sin(i) / sin(r) = constant = n21 (relative refractive index of medium 2 w.r.t medium 1).\n2. Speed Rule: Rarer -> Denser (slows down): bends TOWARD normal (r < i). Denser -> Rarer (speeds up): bends AWAY from normal (r > i).\n3. Absolute Refractive Index: n = c / v (where c = 3 x 10^8 m/s vacuum speed, v = speed in medium; dimensionless ratio!).\n4. Rectangular Glass Slab: Emergent ray exits parallel to incident ray (angle e = angle i), shifted sideways by lateral displacement.",
                [
                    build_example(
                        "Calculating Light Speed from Refractive Index",
                        "Refractive index of glass is 1.50 and water is 1.33. Given speed of light in vacuum c = 3 x 10^8 m/s, find speed in glass and relative n of glass w.r.t water.",
                        ["v_glass = c / n_glass = (3 x 10^8) / 1.50 = 2.0 x 10^8 m/s.", "n_(glass, water) = n_glass / n_water = 1.50 / 1.33 ≈ 1.13."],
                        "v_glass = 2.0 x 10^8 m/s; n_(glass w.r.t water) ≈ 1.13",
                        "snell_refractive_index",
                    ),
                ],
                [
                    build_formula("formula", "Snell's Law & Refractive Index", "sin i / sin r = n21 = n2 / n1 = v1 / v2  |  n = c / v", "c = 3 x 10^8 m/s; refractive index n has NO units."),
                    build_formula("rule", "Direction of Bending", "Rarer -> Denser: Toward normal | Denser -> Rarer: Away from normal | Normal (i=0°): Undeviated", "Optical density != mass density (kerosene is lighter than water yet optically denser: n=1.44 > 1.33!)."),
                ],
                ["Optical density is measured by refractive index n, NOT mass density (turpentine/kerosene float on water yet bend light more!).", "Refractive index has NO units because it is a ratio of two speeds (m/s ÷ m/s)."],
                ["Refraction occurs due to change in light speed across media.", "Snell's law: sin i / sin r = n21 = v1 / v2.", "Absolute n = c / v (>= 1; diamond highest at 2.42).", "Rarer->Denser bends toward normal; Denser->Rarer bends away.", "Glass slab makes emergent ray parallel to incident ray (lateral shift)."],
                ["Adding units like m/s to refractive index n (n is dimensionless!).", "Assuming higher mass density always means higher refractive index."],
                ["2–3 mark regular: Compute light speed in glass/diamond from c = 3 x 10^8 m/s or trace glass-slab refraction."],
            ),
            build_concept(
                3,
                "Spherical mirrors and lenses",
                "Curved mirrors reflect light using shiny inner/outer bowls, while glass lenses refract light through two curved faces—converging parallel sunbeams to a sharp focus F or spreading them outward.",
                "1. Spherical Mirrors (f = R / 2 for small aperture):\n   - Concave (Converging): Forms real inverted images everywhere EXCEPT when object is between P and F (virtual, erect, magnified—used by dentists, shaving mirrors, torches/car headlights at F).\n   - Convex (Diverging): ALWAYS forms virtual, erect, diminished image behind mirror with huge wide field of view (car rear-view wing mirrors!).\n2. Spherical Lenses:\n   - Convex (Converging, +f): Forms real inverted images EXCEPT object between O and F1 (magnifying glass -> virtual, erect, magnified).\n   - Concave (Diverging, -f): ALWAYS forms virtual, erect, diminished image on same side.\n3. Power of Lens: P = 1 / f(in metres) [Unit: Dioptre D]; in combinations, P_net = P1 + P2.",
                [
                    build_example(
                        "Concave Mirror Dental Usage & Lens Power Calculation",
                        "(i) Where should an object sit before a concave mirror of f = 15 cm to get an erect image? (ii) Find focal length and nature of a lens of power -2.5 D.",
                        ["(i) Concave mirror makes erect image ONLY when object is strictly between P and F (0 < distance < 15 cm).", "(ii) f = 1 / P = 1 / (-2.5) = -0.40 m = -40 cm (negative -> Concave/diverging lens)."],
                        "(i) < 15 cm from pole | (ii) Concave lens of f = -40 cm",
                        "mirror_lens_power",
                    ),
                ],
                [
                    build_formula("formula", "Radius-Focus & Lens Power", "R = 2f  |  P = 1 / f(in metres)  [Unit: Dioptre D = m^-1]", "Convex lens: P > 0 (+); Concave lens: P < 0 (-)."),
                    build_formula("rule", "Always-Virtual Diverging Pair", "Convex Mirror & Concave Lens ALWAYS form Virtual, Erect, Diminished images", "Magnification 0 < m < +1 always for both."),
                ],
                ["Convert focal length from cm to METRES (or use P = 100 / f_cm) before computing Dioptres!", "Notice the symmetry: Concave MIRROR behaves like Convex LENS (converging), while Convex MIRROR behaves like Concave LENS (diverging)."],
                ["R = 2f for spherical mirrors.", "Concave mirror & Convex lens converge rays (make real images + 1 virtual magnified case).", "Convex mirror & Concave lens diverge rays (ALWAYS virtual, erect, diminished).", "Convex mirror gives wide rear-view field.", "Lens power P = 1/f(m) in Dioptres (D); P_total = P1 + P2."],
                ["Plugging f in cm into P = 1/f (e.g. writing 1/20 = 0.05 D instead of 100/20 = 5 D!).", "Confusing concave mirror (converging) with concave lens (diverging)."],
                ["3-mark ray diagrams: Concave mirror object between P & F, or convex lens object at 2F1 / between F1 & 2F1."],
            ),
            build_concept(
                4,
                "Mirror formula",
                "The mirror formula 1/f = 1/v + 1/u connects focal length, image distance, and object distance cleanly—provided you follow the New Cartesian sign convention consistently with + and - signs.",
                "1. New Cartesian Sign Convention (Origin at Pole P):\n   - Light comes from left -> object distance u is ALWAYS negative (u < 0).\n   - Concave mirror: f < 0; Convex mirror: f > 0.\n   - Real image (in front, left): v < 0; Virtual image (behind, right): v > 0.\n2. Formula: 1/f = 1/v + 1/u (note the PLUS sign!).\n3. Solving Strategy: Write given u, f with explicit signs BEFORE substituting; keep unknown v/u as symbol without forcing a sign until solved.",
                [
                    build_example(
                        "Concave Mirror Image Position & Convex Rear-View Mirror",
                        "(a) Needle at 15 cm in front of concave mirror of f = 10 cm: find v. (b) Convex mirror has R = 3.0 m, bus at 5.0 m: find image position v.",
                        ["(a) u = -15 cm, f = -10 cm. 1/v = 1/f - 1/u = -1/10 - (-1/15) = -1/30 => v = -30 cm (real, inverted, in front).", "(b) Convex: f = +1.5 m, u = -5.0 m. 1/v = 1/1.5 + 1/5 = 2/3 + 1/5 = 13/15 => v = +15/13 ≈ +1.15 m (virtual, behind mirror)."],
                        "(a) v = -30 cm (real) | (b) v = +1.15 m (virtual)",
                        "mirror_formula_nums",
                    ),
                ],
                [
                    build_formula("formula", "Mirror Formula", "1/f = 1/v + 1/u", "u < 0 always; Concave f < 0; Convex f > 0; Real v < 0; Virtual v > 0."),
                    build_formula("rule", "Pole Origin Sign Rule", "Left of pole (-), Right of pole (+); Above axis (+), Below axis (-)", "Measured parallel to principal axis from pole P."),
                ],
                ["Only substitute signs for KNOWN quantities—never guess a sign for the unknown variable being solved!", "Convex mirror ALWAYS yields positive v strictly less than f (0 < v < f)."],
                ["Mirror formula has PLUS: 1/f = 1/v + 1/u.", "u is ALWAYS negative.", "Concave mirror f is negative; Convex mirror f is positive.", "Real mirror images form in front (v < 0); virtual form behind (v > 0).", "Check sanity against ray diagram positions!"],
                ["Using positive f for concave mirror or negative f for convex mirror.", "Writing mirror formula with minus sign (1/v - 1/u is LENS formula!)."],
                ["3–5 mark CBSE numerical staple: Concave mirror flame/candle at 25–30 cm (find screen distance v) and convex bus rear-view mirror."],
            ),
            build_concept(
                5,
                "Lens formula",
                "The thin lens formula 1/f = 1/v - 1/u looks almost identical to the mirror formula except for a critical MINUS sign—because lenses transmit light through to the far side instead of bouncing it back.",
                "1. Sign Convention (Origin at Optical Centre O):\n   - Object on left -> u < 0 always.\n   - Convex (converging) lens: f > 0; Concave (diverging) lens: f < 0.\n   - Real image (on right/far side): v > 0; Virtual image (on left/same side): v < 0.\n2. Formula: 1/f = 1/v - 1/u.\n3. Common Rearrangements: 1/v = 1/f + 1/u; 1/u = 1/v - 1/f.",
                [
                    build_example(
                        "Concave Lens & Convex Lens Image Numericals",
                        "(a) Concave lens of f = 15 cm forms image at 10 cm from lens: find object distance u. (b) Convex lens of f = 10 cm has object at 15 cm: find v.",
                        ["(a) Concave ALWAYS gives virtual image on same side -> f = -15 cm, v = -10 cm. 1/u = 1/v - 1/f = -1/10 - (-1/15) = -1/30 => u = -30 cm.", "(b) Convex: f = +10 cm, u = -15 cm. 1/v = 1/10 + (-1/15) = 1/30 => v = +30 cm (real, on other side)."],
                        "(a) u = -30 cm | (b) v = +30 cm",
                        "lens_formula_nums",
                    ),
                ],
                [
                    build_formula("formula", "Thin Lens Formula", "1/f = 1/v - 1/u", "Convex f > 0, Concave f < 0, u < 0; Real v > 0, Virtual v < 0."),
                    build_formula("rule", "Mirror vs Lens Sign Contrast", "Mirror: 1/v + 1/u = 1/f | Lens: 1/v - 1/u = 1/f", "In concave lens questions, remember v MUST be substituted negative!"),
                ],
                ["A concave lens ONLY ever forms a virtual image on the same side as the object—so v MUST be negative when given as a distance!", "Notice real image has v < 0 for mirrors, vs v > 0 for lenses."],
                ["Lens formula uses MINUS: 1/f = 1/v - 1/u.", "Convex lens f is positive (+); Concave lens f is negative (-).", "u is always negative.", "Real lens image forms on opposite side (v > 0); virtual on same side (v < 0).", "Calculate u = -30 cm cleanly for concave lens problems."],
                ["Using +1/u instead of -1/u in lens formula.", "Forgetting negative sign on v = -10 cm for concave lens virtual image."],
                ["3–5 mark CBSE numerical standard: Concave lens finding u (f=15, v=10 -> u=-30 cm) + ray diagram."],
            ),
            build_concept(
                6,
                "Magnification",
                "Magnification m tells two things at once: its numerical size |m| compares image height to object height, while its + or - sign tells instantly whether the image is erect (virtual) or inverted (real).",
                "1. Definition: m = h' / h (image height h' divided by object height h; unitless).\n2. Distance Form (Watch the sign flip!):\n   - Mirror Magnification: m = h' / h = -v / u.\n   - Lens Magnification: m = h' / h = +v / u.\n3. Interpreting m:\n   - Sign: m < 0 => Real & Inverted (h' < 0); m > 0 => Virtual & Erect (h' > 0).\n   - Size: |m| > 1 magnified; |m| = 1 same size; |m| < 1 diminished.",
                [
                    build_example(
                        "Mirror & Lens Magnification Numericals",
                        "(a) A concave mirror produces a 3x magnified REAL image of object at 10 cm. Find v and f. (b) Find m for convex lens with u = -15 cm, v = +30 cm.",
                        ["(a) 'Real' => m = -3 (not +3!). Mirror m = -v/u => -3 = -v/(-10) => v = -30 cm. Mirror 1/f = -1/30 - 1/10 = -4/30 => f = -7.5 cm.", "(b) Lens m = +v/u = +30 / (-15) = -2 (real, inverted, 2x size)."],
                        "(a) v = -30 cm, f = -7.5 cm | (b) m = -2",
                        "magnification_real_virtual",
                    ),
                ],
                [
                    build_formula("formula", "Mirror vs Lens Magnification", "Mirror: m = h'/h = -v/u  |  Lens: m = h'/h = +v/u", "m has NO units. Always translate 'real magnified 3x' as m = -3!"),
                    build_formula("rule", "Diagnostic Table from m", "m = -1 (real, same size) | m = +1 (plane mirror) | 0 < m < +1 (convex mirror / concave lens)", "Negative m = Real & Inverted; Positive m = Virtual & Erect."),
                ],
                ["Phrase '3 times magnified REAL image' means m = -3, whereas '3 times magnified VIRTUAL image' means m = +3!", "Two different object positions in concave mirror / convex lens produce |m| = 3: one real (m = -3), one virtual (m = +3)."],
                ["m = h'/h (no units).", "Mirror uses m = -v/u; Lens uses m = +v/u.", "Negative m -> real & inverted; Positive m -> virtual & erect.", "|m| > 1 enlarged, = 1 same size, < 1 diminished.", "m = +1 identifies plane mirror; +0.5 identifies convex mirror / concave lens."],
                ["Substituting m = +3 for a real image instead of m = -3.", "Using -v/u for a lens or +v/u for a mirror."],
                ["3-mark classic: Concave mirror produces 3x magnified real image—find image position and focal length."],
            ),
        ],
    },
    # Chapter 10: Human Eye & Vision (Unit III: 12 marks)
    {
        "subject_name": "Science",
        "subject_code": "SCI-10",
        "description": "CBSE Class 10 Science",
        "chapter_number": 10,
        "chapter_title": "Human Eye & Vision",
        "glimpse": "Unit III — Natural Phenomenon (12 marks). Understand eye accommodation, defects of vision (myopia, hypermetropia, presbyopia), and corrective lenses.",
        "learning_objectives": [
            "Unit III — Natural Phenomenon (12 marks)",
            "Describe crystalline lens accommodation (near point 25 cm, far point infinity).",
            "Diagnose myopia, hypermetropia, and presbyopia and prescribe concave, convex, or bifocal lenses.",
        ],
        "concepts": [
            build_concept(
                1,
                "Defects of vision",
                "A healthy eye adjusts its flexible lens thickness using ciliary muscles to focus from 25 cm out to infinity. When the eyeball grows too long/short or the lens stiffens with age, images miss the retina and blur.",
                "1. Power of Accommodation: Ciliary muscles contract (lens thick, shorter f) for near objects, relax (lens thin, longer f) for distant objects. Normal range: Near point (least distance of distinct vision) = 25 cm; Far point = infinity.\n2. Myopia (Near-sightedness): Can see near clearly, distant objects blurry. Image of distant object forms IN FRONT OF retina. Causes: (i) excessive curvature of eye lens, (ii) elongation of eyeball. Far point < infinity.\n3. Hypermetropia (Far-sightedness): Can see distant clearly, nearby blurry. Image of nearby object forms BEHIND retina. Causes: (i) focal length of eye lens too long, (ii) eyeball too small. Near point > 25 cm.\n4. Presbyopia: Aging weakens ciliary muscles and reduces lens flexibility, raising near point (and sometimes co-occurring with myopia).",
                [
                    build_example(
                        "Diagnosing Student Classroom Vision Defect",
                        "A student sitting in the back row cannot read the blackboard clearly, though she reads her textbook easily. Name the defect, image position, and two causes.",
                        ["Can see near cleanly, cannot see far -> Myopia (near-sightedness).", "Image of blackboard forms in front of retina.", "Two causes: (1) excessive curvature of eye lens, (2) elongation of eyeball."],
                        "Myopia; image forms in front of retina due to high lens curvature or elongated eyeball.",
                        "myopia_diagnosis",
                    ),
                ],
                [
                    build_formula("definition", "Normal Eye Limits", "Near Point = 25 cm  |  Far Point = Infinity", "Power of accommodation = ability of eye lens to adjust focal length."),
                    build_formula("rule", "Defect Image Positions", "Myopia: image IN FRONT of retina | Hypermetropia: image BEHIND retina", "Cataract = milky/cloudy eye lens protein layer (treated surgically, not by spectacles)."),
                ],
                ["Iris controls pupil size (amount of light entering eye); Retina holds light-sensitive rods & cones sending signals via optic nerve.", "Presbyopia is caused by aging ciliary muscles & rigid lens, NOT eyeball elongation."],
                ["Normal eye focuses from 25 cm (near point) to infinity (far point).", "Ciliary muscles contract for near vision (lens thickens, f decreases).", "Myopia: distant objects blurry, image BEFORE retina.", "Hypermetropia: near objects blurry, image BEHIND retina.", "Presbyopia: age-related loss of accommodation."],
                ["Saying myopia means cannot see near objects (myopia = near-sighted = sees NEAR clearly, blurs FAR!).", "Thinking eye ciliary muscles contract when looking at infinity (they RELAX at infinity!)."],
                ["3-mark regular: Draw myopia/hypermetropia ray diagrams showing image before/behind retina."],
            ),
            build_concept(
                2,
                "Correction of vision defects",
                "Corrective spectacle lenses pre-bend incoming light just enough so the eye's own lens places the sharp image right back onto the retina—diverging concave lenses fix myopia while converging convex lenses fix hypermetropia.",
                "1. Myopia Correction (Concave / Diverging Lens):\n   - Moves parallel rays from infinity (u = -infinity) to appear coming from person's far point (v = -D).\n   - Using lens formula: 1/f = 1/(-D) - 1/(-infinity) => f = -D (negative focal length & negative Power!).\n2. Hypermetropia Correction (Convex / Converging Lens):\n   - Maps normal reading distance (u = -25 cm) to person's shifted near point (v = -N).\n   - Lens formula: 1/f = 1/(-N) - 1/(-25) => positive f & positive Power!\n3. Presbyopia Correction: Bifocal lenses—upper concave portion for distant vision, lower convex portion for near reading.",
                [
                    build_example(
                        "Prescribing Power for Myopia & Hypermetropia",
                        "(a) Far point of a myopic person is 80 cm. Find lens power needed. (b) Near point of a hypermetropic eye is 1 m. Find power needed to read at 25 cm.",
                        ["(a) Myopia: u = -infinity, v = -80 cm => f = -80 cm = -0.80 m. P = 1 / (-0.80) = -1.25 D (Concave).", "(b) Hypermetropia: u = -25 cm = -0.25 m, v = -1 m. 1/f = 1/(-1) - 1/(-0.25) = -1 + 4 = +3 m^-1 => P = +3.0 D (Convex)."],
                        "(a) Concave lens, P = -1.25 D | (b) Convex lens, P = +3.0 D",
                        "corrective_lenses_num",
                    ),
                ],
                [
                    build_formula("formula", "Myopia & Hypermetropia Lens Calculations", "Myopia: f = -FarPoint (u=-inf, v=-D) | Hypermetropia: u=-25 cm, v=-NearPoint", "Convert f to metres before computing P = 1 / f in Dioptres (D)!"),
                    build_formula("rule", "Bifocal Layout", "Top = Concave (Distance) | Bottom = Convex (Near Reading)", "Used when presbyopia occurs alongside myopia/hypermetropia."),
                ],
                ["Check sign: Myopia prescription ALWAYS has negative D; Hypermetropia prescription ALWAYS has positive D!", "In hypermetropia numericals, ALWAYS take u = -25 cm (normal least distance of distinct vision) and v = -(patient's near point)."],
                ["Myopia -> Concave lens (negative f and negative P).", "Hypermetropia -> Convex lens (positive f and positive P).", "Presbyopia -> Bifocal lens (concave top, convex bottom).", "In myopia: f = -D (far point distance).", "In hypermetropia: u = -25 cm, v = -N (near point distance)."],
                ["Swapping concave/convex corrections (Remember: Myopia uses Concave, Hypermetropia uses Convex).", "Substituting +25 cm or +80 cm instead of negative u and v into lens formula."],
                ["3–5 mark NCERT numerical: Calculate lens power for far point 80 cm (-1.25 D) or near point 1 m (+3.0 D) with ray diagrams."],
            ),
        ],
    },
    # Chapter 11: Electricity (Unit IV: 13 marks)
    {
        "subject_name": "Science",
        "subject_code": "SCI-10",
        "description": "CBSE Class 10 Science",
        "chapter_number": 11,
        "chapter_title": "Electricity",
        "glimpse": "Unit IV — Effects of Current (13 marks). Study charge, current, potential difference, Ohm's law, resistance, series/parallel circuits, and Joule heating/electric power.",
        "learning_objectives": [
            "Unit IV — Effects of Current (13 marks)",
            "Apply I = Q/t, V = W/Q, Ohm's law V = IR, and R = rho*L/A.",
            "Compute equivalent resistance in series and parallel circuits.",
            "Use Joule heating H = I^2Rt and power formulas P = VI = I^2R = V^2/R.",
        ],
        "concepts": [
            build_concept(
                1,
                "Ohm's law",
                "Ohm's law reveals a clean linear partnership in metallic wires: double the voltage push V across a resistor at constant temperature, and the electric current I doubles proportionally (V = IR).",
                "1. Charge & Current: Quantization Q = n*e (e = 1.6 x 10^-19 C; 1 C = 6.25 x 10^18 electrons). Current I = Q / t (SI unit Ampere A = C/s; measured by low-R Ammeter in SERIES). Conventional current flows + to - (opposite electrons).\n2. Potential Difference: V = W / Q (SI unit Volt V = J/C; measured by high-R Voltmeter in PARALLEL).\n3. Ohm's Law: At constant temperature, potential difference V across metallic wire ends is directly proportional to current I: V = I * R (R in Ohms Ω = V/A; Rheostat varies resistance to regulate current).",
                [
                    build_example(
                        "Charge, Work & Ohm's Law Numerical",
                        "A potential difference of 12 V drives 0.5 A current through a lamp for 5 minutes. Find total charge, electrons passed, lamp resistance, and work done.",
                        ["Time t = 5 x 60 = 300 s.", "Charge Q = I x t = 0.5 x 300 = 150 C.", "Electrons n = Q / e = 150 / (1.6 x 10^-19) = 9.375 x 10^20 electrons.", "Resistance R = V / I = 12 / 0.5 = 24 Ohm; Work W = V x Q = 12 x 150 = 1800 J."],
                        "Q = 150 C, n = 9.375x10^20, R = 24 Ohm, W = 1800 J",
                        "ohms_law_charge_work",
                    ),
                ],
                [
                    build_formula("formula", "Current, Voltage & Ohm's Law", "I = Q / t [A]  |  V = W / Q [V]  |  V = I * R [Ohm]", "Ohm's law requires constant physical conditions (temperature)!"),
                    build_formula("rule", "Meter Connections", "Ammeter: Series (very low R) | Voltmeter: Parallel (very high R)", "Slope of V (y-axis) vs I (x-axis) graph gives R; slope of I vs V gives 1/R!"),
                ],
                ["Check graph axes carefully! If V is on y-axis and I on x-axis, steeper slope = HIGHER resistance; if I is on y-axis, steeper slope = LOWER resistance.", "1 C holds ~6 x 10^18 electrons (6.25 x 10^18)."],
                ["1 A = 1 C/s; 1 V = 1 J/C; 1 Ohm = 1 V/A.", "Q = n*e where e = 1.6 x 10^-19 C.", "Ohm's Law: V = I*R at constant temperature.", "Ammeter goes in series; Voltmeter goes in parallel.", "Conventional current moves opposite to electron flow."],
                ["Connecting ammeter in parallel (causes short-circuit) or voltmeter in series.", "Forgetting to convert minutes into seconds in Q = I*t."],
                ["3-mark regular: Interpret V-I vs I-V graph slope or state Ohm's law + draw verification circuit diagram."],
            ),
            build_concept(
                2,
                "Resistance",
                "Resistance is a wire's opposition to moving charges—think of a narrow, long pipe slowing water down. Material resistivity rho stays fixed for a substance, while geometry (length L and area A) scales resistance R = rho*L/A.",
                "1. Four Factors Affecting R: (i) Length (R ∝ L), (ii) Cross-sectional Area (R ∝ 1/A), (iii) Nature of material (resistivity rho), (iv) Temperature.\n2. Formula: R = rho * (L / A), where rho is electrical resistivity [SI unit: Ohm-metre, Ω·m].\n3. Material Comparison:\n   - Conductors (Ag, Cu, Al): very low rho (~10^-8 Ω·m) -> connecting wires.\n   - Alloys (Nichrome, Manganin, Constantan): higher rho than constituent metals AND don't burn/oxidize at high heat -> heating elements.\n   - Insulators (Glass, rubber): huge rho (10^10–10^17 Ω·m).\n4. Wire Stretching Trap: Stretching wire to n times length keeps volume (L*A) constant, dividing area by n -> new R' = n^2 * R!",
                [
                    build_example(
                        "Wire Resistivity & Stretching Numerical",
                        "(a) Copper wire of length 2 m and cross-section 1.7x10^-6 m^2 has rho = 1.7x10^-8 Ohm-m: find R. (b) A 6 Ohm wire is stretched to double its length: find new R.",
                        ["(a) R = rho * L / A = (1.7x10^-8 * 2) / (1.7x10^-6) = 0.02 Ohm.", "(b) Stretched to L' = 2L => constant volume makes A' = A/2 => R' = rho(2L)/(A/2) = 4R = 4 x 6 = 24 Ohm."],
                        "(a) 0.02 Ohm | (b) 24 Ohm",
                        "resistivity_stretch",
                    ),
                ],
                [
                    build_formula("formula", "Resistance & Resistivity", "R = rho * (L / A)  [R in Ohm; rho in Ohm-m; A = pi*r^2]", "Resistivity rho depends ONLY on material & temperature, NEVER on length/thickness!"),
                    build_formula("formula", "Stretched Wire Rule", "Stretched to n*L (constant volume) => R_new = n^2 * R_old", "If folded in half instead, L' = L/2 and A' = 2A => R_new = R_old / 4."),
                ],
                ["Cutting a wire in half changes its RESISTANCE R, while its RESISTIVITY rho stays completely unchanged!", "Alloys are used in toasters/irons instead of pure metals because alloys have higher rho and do not oxidize readily at red heat."],
                ["R = rho * L / A; longer/thinner wire -> higher R.", "SI unit of resistivity rho is Ohm-metre (Ω·m).", "Resistivity rho depends ONLY on material and temperature.", "Stretching wire to n*L gives R' = n^2 * R; doubling diameter makes R -> R/4.", "Alloys (nichrome) used in heaters due to high rho & oxidation resistance."],
                ["Saying doubling length doubles resistivity rho (rho never depends on length!).", "Writing R' = 2R when a wire is stretched to double length (forgetting A also halves -> 4R!)."],
                ["3-mark CBSE trap: 'If a wire of 4 Ohm is stretched/doubled on itself, find new R and whether rho changes'."],
            ),
            build_concept(
                3,
                "Series circuits",
                "In a series circuit, components are chained along a single loop so the exact same current must pass through every resistor while the battery's total voltage divides across them.",
                "1. Rules for Resistors R1, R2, R3 in Series:\n   - Current I is IDENTICAL through every resistor.\n   - Total potential difference splits: V = V1 + V2 + V3.\n   - Equivalent Resistance: R_s = R1 + R2 + R3 (always GREATER than the largest single resistor!).\n   - Voltage split is proportional to R: V_i = I * R_i.\n2. Domestic Disadvantages: Single switch controls everything; if one bulb fuses the whole loop goes dark; appliances with different current needs (e.g. bulb vs geyser) cannot share one current.",
                [
                    build_example(
                        "Series Bulb + Conductor Total Resistance & Drops",
                        "An electric lamp of 20 Ohm and a conductor of 4 Ohm are connected in series to a 6 V battery. Find total R, circuit current, and voltage across each.",
                        ["R_s = 20 + 4 = 24 Ohm.", "I = V / R_s = 6 / 24 = 0.25 A.", "V_lamp = 0.25 x 20 = 5 V; V_conductor = 0.25 x 4 = 1 V (Check: 5 + 1 = 6 V)."],
                        "R_s = 24 Ohm, I = 0.25 A, V_lamp = 5 V, V_cond = 1 V",
                        "series_lamp_circuit",
                    ),
                ],
                [
                    build_formula("formula", "Series Equivalent Resistance", "R_s = R1 + R2 + ... + R_n  (I same, V = V1 + V2 + ...)", "R_s > max(R_i)."),
                    build_formula("rule", "Why Homes Avoid Series Wiring", "Single failure breaks loop | Same I everywhere | V splits below rated 220 V", "Series is used mainly in decorative fairy lights or protective fuses."),
                ],
                ["Larger resistor gets larger voltage drop in series (since I is equal, V = I*R).", "Check your individual voltage drops V1 + V2 + ... = V_battery!"],
                ["Same current I passes through all series components.", "V_total = V1 + V2 + V3 (bigger R drops bigger V).", "R_s = R1 + R2 + R3 (increases total resistance).", "Break anywhere stops entire series circuit.", "Unsuitable for household appliances."],
                ["Assuming voltage stays the same across series resistors (current stays same, voltage divides!).", "Connecting household bulb and heater in series."],
                ["2–3 mark NCERT classic: 20 Ohm lamp + 4 Ohm conductor across 6 V battery."],
            ),
            build_concept(
                4,
                "Parallel circuits",
                "In a parallel circuit, every device connects directly across the main supply rails—receiving full operating voltage, drawing only the current it needs, and working independently via its own switch.",
                "1. Rules for Resistors R1, R2, R3 in Parallel:\n   - Potential difference V is IDENTICAL across every branch.\n   - Main current splits: I = I1 + I2 + I3 (smaller resistance branch draws larger current!).\n   - Equivalent Resistance: 1/R_p = 1/R1 + 1/R2 + 1/R3 (R_p is always SMALLER than the smallest individual resistor!).\n2. Two-Resistor Shortcut: R_p = (R1 * R2) / (R1 + R2); n equal resistors R in parallel -> R_p = R / n.\n3. Domestic Advantage: Every appliance gets full 220 V, has independent ON/OFF control, draws its own rated current, and lowers net resistance.",
                [
                    build_example(
                        "Parallel Combination vs Combining 2, 3, 6 Ohm",
                        "How can three resistors 2 Ohm, 3 Ohm, and 6 Ohm be connected to yield total resistance (a) 4 Ohm and (b) 1 Ohm?",
                        ["(a) Put 3 Ohm and 6 Ohm in parallel: R_p = (3*6)/(3+6) = 2 Ohm; put that in series with 2 Ohm -> 2 + 2 = 4 Ohm.", "(b) Connect all three in parallel: 1/R = 1/2 + 1/3 + 1/6 = 6/6 = 1 => R = 1 Ohm."],
                        "(a) 2 Ohm in series with (3 || 6) -> 4 Ohm | (b) All three in parallel -> 1 Ohm",
                        "parallel_236_ohm",
                    ),
                ],
                [
                    build_formula("formula", "Parallel Equivalent Resistance", "1/R_p = 1/R1 + 1/R2 + ...  |  Two resistors: R_p = (R1*R2)/(R1 + R2)", "CRITICAL: Remember to take RECIPROCAL of 1/R_p at the end!"),
                    build_formula("rule", "Equal Resistors Count", "n equal resistors R in parallel => R_p = R / n | in series => R_s = n * R", "Ratio R_s / R_p = n^2."),
                ],
                ["The #1 parallel mistake is writing 1/R_p = 5/6 and reporting 5/6 Ohm instead of flipping to R_p = 6/5 = 1.2 Ohm!", "Check sanity: R_p MUST be smaller than the smallest resistor in the parallel group."],
                ["Voltage V is identical across parallel branches; current I splits.", "1/R_p = 1/R1 + 1/R2 + 1/R3 (flip fraction at end!).", "R_p is always smaller than the smallest branch resistor.", "n equal resistors in parallel give R / n.", "Household circuits use parallel wiring for independent switches and full 220 V."],
                ["Forgetting to invert 1/R_p to get R_p.", "Applying series rule R1 + R2 when resistors share both endpoints."],
                ["3–5 mark CBSE staple: Mixed series+parallel circuit diagram finding net R, total I, and current per branch."],
            ),
            build_concept(
                5,
                "Heating effects of electric current",
                "Whenever current pushes through resistance, electrical energy converts into heat H = I^2*R*t—powering electric irons and toaster coils, lighting thin tungsten filaments, and melting protective fuse wires during dangerous surges.",
                "1. Joule's Law of Heating: H = I^2 * R * t = V * I * t = (V^2 / R) * t [Unit: Joule J]. Heat is proportional to I^2, R, and time t.\n2. Applications:\n   - Heating elements (iron, geyser, toaster): high-resistance Nichrome coils glow hot without oxidizing.\n   - Incandescent bulb: thin high-melting-point Tungsten filament (3380°C) sealed with chemically inert Nitrogen/Argon gas to prolong filament life.\n   - Electric Fuse: Short piece of low-melting-point alloy (Pb-Sn / Cu-Sn) connected in SERIES in the live wire; melts and breaks circuit if current exceeds rated limit (e.g. 1A, 2A, 5A, 15A).\n3. Electric Power & Energy: P = W/t = V*I = I^2*R = V^2/R [Watt W]. Commercial Energy (1 unit) = 1 kWh = 1000 W x 3600 s = 3.6 x 10^6 Joules.",
                [
                    build_example(
                        "Fuse Selection & Household Electricity Bill",
                        "(a) A 2 kW electric oven runs on 220 V in a circuit rated 5 A. Will it blow the fuse? (b) A 400 W fridge runs 8 h/day for 30 days at Rs 3/kWh: find cost.",
                        ["(a) Operating current I = P / V = 2000 / 220 = 9.09 A > 5 A rating -> YES, fuse melts and breaks circuit!", "(b) Energy = 0.4 kW x 8 h x 30 = 96 kWh (units). Cost = 96 x 3 = Rs 288."],
                        "(a) Draws 9.09 A > 5 A, so fuse melts | (b) 96 kWh, Cost = Rs 288",
                        "fuse_and_kwh_bill",
                    ),
                ],
                [
                    build_formula("formula", "Joule Heating & Electric Power", "H = I^2 * R * t [J]  |  P = V * I = I^2 * R = V^2 / R [W]", "1 kWh (1 commercial unit) = 3.6 x 10^6 J."),
                    build_formula("formula", "Bulb / Appliance Resistance Rating", "R = V_rated^2 / P_rated", "Resistance of a rated 220 V, 100 W bulb stays fixed at R = 484 Ohm even on 110 V!"),
                ],
                ["A 220 V, 100 W bulb operated on 110 V does NOT use 50 W—its R stays 484 Ohm so P = V^2/R = 110^2/484 = 25 W (1/4 power)! ", "In series circuits, higher R gets more heat (I^2R); in parallel circuits, lower R gets more heat (V^2/R)."],
                ["Joule's Law: H = I^2*R*t.", "Tungsten (m.p. 3380°C) in N2/Ar gas used for bulb filaments.", "Electric fuse (low m.p., series on live wire) protects against short-circuit/overload.", "Power P = VI = I^2R = V^2/R (SI unit Watt).", "1 kWh = 3.6 x 10^6 J."],
                ["Assuming rated power halves (50 W) instead of quartering (25 W) when voltage halves.", "Placing fuse in parallel instead of series in live wire."],
                ["3–5 mark regular: 400 W fridge 30-day bill calculation, oven 5 A fuse check, or parallel vs series heater coils."],
            ),
        ],
    },
    # Chapter 12: Magnetic Effects of Current (Unit IV: 13 marks)
    {
        "subject_name": "Science",
        "subject_code": "SCI-10",
        "description": "CBSE Class 10 Science",
        "chapter_number": 12,
        "chapter_title": "Magnetic Effects of Current",
        "glimpse": "Unit IV — Effects of Current (13 marks). Explore magnetic field lines around currents, solenoids and electromagnets, Fleming's Left-Hand Rule, and electric motor / domestic safety.",
        "learning_objectives": [
            "Unit IV — Effects of Current (13 marks)",
            "Sketch magnetic field lines for bar magnets, straight wires, circular loops, and solenoids.",
            "Compare electromagnets vs permanent magnets.",
            "Apply Fleming's Left-Hand Rule and explain the electric motor.",
        ],
        "concepts": [
            build_concept(
                1,
                "Magnetic fields",
                "Oersted proved that an electric current turns the space around a wire into a magnetic field capable of deflecting a compass needle. We visualize this invisible region using closed loops called magnetic field lines.",
                "1. Field Line Properties:\n   - Emerge from North pole and merge at South pole OUTSIDE a magnet; continue S -> N INSIDE magnet (closed continuous curves).\n   - Relative crowding (closeness) indicates stronger magnetic field.\n   - Two field lines NEVER intersect (intersection would imply two compass directions at one point).\n2. Straight Current Wire (Maxwell's Right-Hand Thumb Rule): Imagine holding conductor in right hand with thumb pointing along current -> curled fingers show concentric circular field lines. Field B increases with current I and decreases as distance r increases.\n3. Circular Current Loop: Field concentrates inside loop center as nearly straight lines; strength scales with current I and number of turns n.",
                [
                    build_example(
                        "Right-Hand Thumb Rule on Overhead Power Line",
                        "Current in a horizontal overhead power line flows East to West. Find magnetic field direction directly below and directly above the wire.",
                        ["Point right thumb West (direction of current). Looking from the East end toward West, field lines circle clockwise.", "Directly ABOVE the wire, fingers point South -> North (toward North).", "Directly BELOW the wire, fingers point North -> South (toward South)."],
                        "Directly above: toward North; Directly below: toward South.",
                        "right_hand_thumb",
                    ),
                ],
                [
                    build_formula("rule", "Field Line Invariants", "Closed loops (N->S outside, S->N inside) | Never cross | Crowding = strength", "Direction at any point = tangent to field line (North pole compass pointer)."),
                    build_formula("rule", "Right-Hand Thumb Rule", "Right Thumb = Current I  =>  Curled Fingers = Circular Magnetic Field B", "Strength around wire ∝ Current I and ∝ 1 / distance r."),
                ],
                ["Inside a bar magnet, field lines run from SOUTH to NORTH—only outside do they run North to South.", "Reversing current direction immediately reverses magnetic field direction."],
                ["Oersted discovered electricity creates magnetism.", "Field lines run N->S outside, S->N inside (closed curves).", "Magnetic field lines never intersect.", "Right-Hand Thumb Rule gives field circles around straight wire.", "Higher current and closer distance give stronger magnetic field."],
                ["Saying field lines stop at the South pole instead of returning S->N inside.", "Using left hand instead of right hand for the Thumb Rule."],
                ["2–3 mark regular: List 3 properties of magnetic field lines; explain why two field lines never cross."],
            ),
            build_concept(
                2,
                "Electromagnets",
                "Wrapping insulated copper wire into a tight coil (solenoid) acts just like a bar magnet when current flows—and sliding a soft iron core inside creates a super-strong switchable electromagnet used in cranes, bells, and MRI scanners.",
                "1. Solenoid Field: A coil of many circular turns of insulated copper wire wrapped closely in a cylinder shape behaves identically to a bar magnet when switched on (one end N, other end S). Inside the solenoid, field lines are parallel, straight, and UNIFORM everywhere.\n2. Clock-Face Polarity Rule: Looking at coil end, if current flows anticlockwise -> North pole; if clockwise -> South pole.\n3. Electromagnet Construction: Soft iron core inside a solenoid strongly magnetizes when current runs and loses magnetism almost instantly when switched off. Strength increases with (i) number of turns per unit length, (ii) current magnitude, and (iii) soft iron core.",
                [
                    build_example(
                        "Electromagnet vs Permanent Magnet Contrast",
                        "Give three differences between an electromagnet (soft iron) and a permanent bar magnet (steel/alnico).",
                        ["1. Temporary magnetism (switchable ON/OFF) vs permanent magnetism.", "2. Field strength can be varied by changing current/turns vs fixed strength.", "3. Polarity N/S can be reversed by flipping battery leads vs fixed polarity."],
                        "Electromagnet is temporary, adjustable in strength, and reversible in polarity.",
                        "electromagnet_vs_perm",
                    ),
                ],
                [
                    build_formula("definition", "Solenoid Inside Field", "Inside a long current-carrying solenoid: Field lines are parallel & UNIFORM", "Strength depends on current I, turns density n, and core material."),
                    build_formula("rule", "Clock-Face Pole Rule", "Anticlockwise current end = North (N) | Clockwise current end = South (S)", "Soft iron used for electromagnets; hardened steel/alnico for permanent magnets."),
                ],
                ["Field inside a long solenoid is the SAME (uniform) at all interior points—NOT zero and NOT stronger at one end!", "Soft iron is chosen because it loses magnetism rapidly when current stops; steel would stay permanently magnetized."],
                ["Solenoid field matches a bar magnet outside and is uniform inside.", "Clock rule: Anticlockwise = N pole, Clockwise = S pole.", "Soft iron core inside solenoid forms an electromagnet.", "Strength increases with current I and number of turns.", "Electromagnet strength & polarity can be changed; permanent magnet is fixed."],
                ["Using steel instead of soft iron for an electromagnet crane.", "Claiming the magnetic field inside a solenoid increases near the middle or varies wildly (it's uniform!)."],
                ["3-mark regular: Draw field lines of a current-carrying solenoid and compare electromagnet vs permanent magnet."],
            ),
            build_concept(
                3,
                "Electric motor",
                "Place a current-carrying wire inside an external magnet and it feels a mechanical push—that principle powers electric fans, mixers, and EVs. Fleming's Left-Hand Rule predicts the push direction, while a split-ring commutator keeps the coil spinning.",
                "1. Force on Conductor: Current-carrying conductor in external magnetic field experiences force maximum when I ⊥ B and ZERO when I || B.\n2. Fleming's Left-Hand Rule (Father-Mother-Child): Stretch left thumb, forefinger, and middle finger mutually perpendicular -> Thumb = Motion/Force (F), Forefinger = Magnetic Field (B, N->S), Middle finger = Current (I, + to -, opposite electron beam!).\n3. DC Electric Motor Principle & Parts: Rectangular armature coil ABCD between magnet poles + Split-ring Commutator (reverses coil current every half rotation so torque stays in same rotational direction!) + Carbon brushes + DC battery.\n4. Domestic Safety Note: Live (red/brown, 220 V), Neutral (black/blue, 0 V), Earth (green, connected to metal body to prevent shock); AC reverses direction every 1/100 s (50 Hz in India); Fuse protects against overloading/short-circuiting.",
                [
                    build_example(
                        "Fleming's Left-Hand Rule with Electron Beam",
                        "An electron enters a magnetic field at right angles from the left while the magnetic field points into the page. Find the force direction.",
                        ["CAUTION: Conventional current flows OPPOSITE to negatively charged electrons! Electron moving right => Current points LEFT.", "Point Left Forefinger into page (B), Left Middle finger LEFT (I).", "Left Thumb points DOWNWARD (force acts downward)."],
                        "Force acts downward (remember alpha particle = +ve, electron = -ve!).",
                        "fleming_electron_trap",
                    ),
                ],
                [
                    build_formula("rule", "Fleming's Left-Hand Rule", "Left Hand: Thumb = Force/Motion | Forefinger = Field (N->S) | Middle = Current (+ to -)", "Force is max when I ⊥ B; zero when I is parallel/anti-parallel to B."),
                    build_formula("definition", "Motor Split Ring & Domestic Wire Colours", "Split-ring commutator reverses coil current every 180° | Live (Red, 220V), Neutral (Black, 0V), Earth (Green)", "India AC frequency = 50 Hz (100 reversals per second)."),
                ],
                ["Electron / beta-particle beams carry NEGATIVE charge -> point middle finger OPPOSITE to electron motion! Alpha / proton beams carry POSITIVE charge -> same direction as motion.", "Earth wire provides low-resistance path so metal toaster/iron casing stays at 0 V if live insulation leaks."],
                ["Force is max when current is perpendicular to magnetic field; 0 when parallel.", "Fleming's Left-Hand Rule gives Force direction (Thumb=F, Forefinger=B, Middle=I).", "Flip current direction for negatively charged electron beams.", "Split-ring commutator reverses current every half turn in a DC motor.", "Domestic circuit: Live (220V) + Neutral (0V) + Green Earth wire + Series Fuse."],
                ["Pointing middle finger IN the direction of moving electrons instead of opposite!", "Forgetting the split-ring commutator reverses current every half rotation."],
                ["3–5 mark CBSE top trap: Electron/proton deflection using Fleming's Left-Hand Rule; role of Earth wire & fuse."],
            ),
        ],
    },
    # Chapter 13: Sources of Energy (Unit V: 5 marks)
    {
        "subject_name": "Science",
        "subject_code": "SCI-10",
        "description": "CBSE Class 10 Science",
        "chapter_number": 13,
        "chapter_title": "Sources of Energy",
        "glimpse": "Unit V — Natural Resources (5 marks). Evaluate fuel qualities, compare renewable and non-renewable energy sources, and analyze environmental trade-offs.",
        "learning_objectives": [
            "Unit V — Natural Resources (5 marks)",
            "Evaluate characteristics of a good fuel and conventional vs non-conventional sources.",
            "Compare renewable and non-renewable energy sources and sustainability trade-offs.",
        ],
        "concepts": [
            build_concept(
                1,
                "Renewable sources",
                "Renewable energy sources—like sunlight, wind, flowing rivers, ocean tides, geothermal steam, and biogas—naturally replenish faster than humans use them and produce far lower air pollution.",
                "1. Hydro & Wind Power: Hydro dams convert stored water PE -> turbine KE -> electricity (renewable, clean operation, but dams submerge ecosystems & cause methane rot + displacement). Wind turbines need steady > 15 km/h winds and large land area.\n2. Biomass & Biogas Plant: Anaerobic bacteria digest cow dung/plant waste inside an oxygen-free dome producing ~75% Methane (CH4) clean smokeless gas + nutrient-rich N/P slurry manure!\n3. Solar Devices: Solar cooker uses black interior (absorbs heat), concave/plane reflector mirror, and glass sheet (greenhouse trap). Solar PV cells use semiconductor Silicon + silver interconnects (no moving parts, zero maintenance, high initial cost).\n4. Ocean & Geothermal: Tidal (moon gravity), Wave, OTEC (requires >= 20°C delta between warm surface & deep cold ocean water), Geothermal (hot underground rock steam).",
                [
                    build_example(
                        "Solar Cooker Design & Biogas Advantages",
                        "(i) Why does a solar cooker have a black box and glass lid? (ii) Give two advantages of biogas over burning dung cakes.",
                        ["(i) Black painted surface maximizes solar heat absorption; glass sheet lets sunlight enter while trapping reflected infrared heat inside (greenhouse effect).", "(ii) Biogas (~75% methane) burns smokelessly with higher calorific value and zero ash, leaving nitrogen-phosphorus rich fertilizer slurry behind."],
                        "Black absorbs heat + glass traps IR; Biogas gives clean ~75% CH4 + N/P slurry.",
                        "solar_biogas",
                    ),
                ],
                [
                    build_formula("definition", "Key Renewable Systems", "Solar PV (Silicon) | Biogas (~75% CH4 anaerobic) | Wind (>15 km/h) | OTEC (>=20°C temp diff) | Geothermal", "Renewable = continuously replenished in nature."),
                    build_formula("rule", "Solar Cooker Parts", "Black interior (absorber) + Mirror reflector (concentrator) + Glass cover (greenhouse trap)", "Works on clean heat trapping without fuel combustion."),
                ],
                ["Biogas generation works by ANAEROBIC decomposition (without oxygen) and leaves nitrogen/phosphorus-rich slurry.", "Even renewable hydroelectric dams carry serious ecological trade-offs (submerged forests, displaced communities)."],
                ["Renewable sources replenish continuously (solar, wind, hydro, biomass, tidal, geothermal).", "Biogas contains ~75% methane; produced anaerobically from slurry.", "Solar cell uses Silicon; no moving parts, zero pollution during use.", "Wind farms require minimum ~15 km/h wind speed.", "OTEC works when surface-to-2km-deep water temperature gap >= 20°C."],
                ["Saying biogas contains 75% CO2 or burns by aerobic fermentation (it is ~75% CH4 produced ANAEROBICALLY!).", "Assuming solar/hydro plants have zero environmental or setup limitations."],
                ["3-mark regular: Compare biogas vs dung cakes; explain role of each part of a solar cooker."],
            ),
            build_concept(
                2,
                "Non-renewable sources",
                "Fossil fuels (coal, petroleum, natural gas) and nuclear fuels (uranium) pack huge concentrated energy into small volumes—but because they took millions of years to form, every ton burned shrinks a finite reserve permanently and adds greenhouse or radioactive hazards.",
                "1. Good Fuel Criteria: High calorific value (heat/unit mass), moderate ignition temperature, clean burn without excess smoke/ash, easy storage/transport, and economical availability.\n2. Fossil Fuels (Coal, Petroleum, Natural Gas): Power thermal plants (steam turns turbine -> generator); emit CO2 (global warming), CO, and SO2/NOx (acid rain damaging soil, crops, monuments).\n3. Nuclear Energy: Nuclear fission splits heavy U-235/Pu-239 nuclei with low-energy neutrons releasing immense energy via Einstein's E = mc^2 (~10 million times coal!). Zero greenhouse emissions during fission, YET high plant cost, scarce U reserves, and dangerous long-lived radioactive waste disposal.",
                [
                    build_example(
                        "Fuel Selection & Nuclear Fission vs Fusion Comparison",
                        "List 4 qualities of an ideal fuel and contrast nuclear fission vs nuclear fusion.",
                        ["Ideal fuel: high calorific value, low smoke/ash, moderate ignition temp, cheap & easily stored.", "Fission splits heavy U-235 nuclei (used in power reactors, leaves radioactive waste); Fusion joins light Hydrogen nuclei into Helium (powers the Sun, requires millions of Kelvin!)."],
                        "Good fuel = high heat, clean burn, safe ignition; Fission splits U-235, Fusion joins H.",
                        "nonrenewable_nuclear",
                    ),
                ],
                [
                    build_formula("formula", "Einstein Mass-Energy Relation", "delta E = delta m * c^2  (1 u ≈ 931 MeV)", "Tiny lost mass delta m produces massive energy because c = 3 x 10^8 m/s."),
                    build_formula("definition", "Non-Renewable Reserves", "Fossil fuels: Coal, Petroleum, Natural Gas (acid rain + CO2) | Nuclear: U-235 (radioactive waste)", "Finite reserves that cannot be replenished within human timescales."),
                ],
                ["CNG (Compressed Natural Gas) is cleaner than coal/petrol yet STILL a finite non-renewable fossil fuel.", "Nuclear power reactors today use FISSION (splitting heavy nuclei), NOT fusion (too hot to contain commercially)."],
                ["Non-renewable sources are finite and exhaustible (coal, oil, natural gas, uranium).", "Fossil fuel combustion drives greenhouse warming (CO2) and acid rain (SO2, NOx).", "Thermal power plants burn fuel near coalfields to transmit electricity cheaply.", "Nuclear fission splits heavy U-235; nuclear fusion powers the Sun.", "Major nuclear hazard = long-lived radioactive waste storage & leakage."],
                ["Calling natural gas or nuclear uranium 'renewable' (both are finite/non-renewable!).", "Saying commercial nuclear power plants run on nuclear fusion (they run on FISSION!)."],
                ["2–3 mark regular: Criteria of an ideal fuel + major hazards of nuclear power generation."],
            ),
        ],
    },
    # Chapter 14: Environment (Unit V: 5 marks)
    {
        "subject_name": "Science",
        "subject_code": "SCI-10",
        "description": "CBSE Class 10 Science",
        "chapter_number": 14,
        "chapter_title": "Environment",
        "glimpse": "Unit V — Natural Resources (5 marks). Study ecosystems, trophic food chains, the 10% energy flow rule, biological magnification, ozone depletion, and waste management.",
        "learning_objectives": [
            "Unit V — Natural Resources (5 marks)",
            "Differentiate biotic/abiotic ecosystem components, trophic levels, and unidirectional 10% energy flow.",
            "Explain biological magnification, ozone depletion by CFCs, and biodegradable vs non-biodegradable waste.",
        ],
        "concepts": [
            build_concept(
                1,
                "Ecosystems",
                "An ecosystem links all living organisms (plants, animals, microbes) with non-living sunlight, air, water, and soil. Because only 10% of energy passes upward at each feeding step, food chains rarely exceed four levels while persistent toxins concentrate dangerously at the top.",
                "1. Components: Biotic (Producers = autotrophs, Consumers = herbivores/carnivores/omnivores/parasites, Decomposers = bacteria & fungi recycling dead matter into soil nutrients) + Abiotic (light, temp, rainfall, soil, minerals). Natural (forest, lake) vs Artificial (aquarium, crop field—needs cleaning because no full decomposer cycle!).\n2. 10% Energy Flow Law (Unidirectional): Plants capture ~1% of solar energy falling on leaves. Only ~10% of energy at each trophic level transfers to the next level (~90% lost as heat, digestion, movement) -> limits food chains to 3–4 steps.\n3. Biological Magnification: Non-degradable pesticides (DDT) wash into soil/water, get absorbed, and multiply in concentration at higher trophic levels (humans at top carry highest toxin concentration!).\n4. Ozone Shield: O2 --(UV)--> O + O; O + O2 -> O3 (stratospheric ozone absorbs harmful UV-B causing skin cancer/cataracts). Chlorofluorocarbons (CFCs) from old fridges/ACs destroyed ozone -> 1987 Montreal Protocol froze CFC production.",
                [
                    build_example(
                        "10% Energy Chain & Biological Magnification",
                        "In food chain Grass -> Grasshopper -> Frog -> Snake -> Hawk, if 20,000 J of energy is available to Grass, how much reaches Snake and Hawk? Which holds highest pesticide concentration?",
                        ["Grass (T1) = 20,000 J -> Grasshopper (T2) = 10% = 2,000 J.", "Frog (T3) = 200 J -> Snake (T4) = 20 J -> Hawk (T5) = 2 J.", "Non-biodegradable pesticides accumulate upward: Hawk (top consumer) holds the highest concentration (biological magnification)."],
                        "Snake gets 20 J, Hawk gets 2 J; Hawk has maximum pesticide concentration.",
                        "trophic_10_percent",
                    ),
                ],
                [
                    build_formula("formula", "10% Energy Transfer Law", "Energy(T_{n+1}) = 0.10 * Energy(T_n)  [Plants capture ~1% of incident sunlight]", "Flow of energy is UNIDIRECTIONAL (cannot return to Sun); nutrient flow is CYCLIC."),
                    build_formula("equation", "Stratospheric Ozone Formation", "O2 --(UV)--> O + O  ;  O + O2 -> O3 (Ozone)", "O3 blocks skin-cancer-causing UV radiation; damaged by CFCs (stopped under 1987 Montreal Protocol)."),
                ],
                ["Watch wording carefully: If SUNLIGHT falling on plants is 10,000 J, plants capture ~1% (= 100 J), then 10% passes onward (10 J -> 1 J)! If PRODUCERS ALREADY have 10,000 J, next level gets 10% (= 1,000 J)!", "An aquarium needs manual water cleaning unlike a pond because it lacks natural decomposers and self-sustaining cycles."],
                ["Biotic (producers, consumers, decomposers) + Abiotic (light, water, soil, temp).", "Decomposers replenish soil minerals by breaking down dead wastes.", "Plants capture ~1% sunlight; ~10% energy transfers per trophic step.", "Energy flow is unidirectional; food chains rarely exceed 3–4 levels.", "Biological magnification concentrates non-degradable toxins highest in apex predators/humans.", "Stratospheric ozone (O3) shields UV; damaged by CFCs (Montreal Protocol)."],
                ["Applying 10% instead of 1% for Sunlight -> Plant energy capture.", "Saying energy flows cyclically (nutrients cycle; energy flows ONE WAY!)."],
                ["3–5 mark NCERT classic: Trophic energy calculation (watch 1% sunlight vs 10% trophic step!) + biological magnification + ozone/CFC equation."],
            ),
            build_concept(
                2,
                "Waste management",
                "Nature's decomposer enzymes easily digest fruit peels and paper back into soil, whereas synthetic plastics and e-waste remain intact for centuries. Smart waste management starts by separating wet biodegradable waste from dry recyclables at home.",
                "1. Biodegradable vs Non-Biodegradable:\n   - Biodegradable: Broken down naturally by specific microbial enzymes (vegetable peels, cotton, paper, wood).\n   - Non-Biodegradable: Cannot be broken down by biological enzymes (plastics, glass, synthetic fibres, DDT, heavy metals)—cause soil/water clogging and biomagnification.\n2. Practical Waste Strategies (3Rs + Segregation):\n   - Source segregation into green (biodegradable wet) and blue (dry recyclable) bins.\n   - Composting & Biogas from organic kitchen/garden waste.\n   - Reduce (avoid single-use plastic bags), Reuse (refill glass jars/cloth bags—uses ZERO factory melting energy!), Recycle (glass, metals, clean paper).",
                [
                    build_example(
                        "Enzyme Specificity & Kulhad vs Paper Cups",
                        "Why are bacteria unable to decompose plastic bags, and why are disposable paper cups better than both plastic cups and clay kulhads?",
                        ["Microbial enzymes are highly specific in action—they match natural carbon bonds in cellulose/proteins, NOT synthetic plastic polymers.", "Plastic cups are non-biodegradable; mass clay kulhads strip away fertile topsoil; paper cups are biodegradable and preserve topsoil."],
                        "Enzymes are substrate-specific; paper cups biodegrade cleanly without depleting fertile topsoil.",
                        "waste_enzymes_cups",
                    ),
                ],
                [
                    build_formula("definition", "Biodegradable vs Non-Biodegradable", "Biodegradable = broken by specific microbial enzymes | Non-Biodegradable = inert to enzymes", "Remember: enzyme specificity explains why bacteria eat bread/wood, not plastic!"),
                    build_formula("rule", "Sustainable Hierarchy", "Reduce -> Reuse -> Recycle  (+ Source Segregation & Composting)", "Reuse saves more energy than recycling because no remelting/reprocessing is needed."),
                ],
                ["Why is Reuse better than Recycle? Recycling still consumes electricity/fuel/water to melt and reshape waste, while Reuse uses existing items directly!", "Even clay kulhads caused environmental harm when mass-made because baking millions of clay cups stripped fertile agricultural topsoil."],
                ["Enzymes are specific -> digest natural organic waste, not synthetic plastics.", "Biodegradable waste composts into soil manure/biogas.", "Non-biodegradable waste persists and triggers biomagnification.", "Segregate wet biodegradable (green) and dry recyclable (blue) waste at source.", "Reuse beats Recycle in energy savings."],
                ["Saying plastics don't degrade because they are 'hard' (even soft plastic bags don't degrade—enzyme specificity is the exact biological reason!).", "Assuming clay kulhads were harmless at large scale (they consumed fertile topsoil)."],
                ["2–3 mark regular: Explain enzyme specificity for plastics or compare paper vs plastic vs kulhad cups."],
            ),
        ],
    },
]
