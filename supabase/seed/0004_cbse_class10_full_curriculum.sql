-- ==============================================================================
-- PERC Seed 0004: CBSE Class 10 Complete 14-Chapter Maths & Science Curriculum
-- Idempotent, non-destructive expansion preserving Chapter 1 IDs and Phase 20 content.
-- ==============================================================================

UPDATE public.chapters ch
SET learning_objectives = jsonb_build_array('Unit I — Chemical Substances: Nature & Behaviour (25 marks)') || COALESCE(ch.learning_objectives, '[]'::jsonb)
FROM public.subjects s
WHERE ch.subject_id = s.id AND s.code = 'SCI-10' AND ch.chapter_number = 1
  AND NOT EXISTS (SELECT 1 FROM jsonb_array_elements_text(COALESCE(ch.learning_objectives, '[]'::jsonb)) elem WHERE elem ILIKE 'Unit %');

-- MATH-10 Chapter 2: Polynomials
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 2, 'Polynomials', 'Connect algebraic zeros of polynomials with x-intercepts on graphs and coefficient relationships for quadratic polynomials.', '["Interpret zeros of a polynomial geometrically as x-intercepts of y = p(x).", "Derive and apply sum and product relationships of zeros of a quadratic polynomial.", "Construct quadratic polynomials when sum and product of zeros are given."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Geometrical meaning of zeros', 'Zeros of a polynomial p(x) are the x-values where p(x) = 0. On the Cartesian graph y = p(x), every real zero corresponds to a point where the curve crosses or touches the x-axis, letting us read root counts visually.', '1. Definition: k is a zero of p(x) if p(k) = 0, so (k, 0) lies on the x-axis.
2. Linear Graph: y = ax + b (a != 0) is a straight line intersecting the x-axis at exactly one point (-b/a, 0).
3. Quadratic Parabola: y = ax^2 + bx + c opens upward if a > 0 and downward if a < 0, cutting the x-axis at 2 distinct points (2 real zeros), touching at 1 vertex (1 repeated zero), or staying completely above/below the x-axis (0 real zeros).
4. General Rule: A polynomial of degree n has at most n real zeros.', '[{"title": "Reading Zeros from x-Intercepts", "problem": "A quadratic graph y = p(x) cuts the x-axis at (-3, 0) and (5, 0) and the y-axis at (0, -15). State the zeros and number of real zeros.", "steps": ["Given intercepts: (-3, 0), (5, 0) on x-axis; (0, -15) on y-axis.", "Method: Zeros are x-coordinates where y = 0 (ignore y-axis intercept).", "Read x-coordinates: x = -3 and x = 5."], "solution": "2 real zeros: -3 and 5", "concept_tag": "zeros_from_graph"}, {"title": "Linear Zero Geometrically", "problem": "Find where y = 2x - 6 intersects the x-axis and verify algebraically.", "steps": ["Given: p(x) = 2x - 6.", "Set y = 0: 2x - 6 = 0 => x = 3.", "Intersection point is (3, 0). Check p(3) = 2(3) - 6 = 0."], "solution": "Zero = 3 (graph cuts x-axis at (3, 0))", "concept_tag": "linear_zero_graph"}]'::jsonb, '[{"kind": "definition", "label": "Zero of a Polynomial", "expression": "p(k) = 0  <=>  (k, 0) is an x-intercept of y = p(x)", "notes": "k is a real zero; count x-axis intersections/touches only."}, {"kind": "rule", "label": "Maximum Real Zeros Bound", "expression": "Number of real zeros <= degree n of p(x)", "notes": "Quadratic (degree 2) has 0, 1, or 2 real zeros; upward parabola if a > 0, downward if a < 0."}]'::jsonb, 'Important Points:
• Only x-axis crossings/touches give zeros of y = p(x); y-axis crossing gives constant term p(0).
• A curve tangent to the x-axis at one point counts as 1 distinct zero (equal roots).

Quick Revision Notes:
• Zero k satisfies p(k) = 0.
• Real zeros equal number of points where y = p(x) meets the x-axis.
• Linear polynomial always has exactly 1 zero (-b/a).
• Quadratic graph is a parabola: up for a > 0, down for a < 0.
• Degree n polynomial has at most n real zeros.

Common Mistakes:
• Counting the y-axis intersection (0, c) as a zero of p(x).
• Counting a curve that stays entirely above the x-axis as having 1 zero.

CBSE Exam Preparation:
• 1-mark MCQ pattern: Identify number of zeros from a given curve diagram.
• Tip: Count strictly the points touching or crossing the horizontal x-axis.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 2
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Relationship between zeros and coefficients', 'For any quadratic polynomial ax^2 + bx + c, you do not need to solve for its zeros first to know their sum (-b/a) or product (c/a)—the coefficients directly reveal both.', '1. Factor Relation: If alpha and beta are zeros of p(x) = ax^2 + bx + c (a != 0), then (x - alpha) and (x - beta) are factors, so p(x) = k[x^2 - (alpha + beta)x + alpha*beta].
2. Equating Coefficients: a = k, b = -k(alpha + beta), c = k*alpha*beta.
3. Key Identities:
   - Sum of zeros: alpha + beta = -b/a = -(coefficient of x)/(coefficient of x^2)
   - Product of zeros: alpha*beta = c/a = (constant term)/(coefficient of x^2)
4. Symmetric Identities: alpha^2 + beta^2 = (alpha + beta)^2 - 2*alpha*beta; 1/alpha + 1/beta = (alpha + beta)/(alpha*beta).', '[{"title": "Finding Zeros and Verifying Coefficient Relations", "problem": "Find the zeros of p(x) = 6x^2 - 7x - 3 and verify the relationship between zeros and coefficients.", "steps": ["Given: a = 6, b = -7, c = -3.", "Factorize: 6x^2 - 9x + 2x - 3 = (3x + 1)(2x - 3) = 0 => zeros alpha = -1/3, beta = 3/2.", "Sum: -1/3 + 3/2 = 7/6; Formula -b/a = -(-7)/6 = 7/6 (Verified).", "Product: (-1/3)(3/2) = -1/2; Formula c/a = -3/6 = -1/2 (Verified)."], "solution": "Zeros: -1/3 and 3/2; Sum = 7/6, Product = -1/2", "concept_tag": "verify_zeros_coeff"}, {"title": "Symmetric Expression Without Solving Zeros", "problem": "If alpha and beta are zeros of x^2 - 5x + 6, find alpha^2 + beta^2 and 1/alpha + 1/beta.", "steps": ["Given: a = 1, b = -5, c = 6 => alpha + beta = 5, alpha*beta = 6.", "alpha^2 + beta^2 = (alpha + beta)^2 - 2*alpha*beta = 5^2 - 2(6) = 13.", "1/alpha + 1/beta = (alpha + beta)/(alpha*beta) = 5/6."], "solution": "alpha^2 + beta^2 = 13, 1/alpha + 1/beta = 5/6", "concept_tag": "symmetric_zeros"}]'::jsonb, '[{"kind": "formula", "label": "Sum and Product of Zeros", "expression": "alpha + beta = -b/a  |  alpha * beta = c/a", "notes": "For ax^2 + bx + c (a != 0); alpha, beta are zeros."}, {"kind": "formula", "label": "Useful Symmetric Forms", "expression": "alpha^2 + beta^2 = (alpha + beta)^2 - 2*alpha*beta", "notes": "Also: (alpha - beta)^2 = (alpha + beta)^2 - 4*alpha*beta."}]'::jsonb, 'Important Points:
• If polynomial is unsorted like 6x^2 - 3 - 7x, rearrange in descending powers ax^2 + bx + c first!
• Zeros being reciprocals means c/a = 1 => c = a; equal & opposite signs means -b/a = 0 => b = 0.

Quick Revision Notes:
• alpha + beta = -b/a (don''t drop the minus sign).
• alpha * beta = c/a.
• Rearrange standard form ax^2 + bx + c before reading a, b, c.
• Opposite-sign zeros => b = 0; Reciprocal zeros => c = a.
• Evaluate alpha^2 + beta^2 via (alpha + beta)^2 - 2*alpha*beta.

Common Mistakes:
• Forgetting the minus sign in -b/a when b is already negative.
• Picking b as the constant term in unordered expressions like 6x^2 - 3 - 7x.

CBSE Exam Preparation:
• 3-mark standard question: Find zeros of t^2 - 15 or 4u^2 + 8u and verify relations.
• 2-mark pattern: Find unknown k when one zero is negative/reciprocal of the other.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 2
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Quadratic polynomials', 'A quadratic polynomial has degree 2 and models parabolic paths, projectiles, and area expressions. Given the sum S and product P of its zeros, we can build the polynomial directly without solving back from roots.', '1. General Form: p(x) = ax^2 + bx + c where a, b, c are real numbers and a != 0.
2. Construction from Sum (S) & Product (P): If S = alpha + beta and P = alpha*beta, then p(x) = k(x^2 - Sx + P), where k != 0 is any non-zero real constant.
3. Fractional S or P: Multiply by LCM of denominators (choosing k = denominator) to obtain integer coefficients cleanly.
4. Family of Polynomials: Because k can take infinitely many non-zero values, infinitely many quadratic polynomials share the same zeros.', '[{"title": "Constructing Quadratic Polynomial from Fractional Sum/Product", "problem": "Find a quadratic polynomial whose zeros have sum 1/4 and product -1.", "steps": ["Given: S = 1/4, P = -1.", "Formula: p(x) = k(x^2 - Sx + P) = k(x^2 - (1/4)x - 1).", "Choose k = 4 to clear fraction: 4x^2 - x - 4."], "solution": "4x^2 - x - 4", "concept_tag": "build_poly_fraction"}, {"title": "Constructing Polynomial from Explicit Zeros", "problem": "Form a quadratic polynomial whose zeros are 3 + sqrt(2) and 3 - sqrt(2).", "steps": ["Compute S = (3 + sqrt(2)) + (3 - sqrt(2)) = 6.", "Compute P = (3 + sqrt(2))(3 - sqrt(2)) = 9 - 2 = 7.", "Substitute in x^2 - Sx + P: x^2 - 6x + 7."], "solution": "x^2 - 6x + 7", "concept_tag": "build_poly_surds"}]'::jsonb, '[{"kind": "formula", "label": "Quadratic Polynomial Template", "expression": "p(x) = k(x^2 - Sx + P),  k != 0", "notes": "S = sum of zeros, P = product of zeros."}, {"kind": "definition", "label": "Standard Quadratic Polynomial", "expression": "p(x) = ax^2 + bx + c,  a != 0", "notes": "Degree is exactly 2; has at most 3 terms."}]'::jsonb, 'Important Points:
• Check carefully whether the problem gives (alpha, beta) individual zeros OR (S, P) already summed/multiplied.
• Zero of x^2 - Sx + P has minus sign before Sx.

Quick Revision Notes:
• Degree of a quadratic polynomial is 2 (leading coefficient a != 0).
• Use k(x^2 - Sx + P) when sum S and product P are given.
• Compute S = alpha + beta and P = alpha*beta first if individual zeros are given.
• Choose k equal to LCM of denominators for clean integer coefficients.
• Infinitely many quadratic polynomials share a given pair of zeros.

Common Mistakes:
• Using x^2 + Sx + P instead of x^2 - Sx + P.
• Treating given zeros (2, -3) as S=2, P=-3 instead of computing S = -1, P = -6.

CBSE Exam Preparation:
• 1–2 mark pattern: Construct polynomial from (sqrt(2), 1/3) or (0, sqrt(5)).
• MCQ favorite: How many polynomials can have zeros -2 and 5? Answer: More than 3 / Infinitely many.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 2
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 3: Pair of Linear Equations in Two Variables
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 3, 'Pair of Linear Equations in Two Variables', 'Solve systems of two linear equations graphically and algebraically, classify consistency, and model real-world problems.', '["Solve pairs of linear equations by graphical, substitution, and elimination methods.", "Classify lines as intersecting, coincident, or parallel using coefficient ratios.", "Translate word problems into linear systems and solve them."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Graphical method', 'Each linear equation ax + by + c = 0 draws a straight line on the xy-plane. Plotting both lines lets us visually locate the exact common point (x, y) that solves both conditions together.', '1. Plotting Steps: Express y in terms of x, pick 2–3 convenient integer pairs (x, y) per equation, plot both straight lines on the same axes.
2. Three Outcomes:
   - Lines intersect at one point (x0, y0) -> unique solution.
   - Lines coincide completely -> infinitely many solutions.
   - Lines stay parallel -> no solution.
3. Area Question Pattern: Often CBSE asks for vertices and area of the triangle formed by the two lines and the x-axis or y-axis: Area = (1/2) x base x height.', '[{"title": "Solving Graphically by Finding Table Points", "problem": "Solve graphically: x + y = 7 and x - y = 1.", "steps": ["Line 1 (y = 7 - x): points (0, 7), (3, 4), (7, 0).", "Line 2 (y = x - 1): points (1, 0), (4, 3), (5, 4).", "Verify common point: (4, 3) satisfies 4+3=7 and 4-3=1."], "solution": "Intersection (x, y) = (4, 3)", "concept_tag": "graphical_solve"}, {"title": "Area Bounded by Lines and x-Axis", "problem": "Find the area of the triangle formed by x + y = 6, x - y = 2, and the x-axis.", "steps": ["Lines cut x-axis (y = 0) at (6, 0) and (2, 0) -> base = 6 - 2 = 4 units.", "Lines intersect at (4, 2) -> height above x-axis = 2 units.", "Area = (1/2) x base x height = (1/2) x 4 x 2 = 4 sq. units."], "solution": "4 square units", "concept_tag": "graphical_triangle_area"}]'::jsonb, '[{"kind": "definition", "label": "Standard Linear System", "expression": "a1x + b1y + c1 = 0  and  a2x + b2y + c2 = 0", "notes": "a1^2+b1^2 != 0 and a2^2+b2^2 != 0."}, {"kind": "formula", "label": "Triangle Area with Axis", "expression": "Area = (1/2) x |x2 - x1| x |y_int|", "notes": "Use y_int for triangle with x-axis, or |x_int| with y-axis."}]'::jsonb, 'Important Points:
• Plot at least 3 points per line so any arithmetic mistake breaks collinearity visibly.
• Label both equations and intersection coordinates on the graph.

Quick Revision Notes:
• Every solution (x0, y0) lies on BOTH lines.
• Intersecting = 1 solution; Coincident = infinite; Parallel = 0.
• Set y = 0 for x-intercepts, x = 0 for y-intercepts.
• Compute triangle area using base on the axis and perpendicular coordinate of intersection.
• Graph scale must be stated clearly on axes.

Common Mistakes:
• Using only 1 point or misreading coordinates of intersection.
• Taking x-coordinate as height instead of |y| when triangle base is on x-axis.

CBSE Exam Preparation:
• 4/5-mark board pattern: Plot system on graph paper, read vertices, and shade/compute triangle area.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Substitution method', 'Substitution replaces one unknown in the second equation using an equivalent expression from the first equation, shrinking a two-variable puzzle into a basic one-variable equation.', '1. Algorithm:
   - Step 1: Pick the equation with coefficient 1 or -1 and isolate x (or y).
   - Step 2: Substitute that expression into the OTHER equation (never the same one!).
   - Step 3: Solve the resulting single-variable linear equation.
   - Step 4: Back-substitute into Step 1 to recover the first variable.', '[{"title": "Standard Linear System via Substitution", "problem": "Solve 7x - 15y = 2 and x + 2y = 3 by substitution.", "steps": ["From x + 2y = 3, isolate x = 3 - 2y.", "Substitute in Eq 1: 7(3 - 2y) - 15y = 2 => 21 - 29y = 2 => 29y = 19 => y = 19/29.", "Back-substitute: x = 3 - 2(19/29) = (87 - 38)/29 = 49/29."], "solution": "x = 49/29, y = 19/29", "concept_tag": "subst_1"}, {"title": "Decimal Coefficients via Substitution", "problem": "Solve 0.2x + 0.3y = 1.3 and 0.4x + 0.5y = 2.3.", "steps": ["Multiply both equations by 10: 2x + 3y = 13 and 4x + 5y = 23.", "From Eq 1: x = (13 - 3y)/2.", "Substitute in Eq 2: 2(13 - 3y) + 5y = 23 => 26 - y = 23 => y = 3.", "Back-substitute: x = (13 - 9)/2 = 2."], "solution": "x = 2, y = 3", "concept_tag": "subst_decimal"}]'::jsonb, '[{"kind": "rule", "label": "Substitution Step", "expression": "x = g(y) from Eq 1 => substitute into Eq 2: a2*g(y) + b2*y + c2 = 0", "notes": "Gives true identity (0=0) for infinite solutions or false (e.g. 5=0) for parallel lines."}, {"kind": "rule", "label": "Decimal/Fraction Clearing", "expression": "Multiply entire equation by 10^k or LCM of denominators", "notes": "Prevents arithmetic errors before isolating a variable."}]'::jsonb, 'Important Points:
• If substitution produces 0 = 0 (always true), the system has infinitely many solutions.
• If it produces an impossible statement like 4 = 9, there is no solution.

Quick Revision Notes:
• Always choose the equation with simplest coefficient (1 or -1) to isolate.
• Substitute strictly into the OTHER equation.
• Clear decimals/fractions first by multiplying the whole equation.
• True identity without variables => infinitely many solutions.
• False numeric identity => no solution (inconsistent).

Common Mistakes:
• Substituting back into the same equation you isolated from (gives 0 = 0 falsely).
• Dropping parentheses when substituting an expression like -(3 - 2y).

CBSE Exam Preparation:
• 2–3 mark direct algebraic solve: Follow the 4 labeled steps cleanly.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Elimination method', 'Elimination lines up like variables and multiplies equations so one variable''s coefficients cancel completely when added or subtracted, making it the fastest algebraic method for general coefficients.', '1. Algorithm:
   - Step 1: Arrange both equations as ax + by = c.
   - Step 2: Multiply equations by constants so |coeff of x| (or y) becomes equal (equal to LCM).
   - Step 3: Subtract if signs are the same, or ADD if signs are opposite, eliminating one variable.
   - Step 4: Solve for the surviving variable and back-substitute.
2. Special Symmetric Pattern (ax + by = p, bx + ay = q): Add both equations once and subtract once to get simple (x + y) and (x - y) equations immediately!', '[{"title": "Elimination with Scaling", "problem": "Solve 3x + 4y = 10 and 2x - 2y = 2 by elimination.", "steps": ["Multiply Eq 2 by 2 so y coefficients become +4 and -4: 4x - 4y = 4.", "Add Eq 1 and scaled Eq 2: 7x = 14 => x = 2.", "Substitute x = 2 in 2(2) - 2y = 2 => 2y = 2 => y = 1."], "solution": "x = 2, y = 1", "concept_tag": "elim_basic"}, {"title": "Swapped Coefficient Symmetric System", "problem": "Solve 49x + 51y = 499 and 51x + 49y = 501.", "steps": ["Add both: 100x + 100y = 1000 => x + y = 10.", "Subtract Eq 1 from Eq 2: 2x - 2y = 2 => x - y = 1.", "Add (x + y = 10) and (x - y = 1): 2x = 11 => x = 11/2, y = 9/2."], "solution": "x = 5.5, y = 4.5", "concept_tag": "elim_symmetric"}]'::jsonb, '[{"kind": "rule", "label": "Elimination Combination", "expression": "k1*(a1x+b1y=c1) +/- k2*(a2x+b2y=c2)", "notes": "Choose k1, k2 so k1*b1 = +/- k2*b2."}, {"kind": "rule", "label": "Add vs Subtract Trick", "expression": "Add + Subtract method for ax + by = p, bx + ay = q", "notes": "Avoids huge multiplications like 49 x 51."}]'::jsonb, 'Important Points:
• Same sign coefficients -> Subtract; Opposite sign coefficients -> Add.
• Remember to multiply the RHS constant as well when scaling an equation!

Quick Revision Notes:
• Standardize to ax + by = c before multiplying.
• Multiply BOTH LHS and RHS when scaling an equation.
• Opposite signs cancel on addition; same signs cancel on subtraction.
• Swapped large coefficients use the Add-and-Subtract shortcut.
• Always verify final (x, y) in both original equations.

Common Mistakes:
• Forgetting to multiply the RHS constant when scaling an equation.
• Sign errors during subtraction (forgetting to flip every term''s sign in the second equation).

CBSE Exam Preparation:
• 3-mark pattern: Elimination with fractions or swapped big coefficients like 152x - 378y = -74.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Consistency of equations', 'Comparing coefficient ratios a1/a2, b1/b2, and c1/c2 tells us immediately whether two lines intersect, coincide, or run parallel without drawing or solving anything.', 'For a1x + b1y + c1 = 0 and a2x + b2y + c2 = 0 (both arranged on LHS or both constants on RHS):
1. Intersecting (Consistent, Unique solution): a1/a2 != b1/b2.
2. Coincident (Consistent/Dependent, Infinitely many solutions): a1/a2 = b1/b2 = c1/c2.
3. Parallel (Inconsistent, No solution): a1/a2 = b1/b2 != c1/c2.', '[{"title": "Finding Unknown Parameter for Infinite Solutions", "problem": "Find k for which kx + 3y - (k - 3) = 0 and 12x + ky - k = 0 have infinitely many solutions.", "steps": ["Condition: a1/a2 = b1/b2 = c1/c2 => k/12 = 3/k = (k - 3)/k.", "From k/12 = 3/k => k^2 = 36 => k = +6 or -6.", "Test in 3/k = (k - 3)/k: k = 6 gives 3/6 = 3/6 (valid); k = -6 gives -1/2 != 9/6 (reject)."], "solution": "k = 6", "concept_tag": "consistency_param"}, {"title": "Checking Parallel / Inconsistent Lines", "problem": "Classify 2x - 3y = 8 and 4x - 6y = 9.", "steps": ["a1/a2 = 2/4 = 1/2; b1/b2 = -3/-6 = 1/2; c1/c2 = 8/9.", "Since 1/2 = 1/2 != 8/9, lines are parallel."], "solution": "Inconsistent (parallel lines, no solution)", "concept_tag": "consistency_parallel"}]'::jsonb, '[{"kind": "rule", "label": "Three Consistency Cases", "expression": "Unique: a1/a2 != b1/b2 | Infinite: a1/a2 = b1/b2 = c1/c2 | None: a1/a2 = b1/b2 != c1/c2", "notes": "Keep constants c1, c2 on the SAME side in both equations before forming c1/c2!"}, {"kind": "definition", "label": "Consistent vs Inconsistent", "expression": "Consistent = >=1 solution (intersecting/coincident) | Inconsistent = 0 solutions (parallel)", "notes": "Coincident lines are called dependent consistent."}]'::jsonb, 'Important Points:
• Both equations MUST place constants on the same side (both LHS or both RHS) before dividing c1/c2.
• When solving quadratic k^2 = 36 for infinite solutions, always verify BOTH +k and -k against c1/c2!

Quick Revision Notes:
• a1/a2 != b1/b2 -> intersecting -> unique solution.
• a1/a2 = b1/b2 = c1/c2 -> coincident -> infinite solutions.
• a1/a2 = b1/b2 != c1/c2 -> parallel -> no solution.
• Keep c1 and c2 on the same side of ''=''.
• Always check both signs when k^2 appears in parameter problems.

Common Mistakes:
• Accepting both k = +6 and k = -6 without checking the third ratio c1/c2.
• Having c1 on LHS and c2 on RHS, flipping the sign of c1/c2.

CBSE Exam Preparation:
• 2–3 mark top CBSE MCQ/short-answer question: Find k for no solution or infinitely many solutions.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 5, 'Word problems', 'Real problems about ages, two-digit numbers, fractions, taxi charges, and boat speeds become easy algebra once we name the two unknown quantities x and y cleanly.', 'Standard CBSE Models:
1. Two-Digit Numbers: Tens digit x, units digit y -> Number = 10x + y; Reversed = 10y + x.
2. Fixed + Variable Charge: Total = Fixed charge x + (rate y) x (distance/days).
3. Fractions: Numerator x, Denominator y -> Fraction = x/y.
4. Ages: Add/subtract years symmetrically to BOTH people.
5. Upstream / Downstream Boats: Boat speed u, stream speed v -> Downstream = u + v, Upstream = u - v (with u > v).', '[{"title": "Two-Digit Number Reversal Problem", "problem": "Sum of digits of a two-digit number is 9. Nine times this number equals twice the number obtained by reversing digits. Find the number.", "steps": ["Let tens digit = x, units digit = y. Eq 1: x + y = 9.", "Eq 2: 9(10x + y) = 2(10y + x) => 88x - 11y = 0 => y = 8x.", "Substitute in Eq 1: x + 8x = 9 => x = 1, y = 8. Number = 10(1) + 8."], "solution": "18", "concept_tag": "word_two_digit"}, {"title": "Fixed + Per-Kilometre Taxi Fare", "problem": "A taxi charges fixed fee x plus y/km. 10 km costs Rs 105 and 15 km costs Rs 155. Find fixed fee and rate/km.", "steps": ["Eq 1: x + 10y = 105; Eq 2: x + 15y = 155.", "Subtract Eq 1 from Eq 2: 5y = 50 => y = 10 Rs/km.", "Substitute: x = 105 - 10(10) = Rs 5."], "solution": "Fixed charge = Rs 5, Rate = Rs 10/km", "concept_tag": "word_fixed_fare"}]'::jsonb, '[{"kind": "formula", "label": "Two-Digit Place Value", "expression": "Number = 10x + y | Reversed = 10y + x", "notes": "x = tens digit (1..9), y = units digit (0..9)."}, {"kind": "formula", "label": "Upstream vs Downstream", "expression": "Downstream = u + v | Upstream = u - v", "notes": "u = speed in still water (km/h), v = stream speed (km/h), u > v."}]'::jsonb, 'Important Points:
• Always define variables clearly with units before writing equations.
• Check whether solved digits are whole numbers in 0..9 and ages/speeds are positive.

Quick Revision Notes:
• Two-digit number = 10(tens) + units, NOT xy.
• Add/subtract ''n years ago'' or ''n years later'' from BOTH people''s ages.
• Fixed charge stays constant regardless of distance/days.
• Fraction problem modifies numerator and/or denominator separately.
• Verify final numerical answer against the English statement.

Common Mistakes:
• Writing two-digit number as x + y or x*y instead of 10x + y.
• Changing only one person''s age after 5 years.

CBSE Exam Preparation:
• 4/5-mark application pattern: Two-digit numbers, hostel/library fixed charges, and age puzzles.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 4: Quadratic Equations
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 4, 'Quadratic Equations', 'Solve second-degree equations ax^2 + bx + c = 0 using factorisation and the quadratic formula, and classify roots via the discriminant.', '["Solve quadratic equations by splitting the middle term (factorisation).", "Apply the quadratic formula and analyze discriminant D = b^2 - 4ac.", "Model geometric, speed, and number applications using quadratic equations."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Factorisation', 'Factorisation rewrites ax^2 + bx + c = 0 as a product of two linear brackets (px + q)(rx + s) = 0 so that setting each bracket to 0 immediately gives both roots.', '1. Splitting the Middle Term:
   - Arrange as ax^2 + bx + c = 0.
   - Find two numbers p, q such that p + q = b and p x q = a x c.
   - Split bx = px + qx, factor by grouping into two identical brackets.
2. Zero-Product Property: If A x B = 0, then A = 0 or B = 0.
3. Missing Constant Term (ax^2 + bx = 0): Factor out x -> x(ax + b) = 0 (do NOT cancel x from both sides or you lose root x = 0!).', '[{"title": "Factorising with Radical Coefficient", "problem": "Solve sqrt(2)x^2 + 7x + 5sqrt(2) = 0 by factorisation.", "steps": ["Product a*c = sqrt(2) x 5sqrt(2) = 10; Sum b = 7 => split as 5x + 2x.", "sqrt(2)x^2 + 2x + 5x + 5sqrt(2) = 0 => sqrt(2)x(x + sqrt(2)) + 5(x + sqrt(2)) = 0.", "(sqrt(2)x + 5)(x + sqrt(2)) = 0."], "solution": "x = -5/sqrt(2) or x = -sqrt(2)", "concept_tag": "factor_surds"}, {"title": "Fractional Quadratic Equation", "problem": "Solve 2x^2 - x + 1/8 = 0 by factorisation.", "steps": ["Multiply through by 8: 16x^2 - 8x + 1 = 0.", "Recognize (4x - 1)^2 = 0 => repeated linear factor."], "solution": "x = 1/4, 1/4 (equal roots)", "concept_tag": "factor_fraction"}]'::jsonb, '[{"kind": "rule", "label": "Middle-Term Split", "expression": "p + q = b  AND  p * q = a * c", "notes": "For ax^2 + bx + c = 0 (a != 0)."}, {"kind": "rule", "label": "Zero-Product Principle", "expression": "A * B = 0  <=>  A = 0 or B = 0", "notes": "Never divide both sides by a variable expression containing x."}]'::jsonb, 'Important Points:
• Two equal roots should be listed twice for completeness (e.g. 1/4, 1/4).
• Multiply out fractions first before attempting middle-term split.

Quick Revision Notes:
• Standardize to ax^2 + bx + c = 0 before splitting.
• Split b into p + q where p*q = a*c.
• Factor out common binomial bracket carefully.
• Use algebraic identities (a +/- b)^2 when constant & leading terms are squares.
• Never cancel x from ax^2 + bx = 0—factor x out so root 0 isn''t lost.

Common Mistakes:
• Dividing x^2 = 5x by x and losing root x = 0.
• Picking p and q such that p*q = c instead of a*c when a != 1.

CBSE Exam Preparation:
• 2-mark NCERT favorite: Solve sqrt(2)x^2 + 7x + 5sqrt(2) = 0 or 100x^2 - 20x + 1 = 0.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Quadratic formula', 'When middle-term splitting looks tricky or gives square-root answers, Sridharacharya''s quadratic formula directly computes the exact roots of any ax^2 + bx + c = 0 from a, b, and c alone.', '1. Derivation Summary (Completing the Square): Dividing ax^2 + bx + c = 0 by a != 0 and completing (x + b/(2a))^2 = (b^2 - 4ac)/(4a^2) yields the universal quadratic formula.
2. Formula: x = [-b +/- sqrt(b^2 - 4ac)] / (2a).
3. Procedure:
   - Write in standard form ax^2 + bx + c = 0.
   - Compute discriminant D = b^2 - 4ac first.
   - If D >= 0, substitute into (-b +/- sqrt(D)) / (2a).', '[{"title": "Solving Rational Equation Using Quadratic Formula", "problem": "Solve 1/x - 1/(x - 2) = 3 (x != 0, 2).", "steps": ["Take LCM: [(x - 2) - x] / [x(x - 2)] = 3 => -2 = 3(x^2 - 2x).", "Rearrange: 3x^2 - 6x + 2 = 0 (a = 3, b = -6, c = 2).", "D = (-6)^2 - 4(3)(2) = 36 - 24 = 12.", "x = (6 +/- sqrt(12)) / 6 = (6 +/- 2sqrt(3)) / 6 = (3 +/- sqrt(3)) / 3."], "solution": "x = (3 + sqrt(3))/3 or (3 - sqrt(3))/3", "concept_tag": "qformula_rational"}, {"title": "Irrational Roots Verification", "problem": "Find roots of 4x^2 + 4sqrt(3)x + 3 = 0 using the quadratic formula.", "steps": ["a = 4, b = 4sqrt(3), c = 3.", "D = (4sqrt(3))^2 - 4(4)(3) = 48 - 48 = 0.", "x = (-4sqrt(3) +/- 0) / (2 * 4) = -sqrt(3) / 2."], "solution": "x = -sqrt(3)/2, -sqrt(3)/2", "concept_tag": "qformula_zero_disc"}]'::jsonb, '[{"kind": "formula", "label": "Quadratic Formula (Sridharacharya)", "expression": "x = (-b +/- sqrt(b^2 - 4ac)) / (2a)", "notes": "Valid when a != 0 and D = b^2 - 4ac >= 0."}, {"kind": "formula", "label": "Denominator Sign Check", "expression": "If equation is 1/(x+a) - 1/(x+b) = c, clear denominators to standard quadratic", "notes": "Exclude values making any denominator zero."}]'::jsonb, 'Important Points:
• The entire numerator (-b +/- sqrt(D)) sits over 2a—do NOT put 2a only under sqrt(D)!
• Simplify sqrt(D) completely before cancelling common factors from numerator and denominator.

Quick Revision Notes:
• Convert rational/fractional forms to ax^2 + bx + c = 0 first.
• Identify a, b, c with signs.
• Calculate D = b^2 - 4ac before substituting.
• If D < 0, state ''no real roots exist''.
• Cancel common factor across BOTH -b and +/- sqrt(D) together.

Common Mistakes:
• Writing -b +/- sqrt(D)/(2a) instead of dividing -b by 2a as well.
• Cancelling 2 with -b alone while forgetting sqrt(D) term.

CBSE Exam Preparation:
• 3-mark standard CBSE problem: Solve 1/(x+4) - 1/(x-7) = 11/30.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Nature of roots', 'The quantity D = b^2 - 4ac inside the square root acts as a root detector: its sign instantly tells us whether a quadratic equation has two distinct real roots, two equal real roots, or no real roots.', 'In the quadratic formula x = (-b +/- sqrt(b^2 - 4ac)) / (2a), the expression under the square root sign decides everything because square roots behave differently for positive, zero, and negative values.
1. When D = b^2 - 4ac > 0: sqrt(D) is a positive real number, giving two distinct real roots (-b + sqrt(D))/(2a) and (-b - sqrt(D))/(2a). Graphically, y = ax^2 + bx + c cuts the x-axis at two points.
2. When D = 0: sqrt(D) = 0, so both roots coincide into two equal real roots, each equal to -b/(2a). The parabola touches the x-axis at one point.
3. When D < 0: sqrt(D) is not a real number, so the equation has no real roots.
4. Note: Problems stating ''equal roots'' use D = 0, while ''real roots'' includes both distinct and equal cases, so use D >= 0.', '[{"title": "Finding Parameter k for Equal Roots", "problem": "Find the values of k so that kx(x - 2) + 6 = 0 has two equal roots.", "steps": ["Expand to standard form: kx^2 - 2kx + 6 = 0 (k != 0).", "For equal roots, D = 0: (-2k)^2 - 4(k)(6) = 0 => 4k^2 - 24k = 0.", "Factor: 4k(k - 6) = 0 => k = 0 or k = 6. Reject k = 0 (not quadratic)."], "solution": "k = 6", "concept_tag": "equal_roots_k"}, {"title": "Testing Possibility of Real Design", "problem": "Is it possible to design a rectangular mango grove whose length is twice its breadth and area is 800 m^2?", "steps": ["Let breadth = x m, length = 2x m -> 2x^2 = 800 => x^2 - 400 = 0.", "D = 0^2 - 4(1)(-400) = 1600 > 0 -> real positive root x = 20 exists."], "solution": "Yes; breadth = 20 m, length = 40 m.", "concept_tag": "real_roots_design"}]'::jsonb, '[{"kind": "formula", "label": "Discriminant", "expression": "D = b^2 - 4ac", "notes": "D > 0 (2 distinct real), D = 0 (2 equal real), D < 0 (no real)."}, {"kind": "rule", "label": "Equal Roots Value", "expression": "When D = 0: x = -b / (2a)", "notes": "Leading coefficient a must remain non-zero!"}]'::jsonb, 'Important Points:
• Always reject k = 0 if k sits in the x^2 coefficient (otherwise the equation ceases to be quadratic!).
• ''Real roots exist'' means D >= 0, not only D > 0.

Quick Revision Notes:
• Compute D = b^2 - 4ac cleanly with parentheses around negative b.
• D > 0 => two distinct real roots.
• D = 0 => two equal real roots (-b/2a).
• D < 0 => no real roots.
• Never accept k value that makes coefficient of x^2 equal to 0.

Common Mistakes:
• Writing (-2k)^2 as -4k^2 instead of +4k^2.
• Keeping k = 0 as a valid answer in kx^2 - 2kx + 6 = 0.

CBSE Exam Preparation:
• 2–3 mark top board question: Determine k for equal roots or test D >= 0 in feasibility word problems.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Real roots and applications', 'Quadratic equations model area problems, Pythagorean right triangles, water-tap filling rates, and speed-time journeys where changing speed shifts travel time.', 'Key Application Frameworks:
1. Area/Geometry: Relate length, breadth, hypotenuse (c^2 = a^2 + b^2).
2. Speed-Time Shift: If speed increases by delta_v over distance d, time decreases by delta_t: d/v - d/(v + delta_v) = delta_t.
3. Two-Tap Work Rate: If smaller tap takes x h and larger takes y h, combined 1-hour work is 1/x + 1/y = 1/T.
4. Always discard negative roots when representing length, age, or speed.', '[{"title": "Uniform Speed Journey Problem", "problem": "A train travels 360 km at uniform speed. If speed had been 5 km/h more, it would have taken 1 hour less. Find train speed.", "steps": ["Let normal speed = x km/h (x > 0). Eq: 360/x - 360/(x + 5) = 1.", "360[5] = x(x + 5) => x^2 + 5x - 1800 = 0.", "(x + 45)(x - 40) = 0 => x = 40 (reject -45)."], "solution": "40 km/h", "concept_tag": "quad_train_speed"}, {"title": "Two Water Taps Filling Tank", "problem": "Two taps together fill a tank in 75/8 hours. Larger tap takes 10 hours less than smaller tap alone. Find individual times.", "steps": ["Let smaller tap take x h (x > 10), larger take (x - 10) h.", "1/x + 1/(x - 10) = 8/75 => (2x - 10) / [x(x - 10)] = 8/75.", "4x^2 - 115x + 375 = 0 => (4x - 15)(x - 25) = 0 => x = 25 (reject 3.75 since x - 10 < 0)."], "solution": "Smaller tap = 25 hours, Larger tap = 15 hours", "concept_tag": "quad_water_taps"}]'::jsonb, '[{"kind": "formula", "label": "Time-Difference Speed Model", "expression": "d/v - d/(v + dv) = dt", "notes": "Larger denominator means SMALLER time—put slower time first!"}, {"kind": "formula", "label": "Combined Work Rate", "expression": "1/t1 + 1/t2 = 1/T_together", "notes": "Rates add, times do NOT add directly."}]'::jsonb, 'Important Points:
• Check domain constraints (e.g. if larger tap is x - 10, x must exceed 10 so neither tap has negative time).
• In speed difference problems, (Distance / Slower Speed) - (Distance / Faster Speed) = +dt.

