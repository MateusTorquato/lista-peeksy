# Peeksy Shop

Static, mobile-first Amazon.ca affiliate list for the Peeksy Shop link-in-bio. English. Generated from CSV — no framework.

## Preview locally

```bash
python3 build.py
python3 -m http.server 8080 --directory site
```

Open http://127.0.0.1:8080/ — works under a project path (e.g. GitHub Pages `/lista-peeksy/`) and on a custom domain because all URLs are relative.

Do not show prices. Product URLs are `/p/<n>/` (the `n` column in the CSV). Affiliate links are `https://www.amazon.ca/dp/<ASIN>?tag=peeksyshop-20`.

## Add a product

1. Add a row to `data/links.csv` (`n,produto,asin,preco_cad,link`). `preco_cad` is never rendered.
2. Add a matching row to `data/content.csv`:
   - `n`, `asin`
   - `name_en` — English title
   - `category` — free text; any new value automatically becomes a filter chip (empty → `Other`). Chip order = first appearance in the CSV.
   - `blurb_en` — one or two lines, no invented ratings or prices
   - `has_video` — `yes` to publish on the site (only products with a video are shown); `no` keeps it staged
   - `icon` — optional emoji for the product tile. If empty, the build uses a category default (Pets 🐾, Cleaning 🧽, Home & Organization 🏠, otherwise 🛍️).
3. Run `python3 build.py`. Output is `site/`.

## Fields Money fills in `data/content.csv`

`name_en`, `category`, `blurb_en`, optional `icon` (keyed by `n` / `asin`).

## Product images

Amazon Associates policy does not allow storing or caching Amazon product photos. Original AI studio images (no Amazon listing photos, no logos) live in `data/site-images/<n>.png` and are resized to `site/assets/img/items/<n>.jpg` on build, falling back to an emoji tile if absent.
