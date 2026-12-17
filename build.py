#!/usr/bin/env python3
"""Generate the Peeksy Shop static site from data/links.csv + data/content.csv."""

from __future__ import annotations

import csv
import html
import json
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SRC = ROOT / "src"
SITE = ROOT / "site"
IMG_OUT = SITE / "assets" / "img"
AFFILIATE_TAG = "peeksyshop-20"
DISCLOSURE = "As an Amazon Associate I earn from qualifying purchases."
CATEGORIES: list[str] = []  # filled from content.csv in main(), first-seen order
FALLBACK_CAT = "Other"
DEFAULT_ICONS = {
    "Pets": "🐾",
    "Cleaning": "🧽",
    "Home & Organization": "🏠",
    "Travel & Organization": "🧳",
}
FALLBACK_ICON = "🛍️"


def affiliate_url(asin: str) -> str:
    return f"https://www.amazon.ca/dp/{asin}?tag={AFFILIATE_TAG}"


def rel(from_dir: str, to: str) -> str:
    """Relative URL from a page directory ('', 'p/1') to a site-root path."""
    depth = 0 if from_dir in ("", ".") else from_dir.count("/") + 1
    prefix = "../" * depth if depth else ""
    return prefix + to.lstrip("/")


def resolve_icon(raw_icon: str, category: str) -> str:
    icon = (raw_icon or "").strip()
    if icon:
        return icon
    return DEFAULT_ICONS.get(category, FALLBACK_ICON)