Quick Revision Notes:
• Name the base unknown x cleanly with units.
• Write slower time BEFORE faster time when subtracting.
• Invert times into per-hour work fractions (1/x) for pipe/tap problems.
• Solve quadratic and test all roots against physical positivity.
• State final answer with proper units (km/h, hours, cm, m).

Common Mistakes:
• Reversing subtraction order (d/(v+5) - d/v = +1), producing negative/unreal quadratic.
• Keeping x = 15/4 = 3.75 h in tap problems even though x - 10 becomes negative.

CBSE Exam Preparation:
• 5-mark CBSE case-study/long question: Train/flight speed shift and two-tap tank filling.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 5: Arithmetic Progressions
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 5, 'Arithmetic Progressions', 'Analyze sequences with a constant common difference d, compute nth terms, find partial sums, and apply APs to real patterns.', '["Identify an AP using constant common difference d.", "Find the nth term a_n = a + (n - 1)d from start or end.", "Calculate the sum of first n terms S_n and solve word problems."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'General term', 'An Arithmetic Progression (AP) grows or shrinks by adding the exact same number d every step. The general term formula jumps straight to any position n without listing all terms in between.', '1. Common Difference: d = a_{k+1} - a_k (can be positive, zero, or negative).
2. General Term from Start: a_n = a + (n - 1)d, where a is first term and n is a natural number.
3. Term from End: Counting from last term l with common difference d, the nth term from the end is l - (n - 1)d.
4. Membership Check: Solve a_n = x for n; x belongs to the AP ONLY if n is a positive integer.', '[{"title": "Finding an Unknown Term & Position", "problem": "Which term of the AP 21, 18, 15, ... is -81?", "steps": ["Given: a = 21, d = 18 - 21 = -3, a_n = -81.", "Formula: a_n = a + (n - 1)d => -81 = 21 + (n - 1)(-3).", "-102 = -3(n - 1) => n - 1 = 34 => n = 35."], "solution": "35th term is -81", "concept_tag": "ap_which_term"}, {"title": "Finding AP from Two Given Terms", "problem": "Determine the AP whose 3rd term is 5 and 7th term is 9.", "steps": ["a + 2d = 5 and a + 6d = 9.", "Subtract: 4d = 4 => d = 1.", "Substitute: a = 5 - 2(1) = 3."], "solution": "AP is 3, 4, 5, 6, ...", "concept_tag": "ap_from_two_terms"}]'::jsonb, '[{"kind": "formula", "label": "nth Term of an AP", "expression": "a_n = a + (n - 1)d", "notes": "a = first term, d = common difference, n >= 1 integer."}, {"kind": "formula", "label": "nth Term from the End", "expression": "a_n(from end) = l - (n - 1)d", "notes": "l = last term of finite AP."}]'::jsonb, 'Important Points:
• Common difference d = (later term) - (previous term), NEVER previous - later.
• If n solves to a fraction or negative number, that value is NOT in the AP.

Quick Revision Notes:
• Test AP by checking a2 - a1 = a3 - a2.
• d > 0 increasing AP; d = 0 constant AP; d < 0 decreasing AP.
• a_n = a + (n - 1)d.
• Term from end: l - (n - 1)d.
• n must always be a positive integer.

Common Mistakes:
• Writing d = 18 - 21 as +3 instead of -3.
• Using nd instead of (n - 1)d in a_n.

CBSE Exam Preparation:
• 2–3 mark regular: Find first negative term (set a_n < 0) or term from the end.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 5
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Sum of the first n terms', 'Gauss''s pairing trick adds the first term and last term repeatedly to find the sum of n terms of any AP in seconds, without manually adding hundreds of numbers.', '1. Sum Formulas:
   - When a, d, n are known: S_n = (n/2)[2a + (n - 1)d].
   - When first term a and last term l (= a_n) are known: S_n = (n/2)(a + l).
2. Recovering Term from Sum: For any sequence, a_n = S_n - S_{n-1} (with a_1 = S_1). Common difference d = a_2 - a_1 = S_2 - 2S_1.', '[{"title": "Sum Using First and Last Terms", "problem": "Find the sum: 34 + 32 + 30 + ... + 10.", "steps": ["Given: a = 34, d = -2, l = 10.", "Find n: 10 = 34 + (n - 1)(-2) => n - 1 = 12 => n = 13.", "S_13 = (13/2)(34 + 10) = (13/2)(44) = 13 x 22 = 286."], "solution": "Sum = 286", "concept_tag": "ap_sum_last"}, {"title": "Finding Number of Terms n for Target Sum", "problem": "How many terms of the AP 9, 17, 25, ... must be taken to give a sum of 636?", "steps": ["Given: a = 9, d = 8, S_n = 636.", "636 = (n/2)[18 + 8(n - 1)] => 636 = n(4n + 5) => 4n^2 + 5n - 636 = 0.", "(4n + 53)(n - 12) = 0 => n = 12 (reject negative fraction)."], "solution": "12 terms", "concept_tag": "ap_find_n_from_sum"}]'::jsonb, '[{"kind": "formula", "label": "Sum of First n Terms", "expression": "S_n = (n/2)[2a + (n - 1)d] = (n/2)(a + l)", "notes": "a = first term, d = common difference, l = last term, n = number of terms."}, {"kind": "formula", "label": "Term from Sum Formula", "expression": "a_n = S_n - S_{n-1}  (and a_1 = S_1)", "notes": "Useful when S_n is given as an algebraic expression like 4n - n^2."}]'::jsonb, 'Important Points:
• Two positive n solutions can BOTH be valid if the AP turns negative and late negative terms cancel earlier positive ones!
• Sum of first n positive integers = n(n + 1)/2.

Quick Revision Notes:
• S_n = (n/2)[2a + (n-1)d].
• Use S_n = (n/2)(a + l) when first & last terms are known.
• Find n first if l is given instead of n.
• a_n = S_n - S_{n-1} for all n >= 2.
• Reject negative or non-integer n when solving quadratic for n.

Common Mistakes:
• Writing (n/2)[a + (n-1)d]—forgetting the 2 before a!
• Confusing S_n (sum) with a_n (nth term) in word problems.

CBSE Exam Preparation:
• 3-mark standard: Given S_n = 4n - n^2, find S_1, a_2, a_3, and a_n.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 5
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Applications of arithmetic progressions', 'Whenever a practical value grows by equal steps—such as annual salary increments, stacked logs, ladder rungs, or multiples within a range—an AP calculates totals and counts effortlessly.', '1. Counting Multiples: Find smallest multiple >= lower bound (a) and largest <= upper bound (l), then solve l = a + (n - 1)d.
2. Stacking / Rows: Treat each row as a term a_k and sum S_n.
3. Three-Term Selection: When sum of 3 AP numbers is given, choose (a - d), a, (a + d) so d cancels immediately!', '[{"title": "Counting Multiples in a Range", "problem": "How many multiples of 4 lie between 10 and 250?", "steps": ["First multiple > 10 is 12; last < 250 is 248 (d = 4).", "248 = 12 + (n - 1)4 => 236 = 4(n - 1) => n - 1 = 59 => n = 60."], "solution": "60 multiples of 4", "concept_tag": "ap_multiples"}, {"title": "Stacking Logs Problem", "problem": "200 logs are stacked: 20 in bottom row, 19 in next, 18 in next, etc. How many rows and how many logs in top row?", "steps": ["a = 20, d = -1, S_n = 200.", "200 = (n/2)[40 + (n - 1)(-1)] => n^2 - 41n + 400 = 0 => (n - 16)(n - 25) = 0.", "At n = 25, a_25 = 20 - 24 = -4 (impossible!). So n = 16, top row a_16 = 20 - 15 = 5 logs."], "solution": "16 rows; 5 logs in top row", "concept_tag": "ap_logs_stack"}]'::jsonb, '[{"kind": "formula", "label": "Multiples Count Formula", "expression": "n = ((l - a) / d) + 1", "notes": "l = last multiple in range, a = first multiple, d = step."}, {"kind": "rule", "label": "Symmetric AP Selection", "expression": "3 terms: a-d, a, a+d", "notes": "Common difference d cancels cleanly when sum is given."}]'::jsonb, 'Important Points:
• Always test both quadratic solutions of n to see if a_n becomes physically impossible (negative logs/rungs).
• Check ''between 10 and 250'' (strictly inside) vs ''from 10 to 250'' (inclusive).

Quick Revision Notes:
• Identify first term a and step d cleanly from context.
• Check endpoints when counting multiples.
• Test both roots of n for physical feasibility.
• Use (a-d, a, a+d) when 3 terms'' sum is given.
• State final answer in units (Rs, rows, logs, cm).

Common Mistakes:
• Accepting n = 25 in the logs puzzle without checking a_25 < 0.
• Forgetting ''+1'' when counting terms from a to l.

CBSE Exam Preparation:
• 4/5-mark CBSE case-study favorite: Auditorium seats, running practice, or savings/installments.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 5
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 6: Coordinate Geometry
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 6, 'Coordinate Geometry', 'Measure distances between points and find internal division coordinates using Cartesian coordinate formulas.', '["Compute distances between two points and classify triangles/quadrilaterals.", "Test collinearity using distance sums.", "Apply the section formula and midpoint formula for internal division."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Distance formula', 'The distance formula finds the straight-line length between any two points (x1, y1) and (x2, y2) on a coordinate grid by turning horizontal and vertical gaps into a right triangle.', '1. Formula: PQ = sqrt((x2 - x1)^2 + (y2 - y1)^2). Distance from origin (0, 0) to (x, y) is sqrt(x^2 + y^2).
2. Collinearity Check: Three points A, B, C are collinear if the sum of the two shorter distances equals the longest distance (e.g. AB + BC = AC).
3. Polygon Classification:
   - Square: 4 equal sides AND equal diagonals.
   - Rhombus: 4 equal sides AND unequal diagonals.
   - Rectangle: Opposite sides equal AND equal diagonals.
   - Parallelogram: Opposite sides equal AND unequal diagonals.', '[{"title": "Finding an Equidistant Point on x-Axis", "problem": "Find the point on the x-axis which is equidistant from A(2, -5) and B(-2, 9).", "steps": ["Any point on x-axis has form P(x, 0).", "Set PA^2 = PB^2: (x - 2)^2 + (0 + 5)^2 = (x + 2)^2 + (0 - 9)^2.", "x^2 - 4x + 4 + 25 = x^2 + 4x + 4 + 81 => -8x = 56 => x = -7."], "solution": "(-7, 0)", "concept_tag": "equidistant_xaxis"}, {"title": "Verifying Square Using Sides & Diagonals", "problem": "Check if A(1, 7), B(4, 2), C(-1, -1), D(-4, 4) form a square.", "steps": ["AB = sqrt(9+25) = sqrt(34); BC = sqrt(25+9) = sqrt(34); CD = sqrt(9+25) = sqrt(34); DA = sqrt(25+9) = sqrt(34).", "Diagonals: AC = sqrt((-2)^2 + (-8)^2) = sqrt(68); BD = sqrt((-8)^2 + 2^2) = sqrt(68).", "All 4 sides equal AND diagonals equal."], "solution": "Yes, ABCD is a square (sides = sqrt(34), diagonals = sqrt(68)).", "concept_tag": "square_check"}]'::jsonb, '[{"kind": "formula", "label": "Distance Formula", "expression": "d = sqrt((x2 - x1)^2 + (y2 - y1)^2)", "notes": "(x1, y1) and (x2, y2) in Cartesian plane; d >= 0."}, {"kind": "rule", "label": "Point on Axes", "expression": "x-axis point = (x, 0) | y-axis point = (0, y)", "notes": "Squaring distances PA^2 = PB^2 removes square roots cleanly."}]'::jsonb, 'Important Points:
• Check BOTH sides and diagonals to distinguish Square from Rhombus and Rectangle from Parallelogram.
• Square both sides (PA^2 = PB^2) in equidistant locus problems to avoid messy radicals.

Quick Revision Notes:
• d = sqrt((x2-x1)^2 + (y2-y1)^2).
• Distance from origin = sqrt(x^2 + y^2).
• Point on x-axis is (x, 0); on y-axis is (0, y).
• Collinear <=> sum of two smaller segments equals largest.
• Square = equal sides + equal diagonals.

Common Mistakes:
• Forgetting negative signs inside (x2 - (-2))^2 -> writing (x - 2)^2 instead of (x + 2)^2.
• Calling 4 equal sides a square without checking equal diagonals.

CBSE Exam Preparation:
• 3-mark classic: Equidistant point on x/y-axis or relation between x and y for P(x, y) equidistant from two points.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 6
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Section formula for internal division', 'The section formula locates the exact coordinates of a point P sitting between A and B that splits segment AB in a given ratio m1 : m2, acting like a weighted average of the endpoints.', '1. Internal Division: Point P(x, y) dividing A(x1, y1) and B(x2, y2) internally in ratio m1 : m2 has:
   x = (m1*x2 + m2*x1)/(m1 + m2),  y = (m1*y2 + m2*y1)/(m1 + m2).
2. Midpoint Special Case (1:1): ((x1 + x2)/2, (y1 + y2)/2).
3. Finding Unknown Ratio: Assume ratio k : 1 so P = ((k*x2 + x1)/(k + 1), (k*y2 + y1)/(k + 1))—cuts two ratio variables down to one k!
4. Trisection Points: Divide AB in ratios 1:2 and 2:1.', '[{"title": "Finding Ratio of Division by x-Axis", "problem": "Find the ratio in which the x-axis divides segment joining A(1, -5) and B(-4, 5), and find division point.", "steps": ["Let ratio be k : 1; point on x-axis has y = 0.", "Use y-coordinate: (k(5) + 1(-5)) / (k + 1) = 0 => 5k - 5 = 0 => k = 1.", "Ratio is 1 : 1 (midpoint). x = (1 - 4)/2 = -3/2."], "solution": "Ratio 1:1; point is (-3/2, 0)", "concept_tag": "section_ratio_k1"}, {"title": "4th Vertex of Parallelogram Using Midpoints", "problem": "If (1, 2), (4, y), (x, 6), (3, 5) are vertices of a parallelogram taken in order, find x and y.", "steps": ["Diagonals AC and BD bisect each other -> same midpoint!", "Midpoint AC = ((1+x)/2, (2+6)/2) = ((1+x)/2, 4).", "Midpoint BD = ((4+3)/2, (y+5)/2) = (7/2, (y+5)/2).", "Equate: 1+x = 7 => x = 6; y+5 = 8 => y = 3."], "solution": "x = 6, y = 3", "concept_tag": "parallelogram_midpoint"}]'::jsonb, '[{"kind": "formula", "label": "Section Formula (Internal)", "expression": "P(x, y) = ((m1*x2 + m2*x1)/(m1 + m2), (m1*y2 + m2*y1)/(m1 + m2))", "notes": "Cross-multiply m1 with B(x2, y2) and m2 with A(x1, y1)."}, {"kind": "formula", "label": "Midpoint Formula", "expression": "M(x, y) = ((x1 + x2)/2, (y1 + y2)/2)", "notes": "Used heavily for circle diameters and parallelogram diagonals."}]'::jsonb, 'Important Points:
• Use ratio k : 1 whenever asked to find an unknown division ratio.
• Parallelogram/rectangle/square diagonals share the exact same midpoint.

Quick Revision Notes:
• Cross-weight: m1 multiplies x2, m2 multiplies x1.
• Midpoint = average of x''s and average of y''s.
• Trisection uses ratios 1:2 and 2:1.
• To find ratio where x-axis cuts AB, equate y-coordinate to 0; for y-axis, equate x = 0.
• Diagonals of parallelogram bisect each other.

Common Mistakes:
• Swapping indices and writing (m1*x1 + m2*x2)/(m1+m2).
• Forgetting ''3/4 of AB'' means ratio 3:1 (not 3:4!).

CBSE Exam Preparation:
• 3-mark regular: Parallelogram 4th vertex, diameter endpoint from circle center, or axis ratio problem.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 6
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 7: Triangles
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 7, 'Triangles', 'Explore similarity of geometric figures, Thales'' Basic Proportionality Theorem, similarity criteria, area ratios, and Pythagoras theorem.', '["Distinguish congruent and similar polygons.", "Prove and apply the Basic Proportionality Theorem (BPT) and its converse.", "Apply AA/AAA, SSS, and SAS similarity criteria and area/Pythagoras relations."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Similar figures', 'Two figures are similar if they share the exact same shape—like a photograph and its zoomed enlargement—even when their sizes differ. Angles stay unchanged while all lengths scale by one fixed factor.', '1. Formal Polygon Rule: Two polygons with the same number of sides are similar if (i) all corresponding angles are equal, AND (ii) all corresponding sides are in the same proportion (scale factor).
2. Congruent vs Similar: Congruent figures have identical shape AND size (scale factor = 1); therefore every pair of congruent figures is similar, while similar figures are not necessarily congruent.
3. Always Similar Shapes: All circles, all squares, and all equilateral triangles are always similar.', '[{"title": "Distinguishing Polygons (Square vs Rhombus)", "problem": "Are a square of side 3 cm and a rhombus of side 3 cm with a 60° angle similar?", "steps": ["Side ratios are equal (3/3 = 1).", "Angles: Square has 90° angles, rhombus has 60° and 120° angles (NOT equal)."], "solution": "No, they are NOT similar (corresponding angles are unequal).", "concept_tag": "square_vs_rhombus"}, {"title": "Checking Two Polygons for Similarity", "problem": "Quadrilateral ABCD has sides 2, 4, 6, 8 cm and angles 80°, 100°, 85°, 95°. PQRS has sides 3, 6, 9, 12 cm with matching angles. Check similarity.", "steps": ["Check corresponding angles: all matching angles equal.", "Check ratios: 2/3 = 4/6 = 6/9 = 8/12 = 2/3 (constant scale factor)."], "solution": "Yes, ABCD ~ PQRS with scale factor 2:3.", "concept_tag": "polygon_similarity"}]'::jsonb, '[{"kind": "definition", "label": "Similarity of Polygons", "expression": "Corresponding angles equal  AND  Corresponding side ratios constant", "notes": "Both conditions must hold together for polygons >= 4 sides."}, {"kind": "rule", "label": "Always-Similar Families", "expression": "All circles | All squares | All equilateral triangles", "notes": "Rectangles/isosceles triangles are NOT always similar."}]'::jsonb, 'Important Points:
• Equal sides alone (square vs rhombus) or equal angles alone (square vs rectangle) do NOT guarantee similarity for quadrilaterals.
• For triangles only, one condition automatically implies the other.

Quick Revision Notes:
• Same shape (possibly different size) = similar (~).
• Both angles equal AND sides proportional required for polygons.
• All congruent figures are similar, converse is false.
• Circles, squares, and equilateral triangles are always similar.
• Match vertex letters strictly in corresponding order.

Common Mistakes:
• Assuming a rectangle and square are similar because all angles are 90°.
• Confusing ~ (similar) with ≅ (congruent).

CBSE Exam Preparation:
• 1-mark MCQ pattern: Give two different examples of non-similar figures or fill-in-the-blanks on circles/squares.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 7
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Basic Proportionality Theorem', 'Thales'' Basic Proportionality Theorem (BPT) shows that drawing a line parallel to one triangle side slices the other two sides into matching proportions, forming the foundation of triangle similarity.', '1. Theorem 6.1 (BPT): If a line is drawn parallel to one side of a triangle to intersect the other two sides in distinct points, the other two sides are divided in the same ratio: DE || BC => AD/DB = AE/EC.
2. Useful Corollaries (Adding 1 to reciprocal or both sides): AD/AB = AE/AC and DB/AB = EC/AC.
3. Theorem 6.2 (Converse of BPT): If a line divides any two sides of a triangle in the same ratio (AD/DB = AE/EC), then the line is parallel to the third side (DE || BC).', '[{"title": "Computing Missing Segment via BPT", "problem": "In triangle ABC, DE || BC. If AD = 1.5 cm, DB = 3 cm, and AE = 1 cm, find EC.", "steps": ["Given: DE || BC.", "By BPT: AD/DB = AE/EC => 1.5 / 3 = 1 / EC.", "1/2 = 1 / EC => EC = 2 cm."], "solution": "EC = 2 cm", "concept_tag": "bpt_segment"}, {"title": "Trapezium Diagonal Ratio Using BPT", "problem": "ABCD is a trapezium with AB || DC and diagonals meeting at O. Show AO/BO = CO/DO.", "steps": ["Draw EO || AB (so EO || DC) meeting AD at E.", "In triangle DAB: AE/ED = BO/DO. In triangle ADC: AE/ED = AO/CO.", "Equate: AO/CO = BO/DO => AO/BO = CO/DO."], "solution": "Proved AO/BO = CO/DO.", "concept_tag": "bpt_trapezium"}]'::jsonb, '[{"kind": "theorem", "label": "Basic Proportionality Theorem (Thales)", "expression": "DE || BC in triangle ABC  =>  AD/DB = AE/EC", "notes": "Converse: AD/DB = AE/EC => DE || BC."}, {"kind": "formula", "label": "Full-Side BPT Corollaries", "expression": "AD/AB = AE/AC = DE/BC", "notes": "DE/BC follows from AA similarity of triangle ADE ~ triangle ABC."}]'::jsonb, 'Important Points:
• Note: AD/DB = AE/EC uses upper-to-lower pieces, whereas DE/BC must use AD/AB (upper piece to FULL side)!
• BPT proof uses triangle areas sharing base DE between parallel lines DE and BC.

Quick Revision Notes:
• Line parallel to one side divides other two sides in same ratio.
• Converse: equal ratio => line is parallel.
• BPT compares AD/DB = AE/EC.
• Base comparison DE/BC requires AD/AB (full side), NOT AD/DB.
• Key construction for proof: draw perpendiculars EN ⊥ AB and DM ⊥ AC.

Common Mistakes:
• Writing AD/DB = DE/BC (wrong! Should be AD/AB = DE/BC).
• Applying BPT when DE is not proved parallel to BC.

CBSE Exam Preparation:
• 5-mark high-weightage CBSE theorem: State and prove Basic Proportionality Theorem + short numerical.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 7
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Criteria for similarity of triangles', 'Instead of checking all 6 angles and sides, three fast shortcuts—AA/AAA, SSS, and SAS—prove two triangles are similar so we can immediately equate ratios of remaining sides.', '1. AAA / AA Criterion: If two angles of one triangle equal two angles of another, the third automatically matches (angle sum 180°), so the triangles are similar.
2. SSS Criterion: If all three pairs of corresponding sides are in the same ratio, corresponding angles are equal and triangles are similar.
3. SAS Criterion: If ONE angle equals one angle AND the two sides INCLUDING that angle are proportional, triangles are similar.', '[{"title": "Shadow Ratio Using AA Similarity", "problem": "A vertical pole 6 m tall casts a 4 m shadow while a tower casts a 28 m shadow. Find tower height.", "steps": ["Sun rays hit ground at equal elevation angles + vertical angles = 90° -> AA similarity.", "Height_tower / 6 = 28 / 4 => Height_tower = 6 x 7 = 42 m."], "solution": "42 m", "concept_tag": "aa_shadow"}, {"title": "Proving Similarity via SAS Criterion", "problem": "In triangle PQR and triangle ABC, PQ/AB = QR/BC = 2/3 and angle Q = angle B = 50°. Are they similar? Find PR/AC.", "steps": ["Sides around angle Q (PQ, QR) match sides around angle B (AB, BC) in ratio 2:3 -> SAS holds.", "So triangle PQR ~ triangle ABC, hence PR/AC = 2/3."], "solution": "Yes, similar by SAS; PR/AC = 2/3.", "concept_tag": "sas_triangles"}]'::jsonb, '[{"kind": "theorem", "label": "Three Triangle Similarity Tests", "expression": "AA (two angles) | SSS (3 side ratios) | SAS (2 ratios + INCLUDED angle)", "notes": "Always list vertices in matching correspondence!"}, {"kind": "rule", "label": "CSST (Corresponding Parts)", "expression": "Triangle ABC ~ Triangle PQR => A=P, B=Q, C=R and AB/PQ = BC/QR = AC/PR", "notes": "Used after similarity is established."}]'::jsonb, 'Important Points:
• In SAS, the equal angle MUST sit strictly BETWEEN the two proportional sides (ASS is invalid).
• Vertex ordering matters: triangle ABC ~ triangle QRP implies A=Q, B=R, C=P.

Quick Revision Notes:
• AA is sufficient (third angle follows from 180° sum).
• SSS checks all 3 side ratios.
• SAS requires the INCLUDED angle between the two scaled sides.
• Match vertices carefully in A<->P, B<->Q, C<->R order.
• Altitude/median/perimeter ratios of similar triangles equal side scale factor.

Common Mistakes:
• Using SAS when the equal angle is NOT between the proportional sides.
• Writing wrong vertex correspondence (e.g. ABC ~ PQR when angle A = angle Q).

CBSE Exam Preparation:
• 3–4 mark CBSE standard: Prove triangle similarity in intersecting chords, median, or lamppost shadow problems.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 7
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Areas of similar triangles', 'When you double the side lengths of a triangle, its height also doubles—so its area grows by 2 x 2 = 4 times! In general, area ratio equals the SQUARE of corresponding side ratios.', '1. Area Theorem: If triangle ABC ~ triangle PQR, then Area(ABC) / Area(PQR) = (AB/PQ)^2 = (BC/QR)^2 = (CA/RP)^2.
2. Extension: Area ratio also equals the square of ratios of corresponding altitudes, medians, and angle bisectors.
3. Equal-Area Congruence Corollary: If two similar triangles have equal areas, the side ratio^2 = 1 => side ratio = 1 => triangles are congruent.', '[{"title": "Finding Side Given Area Ratio", "problem": "Triangles ABC ~ DEF with Area(ABC) = 64 cm^2, Area(DEF) = 121 cm^2, and EF = 15.4 cm. Find BC.", "steps": ["Area(ABC) / Area(DEF) = (BC / EF)^2 => 64 / 121 = (BC / 15.4)^2.", "Take square root: 8 / 11 = BC / 15.4.", "BC = (8 x 15.4) / 11 = 8 x 1.4 = 11.2 cm."], "solution": "BC = 11.2 cm", "concept_tag": "area_ratio_bc"}, {"title": "Midpoint Triangle Area Ratio", "problem": "D, E, F are midpoints of sides BC, CA, AB of triangle ABC. Find Area(DEF) : Area(ABC).", "steps": ["By Midpoint Theorem, DE = (1/2)AB, EF = (1/2)BC, DF = (1/2)AC => triangle DEF ~ triangle ABC (SSS, side ratio 1:2).", "Area ratio = (1/2)^2 = 1 : 4."], "solution": "1 : 4", "concept_tag": "midpoint_area_ratio"}]'::jsonb, '[{"kind": "theorem", "label": "Similar Triangle Area Theorem", "expression": "Area(ABC) / Area(PQR) = (AB / PQ)^2 = (BC / QR)^2 = (AC / PR)^2", "notes": "Square side ratio -> Area ratio; Square root Area ratio -> Side ratio."}, {"kind": "rule", "label": "Equal-Area Similarity", "expression": "Similar + Equal Area  =>  Congruent (RHS/SSS)", "notes": "Ratio = 1 means all sides are equal."}]'::jsonb, 'Important Points:
• Perimeter ratio = Side ratio; Area ratio = (Side ratio)^2.
• Always square the side ratio—or take square root of the area ratio.

Quick Revision Notes:
• Area ratio = square of corresponding side ratio.
• Also equals square of altitude/median/angle-bisector ratio.
• Perimeter ratio equals side ratio (NOT squared!).
• Two similar triangles of equal area are congruent.
• Watch units (cm^2 for area, cm for sides).

Common Mistakes:
• Forgetting to square the side ratio when finding area ratio.
• Squaring the perimeter ratio or forgetting square root when finding a side.

CBSE Exam Preparation:
• 1–2 mark MCQ/short answer: Ratio of areas given side/median ratio 4:9 (answer 16:81).', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 7
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 5, 'Pythagoras theorem and its converse', 'In every right-angled triangle, the square on the longest side (hypotenuse) equals the sum of squares on the other two legs—and conversely, if sides obey c^2 = a^2 + b^2, the triangle must contain a 90° angle.', '1. Pythagoras Theorem: In triangle ABC right-angled at B, AC^2 = AB^2 + BC^2 (proved by drawing BD ⊥ AC so triangle ADB ~ ABC and triangle BDC ~ ABC).
2. Converse: If in a triangle, square of one side equals sum of squares of the other two sides, then the angle opposite the first side is 90°.
3. Right-Triangle Altitude Identity: BD^2 = AD x DC when BD ⊥ AC in right triangle ABC.', '[{"title": "Ladder Leaning Against Wall", "problem": "A 10 m ladder reaches a window 8 m above ground. Find distance of ladder foot from wall base.", "steps": ["Right triangle with hypotenuse c = 10 m, vertical leg a = 8 m.", "b = sqrt(10^2 - 8^2) = sqrt(100 - 64) = sqrt(36) = 6 m."], "solution": "6 m", "concept_tag": "ladder_pythagoras"}, {"title": "Checking Right Triangle via Converse", "problem": "A triangle has sides 13 cm, 12 cm, and 5 cm. Is it right-angled? Which angle is 90°?", "steps": ["Longest side = 13 cm -> 13^2 = 169.", "Sum of squares of other two: 12^2 + 5^2 = 144 + 25 = 169.", "Equal -> right-angled opposite the 13 cm side."], "solution": "Yes, right triangle (90° opposite the 13 cm hypotenuse).", "concept_tag": "converse_pythagoras"}]'::jsonb, '[{"kind": "theorem", "label": "Pythagoras & Converse", "expression": "Angle B = 90°  <=>  AC^2 = AB^2 + BC^2", "notes": "Hypotenuse is ALWAYS the side opposite 90° (longest side)."}, {"kind": "formula", "label": "Equilateral Altitude & Rhombus Identity", "expression": "Equilateral altitude = (sqrt(3)/2)a | Rhombus: 4a^2 = d1^2 + d2^2", "notes": "Derived directly from right-angled half-triangles."}]'::jsonb, 'Important Points:
• Only the LONGEST side can be tested as c in c^2 = a^2 + b^2.
• In a rhombus, diagonals bisect each other at 90°, giving 4(side)^2 = d1^2 + d2^2.

Quick Revision Notes:
• Hypotenuse^2 = Base^2 + Perpendicular^2.
• Converse proves an angle equals 90°.
• Standard Pythagorean triples: (3,4,5), (5,12,13), (8,15,17), (7,24,25).
• Equilateral triangle: 3*(side)^2 = 4*(altitude)^2.
• Rhombus: sum of squares of sides = sum of squares of diagonals (4a^2 = d1^2 + d2^2).

Common Mistakes:
• Testing the smaller side as c in the converse check.
• Forgetting that in an equilateral triangle altitude splits the base in half (a/2).

CBSE Exam Preparation:
• 3–4 mark board pattern: Prove 3a^2 = 4h^2 or rhombus 4a^2 = d1^2 + d2^2.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 7
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 8: Circles
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 8, 'Circles', 'Understand tangent lines to a circle, perpendicularity at the point of contact, and equal tangent lengths from an external point.', '["Distinguish secants and tangents to a circle.", "Prove and apply that the tangent at any point is perpendicular to the radius through the contact point.", "Prove and apply that tangents drawn from an external point are equal in length."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Tangent to a circle', 'A tangent is a straight line that grazes a circle at exactly one point—the point of contact—unlike a secant, which slices straight through the circle at two distinct points.', '1. Three Line-Circle Positions:
   - Non-intersecting: 0 common points.
   - Secant: intersects circle at 2 distinct points.
   - Tangent: touches circle at 1 point (limiting case of a secant when the two chord endpoints merge).
2. Parallel Tangents Property: Exactly 2 tangents can be parallel to a given secant/tangent, touching the circle at opposite ends of a diameter.', '[{"title": "Number of Tangents from Inside / On / Outside", "problem": "How many tangents can be drawn to a circle from a point (i) inside, (ii) on, and (iii) outside the circle?", "steps": ["Point inside: every line cuts the circle at 2 points -> 0 tangents.", "Point on circle: 1 unique tangent.", "Point outside: 2 tangents of equal length."], "solution": "(i) 0 tangents, (ii) 1 tangent, (iii) 2 tangents", "concept_tag": "tangent_counts"}, {"title": "Secant-Tangent Length Problem", "problem": "A chord AB of length 8 cm lies in a circle of radius 5 cm. What is the distance of the chord from center O?", "steps": ["Perpendicular OM from O bisects AB -> AM = 4 cm.", "OM = sqrt(OA^2 - AM^2) = sqrt(25 - 16) = 3 cm."], "solution": "3 cm from center", "concept_tag": "chord_distance"}]'::jsonb, '[{"kind": "definition", "label": "Tangent vs Secant", "expression": "Tangent: 1 point of contact | Secant: 2 intersection points", "notes": "Point of contact is common to both circle and tangent line."}, {"kind": "rule", "label": "Parallel Tangents", "expression": "Maximum parallel tangents to a circle = 2 (distance between them = diameter 2r)", "notes": "Contact points are endpoints of a diameter."}]'::jsonb, 'Important Points:
• Distance between two parallel tangents to a circle of radius r is always equal to its diameter 2r.
• At any given point ON a circle, there exists one and only one tangent.

Quick Revision Notes:
• Tangent touches at 1 point; secant cuts at 2 points.
• 0 tangents from interior point; 1 from circle point; 2 from exterior point.
• Infinitely many tangents exist around a full circle.
• At most 2 tangents can be parallel to a given line.
• Distance between two parallel tangents = 2r (diameter).

Common Mistakes:
• Confusing chord/secant (interior segment vs line) with tangent.
• Saying a circle can have infinitely many parallel tangents simultaneously (only 2!).

CBSE Exam Preparation:
• 1-mark MCQs: Number of tangents, distance between two parallel tangents given radius r.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 8
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Theorems related to tangents', 'Theorem 10.1 proves that the radius drawn to the point of contact ALWAYS hits the tangent at an exact 90° angle, turning every radius-tangent diagram into a right triangle.', '1. Theorem 10.1: The tangent at any point of a circle is perpendicular to the radius through the point of contact (OP ⊥ XY at P).
2. Proof Idea: Pick any point Q != P on tangent XY. Since Q lies outside the circle, OQ > radius OP. Because OP is the shortest segment from O to line XY, OP ⊥ XY.
3. Concentric Circle Application: In two concentric circles (R > r), a chord of the larger circle touching the smaller circle is bisected at the point of contact (by Theorem 10.1 + perpendicular from center bisects chord): chord length = 2*sqrt(R^2 - r^2).', '[{"title": "Right Triangle with Tangent & Radius", "problem": "A tangent PQ at P to a circle of radius 5 cm meets a line through O at Q so OQ = 12 cm. Find PQ.", "steps": ["By Theorem 10.1, angle OPQ = 90°.", "In right triangle OPQ: PQ = sqrt(OQ^2 - OP^2) = sqrt(144 - 25) = sqrt(119) cm."], "solution": "sqrt(119) cm", "concept_tag": "thm10_1_pq"}, {"title": "Concentric Circles Tangent Chord", "problem": "Two concentric circles have radii 5 cm and 3 cm. Find length of chord of larger circle touching smaller circle.", "steps": ["Tangent AB touches inner circle at P -> OP ⊥ AB and AP = PB.", "AP = sqrt(OA^2 - OP^2) = sqrt(25 - 9) = 4 cm.", "Full chord AB = 2 x 4 = 8 cm."], "solution": "8 cm", "concept_tag": "concentric_chord"}]'::jsonb, '[{"kind": "theorem", "label": "Tangent-Radius Perpendicularity (Thm 10.1)", "expression": "OP ⊥ Tangent at point of contact P => angle OPQ = 90°", "notes": "Use Pythagoras OQ^2 = OP^2 + PQ^2."}, {"kind": "formula", "label": "Concentric Tangent Chord", "expression": "Chord length = 2 * sqrt(R^2 - r^2)", "notes": "R = outer radius, r = inner radius."}]'::jsonb, 'Important Points:
• The 90° angle ALWAYS forms at the point of contact P, NEVER at external point Q or center O.
• In concentric circles, remember to double half-chord AP -> AB = 2*AP.

Quick Revision Notes:
• Radius through point of contact is perpendicular to tangent (90°).
• Shortest distance from point to line is perpendicular.
• Right triangle OPQ lets us compute tangent length, radius, or center distance.
• Concentric chord touching inner circle is bisected at point of contact.
• Chord length = 2*sqrt(R^2 - r^2).

Common Mistakes:
• Putting 90° at external point Q instead of contact point P.
• Reporting half-chord 4 cm instead of full chord 8 cm in concentric circle problems.

