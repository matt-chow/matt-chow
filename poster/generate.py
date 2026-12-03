"""Generate the README poster panels as self-contained SVGs.

    python poster/generate.py                 # rotation figure picked from today's date
    python poster/generate.py --figure lorenz --seed 7

Every panel shares one 840-unit-wide grid so the adjoining images read as one print.
Mathematics is plain Python; fontTools is used only to subset and embed the type.
"""
import argparse, base64, datetime, io, math, os, random

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

import logging
logging.getLogger("fontTools").setLevel(logging.ERROR)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets")

# Palette: cream paper, two inks, two spot colours.
PAPER, INK, VERMILION, TEAL, MUSTARD = "#F2EBDA", "#25332F", "#B4472F", "#3F6358", "#D6B262"
W = 840

FIGURES = ["lorenz", "walks", "mixture"]


# ---------------------------------------------------------------- type

FACES = {  # css name: (file, variable-axis location)
    "Display": ("Archivo-Variable.ttf", {"wght": 760, "wdth": 82}),
    "Sans": ("Archivo-Variable.ttf", {"wght": 430, "wdth": 100}),
    "SansBold": ("Archivo-Variable.ttf", {"wght": 640, "wdth": 100}),
    "Mono": ("IBMPlexMono-Regular.ttf", None),
}


def font_css(used):
    """@font-face rules with each face subset to exactly the glyphs this panel uses."""
    css = []
    for name, chars in used.items():
        path, axes = FACES[name]
        font = TTFont(os.path.join(HERE, "fonts", path))
        if axes:
            font = instancer.instantiateVariableFont(font, axes)
        opts = subset.Options()
        opts.flavor, opts.layout_features, opts.name_IDs = "woff2", ["kern", "liga"], [0]
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars)) + " ")
        sub.subset(font)
        # OFL reserved names: a subset is a modified font, so it carries no family name.
        buf = io.BytesIO()
        font.flavor, font.recalcTimestamp = "woff2", False  # byte-identical output per seed
        font.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        css.append(f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{b64})}}")
    return "".join(css)


class Panel:
    def __init__(self, w, h, title, desc):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.body, self.used, self.css = [], {}, []

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, face="Sans", size=13, fill=INK, anchor="start", track=0, extra=""):
        self.used.setdefault(face, set()).update(s)
        esc = s.replace("&", "&amp;").replace("<", "&lt;")
        ls = f' letter-spacing="{track}"' if track else ""
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{face}" font-size="{size}" fill="{fill}"{a}{ls}{extra}>{esc}</text>')

    def svg(self, offset_x=0):
        # offset_x: where this panel sits on the poster, so paper grain lines up across seams.
        grain = (
            '<filter id="grain" x="0" y="0" width="100%" height="100%">'
            '<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="11" stitchTiles="stitch"/>'
            '<feColorMatrix values="0 0 0 0 .15 0 0 0 0 .2 0 0 0 0 .18 .22 0 0 0 -.07"/></filter>'
        )
        style = font_css(self.used) + "".join(self.css)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{self.title}</title><desc id="d">{self.desc}</desc>'
            f"<defs>{grain}</defs><style>{style}</style>"
            f'<rect width="{self.w}" height="{self.h}" fill="{PAPER}"/>'
            + "".join(self.body)
            + f'<rect width="{self.w}" height="{self.h}" filter="url(#grain)"/></svg>'
        )

    def save(self, name):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(self.svg())


def path_d(pts, prec=1):
    """Compact polyline: absolute move, then relative segments."""
    def f(v):
        t = f"{v:.{prec}f}".rstrip("0").rstrip(".") if prec else str(round(v))
        return "0" if t in ("", "-", "-0") else t
    out, (px, py) = [f"M{f(pts[0][0])} {f(pts[0][1])}"], pts[0]
    for x, y in pts[1:]:
        dx, dy = round(x - px, prec), round(y - py, prec)
        out.append(f"l{f(dx)} {f(dy)}")
        px, py = px + dx, py + dy  # track rounded position so error never accumulates
    return "".join(out)


