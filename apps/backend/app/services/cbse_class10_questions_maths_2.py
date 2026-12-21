"""Progressive CBSE Class 10 Mathematics questions (Chapters 8 to 14)."""

from typing import Any, Dict, List

from app.services.cbse_class10_questions_helpers import q_mcq, q_num, q_subj

M = "MATH-10"

CBSE_CLASS_10_MATHS_QUESTIONS_PART2: List[Dict[str, Any]] = [
    # --- Ch 8: Circles (3 concepts x 4 = 12) ---
    # 8.1 Tangent to a circle
    q_mcq(M, 8, 1, "easy", "How many common points does a tangent line share with a circle?", [("A", "0", False), ("B", "1", True), ("C", "2", False), ("D", "Infinitely many", False)], "A tangent touches a circle at exactly one point (the point of contact).", 1.0),
    q_mcq(M, 8, 1, "medium", "What is the maximum number of tangents to a circle that can be parallel to a given secant?", [("A", "1", False), ("B", "2", True), ("C", "4", False), ("D", "Infinitely many", False)], "Only two tangents (at opposite endpoints of the perpendicular diameter) are parallel.", 1.0),
    q_num(M, 8, 1, "medium", "If a circle has radius 7 cm, find the perpendicular distance (in cm) between two parallel tangents to it.", 14, "Distance between two parallel tangents equals the diameter 2r = 14 cm.", marks=1.0),
    q_num(M, 8, 1, "hard", "A chord AB of length 8 cm lies in a circle of radius 5 cm. Find its perpendicular distance (in cm) from center O.", 3, "Half-chord AM = 4 cm; OM = sqrt(5^2 - 4^2) = 3 cm.", marks=2.0),
    # 8.2 Theorems related to tangents
    q_mcq(M, 8, 2, "easy", "What angle does the radius through the point of contact make with the tangent line?", [("A", "45°", False), ("B", "60°", False), ("C", "90°", True), ("D", "180°", False)], "Theorem 10.1 proves the radius to the point of contact is perpendicular (90°) to the tangent.", 1.0),
    q_mcq(M, 8, 2, "medium", "A tangent PQ at P to a circle of radius 5 cm meets a line through center O at Q so OQ = 12 cm. Find PQ.", [("A", "7 cm", False), ("B", "13 cm", False), ("C", "sqrt(119) cm", True), ("D", "sqrt(169) cm", False)], "Angle OPQ = 90°, so PQ = sqrt(12^2 - 5^2) = sqrt(119) cm.", 1.0),
    q_num(M, 8, 2, "medium", "If TP touches circle at T with radius OT = 6 cm and OP = 10 cm, find tangent length TP (in cm).", 8, "TP = sqrt(10^2 - 6^2) = sqrt(64) = 8 cm.", marks=2.0),
    q_num(M, 8, 2, "hard", "Two concentric circles have radii 5 cm and 3 cm. Find the full length (in cm) of a chord of the larger circle touching the smaller circle.", 8, "Half-chord = sqrt(5^2 - 3^2) = 4 cm, so full chord = 2 * 4 = 8 cm.", marks=3.0),
    # 8.3 Tangents from an external point
    q_mcq(M, 8, 3, "easy", "How many tangents can be drawn to a circle from a point lying strictly outside it?", [("A", "0", False), ("B", "1", False), ("C", "2", True), ("D", "4", False)], "Exactly two equal tangents can be drawn from any external point.", 1.0),
    q_mcq(M, 8, 3, "medium", "Any parallelogram circumscribing a circle must necessarily be a:", [("A", "Rectangle only", False), ("B", "Rhombus", True), ("C", "Trapezium", False), ("D", "Kite with unequal opposite sides", False)], "AB + CD = BC + DA combined with AB = CD and BC = DA proves AB = BC = CD = DA.", 1.0),
    q_num(M, 8, 3, "medium", "Tangents PA and PB from external point P to center O meet at angle APB = 70°. Find angle OAB (in degrees).", 35, "angle AOB = 180° - 70° = 110°, and isosceles OAB gives angle OAB = (180° - 110°)/2 = 35°.", marks=2.0),
    q_num(M, 8, 3, "hard", "Quadrilateral ABCD circumscribes a circle. If AB = 6 cm, BC = 7 cm, and CD = 4 cm, find AD (in cm).", 3, "AB + CD = BC + DA => 6 + 4 = 7 + AD => AD = 3 cm.", marks=2.0),

    # --- Ch 9: Introduction to Trigonometry (3 concepts x 4 = 12) ---
    # 9.1 Trigonometric ratios
    q_mcq(M, 9, 1, "easy", "Which trigonometric ratio equals Opposite / Hypotenuse for an acute angle A?", [("A", "sin A", True), ("B", "cos A", False), ("C", "tan A", False), ("D", "sec A", False)], "sin A = Opposite / Hypotenuse.", 1.0),
    q_mcq(M, 9, 1, "medium", "Why is sin A = 4/3 impossible for any right-angled triangle?", [("A", "cos A would be zero", False), ("B", "Opposite side cannot exceed the hypotenuse", True), ("C", "4 and 3 are not prime", False), ("D", "tan A becomes negative", False)], "Since P <= H always, 0 <= sin A <= 1 for acute angles.", 1.0),
    q_mcq(M, 9, 1, "medium", "In triangle ABC right-angled at B, AB = 24 cm and BC = 7 cm. Find sin C.", [("A", "7/25", False), ("B", "24/25", True), ("C", "7/24", False), ("D", "24/7", False)], "Hypotenuse AC = 25 cm. Opposite to angle C is AB = 24 cm, so sin C = 24/25.", 2.0),
    q_num(M, 9, 1, "hard", "If cot theta = 7/8, evaluate 64 * [(1 + sin theta)(1 - sin theta)] / [(1 + cos theta)(1 - cos theta)].", 49, "Expression = (1 - sin^2)/(1 - cos^2) = cot^2 theta = 49/64; multiplying by 64 gives 49.", marks=3.0),
    # 9.2 Ratios of 30°, 45° and 60°
    q_mcq(M, 9, 2, "easy", "For which acute angle theta does sin theta equal cos theta?", [("A", "0°", False), ("B", "30°", False), ("C", "45°", True), ("D", "60°", False)], "sin 45° = cos 45° = 1/sqrt(2).", 1.0),
    q_mcq(M, 9, 2, "medium", "What is the exact value of tan 60° * cot 30°?", [("A", "1", False), ("B", "3", True), ("C", "1/3", False), ("D", "sqrt(3)", False)], "sqrt(3) * sqrt(3) = 3.", 1.0),
    q_num(M, 9, 2, "medium", "Evaluate 2*tan^2(45°) + cos^2(30°) - sin^2(60°).", 2, "2(1)^2 + (sqrt(3)/2)^2 - (sqrt(3)/2)^2 = 2.", marks=2.0),
    q_num(M, 9, 2, "hard", "If sin(A - B) = 1/2 and cos(A + B) = 1/2 (0° < A + B <= 90°, A > B), find angle A in degrees.", 45, "A - B = 30° and A + B = 60° => 2A = 90° => A = 45°.", marks=2.0),
    # 9.3 Trigonometric identities
    q_mcq(M, 9, 3, "easy", "Which Pythagorean identity relates sec^2 A and tan^2 A?", [("A", "sec^2 A + tan^2 A = 1", False), ("B", "sec^2 A - tan^2 A = 1", True), ("C", "tan^2 A - sec^2 A = 1", False), ("D", "sec A * tan A = 1", False)], "1 + tan^2 A = sec^2 A rearranges to sec^2 A - tan^2 A = 1.", 1.0),
    q_num(M, 9, 3, "medium", "Evaluate 9*sec^2(A) - 9*tan^2(A).", 9, "9(sec^2 A - tan^2 A) = 9(1) = 9.", marks=1.0),
    q_mcq(M, 9, 3, "medium", "Simplify sqrt((1 + sin A)/(1 - sin A)) for 0° <= A < 90°.", [("A", "sec A - tan A", False), ("B", "sec A + tan A", True), ("C", "cosec A + cot A", False), ("D", "1 + sin A", False)], "Multiplying inside root by (1 + sin A) gives (1 + sin A)/cos A = sec A + tan A.", 2.0),
    q_subj(M, 9, 3, "hard", "Prove that (sin theta - cos theta + 1) / (sin theta + cos theta - 1) = 1 / (sec theta - tan theta).", "Divide num and den by cos theta; substitute 1 = sec^2 theta - tan^2 theta in numerator; factor (tan theta + sec theta).", "Factoring (tan + sec)[1 - (sec - tan)] cancels denominator to leave tan + sec = 1/(sec - tan).", marks=3.0),

    # --- Ch 10: Some Applications of Trigonometry (2 concepts x 4 = 8) ---
    # 10.1 Heights and distances
    q_mcq(M, 10, 1, "easy", "Which trigonometric ratio directly relates vertical height and horizontal ground distance?", [("A", "sin theta", False), ("B", "cos theta", False), ("C", "tan theta", True), ("D", "sec theta", False)], "tan theta = Vertical Height / Horizontal Base.", 1.0),
    q_mcq(M, 10, 1, "medium", "When the sun's altitude is 45°, how does the shadow length of a vertical pole compare to its height?", [("A", "Shadow = 2 * height", False), ("B", "Shadow = height", True), ("C", "Shadow = height / sqrt(3)", False), ("D", "Shadow = height * sqrt(3)", False)], "tan 45° = 1 => Height = Shadow length.", 1.0),
    q_num(M, 10, 1, "medium", "A 1.5 m tall observer stands 28.5 m away from a chimney. The elevation angle of the chimney top from her eyes is 45°. Find chimney height (in m).", 30, "Height above eye = 28.5 * tan 45° = 28.5 m; total height = 28.5 + 1.5 = 30 m.", marks=2.0),
    q_mcq(M, 10, 1, "hard", "A tree breaks due to storm and its top touches the ground making 30° with the ground 8 m from its foot. Find original tree height.", [("A", "8/sqrt(3) m", False), ("B", "16/sqrt(3) m", False), ("C", "8sqrt(3) m", True), ("D", "24 m", False)], "Stump 8/sqrt(3) + broken hypotenuse 16/sqrt(3) = 24/sqrt(3) = 8sqrt(3) m.", 2.0),
    # 10.2 Angles of elevation and depression
    q_mcq(M, 10, 2, "easy", "From which reference line are angles of elevation and depression always measured?", [("A", "Vertical tower wall", False), ("B", "Horizontal line of sight", True), ("C", "Perpendicular slant line", False), ("D", "45° bisector", False)], "Both elevation (up) and depression (down) are measured from the horizontal.", 1.0),
    q_mcq(M, 10, 2, "medium", "As an observer walks closer toward the foot of a vertical tower, how does the angle of elevation change?", [("A", "Increases", True), ("B", "Decreases", False), ("C", "Remains constant", False), ("D", "Becomes zero", False)], "Closer distance makes the line of sight steeper (e.g. 30° -> 60°).", 1.0),
    q_mcq(M, 10, 2, "medium", "From a 75 m tall lighthouse, angles of depression of two ships on the same side are 30° and 45°. Find the gap between them.", [("A", "75(sqrt(3) + 1) m", False), ("B", "75(sqrt(3) - 1) m", True), ("C", "75sqrt(3) m", False), ("D", "75 m", False)], "75 / tan 30° - 75 / tan 45° = 75(sqrt(3) - 1) m.", 2.0),
    q_num(M, 10, 2, "hard", "A car moving uniformly toward a tower changes its angle of depression from 30° to 60° in 6 seconds. How many more seconds will it take to reach the foot?", 3, "Distance covered = h*sqrt(3) - h/sqrt(3) = 2h/sqrt(3) in 6 s; remaining h/sqrt(3) takes 3 s.", marks=3.0),

    # --- Ch 11: Areas Related to Circles (3 concepts x 4 = 12) ---
    # 11.1 Circumference and area
    q_mcq(M, 11, 1, "easy", "What is the perimeter of a semicircle of radius r?", [("A", "pi * r", False), ("B", "pi * r + 2r", True), ("C", "2 * pi * r", False), ("D", "(1/2) * pi * r^2", False)], "Total boundary includes curved arc pi*r plus flat diameter 2r.", 1.0),
    q_num(M, 11, 1, "medium", "Find the radius (in cm) of a circle whose area equals the sum of areas of two circles of radii 8 cm and 6 cm.", 10, "pi*R^2 = pi(64 + 36) = 100*pi => R = 10 cm.", marks=2.0),
    q_mcq(M, 11, 1, "medium", "If the area of an annular ring between concentric radii R > r is computed, which formula gives it?", [("A", "pi(R - r)^2", False), ("B", "pi(R^2 - r^2)", True), ("C", "2*pi(R - r)", False), ("D", "pi*R*r", False)], "Outer area minus inner area = pi*R^2 - pi*r^2 = pi(R^2 - r^2).", 1.0),
    q_num(M, 11, 1, "hard", "Car wheels have diameter 80 cm. How many complete revolutions does each wheel make in 10 minutes at 66 km/h (use pi = 22/7)?", 4375, "r = 40 cm; distance = 11,00,000 cm; circumference = 1760/7 cm; revolutions = 11,00,000*7/1760 = 4375.", marks=3.0),
    # 11.2 Areas of sectors and segments
    q_mcq(M, 11, 2, "easy", "How many degrees does a clock's minute hand sweep in 1 minute?", [("A", "1°", False), ("B", "6°", True), ("C", "12°", False), ("D", "30°", False)], "360° / 60 minutes = 6° per minute.", 1.0),
    q_mcq(M, 11, 2, "medium", "How is the area of a MAJOR segment computed from circle area A and minor segment area M?", [("A", "A - minor sector", False), ("B", "A - M", True), ("C", "Major sector - triangle OAB", False), ("D", "M + triangle OAB", False)], "Circle = Minor segment + Major segment, so Major segment = Circle Area - Minor segment.", 1.0),
    q_num(M, 11, 2, "medium", "A clock minute hand is 14 cm long. Find area swept (in cm^2) in 5 minutes (use pi = 22/7; round to 2 decimals).", 51.33, "30°/360° * (22/7) * 14 * 14 = 154/3 = 51.33 cm^2.", marks=2.0, tolerance=0.05),
    q_num(M, 11, 2, "hard", "Find the area (in cm^2) of the major sector of a circle of radius 4 cm when the minor sector angle is 30° (pi = 3.14).", 46.05, "(330/360) * 3.14 * 16 = 46.053... ≈ 46.05 cm^2.", marks=2.0, tolerance=0.05),
    # 11.3 Central angles of 60°, 90° and 120°
    q_mcq(M, 11, 3, "easy", "When chord AB subtends 60° at circle center O (radius r), what type of triangle is OAB?", [("A", "Scalene triangle", False), ("B", "Equilateral triangle", True), ("C", "Right-angled isosceles", False), ("D", "Obtuse triangle", False)], "OA = OB = r and included angle 60° force base angles = 60°, making OAB equilateral.", 1.0),
    q_mcq(M, 11, 3, "medium", "For radius r, compare Area(triangle OAB) when central angle is 60° vs 120°.", [("A", "120° is twice 60°", False), ("B", "Both equal (sqrt(3)/4)r^2", True), ("C", "120° is half 60°", False), ("D", "60° equals (1/2)r^2", False)], "120° drops OM = r/2 and AB = r*sqrt(3), yielding 0.5*(r*sqrt(3))*(r/2) = (sqrt(3)/4)r^2.", 1.0),
    q_num(M, 11, 3, "medium", "A chord of radius 10 cm subtends a right angle (90°) at the center. Find minor segment area in cm^2 (pi = 3.14).", 28.5, "Sector = 0.25*3.14*100 = 78.5; right triangle = 0.5*10*10 = 50; segment = 28.5 cm^2.", marks=2.0, tolerance=0.05),
    q_num(M, 11, 3, "hard", "A chord of radius 12 cm subtends 120° at the center. Find minor segment area in cm^2 (pi = 3.14, sqrt(3) = 1.73).", 88.44, "Sector = 150.72 cm^2; triangle = 0.5*(12*1.73)*6 = 62.28 cm^2; segment = 88.44 cm^2.", marks=3.0, tolerance=0.05),

    # --- Ch 12: Surface Areas and Volumes (4 concepts x 4 = 16) ---
    # 12.1 Cube and cuboid
    q_mcq(M, 12, 1, "easy", "What is the lateral surface area (4 walls) of a cuboid of dimensions l x b x h?", [("A", "2(lb + bh + hl)", False), ("B", "2(l + b)h", True), ("C", "l * b * h", False), ("D", "4 * l * h", False)], "Lateral surface area excludes top and bottom faces: 2(l + b)h.", 1.0),
    q_num(M, 12, 1, "medium", "Find the surface area (in m^2) of sheet required to build an open-top cuboidal cistern measuring 4 m x 3 m x 2 m.", 40, "5 faces: lb + 2(l + b)h = 12 + 2(7)(2) = 40 m^2.", marks=2.0),
    q_mcq(M, 12, 1, "medium", "Two cubes each of edge a are glued end-to-end. What is the total surface area of the resulting cuboid?", [("A", "12a^2", False), ("B", "10a^2", True), ("C", "8a^2", False), ("D", "6a^2", False)], "Gluing hides 2 square faces (12a^2 - 2a^2 = 10a^2).", 1.0),
    q_num(M, 12, 1, "hard", "Three cubes each of volume 27 cm^3 are joined end-to-end. Find the TSA (in cm^2) of the resulting cuboid.", 126, "Edge a = 3 cm -> cuboid 9 x 3 x 3 cm -> TSA = 2(27 + 9 + 27) = 126 cm^2.", marks=2.0),
    # 12.2 Cylinder and cone
    q_mcq(M, 12, 2, "easy", "If a cone and a cylinder have equal radius r and vertical height h, what is V_cone / V_cylinder?", [("A", "1/2", False), ("B", "1/3", True), ("C", "2/3", False), ("D", "1/4", False)], "V_cone = (1/3)pi*r^2*h = (1/3) V_cylinder.", 1.0),
    q_num(M, 12, 2, "medium", "A conical tent is 10 m high with base radius 24 m. Find its slant height l (in m).", 26, "l = sqrt(24^2 + 10^2) = sqrt(676) = 26 m.", marks=2.0),
    q_mcq(M, 12, 2, "medium", "When a conical cavity of height h and radius r is hollowed out of a solid cylinder of same h and r, what happens to TSA?", [("A", "Inner cone CSA is subtracted", False), ("B", "Inner cone CSA pi*r*l is added to exposed outer cylinder CSA + bottom base", True), ("C", "Only cylinder TSA remains", False), ("D", "Exposed area becomes zero", False)], "Scooping removes the top circle but creates a new painted inner conical surface pi*r*l.", 1.0),
    q_num(M, 12, 2, "hard", "From a solid cylinder (h = 2.4 cm, d = 1.4 cm), a conical cavity of same h and d is hollowed out. Find TSA (in cm^2) of remaining solid (pi = 22/7).", 17.6, "r = 0.7, l = 2.5 => pi*r*(2h + r + l) = (22/7)(0.7)(4.8 + 0.7 + 2.5) = 2.2 * 8 = 17.6 cm^2.", marks=3.0, tolerance=0.05),
    # 12.3 Sphere and hemisphere
    q_mcq(M, 12, 3, "easy", "What is the Total Surface Area (TSA) of a solid hemisphere of radius r?", [("A", "2*pi*r^2", False), ("B", "3*pi*r^2", True), ("C", "4*pi*r^2", False), ("D", "(2/3)*pi*r^3", False)], "Curved 2*pi*r^2 plus flat circular cap pi*r^2 = 3*pi*r^2.", 1.0),
    q_num(M, 12, 3, "medium", "A solid toy is a hemisphere surmounted by a cone of height 2 cm and base diameter 4 cm. Find toy volume in cm^3 (pi = 3.14).", 25.12, "(1/3)*3.14*2^2*(2*2 + 2) = 8 * 3.14 = 25.12 cm^3.", marks=2.0, tolerance=0.05),
    q_mcq(M, 12, 3, "medium", "When a hemisphere of diameter a is mounted on top of a cube of edge a, how does total surface area change from 6a^2?", [("A", "6a^2 + 2*pi*r^2", False), ("B", "6a^2 + pi*r^2", True), ("C", "6a^2 - pi*r^2", False), ("D", "5a^2 + 3*pi*r^2", False)], "Hemi CSA (+2*pi*r^2) minus covered top disk (-pi*r^2) gives net +pi*r^2.", 1.0),
    q_num(M, 12, 3, "hard", "A cubical block of side 7 cm is surmounted by a hemisphere of max diameter 7 cm. Find surface area in cm^2 (pi = 22/7).", 332.5, "6(49) + (22/7)(3.5)^2 = 294 + 38.5 = 332.5 cm^2.", marks=3.0, tolerance=0.05),
    # 12.4 Combinations of solids
    q_mcq(M, 12, 4, "easy", "A medicine capsule of total length L and radius r has two hemispherical ends on a cylinder. What is the cylindrical height h?", [("A", "L", False), ("B", "L - r", False), ("C", "L - 2r", True), ("D", "L + 2r", False)], "Each hemispherical end has length r along the axis, leaving h = L - 2r.", 1.0),
    q_num(M, 12, 4, "medium", "Find the surface area (in mm^2) of a medicine capsule of total length 14 mm and diameter 5 mm (pi = 22/7).", 220, "r = 2.5, h = 9 => SA = 2*pi*r*L = 2*(22/7)*2.5*14 = 220 mm^2.", marks=2.0),
    q_mcq(M, 12, 4, "medium", "When a cylindrical juice glass has a hemispherical raised bottom inside it, what is its true liquid capacity?", [("A", "V_cylinder + V_hemisphere", False), ("B", "V_cylinder - V_hemisphere", True), ("C", "V_cylinder only", False), ("D", "2*V_hemisphere", False)], "The raised solid/air dome occupies space inside, reducing capacity by V_hemisphere.", 1.0),
    q_num(M, 12, 4, "hard", "A wooden cuboid 15 cm x 10 cm x 3.5 cm has 4 conical depressions (r = 0.5 cm, depth = 1.4 cm). Find remaining wood volume in cm^3 (pi = 22/7).", 523.53, "525 - 4*(1/3)*(22/7)*0.25*1.4 = 525 - 1.47 = 523.53 cm^3.", marks=3.0, tolerance=0.05),

    # --- Ch 13: Statistics (6 concepts x 4 = 24) ---
    # 13.1 Mean of grouped data
    q_mcq(M, 13, 1, "easy", "What is the class mark (midpoint) of the class interval 100–150?", [("A", "50", False), ("B", "125", True), ("C", "250", False), ("D", "150", False)], "(100 + 150) / 2 = 125.", 1.0),
    q_mcq(M, 13, 1, "medium", "Which empirical relationship correctly links Mean, Median, and Mode for moderately skewed data?", [("A", "Mode = 3 Mean - 2 Median", False), ("B", "3 Median = Mode + 2 Mean", True), ("C", "2 Median = Mode + 3 Mean", False), ("D", "Mean + Median + Mode = 0", False)], "Empirical formula: 3 Median = Mode + 2 Mean.", 1.0),
    q_num(M, 13, 1, "medium", "Intervals 100–150 (f=4) and 150–200 (f=6) have class marks 125 and 175. Find the grouped mean.", 155, "(4*125 + 6*175)/10 = 1550/10 = 155.", marks=2.0),
    q_num(M, 13, 1, "hard", "Intervals 0–10 (f=3), 10–20 (f=p), and 20–30 (f=7) have Mean = 17. Find missing frequency p.", 10, "17(10 + p) = 15 + 15p + 175 => 170 + 17p = 190 + 15p => p = 10.", marks=3.0),
    # 13.2 Median
    q_mcq(M, 13, 2, "easy", "In Median = l + [(N/2 - cf)/f]*h, what does 'cf' represent?", [("A", "Cumulative frequency of the median class itself", False), ("B", "Cumulative frequency of the class immediately preceding the median class", True), ("C", "Total frequency N", False), ("D", "Highest class frequency", False)], "cf is always the cumulative frequency strictly before the median class.", 1.0),
    q_num(M, 13, 2, "medium", "For intervals 0–20(6), 20–40(8), 40–60(10), 60–80(6), find the grouped median.", 42, "N=30, N/2=15 -> median class 40–60: 40 + ((15 - 14)/10)*20 = 42.", marks=2.0),
    q_mcq(M, 13, 2, "medium", "When class intervals are discontinuous (1–10, 11–20, ...), what adjustment is required before finding median or mode?", [("A", "No adjustment needed", False), ("B", "Subtract 0.5 from lower limit and add 0.5 to upper limit", True), ("C", "Add 1 to both limits", False), ("D", "Double the class width", False)], "Continuous boundaries eliminate gaps so l and h are accurate.", 1.0),
    q_num(M, 13, 2, "hard", "For N = 60 and Median = 28.5 on 0–10(5), 10–20(x), 20–30(20), 30–40(15), 40–50(y), 50–60(5), find x.", 8, "28.5 = 20 + [(30 - (5 + x))/20]*10 => 8.5 = (25 - x)/2 => x = 8.", marks=3.0),
    # 13.3 Mode
    q_mcq(M, 13, 3, "easy", "How do you locate the modal class of a grouped frequency distribution?", [("A", "Class with midpoint nearest N/2", False), ("B", "Class interval with the highest frequency f1", True), ("C", "First class interval", False), ("D", "Class with smallest width", False)], "Modal class is the interval having the maximum frequency.", 1.0),
    q_mcq(M, 13, 3, "medium", "What is the denominator in the grouped mode formula l + [(f1 - f0)/(Denominator)]*h?", [("A", "2f1 + f0 + f2", False), ("B", "2f1 - f0 - f2", True), ("C", "f1 - f0 - f2", False), ("D", "f1 + f0 + f2", False)], "Mode = l + [(f1 - f0)/(2f1 - f0 - f2)] * h.", 1.0),
    q_num(M, 13, 3, "medium", "For intervals 10–20(12), 20–30(35), 30–40(20), compute the grouped mode (to 2 decimals).", 26.05, "20 + [(35 - 12)/(70 - 12 - 20)]*10 = 20 + 230/38 = 26.05.", marks=2.0, tolerance=0.05),
    q_num(M, 13, 3, "hard", "If Mode = 36 for 0–10(8), 10–20(10), 20–30(x), 30–40(16), 40–50(12), find x.", 10, "Modal class 30–40: 36 = 30 + [(16 - x)/(20 - x)]*10 => 6(20 - x) = 10(16 - x) => 4x = 40 => x = 10.", marks=3.0),
    # 13.4 Direct method
    q_mcq(M, 13, 4, "easy", "In Direct Method x_bar = sum(f_i * x_i) / sum(f_i), what is the denominator?", [("A", "Number of class rows", False), ("B", "Total frequency N = sum(f_i)", True), ("C", "Sum of midpoints", False), ("D", "Class width h", False)], "Dividing by sum(f_i) weights each midpoint by its frequency count.", 1.0),
    q_num(M, 13, 4, "medium", "Find direct mean of plants/house: 0–2(1), 2–4(2), 4–6(1), 6–8(5), 8–10(6), 10–12(2), 12–14(3).", 8.1, "sum(f_i*x_i) = 162, sum(f_i) = 20 => 162 / 20 = 8.1.", marks=2.0),
    q_mcq(M, 13, 4, "medium", "Why is Direct Method especially convenient for missing-frequency problems like finding f from a given mean?", [("A", "It skips finding class marks", False), ("B", "It directly builds a linear equation in f without picking an assumed mean a", True), ("C", "It does not require sum(f_i)", False), ("D", "It ignores large midpoints", False)], "sum(f_i*x_i) = Mean * sum(f_i) gives an immediate linear equation in unknown f.", 1.0),
    q_num(M, 13, 4, "hard", "Classes 11–13(7), 13–15(6), 15–17(9), 17–19(13), 19–21(f), 21–23(5), 23–25(4) have mean Rs 18. Find missing frequency f.", 20, "18(44 + f) = 752 + 20f => 792 + 18f = 752 + 20f => 2f = 40 => f = 20.", marks=3.0),
    # 13.5 Assumed-mean method
    q_mcq(M, 13, 5, "easy", "In the Assumed-Mean method, how is deviation d_i defined?", [("A", "a - x_i", False), ("B", "x_i - a", True), ("C", "(x_i - a)/h", False), ("D", "f_i * x_i", False)], "d_i = x_i - a (negative above assumed mean a, positive below a).", 1.0),
    q_mcq(M, 13, 5, "medium", "What key advantage does Assumed-Mean hold over Step-Deviation when class widths are unequal?", [("A", "Requires no midpoints x_i", False), ("B", "Needs no uniform class width h", True), ("C", "Always gives a larger mean", False), ("D", "Skips multiplying by f_i", False)], "Assumed-Mean does not divide by a fixed step size h, so unequal intervals work smoothly.", 1.0),
    q_num(M, 13, 5, "medium", "Wages 100–120(12), 120–140(14), 140–160(8), 160–180(6), 180–200(10) have a = 150 and sum(f_i*d_i) = -240 (N = 50). Find mean wage (Rs).", 145.2, "150 + (-240 / 50) = 150 - 4.8 = 145.2.", marks=2.0),
    q_num(M, 13, 5, "hard", "Absent days 0–6(11), 6–10(10), 10–14(7), 14–20(4), 20–28(4), 28–38(3), 38–40(1) give sum(f_i*d_i) = -181 at a = 17 (N = 40). Find mean (to 2 decimals).", 12.48, "17 - 181/40 = 17 - 4.525 = 12.475 ≈ 12.48 days.", marks=3.0, tolerance=0.05),
    # 13.6 Step-deviation method
    q_mcq(M, 13, 6, "easy", "In Step-Deviation, u_i = (x_i - a) / h. Which formula computes the mean?", [("A", "a + sum(f_i*u_i)/sum(f_i)", False), ("B", "a + h * [sum(f_i*u_i) / sum(f_i)]", True), ("C", "h + a * [sum(f_i*u_i) / sum(f_i)]", False), ("D", "(a + h)/sum(f_i)", False)], "Always multiply [sum(f_i*u_i)/sum(f_i)] by h before adding onto a.", 1.0),
    q_mcq(M, 13, 6, "medium", "Do Direct, Assumed-Mean, and Step-Deviation methods produce different means for the same grouped table?", [("A", "Yes, Direct is highest", False), ("B", "No, all three give the exact same mean", True), ("C", "Step-deviation gives only an estimate", False), ("D", "Assumed-mean depends on choice of a", False)], "Algebraically all three simplify identically regardless of a or h.", 1.0),
    q_num(M, 13, 6, "medium", "Daily expenditure: 100–150(4), 150–200(5), 200–250(12), 250–300(2), 300–350(2). Using a = 225, h = 50, find mean (Rs).", 211, "sum(f_i*u_i) = -8 - 5 + 0 + 2 + 4 = -7; 225 + 50*(-7/25) = 211.", marks=2.0),
    q_num(M, 13, 6, "hard", "Literacy %: 45–55(3), 55–65(10), 65–75(11), 75–85(8), 85–95(3) gives a = 70, h = 10, sum(f_i*u_i) = -2, N = 35. Find mean % (to 2 decimals).", 69.43, "70 + 10*(-2/35) = 70 - 0.571 = 69.43%.", marks=2.0, tolerance=0.05),

    # --- Ch 14: Probability (2 concepts x 4 = 8) ---
    # 14.1 Classical definition of probability
    q_mcq(M, 14, 1, "easy", "Which of the following values CANNOT be the probability of an event?", [("A", "2/3", False), ("B", "-1.5", True), ("C", "15%", False), ("D", "0.7", False)], "Probability always satisfies 0 <= P(E) <= 1 and can never be negative.", 1.0),
    q_num(M, 14, 1, "medium", "If the probability that Sangeeta wins a tennis match is 0.62, find the probability that she does not win.", 0.38, "P(not E) = 1 - P(E) = 1 - 0.62 = 0.38.", marks=1.0),
    q_mcq(M, 14, 1, "medium", "A fair die is thrown once. What is the probability of getting a prime number?", [("A", "1/3", False), ("B", "1/2", True), ("C", "2/3", False), ("D", "1/6", False)], "Primes on {1..6} are {2, 3, 5} (1 is not prime) -> 3/6 = 1/2.", 1.0),
    q_num(M, 14, 1, "hard", "What is the probability of getting a number greater than 6 on a single roll of a standard 6-faced die?", 0, "Impossible event has 0 favorable outcomes => 0/6 = 0.", marks=1.0),
    # 14.2 Simple probability problems
    q_mcq(M, 14, 2, "easy", "How many face cards (Kings, Queens, Jacks) are in a standard 52-card playing deck?", [("A", "4", False), ("B", "12", True), ("C", "16", False), ("D", "13", False)], "4 suits x (K, Q, J) = 12 face cards (Aces are not face cards).", 1.0),
    q_mcq(M, 14, 2, "medium", "What is the probability that a non-leap year selected at random has 53 Sundays?", [("A", "1/7", True), ("B", "2/7", False), ("C", "1/365", False), ("D", "53/365", False)], "365 days = 52 weeks + 1 extra day (7 possible weekdays) => 1/7.", 1.0),
    q_num(M, 14, 2, "medium", "Two dice are thrown simultaneously. Find the probability (as a decimal to 3 places) that both dice show different numbers.", 0.833, "6 doublets out of 36 => 30/36 = 5/6 ≈ 0.833.", marks=2.0, tolerance=0.01),
    q_mcq(M, 14, 2, "hard", "From a 52-card deck, all black face cards are removed. One card is drawn from the remaining deck. Find P(red king).", [("A", "2/52", False), ("B", "1/23", True), ("C", "1/26", False), ("D", "4/46", False)], "6 black face cards removed leaves 46 cards; 2 red kings give 2/46 = 1/23.", 2.0),
]