CBSE Exam Preparation:
• 2–3 mark CBSE regular: Concentric circles chord or Theorem 10.1 proof.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 8
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Tangents from an external point', 'Theorem 10.2 guarantees that any two tangents drawn from the same external point P to a circle have identical lengths (PA = PB), unlocking symmetric angle and perimeter proofs.', '1. Theorem 10.2: Lengths of tangents drawn from an external point P to a circle are equal (PA = PB).
2. Proof (RHS Congruence): Join OA, OB, OP. Angle OAP = Angle OBP = 90° (Thm 10.1), OA = OB (radii), OP = OP (common) -> Triangle OAP ≅ Triangle OBP -> PA = PB and OP bisects angle APB and angle AOB.
3. Supplementary Angle Rule: In cyclic-like quad OAPB, angle AOB + angle APB = 180°.
4. Circumscribed Polygon Identities: Quadrilateral ABCD touching a circle satisfies AB + CD = BC + DA; any parallelogram circumscribing a circle must be a rhombus.', '[{"title": "Angle Between Two Tangents", "problem": "From external point P, tangents PA and PB to center O satisfy angle APB = 70°. Find angle OAB.", "steps": ["angle AOB = 180° - 70° = 110°.", "In isosceles triangle OAB (OA = OB), angle OAB = angle OBA = (180° - 110°)/2 = 35°."], "solution": "angle OAB = 35°", "concept_tag": "tangent_angle_oab"}, {"title": "Circumscribed Quadrilateral Side Length", "problem": "Quadrilateral ABCD circumscribes a circle. If AB = 6 cm, BC = 7 cm, CD = 4 cm, find AD.", "steps": ["Opposite sides have equal sums: AB + CD = BC + DA.", "6 + 4 = 7 + AD => AD = 3 cm."], "solution": "AD = 3 cm", "concept_tag": "quad_circumscribe"}]'::jsonb, '[{"kind": "theorem", "label": "Equal Tangents Theorem (Thm 10.2)", "expression": "PA = PB  and  angle APO = angle BPO", "notes": "P = external point; A, B = points of contact."}, {"kind": "formula", "label": "Supplementary Angle & Quad Identities", "expression": "angle AOB + angle APB = 180°  |  AB + CD = BC + DA", "notes": "Also: angle OAB = (1/2) * angle APB!"}]'::jsonb, 'Important Points:
• Shortcut: angle OAB is ALWAYS half of angle APB!
• In triangle ABC touching a circle at D, E, F: perimeter = 2 x (tangent from A + tangent segments from B/C).

Quick Revision Notes:
• Two tangents from external point have equal lengths: PA = PB.
• Proof uses RHS congruence of right triangles OAP and OBP.
• Central angle AOB and tangent angle APB are supplementary (sum 180°).
• Circumscribed quadrilateral: AB + CD = BC + DA.
• Circumscribed parallelogram is always a rhombus.

Common Mistakes:
• Assuming angle AOB = angle APB instead of 180° - angle APB.
• Forgetting to match adjacent equal tangent pairs around polygon corners (DR = DS, CR = CQ, BP = BQ, AP = AS).

CBSE Exam Preparation:
• 4/5-mark high-frequency CBSE proof: Prove Thm 10.2, or prove circumscribed parallelogram is a rhombus, or triangle ABC with incircle of radius 4 cm.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 8
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 9: Introduction to Trigonometry
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 9, 'Introduction to Trigonometry', 'Define the six trigonometric ratios in a right triangle, evaluate standard angles 30°, 45°, 60°, and prove fundamental identities.', '["Define sin, cos, tan, cosec, sec, and cot ratios of an acute angle.", "Evaluate trigonometric expressions at 0°, 30°, 45°, 60°, and 90°.", "Prove and apply the three Pythagorean trigonometric identities."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Trigonometric ratios', 'Trigonometric ratios compare the sides of a right-angled triangle relative to a chosen acute angle. Because similar right triangles share identical side ratios, sin, cos, and tan depend ONLY on the angle, not the triangle''s size.', '1. Side Naming Relative to Acute Angle A:
   - Hypotenuse (H): opposite 90° (always longest).
   - Opposite / Perpendicular (P): side facing angle A.
   - Adjacent / Base (B): non-hypotenuse side touching angle A.
2. Six Ratios: sin A = P/H, cos A = B/H, tan A = P/B = sin A/cos A; reciprocals cosec A = H/P = 1/sin A, sec A = H/B = 1/cos A, cot A = B/P = 1/tan A = cos A/sin A.
3. Bounds: For acute angles, sin A <= 1 and cos A <= 1 (since P, B <= H), while sec A >= 1 and cosec A >= 1.', '[{"title": "Finding Ratios from Hypotenuse & One Leg", "problem": "In triangle ABC right-angled at B, AB = 24 cm and BC = 7 cm. Find sin A, cos A, and sin C, cos C.", "steps": ["Find AC = sqrt(24^2 + 7^2) = sqrt(576 + 49) = 25 cm.", "Relative to A: Opp = BC = 7, Adj = AB = 24 -> sin A = 7/25, cos A = 24/25.", "Relative to C: Opp = AB = 24, Adj = BC = 7 -> sin C = 24/25, cos C = 7/25."], "solution": "sin A = 7/25, cos A = 24/25; sin C = 24/25, cos C = 7/25", "concept_tag": "trig_ratios_triangle"}, {"title": "Finding Remaining Ratios Using Scaling Factor k", "problem": "If cot theta = 7/8, evaluate [(1 + sin theta)(1 - sin theta)] / [(1 + cos theta)(1 - cos theta)].", "steps": ["Let Adj = 7k, Opp = 8k -> H = sqrt(49k^2 + 64k^2) = sqrt(113)k.", "sin theta = 8/sqrt(113), cos theta = 7/sqrt(113).", "Expression = (1 - sin^2 theta)/(1 - cos^2 theta) = (1 - 64/113)/(1 - 49/113) = 49/64."], "solution": "49 / 64", "concept_tag": "trig_ratio_k"}]'::jsonb, '[{"kind": "definition", "label": "Six Trigonometric Ratios", "expression": "sin A = P/H, cos A = B/H, tan A = P/B | cosec = 1/sin, sec = 1/cos, cot = 1/tan", "notes": "P = side opposite angle A, B = side adjacent to angle A, H = hypotenuse."}, {"kind": "formula", "label": "Quotient Identities", "expression": "tan A = sin A / cos A  |  cot A = cos A / sin A", "notes": "Notice sin A and cos A never exceed 1 for acute angles."}]'::jsonb, 'Important Points:
• Opposite and Adjacent sides SWAP when switching from angle A to angle C in the same triangle!
• When a ratio like 3/4 is given, write sides as 3k and 4k (ratio does not fix side lengths alone).

Quick Revision Notes:
• Identify H, P (opposite), and B (adjacent) for the target angle first.
• SOH-CAH-TOA: sin=P/H, cos=B/H, tan=P/B.
• tan A = sin A / cos A; cot A = cos A / sin A.
• sin A and cos A are always <= 1; sec A and cosec A >= 1.
• Wait—tan A can take ANY positive real value.

Common Mistakes:
• Treating the vertical side as Opposite for both angle A and angle C.
• Writing sin A = 4/3 (impossible since P <= H).

CBSE Exam Preparation:
• 2–3 mark pattern: Right triangle ratio evaluation switching between angle A and angle C.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Ratios of 30°, 45° and 60°', 'Exact trigonometric values for 30°, 45°, and 60° come directly from simple geometry: cutting an equilateral triangle in half gives 30°-60°-90°, while splitting a square gives 45°-45°-90°.', '1. Table Summary:
   - sin: 0°->0, 30°->1/2, 45°->1/sqrt(2), 60°->sqrt(3)/2, 90°->1
   - cos: 0°->1, 30°->sqrt(3)/2, 45°->1/sqrt(2), 60°->1/2, 90°->0
   - tan: 0°->0, 30°->1/sqrt(3), 45°->1, 60°->sqrt(3), 90°->not defined
2. Complementary Trends (0° to 90°): sin and tan increase; cos decreases. sin theta = cos theta only at 45°.', '[{"title": "Numerical Evaluation Using Standard Table", "problem": "Evaluate (sin 30° + tan 45° - cosec 60°) / (sec 30° + cos 60° + cot 45°).", "steps": ["Substitute: sin 30° = 1/2, tan 45° = 1, cosec 60° = 2/sqrt(3), sec 30° = 2/sqrt(3), cos 60° = 1/2, cot 45° = 1.", "Num = 3/2 - 2/sqrt(3) = (3sqrt(3) - 4)/(2sqrt(3)). Den = 3/2 + 2/sqrt(3) = (3sqrt(3) + 4)/(2sqrt(3)).", "Divide and rationalize: (3sqrt(3) - 4)^2 / (27 - 16) = (43 - 24sqrt(3)) / 11."], "solution": "(43 - 24sqrt(3)) / 11", "concept_tag": "standard_table_eval"}, {"title": "Solving Angles A and B Simultaneously", "problem": "If sin(A - B) = 1/2 and cos(A + B) = 1/2 (0° < A + B <= 90°, A > B), find A and B.", "steps": ["sin 30° = 1/2 => A - B = 30°.", "cos 60° = 1/2 => A + B = 60°.", "Add: 2A = 90° => A = 45°, B = 15°."], "solution": "A = 45°, B = 15°", "concept_tag": "standard_angles_solve"}]'::jsonb, '[{"kind": "formula", "label": "Standard Angles Pattern", "expression": "sin(theta) for 0°,30°,45°,60°,90° = sqrt(0)/2, sqrt(1)/2, sqrt(2)/2, sqrt(3)/2, sqrt(4)/2", "notes": "Reverse order gives cos(theta); divide sin/cos for tan(theta)."}, {"kind": "rule", "label": "Inverse/Table Angle Recovery", "expression": "tan(A + B) = sqrt(3) => A + B = 60°", "notes": "Use acute angle range 0° to 90°."}]'::jsonb, 'Important Points:
• sin^2 30° means (sin 30°)^2 = (1/2)^2 = 1/4 (square the ratio, NOT the angle!).
• tan 90°, cosec 0°, sec 90°, and cot 0° are not defined (division by 0).

Quick Revision Notes:
• Memorize 30°, 45°, 60° using sqrt(0..4)/2 trick.
• sin increases 0->1 while cos decreases 1->0.
• At 45°: sin = cos = 1/sqrt(2), tan = cot = 1.
• Rationalize denominator whenever surds like 3sqrt(3) + 4 appear.
• Solve A+B and A-B systems by matching table values.

Common Mistakes:
• Confusing tan 30° (1/sqrt(3)) with tan 60° (sqrt(3)).
• Writing sin(A + B) = sin A + sin B (false! Check A=30°, B=60°: 1 != 1/2 + sqrt(3)/2).

CBSE Exam Preparation:
• 3-mark standard CBSE problem: Find A and B from tan(A+B)=sqrt(3) and tan(A-B)=1/sqrt(3).', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Trigonometric identities', 'Pythagorean trigonometric identities are equations that hold true for EVERY angle in their domain. They let us rewrite complicated fractions into clean expressions and prove equality.', '1. Three Fundamental Identities (derived by dividing P^2 + B^2 = H^2 by H^2, B^2, P^2):
   - sin^2 theta + cos^2 theta = 1  (valid 0° <= theta <= 90°)
   - 1 + tan^2 theta = sec^2 theta  (0° <= theta < 90°)
   - 1 + cot^2 theta = cosec^2 theta  (0° < theta <= 90°)
2. Proof Strategy: (i) Convert everything into sin theta and cos theta; (ii) factor common terms or use difference of squares (sec^2 - tan^2 = 1); (iii) rationalize denominators like (1 - sin)/(1 + sin).', '[{"title": "Square-Root Rationalization Proof", "problem": "Prove that sqrt((1 + sin A) / (1 - sin A)) = sec A + tan A.", "steps": ["Multiply numerator and denominator inside root by (1 + sin A).", "LHS = sqrt((1 + sin A)^2 / (1 - sin^2 A)) = sqrt((1 + sin A)^2 / cos^2 A).", "= (1 + sin A) / cos A = 1/cos A + sin A/cos A = sec A + tan A = RHS."], "solution": "Proved: sqrt((1 + sin A)/(1 - sin A)) = sec A + tan A", "concept_tag": "identity_sqrt_proof"}, {"title": "Sec-Tan Difference of Squares Identity", "problem": "Prove that (sin theta - cos theta + 1) / (sin theta + cos theta - 1) = 1 / (sec theta - tan theta).", "steps": ["Divide numerator and denominator by cos theta: (tan theta - 1 + sec theta) / (tan theta + 1 - sec theta).", "Replace 1 in numerator with sec^2 theta - tan^2 theta = (sec + tan)(sec - tan).", "Factor (tan + sec)[1 - (sec - tan)] / (tan - sec + 1) = tan theta + sec theta = 1 / (sec theta - tan theta)."], "solution": "Proved using sec^2 theta - tan^2 theta = 1.", "concept_tag": "identity_sec_tan"}]'::jsonb, '[{"kind": "formula", "label": "Three Pythagorean Identities", "expression": "sin^2 A + cos^2 A = 1 | sec^2 A - tan^2 A = 1 | cosec^2 A - cot^2 A = 1", "notes": "Each rearranges two ways: e.g., sin^2 A = 1 - cos^2 A."}, {"kind": "rule", "label": "Conjugate Reciprocals", "expression": "(sec A + tan A)(sec A - tan A) = 1 | (cosec A + cot A)(cosec A - cot A) = 1", "notes": "Turns a sum into 1 / difference instantly."}]'::jsonb, 'Important Points:
• Never cross-multiply across ''='' in a ''Prove LHS = RHS'' question—simplify LHS independently (or simplify LHS and RHS separately to the same value).
• Use sec^2 A - tan^2 A = (sec A - tan A)(sec A + tan A) = 1 in classic 4/5-mark proofs.

Quick Revision Notes:
• sin^2 A + cos^2 A = 1.
• 1 + tan^2 A = sec^2 A => sec^2 A - tan^2 A = 1.
• 1 + cot^2 A = cosec^2 A => cosec^2 A - cot^2 A = 1.
• Default strategy: rewrite tan, cot, sec, cosec in terms of sin and cos.
• Never assume LHS = RHS while proving an identity.

Common Mistakes:
• Writing sec^2 A + tan^2 A = 1 (wrong sign! It is sec^2 A - tan^2 A = 1).
• Writing sqrt(1 - sin^2 A) = 1 - sin A (algebraic error! It is cos A).

CBSE Exam Preparation:
• 5-mark guaranteed board section: Identity proofs from NCERT Exercise 8.3/8.4.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 10: Some Applications of Trigonometry
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 10, 'Some Applications of Trigonometry', 'Apply trigonometric ratios of 30°, 45°, and 60° to measure unreachable heights and horizontal distances.', '["Draw labeled right-triangle diagrams for line of sight, angle of elevation, and angle of depression.", "Solve single- and two-triangle height and distance problems."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Heights and distances', 'Heights and distances turns towering buildings, trees, kites, and river widths into clean right-angled triangles. Using one known length and an angle of 30°, 45°, or 60°, tan/sin/cos computes unreachable lengths accurately.', '1. Choice of Ratio:
   - Use tan theta = Height / Base when connecting vertical height and horizontal ground distance.
   - Use sin theta = Height / Hypotenuse when connecting vertical height and slant length (kite string, leaning ladder).
   - Use cos theta = Base / Hypotenuse when connecting ground distance and slant length.
2. Broken-Tree Pattern: Original tree height = vertical unbroken part + slant broken hypotenuse!', '[{"title": "Broken Tree Height Problem", "problem": "A tree breaks due to storm and its top touches the ground making 30° with the ground 8 m from its foot. Find total height of the tree.", "steps": ["Vertical stump AB = h, slant top AC = l, base BC = 8 m.", "tan 30° = AB / 8 => AB = 8/sqrt(3) m. cos 30° = 8 / AC => AC = 16/sqrt(3) m.", "Total height = AB + AC = 24/sqrt(3) = 8sqrt(3) m."], "solution": "8sqrt(3) m (≈ 13.86 m)", "concept_tag": "broken_tree"}, {"title": "Observer Height Included", "problem": "A 1.5 m tall observer stands 28.5 m away from a chimney. Angle of elevation of chimney top from her eyes is 45°. Find chimney height.", "steps": ["Horizontal distance from eyes = 28.5 m; height above eye level = x.", "tan 45° = x / 28.5 => x = 28.5 m.", "Total chimney height = 28.5 + 1.5 = 30 m."], "solution": "30 m", "concept_tag": "observer_eye_height"}]'::jsonb, '[{"kind": "formula", "label": "Right-Triangle Selection", "expression": "tan theta = Vertical / Horizontal | sin theta = Vertical / Slant | cos theta = Horizontal / Slant", "notes": "Keep ratios exact until the final step; rationalize denominators like 1/sqrt(3)."}, {"kind": "rule", "label": "Observer Eye Adjustment", "expression": "Total Object Height = Triangle Vertical Leg + Observer Eye Height", "notes": "Always read carefully whether observation is from ground or eye level."}]'::jsonb, 'Important Points:
• If observer height (e.g. 1.5 m) is given, ADD it to the calculated vertical leg!
• Remember 45° always means Vertical leg = Horizontal leg.

Quick Revision Notes:
• Sketch a neat right-angled diagram first.
• tan 30° = 1/sqrt(3), tan 45° = 1, tan 60° = sqrt(3).
• Use sin for slant strings/slides; use tan for heights & shadows.
• Broken tree height = unbroken vertical leg + hypotenuse.
• Add observer height when viewing from eye level.

Common Mistakes:
• Forgetting to add the slanted broken part in the broken-tree question.
• Forgetting to add observer height (1.5 m) at the end.

CBSE Exam Preparation:
• 3–4 mark CBSE regular: Broken tree, kite string, or flagpole on building.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 10
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Problems involving angles of elevation and depression', 'Looking UP from horizontal creates an angle of elevation; looking DOWN from horizontal creates an angle of depression. Because horizontal lines are parallel, every angle of depression equals the corresponding ground angle of elevation.', '1. Terminology:
   - Line of Sight: straight line from observer''s eye to object.
   - Angle of Elevation: angle ABOVE horizontal line of sight.
   - Angle of Depression: angle BELOW horizontal line of sight.
2. Alternate Interior Angle Property: Horizontal at top || ground -> Angle of depression from top = Angle of elevation from ground point.
3. Two-Triangle Problems: Common shared leg h or x lets us eliminate one variable between two tan equations (note: steeper angle is ALWAYS closer to the tower!).', '[{"title": "Two Angles of Depression (Ships Behind Lighthouse)", "problem": "From a 75 m tall lighthouse, angles of depression of two ships on same side are 30° and 45°. Find distance between ships.", "steps": ["Draw horizontal at top; ground elevation angles = 45° (closer ship) and 30° (farther ship).", "Closer distance d1 = 75 / tan 45° = 75 m.", "Farther distance d2 = 75 / tan 30° = 75sqrt(3) m.", "Gap = d2 - d1 = 75(sqrt(3) - 1) m."], "solution": "75(sqrt(3) - 1) m", "concept_tag": "two_ships_depression"}, {"title": "Moving Car Speed Using Angle of Depression", "problem": "A car approaching a tower changes angle of depression from 30° to 60° in 6 seconds. Find remaining time to reach tower foot.", "steps": ["Let tower height = h, speeds constant. Distance at 60° = h/sqrt(3); at 30° = h*sqrt(3).", "Travelled in 6 s = h*sqrt(3) - h/sqrt(3) = 2h/sqrt(3).", "Remaining h/sqrt(3) is exact half of 2h/sqrt(3), so time = 6 / 2 = 3 seconds."], "solution": "3 seconds", "concept_tag": "car_depression_speed"}]'::jsonb, '[{"kind": "rule", "label": "Elevation vs Depression Symmetry", "expression": "Angle of depression (from horizontal at top) = Angle of elevation (from ground)", "notes": "Justified by alternate interior angles between parallel horizontals."}, {"kind": "rule", "label": "Angle Steepness Order", "expression": "Closer to base => LARGER elevation angle (60° closer than 30°)", "notes": "Check diagram logic before solving."}]'::jsonb, 'Important Points:
• Angles of elevation and depression are ALWAYS measured from the HORIZONTAL, never from the vertical tower!
• As you walk TOWARD a tower, elevation increases (30° -> 60°); walking AWAY decreases it.

Quick Revision Notes:
• Line of sight connects eye to object.
• Elevation looks upward from horizontal; depression looks downward from horizontal.
• Alternate interior angles make top depression = bottom elevation.
• 60° point is closer to tower foot than 30° point.
• Write two tan equations sharing height h in two-triangle problems.

Common Mistakes:
• Marking angle of depression between vertical tower and line of sight instead of horizontal.
• Putting 30° closer to the tower than 60°.

CBSE Exam Preparation:
• 4/5-mark CBSE case-study/long answer staple: Lighthouse/ships, moving car, or height-tower elevation pair.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 10
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 11: Areas Related to Circles
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 11, 'Areas Related to Circles', 'Compute arc lengths, sector areas, and segment areas of circles for central angles including 60°, 90°, and 120°.', '["Recall circumference and area of circles, semicircles, and quadrants.", "Calculate arc length, sector area, and minor/major segment area using central angle theta."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Circumference and area', 'Circumference measures the outer boundary distance (one full wheel roll = 2*pi*r), while area measures the flat interior surface (pi*r^2). Many real problems combine wheels, rings, or clock dials.', '1. Core Formulas: Circumference C = 2*pi*r = pi*d; Circle Area A = pi*r^2.
2. Semicircle & Quadrant: Semicircle area = (1/2)pi*r^2, perimeter = pi*r + 2r. Quadrant area = (1/4)pi*r^2.
3. Circular Ring (Annulus): Area between radii R > r is pi(R^2 - r^2) = pi(R - r)(R + r).
4. Wheel Revolutions: Number of revolutions = Total distance covered / (2*pi*r).', '[{"title": "Car Wheel Revolutions", "problem": "Car wheels have diameter 80 cm. How many complete revolutions does each wheel make in 10 minutes at 66 km/h?", "steps": ["Radius r = 40 cm. Distance in 10 min = 66 x (10/60) km = 11 km = 11,00,000 cm.", "1 revolution circumference = 2 x (22/7) x 40 = 1760/7 cm.", "Revolutions = 11,00,000 / (1760/7) = (11,00,000 x 7) / 1760 = 4375."], "solution": "4,375 revolutions", "concept_tag": "wheel_revolutions"}, {"title": "Radius Combining Sum of Areas", "problem": "Find the radius of a circle whose area equals the sum of areas of circles with radii 8 cm and 6 cm.", "steps": ["pi*R^2 = pi(8^2 + 6^2) = pi(64 + 36) = 100*pi.", "R^2 = 100 => R = 10 cm."], "solution": "10 cm", "concept_tag": "sum_circle_areas"}]'::jsonb, '[{"kind": "formula", "label": "Circumference & Area", "expression": "C = 2*pi*r  |  A = pi*r^2  (pi ≈ 22/7 or 3.14)", "notes": "r = radius = diameter / 2; keep units consistent (cm vs m)!"}, {"kind": "formula", "label": "Wheel Revolutions", "expression": "Revolutions = Total Distance / (2*pi*r)", "notes": "Convert km/h to cm/min carefully: 1 km = 100,000 cm."}]'::jsonb, 'Important Points:
• Check every question for whether DIAMETER or RADIUS is given!
• Perimeter of a semicircle is pi*r + 2r (don''t forget the flat diameter 2r!).

Quick Revision Notes:
• C = 2*pi*r, A = pi*r^2.
• Always halve diameter to get radius r.
• One wheel revolution = circumference 2*pi*r.
• Semicircle area = (1/2)pi*r^2; Quadrant area = (1/4)pi*r^2.
• Use pi = 22/7 unless question specifies 3.14.

Common Mistakes:
• Plugging diameter directly into pi*r^2 instead of r = d/2.
• Mixing km/m/cm units inside wheel revolution problems.

CBSE Exam Preparation:
• 2–3 mark regular: Car wheel revolutions or circle matching sum of circumferences/areas.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 11
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Areas of sectors and segments', 'A sector looks like a pizza slice bounded by two radii and an arc; slicing off the straight-edge triangle leaves the smaller crust piece called a segment.', '1. Sector Formulas (central angle theta in degrees):
   - Arc Length l = (theta / 360) x 2*pi*r
   - Minor Sector Area = (theta / 360) x pi*r^2 = (1/2) x l x r
   - Major Sector Area = pi*r^2 - Minor Sector = ((360 - theta)/360) x pi*r^2
2. Segment Formulas:
   - Minor Segment Area = Minor Sector Area - Area(triangle OAB)
   - Major Segment Area = pi*r^2 - Minor Segment Area.
3. Clock Hands: Minute hand sweeps 360°/60 = 6° per minute; Hour hand sweeps 360°/12 = 30° per hour.', '[{"title": "Clock Minute Hand Swept Area", "problem": "Length of minute hand of a clock is 14 cm. Find area swept by the minute hand in 5 minutes (pi = 22/7).", "steps": ["Angle in 5 minutes = (360°/60) x 5 = 30°.", "Area = (30/360) x (22/7) x 14 x 14 = (1/12) x 616 = 154/3 cm^2."], "solution": "154/3 cm^2 (≈ 51.33 cm^2)", "concept_tag": "clock_sector"}, {"title": "Minor and Major Sector Areas", "problem": "Find areas of minor and major sectors of radius 4 cm and angle 30° (pi = 3.14).", "steps": ["Minor = (30/360) x 3.14 x 16 = 50.24 / 12 ≈ 4.19 cm^2.", "Major = (330/360) x 3.14 x 16 ≈ 46.05 cm^2."], "solution": "Minor ≈ 4.19 cm^2, Major ≈ 46.05 cm^2", "concept_tag": "minor_major_sector"}]'::jsonb, '[{"kind": "formula", "label": "Arc Length & Sector Area", "expression": "l = (theta/360)*2*pi*r  |  Sector Area = (theta/360)*pi*r^2 = (1/2)*l*r", "notes": "theta is central angle in degrees; r is radius."}, {"kind": "formula", "label": "Minor & Major Segment", "expression": "Minor Segment = Minor Sector - Area(triangle OAB) | Major Segment = pi*r^2 - Minor Segment", "notes": "Major segment INCLUDES the triangle OAB!"}]'::jsonb, 'Important Points:
• Minute hand sweeps 6° per minute (30° in 5 min).
• Major segment = Circle Area - Minor segment (NOT Major sector!).

Quick Revision Notes:
• Arc length l = (theta/360)*2*pi*r.
• Sector area = (theta/360)*pi*r^2 = (1/2)*l*r.
• Segment area = Sector area - Triangle OAB area.
• Minute hand turns 6° per minute.
• Perimeter of a sector = l + 2r.

Common Mistakes:
• Confusing sector (pizza slice) with segment (crust bounded by chord and arc).
• Subtracting triangle area to find major segment instead of Circle - Minor segment.

CBSE Exam Preparation:
• 3-mark CBSE standard: Clock hand sweep, car wiper area, or horse grazing tied to corner.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 11
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Central angles of 60°, 90° and 120°', 'Finding a segment''s area needs the area of triangle OAB. CBSE focuses on 60°, 90°, and 120° because exact geometry gives triangle OAB quickly for all three angles.', '1. theta = 60°: OA = OB = r and angle AOB = 60° makes triangle OAB equilateral! Area = (sqrt(3)/4)r^2.
2. theta = 90°: Triangle OAB is a right-angled isosceles triangle with legs r, r. Area = (1/2)r^2.
3. theta = 120°: Dropping perpendicular OM to chord AB creates two 30°-60°-90° triangles with OM = r cos 60° = r/2 and AB = 2 r sin 60° = r*sqrt(3), giving Area(OAB) = (1/2)(r*sqrt(3))(r/2) = (sqrt(3)/4)r^2.', '[{"title": "60° Segment Area (Equilateral Triangle)", "problem": "A chord of circle of radius 15 cm subtends 60° at center. Find minor segment area (pi = 3.14, sqrt(3) = 1.73).", "steps": ["Sector = (60/360) x 3.14 x 225 = 117.75 cm^2.", "Equilateral triangle = (1.73/4) x 225 = 97.3125 cm^2.", "Minor segment = 117.75 - 97.3125 = 20.4375 cm^2."], "solution": "20.4375 cm^2", "concept_tag": "segment_60"}, {"title": "120° Segment Area Using Perpendicular OM", "problem": "A chord of circle of radius 12 cm subtends 120° at center. Find segment area (pi = 3.14, sqrt(3) = 1.73).", "steps": ["Sector = (120/360) x 3.14 x 144 = 150.72 cm^2.", "Draw OM ⊥ AB: angle AOM = 60°, OM = 12 cos 60° = 6 cm, AB = 2(12 sin 60°) = 12*sqrt(3) cm.", "Triangle = (1/2)(12*1.73)(6) = 62.28 cm^2 => Segment = 150.72 - 62.28 = 88.44 cm^2."], "solution": "88.44 cm^2", "concept_tag": "segment_120"}]'::jsonb, '[{"kind": "formula", "label": "Triangle OAB Area for 60°, 90°, 120°", "expression": "60°: (sqrt(3)/4)r^2  |  90°: (1/2)r^2  |  120°: (sqrt(3)/4)r^2", "notes": "Notice 60° and 120° have the exact same triangle area!"}, {"kind": "rule", "label": "120° Trigonometry Split", "expression": "OM = r*cos 60° = r/2  |  AM = r*sin 60° = (sqrt(3)/2)r", "notes": "Drop OM perpendicular to chord AB so congruence proves AM = MB."}]'::jsonb, 'Important Points:
• Always drop perpendicular OM ⊥ AB in board proofs for 120° to show full steps cleanly.
• Double-check whether question says sqrt(3) = 1.73 or 1.732.

Quick Revision Notes:
• 60° forms equilateral triangle: Area = (sqrt(3)/4)r^2.
• 90° forms right triangle: Area = (1/2)r^2.
• 120° drops OM perpendicular: OM = r/2, AB = r*sqrt(3), Area = (sqrt(3)/4)r^2.
• Minor segment = Sector - Triangle.
• Major segment = Circle - Minor segment.

Common Mistakes:
• Assuming a 120° chord triangle has area 2 x equilateral triangle (false—it equals one equilateral triangle!).
• Using base*height wrongly without trig/altitude for 120°.

CBSE Exam Preparation:
• 4/5-mark NCERT Exercise 11.1 favorite: 120° chord segment (r = 12 cm) and 60°/90° minor+major segments.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 11
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 12: Surface Areas and Volumes
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 12, 'Surface Areas and Volumes', 'Calculate total/curved surface areas and volumes of basic 3D solids and practical combinations of solids.', '["Recall TSA, CSA/LSA, and volume formulas for cuboids, cubes, cylinders, cones, spheres, and hemispheres.", "Compute exposed surface area and total volume of combined solids without double-counting hidden faces."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Cube and cuboid', 'Cuboids are box shapes with six rectangular faces (length l, breadth b, height h), while cubes are special symmetric boxes where all edges equal a. Knowing which faces are open decides LSA vs TSA.', '1. Cuboid: Volume = l*b*h; TSA (all 6 faces) = 2(lb + bh + hl); LSA / 4 walls = 2(l + b)h; Longest diagonal = sqrt(l^2 + b^2 + h^2).
2. Cube: Volume = a^3; TSA = 6a^2; LSA = 4a^2; Diagonal = a*sqrt(3).
3. Joining Cubes End-to-End: Joining two cubes of edge a gives a cuboid (2a x a x a)—total volume doubles (2a^3), while the two glued faces disappear leaving TSA = 10a^2 (not 12a^2!).', '[{"title": "Joining Three Cubes End-to-End", "problem": "Three cubes each of volume 27 cm^3 are joined end-to-end. Find TSA of resulting cuboid.", "steps": ["Edge a = 27^(1/3) = 3 cm.", "Cuboid dimensions: l = 9 cm, b = 3 cm, h = 3 cm.", "TSA = 2(9*3 + 3*3 + 3*9) = 2(27 + 9 + 27) = 126 cm^2."], "solution": "126 cm^2", "concept_tag": "three_cubes_joined"}, {"title": "Cuboidal Shed Canvas (Open Floor)", "problem": "Find area of sheet needed to make an open-top cuboidal cistern 4 m x 3 m x 2 m.", "steps": ["5 faces only (base + 4 walls): Area = l*b + 2(l + b)h.", "= 4*3 + 2(4 + 3)*2 = 12 + 28 = 40 m^2."], "solution": "40 m^2", "concept_tag": "open_cuboid"}]'::jsonb, '[{"kind": "formula", "label": "Cuboid Formulas", "expression": "V = l*b*h | LSA = 2(l + b)h | TSA = 2(lb + bh + hl)", "notes": "l = length, b = breadth, h = height (units^3 for V, units^2 for SA)."}, {"kind": "formula", "label": "Cube Formulas", "expression": "V = a^3 | LSA = 4a^2 | TSA = 6a^2 | Diagonal = a*sqrt(3)", "notes": "a = edge length."}]'::jsonb, 'Important Points:
• Open-top or painted-room problems exclude 1 or 2 faces from TSA.
• Joining n cubes loses 2(n - 1) square faces of area a^2.

Quick Revision Notes:
• Cuboid V = lbh, TSA = 2(lb + bh + hl), 4 walls = 2(l+b)h.
• Cube V = a^3, TSA = 6a^2, LSA = 4a^2.
• Joined cubes drop glued inner faces from SA.
• Volume of joined solids ALWAYS adds cleanly.
• Keep units matching (cm^2 vs cm^3).

Common Mistakes:
• Computing 12a^2 instead of 10a^2 when two cubes are glued.
• Using 6a^2 for an open-top cubical box (should be 5a^2).

CBSE Exam Preparation:
• 2–3 mark CBSE opener: Two cubes joined end-to-end (volume 64 cm^3 -> TSA = 160 cm^2).', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 12
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Cylinder and cone', 'Cylinders wrap a rectangle cleanly around two circular caps, whereas cones taper to a vertex—so a cone''s slant edge l matters for curved surface area while vertical height h determines volume.', '1. Right Circular Cylinder: CSA = 2*pi*r*h; TSA = 2*pi*r(r + h); V = pi*r^2*h.
2. Right Circular Cone: Slant height l = sqrt(r^2 + h^2); CSA = pi*r*l; TSA = pi*r(r + l); V = (1/3)*pi*r^2*h.
3. Key Comparison: A cone has exactly 1/3 the volume of a cylinder sharing the same radius and vertical height.
4. Hollow/Tent Context: Conical tent canvas uses CSA = pi*r*l ONLY (floor is not canvas).', '[{"title": "Conical Tent Canvas & Cost", "problem": "A conical tent is 10 m high and base radius is 24 m. Find slant height and cost of canvas at Rs 70/m^2 (pi = 22/7).", "steps": ["l = sqrt(r^2 + h^2) = sqrt(24^2 + 10^2) = sqrt(676) = 26 m.", "Canvas CSA = pi*r*l = (22/7) x 24 x 26 m^2.", "Cost = (22/7) x 24 x 26 x 70 = 22 x 24 x 26 x 10 = Rs 1,37,280."], "solution": "Slant height = 26 m, Cost = Rs 1,37,280", "concept_tag": "conical_tent_cost"}, {"title": "Cylinder + Conical Cavity Exposed Area", "problem": "From a solid cylinder of h = 2.4 cm and d = 1.4 cm, a conical cavity of same h and d is hollowed out. Find TSA of remaining solid (pi = 22/7).", "steps": ["r = 0.7 cm, l = sqrt(0.7^2 + 2.4^2) = 2.5 cm.", "Visible surfaces = Cylinder CSA + Cylinder Bottom Base + Inner Cone CSA.", "Area = pi*r*(2h + r + l) = (22/7)(0.7)(4.8 + 0.7 + 2.5) = 2.2 x 8 = 17.6 cm^2."], "solution": "17.6 cm^2 (≈ 18 cm^2)", "concept_tag": "cylinder_cone_cavity"}]'::jsonb, '[{"kind": "formula", "label": "Cylinder Formulas", "expression": "CSA = 2*pi*r*h | TSA = 2*pi*r(r + h) | V = pi*r^2*h", "notes": "r = base radius, h = vertical height."}, {"kind": "formula", "label": "Cone Formulas", "expression": "l = sqrt(r^2 + h^2) | CSA = pi*r*l | TSA = pi*r(r + l) | V = (1/3)pi*r^2*h", "notes": "ALWAYS use slant height l in CSA, vertical height h in Volume!"}]'::jsonb, 'Important Points:
• Never plug vertical height h into pi*r*l or slant height l into (1/3)pi*r^2*h!
• Scooping a cone out of a cylinder REDUCES volume (V_cyl - V_cone) while ADDING inner cone CSA to total surface area.

Quick Revision Notes:
• Cylinder V = pi*r^2*h; Cone V = (1/3)pi*r^2*h.
• Pythagoras connects cone: l^2 = r^2 + h^2.
• Tent/cap/pillar sides use CSA only.
• Conical cavity adds pi*r*l to exposed surface area.
• Factor pi*r common before multiplying decimals!

Common Mistakes:
• Confusing vertical height h with slant height l.
• Subtracting cone CSA instead of adding it in hollowed-out solid surface area.