def halftone_disc(cx, cy, r, step=6.5, angle=math.radians(45), levels=7, color=MUSTARD, clip=None):
    """Screen-printed disc: dot area follows a radial tone, quantised into a few stroke widths."""
    ca, sa = math.cos(angle), math.sin(angle)
    groups = [[] for _ in range(levels)]
    n = int(r / step) + 2
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            u, v = i * step, j * step
            x, y = cx + u * ca - v * sa, cy + u * sa + v * ca
            d = math.hypot(x - cx, y - cy) / r
            if d > 1 or (clip and not clip(x, y)):
                continue
            tone = 0.62 - 0.45 * d * d  # darker centre, lighter rim, like an offset-litho sun
            k = min(levels - 1, int(tone * levels / 0.62))
            groups[k].append(f"M{x:.1f} {y:.1f}h0")
    out = []
    for k, g in enumerate(groups):
        if g:
            diam = step * math.sqrt((k + 0.5) / levels * 0.62 * 4 / math.pi)
            out.append(f'<path d="{"".join(g)}" stroke="{color}" stroke-width="{diam:.2f}" stroke-linecap="round"/>')
    return "".join(out)


TRACER_CSS = (
    ".tr{stroke-dasharray:10 990;animation:tr 48s linear infinite}"
    "@keyframes tr{from{stroke-dashoffset:1000}to{stroke-dashoffset:0}}"
    "@media (prefers-reduced-motion:reduce){.tr{animation:none}}"
)


# ---------------------------------------------------------------- figures (accurate mathematics)

def lorenz(seed, sigma=10.0, rho=28.0, beta=8 / 3, dt=0.005, steps=9000, burn=400):
    """RK4 integration of the Lorenz system from a seeded initial condition near the attractor."""
    rng = random.Random(seed)
    s = (rng.uniform(-1, 1), rng.uniform(-1, 1), 20 + rng.uniform(-1, 1))
    f = lambda x, y, z: (sigma * (y - x), x * (rho - z) - y, x * y - beta * z)
    pts = []
    for i in range(steps + burn):
        k1 = f(*s)
        k2 = f(*(s[j] + dt / 2 * k1[j] for j in range(3)))
        k3 = f(*(s[j] + dt / 2 * k2[j] for j in range(3)))
        k4 = f(*(s[j] + dt * k3[j] for j in range(3)))
        s = tuple(s[j] + dt / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]) for j in range(3))
        if i >= burn:
            pts.append(s)
    return pts


def random_walks(seed, n=70, t=260):
    """Gaussian random walks W_t; Var(W_t) = t, so the ±2√t envelope holds ~95% of paths."""
    rng = random.Random(seed)
    walks = []
    for _ in range(n):
        y, w = 0.0, [0.0]
        for _ in range(t):
            y += rng.gauss(0, 1)
            w.append(y)
        walks.append(w)
    return walks


def mixture(seed, k=3):
    """A seeded 2-D Gaussian mixture: (weight, mean, covariance) per component."""
    rng = random.Random(seed)
    comps = []
    for i in range(k):
        a = rng.uniform(0, math.pi)
        s1, s2 = rng.uniform(0.9, 1.6), rng.uniform(0.35, 0.8)
        c, s = math.cos(a), math.sin(a)
        cov = (c * c * s1 * s1 + s * s * s2 * s2, c * s * (s1 * s1 - s2 * s2), s * s * s1 * s1 + c * c * s2 * s2)
        ang = 2 * math.pi * i / k + rng.uniform(-0.4, 0.4)
        comps.append((rng.uniform(0.25, 0.45), (2.1 * math.cos(ang), 1.6 * math.sin(ang)), cov))
    tot = sum(c[0] for c in comps)
    return [(w / tot, m, cv) for w, m, cv in comps]


def mix_pdf(comps, x, y):
    p = 0.0
    for w, (mx, my), (a, b, d) in comps:
        det = a * d - b * b
        dx, dy = x - mx, y - my
        q = (d * dx * dx - 2 * b * dx * dy + a * dy * dy) / det
        p += w * math.exp(-q / 2) / (2 * math.pi * math.sqrt(det))
    return p


