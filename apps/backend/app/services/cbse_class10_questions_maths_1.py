"""Progressive CBSE Class 10 Mathematics questions (Ch 1 completion + Ch 2 to 7)."""

from typing import Any, Dict, List

from app.services.cbse_class10_questions_helpers import q_mcq, q_num, q_subj

M = "MATH-10"

CBSE_CLASS_10_MATHS_QUESTIONS_PART1: List[Dict[str, Any]] = [
    # --- Ch 1 additions (existing 9 stay in question_seed_service.py) ---
    # Ch 1.1 Fundamental Theorem of Arithmetic (Q4)
    q_num(M, 1, 1, "hard", "Express 3825 as 3^a * 5^b * 17^c. Find the sum of exponents a + b + c.", 5, "3825 = 3^2 * 5^2 * 17^1, so a + b + c = 2 + 2 + 1 = 5.", marks=2.0),
    # Ch 1.2 HCF and LCM (Q1)
    q_mcq(M, 1, 2, "easy", "How is the HCF of two positive integers found from their prime factorizations?", [("A", "Product of greatest powers of all primes", False), ("B", "Product of smallest powers of common prime factors", True), ("C", "Sum of all prime factors", False), ("D", "Difference of largest and smallest primes", False)], "HCF multiplies the smallest powers of each prime factor common to all given numbers.", 1.0),
    # Ch 1.3 Irrational Numbers (Q3)
    q_mcq(M, 1, 3, "medium", "Given sqrt(3) is irrational, assuming 5 - sqrt(3) = a/b gives sqrt(3) = (5b - a)/b. What contradiction proves irrationality?", [("A", "b must equal 0", False), ("B", "An irrational number sqrt(3) equals a rational number (5b - a)/b", True), ("C", "5b - a is always negative", False), ("D", "5 is an irrational integer", False)], "Since a and b are integers (b != 0), (5b - a)/b is rational, contradicting that sqrt(3) is irrational.", 1.0),
    # Ch 1.4 Euclid's Division Lemma (4 progressive)
    q_mcq(M, 1, 4, "easy", "In Euclid's Division Lemma a = bq + r (for positive integers a, b), what condition must the remainder r satisfy?", [("A", "0 < r <= b", False), ("B", "0 <= r < b", True), ("C", "r > b", False), ("D", "r = b", False)], "Remainder r is always non-negative and strictly less than divisor b (0 <= r < b).", 1.0),
    q_num(M, 1, 4, "medium", "Using a = bq + r for a = 225 and b = 135, find the remainder r in the first division step.", 90, "225 = 135 * 1 + 90, so r = 90.", marks=1.0),
    q_num(M, 1, 4, "medium", "Find HCF(135, 225) using Euclid's Division Algorithm.", 45, "225 = 135*1 + 90; 135 = 90*1 + 45; 90 = 45*2 + 0 => HCF = 45.", marks=2.0),
    q_num(M, 1, 4, "hard", "Find HCF(867, 255) using Euclid's Division Algorithm.", 51, "867 = 255*3 + 102; 255 = 102*2 + 51; 102 = 51*2 + 0 => HCF = 51.", marks=2.0),

    # --- Ch 2: Polynomials (3 concepts x 4 = 12) ---
    # 2.1 Geometrical meaning of zeros
    q_mcq(M, 2, 1, "easy", "If p(k) = 0 for a real number k, where does the point (k, 0) lie on the graph y = p(x)?", [("A", "On the y-axis", False), ("B", "On the x-axis", True), ("C", "At the origin only", False), ("D", "Strictly in Quadrant I", False)], "Since y = p(k) = 0, the point (k, 0) lies on the x-axis.", 1.0),
    q_mcq(M, 2, 1, "medium", "A quadratic polynomial graph y = p(x) opens upward without ever touching or cutting the x-axis. How many real zeros does p(x) have?", [("A", "0", True), ("B", "1", False), ("C", "2", False), ("D", "Infinitely many", False)], "Real zeros equal the number of x-axis intersections/touches; zero crossings mean 0 real zeros.", 1.0),
    q_num(M, 2, 1, "medium", "Find the unique real zero of the linear polynomial p(x) = 2x - 6.", 3, "Set 2x - 6 = 0 => x = 3.", marks=1.0),
    q_mcq(M, 2, 1, "hard", "A polynomial graph y = p(x) cuts the x-axis at (-3, 0) and (5, 0) and cuts the y-axis at (0, -15). What are the zeros of p(x)?", [("A", "0 and -15", False), ("B", "-3 and -15", False), ("C", "-3 and 5", True), ("D", "5 and -15", False)], "Only x-coordinates of x-axis intercepts (-3 and 5) are zeros; (0, -15) is the y-intercept.", 1.0),
    # 2.2 Relationship between zeros and coefficients
    q_mcq(M, 2, 2, "easy", "For a quadratic polynomial ax^2 + bx + c (a != 0) with zeros alpha and beta, what is alpha + beta?", [("A", "b/a", False), ("B", "-b/a", True), ("C", "c/a", False), ("D", "-c/a", False)], "Sum of zeros alpha + beta = -(coefficient of x)/(coefficient of x^2) = -b/a.", 1.0),
    q_mcq(M, 2, 2, "medium", "What is the product of zeros of the polynomial 6x^2 - 3 - 7x?", [("A", "-7/6", False), ("B", "-1/2", True), ("C", "1/2", False), ("D", "7/6", False)], "Rearranging as 6x^2 - 7x - 3 gives a = 6, c = -3, so product c/a = -3/6 = -1/2.", 1.0),
    q_num(M, 2, 2, "medium", "If alpha and beta are the zeros of x^2 - 5x + 6, find the value of alpha^2 + beta^2.", 13, "alpha + beta = 5, alpha*beta = 6 => alpha^2 + beta^2 = 5^2 - 2(6) = 13.", marks=2.0),
    q_num(M, 2, 2, "hard", "If one zero of (k^2 + 4)x^2 + 13x + 4k is the reciprocal of the other, find k (for k > 0).", 2, "Product c/a = 1 => 4k = k^2 + 4 => (k - 2)^2 = 0 => k = 2.", marks=3.0),
    # 2.3 Quadratic polynomials
    q_mcq(M, 2, 3, "easy", "Which general template builds a quadratic polynomial with sum of zeros S and product P (k != 0)?", [("A", "k(x^2 + Sx + P)", False), ("B", "k(x^2 - Sx + P)", True), ("C", "k(x^2 - Sx - P)", False), ("D", "k(Sx^2 - x + P)", False)], "Standard construction formula is p(x) = k(x^2 - Sx + P).", 1.0),
    q_mcq(M, 2, 3, "medium", "How many quadratic polynomials can have -2 and 5 as their zeros?", [("A", "Only 1", False), ("B", "Exactly 2", False), ("C", "Exactly 3", False), ("D", "Infinitely many", True)], "Any non-zero multiple k(x^2 - 3x - 10) shares the same zeros -2 and 5.", 1.0),
    q_mcq(M, 2, 3, "medium", "Find a quadratic polynomial with integer coefficients whose zeros have sum 1/4 and product -1.", [("A", "4x^2 - x - 4", True), ("B", "4x^2 + x - 4", False), ("C", "x^2 - 4x - 1", False), ("D", "4x^2 - x + 1", False)], "4(x^2 - (1/4)x - 1) = 4x^2 - x - 4.", 2.0),
    q_num(M, 2, 3, "hard", "If a quadratic polynomial p(x) = x^2 - Sx + P has zeros 3 + sqrt(2) and 3 - sqrt(2), find the product value P.", 7, "P = (3 + sqrt(2))(3 - sqrt(2)) = 9 - 2 = 7.", marks=2.0),

    # --- Ch 3: Pair of Linear Equations in Two Variables (5 concepts x 4 = 20) ---
    # 3.1 Graphical method
    q_mcq(M, 3, 1, "easy", "What does the intersection point of two graphed linear equations represent?", [("A", "Only the x-intercept", False), ("B", "The common solution satisfying both equations", True), ("C", "No solution", False), ("D", "The slope difference", False)], "The intersection (x0, y0) lies on both lines and satisfies both equations simultaneously.", 1.0),
    q_mcq(M, 3, 1, "medium", "What is the geometric pattern if a pair of linear equations has infinitely many solutions?", [("A", "Intersecting lines", False), ("B", "Parallel lines", False), ("C", "Coincident (overlapping) lines", True), ("D", "Perpendicular lines", False)], "Every point on one line lies on the other when lines are coincident.", 1.0),
    q_num(M, 3, 1, "medium", "The lines x + y = 7 and x - y = 1 intersect at (a, b). Find the value of a + 2b.", 10, "Adding equations gives 2x = 8 => a = 4, b = 3; a + 2b = 4 + 6 = 10.", marks=2.0),
    q_num(M, 3, 1, "hard", "Find the area (in sq. units) of the triangle formed by x + y = 6, x - y = 2, and the x-axis.", 4, "x-intercepts are (6,0) and (2,0) (base = 4); intersection is (4,2) (height = 2). Area = 0.5*4*2 = 4.", marks=3.0),
    # 3.2 Substitution method
    q_mcq(M, 3, 2, "easy", "When applying substitution, after isolating x in terms of y from Equation 1, where must you substitute it?", [("A", "Back into Equation 1", False), ("B", "Into Equation 2", True), ("C", "Only into the x-axis intercept", False), ("D", "Set y = 0 immediately", False)], "Substituting into Equation 1 produces 0 = 0; always substitute into the other equation.", 1.0),
    q_mcq(M, 3, 2, "medium", "If substituting from Equation 1 into Equation 2 eliminates all variables and leaves 5 = 0, what does that indicate?", [("A", "Unique solution (5, 0)", False), ("B", "Infinitely many solutions", False), ("C", "No solution (inconsistent/parallel lines)", True), ("D", "Calculation error is guaranteed", False)], "A false numeric identity like 5 = 0 means no (x, y) can satisfy both equations.", 1.0),
    q_num(M, 3, 2, "medium", "Solve 0.2x + 0.3y = 1.3 and 0.4x + 0.5y = 2.3 by substitution and enter the value of y.", 3, "2x + 3y = 13 and 4x + 5y = 23 => x = (13 - 3y)/2 => 26 - 6y + 5y = 23 => y = 3.", marks=2.0),
    q_num(M, 3, 2, "hard", "Solve 7x - 15y = 2 and x + 2y = 3, then compute 29x - 29y.", 30, "y = 19/29, x = 49/29 => 29(49/29 - 19/29) = 30.", marks=3.0),
    # 3.3 Elimination method
    q_mcq(M, 3, 3, "easy", "In the elimination method, if the scaled coefficients of y have opposite signs (+4y and -4y), what should you do?", [("A", "Subtract the equations", False), ("B", "Add the equations", True), ("C", "Multiply the equations", False), ("D", "Divide by 4y", False)], "Opposite-signed equal magnitudes cancel cleanly on addition (+4y + (-4y) = 0).", 1.0),
    q_mcq(M, 3, 3, "medium", "If 3x + 4y = 10 and 2x - 2y = 2, what value do x and y take?", [("A", "x = 2, y = 1", True), ("B", "x = 1, y = 2", False), ("C", "x = 3, y = 0.25", False), ("D", "x = -2, y = 4", False)], "Multiply second equation by 2: 4x - 4y = 4; add to get 7x = 14 => x = 2, y = 1.", 1.0),
    q_num(M, 3, 3, "medium", "For 49x + 51y = 499 and 51x + 49y = 501, find the value of x + y.", 10, "Adding both equations gives 100(x + y) = 1000 => x + y = 10.", marks=2.0),
    q_num(M, 3, 3, "hard", "Solve 152x - 378y = -74 and -378x + 152y = -604, and find x - y.", 1, "Adding gives -226(x + y) = -678 => x + y = 3; subtracting gives 530(x - y) = 530 => x - y = 1.", marks=3.0),
    # 3.4 Consistency of equations
    q_mcq(M, 3, 4, "easy", "When does a1x + b1y + c1 = 0 and a2x + b2y + c2 = 0 have a unique solution?", [("A", "a1/a2 = b1/b2 = c1/c2", False), ("B", "a1/a2 != b1/b2", True), ("C", "a1/a2 = b1/b2 != c1/c2", False), ("D", "c1/c2 = 0", False)], "Unequal slopes (a1/a2 != b1/b2) mean the two lines intersect at exactly one point.", 1.0),
    q_mcq(M, 3, 4, "medium", "The pair 2x - 3y = 8 and 4x - 6y = 9 is:", [("A", "Intersecting with unique solution", False), ("B", "Coincident with infinite solutions", False), ("C", "Parallel and inconsistent (no solution)", True), ("D", "Dependent consistent", False)], "a1/a2 = 1/2 = b1/b2 != c1/c2 (8/9), so lines are parallel and inconsistent.", 1.0),
    q_num(M, 3, 4, "medium", "For what value of k does 3x + y = 1 and (2k - 1)x + (k - 1)y = 2k + 1 have no solution?", 2, "3/(2k - 1) = 1/(k - 1) => 3k - 3 = 2k - 1 => k = 2 (check: 1/1 != 1/5).", marks=2.0),
    q_num(M, 3, 4, "hard", "Find k so that kx + 3y - (k - 3) = 0 and 12x + ky - k = 0 have infinitely many solutions.", 6, "k/12 = 3/k => k = +/-6. Checking 3/k = (k-3)/k accepts k = 6 and rejects k = -6.", marks=3.0),
    # 3.5 Word problems
    q_mcq(M, 3, 5, "easy", "If a two-digit number has tens digit x and units digit y, what algebraic expression represents it?", [("A", "xy", False), ("B", "x + y", False), ("C", "10x + y", True), ("D", "10y + x", False)], "Tens place contributes 10x and units place contributes y, giving 10x + y.", 1.0),
    q_mcq(M, 3, 5, "medium", "If boat speed in still water is u km/h and stream speed is v km/h (u > v), what is its upstream speed?", [("A", "u + v", False), ("B", "u - v", True), ("C", "v - u", False), ("D", "u * v", False)], "Moving against the stream reduces effective speed to (u - v) km/h.", 1.0),
    q_num(M, 3, 5, "medium", "A taxi charges fixed fee x plus Rs y/km. A 10 km ride costs Rs 105 and 15 km costs Rs 155. Find the rate y (Rs/km).", 10, "5y = 155 - 105 = 50 => y = Rs 10/km.", marks=2.0),
    q_num(M, 3, 5, "hard", "The sum of digits of a two-digit number is 9. Nine times this number equals twice the number obtained by reversing its digits. Find the number.", 18, "x + y = 9 and 9(10x + y) = 2(10y + x) => y = 8x => x = 1, y = 8 => 18.", marks=3.0),

    # --- Ch 4: Quadratic Equations (4 concepts x 4 = 16) ---
    # 4.1 Factorisation
    q_mcq(M, 4, 1, "easy", "When factorising ax^2 + bx + c by splitting the middle term into px + qx, what must p and q satisfy?", [("A", "p + q = c and p*q = b", False), ("B", "p + q = b and p*q = a*c", True), ("C", "p - q = b and p*q = c", False), ("D", "p + q = a and p*q = b", False)], "Splitting the middle term requires sum p + q = b and product p*q = a*c.", 1.0),
    q_mcq(M, 4, 1, "medium", "Why should you NOT divide both sides of x^2 = 5x by x when solving?", [("A", "x cannot be positive", False), ("B", "You lose the valid root x = 0", True), ("C", "5x becomes quadratic", False), ("D", "Dividing by x gives imaginary roots", False)], "Factoring x(x - 5) = 0 preserves both roots x = 0 and x = 5.", 1.0),
    q_num(M, 4, 1, "medium", "Find the equal root of the quadratic equation 2x^2 - x + 1/8 = 0.", 0.25, "Multiply by 8: 16x^2 - 8x + 1 = (4x - 1)^2 = 0 => x = 1/4 = 0.25.", marks=2.0),
    q_subj(M, 4, 1, "hard", "Solve sqrt(2)x^2 + 7x + 5sqrt(2) = 0 completely by factorisation, showing middle-term splitting.", "Product a*c = 10; split 7x = 2x + 5x; factor (sqrt(2)x + 5)(x + sqrt(2)) = 0; x = -5/sqrt(2), -sqrt(2).", "sqrt(2)x^2 + 2x + 5x + 5sqrt(2) = (sqrt(2)x + 5)(x + sqrt(2)) = 0.", marks=3.0),
    # 4.2 Quadratic formula
    q_mcq(M, 4, 2, "easy", "In Sridharacharya's quadratic formula x = [-b +/- sqrt(b^2 - 4ac)] / (2a), which restriction applies to 'a'?", [("A", "a > 1", False), ("B", "a != 0", True), ("C", "a = 0", False), ("D", "a < 0", False)], "If a = 0, the equation is linear and denominator 2a vanishes.", 1.0),
    q_mcq(M, 4, 2, "medium", "Find the roots of 4x^2 + 4sqrt(3)x + 3 = 0.", [("A", "-sqrt(3)/2, -sqrt(3)/2", True), ("B", "sqrt(3)/2, sqrt(3)/2", False), ("C", "+/- sqrt(3)", False), ("D", "No real roots", False)], "D = 48 - 48 = 0, so x = -4sqrt(3)/8 = -sqrt(3)/2 (equal roots).", 1.0),
    q_num(M, 4, 2, "medium", "Compute the discriminant D of 3x^2 - 6x + 2 = 0.", 12, "D = (-6)^2 - 4(3)(2) = 36 - 24 = 12.", marks=2.0),
    q_subj(M, 4, 2, "hard", "Solve 1/x - 1/(x - 2) = 3 (x != 0, 2) using the quadratic formula.", "Simplify to 3x^2 - 6x + 2 = 0; D = 12; x = (6 +/- 2sqrt(3))/6 = (3 +/- sqrt(3))/3.", "Clearing denominators yields 3x^2 - 6x + 2 = 0 with roots (3 +/- sqrt(3))/3.", marks=3.0),
    # 4.3 Nature of roots
    q_mcq(M, 4, 3, "easy", "If discriminant D = b^2 - 4ac < 0 for a quadratic equation with real coefficients, what is true about its roots?", [("A", "Two distinct real roots", False), ("B", "Two equal real roots", False), ("C", "No real roots", True), ("D", "Infinite real roots", False)], "Negative D makes sqrt(D) non-real, so no real roots exist.", 1.0),
    q_mcq(M, 4, 3, "medium", "What discriminant condition means a quadratic equation has 'real roots' (either distinct or equal)?", [("A", "D > 0 only", False), ("B", "D = 0 only", False), ("C", "D >= 0", True), ("D", "D <= 0", False)], "Real roots exist when D > 0 (distinct) or D = 0 (equal), i.e., D >= 0.", 1.0),
    q_num(M, 4, 3, "medium", "Find the value of k for which 2x^2 + kx + 3 = 0 has two equal real roots (take k > 0, rounded to 2 decimals or exact sqrt(24): wait let us use exact integer k: kx(x - 2) + 6 = 0!). Find the non-zero k so kx(x - 2) + 6 = 0 has two equal roots.", 6, "kx^2 - 2kx + 6 = 0 => D = 4k^2 - 24k = 0 => k = 6 (reject k = 0 as not quadratic).", marks=2.0),
    q_num(M, 4, 3, "hard", "A rectangular mango grove has length twice its breadth and area 800 m^2. Find its length (in m).", 40, "2b^2 = 800 => b^2 = 400 (D = 1600 > 0) => b = 20 m, length = 40 m.", marks=3.0),
    # 4.4 Real roots and applications
    q_mcq(M, 4, 4, "easy", "If two water taps fill a tank individually in x hours and y hours, what fraction of the tank do both fill together in 1 hour?", [("A", "x + y", False), ("B", "1/(x + y)", False), ("C", "1/x + 1/y", True), ("D", "x*y", False)], "Hourly rates add: 1/x + 1/y.", 1.0),
    q_mcq(M, 4, 4, "medium", "A train travels 360 km at x km/h. If speed increases by 5 km/h and travel time drops by 1 hour, which equation models this?", [("A", "360/(x+5) - 360/x = 1", False), ("B", "360/x - 360/(x+5) = 1", True), ("C", "360x - 360(x+5) = 1", False), ("D", "360/x + 360/(x+5) = 1", False)], "Slower speed takes more time, so (360/x) - (360/(x+5)) = +1.", 1.0),
    q_num(M, 4, 4, "medium", "Find the uniform train speed (in km/h) solving 360/x - 360/(x + 5) = 1.", 40, "x^2 + 5x - 1800 = 0 => (x + 45)(x - 40) = 0 => x = 40 km/h.", marks=2.0),
    q_num(M, 4, 4, "hard", "Two water taps together fill a tank in 75/8 hours. The larger tap takes 10 hours less than the smaller tap alone. Find the time (in hours) taken by the smaller tap.", 25, "1/x + 1/(x - 10) = 8/75 => 4x^2 - 115x + 375 = 0 => x = 25 h (reject 3.75 as x - 10 < 0).", marks=3.0),

    # --- Ch 5: Arithmetic Progressions (3 concepts x 4 = 12) ---
    # 5.1 General term
    q_mcq(M, 5, 1, "easy", "What is the common difference d of the AP 21, 18, 15, ...?", [("A", "3", False), ("B", "-3", True), ("C", "21", False), ("D", "1/3", False)], "d = a2 - a1 = 18 - 21 = -3.", 1.0),
    q_mcq(M, 5, 1, "medium", "What is the formula for the nth term from the end of a finite AP with last term l and common difference d?", [("A", "l + (n - 1)d", False), ("B", "l - (n - 1)d", True), ("C", "a + nd", False), ("D", "l - nd", False)], "Stepping backward from l subtracts (n - 1)d.", 1.0),
    q_num(M, 5, 1, "medium", "Which term position n of the AP 21, 18, 15, ... is equal to -81?", 35, "-81 = 21 + (n - 1)(-3) => -102 = -3(n - 1) => n = 35.", marks=2.0),
    q_num(M, 5, 1, "hard", "The 3rd term of an AP is 5 and the 7th term is 9. Find the 12th term of this AP.", 14, "a + 2d = 5, a + 6d = 9 => d = 1, a = 3 => a_12 = 3 + 11(1) = 14.", marks=3.0),
    # 5.2 Sum of the first n terms
    q_mcq(M, 5, 2, "easy", "If first term a and last term l of an n-term AP are known, what is S_n?", [("A", "(n/2)(a + l)", True), ("B", "n(a + l)", False), ("C", "(n/2)(l - a)", False), ("D", "(n - 1)(a + l)/2", False)], "Gauss pairing gives S_n = (n/2)(a + l).", 1.0),
    q_mcq(M, 5, 2, "medium", "If S_n denotes the sum of first n terms of any sequence, how is the nth term a_n (n >= 2) recovered?", [("A", "S_n + S_{n-1}", False), ("B", "S_n - S_{n-1}", True), ("C", "S_n / n", False), ("D", "2*S_n - S_{n-1}", False)], "Subtracting sum of first (n - 1) terms leaves strictly the nth term.", 1.0),
    q_num(M, 5, 2, "medium", "Find the sum 34 + 32 + 30 + ... + 10.", 286, "n = 13 terms; S_13 = (13/2)(34 + 10) = 13 * 22 = 286.", marks=2.0),
    q_num(M, 5, 2, "hard", "How many terms of the AP 9, 17, 25, ... must be taken to give a sum of 636?", 12, "n/2[18 + 8(n - 1)] = 636 => 4n^2 + 5n - 636 = 0 => (4n + 53)(n - 12) = 0 => n = 12.", marks=3.0),
    # 5.3 Applications of AP
    q_mcq(M, 5, 3, "easy", "When the sum of three consecutive terms in an AP is given, which symmetric choice makes d cancel immediately?", [("A", "a, a + d, a + 2d", False), ("B", "a - d, a, a + d", True), ("C", "a - 2d, a, a + d", False), ("D", "d, 2d, 3d", False)], "(a - d) + a + (a + d) = 3a directly eliminates d.", 1.0),
    q_num(M, 5, 3, "medium", "How many multiples of 4 lie strictly between 10 and 250?", 60, "First is 12, last is 248: n = (248 - 12)/4 + 1 = 59 + 1 = 60.", marks=2.0),
    q_mcq(M, 5, 3, "medium", "Why is the algebraic root n = 25 rejected when stacking 200 logs starting with 20 in the bottom row and decreasing by 1 per row?", [("A", "25 is an odd number", False), ("B", "The 25th row would require a_25 = -4 logs, which is impossible", True), ("C", "Sum exceeds 200 at n = 25", False), ("D", "Log counts must be even", False)], "a_25 = 20 + 24(-1) = -4 is physically impossible; hence n = 16 rows.", 1.0),
    q_num(M, 5, 3, "hard", "Using the 200-log stacking AP (20, 19, 18, ... in 16 rows), how many logs sit in the top row?", 5, "a_16 = 20 + 15(-1) = 5 logs.", marks=2.0),

    # --- Ch 6: Coordinate Geometry (2 concepts x 4 = 8) ---
    # 6.1 Distance formula
    q_mcq(M, 6, 1, "easy", "What is the distance of point P(3, 4) from the origin O(0, 0)?", [("A", "7", False), ("B", "5", True), ("C", "1", False), ("D", "25", False)], "sqrt(3^2 + 4^2) = sqrt(25) = 5.", 1.0),
    q_mcq(M, 6, 1, "medium", "If four points form a quadrilateral with all 4 sides equal, what extra check confirms it is a square rather than a rhombus?", [("A", "Area is positive", False), ("B", "Diagonals are equal in length", True), ("C", "All coordinates are positive", False), ("D", "Midpoint is (0, 0)", False)], "A square has 4 equal sides AND equal diagonals; a rhombus has unequal diagonals.", 1.0),
    q_num(M, 6, 1, "medium", "The point (x, 0) on the x-axis is equidistant from A(2, -5) and B(-2, 9). Find x.", -7, "(x - 2)^2 + 25 = (x + 2)^2 + 81 => -8x = 56 => x = -7.", marks=2.0),
    q_num(M, 6, 1, "hard", "For square A(1, 7), B(4, 2), C(-1, -1), D(-4, 4), compute the square of its diagonal length AC^2.", 68, "AC^2 = (-1 - 1)^2 + (-1 - 7)^2 = 4 + 64 = 68.", marks=2.0),
    # 6.2 Section formula for internal division
    q_mcq(M, 6, 2, "easy", "What is the midpoint of the segment joining A(x1, y1) and B(x2, y2)?", [("A", "((x1 - x2)/2, (y1 - y2)/2)", False), ("B", "((x1 + x2)/2, (y1 + y2)/2)", True), ("C", "(x1 + x2, y1 + y2)", False), ("D", "(2x1 + x2, 2y1 + y2)", False)], "Internal division in ratio 1:1 averages the coordinates.", 1.0),
    q_mcq(M, 6, 2, "medium", "If point P lies on segment AB such that AP = (3/4)AB, in what ratio m1 : m2 does P divide AB?", [("A", "3 : 4", False), ("B", "3 : 1", True), ("C", "4 : 3", False), ("D", "1 : 3", False)], "PB = AB - (3/4)AB = (1/4)AB, so AP : PB = 3 : 1.", 1.0),
    q_num(M, 6, 2, "medium", "Find the x-coordinate of the point where the x-axis divides the segment joining A(1, -5) and B(-4, 5).", -1.5, "(5k - 5)/(k + 1) = 0 => k = 1 (midpoint), so x = (1 - 4)/2 = -1.5.", marks=2.0),
    q_num(M, 6, 2, "hard", "If (1, 2), (4, y), (x, 6), and (3, 5) are vertices of a parallelogram taken in order, find x + y.", 9, "Midpoint AC = Midpoint BD => (1 + x)/2 = 7/2 (x = 6) and (y + 5)/2 = 4 (y = 3); x + y = 9.", marks=3.0),

    # --- Ch 7: Triangles (5 concepts x 4 = 20) ---
    # 7.1 Similar figures
    q_mcq(M, 7, 1, "easy", "Which pair of geometric figures is ALWAYS similar regardless of size?", [("A", "Any two rectangles", False), ("B", "Any two rhombuses", False), ("C", "Any two equilateral triangles", True), ("D", "Any two isosceles triangles", False)], "All circles, all squares, and all equilateral triangles always have equal angles and proportional sides.", 1.0),
    q_mcq(M, 7, 1, "medium", "Why are a square of side 3 cm and a 60° rhombus of side 3 cm NOT similar?", [("A", "Side ratios are unequal", False), ("B", "Corresponding angles are unequal (90° vs 60°/120°)", True), ("C", "Perimeters are unequal", False), ("D", "Diagonals cannot be measured", False)], "Quadrilateral similarity requires BOTH equal corresponding angles and equal side ratios.", 1.0),
    q_num(M, 7, 1, "medium", "Quadrilateral ABCD ~ PQRS. If AB = 6 cm, PQ = 9 cm, and BC = 8 cm, find QR (in cm).", 12, "Scale factor PQ/AB = 9/6 = 1.5 => QR = 8 * 1.5 = 12 cm.", marks=2.0),
    q_mcq(M, 7, 1, "hard", "Which statement accurately relates congruent and similar figures?", [("A", "All similar figures are congruent", False), ("B", "All congruent figures are similar, but similar figures need not be congruent", True), ("C", "Congruent figures have different shapes", False), ("D", "Scale factor of congruent figures is 2", False)], "Congruent figures have scale factor 1 (equal size and shape), so all congruent figures are similar.", 1.0),
    # 7.2 Basic Proportionality Theorem
    q_mcq(M, 7, 2, "easy", "In triangle ABC, if DE || BC cuts AB at D and AC at E, what does BPT (Thales' Theorem) state?", [("A", "AD/DB = AE/EC", True), ("B", "AD*DB = AE*EC", False), ("C", "AD/DB = EC/AE", False), ("D", "AB + BC = AC", False)], "A line parallel to one side divides the other two sides in the same ratio AD/DB = AE/EC.", 1.0),
    q_mcq(M, 7, 2, "medium", "In triangle ABC with D on AB and E on AC, which ratio correctly equals DE/BC when DE || BC?", [("A", "AD/DB", False), ("B", "AD/AB", True), ("C", "DB/AD", False), ("D", "DB/EC", False)], "Triangle ADE ~ Triangle ABC compares full sides: DE/BC = AD/AB.", 1.0),
    q_num(M, 7, 2, "medium", "In triangle ABC, DE || BC with AD = 1.5 cm, DB = 3 cm, and AE = 1 cm. Find EC (in cm).", 2, "1.5/3 = 1/EC => 1/2 = 1/EC => EC = 2 cm.", marks=2.0),
    q_subj(M, 7, 2, "hard", "ABCD is a trapezium with AB || DC and diagonals meeting at O. Use BPT to show AO/BO = CO/DO.", "Draw EO || AB (so EO || DC) meeting AD at E; in DAB, AE/ED = BO/DO; in ADC, AE/ED = AO/CO; equate.", "Applying BPT in triangles DAB and ADC equates both diagonal ratios to AE/ED.", marks=3.0),
    # 7.3 Criteria for similarity of triangles
    q_mcq(M, 7, 3, "easy", "Which of the following is NOT a valid similarity criterion for two triangles?", [("A", "AA", False), ("B", "SSS", False), ("C", "SAS", False), ("D", "ASS (non-included angle)", True)], "In SAS, the equal angle must sit between the two proportional sides; ASS is invalid.", 1.0),
    q_mcq(M, 7, 3, "medium", "If triangle ABC ~ triangle QRP, which angle equals angle B?", [("A", "angle Q", False), ("B", "angle R", True), ("C", "angle P", False), ("D", "angle A", False)], "Corresponding order ABC <-> QRP pairs B with R.", 1.0),
    q_num(M, 7, 3, "medium", "A vertical pole 6 m tall casts a 4 m shadow while a tower casts a 28 m shadow at the same time. Find tower height (in m).", 42, "AA similarity gives H/6 = 28/4 = 7 => H = 42 m.", marks=2.0),
    q_num(M, 7, 3, "hard", "In triangles PQR and ABC, PQ/AB = QR/BC = 2/3 and angle Q = angle B = 50°. If PR = 12 cm, find AC (in cm).", 18, "By SAS similarity, PR/AC = 2/3 => AC = 12 * 3/2 = 18 cm.", marks=2.0),
    # 7.4 Areas of similar triangles
    q_mcq(M, 7, 4, "easy", "If two similar triangles have corresponding side ratio 3 : 5, what is the ratio of their areas?", [("A", "3 : 5", False), ("B", "9 : 25", True), ("C", "6 : 10", False), ("D", "27 : 125", False)], "Area ratio equals the square of corresponding side ratio: 3^2 : 5^2 = 9 : 25.", 1.0),
    q_mcq(M, 7, 4, "medium", "If two similar triangles have equal areas, what must they be?", [("A", "Equilateral", False), ("B", "Right-angled", False), ("C", "Congruent", True), ("D", "Scalene", False)], "Area ratio = 1 implies side ratio = 1, so all corresponding sides are equal (SSS congruence).", 1.0),
    q_num(M, 7, 4, "medium", "Triangles ABC ~ DEF with Area(ABC) = 64 cm^2, Area(DEF) = 121 cm^2, and EF = 15.4 cm. Find BC (in cm).", 11.2, "sqrt(64/121) = 8/11 = BC/15.4 => BC = 8 * 1.4 = 11.2 cm.", marks=2.0),
    q_num(M, 7, 4, "hard", "D, E, F are midpoints of sides of triangle ABC. If Area(ABC) = 48 cm^2, find Area(DEF) (in cm^2).", 12, "Triangle DEF ~ Triangle ABC with side ratio 1:2, so Area(DEF) = (1/4)*48 = 12 cm^2.", marks=2.0),
    # 7.5 Pythagoras theorem and its converse
    q_mcq(M, 7, 5, "easy", "In triangle ABC right-angled at B, which equation holds by Pythagoras theorem?", [("A", "AB^2 = AC^2 + BC^2", False), ("B", "AC^2 = AB^2 + BC^2", True), ("C", "BC^2 = AB^2 + AC^2", False), ("D", "AC = AB + BC", False)], "Hypotenuse AC sits opposite right angle B, so AC^2 = AB^2 + BC^2.", 1.0),
    q_num(M, 7, 5, "medium", "A 10 m ladder reaches a window 8 m above the ground. How far (in m) is the ladder's foot from the wall base?", 6, "sqrt(10^2 - 8^2) = sqrt(36) = 6 m.", marks=2.0),
    q_mcq(M, 7, 5, "medium", "A triangle has sides 13 cm, 12 cm, and 5 cm. Which angle equals 90°?", [("A", "Angle opposite 12 cm", False), ("B", "Angle opposite 5 cm", False), ("C", "Angle opposite 13 cm", True), ("D", "Not a right triangle", False)], "12^2 + 5^2 = 169 = 13^2; by converse of Pythagoras theorem, the angle opposite 13 cm is 90°.", 1.0),
    q_num(M, 7, 5, "hard", "A rhombus has side length a = 10 cm and one diagonal d1 = 16 cm. Find the other diagonal d2 (in cm).", 12, "Using 4a^2 = d1^2 + d2^2: 4(100) = 256 + d2^2 => d2^2 = 144 => d2 = 12 cm.", marks=3.0),
]