CBSE Exam Preparation:
• 4/5-mark top NCERT question: Conical cavity hollowed from cylinder (h=2.4, d=1.4 -> 17.6 cm^2) or tent on cylindrical base.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 12
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Sphere and hemisphere', 'Spheres have uniform curvature with surface area equal to four great circles (4*pi*r^2). Slicing a sphere in half halves the curved surface (2*pi*r^2) and exposes a flat circular cap (pi*r^2).', '1. Sphere: Surface Area = 4*pi*r^2; Volume = (4/3)*pi*r^3.
2. Hemisphere: CSA = 2*pi*r^2; TSA (including flat circular top) = 3*pi*r^2; Volume = (2/3)*pi*r^3.
3. Spherical Shell: Metal volume between outer R and inner r = (4/3)*pi*(R^3 - r^3).
4. Hemisphere on Cube / Cylinder: Notice a hemisphere of diameter d mounted on a cube of side d covers a circular disk pi*(d/2)^2 of the top face while adding CSA 2*pi*(d/2)^2 -> net top addition is +pi*r^2.', '[{"title": "Wooden Toy Volume (Cone + Hemisphere)", "problem": "A solid toy is a hemisphere surmounted by a right cone of height 2 cm and base diameter 4 cm. Find toy volume (pi = 3.14).", "steps": ["r = 2 cm, h_cone = 2 cm.", "V = V_hemi + V_cone = (2/3)pi*r^3 + (1/3)pi*r^2*h = (1/3)pi*r^2(2r + h).", "= (1/3)(3.14)(4)(4 + 2) = 3.14 x 8 = 25.12 cm^3."], "solution": "25.12 cm^3", "concept_tag": "toy_cone_hemi"}, {"title": "Cubical Block Surmounted by Hemisphere", "problem": "A cubical block of side 7 cm is surmounted by a hemisphere of max diameter 7 cm. Find surface area (pi = 22/7).", "steps": ["Max diameter = 7 cm => r = 3.5 cm.", "SA = Cube TSA - Circle Base + Hemi CSA = 6a^2 + pi*r^2.", "= 6(49) + (22/7)(3.5)(3.5) = 294 + 38.5 = 332.5 cm^2."], "solution": "332.5 cm^2", "concept_tag": "cube_hemisphere_sa"}]'::jsonb, '[{"kind": "formula", "label": "Sphere Formulas", "expression": "SA = 4*pi*r^2 | V = (4/3)*pi*r^3", "notes": "No distinction between CSA and TSA for a complete sphere."}, {"kind": "formula", "label": "Hemisphere Formulas", "expression": "CSA = 2*pi*r^2 | TSA = 3*pi*r^2 | V = (2/3)*pi*r^3", "notes": "Hollow open bowl uses 2*pi*r^2; solid hemisphere uses 3*pi*r^2."}]'::jsonb, 'Important Points:
• Check carefully whether hemisphere is hollow/open or solid!
• Maximum diameter of hemisphere resting on cube of side a is a (so r = a/2).

Quick Revision Notes:
• Sphere SA = 4*pi*r^2, V = (4/3)*pi*r^3.
• Hemisphere CSA = 2*pi*r^2, TSA = 3*pi*r^2, V = (2/3)*pi*r^3.
• Mounting hemisphere on cube gives SA = 6a^2 + pi*r^2 (net +pi*r^2!).
• Factor (1/3)pi*r^2 when adding cone + hemisphere volumes.
• Verify r vs d before cubing!

Common Mistakes:
• Using r^2 in volume instead of r^3.
• Adding 2*pi*r^2 onto 6a^2 without subtracting the covered circular base pi*r^2.

CBSE Exam Preparation:
• 4/5-mark classic: Cubical block surmounted by hemisphere or conical+hemispherical toy.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 12
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Combinations of solids', 'Real objects like medicine capsules, boilers, rockets, and wooden pen-stands combine cylinders, cones, spheres, and cuboids. Volumes add (or subtract for cavities), while surface area sums strictly what you can paint on the outside.', '1. Volume Rule: V_combined = Sum(outer component volumes) - Sum(scooped cavity volumes).
2. Surface Area Rule: Trace EVERY exposed boundary face (never include hidden glued flat bases; always ADD exposed inner curved walls of any depression/cavity!).
3. Gulab Jamun / Capsule / Tent Models: Keep pi*r common algebraically until the very last multiplication step to save time and avoid rounding errors.', '[{"title": "Medicine Capsule (Cylinder + 2 Hemispheres)", "problem": "A medicine capsule is a cylinder with two hemispheres stuck to each end. Total length is 14 mm and diameter is 5 mm. Find its surface area (pi = 22/7).", "steps": ["r = 2.5 mm. Length of cylinder h = 14 - 2(2.5) = 9 mm.", "SA = Cyl CSA + 2 x Hemi CSA = 2*pi*r*h + 4*pi*r^2 = 2*pi*r(h + 2r).", "= 2 x (22/7) x 2.5 x (9 + 5) = 2 x (22/7) x 2.5 x 14 = 220 mm^2."], "solution": "220 mm^2", "concept_tag": "medicine_capsule"}, {"title": "Wooden Pen Stand with 4 Conical Depressions", "problem": "A cuboid 15 cm x 10 cm x 3.5 cm has 4 conical depressions of radius 0.5 cm and depth 1.4 cm. Find wood volume (pi = 22/7).", "steps": ["V_cuboid = 15 x 10 x 3.5 = 525 cm^3.", "4 Cones V = 4 x (1/3) x (22/7) x 0.25 x 1.4 = 1.47 cm^3.", "Wood volume = 525 - 1.47 = 523.53 cm^3."], "solution": "523.53 cm^3", "concept_tag": "pen_stand_volume"}]'::jsonb, '[{"kind": "rule", "label": "Combined Volume & Surface Area", "expression": "V_net = sum(V_parts) - sum(V_cavities) | SA_exposed = sum(visible outer & inner curved surfaces)", "notes": "Always subtract 2r from capsule total length to get cylindrical height h!"}, {"kind": "formula", "label": "Capsule Shortcut", "expression": "Cylinder + 2 Hemispheres: SA = 2*pi*r*(Total Length L)  |  V = pi*r^2*(h + (4/3)r)", "notes": "Because h + 2r = L, capsule SA collapses to 2*pi*r*L!"}]'::jsonb, 'Important Points:
• Subtract 2r (two hemispherical ends) from capsule total length to get cylinder height h.
• For hollow vessels, inner capacity equals cylinder volume minus hemispherical end projection inside (or plus outside).

Quick Revision Notes:
• Never include hidden glued flat faces in combined surface area.
• Cavities subtract from volume but ADD to exposed inner surface area.
• Cylinder h in capsule = Total length - 2r.
• Factor pi and r before decimal arithmetic.
• Express final answers clearly in cm^2 / mm^2 (SA) or cm^3 (V).

Common Mistakes:
• Using total capsule length 14 mm directly as cylinder height h instead of 9 mm.
• Forgetting factor of 4 for 4 conical depressions in pen-stand problem.

CBSE Exam Preparation:
• 5-mark CBSE case-study/board pattern: Medicine capsule (220 mm^2), juice glass with raised bottom, or 45 gulab jamuns syrup volume.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 12
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 13: Statistics
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 13, 'Statistics', 'Compute mean (by three methods), median, and mode for grouped frequency distributions.', '["Calculate grouped mean using Direct, Assumed-Mean, and Step-Deviation methods.", "Locate modal class and median class and compute grouped mode and median."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Mean of grouped data', 'When data are grouped into intervals like 10–20 instead of raw values, we represent every item inside an interval by its midpoint—the class mark x_i—so we can still compute the average accurately.', '1. Class Mark (Midpoint): x_i = (Upper Class Limit + Lower Class Limit) / 2.
2. Assumption: Each observation in a class interval is approximated by its midpoint x_i.
3. Discontinuous Intervals: Class marks stay unchanged even if intervals are discontinuous (e.g. 1–10, 11–20 -> midpoints 5.5, 15.5), though median and mode MUST first convert to continuous boundaries (+/- 0.5).
4. All Three Methods Give Identical Mean.', '[{"title": "Computing Class Marks & Mean", "problem": "Find class marks of 100–150 and 150–200, and mean if frequencies are 4 and 6.", "steps": ["Class marks: x1 = (100 + 150)/2 = 125; x2 = (150 + 200)/2 = 175.", "Sum f_i*x_i = 4(125) + 6(175) = 500 + 1050 = 1550; sum f_i = 10.", "Mean = 1550 / 10 = 155."], "solution": "Class marks 125, 175; Mean = 155", "concept_tag": "grouped_class_marks"}, {"title": "Missing Frequency Using Mean", "problem": "Intervals 0–10 (f=3), 10–20 (f=p), 20–30 (f=7) have Mean = 17. Find missing frequency p.", "steps": ["x_i: 5, 15, 25 -> sum(f*x) = 3(5) + 15p + 7(25) = 190 + 15p; sum(f) = 10 + p.", "17 = (190 + 15p) / (10 + p) => 170 + 17p = 190 + 15p => 2p = 20 => p = 10."], "solution": "p = 10", "concept_tag": "missing_freq_mean"}]'::jsonb, '[{"kind": "definition", "label": "Class Mark (Midpoint)", "expression": "x_i = (Lower Limit + Upper Limit) / 2", "notes": "Represents class i for mean calculation."}, {"kind": "formula", "label": "Empirical Relation (3 Measures)", "expression": "3 Median = Mode + 2 Mean", "notes": "Connects mean, median, and mode for moderately skewed data."}]'::jsonb, 'Important Points:
• Direct, Assumed-Mean, and Step-Deviation ALWAYS produce the exact same mean.
• Empirical rule 3 Median = Mode + 2 Mean is frequently tested in 1-mark MCQs.

Quick Revision Notes:
• Class mark x_i = average of lower and upper class limits.
• Mean depends on every observation.
• Continuous classes aren''t needed for class marks, ONLY for median/mode.
• 3 Median = Mode + 2 Mean.
• Check that final mean sits strictly between lowest and highest class marks.

Common Mistakes:
• Using class width h instead of class mark x_i.
• Reordering 3 Median = Mode + 2 Mean wrongly (remember: 3 Medians = 1 Mode + 2 Means).

CBSE Exam Preparation:
• 1-mark MCQ: Find missing measure from 3 Median = Mode + 2 Mean.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 13
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Median', 'The median is the middle score splitting the dataset into two equal 50% halves. Using running totals called cumulative frequencies (cf), we pinpoint the median class and interpolate the exact middle value.', '1. Steps:
   - Make class intervals CONTINUOUS if gaps exist (subtract 0.5 from lower limit, add 0.5 to upper limit).
   - Build less-than cumulative frequency (cf) column; total frequency = N = sum(f_i).
   - Compute N/2 and select the first class with cf >= N/2 -> Median Class.
2. Formula: Median = l + [(N/2 - cf) / f] x h, where:
   - l = lower limit of median class,
   - f = frequency of median class,
   - cf = cumulative frequency of the class PRECEDING the median class,
   - h = class size.', '[{"title": "Computing Grouped Median", "problem": "For intervals 0–20 (f=6), 20–40 (f=8), 40–60 (f=10), 60–80 (f=6), find median.", "steps": ["cf column: 6, 14, 24, 30 -> N = 30, N/2 = 15.", "First cf >= 15 is 24 -> Median class is 40–60 (l = 40, f = 10, cf_prev = 14, h = 20).", "Median = 40 + [(15 - 14)/10] x 20 = 40 + 2 = 42."], "solution": "Median = 42", "concept_tag": "grouped_median"}, {"title": "Two Missing Frequencies Given Median", "problem": "If N = 60, Median = 28.5, and classes 0–10(5), 10–20(x), 20–30(20), 30–40(15), 40–50(y), 50–60(5), find x and y.", "steps": ["Total: 45 + x + y = 60 => x + y = 15.", "Median 28.5 lies in 20–30 -> l = 20, f = 20, cf = 5 + x, h = 10, N/2 = 30.", "28.5 = 20 + [(30 - (5 + x))/20] x 10 => 8.5 = (25 - x)/2 => 17 = 25 - x => x = 8, y = 7."], "solution": "x = 8, y = 7", "concept_tag": "median_missing_xy"}]'::jsonb, '[{"kind": "formula", "label": "Grouped Median Formula", "expression": "Median = l + [(N/2 - cf) / f] * h", "notes": "cf MUST be cumulative frequency of class BEFORE median class!"}, {"kind": "rule", "label": "Discontinuous to Continuous", "expression": "Lower_new = Lower - (gap/2),  Upper_new = Upper + (gap/2)", "notes": "Usually gap = 1 => subtract/add 0.5."}]'::jsonb, 'Important Points:
• Identify the median class from the GIVEN median value when solving missing-frequency problems (don''t try picking it from unknown cf!).
• If data is given as ''Below 20, Below 30...'', convert cumulative frequencies back into ordinary f_i by subtracting adjacent rows first!

Quick Revision Notes:
• Ensure intervals are continuous before picking l and h.
• Compute N/2 and pick median class with first cf >= N/2.
• cf in formula is cumulative frequency ABOVE the median class.
• Convert ''less than'' tables into class-interval f_i before applying formula.
• Verify answer falls inside [l, l + h].

Common Mistakes:
• Using cf of the median class itself instead of the preceding class.
• Using ''less than'' cf numbers directly as frequencies f_i.

CBSE Exam Preparation:
• 4/5-mark high-frequency CBSE question: Missing x and y with N = 60 and Median = 28.5.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 13
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Mode', 'The mode is the most frequent or popular value in a distribution—such as the most common shoe size sold. In grouped data, we locate the tallest bar (modal class) and tilt the peak toward whichever neighboring bar is taller.', '1. Modal Class: Class interval having the MAXIMUM frequency f1.
2. Neighboring Frequencies: f0 = frequency of class BEFORE modal class; f2 = frequency of class AFTER modal class (use 0 if modal class is first or last!).
3. Formula: Mode = l + [(f1 - f0) / (2f1 - f0 - f2)] x h.
4. Continuous classes required (adjust +/- 0.5 if discontinuous).', '[{"title": "Standard Grouped Mode Calculation", "problem": "For intervals 10–20 (f=12), 20–30 (f=35), 30–40 (f=20), find mode.", "steps": ["Max frequency is 35 -> Modal class 20–30 (l = 20, h = 10, f1 = 35, f0 = 12, f2 = 20).", "Mode = 20 + [(35 - 12) / (70 - 12 - 20)] x 10 = 20 + (23/38) x 10 = 20 + 6.05."], "solution": "Mode ≈ 26.05", "concept_tag": "grouped_mode"}, {"title": "Missing Frequency Given Mode", "problem": "If Mode = 36 and classes are 0–10(8), 10–20(10), 20–30(x), 30–40(16), 40–50(12), find x.", "steps": ["Mode 36 lies in 30–40 -> l = 30, f1 = 16, f0 = x, f2 = 12, h = 10.", "36 = 30 + [(16 - x) / (32 - x - 12)] x 10 => 6/10 = (16 - x)/(20 - x).", "60 - 3x = 80 - 5x => 2x = 20 => x = 10."], "solution": "x = 10", "concept_tag": "mode_missing_x"}]'::jsonb, '[{"kind": "formula", "label": "Grouped Mode Formula", "expression": "Mode = l + [(f1 - f0) / (2f1 - f0 - f2)] * h", "notes": "f1 = modal freq, f0 = preceding freq, f2 = succeeding freq, h = class width."}, {"kind": "rule", "label": "Boundary Modal Class", "expression": "If modal class is the first class, take f0 = 0; if last class, take f2 = 0", "notes": "Keeps formula well-defined."}]'::jsonb, 'Important Points:
• Check that the computed mode lies strictly inside the modal class [l, l + h].
• Make discontinuous boundaries continuous before finding l and h.

Quick Revision Notes:
• Modal class has the highest frequency f1.
• f0 precedes f1; f2 succeeds f1.
• Denominator is 2f1 - f0 - f2.
• Convert discontinuous intervals first.
• Answer must fall between l and l + h.

Common Mistakes:
• Writing denominator as 2f1 + f0 + f2 or f1 - f0 - f2.
• Picking wrong modal class when mode is already given.

CBSE Exam Preparation:
• 3-mark standard CBSE problem: Compute Mode & Mean for the same table and compare both.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 13
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Direct method', 'The Direct Method is the simplest way to find the grouped mean: compute each interval''s midpoint x_i, multiply by its frequency f_i, and divide the grand sum by total observations.', 'Step 1: Prepare a 4-column frequency table: Class Interval | Frequency (f_i) | Class Mark (x_i) | f_i * x_i.
Step 2: Calculate each class mark x_i = (Lower Limit + Upper Limit) / 2.
Step 3: Multiply each frequency by its class mark to get f_i * x_i, assuming all values in an interval centre around its midpoint.
Step 4: Compute N = sum(f_i) and sum(f_i * x_i), then evaluate x_bar = sum(f_i * x_i) / sum(f_i).
When Best Used: Ideal when f_i and x_i are small whole numbers (typically < 30), or in missing-frequency problems where choosing an assumed mean is unnecessary.', '[{"title": "Direct Mean of Plant Heights / Household Table", "problem": "Plants per house: 0–2(1), 2–4(2), 4–6(1), 6–8(5), 8–10(6), 10–12(2), 12–14(3). Find mean.", "steps": ["x_i: 1, 3, 5, 7, 9, 11, 13.", "f_i*x_i: 1 + 6 + 5 + 35 + 54 + 22 + 39 = 162; sum(f_i) = 20.", "Mean = 162 / 20 = 8.1 plants."], "solution": "8.1 plants", "concept_tag": "direct_mean_plants"}, {"title": "Pocket Allowance Missing Frequency", "problem": "Classes 11–13(7), 13–15(6), 15–17(9), 17–19(13), 19–21(f), 21–23(5), 23–25(4) have mean Rs 18. Find f.", "steps": ["x_i: 12, 14, 16, 18, 20, 22, 24.", "sum(f_i) = 44 + f; sum(f_i*x_i) = 752 + 20f.", "18(44 + f) = 752 + 20f => 792 + 18f = 752 + 20f => 2f = 40 => f = 20."], "solution": "f = 20", "concept_tag": "direct_missing_f"}]'::jsonb, '[{"kind": "formula", "label": "Direct Mean Formula", "expression": "x_bar = sum(f_i * x_i) / sum(f_i)", "notes": "x_i = class midpoint, f_i = class frequency."}, {"kind": "rule", "label": "Table Verification", "expression": "sum(f_i) = N (total observations)", "notes": "Double-check sum(f_i) against problem statement."}]'::jsonb, 'Important Points:
• Direct method is great for missing-frequency equations because x_i needs no assumed-mean choice.
• Midpoint x_i assumes observations inside each class interval are distributed evenly around its centre.

Quick Revision Notes:
• Compute x_i = (lower + upper)/2.
• Multiply f_i * x_i row by row.
• Divide total sum(f_i * x_i) by sum(f_i).
• Best when x_i and f_i are small numbers.
• Ideal for missing-frequency problems like pocket allowance.

Common Mistakes:
• Dividing by number of class rows (e.g. 7) instead of total frequency sum(f_i) (e.g. 20).
• Arithmetic errors summing multi-digit f_i*x_i—switch to Assumed-Mean if values are large.

CBSE Exam Preparation:
• 3-mark NCERT classic: Missing pocket-allowance frequency f = 20.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 13
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 5, 'Assumed-mean method', 'When class midpoints are large numbers like 125, 175, 225, subtracting a central ''assumed mean'' a shrinks every number to small +/- deviations d_i so calculations stay clean even when class sizes vary.', '1. Steps:
   - Pick a middle class mark as assumed mean a.
   - Compute deviation d_i = x_i - a for every row (rows above a are negative, below a are positive).
   - Multiply f_i * d_i, keeping careful track of +/- signs.
2. Formula: x_bar = a + [sum(f_i * d_i) / sum(f_i)].
3. Advantage: Works reliably even when class intervals have UNEQUAL widths!', '[{"title": "Assumed-Mean with Three-Digit Wages", "problem": "Daily wages 100–120(12), 120–140(14), 140–160(8), 160–180(6), 180–200(10). Find mean using a = 150.", "steps": ["x_i: 110, 130, 150, 170, 190. d_i = x_i - 150: -40, -20, 0, +20, +40.", "f_i*d_i: -480, -280, 0, +120, +400 => sum(f_i*d_i) = -240; sum(f_i) = 50.", "x_bar = 150 + (-240 / 50) = 150 - 4.8 = 145.20."], "solution": "Rs 145.20", "concept_tag": "assumed_mean_wages"}, {"title": "Unequal Class Widths via Assumed-Mean", "problem": "Absent days 0–6(11), 6–10(10), 10–14(7), 14–20(4), 20–28(4), 28–38(3), 38–40(1). Find mean with a = 17.", "steps": ["x_i: 3, 8, 12, 17, 24, 33, 39; d_i = -14, -9, -5, 0, +7, +16, +22.", "sum(f_i*d_i) = -154 - 90 - 35 + 0 + 28 + 48 + 22 = -181; N = 40.", "x_bar = 17 + (-181 / 40) = 17 - 4.525 = 12.48 days."], "solution": "12.48 days", "concept_tag": "assumed_mean_unequal"}]'::jsonb, '[{"kind": "formula", "label": "Assumed-Mean Formula", "expression": "x_bar = a + [sum(f_i * d_i) / sum(f_i)],  where d_i = x_i - a", "notes": "a is normally the central x_i value."}, {"kind": "rule", "label": "Deviation Sign Rule", "expression": "d_i = x_i - a (negative above a, 0 at a, positive below a)", "notes": "Add signed sum(f_i*d_i)/N onto a—do not drop negative sign!"}]'::jsonb, 'Important Points:
• Choosing Assumed-Mean works smoothly even when class widths vary (unlike Step-Deviation which needs a common factor h).
• Always group positive f_i*d_i and negative f_i*d_i separately before taking their difference.

Quick Revision Notes:
• Pick middle class mark as a.
• Compute d_i = x_i - a (keep negative signs!).
• x_bar = a + sum(f_i*d_i) / sum(f_i).
• Works cleanly for unequal class widths too.
• Sum positive and negative f_i*d_i separately to avoid errors.

Common Mistakes:
• Computing d_i = a - x_i (backwards signs!).
• Forgetting to add ''a'' back at the end.

CBSE Exam Preparation:
• 3–4 mark CBSE problem: Unequal class widths absent-days or daily wages table.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 13
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 6, 'Step-deviation method', 'When all class intervals share a uniform width h (or large common factor), dividing deviations by h shrinks numbers like -40, -20, 0, 20, 40 all the way down to -2, -1, 0, 1, 2!', '1. Steps:
   - Pick central x_i as assumed mean a and common class size / factor h.
   - Compute u_i = (x_i - a) / h (tiny integers).
   - Sum f_i * u_i and divide by N.
2. Formula: x_bar = a + h * [sum(f_i * u_i) / sum(f_i)].
3. Condition: Best suited when all intervals share equal width h (or d_i shares a large common factor h).', '[{"title": "Step-Deviation on Literacy Rates", "problem": "Literacy %: 45–55(3), 55–65(10), 65–75(11), 75–85(8), 85–95(3). Find mean using step-deviation.", "steps": ["x_i: 50, 60, 70, 80, 90. Take a = 70, h = 10.", "u_i: -2, -1, 0, +1, +2. f_i*u_i: -6, -10, 0, +8, +6 => sum = -2; N = 35.", "x_bar = 70 + 10 * (-2 / 35) = 70 - 0.57 = 69.43%."], "solution": "69.43%", "concept_tag": "step_dev_literacy"}, {"title": "Step-Deviation on Daily Expenditure", "problem": "Expenditure: 100–150(4), 150–200(5), 200–250(12), 250–300(2), 300–350(2). Find mean.", "steps": ["x_i: 125, 175, 225, 275, 325. Take a = 225, h = 50.", "u_i: -2, -1, 0, +1, +2. f_i*u_i: -8, -5, 0, +2, +4 => sum = -7; N = 25.", "x_bar = 225 + 50 * (-7 / 25) = 225 - 14 = Rs 211."], "solution": "Rs 211", "concept_tag": "step_dev_expenditure"}]'::jsonb, '[{"kind": "formula", "label": "Step-Deviation Formula", "expression": "x_bar = a + h * [sum(f_i * u_i) / sum(f_i)],  u_i = (x_i - a) / h", "notes": "Requires uniform divisor h dividing every (x_i - a) cleanly."}, {"kind": "rule", "label": "Method Selector", "expression": "Small x_i -> Direct | Unequal h -> Assumed-Mean | Equal h & big x_i -> Step-Deviation", "notes": "All three give the same exact mean."}]'::jsonb, 'Important Points:
• Multiply [sum(f_i*u_i) / N] by h BEFORE adding onto a!
• Check that h equals the actual common difference between consecutive x_i.

Quick Revision Notes:
• u_i = (x_i - a) / h converts large midpoints into -2, -1, 0, 1, 2.
• x_bar = a + h * [sum(f_i*u_i) / sum(f_i)].
• Fastest mental arithmetic when class widths are equal.
• Never forget multiplying by h at the end.
• Write units (Rs, %, kg) beside the final answer.

Common Mistakes:
• Forgetting to multiply by h in a + h*(sum(f*u)/N).
• Trying h = 10 when intervals vary unpredictably without testing whether h divides all d_i.

CBSE Exam Preparation:
• 3-mark standard CBSE problem: Literacy rate % or daily household expenditure.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 13
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- MATH-10 Chapter 14: Probability
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 14, 'Probability', 'Measure likelihood of equally likely outcomes using classical theoretical probability and complementary events.', '["Calculate theoretical probability P(E) = favorable outcomes / total outcomes.", "Apply bounds 0 <= P(E) <= 1 and complement P(E) + P(not E) = 1."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'MATH-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Classical definition of probability', 'Probability puts an exact number between 0 and 1 on how likely an event is to happen when every outcome has an equal fair chance (like tossing an unbiased coin or rolling a fair die).', '1. Formula: P(E) = (Number of outcomes favorable to E) / (Total number of possible equally likely outcomes).
2. Bounds & Types of Events:
   - 0 <= P(E) <= 1 always.
   - Impossible Event: P(E) = 0 (e.g. getting 7 on a standard die).
   - Sure/Certain Event: P(E) = 1 (e.g. getting < 7 on a standard die).
3. Complementary Event (''not E'', denoted E_bar): P(E) + P(not E) = 1 => P(not E) = 1 - P(E).
4. Elementary Events: Sum of probabilities of all elementary events in an experiment equals 1.', '[{"title": "Complementary Probability in Everyday Context", "problem": "Probability that Sangeeta wins a tennis match is 0.62. What is probability that Reshma wins (no draws)?", "steps": ["Reshma winning = ''Sangeeta not winning'' = complement event.", "P(not Sangeeta) = 1 - 0.62 = 0.38."], "solution": "0.38", "concept_tag": "complement_prob"}, {"title": "Testing Valid Probabilities & Impossible Events", "problem": "A die is thrown once. Find probability of getting (i) a prime number, (ii) a number greater than 6.", "steps": ["Sample space {1, 2, 3, 4, 5, 6} -> 6 outcomes.", "(i) Primes = {2, 3, 5} (3 outcomes; note 1 is NOT prime!) -> P = 3/6 = 1/2.", "(ii) Number > 6 has 0 outcomes (impossible) -> P = 0/6 = 0."], "solution": "(i) 1/2, (ii) 0", "concept_tag": "die_prime_impossible"}]'::jsonb, '[{"kind": "formula", "label": "Theoretical Probability & Complement", "expression": "P(E) = n(E)/n(S)  |  0 <= P(E) <= 1  |  P(E) + P(not E) = 1", "notes": "Applies strictly when all outcomes in S are equally likely."}, {"kind": "definition", "label": "Sure vs Impossible Events", "expression": "Sure Event: P = 1 | Impossible Event: P = 0", "notes": "Sum of all elementary probabilities = 1."}]'::jsonb, 'Important Points:
• A probability can NEVER be negative (e.g. -0.5), > 1 (e.g. 1.2 or 150%), or have numerator > denominator!
• Remember: 1 is NOT a prime number when counting die outcomes.

Quick Revision Notes:
• P(E) = favorable outcomes / total equally likely outcomes.
• 0 <= P(E) <= 1 always.
• Impossible event has probability 0; sure event has probability 1.
• P(not E) = 1 - P(E).
• Sum of all elementary event probabilities = 1.

Common Mistakes:
• Counting 1 as a prime number on a die.
• Accepting a negative number or percentage > 100% as a valid probability.

CBSE Exam Preparation:
• 1-mark CBSE MCQ classic: ''Which of the following cannot be the probability of an event? (e.g. -1.5 or 15/14)''.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 14
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Simple probability problems', 'Real CBSE probability problems test accurate sample-space counting across coins, dice, marbles/bulbs in a box, calendars, and a standard 52-card playing deck.', '1. Standard Sample Spaces:
   - 1 coin: 2; 2 coins: 4 (HH, HT, TH, TT); 3 coins: 8.
   - 1 die: 6; 2 dice: 36 ordered pairs (doublets: 6).
   - Standard 52-Card Deck: 4 suits of 13 cards (26 Red: Hearts ♥, Diamonds ♦; 26 Black: Spades ♠, Clubs ♣). Face cards = 12 total (4 Kings, 4 Queens, 4 Jacks — Ace is NOT a face card!).
2. Leap vs Non-Leap Year: Non-leap (365 days = 52 weeks + 1 extra day) -> P(53 Sundays) = 1/7; Leap year (366 days = 52 weeks + 2 extra days) -> P(53 Sundays) = 2/7.', '[{"title": "Standard 52-Card Deck Removal Problem", "problem": "From a 52-card deck, all black face cards are removed, and one card is drawn at random from remaining cards. Find P(red card) and P(king).", "steps": ["Black face cards removed = 6 (Spades & Clubs K, Q, J). Remaining cards = 52 - 6 = 46.", "Red cards = 26 -> P(red) = 26/46 = 13/23.", "Kings left = 2 red kings -> P(king) = 2/46 = 1/23."], "solution": "P(red) = 13/23, P(king) = 1/23", "concept_tag": "cards_removed"}, {"title": "Two Dice Sum and Doublet", "problem": "Two dice are thrown simultaneously. Find probability that (i) sum is 8, (ii) both dice show different numbers.", "steps": ["Total outcomes = 6 x 6 = 36.", "(i) Sum 8 pairs: (2,6),(3,5),(4,4),(5,3),(6,2) -> 5/36.", "(ii) Doublets = 6 -> different numbers = 36 - 6 = 30 -> 30/36 = 5/6."], "solution": "(i) 5/36, (ii) 5/6", "concept_tag": "two_dice_probs"}]'::jsonb, '[{"kind": "rule", "label": "Deck Breakdown (52 Cards)", "expression": "26 Red + 26 Black | 4 Suits x 13 | 12 Face Cards (K, Q, J only)", "notes": "Reduce total from 52 whenever cards are stated as removed!"}, {"kind": "rule", "label": "Coins, Dice & Year Shortcuts", "expression": "n coins: 2^n | 2 dice: 36 | Leap year 53 Sundays: 2/7 (Non-leap: 1/7)", "notes": "At least 1 head on 2 coins = {HH, HT, TH} = 3/4."}]'::jsonb, 'Important Points:
• Ace is NOT counted as a face card (only K, Q, J = 12 cards total).
• Reduce fraction to lowest form (e.g. 26/52 = 1/2).

Quick Revision Notes:
• 52 cards = 26 red + 26 black; 4 suits of 13 cards each.
• 12 face cards = 4K + 4Q + 4J (no Ace).
• 2 coins -> 4 outcomes; 3 coins -> 8 outcomes; 2 dice -> 36 outcomes.
• Always subtract removed cards from 52 before computing denominator.
• ''At least one'' is easily solved via 1 - P(none).

Common Mistakes:
• Counting Aces as face cards (getting 16 instead of 12).
• Saying 2 coins gives 3 outcomes (HH, TT, one of each—wrong, HT and TH are distinct!).

CBSE Exam Preparation:
• 3-mark board regular: Removed face cards from deck, 2 dice table/sums, or leap year 53 Sundays.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'MATH-10' AND ch.chapter_number = 14
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 2: Acids, Bases & Salts
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 2, 'Acids, Bases & Salts', 'Unit I — Chemical Substances: Nature & Behaviour (25 marks). Study acid/base chemical properties, the pH scale, everyday applications, and preparation/uses of common salts.', '["Unit I — Chemical Substances: Nature & Behaviour (25 marks)", "Compare properties and reactions of acids and bases with metals, carbonates, and oxides.", "Interpret pH values in biological, soil, and everyday contexts.", "Explain preparation and uses of NaOH, bleaching powder, baking soda, washing soda, and Plaster of Paris."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Properties', 'Acids are sour substances releasing H+(aq)/H3O+ ions in water that turn blue litmus red, while bases are bitter, soapy substances releasing OH-(aq) ions that turn red litmus blue. Both conduct electricity in aqueous solution because of free ions.', '1. Indicators: Litmus (red in acid, blue in base), Phenolphthalein (colourless in acid, pink in base), Methyl orange (red in acid, yellow in base); olfactory indicators (onion, vanilla, clove lose smell in bases).
2. Reactions:
   - Metal + Acid -> Salt + H2(g) (pop test; e.g. Zn + H2SO4 -> ZnSO4 + H2). Bases like NaOH react with Zn to form Na2ZnO2 + H2.
   - Metal Carbonate / Hydrogencarbonate + Acid -> Salt + CO2(g) + H2O (CO2 turns lime water Ca(OH)2 milky via CaCO3; excess CO2 clears it via Ca(HCO3)2).
   - Neutralisation: Acid + Base -> Salt + H2O.
   - Metallic oxides are basic (CuO + 2HCl -> CuCl2 + H2O blue-green); non-metallic oxides (CO2) are acidic.
3. Dilution Rule: Always add acid slowly to water with stirring (highly exothermic)—never water to acid!', '[{"title": "Lime Water Test for CO2 Gas", "problem": "Write balanced equations when dilute HCl reacts with Na2CO3 and the evolved gas passes through lime water.", "steps": ["Na2CO3(s) + 2HCl(aq) -> 2NaCl(aq) + H2O(l) + CO2(g).", "Passing CO2 through lime water: Ca(OH)2(aq) + CO2(g) -> CaCO3(s)↓ (white milky) + H2O(l).", "On passing excess CO2: CaCO3(s) + H2O(l) + CO2(g) -> Ca(HCO3)2(aq) (soluble colourless)."], "solution": "Milky white CaCO3 forms first, then clears on excess CO2.", "concept_tag": "lime_water_co2"}, {"title": "Dry HCl Gas vs Moist Litmus", "problem": "Why does dry HCl gas fail to change the colour of dry blue litmus paper?", "steps": ["H+ ions are produced ONLY in the presence of water (HCl + H2O -> H3O+ + Cl-).", "Without moisture, dry HCl has no free H+/H3O+ ions to turn litmus red."], "solution": "Acids show acidic behavior only in aqueous medium.", "concept_tag": "dry_hcl_litmus"}]'::jsonb, '[{"kind": "equation", "label": "Neutralisation & Metal Oxide Reaction", "expression": "Acid + Base -> Salt + H2O  |  CuO(s) + 2HCl(aq) -> CuCl2(aq) + H2O(l)", "notes": "Metallic oxides are basic; non-metallic oxides are acidic."}, {"kind": "equation", "label": "Hydronium Formation & Alkali Zinc Reaction", "expression": "HCl + H2O -> H3O+ + Cl-  |  2NaOH(aq) + Zn(s) --(Heat)--> Na2ZnO2(aq) + H2(g)", "notes": "Na2ZnO2 = Sodium zincate."}]'::jsonb, 'Important Points:
• Aqueous solutions of acids, bases, AND glucose/alcohol behave differently: glucose & alcohol contain H atoms but do NOT ionize into H+, so they don''t conduct electricity.
• Acid + water dilution is strongly exothermic: add ACID to WATER dropwise, never water to concentrated acid.

Quick Revision Notes:
• Acids give H+/H3O+ in water (blue litmus -> red); Bases give OH- (red litmus -> blue).
• Phenolphthalein: colourless in acid, pink in base.
• Metal + Acid -> Salt + H2 (burns with pop sound).
• Carbonate/Bicarbonate + Acid -> Salt + CO2 + H2O.
• Glucose & alcohol do NOT release H+ ions in water.
• Always add acid slowly to water, never water to acid.

Common Mistakes:
• Saying dry HCl turns dry blue litmus red.
• Claiming all hydrogen-containing compounds (like glucose/ethanol) are acidic.

CBSE Exam Preparation:
• 3-mark NCERT classic: Activity showing alcohol and glucose do not conduct electricity in bulb circuit unlike HCl.
• Equation question: Excess CO2 in lime water clearing milkiness.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 2
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'pH', 'The pH scale measures how acidic or basic a solution is on a 0 to 14 scale based on hydrogen ion concentration [H+]. Smaller pH means MORE acidic (more H+), while larger pH means MORE basic (more OH-).', '1. Meaning of pH: ''p'' stands for potenz (power) of H+ ions.
   - pH < 7 -> Acidic (0–3 strong acid, 4–6 weak acid).
   - pH = 7 -> Neutral (pure distilled water).
   - pH > 7 -> Basic/Alkaline (8–10 weak base, 11–14 strong base).