def marching_squares(f, x0, x1, y0, y1, nx, ny, level):
    """Contour segments of f = level on an nx×ny grid (linear interpolation on cell edges)."""
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
    v = [[f(x, y) for x in xs] for y in ys]
    segs = []
    lerp = lambda a, b, fa, fb: a + (b - a) * (level - fa) / (fb - fa)
    for j in range(ny):
        for i in range(nx):
            c = [(xs[i], ys[j], v[j][i]), (xs[i + 1], ys[j], v[j][i + 1]),
                 (xs[i + 1], ys[j + 1], v[j + 1][i + 1]), (xs[i], ys[j + 1], v[j + 1][i])]
            pts = []
            for (ax, ay, fa), (bx, by, fb) in zip(c, c[1:] + c[:1]):
                if (fa > level) != (fb > level):
                    pts.append((lerp(ax, bx, fa, fb), lerp(ay, by, fa, fb)))
            # 2 crossings: one segment; 4 (saddle): pair them in order, adequate at this resolution
            for p in range(0, len(pts) - 1, 2):
                segs.append((pts[p], pts[p + 1]))
    return segs


def sample_mixture(comps, seed, n=700):
    """Exact draws: pick a component by weight, then mean + L·z with L the Cholesky factor."""
    rng = random.Random(seed + 2)
    out = []
    for _ in range(n):
        w, (mx, my), (a, b, d) = rng.choices(comps, [c[0] for c in comps])[0]
        l11, l21 = math.sqrt(a), b / math.sqrt(a)
        l22 = math.sqrt(d - l21 * l21)
        z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
        out.append((mx + l11 * z1, my + l21 * z1 + l22 * z2))
    return out


def metropolis(comps, seed, n=1600, step=0.22):
    """Random-walk Metropolis chain targeting the mixture density."""
    rng = random.Random(seed + 1)
    x, y = comps[0][1]
    chain = [(x, y)]
    p = mix_pdf(comps, x, y)
    for _ in range(n):
        nx_, ny_ = x + rng.gauss(0, step), y + rng.gauss(0, step)
        q = mix_pdf(comps, nx_, ny_)
        if rng.random() < q / p:
            x, y, p = nx_, ny_, q
        chain.append((x, y))  # rejected proposals repeat the current state
    return chain


# ---------------------------------------------------------------- hero

