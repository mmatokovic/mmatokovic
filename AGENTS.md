# Portfolio

Source of [mmatokovic.dev](https://mmatokovic.dev/), Mislav Matoković's bilingual portfolio. Misli is maintained separately in [Vestige](https://github.com/mmatokovic/vestige).

## Run locally

```sh
git submodule update --init --recursive
pnpm install --frozen-lockfile
hugo server
```

The site uses the pinned [Sleeve](https://github.com/mmatokovic/sleeve) submodule and the root Node/pnpm dependencies. The portfolio uses the standard Hugo directories `content/`, `layouts/`, `data/`, `assets/` and `static/` at the repository root. Keep Croatian and English content aligned.

## Build and deployment

```sh
pnpm lint:markdown
pnpm lint:spelling
gotmplfmt -d layouts
hugo --gc --minify --panicOnWarning
python3 .github/scripts/check.py
```

Use gotmplfmt 0.5.0 for owned templates, and `gotmplfmt -w layouts` to apply formatting. The CSpell configuration checks both Croatian and English; extend its project vocabulary only for legitimate names and terms.

Netlify imports this repository on `main`, uses the repository root as the base and leaves the package directory blank. The root `netlify.toml` pins Hugo and publishes `public/`.

Header interactions and reduced motion are verified with Playwright during the build. Use Sleeve's shared controls partials; do not duplicate animation CSS in the portfolio.

Production intentionally uses `noindex`. The build verifies the Schema.org graph, social metadata, security headers and responsive assets. Lighthouse CI audits both languages in mobile and desktop mode with the production headers served locally; do not lower quality gates to conceal regressions.

## Preview screenshots

The `Portfolio previews` workflow captures 960 × 600 WebP files weekly and commits only material changes. It preserves previous images when capture fails. Hugo derives 480px and 768px responsive WebP variants at build time from the original screenshots; do not commit generated variants.

```sh
python3 -m venv .venv
.venv/bin/pip install -r .github/scripts/preview-requirements.txt
.venv/bin/python -m playwright install chromium --only-shell
.venv/bin/python .github/scripts/capture.py
```

Keep the original Sleeve typography, no logo, transparent technology icons and the language switch. Commit messages use short imperative sentences without AI attribution lines.