2. Universal Indicator Colours: Deep red (pH 0–1) -> orange/yellow (weak acid) -> green (pH 7 neutral) -> blue/indigo/violet (pH 12–14 strong base).
3. Strong vs Weak Acids/Bases: Equal molar HCl ionizes almost completely (high [H+], pH ~1), whereas acetic acid CH3COOH ionizes partially (low [H+], pH ~3–4).', '[{"title": "Comparing [H+] Concentration Across pH Values", "problem": "Solutions A, B, C, D, E tested with universal indicator show pH 4, 1, 11, 7, and 9. Classify each and arrange [H+] in increasing order.", "steps": ["pH 7 (D) = neutral; pH 11 (C) = strongly alkaline; pH 9 (E) = weakly alkaline; pH 4 (A) = weakly acidic; pH 1 (B) = strongly acidic.", "Higher pH means LOWER [H+]: C (11) < E (9) < D (7) < A (4) < B (1)."], "solution": "Increasing [H+]: C < E < D < A < B", "concept_tag": "ph_ordering"}]'::jsonb, '[{"kind": "definition", "label": "pH Scale Boundaries", "expression": "pH < 7 Acidic | pH = 7 Neutral | pH > 7 Basic (Scale 0 to 14)", "notes": "Lower pH = higher H+ concentration; higher pH = higher OH- concentration."}, {"kind": "rule", "label": "Logarithmic Step Rule", "expression": "1 unit drop in pH = 10x increase in [H+(aq)]", "notes": "Every solution contains BOTH H+ and OH-; acidity depends on which dominates."}]'::jsonb, 'Important Points:
• Even basic solutions contain a tiny trace of H+(aq) ions (from water auto-ionization), just far less than OH-(aq).
• Diluting an acid decreases [H+] per unit volume and raises pH closer to 7 (never above 7).

Quick Revision Notes:
• pH measures [H+(aq)] concentration from 0 to 14.
• pH = 7 neutral (green on universal indicator).
• Lower pH = stronger acid; higher pH = stronger base.
• Strong acids (HCl, H2SO4, HNO3) ionize fully; weak (CH3COOH, H2CO3) ionize partially.
• Diluting an acid moves its pH UP toward 7; diluting a base moves pH DOWN toward 7.

Common Mistakes:
• Thinking larger pH number means stronger acid (it means weaker acid / stronger base!).
• Assuming basic solutions have zero H+ ions.

CBSE Exam Preparation:
• 2-mark NCERT favorite: Order 5 solutions A–E by increasing [H+] concentration.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 2
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Everyday applications', 'Living plants, human organs, tooth enamel, soil microbes, and even insect stings operate within narrow pH windows. Understanding pH lets us treat acidity, prevent tooth decay, neutralize soil, and soothe stings safely.', '1. Living Body pH: Human body functions between pH 7.0 and 7.8; acid rain (pH < 5.6) lowers river water pH and threatens aquatic life.
2. Digestive System: Stomach produces HCl for digestion; excess acid causes pain/indigestion, relieved using mild base antacids like Milk of Magnesia Mg(OH)2.
3. Tooth Decay: Tooth enamel (hardest body substance, calcium hydroxyapatite Ca10(PO4)6(OH)2 crystal—a crystalline form of calcium phosphate) begins corroding when mouth pH drops below 5.5 as bacteria ferment food sugars into acid; basic toothpaste neutralizes it.
4. Self-Defence in Nature: Honeybee and nettle hair inject methanoic acid (treat with mild base baking soda NaHCO3; dock plant leaves often grow near nettle!).', '[{"title": "Choosing Soil Treatment Based on pH", "problem": "A farmer tests soil pH and finds it is 4.8, harming crop yield. Which substance should be added and why?", "steps": ["pH 4.8 is strongly acidic.", "Add basic substances like quicklime CaO, slaked lime Ca(OH)2, or chalk CaCO3 to neutralize excess acid toward pH ~7."], "solution": "Add quicklime (CaO) or slaked lime (Ca(OH)2) to neutralize acidic soil.", "concept_tag": "soil_ph_neutralization"}]'::jsonb, '[{"kind": "rule", "label": "Key Biological pH Thresholds", "expression": "Body: 7.0–7.8 | Acid Rain: < 5.6 | Tooth Decay: < 5.5", "notes": "Tooth enamel = Calcium hydroxyapatite (insoluble in water, corrodes < 5.5)."}, {"kind": "equation", "label": "Antacid Neutralisation", "expression": "Mg(OH)2(s) + 2HCl(aq) -> MgCl2(aq) + 2H2O(l)", "notes": "Milk of Magnesia is a mild, non-corrosive base."}]'::jsonb, 'Important Points:
• Fresh milk (pH ~6) turns sour into curd (pH drops < 6 as lactic acid forms); milkmen add a pinch of baking soda (alkaline) to delay souring.
• Never treat indigestion or bee stings with strong caustic soda NaOH—always use mild bases like Mg(OH)2 or NaHCO3.

Quick Revision Notes:
• Body works in pH 7.0–7.8; rain < 5.6 is acid rain.
• Stomach HCl indigestion treated with Milk of Magnesia Mg(OH)2.
• Tooth enamel decays below pH 5.5; prevented by brushing with basic toothpaste.
• Bee sting / nettle hair injects methanoic acid -> apply mild base baking soda.
• Acidic soil neutralized using CaO, Ca(OH)2, or CaCO3.

Common Mistakes:
• Confusing calcium oxide/hydroxide treatment for acidic soil with alkaline soil treatment (organic compost adds acids for alkaline soil).
• Suggesting NaOH as an antacid (NaOH is corrosive!).

CBSE Exam Preparation:
• 3-mark case study: Milkman adding baking soda to fresh milk (why pH shifts to alkaline and why curd takes longer to set).', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 2
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Preparation of common salts', 'Ordinary table salt NaCl is the chemical raw material for industrial sodium hydroxide, bleaching powder, baking soda, and washing soda—while heating natural gypsum produces Plaster of Paris for casts and ceilings.', '1. Chlor-Alkali Process: Electrolysis of brine (aq. NaCl): 2NaCl(aq) + 2H2O(l) -> 2NaOH(aq) + Cl2(g, anode) + H2(g, cathode).
2. Bleaching Powder (CaOCl2): Ca(OH)2 + Cl2 -> CaOCl2 + H2O (used for bleaching cotton/wood pulp, disinfecting water).
3. Baking Soda (NaHCO3): NaCl + H2O + CO2 + NH3 -> NH4Cl + NaHCO3. Baking powder = NaHCO3 + mild edible acid (tartaric acid); heating releases CO2 making cakes spongy: 2NaHCO3 -> Na2CO3 + H2O + CO2.
4. Washing Soda (Na2CO3.10H2O): Recrystallize Na2CO3 + 10H2O -> Na2CO3.10H2O (removes permanent water hardness, glass/soap/paper).
5. Plaster of Paris (CaSO4.(1/2)H2O): Heat gypsum CaSO4.2H2O at 373 K; mixing with water sets back to hard gypsum. Water of crystallization = fixed number of H2O molecules per formula unit (CuSO4.5H2O blue turns white anhydrous CuSO4 on heating).', '[{"title": "Baking Powder Heating & Plaster of Paris Setting", "problem": "Write balanced equations for (i) heating baking soda and (ii) mixing Plaster of Paris with water.", "steps": ["(i) 2NaHCO3(s) --(Heat)--> Na2CO3(s) + H2O(l) + CO2(g) (CO2 makes bread/cake fluffy).", "(ii) CaSO4.(1/2)H2O + 1.5 H2O -> CaSO4.2H2O (hard solid gypsum mass)."], "solution": "(i) 2NaHCO3 -> Na2CO3 + H2O + CO2 | (ii) CaSO4.0.5H2O + 1.5H2O -> CaSO4.2H2O", "concept_tag": "salts_baking_pop"}]'::jsonb, '[{"kind": "equation", "label": "Chlor-Alkali & Bleaching Powder", "expression": "2NaCl + 2H2O -> 2NaOH + Cl2 + H2  |  Ca(OH)2 + Cl2 -> CaOCl2 + H2O", "notes": "Anode = Cl2 gas; Cathode = H2 gas; Near cathode = NaOH solution."}, {"kind": "equation", "label": "Gypsum <-> Plaster of Paris", "expression": "CaSO4.2H2O --(373 K)--> CaSO4.(1/2)H2O + 1.5H2O", "notes": "Two CaSO4 units share one water molecule (written as 1/2 H2O per formula unit)."}]'::jsonb, 'Important Points:
• Baking SODA is pure NaHCO3; Baking POWDER is NaHCO3 + mild edible acid (tartaric acid removes bitter Na2CO3 taste!).
• Water of crystallization is chemically bound—blue CuSO4.5H2O looks dry yet loses H2O turning white when heated.

Quick Revision Notes:
• Chlor-alkali products: NaOH (near cathode), H2 (cathode), Cl2 (anode).
• Bleaching powder: CaOCl2 (from dry slaked lime + Cl2).
• Baking soda: NaHCO3 (antacid, fire extinguisher, baking powder).
• Washing soda: Na2CO3.10H2O (removes permanent hardness of water).
• Plaster of Paris: CaSO4.(1/2)H2O formed at 373 K; store moisture-proof.
• Water of crystallization: CuSO4.5H2O (5), Na2CO3.10H2O (10), FeSO4.7H2O (7).

Common Mistakes:
• Writing Na2CO3.10H2O as ''wet''—crystals look dry because water is fixed in the crystal lattice.
• Confusing Baking Soda (NaHCO3) with Washing Soda (Na2CO3.10H2O).

CBSE Exam Preparation:
• 5-mark CBSE favorite: Identify powder X/Y/Z from preparation/uses or explain Chlor-Alkali products with diagram.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 2
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 3: Metals & Non-metals
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 3, 'Metals & Non-metals', 'Unit I — Chemical Substances: Nature & Behaviour (25 marks). Compare metallic/non-metallic behavior, reactivity series, extraction, ionic bonding, and corrosion prevention.', '["Unit I — Chemical Substances: Nature & Behaviour (25 marks)", "Contrast physical and chemical properties of metals vs non-metals, including amphoteric oxides.", "Apply the reactivity series to displacement reactions and metal extraction.", "Draw electron-dot ionic structures and explain corrosion prevention."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Properties', 'Metals are shiny, malleable, ductile conductors that lose electrons to form positive ions, whereas non-metals are mostly dull, brittle insulators that gain or share electrons. Important exceptions make this topic a favorite exam trap!', '1. Physical Exceptions:
   - Mercury (Hg) is liquid metal at room temp; Gallium (Ga) & Caesium (Cs) melt on palm.
   - Alkali metals (Li, Na, K) are soft (cut with knife) with low density & melting points.
   - Diamond (carbon allotrope) is hardest natural substance; Graphite conducts electricity; Iodine is lustrous non-metal; Bromine is liquid non-metal.
2. Chemical Reactions:
   - Oxygen: Metals form basic oxides; Al2O3 & ZnO are AMPHOTERIC oxides (react with both acids & alkalis). Non-metals form acidic/neutral oxides.
   - Water: K/Na react violently with cold water (catch fire!); Ca floats (H2 bubbles stick); Mg reacts with hot water; Al/Fe/Zn react with STEAM ONLY (3Fe + 4H2O -> Fe3O4 + 4H2); Cu/Ag/Au don''t react.
   - Dilute Acids: Metals above H give H2; HNO3 oxidizes H2 to H2O except very dilute HNO3 with Mg/Mn!', '[{"title": "Amphoteric Oxide Dual Reactions", "problem": "Define amphoteric oxides and show balanced equations for Al2O3 reacting with HCl and NaOH.", "steps": ["Amphoteric oxides behave as both acidic and basic oxides reacting with both acids and bases to produce salt and water.", "With acid: Al2O3(s) + 6HCl(aq) -> 2AlCl3(aq) + 3H2O(l).", "With base: Al2O3(s) + 2NaOH(aq) -> 2NaAlO2(aq) [Sodium aluminate] + H2O(l)."], "solution": "Al2O3 & ZnO are amphoteric oxides forming salts with both HCl and NaOH.", "concept_tag": "amphoteric_al2o3"}, {"title": "Why Nitric Acid Rarely Gives H2 with Metals", "problem": "Why do most metals not evolve H2 gas with HNO3, while Mg and Mn do?", "steps": ["HNO3 is a strong oxidizing agent—it oxidizes evolved H2 into H2O and reduces itself to NO/N2O/NO2.", "Very dilute (~1%) HNO3 reacts with Mg and Mn to release H2."], "solution": "HNO3 oxidizes H2 to water (exception: very dilute HNO3 + Mg/Mn).", "concept_tag": "hno3_oxidizing"}]'::jsonb, '[{"kind": "equation", "label": "Amphoteric Equations", "expression": "Al2O3 + 6HCl -> 2AlCl3 + 3H2O  |  Al2O3 + 2NaOH -> 2NaAlO2 + H2O", "notes": "Also ZnO + 2NaOH -> Na2ZnO2 + H2O."}, {"kind": "equation", "label": "Water Reactivity Reactions", "expression": "2Na + 2H2O -> 2NaOH + H2 + Heat  |  3Fe(s) + 4H2O(g) -> Fe3O4(s) + 4H2(g)", "notes": "Ca floats because H2 bubbles stick to its surface."}]'::jsonb, 'Important Points:
• Na and K are stored immersed in KEROSENE oil to prevent accidental reaction with air and moisture.
• Aqua regia (3 parts conc. HCl : 1 part conc. HNO3) dissolves noble metals gold and platinum.

Quick Revision Notes:
• Mercury = liquid metal; Bromine = liquid non-metal; Graphite = conducting non-metal.
• Na/K stored under kerosene; soft enough to cut with knife.
• Al2O3 and ZnO are amphoteric oxides.
• Ca & Mg float in water as H2 bubbles cling to metal surface.
• Al, Fe, Zn react with steam only; Cu, Ag, Au do not react with water or dil. HCl.

Common Mistakes:
• Saying Fe reacts with cold water to form rust quickly (it needs steam in lab reaction).
• Forgetting NaAlO2 formula (Sodium aluminate).

CBSE Exam Preparation:
• 3-mark regular: Distinguish metals vs non-metals by oxide nature and cold/hot/steam water tests.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Reactivity series', 'The reactivity series arranges metals from most eager electron-donors (K, Na) down to unreactive noble metals (Ag, Au), guiding both displacement reactions and choosing the right extraction method from ores.', '1. Order: K > Na > Ca > Mg > Al > Zn > Fe > Pb > [H] > Cu > Hg > Ag > Au.
2. Displacement Rule: A metal higher up displaces a lower metal''s salt solution (Fe + CuSO4 -> FeSO4 + Cu).
3. Extraction Metallurgy:
   - Low Reactivity (Hg, Cu): Heat sulphide ore in air -> oxide -> heat to metal (2HgS + 3O2 -> 2HgO + 2SO2 -> 2Hg + O2; 2Cu2O + Cu2S -> 6Cu + SO2).
   - Moderate Reactivity (Zn, Fe, Pb): Roasting (sulphides + excess O2 -> oxide) or Calcination (carbonates + limited air -> oxide), then reduction with Carbon (or Thermit with Al: Fe2O3 + 2Al -> 2Fe(l) + Al2O3 + Heat).
   - High Reactivity (K, Na, Ca, Mg, Al): Electrolytic reduction of molten chlorides/oxides (Al, Na at cathode!).', '[{"title": "Roasting vs Calcination & Thermit Reaction", "problem": "Differentiate roasting and calcination of zinc ores with balanced equations, and write the Thermit railway-welding equation.", "steps": ["Roasting (sulphide, excess air): 2ZnS(s) + 3O2(g) --(Heat)--> 2ZnO(s) + 2SO2(g).", "Calcination (carbonate, limited air): ZnCO3(s) --(Heat)--> ZnO(s) + CO2(g).", "Thermit reaction: Fe2O3(s) + 2Al(s) -> 2Fe(l) + Al2O3(s) + Heat (molten iron welds cracked tracks)."], "solution": "Roasting gives SO2 (for sulphides); Calcination gives CO2 (for carbonates).", "concept_tag": "roasting_calcination_thermit"}]'::jsonb, '[{"kind": "rule", "label": "Extraction Tier by Reactivity", "expression": "K–Al: Molten Electrolysis | Zn–Pb: Carbon/Al Reduction | Hg–Cu: Self/Heat Reduction", "notes": "Top metals have greater affinity for O2 than Carbon has, so Carbon cannot reduce Al2O3 or Na2O!"}, {"kind": "equation", "label": "Electrolytic Refining of Copper", "expression": "Anode (impure Cu): Cu -> Cu2+ + 2e- | Cathode (pure Cu): Cu2+ + 2e- -> Cu", "notes": "Insoluble impurities (Au, Ag) settle beneath anode as ''anode mud''."}]'::jsonb, 'Important Points:
• Carbon CANNOT reduce oxides of Na, Mg, Ca, or Al because those metals bind oxygen stronger than carbon does.
• During electrolytic refining, impure metal is ALWAYS the ANODE (+), and thin pure metal strip is ALWAYS the CATHODE (-).

Quick Revision Notes:
• Reactivity: K > Na > Ca > Mg > Al > Zn > Fe > Pb > [H] > Cu > Hg > Ag > Au.
• Roasting = sulphide + excess air; Calcination = carbonate + limited air.
• Thermit reaction: Fe2O3 + 2Al -> 2Fe(molten) + Al2O3 + Heat.
• Top metals (K–Al) extracted by molten electrolysis (metal deposits at cathode).
• Electrolytic refining puts impure metal at anode, pure strip at cathode; anode mud collects under anode.

Common Mistakes:
• Swapping roasting (sulphide) and calcination (carbonate).
• Placing impure copper at cathode instead of anode during electrolytic refining.

CBSE Exam Preparation:
• 5-mark CBSE metallurgy staple: Explain extraction steps for moderate vs high reactivity metals + draw labelled Cu refining diagram.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Ionic compounds', 'When a metal transfers its outer electrons completely to a non-metal, opposite electrical charges attract powerfully into a rigid crystal lattice—creating ionic (electrovalent) compounds with very high melting points.', '1. Formation (Electron-Dot): Metal loses 1–3 valence electrons -> cation (Na+ [2,8], Mg2+ [2,8]); Non-metal gains electrons -> anion (Cl- [2,8,8], O2- [2,8]). Electrostatic attraction binds them.
2. Properties:
   - Physical nature: Hard, brittle crystalline solids (strong inter-ionic force).
   - High melting and boiling points (huge energy needed to break lattice).
   - Solubility: Soluble in polar water, insoluble in organic solvents (petrol, kerosene).
   - Conduction: Do NOT conduct electricity in SOLID state (ions fixed in lattice), but conduct strongly when MOLTEN or AQUEOUS (free mobile ions).', '[{"title": "Electron-Dot Formation of MgCl2 & Conduction Behavior", "problem": "Show MgCl2 formation by electron transfer and explain why it conducts when dissolved in water or melted, not as solid crystal.", "steps": ["Mg (2, 8, 2) loses 2 valence e- -> Mg2+ (2, 8).", "Two Cl atoms (2, 8, 7) each gain 1 e- -> two Cl- (2, 8, 8) ions.", "Solid state: ions held tightly in rigid lattice cannot move. Aqueous/molten state: electrostatic pull weakens, freeing ions to move toward electrodes."], "solution": "Mg2+ [:Cl:]2-; free mobile ions carry charge only in molten or aqueous state.", "concept_tag": "ionic_mgcl2"}]'::jsonb, '[{"kind": "definition", "label": "Ionic Bond", "expression": "Electrostatic attraction between metal cation (+n) and non-metal anion (-m)", "notes": "Formed by complete electron transfer, NOT electron sharing."}, {"kind": "rule", "label": "Ionic Conductivity Rule", "expression": "Solid = Insulator (fixed ions) | Molten / Aqueous = Conductor (mobile ions)", "notes": "Soluble in water; insoluble in kerosene/petrol."}]'::jsonb, 'Important Points:
• Ionic compounds are molecules-free crystal lattices (say ''formula unit'', not ''molecule'').
• They conduct electricity via mobile IONS (not free electrons like copper wire).

Quick Revision Notes:
• Formed by electron transfer from metal to non-metal.
• Hard, brittle solids with very high melting and boiling points.
• Soluble in water; insoluble in kerosene/petrol.
• Insulators when solid; conductors when molten or aqueous.
• Show valence electrons with dots/crosses and arrow transfer in exams.

Common Mistakes:
• Saying solid NaCl conducts electricity or carries current via free electrons instead of mobile ions.
• Drawing covalent shared circles for NaCl or MgCl2 instead of brackets + charges.

CBSE Exam Preparation:
• 3-mark regular: Draw electron-dot structures for Na2O or MgCl2 and explain 2 physical properties.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Corrosion', 'Corrosion slowly eats away exposed metal surfaces when air, moisture, and atmospheric gases react chemically—turning iron into flaky brown rust, copper green, and silver black. Alloys and zinc coats stop it.', '1. Metal-Specific Tarnishes:
   - Silver: Reacts with atmospheric H2S -> black Ag2S.
   - Copper: Reacts with moist CO2 -> green basic copper carbonate CuCO3.Cu(OH)2.
   - Iron: Needs BOTH air (O2) and water (moisture) -> reddish-brown hydrated ferric oxide Fe2O3.xH2O.
2. Prevention: Painting, oiling, greasing, chrome plating, anodising (thick Al2O3 coat on Al), galvanisation (coating Fe/steel with Zn—protects even if scratched since Zn is more reactive than Fe!), and alloying.
3. Key Alloys: Stainless steel (Fe+Ni+Cr, rust-free), Brass (Cu+Zn), Bronze (Cu+Sn), Solder (Pb+Sn, low melting point for welding wires), Amalgam (contains Hg). Pure 24-carat gold is too soft -> 22-carat adds 2 parts Cu/Ag.', '[{"title": "Air + Moisture Rusting Experiment & Alloy Rationale", "problem": "Why do we galvanise iron buckets and alloy pure 24-carat gold with copper?", "steps": ["Three test-tube proof: Tube A (air + water -> rusts), Tube B (boiled water + oil layer, no air -> no rust), Tube C (anhydrous CaCl2 drying agent, no water -> no rust).", "Zinc layer protects iron even after scratching because Zn > Fe oxidizes first.", "Pure 24-carat gold is very soft; alloying 22 parts gold + 2 parts Cu/Ag makes durable jewellery."], "solution": "Rust needs BOTH O2 and H2O; Zn protects sacrificially; 22-carat gold resists bending.", "concept_tag": "corrosion_galvanise_gold"}]'::jsonb, '[{"kind": "rule", "label": "Three Corrosion Products", "expression": "Fe -> Fe2O3.xH2O (brown) | Cu -> basic CuCO3 (green) | Ag -> Ag2S (black)", "notes": "Iron requires BOTH O2 and water simultaneously to rust."}, {"kind": "definition", "label": "Important CBSE Alloys", "expression": "Brass: Cu+Zn | Bronze: Cu+Sn | Solder: Pb+Sn | Stainless Steel: Fe+Cr+Ni | Amalgam: Hg + metal", "notes": "Alloys generally have lower electrical conductivity and melting point than pure parent metals."}]'::jsonb, 'Important Points:
• Anhydrous CaCl2 in test tube experiments acts as a drying agent absorbing moisture.
• Bronze and Brass (Cu alloys) have much lower electrical conductivity than pure copper.

Quick Revision Notes:
• Iron rusting requires BOTH air and moisture.
• Silver tarnish = black Ag2S; Copper = green basic carbonate.
• Galvanisation coats Fe with Zn (protects even when scratched).
• 24-carat = pure gold (soft); 22-carat = 22 parts Au + 2 parts Cu/Ag.
• Solder (Pb + Sn) has low melting point for joining electric wires.

Common Mistakes:
• Mixing up Brass (Cu + Zn) and Bronze (Cu + Sn).
• Saying rust forms in dry air alone or air-free water alone.

CBSE Exam Preparation:
• 3-mark activity proof: Design test-tube experiment proving iron needs both air and moisture to rust.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 3
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 4: Carbon Compounds
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 4, 'Carbon Compounds', 'Unit I — Chemical Substances: Nature & Behaviour (25 marks). Understand covalent bonding, homologous series, IUPAC nomenclature, chemical properties, ethanol, ethanoic acid, and soaps.', '["Unit I — Chemical Substances: Nature & Behaviour (25 marks)", "Explain tetravalency, catenation, and covalent bonding in carbon.", "Classify homologous series and apply IUPAC naming with functional groups.", "Understand combustion, oxidation, addition, substitution, ethanol, ethanoic acid, and micelle cleaning."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Covalent bonding', 'Unlike metals and non-metals that transfer electrons into ions, carbon has 4 valence electrons and completes its octet by SHARING electrons through strong covalent bonds—building chains, branches, and rings.', '1. Why Carbon Shares Electrons: Carbon (atomic no. 6 -> 2, 4) cannot gain 4 e- to form C4- (6 protons cannot hold 10 e- stably) and cannot lose 4 e- to form C4+ (requires prohibitive energy). Thus it shares 4 e- (tetravalency).
2. Catenation & Versatile Nature: Carbon forms strong C–C single, double, and triple bonds into straight chains, branched chains, and rings (benzene C6H6).
3. Properties of Covalent Compounds: Strong bonds INSIDE molecules, weak intermolecular forces BETWEEN molecules -> low melting/boiling points and poor electricity conduction (no ions).
4. Saturated vs Unsaturated: Single C–C bonds only (saturated, less reactive) vs C=C or C≡C bonds (unsaturated, more reactive).', '[{"title": "Electron-Dot Structures of CH4, CO2, and Cyclopentane", "problem": "Draw/describe covalent sharing in methane (CH4), carbon dioxide (CO2), and cyclopentane (C5H10).", "steps": ["CH4: Central C shares 1 pair with each of 4 H atoms (4 single covalent bonds, octet around C, duplet around H).", "CO2: O=C=O (double covalent bond—2 shared pairs—on both sides of C).", "Cyclopentane (C5H10): 5 carbons in a pentagon ring, each bonded to 2 H atoms."], "solution": "CH4 has 4 single bonds; CO2 has two double bonds; C5H10 is a 5-carbon saturated ring.", "concept_tag": "covalent_ch4_co2"}]'::jsonb, '[{"kind": "definition", "label": "Covalent Bond & Carbon Versatility", "expression": "Covalent bond = shared electron pair | Carbon versatility = Catenation + Tetravalency", "notes": "Single = 1 pair (H2, CH4); Double = 2 pairs (O2, CO2, C2H4); Triple = 3 pairs (N2, C2H2)."}, {"kind": "rule", "label": "Saturated vs Unsaturated", "expression": "Saturated (C–C single only) | Unsaturated (C=C or C≡C present)", "notes": "Benzene (C6H6) is a 6-C ring with alternating double and single bonds."}]'::jsonb, 'Important Points:
• Diamond (rigid 3D tetrahedral network, 4 C bonds -> hardest insulator) vs Graphite (hexagonal layers, 3 bonds + 1 delocalized e- -> slippery conductor) vs Buckminsterfullerene C60.
• Isomers share the same molecular formula (e.g. butane & isobutane C4H10) but have different structures.

Quick Revision Notes:
• Carbon (2, 4) shares 4 valence electrons; never forms C4+ or C4-.
• Two reasons for millions of carbon compounds: Catenation & Tetravalency.
• Covalent molecules have low m.p./b.p. (weak intermolecular forces) and don''t conduct electricity.
• Single (1 pair), Double (2 pairs), Triple (3 pairs).
• Structural isomers first start at Butane (C4H10: 2 isomers) and Pentane (C5H12: 3 isomers).

Common Mistakes:
• Saying weak intermolecular forces mean weak covalent bonds (NO—internal covalent bonds are VERY strong!).
• Counting C3H8 (propane) as having structural isomers (none!).

CBSE Exam Preparation:
• 3-mark regular: Draw electron-dot structures of S8 (crown ring), N2, H2S, or ethanoic acid; draw structural isomers of pentane.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Homologous series', 'A homologous series is a chemical family where every member shares the same functional group and general formula, and consecutive members grow step by step by one -CH2- unit (14 u).', '1. Characteristics:
   - Same general formula & functional group.
   - Successive members differ by -CH2- group and molecular mass 14 u (12 + 2x1).
   - Similar chemical properties (controlled by the functional group).
   - Gradual progression in physical properties (melting point, boiling point, solubility change smoothly with increasing molar mass).
2. Hydrocarbon Families: Alkanes (CnH2n+2), Alkenes (CnH2n, starts at n=2 C2H4), Alkynes (CnH2n-2, starts at n=2 C2H2).', '[{"title": "Identifying Homologues and Molecular Differences", "problem": "From C2H4, C3H6, C3H8, C4H8, C4H6: group members of the alkene homologous series and give their mass difference.", "steps": ["Check general formula CnH2n: C2H4 (n=2), C3H6 (n=3), C4H8 (n=4).", "C3H8 is an alkane (CnH2n+2); C4H6 is an alkyne (CnH2n-2).", "Adjacent alkenes differ by -CH2- = 12 + 2(1) = 14 u."], "solution": "Alkenes: C2H4, C3H6, C4H8; consecutive mass difference = 14 u (-CH2-).", "concept_tag": "homologous_alkenes"}]'::jsonb, '[{"kind": "formula", "label": "General Formulas", "expression": "Alkanes: CnH2n+2 | Alkenes: CnH2n | Alkynes: CnH2n-2 | Alcohols: CnH2n+1OH", "notes": "n >= 1 for alkanes/alcohols; n >= 2 for alkenes/alkynes!"}, {"kind": "rule", "label": "Homologous Step", "expression": "Consecutive member delta = -CH2- (Molecular mass delta = 14 u)", "notes": "Chemical properties stay similar; physical properties (b.p.) rise with mass."}]'::jsonb, 'Important Points:
• Methene (CH2) and Methyne (CH) do NOT exist because a C=C or C≡C bond needs at least 2 carbons!
• Boiling point increases steadily down a homologous series as molecular size increases.

Quick Revision Notes:
• Shared functional group -> similar chemical properties.
• Successive members differ by -CH2- and 14 u.
• Alkanes CnH2n+2 (saturated); Alkenes CnH2n; Alkynes CnH2n-2.
• Physical properties (b.p./m.p.) show gradual variation.
• Alcohols/aldehydes/acids also form homologous series (e.g. CH3OH, C2H5OH, C3H7OH).

Common Mistakes:
• Listing ''Methene'' as the first alkene (first alkene is Ethene C2H4!).
• Claiming physical properties remain identical across a homologous series.

CBSE Exam Preparation:
• 2-mark regular: Write 2nd and 3rd members of alcohol/ketone/alkyne series and explain why m.p. increases.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Nomenclature', 'IUPAC naming gives every carbon compound a unique, unambiguous name made of its carbon-chain length (meth-, eth-, prop-, but-, pent-, hex-) plus a prefix or suffix identifying its functional group.', '1. Word Roots: 1C=meth, 2C=eth, 3C=prop, 4C=but, 5C=pent, 6C=hex.
2. Suffix / Prefix Rules (replace terminal ''-e'' of alkane before vowel suffix):
   - Haloalkane (-Cl, -Br): Prefix chloro-, bromo- (Chloropropane).
   - Alcohol (-OH): Suffix -ol (Propanol).
   - Aldehyde (-CHO): Suffix -al (Propanal).
   - Ketone (>C=O, needs >=3 carbons!): Suffix -one (Propanone CH3-CO-CH3).
   - Carboxylic Acid (-COOH): Suffix -oic acid (Propanoic acid).
   - Double bond (C=C): -ene; Triple bond (C≡C): -yne.', '[{"title": "Naming Compounds with Functional Groups", "problem": "Give IUPAC names for (i) CH3-CH2-Br, (ii) HCHO, (iii) CH3-CO-CH3, (iv) CH3-CH2-COOH.", "steps": ["(i) 2 carbons + Br prefix -> Bromoethane.", "(ii) 1 carbon + -CHO -> Methanal.", "(iii) 3 carbons + internal C=O -> Propanone.", "(iv) Count carbon INSIDE -COOH! 3 carbons total -> Propanoic acid."], "solution": "(i) Bromoethane, (ii) Methanal, (iii) Propanone, (iv) Propanoic acid", "concept_tag": "iupac_naming"}]'::jsonb, '[{"kind": "definition", "label": "Functional Group Prefixes & Suffixes", "expression": "-Cl/-Br: chloro/bromo- | -OH: -ol | -CHO: -al | >C=O: -one | -COOH: -oic acid", "notes": "Smallest aldehyde = Methanal (HCHO); Smallest ketone = Propanone (CH3COCH3)."}, {"kind": "rule", "label": "Carbon-Count Rule", "expression": "Include the carbon atom inside -CHO and -COOH in the main chain count!", "notes": "For CH3-CH2-COOH, chain is 3 carbons (prop-), NOT 2 (eth-)."}]'::jsonb, 'Important Points:
• Ethanal is CH3CHO (2 carbons); Methanoic acid is HCOOH (1 carbon); Propanone is the smallest ketone (3 carbons).
• Terminal ''-e'' is kept before consonant prefix (chloroethane), dropped before vowel suffix (ethanol, propanal).

Quick Revision Notes:
• Roots: 1 meth, 2 eth, 3 prop, 4 but, 5 pent, 6 hex.
• -OH -> -ol; -CHO -> -al; >C=O -> -one; -COOH -> -oic acid.
• -Cl/-Br -> chloro-/bromo- prefix.
• Include C of -CHO and -COOH when counting longest chain.
• First ketone has 3 carbons (Propanone); 1-C and 2-C ketones don''t exist.

Common Mistakes:
• Naming CH3COOH as ''Methanoic acid'' by forgetting the COOH carbon (it is Ethanoic acid!).
• Mixing up -al (aldehyde) and -ol (alcohol) in handwriting/spelling.

CBSE Exam Preparation:
• 2–3 mark exam standard: Write IUPAC names from displayed structures or draw structures for butanone / hexanal / bromopentane.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Chemical properties', 'Carbon compounds undergo four signature reactions: burning in oxygen (combustion), gaining oxygen into acids (oxidation), adding H2 across multiple bonds (addition), and swapping H for Cl in sunlight (substitution).', '1. Combustion: Complete burning gives CO2 + H2O + heat + light (CH4 + 2O2 -> CO2 + 2H2O). Saturated hydrocarbons give clean blue flame; unsaturated give yellow sooty flame. Incomplete air supply turns even saturated fuels sooty (blackening pan bottoms!).
2. Oxidation: Ethanol oxidizes to Ethanoic acid with alkaline KMnO4 + heat OR acidified K2Cr2O7 + heat: CH3CH2OH --(Alk. KMnO4 / Heat)--> CH3COOH.
3. Addition: Unsaturated alkenes/alkynes add H2 in presence of Nickel (Ni) or Palladium (Pd) catalyst to form saturated alkanes (Hydrogenation converts liquid vegetable oils into solid vanaspati ghee).
4. Substitution: Saturated alkanes react with Cl2 in sunlight replacing H atoms step by step: CH4 + Cl2 --(Sunlight)--> CH3Cl + HCl.', '[{"title": "Oxidation vs Hydrogenation Equations", "problem": "Write balanced equations for (i) oxidation of ethanol using alkaline KMnO4 and (ii) hydrogenation of ethene.", "steps": ["(i) CH3CH2OH + 2[O] --(Alkaline KMnO4 + Heat / Acidified K2Cr2O7)--> CH3COOH + H2O.", "(ii) CH2=CH2 + H2 --(Ni / Pd catalyst, Heat)--> CH3–CH3."], "solution": "(i) CH3CH2OH -> CH3COOH + H2O | (ii) C2H4 + H2 --(Ni)--> C2H6", "concept_tag": "carbon_ox_add"}]'::jsonb, '[{"kind": "equation", "label": "Four Core Carbon Reactions", "expression": "CH4+2O2->CO2+2H2O | CH3CH2OH--(KMnO4)->CH3COOH | C2H4+H2--(Ni)->C2H6 | CH4+Cl2--(hv)->CH3Cl+HCl", "notes": "KMnO4 / K2Cr2O7 are oxidizing agents; Ni / Pd are hydrogenation catalysts."}, {"kind": "rule", "label": "Unsaturation Lab Test", "expression": "Bromine water (orange-brown) decolourises ONLY with unsaturated (C=C / C≡C) compounds", "notes": "Saturated alkanes do NOT decolourise bromine water."}]'::jsonb, 'Important Points:
• Vegetable oils contain healthy unsaturated chains; saturated animal fats and hydrogenated vanaspati ghee are less healthy.
• If gas stove air holes get blocked, incomplete combustion yields yellow sooty flame blackening vessels.

Quick Revision Notes:
• Combustion: CO2 + H2O + heat/light (saturated = clean blue; unsaturated = yellow sooty).
• Alkaline KMnO4 / acidified K2Cr2O7 oxidizes alcohols to carboxylic acids.
• Addition (+H2 with Ni/Pd) turns unsaturated oils into saturated fats.
• Substitution (+Cl2 in sunlight) replaces H in saturated alkanes.
• Bromine water test distinguishes saturated vs unsaturated hydrocarbons.

Common Mistakes:
• Saying alkanes undergo addition reactions (only unsaturated alkenes/alkynes undergo addition!).
• Saying vegetable oils are saturated (they are unsaturated!).

