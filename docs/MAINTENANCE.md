# Profile README: maintenance

`README.md` is plain Markdown under one generated header image, `assets/poster-hero.svg`. Edit the text sections by hand.

## Header

```sh
pip install fonttools brotli         # or: uv run --with fonttools --with brotli python ...
python poster/test_generate.py       # checks the mathematics
python poster/generate.py            # today's figure
python poster/generate.py --figure lorenz --seed 20261203   # the original static print
```

The same figure and seed always produce a byte-identical SVG.

`.github/workflows/poster.yml` runs daily and rotates the figure between `lorenz`, `walks` and `mixture` (`date.toordinal() % 3`, seed = `YYYYMMDD`). It commits only when the SVG changes. The last committed header is the static fallback; to stop rotating, disable the workflow.

- Fonts (Archivo, IBM Plex Mono; OFL, see `poster/fonts/`) are subset and embedded in the SVG, with family names removed as the OFL requires for modified fonts.
- The red tracer is a CSS animation; it stops under `prefers-reduced-motion`.
- Alt text lives on the `<img>` in the README and as `<title>`/`<desc>` in the SVG.

## Affiliation logos

Logos are hot-linked from official sources (GitHub proxies them), never stored here. Each has a transparent background and stays visible on GitHub's light and dark themes. Keep `height="28" align="absmiddle" alt=""`: the linked name next to each logo carries the meaning. The Canada flag uses `height="20"` to keep its 2:1 ratio at a similar optical size. Waterloo's crest appears under Education and on the Research Assistant row under Experience.

| Organisation | Logo source |
|---|---|
| University of Waterloo | uwaterloo.ca theme `icon.svg` |
| Housing, Infrastructure and Communities Canada | Flag of Canada, Wikimedia Commons |
| UWAGGS | uwaggs.ca `Main_gold.png` (the black mark disappears in dark mode) |
| LensX | lens-x.vercel.app/logo.png |
| Mercor | mercor.com/favicon.png |
| Ontario Ministry of Energy and Mines | ontario.ca `ontario-logo--mobile.svg` |
| Toronto Parking Authority | Wikimedia Commons |
| Commissioned | commissioned.tech/icon.svg (switches colour with the theme itself) |

If a site moves its icon, the image breaks: swap the URL or drop the `<img>` and keep the text link.

## Tool badges

Languages & Tools uses shields.io badges (`style=flat-square`, brand colour, Simple Icons logo with `logoColor=white`), all on one line so they wrap as a row. A line holding only an `<img>` tag counts as its own HTML block in Markdown, so one badge per line stacks them vertically. SQL, SPSS and Microsoft Fabric have no Simple Icons logo, so they show text only.

## Content sources (checked December 2026)

- Peaks and primes: Crossref lists David Awosoga and Matthew Chow as authors (doi:10.1093/jrssig/qmae038).
- usports-data, usportsR, rvolleydata, ceblR: matt-chow appears in each repository's contributors and on the CV as an R package developer.
- Parallax (`nsah2026`), BoredGames, Collector's Archive (`Matt_Portfolio`): owned repositories. "Built with coding agents" marks repos whose history includes agent co-authored commits.
- Hackathons: Devpost lists mchowcl as a team member on PrintDnD, unif.ai and Njidion (*Spy X Company*). Placings come from Matthew and his portfolio (`Matt_Portfolio/src/content/manifest.ts`). Devpost's own badges differ: PrintDnD shows "Winner, Bracket Bot: Best Use of Bracket Bot Hardware" with no place, unif.ai shows "1st Place Paper - Best Designed Hack", and Njidion shows no badge. His roles on PrintDnD and unif.ai are from the portfolio.
- Confluence is left out: its repository is private.
- Package download counts are not shown. CRAN logs (RStudio mirror, to 2 Dec 2026) give rvolleydata 3,488, usportsR 2,821 and ceblR 3,704, but these count all users of shared packages.

## Preview locally

`gh api markdown -f mode=markdown -f text="$(cat README.md)"` returns GitHub's sanitised HTML. Use `mode=markdown`: `mode=gfm` renders comment-style line breaks and doubles them.