def draw_figure(p, figure, seed):
    """Returns the caption. Art occupies the right two thirds and bleeds off the top/right edge."""
    if figure == "lorenz":
        pts = lorenz(seed)
        sx, ox, oy = 9.4, 600, 492
        xy = [(ox + x * sx, oy - (z - 1) * sx) for x, _, z in pts]
        p.add(halftone_disc(640, 210, 168))
        p.add(f'<path d="{path_d(xy[::2])}" fill="none" stroke="{INK}" stroke-width=".55" stroke-linejoin="round" opacity=".9"/>')
        p.add(f'<path class="tr" pathLength="1000" d="{path_d(xy[::2])}" fill="none" stroke="{VERMILION}" stroke-width="2.2" stroke-linecap="round"/>')
        for x, z, lbl in ((-8.485, 27, "C−"), (8.485, 27, "C+")):  # fixed points (±√(β(ρ−1)), ρ−1)
            cx, cy = ox + x * sx, oy - (z - 1) * sx
            p.add(f'<path d="M{cx-5:.1f} {cy:.1f}h10M{cx:.1f} {cy-5:.1f}v10" stroke="{VERMILION}" stroke-width="1"/>')
            p.text(cx + 8, cy - 6, lbl, "Mono", 9, VERMILION)
        return "Fig. 1  Lorenz system, σ = 10, ρ = 28, β = 8/3. x–z projection, RK4, Δt = 0.005."
    if figure == "walks":
        t, x0, x1, y0, sy = 260, 360, 740, 250, 3.6
        walks = random_walks(seed, n=56, t=t)
        p.add(halftone_disc(640, 210, 168))
        sx = (x1 - x0) / t
        for w in walks:
            p.add(f'<path d="{path_d([(x0 + i * sx, y0 + v * sy) for i, v in enumerate(w)][::2])}" fill="none" stroke="{INK}" stroke-width=".45" opacity=".45"/>')
        for sgn in (1, -1):
            env = [(x0 + i * sx, y0 + sgn * 2 * math.sqrt(i) * sy) for i in range(0, t + 1, 4)]
            p.add(f'<path d="{path_d(env)}" fill="none" stroke="{VERMILION}" stroke-width="1.1" stroke-dasharray="3 3"/>')
        # end-point histogram against the N(0, t) density
        bins, width = {}, 8
        for w in walks:
            bins[math.floor(w[-1] / width)] = bins.get(math.floor(w[-1] / width), 0) + 1
        for b, c in bins.items():
            p.add(f'<rect x="{x1 + 6}" y="{y0 + b * width * sy:.1f}" width="{c * 2.6:.1f}" height="{width * sy - 2:.1f}" fill="{TEAL}"/>')
        dens = [(x1 + 6 + len(walks) * width * 2.6 * math.exp(-v * v / (2 * t)) / math.sqrt(2 * math.pi * t), y0 + v * sy)
                for v in range(-50, 51, 2)]
        p.add(f'<path d="{path_d(dens)}" fill="none" stroke="{INK}" stroke-width="1"/>')
        hi = [(x0 + i * sx, y0 + v * sy) for i, v in enumerate(walks[0])]
        p.add(f'<path class="tr" pathLength="1000" d="{path_d(hi)}" fill="none" stroke="{VERMILION}" stroke-width="2" stroke-linecap="round"/>')
        return f"Fig. 1  {len(walks)} Gaussian random walks, {t} steps. Dashed: ±2√t. Bars: end points vs N(0, t)."
    if figure == "mixture":
        comps = mixture(seed)
        cx, cy, s = 610, 250, 64
        to = lambda x, y: (cx + x * s, cy - y * s)
        p.add(halftone_disc(640, 210, 168))
        f = lambda x, y: mix_pdf(comps, x, y)
        peak = max(f(*m) for _, m, _ in comps)
        for k, lvl in enumerate((0.08, 0.2, 0.35, 0.5, 0.65, 0.8)):
            segs = marching_squares(f, -4.2, 4.2, -3.6, 3.6, 120, 100, lvl * peak)
            d = "".join(f"M{to(*a)[0]:.1f} {to(*a)[1]:.1f}L{to(*b)[0]:.1f} {to(*b)[1]:.1f}" for a, b in segs)
            p.add(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{.5 + k * .12:.2f}"/>')
        chain = [to(*c) for c in metropolis(comps, seed)]
        dots = [c for c in (to(*c) for c in sample_mixture(comps, seed)) if 60 < c[1] < 490 and c[0] > 470]  # keep type and caption clear
        p.add("".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.1" fill="{TEAL}"/>' for x, y in dots))
        p.add(f'<path class="tr" pathLength="1000" d="{path_d(chain)}" fill="none" stroke="{VERMILION}" stroke-width="1.4" stroke-linejoin="round"/>')
        for _, m, _ in comps:
            x, y = to(*m)
            p.add(f'<path d="M{x-5:.1f} {y:.1f}h10M{x:.1f} {y-5:.1f}v10" stroke="{VERMILION}" stroke-width="1.1"/>')
        return "Fig. 1  Gaussian mixture, density contours. Dots: exact samples. Red: Metropolis chain. +: means."
    raise SystemExit(f"unknown figure {figure}")


def hero(figure, seed):
    h = 540
    names = {"lorenz": "a Lorenz attractor", "walks": "an ensemble of Gaussian random walks", "mixture": "the density contours of a Gaussian mixture"}
    p = Panel(W, h, "Matthew Chow, data science",
              f"Matthew Chow. Honours Economics, University of Waterloo. Data science: statistics, machine learning, "
              f"visualization and scientific computing. Illustrated with {names[figure]}, generated in Python.")
    p.css.append(TRACER_CSS)
    caption = draw_figure(p, figure, seed)
    x = 40  # left margin
    p.text(x, 66, "Matthew Chow", "SansBold", 19)
    p.text(x, 87, "Honours Economics, University of Waterloo", "Sans", 13, TEAL)
    p.text(x - 4, 318, "Data", "Display", 128, INK, track=-3)
    p.text(x - 4, 430, "Science", "Display", 128, INK, track=-3)
    p.text(x, 470, "Statistics · Machine learning · Visualization · Scientific computing", "Sans", 15.5)
    p.add(f'<path d="M{x} 504H{W - 40}" stroke="{INK}" stroke-width=".6"/>')
    p.text(x, 522, caption, "Mono", 9.5, INK, extra=' opacity=".8"')
    p.text(W - 40, 522, f"seed {seed}", "Mono", 9.5, INK, "end", extra=' opacity=".8"')
    p.save("poster-hero.svg")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--figure", choices=FIGURES)
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    today = datetime.date.today()
    figure = a.figure or FIGURES[today.toordinal() % len(FIGURES)]
    seed = a.seed if a.seed is not None else int(today.strftime("%Y%m%d"))
    hero(figure, seed)
    print(figure, seed)


if __name__ == "__main__":
    main()