CBSE Exam Preparation:
• 3-mark regular: Distinguish butter vs cooking oil chemically (Br2 water) and explain blackened cooking vessel bottoms.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 5, 'Ethanol', 'Ethanol (C2H5OH) is a neutral liquid fuel and industrial solvent that reacts briskly with sodium metal to release hydrogen gas and loses water when heated with concentrated sulphuric acid to form ethene.', '1. Physical Properties: Liquid at room temp, b.p. 351 K, miscible in water in all proportions, neutral to litmus. Used in tincture of iodine, cough syrups, tonics, and petrol-blended fuel.
2. Reaction with Sodium: 2Na + 2CH3CH2OH -> 2CH3CH2ONa (Sodium ethoxide) + H2(g) (pop test!).
3. Dehydration to Ethene: Heating ethanol at 443 K with excess concentrated H2SO4 removes a water molecule: CH3CH2OH --(Hot conc. H2SO4, 443 K)--> CH2=CH2 + H2O (conc. H2SO4 acts as dehydrating agent).
4. Denatured Alcohol & Methanol Hazard: Methanol (CH3OH) is oxidized in liver to toxic methanal causing blindness/death; industrial ethanol is denatured with methanol + blue dye.', '[{"title": "Identifying Ethanol from Sodium & Dehydration Tests", "problem": "An organic liquid X (C2H6O) gives H2 gas with Na and forms gas Y on heating with excess conc. H2SO4 at 443 K. Identify X, Y and write equations.", "steps": ["X = Ethanol (CH3CH2OH). With Na: 2Na + 2CH3CH2OH -> 2CH3CH2ONa + H2(g).", "Dehydration at 443 K: CH3CH2OH --(conc. H2SO4, 443 K)--> CH2=CH2 (Y = Ethene) + H2O."], "solution": "X = Ethanol (CH3CH2OH), Y = Ethene (CH2=CH2)", "concept_tag": "ethanol_reactions"}]'::jsonb, '[{"kind": "equation", "label": "Sodium Reaction & Dehydration", "expression": "2Na + 2C2H5OH -> 2C2H5ONa + H2↑  |  C2H5OH --(conc. H2SO4, 443 K)--> CH2=CH2 + H2O", "notes": "Conc. H2SO4 acts as a dehydrating agent removing H2O."}, {"kind": "definition", "label": "Denatured Alcohol", "expression": "Industrial ethanol + poisonous methanol/CuSO4 + pyridine", "notes": "Prevents misuse as a beverage while remaining usable as industrial solvent."}]'::jsonb, 'Important Points:
• Ethanol is NEUTRAL to litmus (does not release H+ easily, unlike carboxylic acids).
• Role of hot conc. H2SO4 at 443 K is specifically DEHYDRATING AGENT.

Quick Revision Notes:
• Formula: CH3CH2OH / C2H5OH; neutral, miscible in water.
• Reacts with Na -> Sodium ethoxide + H2 gas (burns with pop).
• Heated with excess conc. H2SO4 at 443 K -> Ethene + H2O.
• Conc. H2SO4 = dehydrating agent.
• Denatured alcohol contains poisonous methanol + dye.

Common Mistakes:
• Saying ethanol turns blue litmus red (it is neutral!).
• Forgetting temperature 443 K or conc. H2SO4 role in dehydration.

CBSE Exam Preparation:
• 3-mark classic: Identify X (C2H6O) converting to Ethene and Ethanoic acid.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 6, 'Ethanoic acid', 'Ethanoic acid (CH3COOH, acetic acid) makes vinegar sour and behaves as a weak carboxylic acid—reacting with carbonates to fizz CO2 and combining with alcohols to produce fruity-smelling esters.', '1. Physical Properties: 5–8% aqueous solution = vinegar; pure ethanoic acid freezes at 290 K into ice-like crystals (''glacial acetic acid''). Weak acid (ionizes partially).
2. Esterification: Ethanoic acid + Ethanol <--(Conc. H2SO4)--> Ethyl ethanoate (sweet-smelling ester) + H2O.
3. Saponification (Hydrolysis with Base): Ester + NaOH -> Ethanol + Sodium ethanoate (CH3COOC2H5 + NaOH -> C2H5OH + CH3COONa)—basis of soap making!
4. Acid Reactions:
   - With NaOH: CH3COOH + NaOH -> CH3COONa + H2O.
   - With Carbonates/Bicarbonates: 2CH3COOH + Na2CO3 -> 2CH3COONa + H2O + CO2↑ (and CH3COOH + NaHCO3 -> CH3COONa + H2O + CO2↑)—brisk effervescence distinguishes ethanoic acid from ethanol!', '[{"title": "Esterification, Saponification & Litmus/NaHCO3 Differentiation", "problem": "Write equations for (i) esterification of ethanoic acid with ethanol and (ii) saponification of the ester.", "steps": ["(i) CH3COOH + C2H5OH <--(conc. H2SO4)--> CH3COOC2H5 + H2O (fruity smell).", "(ii) CH3COOC2H5 + NaOH -> C2H5OH + CH3COONa."], "solution": "Produces sweet-smelling Ethyl ethanoate, reversed cleanly by NaOH.", "concept_tag": "ester_saponify"}]'::jsonb, '[{"kind": "equation", "label": "Esterification & Saponification", "expression": "CH3COOH + C2H5OH --(H+)--> CH3COOC2H5 + H2O  |  CH3COOC2H5 + NaOH -> CH3COONa + C2H5OH", "notes": "Conc. H2SO4 acts as catalyst and removes water to drive ester formation forward."}, {"kind": "equation", "label": "Carbonate Effervescence Test", "expression": "CH3COOH + NaHCO3 -> CH3COONa + H2O + CO2↑", "notes": "Distinguishes ethanoic acid (fizz) from ethanol (no reaction)."}]'::jsonb, 'Important Points:
• Pure ethanoic acid melts at 290 K (17°C), freezing in winter climates -> called glacial acetic acid.
• Conc. H2SO4 in esterification acts as catalyst + dehydrating agent; in ethanol->ethene it only dehydrates.

Quick Revision Notes:
• 5–8% CH3COOH = vinegar; pure freezing form = glacial acetic acid (290 K).
• Weak acid: turns blue litmus red.
• Esterification: Acid + Alcohol -> sweet-smelling Ester + Water.
• Saponification: Ester + NaOH -> Alcohol + Sodium carboxylate salt.
• NaHCO3/Na2CO3 produces brisk CO2 effervescence with CH3COOH (no reaction with C2H5OH).

Common Mistakes:
• Confusing ethanol and ethanoic acid in functional-group tests (only CH3COOH fizzes with NaHCO3!).
• Writing CH3COONa formula wrongly in carbonate reactions.

CBSE Exam Preparation:
• 3–5 mark CBSE top pattern: Distinguish ethanol vs ethanoic acid; write esterification + saponification.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 7, 'Soaps and detergents', 'Oil and grease refuse to dissolve in water alone, so soap molecules act like microscopic double-ended bridges—grabbing oily dirt with their hydrocarbon tails while holding onto water with their ionic heads to form micelles.', '1. Amphipathic Structure: Soaps (sodium/potassium salts of long-chain fatty acids, R–COO- Na+) have two ends:
   - Hydrophobic (water-repelling, oil-loving) long hydrocarbon tail.
   - Hydrophilic (water-loving) ionic carboxylate head.
2. Micelle Cleaning Action: In water above critical concentration, soap molecules arrange into spherical clusters (micelles) with tails pointing inward trapping oily dirt at the center and charged heads facing outward into water; agitation lifts the dirt emulsion away on rinsing (note: soap solutions scatter light and look cloudy!).
3. Hard Water Problem: Hard water contains dissolved Ca2+ and Mg2+ ions that react with soap to form insoluble curdy precipitate (scum), wasting soap.
4. Synthetic Detergents: Sodium salts of sulphonic acids or ammonium salts with Cl-/Br-; their Ca/Mg salts remain soluble, so detergents lather cleanly even in hard water.', '[{"title": "Micelle Formation & Hard Water Scum Explanation", "problem": "Explain why soap cleans oily clothes via micelles yet fails to form good lather in hard water.", "steps": ["Soap tails dissolve into oil droplets while ionic heads face outer water, forming negatively charged micelles that repel each other and rinse away as an emulsion.", "In hard water, Ca2+ and Mg2+ ions replace Na+ in soap forming insoluble curdy scum instead of lather; detergents avoid scum formation."], "solution": "Micelles trap oil inside hydrophobic cores; hard-water Ca2+/Mg2+ forms insoluble scum with soap.", "concept_tag": "micelle_scum"}]'::jsonb, '[{"kind": "definition", "label": "Soap vs Detergent Chemistry", "expression": "Soap: R–COO- Na+ (forms scum with Ca2+/Mg2+) | Detergent: R–SO3- Na+ (no scum)", "notes": "Detergents clean effectively in both soft and hard water."}, {"kind": "definition", "label": "Micelle Parts", "expression": "Hydrophobic tail (oil-soluble) INWARD  +  Hydrophilic head (water-soluble) OUTWARD", "notes": "Micelles do not form in pure ethanol (hydrocarbon tails dissolve directly in ethanol)."}]'::jsonb, 'Important Points:
• Soap forms micelles in WATER, NOT in ethanol (because ethanol dissolves the hydrocarbon tail directly!).
• Hardness of water comes from soluble Calcium (Ca2+) and Magnesium (Mg2+) salts.

Quick Revision Notes:
• Soap = Na+/K+ salt of long-chain carboxylic acid.
• Hydrophobic tail dissolves in oil/grease; hydrophilic head faces water.
• Micelles stay suspended as emulsion and wash away on agitation.
• Hard water (Ca2+, Mg2+) precipitates soap as insoluble scum.
• Detergents (sulphonates/ammonium salts) work cleanly in hard water.

Common Mistakes:
• Drawing micelle tails pointing OUTWARD toward water instead of INWARD into oil.
• Confusing which end is hydrophilic vs hydrophobic.

CBSE Exam Preparation:
• 3–5 mark NCERT classic: Draw labelled micelle diagram and explain why scum forms in hard water.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 4
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 5: Life Processes
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 5, 'Life Processes', 'Unit II — World of Living (25 marks). Examine autotrophic/heterotrophic nutrition, cellular respiration, human & plant transport, and kidney excretion.', '["Unit II — World of Living (25 marks)", "Explain photosynthesis events and human alimentary canal enzymes.", "Compare aerobic vs anaerobic respiration pathways and alveolar gas exchange.", "Describe double circulation, plant xylem/phloem transport, and nephron urine formation."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Nutrition', 'Nutrition is how living organisms obtain and process food for energy and growth—plants build their own glucose from CO2 and sunlight (autotrophic), while animals digest complex food into tiny absorbable nutrients (heterotrophic).', '1. Photosynthesis: 6CO2 + 12H2O --(Chlorophyll, Sunlight)--> C6H12O6 + 6O2 + 6H2O. Three events: (i) light absorption by chlorophyll, (ii) conversion to chemical energy & photolysis splitting H2O into H2 + O2, (iii) reduction of CO2 to carbohydrates (desert plants absorb CO2 at night and reduce by day!).
2. Guard Cells & Stomata: Swell with water -> open pore for gas exchange; shrink -> close.
3. Human Digestion Sequence:
   - Mouth: Salivary amylase (ptyalin) breaks starch -> maltose (simple sugar).
   - Stomach (gastric glands): HCl (acidic medium + kills germs), Pepsin (digests proteins), Mucus (protects stomach lining from HCl).
   - Small Intestine (site of COMPLETE digestion): Bile from liver (no enzymes; makes food alkaline + emulsifies large fat globules); Pancreatic trypsin (proteins), lipase (emulsified fats), amylase; Intestinal juice turns proteins->amino acids, carbs->glucose, fats->fatty acids + glycerol; Villi maximize absorption surface area.', '[{"title": "Digestive Enzymes, Bile Action & Villi Function", "problem": "Trace protein and fat digestion from stomach to small intestine, noting the role of bile and villi.", "steps": ["Stomach: HCl activates pepsin (acidic medium) breaking proteins partially.", "Small intestine: Bile juice makes acidic chyme alkaline (for pancreatic enzymes) and emulsifies large fat globules into tiny droplets.", "Trypsin finishes proteins -> amino acids; Lipase breaks emulsified fats -> fatty acids + glycerol; richly vascularized villi absorb nutrients."], "solution": "Bile emulsifies fats & sets alkaline pH; enzymes finish breakdown; villi absorb into blood.", "concept_tag": "human_digestion"}]'::jsonb, '[{"kind": "equation", "label": "Photosynthesis Balanced Equation", "expression": "6CO2 + 12H2O --(Chlorophyll, Sunlight)--> C6H12O6 + 6O2 + 6H2O", "notes": "Reserve food in plants = Starch; in animals = Glycogen."}, {"kind": "definition", "label": "Key Digestive Enzymes", "expression": "Salivary amylase (starch) | Pepsin & Trypsin (protein) | Lipase (fats)", "notes": "Small intestine length is longer in herbivores (cellulose digestion) than carnivores."}]'::jsonb, 'Important Points:
• Bile juice contains NO digestive enzymes—yet digestion in the small intestine stalls without its alkalinity and fat emulsification!
• Herbivores need longer small intestines to digest tough plant cellulose; carnivores have shorter ones.

Quick Revision Notes:
• Photosynthesis: 6CO2 + 12H2O -> C6H12O6 + 6O2 + 6H2O.
• Desert plants take CO2 at night into an intermediate acid.
• Stomach HCl kills bacteria and creates acidic pH for pepsin; mucus shields stomach wall.
• Bile makes food alkaline and emulsifies fats.
• Small intestine is the site of complete digestion; villi absorb nutrients.

Common Mistakes:
• Saying bile contains fat-digesting enzymes (it only emulsifies fats physically; LIPASE digests fats!).
• Saying photosynthesis events must all occur at the exact same instant (desert plants split night/day!).

CBSE Exam Preparation:
• 3–5 mark CBSE staple: Describe 3 events of photosynthesis or explain roles of HCl, pepsin, mucus, bile, and villi.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 5
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Respiration', 'Eating food only stores energy—respiration breaks glucose down inside cells to charge ATP energy coins. With oxygen (aerobic), yield is huge; without enough oxygen (anaerobic), cells produce ethanol or lactic acid.', '1. Three Glucose Pathways (First step in Cytoplasm: 6C Glucose -> 3C Pyruvate):
   - Aerobic (Mitochondria, +O2): Pyruvate -> 6CO2 + 6H2O + high energy (~38 ATP).
   - Anaerobic in Yeast (Cytoplasm, no O2): Pyruvate -> Ethanol (2C) + CO2 + 2 ATP (fermentation).
   - Lack of O2 in Muscle Cells: Pyruvate -> Lactic acid (3C) + 2 ATP (causes muscle cramps!).
2. Human Respiratory System: Nostrils (mucus/hair filter) -> Pharynx -> Larynx -> Trachea (cartilage rings prevent collapse!) -> Bronchi -> Bronchioles -> Alveoli (thin, moist, huge surface area wrapped in capillaries; respiratory pigment haemoglobin carries O2, while CO2 travels mostly dissolved in blood plasma!).', '[{"title": "Aquatic vs Terrestrial Breathing Rates & Alveoli Adaptation", "problem": "Why do aquatic organisms breathe much faster than terrestrial animals, and how are human alveoli optimized for gas exchange?", "steps": ["Dissolved O2 in water is very low compared to O2 in air, forcing fish to pump water over gills rapidly.", "Alveoli form millions of balloon-like sacs creating ~80 m^2 thin 1-cell-thick moist surface packed with blood capillaries."], "solution": "Low dissolved O2 drives fast aquatic breathing; alveoli maximize thin moist capillary area.", "concept_tag": "respiration_aquatic_alveoli"}]'::jsonb, '[{"kind": "equation", "label": "Three Pyruvate Fate Equations", "expression": "Glucose(6C) -> Pyruvate(3C) -> CO2+H2O (O2) | Ethanol+CO2 (yeast) | Lactic acid (muscle)", "notes": "ATP = Adenosine Triphosphate (energy currency: 30.5 kJ/mol per terminal bond)."}, {"kind": "definition", "label": "Cartilage Rings & Residual Volume", "expression": "Tracheal C-shaped cartilage rings stop air-passage collapse | Residual volume keeps O2/CO2 exchange continuous", "notes": "Haemoglobin has very high affinity for O2."}]'::jsonb, 'Important Points:
• Breathing (physical ventilation) != Cellular respiration (biochemical glucose oxidation to ATP).
• Rings of cartilage keep trachea open even when air is scarce; residual lung volume ensures lungs never empty completely.

Quick Revision Notes:
• Step 1 (all organisms, cytoplasm): Glucose (6C) -> Pyruvate (3C).
• Aerobic (mitochondria): CO2 + H2O + high ATP.
• Yeast anaerobic fermentation: Ethanol + CO2 + low ATP.
• Muscle O2 shortage: Lactic acid -> cramps.
• Alveoli maximize thin capillary surface; haemoglobin transports O2.

Common Mistakes:
• Saying CO2 is carried primarily by haemoglobin (CO2 is more water-soluble and travels mostly dissolved in plasma!).
• Saying pyruvate breaks down inside mitochondria during yeast fermentation (it happens in cytoplasm!).

CBSE Exam Preparation:
• 3–5 mark NCERT diagram/flowchart: Draw the 3-pathway glucose breakdown chart cleanly.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 5
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Transport', 'Every cell needs constant fuel and oxygen: humans pump blood through a 4-chambered double-circuit heart, while plants silently lift water via xylem evaporation pull and push sugar through phloem using energy.', '1. Human Heart & Double Circulation: Right Atrium receives deoxygenated blood from body (Vena Cava) -> Right Ventricle -> Lungs (Pulmonary Artery); Oxygenated blood returns via Pulmonary Vein -> Left Atrium -> Left Ventricle (thickest muscular wall!) -> Aorta -> Body. Two passages per cycle (double circulation) keep O2-rich and O2-poor blood separate for high metabolic energy in birds/mammals (amphibians/reptiles have 3 chambers; fish have 2 chambers = single circulation).
2. Blood Vessels & Platelets: Arteries (thick elastic walls, high pressure, no valves); Veins (thin walls, valves stop backflow); Capillaries (1-cell wall for exchange); Platelets plug leaks via clotting; Lymph drains excess plasma fluid & absorbs digested fat.
3. Plant Transport: Xylem (tracheids/vessels, dead, unidirectional upward via root pressure + transpiration pull); Phloem (sieve tubes + companion cells, living, bidirectional translocation driven by ATP osmotic pressure).', '[{"title": "Artery vs Vein & Left Ventricle Thickness", "problem": "Why do ventricles have thicker walls than atria, and how do xylem and phloem transport differ?", "steps": ["Ventricles pump blood under high pressure to distant lungs/body (Left ventricle thickest to supply whole body), whereas atria only push blood next door into ventricles.", "Xylem lifts water/minerals upward passively via transpiration pull; Phloem translocates sucrose/amino acids both up and down using ATP."], "solution": "High-pressure pumping needs thick ventricular walls; Xylem=passive upward water, Phloem=ATP bidirectional food.", "concept_tag": "transport_heart_plant"}]'::jsonb, '[{"kind": "definition", "label": "Double Circulation Circuits", "expression": "Pulmonary: Right Ventricle -> Lungs -> Left Atrium | Systemic: Left Ventricle -> Body -> Right Atrium", "notes": "Separates oxygenated and deoxygenated blood completely."}, {"kind": "rule", "label": "Xylem vs Phloem", "expression": "Xylem: dead vessels, water/minerals, upward (transpiration) | Phloem: living sieve tubes, food, bidirectional (ATP)", "notes": "Transpiration cools plants and pulls water to treetops during daytime."}]'::jsonb, 'Important Points:
• Note the exception: Pulmonary ARTERY carries deoxygenated blood; Pulmonary VEIN carries oxygenated blood!
• Valves exist between atria/ventricles AND inside veins to prevent backward blood flow.

Quick Revision Notes:
• 4-chambered heart enables double circulation in mammals and birds.
• Left ventricle has the thickest muscular wall.
• Arteries: thick elastic, no valves; Veins: thin walls with valves.
• Platelets clot blood; lymph carries tissue fluid & fats.
• Xylem moves water upward (transpiration); phloem moves food bidirectionally (ATP).

Common Mistakes:
• Saying all arteries carry oxygenated blood (Pulmonary artery carries deoxygenated blood!).
• Saying phloem moves water or uses no ATP.

CBSE Exam Preparation:
• 5-mark CBSE guaranteed area: Trace blood flow through the 4 heart chambers + explain significance of double circulation.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 5
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Excretion', 'Metabolic reactions create toxic nitrogenous wastes like urea that would poison cells if left in blood. Kidneys use a million microscopic nephron filters to dump wastes while rescuing vital glucose, amino acids, and water.', '1. Human Excretory System: Pair of kidneys -> Ureters -> Urinary bladder -> Urethra.
2. Nephron Structure & Urine Formation:
   - Ultrafiltration: Glomerulus capillaries filter blood into cup-shaped Bowman''s capsule (initial filtrate contains glucose, amino acids, salts, water, and urea).
   - Selective Reabsorption: As filtrate travels down tubular coiled loop, useful glucose, amino acids, salts, and needed water are reabsorbed back into surrounding capillaries.
   - Urine Collection: Excess water + urea drain into collecting duct -> ureter -> bladder.
3. Haemodialysis: Artificial kidney cleans uremic blood through semi-permeable tubes in dialysing fluid (same osmotic pressure, zero nitrogen waste) WITHOUT reabsorption.
4. Plant Excretion: O2 (photosynthesis), CO2 (respiration), excess water (transpiration), dead leaves, vacuoles, gums/resins in old xylem, and soil secretion.', '[{"title": "Selective Reabsorption & Dialysis Contrast", "problem": "What determines how much water is reabsorbed in nephrons, and what key step is missing in artificial haemodialysis?", "steps": ["Water reabsorption depends on (i) how much excess water is in the body and (ii) how much dissolved waste needs excretion.", "Healthy nephrons filter ~180 L/day and reabsorb ~99% (excreting 1–2 L); artificial dialysers filter waste by diffusion WITHOUT selective reabsorption."], "solution": "Reabsorption adjusts to body water & waste load; dialysis lacks selective reabsorption.", "concept_tag": "nephron_dialysis"}]'::jsonb, '[{"kind": "definition", "label": "Nephron Filtration & Reabsorption", "expression": "Glomerulus + Bowman''s Capsule (Filtration) -> Tubule (Selective Reabsorption) -> Collecting Duct", "notes": "Reabsorbed: Glucose, Amino acids, Salts, Water; Excreted: Urea, excess water."}, {"kind": "rule", "label": "Excretion Pathway", "expression": "Renal Artery -> Kidneys (Nephrons) -> Ureters -> Urinary Bladder -> Urethra", "notes": "Urinary bladder is muscular and under nervous control."}]'::jsonb, 'Important Points:
• Do NOT confuse Egestion (removing undigested faeces from gut) with Excretion (removing cellular metabolic wastes like urea/CO2)!
• Glucose appears in urine only if blood sugar exceeds reabsorption capacity (e.g. diabetes).

Quick Revision Notes:
• Nephron = structural and functional filtration unit of kidney.
• Initial filtrate contains glucose, amino acids, salts, water, and urea.
• Useful glucose, amino acids, salts, and water are selectively reabsorbed in tubule.
• Water reabsorption depends on body hydration + dissolved waste amount.
• Plants excrete via transpiration, shedding leaves, and storing resins/gums.

Common Mistakes:
• Saying kidneys filter out undigested food (kidneys filter dissolved blood wastes like urea!).
• Saying haemodialysis performs reabsorption (it relies purely on diffusion across semi-permeable membranes!).

CBSE Exam Preparation:
• 3–5 mark NCERT staple: Draw labelled nephron and list 4 substances reabsorbed from initial filtrate.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 5
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 6: Control & Coordination
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 6, 'Control & Coordination', 'Unit II — World of Living (25 marks). Understand neuron signaling, spinal reflex arcs, human brain regions, plant movements, and endocrine hormones.', '["Unit II — World of Living (25 marks)", "Describe synapse transmission and the fast spinal reflex arc.", "Identify forebrain, midbrain, and hindbrain functions.", "Explain plant phytohormones/tropisms and human endocrine glands with feedback control."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Nervous system', 'Neurons act as the body''s rapid electrical-chemical wiring network. Signals zip as electrical impulses along a neuron and jump across tiny synapse gaps using chemical messengers to reach muscles or the brain.', '1. Neuron Pathway: Information picked up by Dendrite tips -> creates electrical impulse -> travels along Cell Body and Axon -> Nerve endings release chemical neurotransmitters across microscopic Synapse gap -> triggers new electrical impulse in next neuron/muscle (ensuring ONE-WAY signal travel!).
2. Central & Peripheral Nervous System (CNS = Brain + Spinal Cord; PNS = Cranial + Spinal nerves).
3. Three Brain Parts:
   - Forebrain (Cerebrum): Main thinking part; sensory processing, memory, intelligence, voluntary control, hunger center.
   - Midbrain: Visual/auditory reflexes.
   - Hindbrain: Cerebellum (precision of voluntary movements, body posture & balance—walking straight, cycling), Medulla oblongata (involuntary actions: blood pressure, salivation, vomiting), Pons (breathing regulation).', '[{"title": "Synapse Direction & Brain Region Mapping", "problem": "How is signal direction ensured at a synapse, and which brain regions control (i) riding a bicycle, (ii) vomiting, (iii) solving a math puzzle?", "steps": ["Neurotransmitters are stored ONLY in axon nerve endings and receptors sit ONLY on the next dendrite, forcing one-way transmission.", "(i) Balance/bicycle -> Cerebellum (hindbrain); (ii) Vomiting/BP -> Medulla (hindbrain); (iii) Math reasoning -> Forebrain (cerebrum)."], "solution": "One-way chemical synapse; (i) Cerebellum, (ii) Medulla, (iii) Forebrain.", "concept_tag": "synapse_brain_map"}]'::jsonb, '[{"kind": "definition", "label": "Signal Flow Across Synapse", "expression": "Dendrite -> Cell Body -> Axon -> Axon Terminal --(Chemical Neurotransmitter)--> Next Dendrite", "notes": "Electrical inside neuron; chemical across synapse gap."}, {"kind": "rule", "label": "Brain Protection & Division", "expression": "Cranium (bony skull) + CSF (shock fluid) | Cerebrum (thinking), Cerebellum (balance), Medulla (involuntary)", "notes": "Vertebral column protects spinal cord."}]'::jsonb, 'Important Points:
• Cerebrum (Forebrain) = thinking/learning; Cerebellum (Hindbrain) = posture & balance (don''t swap their spellings!).
• Alcohol impairs the cerebellum first, causing staggering and loss of coordination.

Quick Revision Notes:
• Dendrite receives signal; axon carries electrical impulse away.
• Synapse converts electrical signal -> chemical -> electrical in ONE direction.
• Forebrain = thinking, memory, sensory interpretation.
• Cerebellum = posture, equilibrium, precision of voluntary actions.
• Medulla = involuntary BP, salivation, vomiting, heartbeat.

Common Mistakes:
• Confusing Cerebrum (thinking) with Cerebellum (balance/posture).
• Saying synapse signals are electrical across the gap (they cross as chemicals!).

CBSE Exam Preparation:
• 3-mark regular: Draw labelled neuron, explain synapse directionality, or match actions to forebrain/cerebellum/medulla.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 6
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Reflex actions', 'If you accidentally touch a hot pan, waiting for the thinking brain to deliberate would burn your hand. Reflex arcs short-circuit straight through the spinal cord so your muscles react instantaneously.', '1. Definition: A rapid, automatic, involuntary protective response to a sudden stimulus without conscious thought.
2. Reflex Arc Pathway: Stimulus (heat) -> Receptor (skin thermoreceptor) -> Sensory Neuron -> Relay/Association Neuron (Spinal Cord) -> Motor Neuron -> Effector (arm muscle pulls hand away).
3. Brain Notification: Although the motor command fires immediately at the spinal cord to save time, the impulse is simultaneously relayed up to the brain so you feel the sensation afterward.', '[{"title": "Tracing a Knee-Jerk / Hot-Object Reflex Arc", "problem": "Trace the sequence of neurons involved when you pull your foot away after stepping on a sharp thorn.", "steps": ["Skin pain receptors detect thorn -> Sensory neuron sends impulse to spinal cord.", "Spinal relay neuron immediately passes signal to Motor neuron.", "Motor neuron contracts leg flexor muscle (effector) to lift foot instantaneously; signal also reaches brain afterward."], "solution": "Receptor -> Sensory -> Spinal Cord -> Motor -> Muscle Effector", "concept_tag": "reflex_arc_trace"}]'::jsonb, '[{"kind": "definition", "label": "Reflex Arc Sequence", "expression": "Stimulus -> Receptor -> Sensory Neuron -> Spinal Cord -> Motor Neuron -> Effector", "notes": "Bypassing conscious cerebrum deliberation saves critical milliseconds."}, {"kind": "rule", "label": "Reflex vs Walking", "expression": "Reflex = sudden, involuntary, spinal-cord mediated | Walking = voluntary, learned, cerebellum-coordinated", "notes": "Both are quick, but walking can be started/stopped at will."}]'::jsonb, 'Important Points:
• Reflex arcs still evolved in organisms with little or no complex thinking brain networks because speed of survival comes first!
• Notice ''Effector'' is a muscle or gland, NOT a neuron.

Quick Revision Notes:
• Reflex action = sudden, automatic, involuntary protective reaction.
• Reflex arc = neural pathway connecting receptor to effector via spinal cord.
• Sensory carries IN to CNS; Motor carries OUT to muscle.
• Thinking brain still receives awareness after reflex triggers.
• Example reflexes: withdrawing from heat, blinking, pupil narrowing in bright light.

Common Mistakes:
• Swapping Sensory and Motor neuron positions in the reflex arc.
• Listing ''Brain'' as the primary processing hub instead of ''Spinal cord'' for immediate withdrawal.

CBSE Exam Preparation:
• 3-mark NCERT classic: Distinguish reflex action vs walking; draw & label reflex arc flowchart.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 6
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Hormones', 'Hormones are slow, long-lasting chemical messengers poured directly into the bloodstream (or diffusing in plants) that reach every target cell simultaneously—governing plant bending, growth, sugar balance, and fight-or-flight bursts.', '1. Plant Coordination (No nerves!):
   - Nastic Movement (growth-independent, fast): Touch-me-not (Mimosa pudica) leaves fold by changing water turgor.
   - Tropic Movements (growth-dependent, directional): Phototropism (stem bends toward light—auxin concentrates on SHADY side making shady cells elongate faster!), Geotropism (roots positive, shoots negative), Hydrotropism, Chemotropism (pollen tube toward ovule).
   - Phytohormones: Auxin (cell elongation), Gibberellins (stem growth), Cytokinins (cell division, fruits/seeds), Abscisic acid ABA (growth inhibitor, wilting).
2. Human Endocrine Glands & Feedback:
   - Adrenal (Adrenaline): fight/flight—speeds heart, diverts blood from gut/skin to skeletal muscles, speeds breathing.
   - Thyroid (Thyroxine): needs IODINE; regulates carb/protein/fat metabolism (deficiency -> goitre!).
   - Pituitary (Growth Hormone): deficiency -> dwarfism; excess -> gigantism.
   - Pancreas (Insulin): lowers blood glucose (deficiency -> diabetes); regulated by negative feedback loop!', '[{"title": "Auxin Phototropism & Adrenaline Emergency Response", "problem": "(i) How does auxin bend a plant stem toward sunlight? (ii) How does adrenaline prepare a squirrel facing danger?", "steps": ["(i) Light from one side makes auxin diffuse to the shaded side, stimulating shaded cells to elongate faster so the shoot curves toward light.", "(ii) Adrenaline increases heartbeat, boosts O2 to muscles, slows digestive/skin blood flow via arteriole constriction, and raises breathing rate."], "solution": "Auxin elongates shaded stem side; Adrenaline diverts O2 & blood to skeletal muscles.", "concept_tag": "auxin_adrenaline"}]'::jsonb, '[{"kind": "definition", "label": "Plant Hormones (Phytohormones)", "expression": "Promoters: Auxin, Gibberellins, Cytokinins | Inhibitor: Abscisic Acid (ABA)", "notes": "Auxin accumulates on the SHADED side of shoots."}, {"kind": "rule", "label": "Key Endocrine Glands & Disorders", "expression": "Thyroid/Thyroxine (Iodine -> Goitre) | Pancreas/Insulin (Sugar -> Diabetes) | Pituitary/GH (Dwarfism/Gigantism)", "notes": "Pancreatic insulin secretion is controlled by blood sugar feedback mechanism."}]'::jsonb, 'Important Points:
• Shoot shows POSITIVE phototropism and NEGATIVE geotropism; Root shows POSITIVE geotropism and NEGATIVE phototropism.
• Feedback mechanism automatically switches insulin up when blood glucose rises after a meal and drops it as glucose normalizes.

Quick Revision Notes:
• Nastic = non-directional, fast turgor change (Mimosa); Tropic = directional growth.
• Auxin promotes cell elongation on shaded stem side -> bends toward light.
• Abscisic acid inhibits growth and causes leaf wilting.
• Iodine is essential for thyroxine; deficiency causes swollen neck (goitre).
• Insulin regulates blood sugar via negative feedback; deficiency causes diabetes.

Common Mistakes:
• Saying auxin moves to the LIT side of the stem (it moves to the SHADED side!).
• Confusing chemical/hormonal signaling speed with electrical nerve speed.

CBSE Exam Preparation:
• 3–5 mark CBSE favorite: Phototropism mechanism with auxin; Feedback control of insulin; Goitre & Diabetes hormone table.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 6
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 7: Reproduction
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 7, 'Reproduction', 'Unit II — World of Living (25 marks). Compare asexual reproduction modes, flowering plant and human sexual reproduction, and reproductive health.', '["Unit II — World of Living (25 marks)", "Describe fission, fragmentation, regeneration, budding, vegetative propagation, and spore formation.", "Explain pollination, fertilization, seed/fruit formation, and human reproductive systems.", "Understand menstrual cycle, STDs, and contraception methods."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Asexual reproduction', 'In asexual reproduction, a single parent copies its DNA and creates genetically identical clones quickly—using splitting, budding, vegetative stems, or resilient spores without needing a mate.', '1. Importance of DNA Copying & Variation: DNA replication creates cellular blueprints; tiny biochemical inaccuracies introduce variation, helping populations survive sudden environmental shifts.
2. Six Asexual Modes:
   - Fission: Binary (Amoeba any plane; Leishmania fixed longitudinal plane); Multiple (Plasmodium malarial parasite).
   - Fragmentation: Simple multicellular Spirogyra breaks into pieces that grow into new filaments.
   - Regeneration: Specialized stem cells regrow lost parts (Planaria, Hydra—requires an organism to be cut, NOT a normal life cycle).
   - Budding: Outgrowth bud detaches (Hydra multicellular; Yeast unicellular).
   - Vegetative Propagation: Roots (sweet potato), stems (potato, sugarcane, rose), leaves (Bryophyllum notch buds)—bears flowers/fruits earlier and propagates seedless bananas/oranges!
   - Spore Formation: Bread mould Rhizopus hyphae form blob-like sporangia containing thick-walled spores that survive drought until reaching moist bread.', '[{"title": "Vegetative Propagation & Leishmania vs Amoeba Fission", "problem": "Why are banana and rose grown vegetatively, and how does binary fission differ between Amoeba and Leishmania?", "steps": ["Banana lost the ability to produce viable seeds; vegetative propagation grows genetically identical clones and flowers/fruits much faster.", "Amoeba divides in any plane, while whip-flagged Leishmania (causes kala-azar) divides in a definite longitudinal orientation."], "solution": "Vegetative propagation preserves traits & seedless crops; Leishmania splits in fixed plane.", "concept_tag": "asexual_modes"}]'::jsonb, '[{"kind": "definition", "label": "Six Asexual Reproduction Modes", "expression": "Fission | Fragmentation | Regeneration | Budding | Vegetative Propagation | Spore Formation", "notes": "Tissue culture grows whole disease-free plants from apical callus cells."}, {"kind": "rule", "label": "Variation Role", "expression": "DNA copying variations give raw survival advantage to species during environmental change", "notes": "Essential for species survival over evolutionary time, even if risky to one individual."}]'::jsonb, 'Important Points:
• Fragmentation works ONLY in simple uniform-cell organisms (like Spirogyra)—complex differentiated animals cannot break into pieces and regrow.
• Rhizopus bread mould hyphae are non-reproductive threads; sporangia hold reproductive spores.

Quick Revision Notes:
• Binary fission = 2 daughters (Amoeba, Leishmania); Multiple fission = many (Plasmodium).
• Budding occurs in Hydra and Yeast.
• Vegetative propagation preserves exact parent traits and propagates seedless plants faster.
• Bryophyllum produces buds along leaf notches.
• Rhizopus sporangia protect spores with thick walls until moist contact.

Common Mistakes:
• Claiming complex organisms like frogs or humans reproduce by fragmentation.
• Calling Rhizopus a seed-producing plant (it is a spore-forming fungus!).

CBSE Exam Preparation:
• 3-mark regular: Draw binary fission in Amoeba / budding in Hydra / Bryophyllum leaf buds; list 3 advantages of vegetative propagation.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 7
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Sexual reproduction', 'Sexual reproduction combines specialized haploid (n) male and female gametes from two parents so offspring inherit fresh DNA combinations while keeping the species'' diploid (2n) chromosome count constant.', '1. Meiosis & Chromosome Conservation: Gametes carry half chromosome number (n = 23 in humans); fertilization restores diploid 2n = 46.
2. Flowering Plants (Angiosperms): Bisexual flowers (Hibiscus/Mustard) vs Unisexual (Papaya/Watermelon). Stamen (anther + filament) makes pollen; Carpel/Pistil (stigma, style, ovary containing ovules with egg) receives pollen. Self vs Cross pollination (wind, water, insects). Pollen tube grows down style -> fertilizes egg inside ovule -> Zygote -> Embryo; Ovule develops tough coat -> Seed (plumule=future shoot, radicle=future root, cotyledons=stored food); Ovary ripens -> Fruit.
3. Human Reproduction:
   - Male: Testes inside scrotum (2–3°C cooler than body temp for sperm formation + testosterone), Vas deferens, Prostate/Seminal vesicles (fluid nourishes & eases transport), Urethra.
   - Female: Ovaries (eggs + estrogen/progesterone), Oviduct/Fallopian tube (ACTUAL site of fertilization!), Uterus (implantation & nourishment via disc-shaped Placenta transferring O2/glucose in & wastes out), Cervix, Vagina.
   - Menstruation: If egg is NOT fertilized, thickened spongy uterine lining sheds with blood over 2–8 days monthly.', '[{"title": "Flower Post-Fertilization & Human Placenta Functions", "problem": "(i) What happens to flower ovule, ovary, and petals after fertilization? (ii) State two functions of human placenta.", "steps": ["(i) Ovule -> Seed; Ovary -> Fruit; Petals, sepals, stamens generally shrivel and fall off.", "(ii) Placenta villi transfer O2 and glucose from mother''s blood to embryo AND remove CO2/nitrogenous wastes from embryo to mother''s blood."], "solution": "Ovule->Seed, Ovary->Fruit; Placenta exchanges nutrients, O2, and embryonic wastes.", "concept_tag": "flower_placenta"}]'::jsonb, '[{"kind": "definition", "label": "Plant Post-Fertilization Changes", "expression": "Egg+Pollen -> Zygote -> Embryo | Ovule -> Seed | Ovary -> Fruit", "notes": "Seed germination parts: Plumule -> Shoot, Radicle -> Root."}, {"kind": "rule", "label": "Human Reproductive Sites", "expression": "Sperm formed in Testes (scrotum cooler) | Fertilization in Oviduct | Implantation in Uterus", "notes": "Menstrual cycle repeats ~every 28 days when fertilization fails."}]'::jsonb, 'Important Points:
