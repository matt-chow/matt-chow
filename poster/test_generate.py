"""Sanity checks for the figure mathematics.  Run: python poster/test_generate.py"""
import math, statistics
import generate as g

# path_d: zero deltas must not vanish from the path string
assert g.path_d([(0, 0), (0, 5), (3, 5)]) == "M0 0l0 5l3 0", g.path_d([(0, 0), (0, 5), (3, 5)])

# Lorenz: trajectory stays on the attractor's known extent and visits both wings
pts = g.lorenz(1)
assert all(-25 < x < 25 and 0 < z < 55 for x, _, z in pts)
assert min(x for x, _, _ in pts) < -10 and max(x for x, _, _ in pts) > 10

# Random walks: Var(W_t) ≈ t
ends = [w[-1] for w in g.random_walks(3, n=2000, t=100)]
assert 85 < statistics.pvariance(ends) < 115, statistics.pvariance(ends)

# Mixture: weights sum to 1; exact samples recover the weighted mean
comps = g.mixture(5)
assert abs(sum(c[0] for c in comps) - 1) < 1e-9
xs = g.sample_mixture(comps, 5, n=20000)
mx = sum(w * m[0] for w, m, _ in comps)
assert abs(statistics.fmean(x for x, _ in xs) - mx) < 0.05

# Marching squares: the 0.5 level of a radial function is the unit circle
segs = g.marching_squares(lambda x, y: math.exp(-(x * x + y * y) * math.log(2)), -2, 2, -2, 2, 80, 80, 0.5)
assert segs and all(abs(math.hypot(*p) - 1) < 0.01 for s in segs for p in s)

print("ok")
