# Portfolio

Source of [mmatokovic.dev](https://mmatokovic.dev/), Mislav Matoković's bilingual portfolio. Misli is maintained separately in [Vestige](https://github.com/mmatokovic/vestige).

## Run locally

```sh
git submodule update --init --recursive
pnpm install --frozen-lockfile
hugo server --config portfolio/hugo.toml
```

The site uses the pinned [Sleeve](https://github.com/mmatokovic/sleeve) submodule and the root Node/pnpm dependencies. The portfolio owns its content, layouts, data, assets and static files under `portfolio/`. Keep Croatian and English content aligned.

## Build and deployment

```sh
hugo --config portfolio/hugo.toml --gc --minify --panicOnWarning
python3 portfolio/check.py
```

Netlify imports this repository on `main`, uses the repository root as the base and `portfolio` as the package directory. The sole Netlify config is `portfolio/netlify.toml`, which pins Hugo and publishes `public-portfolio`.

## Preview screenshots

The `Portfolio previews` workflow captures 960 × 600 WebP files weekly and commits only material changes. It preserves previous images when capture fails.

```sh
python3 -m venv .venv
.venv/bin/pip install -r portfolio/preview-requirements.txt
.venv/bin/python -m playwright install chromium --only-shell
.venv/bin/python portfolio/capture.py
```

Keep the original Sleeve typography, no logo, transparent technology icons and the language switch. Commit messages use short imperative sentences without AI attribution lines.