• Fertilization in humans happens in the OVIDUCT (Fallopian tube), NOT in the uterus!
• Prostate & seminal vesicle fluids make sperm transport fluid and provide energy.

Quick Revision Notes:
• Gametes are haploid (n) so zygote restores diploid (2n) chromosome count.
• Cross-pollination transfers pollen to another plant''s flower.
• Ovule -> Seed; Ovary -> Fruit; Plumule -> Shoot; Radicle -> Root.
• Testes sit in scrotum for cooler temperature; secrete sperm + testosterone.
• Fertilization occurs in oviduct; embryo grows in uterus via placenta.

Common Mistakes:
• Writing that human fertilization takes place in the uterus/ovary (it occurs in the oviduct!).
• Swapping Plumule (shoot) and Radicle (root).

CBSE Exam Preparation:
• 5-mark CBSE guaranteed area: Labelled longitudinal section of flower, germinating seed, or male/female human reproductive organs.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 7
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Reproductive health', 'Informed reproductive health prevents sexually transmitted infections (STDs), guards mothers against frequent risky pregnancies, and protects society against illegal gender imbalance.', '1. Sexually Transmitted Diseases (STDs):
   - Bacterial: Gonorrhoea, Syphilis.
   - Viral: Warts, HIV-AIDS (only barrier methods prevent fluid transmission!).
2. Four Contraception Categories:
   - Mechanical Barriers: Condoms / vaginal diaphragms—physically block sperm AND protect against STDs.
   - Hormonal Pills: Oral pills alter hormonal balance stopping egg release (ovulation), can have side effects.
   - Intrauterine Devices (IUCDs): Loop or Copper-T placed inside uterus to prevent implantation of fertilized egg (does NOT stop STDs; can irritate uterus).
   - Surgical Methods (Permanent): Blocking vas deferens in males (Vasectomy) or fallopian tubes in females (Tubectomy).
3. Social Ethics: Prenatal sex determination is strictly banned by law in India to curb female foeticide and maintain a healthy child sex ratio.', '[{"title": "Selecting Appropriate Contraceptives & STD Protection", "problem": "Compare Copper-T, oral pills, condoms, and vasectomy with respect to reversibility and STD prevention.", "steps": ["Condoms: reversible mechanical barrier + ONLY method blocking STD transmission.", "Oral pills: reversible hormonal ovulation blocker; no STD protection.", "Copper-T: reversible IUCD blocking uterine implantation; no STD protection.", "Vasectomy/Tubectomy: permanent surgical block of gametes; no STD protection."], "solution": "Only condoms prevent STDs; pills stop ovulation; Copper-T stops implantation; surgery is permanent.", "concept_tag": "contraception_compare"}]'::jsonb, '[{"kind": "definition", "label": "STD Pathogens", "expression": "Bacterial: Gonorrhoea, Syphilis | Viral: Warts, HIV-AIDS", "notes": "Barrier method (condom) reduces STD transmission risk."}, {"kind": "rule", "label": "Contraception Mechanisms", "expression": "Barrier (block sperm) | Pills (stop ovulation) | Copper-T (stop implantation) | Surgery (permanent block)", "notes": "Vasectomy cuts/ties vas deferens; Tubectomy blocks oviducts."}]'::jsonb, 'Important Points:
• Copper-T prevents IMPLANTATION inside the uterus—it does not stop ovulation or kill STDs.
• Surgery is generally irreversible/permanent.

Quick Revision Notes:
• Bacterial STDs: Gonorrhoea & Syphilis; Viral STDs: Warts & HIV-AIDS.
• Condoms prevent both unwanted pregnancy AND STD spread.
• Oral contraceptive pills alter hormone balance to block ovulation.
• Copper-T (IUCD) sits in uterus to stop implantation.
• Prenatal sex testing is illegal to prevent female foeticide.

Common Mistakes:
• Claiming Copper-T or oral pills protect against HIV/STDs (only condoms do!).
• Mixing up vasectomy (male vas deferens) and tubectomy (female fallopian tube).

CBSE Exam Preparation:
• 3-mark CBSE standard: Categorize 4 contraceptive methods by mode of action and state why prenatal sex testing is banned.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 7
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 8: Heredity & Evolution
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 8, 'Heredity & Evolution', 'Unit II — World of Living (25 marks). Study accumulation of variations, Mendel''s laws of inheritance through monohybrid and dihybrid crosses, and human sex determination.', '["Unit II — World of Living (25 marks)", "Explain how traits pass from parents to offspring via genes/DNA.", "Apply Mendel''s laws of dominance, segregation, and independent assortment.", "Explain chromosomal XX/XY sex determination in humans."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Mendel''s laws', 'Gregor Mendel crossed thousands of garden pea plants (Pisum sativum) to discover that traits don''t blend smoothly like paint—they pass intact as paired discrete units (genes/alleles) where dominant traits mask recessive ones in F1 and reappear predictably in F2.', '1. Gene Expression Basics: A section of DNA coding for a specific enzyme/protein is a gene. Efficient enzyme -> tall plant (dominant T); altered less-efficient enzyme -> short plant (recessive t).
2. Monohybrid Cross (1 trait, e.g. Tall TT x Short tt):
   - F1 Generation: All Tt (100% Tall; Law of Dominance).
   - F2 Self-Pollination (Tt x Tt): Phenotypic Ratio = 3 Tall : 1 Short; Genotypic Ratio = 1 TT : 2 Tt : 1 tt (Law of Segregation—alleles separate cleanly into gametes).
3. Dihybrid Cross (2 traits, Round Yellow RRYY x Wrinkled Green rryy):
   - F1 Generation: All RrYy (Round Yellow).
   - F2 Generation: 9 Round Yellow : 3 Round Green : 3 Wrinkled Yellow : 1 Wrinkled Green (Law of Independent Assortment—new combinations arise independently!).', '[{"title": "Monohybrid & Dihybrid Ratio Calculations", "problem": "If 800 F2 pea plants are produced from a Tt x Tt cross, how many are expected to be (i) tall and (ii) pure homozygous short (tt)?", "steps": ["Monohybrid F2 ratio = 3 Tall : 1 Short (or 1 TT : 2 Tt : 1 tt).", "(i) Tall = (3/4) x 800 = 600 plants.", "(ii) Pure short tt = (1/4) x 800 = 200 plants."], "solution": "600 Tall plants, 200 pure short (tt) plants", "concept_tag": "mendel_ratios"}]'::jsonb, '[{"kind": "rule", "label": "Mendel''s Cross Ratios", "expression": "Monohybrid F2: 3:1 (pheno), 1:2:1 (geno) | Dihybrid F2: 9:3:3:1 (pheno)", "notes": "Note: Only 1 copy of dominant allele T gives tall; BOTH copies tt needed for short."}, {"kind": "definition", "label": "Dominant vs Recessive & Inherited vs Acquired", "expression": "Inherited traits sit in germ-cell DNA | Acquired traits (cut tail/muscles) affect non-reproductive somatic cells only", "notes": "Law of Independent Assortment explains new F2 combos like Round Green."}]'::jsonb, 'Important Points:
• A single trait F1 tall plant (Tt) is NOT genetically identical to parent TT—selfing F1 brings back 25% short plants!
• Only variations in reproductive germ-cell DNA pass to offspring; muscle training or scars do NOT.

Quick Revision Notes:
• Pea (Pisum sativum) chosen for distinct contrasting traits and fast generation time.
• Monohybrid F1 = 100% dominant; F2 phenotype = 3:1, genotype = 1:2:1.
• Dihybrid F2 phenotypic ratio = 9:3:3:1 (Independent Assortment).
• DNA genes code for proteins/enzymes that determine physical traits.
• Acquired somatic traits are NOT inherited across generations.

Common Mistakes:
• Reporting Dihybrid ratio 9:3:3:1 for a Monohybrid cross.
• Confusing phenotype (visible appearance 3:1) with genotype (genetic makeup 1:2:1).

CBSE Exam Preparation:
• 3–5 mark CBSE staple: Draw Punnett square for F1/F2 monohybrid or dihybrid cross and state which trait is dominant.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 8
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Sex determination', 'In humans, sex is decided strictly by chromosomes—not temperature or chance—at the moment sperm meets egg. Because every egg carries X while half of sperms carry X and half carry Y, the father''s gamete determines whether the child is XX (girl) or XY (boy).', '1. Human Chromosomes (23 pairs = 46 total): 22 pairs are identical autosomes; the 23rd pair is sex chromosomes.
   - Female: Perfect matched pair XX (all eggs carry one X).
   - Male: Mismatched pair XY (50% sperm carry X, 50% carry Y).
2. Cross Outcome: X (egg) + X (sperm) -> XX (girl, 50%); X (egg) + Y (sperm) -> XY (boy, 50%).
3. Other Organisms Contrast: Some reptiles use environmental incubation temperature (turtles/lizards); snails can even change sex during life (not genetically fixed).', '[{"title": "Chromosomal Cross Explaining 50% Sex Probability", "problem": "Draw/show the chromosomal inheritance cross proving human children have an equal 50% probability of being a boy or girl, and name whose gamete decides sex.", "steps": ["Mother (XX) produces 100% X ova. Father (XY) produces 50% X sperm and 50% Y sperm.", "Combinations: XX (Girl) and XY (Boy) in 1:1 ratio (50% each).", "Father''s gamete (X vs Y) alone determines the child''s biological sex."], "solution": "50% XX (girl) : 50% XY (boy); determined by father''s sperm chromosome.", "concept_tag": "human_sex_det"}]'::jsonb, '[{"kind": "rule", "label": "Human Sex Chromosome Cross", "expression": "Mother (44 + XX) x Father (44 + XY)  ->  50% (44 + XX Female) + 50% (44 + XY Male)", "notes": "22 pairs autosomes (44) + 1 pair sex chromosomes (2) = 46 total."}, {"kind": "rule", "label": "Non-Genetic Sex Contrast", "expression": "Humans: Chromosomal (XX/XY) | Turtles/Crocodiles: Egg Incubation Temperature | Snails: Environmental shift", "notes": "Demonstrates multiple evolutionary strategies in nature."}]'::jsonb, 'Important Points:
• Blaming mothers for giving birth to girls is scientifically completely baseless—mothers contribute ONLY an X chromosome; fathers supply X or Y!
• Each pregnancy is an independent 50:50 probability regardless of previous children''s genders.

Quick Revision Notes:
• Humans have 23 pairs (46) chromosomes: 22 autosome pairs + 1 sex pair.
• Females = XX (homogametic); Males = XY (heterogametic).
• Every egg carries X; sperm carry X (50%) or Y (50%).
• Father''s sperm determines sex (XX=female, XY=male) with 50% chance each.
• Some reptiles determine sex via temperature rather than chromosomes.

Common Mistakes:
• Saying mothers determine sex or that Y chromosome comes from the egg.
• Thinking 3 prior daughters change the 4th pregnancy''s probability from 50%.

CBSE Exam Preparation:
• 2–3 mark guaranteed pattern: Flowchart of human sex determination + scientific rebuttal on blaming mothers.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 8
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 9: Light
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 9, 'Light', 'Unit III — Natural Phenomenon (12 marks). Study reflection, refraction, ray diagrams for spherical mirrors and lenses, formulas, magnification, and lens power.', '["Unit III — Natural Phenomenon (12 marks)", "Apply laws of reflection and Snell''s law of refraction with New Cartesian sign convention.", "Draw image positions for concave/convex mirrors and lenses.", "Solve numericals using mirror formula, lens formula, magnification, and lens power P = 1/f."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Reflection', 'Reflection is the bouncing back of light into the same medium after striking a polished mirror surface. The angle at which light arrives (from the perpendicular normal) always equals the angle at which it leaves.', '1. Laws of Reflection (valid for ALL mirrors—plane & spherical!):
   - Law 1: Angle of incidence (i) equals angle of reflection (r).
   - Law 2: Incident ray, reflected ray, and normal at the point of incidence all lie in the same plane.
2. Plane Mirror Image Properties:
   - Virtual and erect (cannot be captured on a screen).
   - Same size as object (magnification m = +1).
   - Image distance behind mirror = object distance in front.
   - Laterally inverted (left appears right).', '[{"title": "Normal vs Surface Grazing Angle Calculation", "problem": "A light ray strikes a plane mirror making an angle of 30° with the mirror surface. Find angle of incidence, angle of reflection, and angle between incident and reflected rays.", "steps": ["Given: angle with mirror surface = 30°.", "Normal is at 90° to mirror surface => angle i = 90° - 30° = 60°.", "By law of reflection, angle r = angle i = 60°; total deviation between rays = i + r = 120°."], "solution": "angle i = 60°, angle r = 60°, angle between rays = 120°", "concept_tag": "reflection_normal_angle"}]'::jsonb, '[{"kind": "rule", "label": "Laws of Reflection", "expression": "angle i = angle r  (measured strictly from the NORMAL)", "notes": "Normal incidence (i = 0°) gives r = 0° (ray retraces its exact path)."}, {"kind": "definition", "label": "Plane Mirror Characteristics", "expression": "Virtual, erect, same size (m = +1), equal distance, laterally inverted", "notes": "Radius of curvature of a plane mirror is infinite (f = infinity)."}]'::jsonb, 'Important Points:
• Angles i and r are ALWAYS measured from the NORMAL (perpendicular to surface), NEVER from the mirror surface itself!
• Laws of reflection hold on curved concave and convex mirrors too.

Quick Revision Notes:
• angle i = angle r for every reflecting surface.
• Incident ray, reflected ray, and normal share the same plane.
• Plane mirror image: virtual, erect, same size, laterally inverted.
• Plane mirror magnification m = +1 (always).
• Ray hitting perpendicular (i = 0°) bounces straight back (r = 0°).

Common Mistakes:
• Reporting angle with mirror surface (30°) as angle of incidence instead of 90° - 30° = 60°.
• Thinking plane mirror images are real because you can see them.

CBSE Exam Preparation:
• 1–2 mark MCQ/short question: Normal-angle trap or plane mirror m = +1 interpretation.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Refraction', 'Refraction is the bending of light when it crosses obliquely from one transparent medium into another—like air into water or glass—because light travels at different speeds in different optical densities.', '1. Laws of Refraction:
   - Incident ray, refracted ray, and normal lie in same plane.
   - Snell''s Law: sin(i) / sin(r) = constant = n21 (relative refractive index of medium 2 w.r.t medium 1).
2. Speed Rule: Rarer -> Denser (slows down): bends TOWARD normal (r < i). Denser -> Rarer (speeds up): bends AWAY from normal (r > i).
3. Absolute Refractive Index: n = c / v (where c = 3 x 10^8 m/s vacuum speed, v = speed in medium; dimensionless ratio!).
4. Rectangular Glass Slab: Emergent ray exits parallel to incident ray (angle e = angle i), shifted sideways by lateral displacement.', '[{"title": "Calculating Light Speed from Refractive Index", "problem": "Refractive index of glass is 1.50 and water is 1.33. Given speed of light in vacuum c = 3 x 10^8 m/s, find speed in glass and relative n of glass w.r.t water.", "steps": ["v_glass = c / n_glass = (3 x 10^8) / 1.50 = 2.0 x 10^8 m/s.", "n_(glass, water) = n_glass / n_water = 1.50 / 1.33 ≈ 1.13."], "solution": "v_glass = 2.0 x 10^8 m/s; n_(glass w.r.t water) ≈ 1.13", "concept_tag": "snell_refractive_index"}]'::jsonb, '[{"kind": "formula", "label": "Snell''s Law & Refractive Index", "expression": "sin i / sin r = n21 = n2 / n1 = v1 / v2  |  n = c / v", "notes": "c = 3 x 10^8 m/s; refractive index n has NO units."}, {"kind": "rule", "label": "Direction of Bending", "expression": "Rarer -> Denser: Toward normal | Denser -> Rarer: Away from normal | Normal (i=0°): Undeviated", "notes": "Optical density != mass density (kerosene is lighter than water yet optically denser: n=1.44 > 1.33!)."}]'::jsonb, 'Important Points:
• Optical density is measured by refractive index n, NOT mass density (turpentine/kerosene float on water yet bend light more!).
• Refractive index has NO units because it is a ratio of two speeds (m/s ÷ m/s).

Quick Revision Notes:
• Refraction occurs due to change in light speed across media.
• Snell''s law: sin i / sin r = n21 = v1 / v2.
• Absolute n = c / v (>= 1; diamond highest at 2.42).
• Rarer->Denser bends toward normal; Denser->Rarer bends away.
• Glass slab makes emergent ray parallel to incident ray (lateral shift).

Common Mistakes:
• Adding units like m/s to refractive index n (n is dimensionless!).
• Assuming higher mass density always means higher refractive index.

CBSE Exam Preparation:
• 2–3 mark regular: Compute light speed in glass/diamond from c = 3 x 10^8 m/s or trace glass-slab refraction.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Spherical mirrors and lenses', 'Curved mirrors reflect light using shiny inner/outer bowls, while glass lenses refract light through two curved faces—converging parallel sunbeams to a sharp focus F or spreading them outward.', '1. Spherical Mirrors (f = R / 2 for small aperture):
   - Concave (Converging): Forms real inverted images everywhere EXCEPT when object is between P and F (virtual, erect, magnified—used by dentists, shaving mirrors, torches/car headlights at F).
   - Convex (Diverging): ALWAYS forms virtual, erect, diminished image behind mirror with huge wide field of view (car rear-view wing mirrors!).
2. Spherical Lenses:
   - Convex (Converging, +f): Forms real inverted images EXCEPT object between O and F1 (magnifying glass -> virtual, erect, magnified).
   - Concave (Diverging, -f): ALWAYS forms virtual, erect, diminished image on same side.
3. Power of Lens: P = 1 / f(in metres) [Unit: Dioptre D]; in combinations, P_net = P1 + P2.', '[{"title": "Concave Mirror Dental Usage & Lens Power Calculation", "problem": "(i) Where should an object sit before a concave mirror of f = 15 cm to get an erect image? (ii) Find focal length and nature of a lens of power -2.5 D.", "steps": ["(i) Concave mirror makes erect image ONLY when object is strictly between P and F (0 < distance < 15 cm).", "(ii) f = 1 / P = 1 / (-2.5) = -0.40 m = -40 cm (negative -> Concave/diverging lens)."], "solution": "(i) < 15 cm from pole | (ii) Concave lens of f = -40 cm", "concept_tag": "mirror_lens_power"}]'::jsonb, '[{"kind": "formula", "label": "Radius-Focus & Lens Power", "expression": "R = 2f  |  P = 1 / f(in metres)  [Unit: Dioptre D = m^-1]", "notes": "Convex lens: P > 0 (+); Concave lens: P < 0 (-)."}, {"kind": "rule", "label": "Always-Virtual Diverging Pair", "expression": "Convex Mirror & Concave Lens ALWAYS form Virtual, Erect, Diminished images", "notes": "Magnification 0 < m < +1 always for both."}]'::jsonb, 'Important Points:
• Convert focal length from cm to METRES (or use P = 100 / f_cm) before computing Dioptres!
• Notice the symmetry: Concave MIRROR behaves like Convex LENS (converging), while Convex MIRROR behaves like Concave LENS (diverging).

Quick Revision Notes:
• R = 2f for spherical mirrors.
• Concave mirror & Convex lens converge rays (make real images + 1 virtual magnified case).
• Convex mirror & Concave lens diverge rays (ALWAYS virtual, erect, diminished).
• Convex mirror gives wide rear-view field.
• Lens power P = 1/f(m) in Dioptres (D); P_total = P1 + P2.

Common Mistakes:
• Plugging f in cm into P = 1/f (e.g. writing 1/20 = 0.05 D instead of 100/20 = 5 D!).
• Confusing concave mirror (converging) with concave lens (diverging).

CBSE Exam Preparation:
• 3-mark ray diagrams: Concave mirror object between P & F, or convex lens object at 2F1 / between F1 & 2F1.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Mirror formula', 'The mirror formula 1/f = 1/v + 1/u connects focal length, image distance, and object distance cleanly—provided you follow the New Cartesian sign convention consistently with + and - signs.', '1. New Cartesian Sign Convention (Origin at Pole P):
   - Light comes from left -> object distance u is ALWAYS negative (u < 0).
   - Concave mirror: f < 0; Convex mirror: f > 0.
   - Real image (in front, left): v < 0; Virtual image (behind, right): v > 0.
2. Formula: 1/f = 1/v + 1/u (note the PLUS sign!).
3. Solving Strategy: Write given u, f with explicit signs BEFORE substituting; keep unknown v/u as symbol without forcing a sign until solved.', '[{"title": "Concave Mirror Image Position & Convex Rear-View Mirror", "problem": "(a) Needle at 15 cm in front of concave mirror of f = 10 cm: find v. (b) Convex mirror has R = 3.0 m, bus at 5.0 m: find image position v.", "steps": ["(a) u = -15 cm, f = -10 cm. 1/v = 1/f - 1/u = -1/10 - (-1/15) = -1/30 => v = -30 cm (real, inverted, in front).", "(b) Convex: f = +1.5 m, u = -5.0 m. 1/v = 1/1.5 + 1/5 = 2/3 + 1/5 = 13/15 => v = +15/13 ≈ +1.15 m (virtual, behind mirror)."], "solution": "(a) v = -30 cm (real) | (b) v = +1.15 m (virtual)", "concept_tag": "mirror_formula_nums"}]'::jsonb, '[{"kind": "formula", "label": "Mirror Formula", "expression": "1/f = 1/v + 1/u", "notes": "u < 0 always; Concave f < 0; Convex f > 0; Real v < 0; Virtual v > 0."}, {"kind": "rule", "label": "Pole Origin Sign Rule", "expression": "Left of pole (-), Right of pole (+); Above axis (+), Below axis (-)", "notes": "Measured parallel to principal axis from pole P."}]'::jsonb, 'Important Points:
• Only substitute signs for KNOWN quantities—never guess a sign for the unknown variable being solved!
• Convex mirror ALWAYS yields positive v strictly less than f (0 < v < f).

Quick Revision Notes:
• Mirror formula has PLUS: 1/f = 1/v + 1/u.
• u is ALWAYS negative.
• Concave mirror f is negative; Convex mirror f is positive.
• Real mirror images form in front (v < 0); virtual form behind (v > 0).
• Check sanity against ray diagram positions!

Common Mistakes:
• Using positive f for concave mirror or negative f for convex mirror.
• Writing mirror formula with minus sign (1/v - 1/u is LENS formula!).

CBSE Exam Preparation:
• 3–5 mark CBSE numerical staple: Concave mirror flame/candle at 25–30 cm (find screen distance v) and convex bus rear-view mirror.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 5, 'Lens formula', 'The thin lens formula 1/f = 1/v - 1/u looks almost identical to the mirror formula except for a critical MINUS sign—because lenses transmit light through to the far side instead of bouncing it back.', '1. Sign Convention (Origin at Optical Centre O):
   - Object on left -> u < 0 always.
   - Convex (converging) lens: f > 0; Concave (diverging) lens: f < 0.
   - Real image (on right/far side): v > 0; Virtual image (on left/same side): v < 0.
2. Formula: 1/f = 1/v - 1/u.
3. Common Rearrangements: 1/v = 1/f + 1/u; 1/u = 1/v - 1/f.', '[{"title": "Concave Lens & Convex Lens Image Numericals", "problem": "(a) Concave lens of f = 15 cm forms image at 10 cm from lens: find object distance u. (b) Convex lens of f = 10 cm has object at 15 cm: find v.", "steps": ["(a) Concave ALWAYS gives virtual image on same side -> f = -15 cm, v = -10 cm. 1/u = 1/v - 1/f = -1/10 - (-1/15) = -1/30 => u = -30 cm.", "(b) Convex: f = +10 cm, u = -15 cm. 1/v = 1/10 + (-1/15) = 1/30 => v = +30 cm (real, on other side)."], "solution": "(a) u = -30 cm | (b) v = +30 cm", "concept_tag": "lens_formula_nums"}]'::jsonb, '[{"kind": "formula", "label": "Thin Lens Formula", "expression": "1/f = 1/v - 1/u", "notes": "Convex f > 0, Concave f < 0, u < 0; Real v > 0, Virtual v < 0."}, {"kind": "rule", "label": "Mirror vs Lens Sign Contrast", "expression": "Mirror: 1/v + 1/u = 1/f | Lens: 1/v - 1/u = 1/f", "notes": "In concave lens questions, remember v MUST be substituted negative!"}]'::jsonb, 'Important Points:
• A concave lens ONLY ever forms a virtual image on the same side as the object—so v MUST be negative when given as a distance!
• Notice real image has v < 0 for mirrors, vs v > 0 for lenses.

Quick Revision Notes:
• Lens formula uses MINUS: 1/f = 1/v - 1/u.
• Convex lens f is positive (+); Concave lens f is negative (-).
• u is always negative.
• Real lens image forms on opposite side (v > 0); virtual on same side (v < 0).
• Calculate u = -30 cm cleanly for concave lens problems.

Common Mistakes:
• Using +1/u instead of -1/u in lens formula.
• Forgetting negative sign on v = -10 cm for concave lens virtual image.

CBSE Exam Preparation:
• 3–5 mark CBSE numerical standard: Concave lens finding u (f=15, v=10 -> u=-30 cm) + ray diagram.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 6, 'Magnification', 'Magnification m tells two things at once: its numerical size |m| compares image height to object height, while its + or - sign tells instantly whether the image is erect (virtual) or inverted (real).', '1. Definition: m = h'' / h (image height h'' divided by object height h; unitless).
2. Distance Form (Watch the sign flip!):
   - Mirror Magnification: m = h'' / h = -v / u.
   - Lens Magnification: m = h'' / h = +v / u.
3. Interpreting m:
   - Sign: m < 0 => Real & Inverted (h'' < 0); m > 0 => Virtual & Erect (h'' > 0).
   - Size: |m| > 1 magnified; |m| = 1 same size; |m| < 1 diminished.', '[{"title": "Mirror & Lens Magnification Numericals", "problem": "(a) A concave mirror produces a 3x magnified REAL image of object at 10 cm. Find v and f. (b) Find m for convex lens with u = -15 cm, v = +30 cm.", "steps": ["(a) ''Real'' => m = -3 (not +3!). Mirror m = -v/u => -3 = -v/(-10) => v = -30 cm. Mirror 1/f = -1/30 - 1/10 = -4/30 => f = -7.5 cm.", "(b) Lens m = +v/u = +30 / (-15) = -2 (real, inverted, 2x size)."], "solution": "(a) v = -30 cm, f = -7.5 cm | (b) m = -2", "concept_tag": "magnification_real_virtual"}]'::jsonb, '[{"kind": "formula", "label": "Mirror vs Lens Magnification", "expression": "Mirror: m = h''/h = -v/u  |  Lens: m = h''/h = +v/u", "notes": "m has NO units. Always translate ''real magnified 3x'' as m = -3!"}, {"kind": "rule", "label": "Diagnostic Table from m", "expression": "m = -1 (real, same size) | m = +1 (plane mirror) | 0 < m < +1 (convex mirror / concave lens)", "notes": "Negative m = Real & Inverted; Positive m = Virtual & Erect."}]'::jsonb, 'Important Points:
• Phrase ''3 times magnified REAL image'' means m = -3, whereas ''3 times magnified VIRTUAL image'' means m = +3!
• Two different object positions in concave mirror / convex lens produce |m| = 3: one real (m = -3), one virtual (m = +3).

Quick Revision Notes:
• m = h''/h (no units).
• Mirror uses m = -v/u; Lens uses m = +v/u.
• Negative m -> real & inverted; Positive m -> virtual & erect.
• |m| > 1 enlarged, = 1 same size, < 1 diminished.
• m = +1 identifies plane mirror; +0.5 identifies convex mirror / concave lens.

Common Mistakes:
• Substituting m = +3 for a real image instead of m = -3.
• Using -v/u for a lens or +v/u for a mirror.

CBSE Exam Preparation:
• 3-mark classic: Concave mirror produces 3x magnified real image—find image position and focal length.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 9
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 10: Human Eye & Vision
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 10, 'Human Eye & Vision', 'Unit III — Natural Phenomenon (12 marks). Understand eye accommodation, defects of vision (myopia, hypermetropia, presbyopia), and corrective lenses.', '["Unit III — Natural Phenomenon (12 marks)", "Describe crystalline lens accommodation (near point 25 cm, far point infinity).", "Diagnose myopia, hypermetropia, and presbyopia and prescribe concave, convex, or bifocal lenses."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Defects of vision', 'A healthy eye adjusts its flexible lens thickness using ciliary muscles to focus from 25 cm out to infinity. When the eyeball grows too long/short or the lens stiffens with age, images miss the retina and blur.', '1. Power of Accommodation: Ciliary muscles contract (lens thick, shorter f) for near objects, relax (lens thin, longer f) for distant objects. Normal range: Near point (least distance of distinct vision) = 25 cm; Far point = infinity.
2. Myopia (Near-sightedness): Can see near clearly, distant objects blurry. Image of distant object forms IN FRONT OF retina. Causes: (i) excessive curvature of eye lens, (ii) elongation of eyeball. Far point < infinity.
3. Hypermetropia (Far-sightedness): Can see distant clearly, nearby blurry. Image of nearby object forms BEHIND retina. Causes: (i) focal length of eye lens too long, (ii) eyeball too small. Near point > 25 cm.
4. Presbyopia: Aging weakens ciliary muscles and reduces lens flexibility, raising near point (and sometimes co-occurring with myopia).', '[{"title": "Diagnosing Student Classroom Vision Defect", "problem": "A student sitting in the back row cannot read the blackboard clearly, though she reads her textbook easily. Name the defect, image position, and two causes.", "steps": ["Can see near cleanly, cannot see far -> Myopia (near-sightedness).", "Image of blackboard forms in front of retina.", "Two causes: (1) excessive curvature of eye lens, (2) elongation of eyeball."], "solution": "Myopia; image forms in front of retina due to high lens curvature or elongated eyeball.", "concept_tag": "myopia_diagnosis"}]'::jsonb, '[{"kind": "definition", "label": "Normal Eye Limits", "expression": "Near Point = 25 cm  |  Far Point = Infinity", "notes": "Power of accommodation = ability of eye lens to adjust focal length."}, {"kind": "rule", "label": "Defect Image Positions", "expression": "Myopia: image IN FRONT of retina | Hypermetropia: image BEHIND retina", "notes": "Cataract = milky/cloudy eye lens protein layer (treated surgically, not by spectacles)."}]'::jsonb, 'Important Points:
• Iris controls pupil size (amount of light entering eye); Retina holds light-sensitive rods & cones sending signals via optic nerve.
• Presbyopia is caused by aging ciliary muscles & rigid lens, NOT eyeball elongation.

Quick Revision Notes:
• Normal eye focuses from 25 cm (near point) to infinity (far point).
• Ciliary muscles contract for near vision (lens thickens, f decreases).
• Myopia: distant objects blurry, image BEFORE retina.
• Hypermetropia: near objects blurry, image BEHIND retina.
• Presbyopia: age-related loss of accommodation.

Common Mistakes:
• Saying myopia means cannot see near objects (myopia = near-sighted = sees NEAR clearly, blurs FAR!).
• Thinking eye ciliary muscles contract when looking at infinity (they RELAX at infinity!).

CBSE Exam Preparation:
• 3-mark regular: Draw myopia/hypermetropia ray diagrams showing image before/behind retina.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 10
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Correction of vision defects', 'Corrective spectacle lenses pre-bend incoming light just enough so the eye''s own lens places the sharp image right back onto the retina—diverging concave lenses fix myopia while converging convex lenses fix hypermetropia.', '1. Myopia Correction (Concave / Diverging Lens):
   - Moves parallel rays from infinity (u = -infinity) to appear coming from person''s far point (v = -D).
   - Using lens formula: 1/f = 1/(-D) - 1/(-infinity) => f = -D (negative focal length & negative Power!).
2. Hypermetropia Correction (Convex / Converging Lens):
   - Maps normal reading distance (u = -25 cm) to person''s shifted near point (v = -N).
   - Lens formula: 1/f = 1/(-N) - 1/(-25) => positive f & positive Power!
3. Presbyopia Correction: Bifocal lenses—upper concave portion for distant vision, lower convex portion for near reading.', '[{"title": "Prescribing Power for Myopia & Hypermetropia", "problem": "(a) Far point of a myopic person is 80 cm. Find lens power needed. (b) Near point of a hypermetropic eye is 1 m. Find power needed to read at 25 cm.", "steps": ["(a) Myopia: u = -infinity, v = -80 cm => f = -80 cm = -0.80 m. P = 1 / (-0.80) = -1.25 D (Concave).", "(b) Hypermetropia: u = -25 cm = -0.25 m, v = -1 m. 1/f = 1/(-1) - 1/(-0.25) = -1 + 4 = +3 m^-1 => P = +3.0 D (Convex)."], "solution": "(a) Concave lens, P = -1.25 D | (b) Convex lens, P = +3.0 D", "concept_tag": "corrective_lenses_num"}]'::jsonb, '[{"kind": "formula", "label": "Myopia & Hypermetropia Lens Calculations", "expression": "Myopia: f = -FarPoint (u=-inf, v=-D) | Hypermetropia: u=-25 cm, v=-NearPoint", "notes": "Convert f to metres before computing P = 1 / f in Dioptres (D)!"}, {"kind": "rule", "label": "Bifocal Layout", "expression": "Top = Concave (Distance) | Bottom = Convex (Near Reading)", "notes": "Used when presbyopia occurs alongside myopia/hypermetropia."}]'::jsonb, 'Important Points:
• Check sign: Myopia prescription ALWAYS has negative D; Hypermetropia prescription ALWAYS has positive D!
• In hypermetropia numericals, ALWAYS take u = -25 cm (normal least distance of distinct vision) and v = -(patient''s near point).

Quick Revision Notes:
• Myopia -> Concave lens (negative f and negative P).
• Hypermetropia -> Convex lens (positive f and positive P).
• Presbyopia -> Bifocal lens (concave top, convex bottom).
• In myopia: f = -D (far point distance).
• In hypermetropia: u = -25 cm, v = -N (near point distance).

Common Mistakes:
• Swapping concave/convex corrections (Remember: Myopia uses Concave, Hypermetropia uses Convex).
• Substituting +25 cm or +80 cm instead of negative u and v into lens formula.

CBSE Exam Preparation:
• 3–5 mark NCERT numerical: Calculate lens power for far point 80 cm (-1.25 D) or near point 1 m (+3.0 D) with ray diagrams.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 10
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 11: Electricity
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 11, 'Electricity', 'Unit IV — Effects of Current (13 marks). Study charge, current, potential difference, Ohm''s law, resistance, series/parallel circuits, and Joule heating/electric power.', '["Unit IV — Effects of Current (13 marks)", "Apply I = Q/t, V = W/Q, Ohm''s law V = IR, and R = rho*L/A.", "Compute equivalent resistance in series and parallel circuits.", "Use Joule heating H = I^2Rt and power formulas P = VI = I^2R = V^2/R."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Ohm''s law', 'Ohm''s law reveals a clean linear partnership in metallic wires: double the voltage push V across a resistor at constant temperature, and the electric current I doubles proportionally (V = IR).', '1. Charge & Current: Quantization Q = n*e (e = 1.6 x 10^-19 C; 1 C = 6.25 x 10^18 electrons). Current I = Q / t (SI unit Ampere A = C/s; measured by low-R Ammeter in SERIES). Conventional current flows + to - (opposite electrons).
2. Potential Difference: V = W / Q (SI unit Volt V = J/C; measured by high-R Voltmeter in PARALLEL).
3. Ohm''s Law: At constant temperature, potential difference V across metallic wire ends is directly proportional to current I: V = I * R (R in Ohms Ω = V/A; Rheostat varies resistance to regulate current).', '[{"title": "Charge, Work & Ohm''s Law Numerical", "problem": "A potential difference of 12 V drives 0.5 A current through a lamp for 5 minutes. Find total charge, electrons passed, lamp resistance, and work done.", "steps": ["Time t = 5 x 60 = 300 s.", "Charge Q = I x t = 0.5 x 300 = 150 C.", "Electrons n = Q / e = 150 / (1.6 x 10^-19) = 9.375 x 10^20 electrons.", "Resistance R = V / I = 12 / 0.5 = 24 Ohm; Work W = V x Q = 12 x 150 = 1800 J."], "solution": "Q = 150 C, n = 9.375x10^20, R = 24 Ohm, W = 1800 J", "concept_tag": "ohms_law_charge_work"}]'::jsonb, '[{"kind": "formula", "label": "Current, Voltage & Ohm''s Law", "expression": "I = Q / t [A]  |  V = W / Q [V]  |  V = I * R [Ohm]", "notes": "Ohm''s law requires constant physical conditions (temperature)!"}, {"kind": "rule", "label": "Meter Connections", "expression": "Ammeter: Series (very low R) | Voltmeter: Parallel (very high R)", "notes": "Slope of V (y-axis) vs I (x-axis) graph gives R; slope of I vs V gives 1/R!"}]'::jsonb, 'Important Points:
• Check graph axes carefully! If V is on y-axis and I on x-axis, steeper slope = HIGHER resistance; if I is on y-axis, steeper slope = LOWER resistance.
• 1 C holds ~6 x 10^18 electrons (6.25 x 10^18).