def load_products() -> list[dict]:
    content = {}
    with (DATA / "content.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            content[int(row["n"])] = row

    products = []
    with (DATA / "links.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            n = int(row["n"])
            asin = row["asin"].strip()
            c = content.get(n, {})
            if (c.get("has_video") or "").strip().lower() not in ("yes", "true", "1"):
                continue
            name = (c.get("name_en") or row["produto"]).strip()
            category = (c.get("category") or "").strip() or FALLBACK_CAT
            blurb = (c.get("blurb_en") or "").strip()
            products.append(
                {
                    "n": n,
                    "asin": asin,
                    "name": name,
                    "category": category,
                    "blurb": blurb,
                    "icon": resolve_icon(c.get("icon", ""), category),
                    "img": prepare_item_image(n),
                    "url": affiliate_url(asin),
                    "href": f"p/{n}/",
                }
            )
    products.sort(key=lambda p: p["n"])
    return products


def near_cream(r, g, b, a=255, thresh=18) -> bool:
    return a < 20 or (abs(r - 254) <= thresh and abs(g - 253) <= thresh and abs(b - 248) <= thresh) or (
        r > 245 and g > 242 and b > 235
    )


def knockout_cream(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if near_cream(r, g, b, a):
                px[x, y] = (0, 0, 0, 0)
    return im


def trim_alpha(im: Image.Image, pad: int = 8) -> Image.Image:
    bbox = im.getchannel("A").point(lambda p: 255 if p > 10 else 0).getbbox()
    if not bbox:
        return im
    l, t, r, b = bbox
    l, t = max(0, l - pad), max(0, t - pad)
    r, b = min(im.size[0], r + pad), min(im.size[1], b + pad)
    return im.crop((l, t, r, b))


def make_logo_circle(src: Path, dest: Path, size: int = 320) -> Image.Image:
    icon = knockout_cream(Image.open(src))
    icon = trim_alpha(icon, pad=4)
    canvas = Image.new("RGBA", (size, size), (254, 253, 248, 255))
    margin = int(size * 0.14)
    box = size - margin * 2
    scale = min(box / icon.size[0], box / icon.size[1])
    nw, nh = int(icon.size[0] * scale), int(icon.size[1] * scale)
    icon = icon.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.paste(icon, ((size - nw) // 2, (size - nh) // 2 + 4), icon)
    canvas.convert("RGB").save(dest, "PNG", optimize=True)
    return icon


def make_favicon(src_circle: Path) -> None:
    im = Image.open(src_circle)
    im.resize((32, 32), Image.Resampling.LANCZOS).save(IMG_OUT / "favicon.png", "PNG")
    im.resize((180, 180), Image.Resampling.LANCZOS).save(IMG_OUT / "apple-touch.png", "PNG")


def prepare_item_image(n: int) -> str | None:
    src = DATA / "site-images" / f"{n}.png"
    if not src.exists():
        return None
    out_dir = IMG_OUT / "items"
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{n}.jpg"
    im = Image.open(src).convert("RGB")
    im = im.resize((640, 640), Image.Resampling.LANCZOS)
    im.save(dest, "JPEG", quality=88, optimize=True, progressive=True)
    return f"assets/img/items/{n}.jpg"


def media_markup(page_dir: str, p: dict, eager: bool = False) -> str:
    if p.get("img"):
        src = rel(page_dir, p["img"])
        loading = "eager" if eager else "lazy"
        return (
            f'<img src="{html.escape(src, True)}" alt="{html.escape(p["name"], True)}" '
            f'width="640" height="640" loading="{loading}">'
        )
    return (
        f'<span class="tile" data-category="{html.escape(p["category"], True)}" aria-hidden="true">'
        f'<span class="tile-icon">{html.escape(p["icon"])}</span>'
        f"</span>"
    )


def head(page_dir: str, title: str, extra: str = "") -> str:
    css = rel(page_dir, "assets/css/style.css")
    icon = rel(page_dir, "assets/img/favicon.png")
    touch = rel(page_dir, "assets/img/apple-touch.png")
    home = rel(page_dir, "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="Peeksy Shop — recommended everyday finds on Amazon.ca">
  <link rel="stylesheet" href="{css}">
  <link rel="icon" type="image/png" href="{icon}">
  <link rel="apple-touch-icon" href="{touch}">
  <link rel="home" href="{home or "./"}">
  {extra}
</head>"""


def header(page_dir: str, show_search: bool, active_cat: str | None = None) -> str:
    home = rel(page_dir, "") or "./"
    logo = rel(page_dir, "assets/img/logo.png")
    search = ""
    if show_search:
        chips = ['<button type="button" data-cat="all" class="is-on">All</button>']
        for cat in CATEGORIES:
            chips.append(f'<button type="button" data-cat="{html.escape(cat, True)}">{html.escape(cat)}</button>')
        search = f"""
    <p class="disclosure-top">{DISCLOSURE}</p>
    <form class="search" role="search" action="{home}" method="get" onsubmit="return false">
      <label class="visually-hidden" for="q" style="position:absolute;left:-9999px">Search products</label>
      <input type="search" id="q" name="q" placeholder="Search products…" autocomplete="off">
    </form>
    <nav class="chips" aria-label="Categories">
      {''.join(chips)}
    </nav>"""
    return f"""  <header class="hero">
    <a class="brand" href="{home}">
      <img class="brand-mark" src="{logo}" alt="Peeksy Shop" width="88" height="88">
      <div>
        <h1>Peeksy <span>Shop</span></h1>
        <p class="tagline">Recommended everyday finds · Amazon.ca</p>
      </div>
    </a>{search}
  </header>"""


def footer() -> str:
    return f"""  <footer>
    <p>{DISCLOSURE}</p>
    <p>Peeksy Shop</p>
  </footer>"""


def amazon_btn(url: str, class_name: str = "btn") -> str:
    return (
        f'<a class="{class_name}" href="{html.escape(url, True)}" '
        f'rel="sponsored nofollow noopener" target="_blank">'
        f"Check price on Amazon.ca</a>"
    )


def write_home(products: list[dict]) -> None:
    cards = []
    for idx, p in enumerate(products):
        search = " ".join(
            x for x in [p["name"], p["blurb"], p["category"], p["asin"], str(p["n"])] if x
        )
        cards.append(
            f"""    <li data-product data-category="{html.escape(p['category'], True)}" data-search="{html.escape(search, True)}">
      <article class="card">
        <a class="card-media" href="{html.escape(p['href'], True)}">{media_markup('', p, eager=(idx < 4))}</a>
        <div class="card-body">
          <a class="card-link" href="{html.escape(p['href'], True)}">
            <h2>{html.escape(p['name'])}</h2>
            <p class="cat-label">{html.escape(p['category'])}</p>
          </a>
          {amazon_btn(p['url'])}
        </div>
      </article>
    </li>"""
        )
    js = rel("", "assets/js/app.js")
    doc = f"""{head("", "Peeksy Shop — Recommended everyday finds")}
<body>
{header("", True)}
  <main>
    <p class="empty" id="empty" hidden>No products match that search.</p>
    <ul class="grid">
{chr(10).join(cards)}
    </ul>
  </main>
{footer()}
  <script src="{js}"></script>
</body>
</html>
"""
    (SITE / "index.html").write_text(doc, encoding="utf-8")


def write_product(p: dict) -> None:
    page_dir = f"p/{p['n']}"
    dest = SITE / page_dir
    dest.mkdir(parents=True, exist_ok=True)
    blurb = f'<p class="blurb">{html.escape(p["blurb"])}</p>' if p["blurb"] else ""
    title = f'{p["name"]} — Peeksy Shop'
    doc = f"""{head(page_dir, title)}
<body class="page-product">
{header(page_dir, False)}
  <div class="wrap">
    <a class="back" href="{rel(page_dir, "") or "./"}">← All finds</a>
    <article class="product">
      <div class="product-media">{media_markup(page_dir, p, eager=True)}</div>
      <h1>{html.escape(p["name"])}</h1>
      <p class="cat-label">{html.escape(p["category"])}</p>
      {blurb}
      <p class="disclosure-btn">{DISCLOSURE}</p>
      {amazon_btn(p["url"])}
    </article>
  </div>
{footer()}
</body>
</html>
"""
    (dest / "index.html").write_text(doc, encoding="utf-8")


def write_index_json(products: list[dict]) -> None:
    payload = []
    for p in products:
        payload.append(
            {
                "n": p["n"],
                "asin": p["asin"],
                "name": p["name"],
                "category": p["category"],
                "blurb": p["blurb"],
                "icon": p["icon"],
                "href": p["href"],
                "url": p["url"],
            }
        )
    out = SITE / "assets" / "data"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def clean_site() -> None:
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)
    (SITE / "assets" / "css").mkdir(parents=True)
    (SITE / "assets" / "js").mkdir(parents=True)


def main() -> None:
    clean_site()
    shutil.copy2(SRC / "style.css", SITE / "assets" / "css" / "style.css")
    shutil.copy2(SRC / "app.js", SITE / "assets" / "js" / "app.js")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    IMG_OUT.mkdir(parents=True, exist_ok=True)
    make_logo_circle(DATA / "logo-icon-only.png", IMG_OUT / "logo.png")
    make_favicon(IMG_OUT / "logo.png")

    products = load_products()
    CATEGORIES[:] = list(dict.fromkeys(p["category"] for p in products))

    write_home(products)
    for p in products:
        write_product(p)
    write_index_json(products)

    print(f"Built {len(products)} products → {SITE}")


if __name__ == "__main__":
    main()