Quick Revision Notes:
• 1 A = 1 C/s; 1 V = 1 J/C; 1 Ohm = 1 V/A.
• Q = n*e where e = 1.6 x 10^-19 C.
• Ohm''s Law: V = I*R at constant temperature.
• Ammeter goes in series; Voltmeter goes in parallel.
• Conventional current moves opposite to electron flow.

Common Mistakes:
• Connecting ammeter in parallel (causes short-circuit) or voltmeter in series.
• Forgetting to convert minutes into seconds in Q = I*t.

CBSE Exam Preparation:
• 3-mark regular: Interpret V-I vs I-V graph slope or state Ohm''s law + draw verification circuit diagram.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 11
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Resistance', 'Resistance is a wire''s opposition to moving charges—think of a narrow, long pipe slowing water down. Material resistivity rho stays fixed for a substance, while geometry (length L and area A) scales resistance R = rho*L/A.', '1. Four Factors Affecting R: (i) Length (R ∝ L), (ii) Cross-sectional Area (R ∝ 1/A), (iii) Nature of material (resistivity rho), (iv) Temperature.
2. Formula: R = rho * (L / A), where rho is electrical resistivity [SI unit: Ohm-metre, Ω·m].
3. Material Comparison:
   - Conductors (Ag, Cu, Al): very low rho (~10^-8 Ω·m) -> connecting wires.
   - Alloys (Nichrome, Manganin, Constantan): higher rho than constituent metals AND don''t burn/oxidize at high heat -> heating elements.
   - Insulators (Glass, rubber): huge rho (10^10–10^17 Ω·m).
4. Wire Stretching Trap: Stretching wire to n times length keeps volume (L*A) constant, dividing area by n -> new R'' = n^2 * R!', '[{"title": "Wire Resistivity & Stretching Numerical", "problem": "(a) Copper wire of length 2 m and cross-section 1.7x10^-6 m^2 has rho = 1.7x10^-8 Ohm-m: find R. (b) A 6 Ohm wire is stretched to double its length: find new R.", "steps": ["(a) R = rho * L / A = (1.7x10^-8 * 2) / (1.7x10^-6) = 0.02 Ohm.", "(b) Stretched to L'' = 2L => constant volume makes A'' = A/2 => R'' = rho(2L)/(A/2) = 4R = 4 x 6 = 24 Ohm."], "solution": "(a) 0.02 Ohm | (b) 24 Ohm", "concept_tag": "resistivity_stretch"}]'::jsonb, '[{"kind": "formula", "label": "Resistance & Resistivity", "expression": "R = rho * (L / A)  [R in Ohm; rho in Ohm-m; A = pi*r^2]", "notes": "Resistivity rho depends ONLY on material & temperature, NEVER on length/thickness!"}, {"kind": "formula", "label": "Stretched Wire Rule", "expression": "Stretched to n*L (constant volume) => R_new = n^2 * R_old", "notes": "If folded in half instead, L'' = L/2 and A'' = 2A => R_new = R_old / 4."}]'::jsonb, 'Important Points:
• Cutting a wire in half changes its RESISTANCE R, while its RESISTIVITY rho stays completely unchanged!
• Alloys are used in toasters/irons instead of pure metals because alloys have higher rho and do not oxidize readily at red heat.

Quick Revision Notes:
• R = rho * L / A; longer/thinner wire -> higher R.
• SI unit of resistivity rho is Ohm-metre (Ω·m).
• Resistivity rho depends ONLY on material and temperature.
• Stretching wire to n*L gives R'' = n^2 * R; doubling diameter makes R -> R/4.
• Alloys (nichrome) used in heaters due to high rho & oxidation resistance.

Common Mistakes:
• Saying doubling length doubles resistivity rho (rho never depends on length!).
• Writing R'' = 2R when a wire is stretched to double length (forgetting A also halves -> 4R!).

CBSE Exam Preparation:
• 3-mark CBSE trap: ''If a wire of 4 Ohm is stretched/doubled on itself, find new R and whether rho changes''.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 11
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Series circuits', 'In a series circuit, components are chained along a single loop so the exact same current must pass through every resistor while the battery''s total voltage divides across them.', '1. Rules for Resistors R1, R2, R3 in Series:
   - Current I is IDENTICAL through every resistor.
   - Total potential difference splits: V = V1 + V2 + V3.
   - Equivalent Resistance: R_s = R1 + R2 + R3 (always GREATER than the largest single resistor!).
   - Voltage split is proportional to R: V_i = I * R_i.
2. Domestic Disadvantages: Single switch controls everything; if one bulb fuses the whole loop goes dark; appliances with different current needs (e.g. bulb vs geyser) cannot share one current.', '[{"title": "Series Bulb + Conductor Total Resistance & Drops", "problem": "An electric lamp of 20 Ohm and a conductor of 4 Ohm are connected in series to a 6 V battery. Find total R, circuit current, and voltage across each.", "steps": ["R_s = 20 + 4 = 24 Ohm.", "I = V / R_s = 6 / 24 = 0.25 A.", "V_lamp = 0.25 x 20 = 5 V; V_conductor = 0.25 x 4 = 1 V (Check: 5 + 1 = 6 V)."], "solution": "R_s = 24 Ohm, I = 0.25 A, V_lamp = 5 V, V_cond = 1 V", "concept_tag": "series_lamp_circuit"}]'::jsonb, '[{"kind": "formula", "label": "Series Equivalent Resistance", "expression": "R_s = R1 + R2 + ... + R_n  (I same, V = V1 + V2 + ...)", "notes": "R_s > max(R_i)."}, {"kind": "rule", "label": "Why Homes Avoid Series Wiring", "expression": "Single failure breaks loop | Same I everywhere | V splits below rated 220 V", "notes": "Series is used mainly in decorative fairy lights or protective fuses."}]'::jsonb, 'Important Points:
• Larger resistor gets larger voltage drop in series (since I is equal, V = I*R).
• Check your individual voltage drops V1 + V2 + ... = V_battery!

Quick Revision Notes:
• Same current I passes through all series components.
• V_total = V1 + V2 + V3 (bigger R drops bigger V).
• R_s = R1 + R2 + R3 (increases total resistance).
• Break anywhere stops entire series circuit.
• Unsuitable for household appliances.

Common Mistakes:
• Assuming voltage stays the same across series resistors (current stays same, voltage divides!).
• Connecting household bulb and heater in series.

CBSE Exam Preparation:
• 2–3 mark NCERT classic: 20 Ohm lamp + 4 Ohm conductor across 6 V battery.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 11
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 4, 'Parallel circuits', 'In a parallel circuit, every device connects directly across the main supply rails—receiving full operating voltage, drawing only the current it needs, and working independently via its own switch.', '1. Rules for Resistors R1, R2, R3 in Parallel:
   - Potential difference V is IDENTICAL across every branch.
   - Main current splits: I = I1 + I2 + I3 (smaller resistance branch draws larger current!).
   - Equivalent Resistance: 1/R_p = 1/R1 + 1/R2 + 1/R3 (R_p is always SMALLER than the smallest individual resistor!).
2. Two-Resistor Shortcut: R_p = (R1 * R2) / (R1 + R2); n equal resistors R in parallel -> R_p = R / n.
3. Domestic Advantage: Every appliance gets full 220 V, has independent ON/OFF control, draws its own rated current, and lowers net resistance.', '[{"title": "Parallel Combination vs Combining 2, 3, 6 Ohm", "problem": "How can three resistors 2 Ohm, 3 Ohm, and 6 Ohm be connected to yield total resistance (a) 4 Ohm and (b) 1 Ohm?", "steps": ["(a) Put 3 Ohm and 6 Ohm in parallel: R_p = (3*6)/(3+6) = 2 Ohm; put that in series with 2 Ohm -> 2 + 2 = 4 Ohm.", "(b) Connect all three in parallel: 1/R = 1/2 + 1/3 + 1/6 = 6/6 = 1 => R = 1 Ohm."], "solution": "(a) 2 Ohm in series with (3 || 6) -> 4 Ohm | (b) All three in parallel -> 1 Ohm", "concept_tag": "parallel_236_ohm"}]'::jsonb, '[{"kind": "formula", "label": "Parallel Equivalent Resistance", "expression": "1/R_p = 1/R1 + 1/R2 + ...  |  Two resistors: R_p = (R1*R2)/(R1 + R2)", "notes": "CRITICAL: Remember to take RECIPROCAL of 1/R_p at the end!"}, {"kind": "rule", "label": "Equal Resistors Count", "expression": "n equal resistors R in parallel => R_p = R / n | in series => R_s = n * R", "notes": "Ratio R_s / R_p = n^2."}]'::jsonb, 'Important Points:
• The #1 parallel mistake is writing 1/R_p = 5/6 and reporting 5/6 Ohm instead of flipping to R_p = 6/5 = 1.2 Ohm!
• Check sanity: R_p MUST be smaller than the smallest resistor in the parallel group.

Quick Revision Notes:
• Voltage V is identical across parallel branches; current I splits.
• 1/R_p = 1/R1 + 1/R2 + 1/R3 (flip fraction at end!).
• R_p is always smaller than the smallest branch resistor.
• n equal resistors in parallel give R / n.
• Household circuits use parallel wiring for independent switches and full 220 V.

Common Mistakes:
• Forgetting to invert 1/R_p to get R_p.
• Applying series rule R1 + R2 when resistors share both endpoints.

CBSE Exam Preparation:
• 3–5 mark CBSE staple: Mixed series+parallel circuit diagram finding net R, total I, and current per branch.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 11
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 5, 'Heating effects of electric current', 'Whenever current pushes through resistance, electrical energy converts into heat H = I^2*R*t—powering electric irons and toaster coils, lighting thin tungsten filaments, and melting protective fuse wires during dangerous surges.', '1. Joule''s Law of Heating: H = I^2 * R * t = V * I * t = (V^2 / R) * t [Unit: Joule J]. Heat is proportional to I^2, R, and time t.
2. Applications:
   - Heating elements (iron, geyser, toaster): high-resistance Nichrome coils glow hot without oxidizing.
   - Incandescent bulb: thin high-melting-point Tungsten filament (3380°C) sealed with chemically inert Nitrogen/Argon gas to prolong filament life.
   - Electric Fuse: Short piece of low-melting-point alloy (Pb-Sn / Cu-Sn) connected in SERIES in the live wire; melts and breaks circuit if current exceeds rated limit (e.g. 1A, 2A, 5A, 15A).
3. Electric Power & Energy: P = W/t = V*I = I^2*R = V^2/R [Watt W]. Commercial Energy (1 unit) = 1 kWh = 1000 W x 3600 s = 3.6 x 10^6 Joules.', '[{"title": "Fuse Selection & Household Electricity Bill", "problem": "(a) A 2 kW electric oven runs on 220 V in a circuit rated 5 A. Will it blow the fuse? (b) A 400 W fridge runs 8 h/day for 30 days at Rs 3/kWh: find cost.", "steps": ["(a) Operating current I = P / V = 2000 / 220 = 9.09 A > 5 A rating -> YES, fuse melts and breaks circuit!", "(b) Energy = 0.4 kW x 8 h x 30 = 96 kWh (units). Cost = 96 x 3 = Rs 288."], "solution": "(a) Draws 9.09 A > 5 A, so fuse melts | (b) 96 kWh, Cost = Rs 288", "concept_tag": "fuse_and_kwh_bill"}]'::jsonb, '[{"kind": "formula", "label": "Joule Heating & Electric Power", "expression": "H = I^2 * R * t [J]  |  P = V * I = I^2 * R = V^2 / R [W]", "notes": "1 kWh (1 commercial unit) = 3.6 x 10^6 J."}, {"kind": "formula", "label": "Bulb / Appliance Resistance Rating", "expression": "R = V_rated^2 / P_rated", "notes": "Resistance of a rated 220 V, 100 W bulb stays fixed at R = 484 Ohm even on 110 V!"}]'::jsonb, 'Important Points:
• A 220 V, 100 W bulb operated on 110 V does NOT use 50 W—its R stays 484 Ohm so P = V^2/R = 110^2/484 = 25 W (1/4 power)! 
• In series circuits, higher R gets more heat (I^2R); in parallel circuits, lower R gets more heat (V^2/R).

Quick Revision Notes:
• Joule''s Law: H = I^2*R*t.
• Tungsten (m.p. 3380°C) in N2/Ar gas used for bulb filaments.
• Electric fuse (low m.p., series on live wire) protects against short-circuit/overload.
• Power P = VI = I^2R = V^2/R (SI unit Watt).
• 1 kWh = 3.6 x 10^6 J.

Common Mistakes:
• Assuming rated power halves (50 W) instead of quartering (25 W) when voltage halves.
• Placing fuse in parallel instead of series in live wire.

CBSE Exam Preparation:
• 3–5 mark regular: 400 W fridge 30-day bill calculation, oven 5 A fuse check, or parallel vs series heater coils.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 11
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 12: Magnetic Effects of Current
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 12, 'Magnetic Effects of Current', 'Unit IV — Effects of Current (13 marks). Explore magnetic field lines around currents, solenoids and electromagnets, Fleming''s Left-Hand Rule, and electric motor / domestic safety.', '["Unit IV — Effects of Current (13 marks)", "Sketch magnetic field lines for bar magnets, straight wires, circular loops, and solenoids.", "Compare electromagnets vs permanent magnets.", "Apply Fleming''s Left-Hand Rule and explain the electric motor."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Magnetic fields', 'Oersted proved that an electric current turns the space around a wire into a magnetic field capable of deflecting a compass needle. We visualize this invisible region using closed loops called magnetic field lines.', '1. Field Line Properties:
   - Emerge from North pole and merge at South pole OUTSIDE a magnet; continue S -> N INSIDE magnet (closed continuous curves).
   - Relative crowding (closeness) indicates stronger magnetic field.
   - Two field lines NEVER intersect (intersection would imply two compass directions at one point).
2. Straight Current Wire (Maxwell''s Right-Hand Thumb Rule): Imagine holding conductor in right hand with thumb pointing along current -> curled fingers show concentric circular field lines. Field B increases with current I and decreases as distance r increases.
3. Circular Current Loop: Field concentrates inside loop center as nearly straight lines; strength scales with current I and number of turns n.', '[{"title": "Right-Hand Thumb Rule on Overhead Power Line", "problem": "Current in a horizontal overhead power line flows East to West. Find magnetic field direction directly below and directly above the wire.", "steps": ["Point right thumb West (direction of current). Looking from the East end toward West, field lines circle clockwise.", "Directly ABOVE the wire, fingers point South -> North (toward North).", "Directly BELOW the wire, fingers point North -> South (toward South)."], "solution": "Directly above: toward North; Directly below: toward South.", "concept_tag": "right_hand_thumb"}]'::jsonb, '[{"kind": "rule", "label": "Field Line Invariants", "expression": "Closed loops (N->S outside, S->N inside) | Never cross | Crowding = strength", "notes": "Direction at any point = tangent to field line (North pole compass pointer)."}, {"kind": "rule", "label": "Right-Hand Thumb Rule", "expression": "Right Thumb = Current I  =>  Curled Fingers = Circular Magnetic Field B", "notes": "Strength around wire ∝ Current I and ∝ 1 / distance r."}]'::jsonb, 'Important Points:
• Inside a bar magnet, field lines run from SOUTH to NORTH—only outside do they run North to South.
• Reversing current direction immediately reverses magnetic field direction.

Quick Revision Notes:
• Oersted discovered electricity creates magnetism.
• Field lines run N->S outside, S->N inside (closed curves).
• Magnetic field lines never intersect.
• Right-Hand Thumb Rule gives field circles around straight wire.
• Higher current and closer distance give stronger magnetic field.

Common Mistakes:
• Saying field lines stop at the South pole instead of returning S->N inside.
• Using left hand instead of right hand for the Thumb Rule.

CBSE Exam Preparation:
• 2–3 mark regular: List 3 properties of magnetic field lines; explain why two field lines never cross.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 12
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Electromagnets', 'Wrapping insulated copper wire into a tight coil (solenoid) acts just like a bar magnet when current flows—and sliding a soft iron core inside creates a super-strong switchable electromagnet used in cranes, bells, and MRI scanners.', '1. Solenoid Field: A coil of many circular turns of insulated copper wire wrapped closely in a cylinder shape behaves identically to a bar magnet when switched on (one end N, other end S). Inside the solenoid, field lines are parallel, straight, and UNIFORM everywhere.
2. Clock-Face Polarity Rule: Looking at coil end, if current flows anticlockwise -> North pole; if clockwise -> South pole.
3. Electromagnet Construction: Soft iron core inside a solenoid strongly magnetizes when current runs and loses magnetism almost instantly when switched off. Strength increases with (i) number of turns per unit length, (ii) current magnitude, and (iii) soft iron core.', '[{"title": "Electromagnet vs Permanent Magnet Contrast", "problem": "Give three differences between an electromagnet (soft iron) and a permanent bar magnet (steel/alnico).", "steps": ["1. Temporary magnetism (switchable ON/OFF) vs permanent magnetism.", "2. Field strength can be varied by changing current/turns vs fixed strength.", "3. Polarity N/S can be reversed by flipping battery leads vs fixed polarity."], "solution": "Electromagnet is temporary, adjustable in strength, and reversible in polarity.", "concept_tag": "electromagnet_vs_perm"}]'::jsonb, '[{"kind": "definition", "label": "Solenoid Inside Field", "expression": "Inside a long current-carrying solenoid: Field lines are parallel & UNIFORM", "notes": "Strength depends on current I, turns density n, and core material."}, {"kind": "rule", "label": "Clock-Face Pole Rule", "expression": "Anticlockwise current end = North (N) | Clockwise current end = South (S)", "notes": "Soft iron used for electromagnets; hardened steel/alnico for permanent magnets."}]'::jsonb, 'Important Points:
• Field inside a long solenoid is the SAME (uniform) at all interior points—NOT zero and NOT stronger at one end!
• Soft iron is chosen because it loses magnetism rapidly when current stops; steel would stay permanently magnetized.

Quick Revision Notes:
• Solenoid field matches a bar magnet outside and is uniform inside.
• Clock rule: Anticlockwise = N pole, Clockwise = S pole.
• Soft iron core inside solenoid forms an electromagnet.
• Strength increases with current I and number of turns.
• Electromagnet strength & polarity can be changed; permanent magnet is fixed.

Common Mistakes:
• Using steel instead of soft iron for an electromagnet crane.
• Claiming the magnetic field inside a solenoid increases near the middle or varies wildly (it''s uniform!).

CBSE Exam Preparation:
• 3-mark regular: Draw field lines of a current-carrying solenoid and compare electromagnet vs permanent magnet.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 12
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 3, 'Electric motor', 'Place a current-carrying wire inside an external magnet and it feels a mechanical push—that principle powers electric fans, mixers, and EVs. Fleming''s Left-Hand Rule predicts the push direction, while a split-ring commutator keeps the coil spinning.', '1. Force on Conductor: Current-carrying conductor in external magnetic field experiences force maximum when I ⊥ B and ZERO when I || B.
2. Fleming''s Left-Hand Rule (Father-Mother-Child): Stretch left thumb, forefinger, and middle finger mutually perpendicular -> Thumb = Motion/Force (F), Forefinger = Magnetic Field (B, N->S), Middle finger = Current (I, + to -, opposite electron beam!).
3. DC Electric Motor Principle & Parts: Rectangular armature coil ABCD between magnet poles + Split-ring Commutator (reverses coil current every half rotation so torque stays in same rotational direction!) + Carbon brushes + DC battery.
4. Domestic Safety Note: Live (red/brown, 220 V), Neutral (black/blue, 0 V), Earth (green, connected to metal body to prevent shock); AC reverses direction every 1/100 s (50 Hz in India); Fuse protects against overloading/short-circuiting.', '[{"title": "Fleming''s Left-Hand Rule with Electron Beam", "problem": "An electron enters a magnetic field at right angles from the left while the magnetic field points into the page. Find the force direction.", "steps": ["CAUTION: Conventional current flows OPPOSITE to negatively charged electrons! Electron moving right => Current points LEFT.", "Point Left Forefinger into page (B), Left Middle finger LEFT (I).", "Left Thumb points DOWNWARD (force acts downward)."], "solution": "Force acts downward (remember alpha particle = +ve, electron = -ve!).", "concept_tag": "fleming_electron_trap"}]'::jsonb, '[{"kind": "rule", "label": "Fleming''s Left-Hand Rule", "expression": "Left Hand: Thumb = Force/Motion | Forefinger = Field (N->S) | Middle = Current (+ to -)", "notes": "Force is max when I ⊥ B; zero when I is parallel/anti-parallel to B."}, {"kind": "definition", "label": "Motor Split Ring & Domestic Wire Colours", "expression": "Split-ring commutator reverses coil current every 180° | Live (Red, 220V), Neutral (Black, 0V), Earth (Green)", "notes": "India AC frequency = 50 Hz (100 reversals per second)."}]'::jsonb, 'Important Points:
• Electron / beta-particle beams carry NEGATIVE charge -> point middle finger OPPOSITE to electron motion! Alpha / proton beams carry POSITIVE charge -> same direction as motion.
• Earth wire provides low-resistance path so metal toaster/iron casing stays at 0 V if live insulation leaks.

Quick Revision Notes:
• Force is max when current is perpendicular to magnetic field; 0 when parallel.
• Fleming''s Left-Hand Rule gives Force direction (Thumb=F, Forefinger=B, Middle=I).
• Flip current direction for negatively charged electron beams.
• Split-ring commutator reverses current every half turn in a DC motor.
• Domestic circuit: Live (220V) + Neutral (0V) + Green Earth wire + Series Fuse.

Common Mistakes:
• Pointing middle finger IN the direction of moving electrons instead of opposite!
• Forgetting the split-ring commutator reverses current every half rotation.

CBSE Exam Preparation:
• 3–5 mark CBSE top trap: Electron/proton deflection using Fleming''s Left-Hand Rule; role of Earth wire & fuse.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 12
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 13: Sources of Energy
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 13, 'Sources of Energy', 'Unit V — Natural Resources (5 marks). Evaluate fuel qualities, compare renewable and non-renewable energy sources, and analyze environmental trade-offs.', '["Unit V — Natural Resources (5 marks)", "Evaluate characteristics of a good fuel and conventional vs non-conventional sources.", "Compare renewable and non-renewable energy sources and sustainability trade-offs."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Renewable sources', 'Renewable energy sources—like sunlight, wind, flowing rivers, ocean tides, geothermal steam, and biogas—naturally replenish faster than humans use them and produce far lower air pollution.', '1. Hydro & Wind Power: Hydro dams convert stored water PE -> turbine KE -> electricity (renewable, clean operation, but dams submerge ecosystems & cause methane rot + displacement). Wind turbines need steady > 15 km/h winds and large land area.
2. Biomass & Biogas Plant: Anaerobic bacteria digest cow dung/plant waste inside an oxygen-free dome producing ~75% Methane (CH4) clean smokeless gas + nutrient-rich N/P slurry manure!
3. Solar Devices: Solar cooker uses black interior (absorbs heat), concave/plane reflector mirror, and glass sheet (greenhouse trap). Solar PV cells use semiconductor Silicon + silver interconnects (no moving parts, zero maintenance, high initial cost).
4. Ocean & Geothermal: Tidal (moon gravity), Wave, OTEC (requires >= 20°C delta between warm surface & deep cold ocean water), Geothermal (hot underground rock steam).', '[{"title": "Solar Cooker Design & Biogas Advantages", "problem": "(i) Why does a solar cooker have a black box and glass lid? (ii) Give two advantages of biogas over burning dung cakes.", "steps": ["(i) Black painted surface maximizes solar heat absorption; glass sheet lets sunlight enter while trapping reflected infrared heat inside (greenhouse effect).", "(ii) Biogas (~75% methane) burns smokelessly with higher calorific value and zero ash, leaving nitrogen-phosphorus rich fertilizer slurry behind."], "solution": "Black absorbs heat + glass traps IR; Biogas gives clean ~75% CH4 + N/P slurry.", "concept_tag": "solar_biogas"}]'::jsonb, '[{"kind": "definition", "label": "Key Renewable Systems", "expression": "Solar PV (Silicon) | Biogas (~75% CH4 anaerobic) | Wind (>15 km/h) | OTEC (>=20°C temp diff) | Geothermal", "notes": "Renewable = continuously replenished in nature."}, {"kind": "rule", "label": "Solar Cooker Parts", "expression": "Black interior (absorber) + Mirror reflector (concentrator) + Glass cover (greenhouse trap)", "notes": "Works on clean heat trapping without fuel combustion."}]'::jsonb, 'Important Points:
• Biogas generation works by ANAEROBIC decomposition (without oxygen) and leaves nitrogen/phosphorus-rich slurry.
• Even renewable hydroelectric dams carry serious ecological trade-offs (submerged forests, displaced communities).

Quick Revision Notes:
• Renewable sources replenish continuously (solar, wind, hydro, biomass, tidal, geothermal).
• Biogas contains ~75% methane; produced anaerobically from slurry.
• Solar cell uses Silicon; no moving parts, zero pollution during use.
• Wind farms require minimum ~15 km/h wind speed.
• OTEC works when surface-to-2km-deep water temperature gap >= 20°C.

Common Mistakes:
• Saying biogas contains 75% CO2 or burns by aerobic fermentation (it is ~75% CH4 produced ANAEROBICALLY!).
• Assuming solar/hydro plants have zero environmental or setup limitations.

CBSE Exam Preparation:
• 3-mark regular: Compare biogas vs dung cakes; explain role of each part of a solar cooker.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 13
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Non-renewable sources', 'Fossil fuels (coal, petroleum, natural gas) and nuclear fuels (uranium) pack huge concentrated energy into small volumes—but because they took millions of years to form, every ton burned shrinks a finite reserve permanently and adds greenhouse or radioactive hazards.', '1. Good Fuel Criteria: High calorific value (heat/unit mass), moderate ignition temperature, clean burn without excess smoke/ash, easy storage/transport, and economical availability.
2. Fossil Fuels (Coal, Petroleum, Natural Gas): Power thermal plants (steam turns turbine -> generator); emit CO2 (global warming), CO, and SO2/NOx (acid rain damaging soil, crops, monuments).
3. Nuclear Energy: Nuclear fission splits heavy U-235/Pu-239 nuclei with low-energy neutrons releasing immense energy via Einstein''s E = mc^2 (~10 million times coal!). Zero greenhouse emissions during fission, YET high plant cost, scarce U reserves, and dangerous long-lived radioactive waste disposal.', '[{"title": "Fuel Selection & Nuclear Fission vs Fusion Comparison", "problem": "List 4 qualities of an ideal fuel and contrast nuclear fission vs nuclear fusion.", "steps": ["Ideal fuel: high calorific value, low smoke/ash, moderate ignition temp, cheap & easily stored.", "Fission splits heavy U-235 nuclei (used in power reactors, leaves radioactive waste); Fusion joins light Hydrogen nuclei into Helium (powers the Sun, requires millions of Kelvin!)."], "solution": "Good fuel = high heat, clean burn, safe ignition; Fission splits U-235, Fusion joins H.", "concept_tag": "nonrenewable_nuclear"}]'::jsonb, '[{"kind": "formula", "label": "Einstein Mass-Energy Relation", "expression": "delta E = delta m * c^2  (1 u ≈ 931 MeV)", "notes": "Tiny lost mass delta m produces massive energy because c = 3 x 10^8 m/s."}, {"kind": "definition", "label": "Non-Renewable Reserves", "expression": "Fossil fuels: Coal, Petroleum, Natural Gas (acid rain + CO2) | Nuclear: U-235 (radioactive waste)", "notes": "Finite reserves that cannot be replenished within human timescales."}]'::jsonb, 'Important Points:
• CNG (Compressed Natural Gas) is cleaner than coal/petrol yet STILL a finite non-renewable fossil fuel.
• Nuclear power reactors today use FISSION (splitting heavy nuclei), NOT fusion (too hot to contain commercially).

Quick Revision Notes:
• Non-renewable sources are finite and exhaustible (coal, oil, natural gas, uranium).
• Fossil fuel combustion drives greenhouse warming (CO2) and acid rain (SO2, NOx).
• Thermal power plants burn fuel near coalfields to transmit electricity cheaply.
• Nuclear fission splits heavy U-235; nuclear fusion powers the Sun.
• Major nuclear hazard = long-lived radioactive waste storage & leakage.

Common Mistakes:
• Calling natural gas or nuclear uranium ''renewable'' (both are finite/non-renewable!).
• Saying commercial nuclear power plants run on nuclear fusion (they run on FISSION!).

CBSE Exam Preparation:
• 2–3 mark regular: Criteria of an ideal fuel + major hazards of nuclear power generation.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 13
ON CONFLICT (chapter_id, order_index) DO NOTHING;

-- SCI-10 Chapter 14: Environment
INSERT INTO public.chapters (subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
SELECT s.id, 14, 'Environment', 'Unit V — Natural Resources (5 marks). Study ecosystems, trophic food chains, the 10% energy flow rule, biological magnification, ozone depletion, and waste management.', '["Unit V — Natural Resources (5 marks)", "Differentiate biotic/abiotic ecosystem components, trophic levels, and unidirectional 10% energy flow.", "Explain biological magnification, ozone depletion by CFCs, and biodegradable vs non-biodegradable waste."]'::jsonb, TRUE, TRUE
FROM public.subjects s WHERE s.code = 'SCI-10' AND s.is_active = TRUE
ON CONFLICT (subject_id, chapter_number) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 1, 'Ecosystems', 'An ecosystem links all living organisms (plants, animals, microbes) with non-living sunlight, air, water, and soil. Because only 10% of energy passes upward at each feeding step, food chains rarely exceed four levels while persistent toxins concentrate dangerously at the top.', '1. Components: Biotic (Producers = autotrophs, Consumers = herbivores/carnivores/omnivores/parasites, Decomposers = bacteria & fungi recycling dead matter into soil nutrients) + Abiotic (light, temp, rainfall, soil, minerals). Natural (forest, lake) vs Artificial (aquarium, crop field—needs cleaning because no full decomposer cycle!).
2. 10% Energy Flow Law (Unidirectional): Plants capture ~1% of solar energy falling on leaves. Only ~10% of energy at each trophic level transfers to the next level (~90% lost as heat, digestion, movement) -> limits food chains to 3–4 steps.
3. Biological Magnification: Non-degradable pesticides (DDT) wash into soil/water, get absorbed, and multiply in concentration at higher trophic levels (humans at top carry highest toxin concentration!).
4. Ozone Shield: O2 --(UV)--> O + O; O + O2 -> O3 (stratospheric ozone absorbs harmful UV-B causing skin cancer/cataracts). Chlorofluorocarbons (CFCs) from old fridges/ACs destroyed ozone -> 1987 Montreal Protocol froze CFC production.', '[{"title": "10% Energy Chain & Biological Magnification", "problem": "In food chain Grass -> Grasshopper -> Frog -> Snake -> Hawk, if 20,000 J of energy is available to Grass, how much reaches Snake and Hawk? Which holds highest pesticide concentration?", "steps": ["Grass (T1) = 20,000 J -> Grasshopper (T2) = 10% = 2,000 J.", "Frog (T3) = 200 J -> Snake (T4) = 20 J -> Hawk (T5) = 2 J.", "Non-biodegradable pesticides accumulate upward: Hawk (top consumer) holds the highest concentration (biological magnification)."], "solution": "Snake gets 20 J, Hawk gets 2 J; Hawk has maximum pesticide concentration.", "concept_tag": "trophic_10_percent"}]'::jsonb, '[{"kind": "formula", "label": "10% Energy Transfer Law", "expression": "Energy(T_{n+1}) = 0.10 * Energy(T_n)  [Plants capture ~1% of incident sunlight]", "notes": "Flow of energy is UNIDIRECTIONAL (cannot return to Sun); nutrient flow is CYCLIC."}, {"kind": "equation", "label": "Stratospheric Ozone Formation", "expression": "O2 --(UV)--> O + O  ;  O + O2 -> O3 (Ozone)", "notes": "O3 blocks skin-cancer-causing UV radiation; damaged by CFCs (stopped under 1987 Montreal Protocol)."}]'::jsonb, 'Important Points:
• Watch wording carefully: If SUNLIGHT falling on plants is 10,000 J, plants capture ~1% (= 100 J), then 10% passes onward (10 J -> 1 J)! If PRODUCERS ALREADY have 10,000 J, next level gets 10% (= 1,000 J)!
• An aquarium needs manual water cleaning unlike a pond because it lacks natural decomposers and self-sustaining cycles.

Quick Revision Notes:
• Biotic (producers, consumers, decomposers) + Abiotic (light, water, soil, temp).
• Decomposers replenish soil minerals by breaking down dead wastes.
• Plants capture ~1% sunlight; ~10% energy transfers per trophic step.
• Energy flow is unidirectional; food chains rarely exceed 3–4 levels.
• Biological magnification concentrates non-degradable toxins highest in apex predators/humans.
• Stratospheric ozone (O3) shields UV; damaged by CFCs (Montreal Protocol).

Common Mistakes:
• Applying 10% instead of 1% for Sunlight -> Plant energy capture.
• Saying energy flows cyclically (nutrients cycle; energy flows ONE WAY!).

CBSE Exam Preparation:
• 3–5 mark NCERT classic: Trophic energy calculation (watch 1% sunlight vs 10% trophic step!) + biological magnification + ozone/CFC equation.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 14
ON CONFLICT (chapter_id, order_index) DO NOTHING;
INSERT INTO public.concepts (chapter_id, order_index, title, simple_explanation, detailed_explanation, examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active)
SELECT ch.id, 2, 'Waste management', 'Nature''s decomposer enzymes easily digest fruit peels and paper back into soil, whereas synthetic plastics and e-waste remain intact for centuries. Smart waste management starts by separating wet biodegradable waste from dry recyclables at home.', '1. Biodegradable vs Non-Biodegradable:
   - Biodegradable: Broken down naturally by specific microbial enzymes (vegetable peels, cotton, paper, wood).
   - Non-Biodegradable: Cannot be broken down by biological enzymes (plastics, glass, synthetic fibres, DDT, heavy metals)—cause soil/water clogging and biomagnification.
2. Practical Waste Strategies (3Rs + Segregation):
   - Source segregation into green (biodegradable wet) and blue (dry recyclable) bins.
   - Composting & Biogas from organic kitchen/garden waste.
   - Reduce (avoid single-use plastic bags), Reuse (refill glass jars/cloth bags—uses ZERO factory melting energy!), Recycle (glass, metals, clean paper).', '[{"title": "Enzyme Specificity & Kulhad vs Paper Cups", "problem": "Why are bacteria unable to decompose plastic bags, and why are disposable paper cups better than both plastic cups and clay kulhads?", "steps": ["Microbial enzymes are highly specific in action—they match natural carbon bonds in cellulose/proteins, NOT synthetic plastic polymers.", "Plastic cups are non-biodegradable; mass clay kulhads strip away fertile topsoil; paper cups are biodegradable and preserve topsoil."], "solution": "Enzymes are substrate-specific; paper cups biodegrade cleanly without depleting fertile topsoil.", "concept_tag": "waste_enzymes_cups"}]'::jsonb, '[{"kind": "definition", "label": "Biodegradable vs Non-Biodegradable", "expression": "Biodegradable = broken by specific microbial enzymes | Non-Biodegradable = inert to enzymes", "notes": "Remember: enzyme specificity explains why bacteria eat bread/wood, not plastic!"}, {"kind": "rule", "label": "Sustainable Hierarchy", "expression": "Reduce -> Reuse -> Recycle  (+ Source Segregation & Composting)", "notes": "Reuse saves more energy than recycling because no remelting/reprocessing is needed."}]'::jsonb, 'Important Points:
• Why is Reuse better than Recycle? Recycling still consumes electricity/fuel/water to melt and reshape waste, while Reuse uses existing items directly!
• Even clay kulhads caused environmental harm when mass-made because baking millions of clay cups stripped fertile agricultural topsoil.

Quick Revision Notes:
• Enzymes are specific -> digest natural organic waste, not synthetic plastics.
• Biodegradable waste composts into soil manure/biogas.
• Non-biodegradable waste persists and triggers biomagnification.
• Segregate wet biodegradable (green) and dry recyclable (blue) waste at source.
• Reuse beats Recycle in energy savings.

Common Mistakes:
• Saying plastics don''t degrade because they are ''hard'' (even soft plastic bags don''t degrade—enzyme specificity is the exact biological reason!).
• Assuming clay kulhads were harmless at large scale (they consumed fertile topsoil).

CBSE Exam Preparation:
• 2–3 mark regular: Explain enzyme specificity for plastics or compare paper vs plastic vs kulhad cups.', 'active', TRUE
FROM public.chapters ch JOIN public.subjects s ON s.id = ch.subject_id
WHERE s.code = 'SCI-10' AND ch.chapter_number = 14
ON CONFLICT (chapter_id, order_index) DO NOTHING;
